"""The cleaned reference (augur.twin-clean.v2): a labelled, versioned transform of a worker twin's measured T2 answers
(samples[].<side>.t2 q, hand_q) for training (spatial/service/twin_train.py --reference cleaned) and the LeRobot export
(local/twin_dataset.py --reference cleaned). Never mixed silently with the raw answers: callers record TRANSFORM, PARAMS
and per-step flags, and keep the raw answers beside it (the export writes both).

The same principles the playback track uses (council plan 2026-11-20), with twin_playback's own functions, imported read
only (arm_fit, finger_prior and their constants; that file's sha256 goes into the provenance):
- arm, per side: confidence-weighted Rauch-Tung-Striebel smoothing (twin_playback.arm_fit: 4-state chain, anchors at
  SIG_ARM^2 / min(w, WCAP), Huber, clamp-aware re-weighting, hard step clamp) over that side's answered steps only. The
  anchor weight is the answer's kind (estimated 1, interpolated 0.5, predicted W_SOURCE predicted), x W_INVALID_REACH for
  *_invalid_reach, x W_INSIDE_BODY for target_inside_body, x OFFPIC_W where the hand's 2D wrist lies outside the picture.
  Steps with no answer get no value here (NaN): the callers keep them masked, nothing is invented for them.
- fingers, per answered finger: twin_playback.finger_prior (DIP = 0.7 PIP fingertip-preserving chain at the hand
  model's link lengths, MCP >= -0.1, PIP / DIP >= 0, soft abduction, thumb IP cap, every joint soft off its stops: no claw).
Not done here (the display does them, training masks those steps instead): gap filling, grasp hold, the mirrored-left
prior, the soft-stop band. Branch flips are still found on the RAW answers by the callers.
"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
import twin_playback as tp  # noqa: E402  read only: arm_fit, finger_prior and their knobs

TRANSFORM = "augur.twin-clean.v2"  # v2: contiguous answer runs fitted separately (v1 bent answers across gaps)
GAP_S = 0.06  # a step longer than this (1.5 grid steps at 25 Hz) splits the arm fit
KIND_W = {"estimated": 1.0, "interpolated": tp.W_SOURCE["interpolated"], "predicted": tp.W_SOURCE["predicted"]}
# per-step flag bits (per side)
F_ARM, F_OFFPIC, F_LOWCONF, F_FINGERS = 1, 2, 4, 8
FLAGS = {"arm_smoothed": F_ARM, "offpicture_downweighted": F_OFFPIC, "low_confidence_anchor": F_LOWCONF, "finger_prior": F_FINGERS}


def anchor_weight(answer: dict, offpic: bool) -> float:
    """The RTS anchor weight of one t2 answer (see the module doc)."""
    kind = str(answer.get("kind") or "")
    w = KIND_W.get(kind.replace("_invalid_reach", ""), tp.W_SOURCE["predicted"])
    w *= tp.W_INVALID_REACH if kind.endswith("invalid_reach") else 1.0
    w *= tp.W_INSIDE_BODY if answer.get("target_inside_body") else 1.0
    return w * (tp.OFFPIC_W if offpic else 1.0)


def offpicture(sample_side: dict, image_size) -> bool:
    """The hand's 2D wrist (joints_2d[0]) lies outside the picture (twin_playback.in_picture's rule)."""
    p = ((sample_side or {}).get("joints_2d") or [None])[0]
    if not p or not image_size:
        return False
    return not (0 <= p[0] < image_size[0] and 0 <= p[1] < image_size[1])


def claw(hand: np.ndarray) -> np.ndarray:
    """(N,) per hand (N, 20): a claw as the council's eval.py counts it: 3+ of fingers 2-5 with DIP within 0.05 of 1.57
    or DIP > PIP + 0.2 with MCP < 0.5 (hook). NaN rows count False."""
    h = np.asarray(hand, float).reshape(-1, 20)
    mcp, pip, dip = h[:, 4::4], h[:, 6::4], h[:, 7::4]
    with np.errstate(invalid="ignore"):
        return ((dip > 1.57 - 0.05).astype(int) + ((dip - pip > 0.2) & (mcp < 0.5))).sum(axis=1) >= 3


def geometry() -> dict:
    """The T2 with Wuji hands (twin_train.MJCF, the model the twin's IK solved on): joint ranges of the 54 arm + finger joints (twin_train.NAMES order) and the flexion-chain link lengths per side
    and finger (link1 -> link3, link3 -> link4, link4 -> tip) at the hand model's zero pose, as twin_playback.Robot.L."""
    import mujoco

    sys.path.insert(0, str(HERE.parent / "spatial" / "service"))
    import twin_train as tt

    m = mujoco.MjModel.from_xml_path(str(tt.rs.ROBOTS_DIR / tt.MJCF))
    d = mujoco.MjData(m)
    mujoco.mj_kinematics(m, d)
    jid = [mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, n) for n in tt.NAMES]
    bid = lambda n: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, n)  # noqa: E731
    L = {}
    for s in tt.SIDES:
        L[s] = []
        for f in range(1, 6):
            b1, b3, b4 = (bid(f"{s}_finger{f}_link{k}") for k in (1, 3, 4))
            L[s].append([float(np.linalg.norm(d.xpos[b3] - d.xpos[b1])), float(np.linalg.norm(d.xpos[b4] - d.xpos[b3])),
                         float(np.linalg.norm(tt._tip(m, d, b3, b4)))])
    return {"lo": m.jnt_range[jid, 0].copy(), "hi": m.jnt_range[jid, 1].copy(), "L": L}


def clean(t, arm, hand, w, offpic, geo: dict) -> tuple[np.ndarray, np.ndarray, np.ndarray, dict]:
    """t (N,) seconds; per side (N, 2, 7) arm and (N, 2, 20) finger answers (NaN where none; a finger the twin did not
    place NaN), w (N, 2) anchor weights (anchor_weight, 0 where no answer), offpic (N, 2) bool. Returns the cleaned
    arm and hand (NaN where the input is), flags (N, 2) int (FLAGS bits) and a stats dict for the provenance."""
    arm, hand = np.array(arm, float), np.array(hand, float)
    out_a, out_h, flags = np.full_like(arm, np.nan), np.full_like(hand, np.nan), np.zeros(arm.shape[:2], int)
    stats = {}
    for j, side in enumerate(("left", "right")):
        lo, hi = geo["lo"][27 * j:27 * j + 27], geo["hi"][27 * j:27 * j + 27]
        s = np.flatnonzero(np.isfinite(arm[:, j]).all(axis=1) & (w[:, j] > 0))
        clamp_left = 0
        # Each contiguous run of answers is fitted on its own: across an unseen gap the fit's step cap would otherwise
        # bend the real answers before the gap toward the pose after it (invented targets on scored steps).
        tt_ = np.asarray(t, float)
        for run in np.split(s, np.flatnonzero(np.diff(tt_[s]) > GAP_S) + 1) if len(s) else []:
            if len(run) >= 2:
                out_a[run, j], c = tp.arm_fit(tt_[run], arm[run, j], w[run, j], tp.WCAP, lo[:7], hi[:7])
                clamp_left += c
                flags[run, j] |= F_ARM
            else:
                out_a[run, j] = np.clip(arm[run, j], lo[:7], hi[:7])
        flags[:, j] |= np.where(offpic[:, j] & (w[:, j] > 0), F_OFFPIC, 0) | np.where((w[:, j] > 0) & (w[:, j] < 0.1), F_LOWCONF, 0)
        for f in range(5):
            c = slice(4 * f, 4 * f + 4)
            ok = np.isfinite(hand[:, j, c]).all(axis=1)
            if ok.any():
                out_h[ok, j, c] = tp.finger_prior(hand[ok, j, c], f, lo[7 + 4 * f:11 + 4 * f], hi[7 + 4 * f:11 + 4 * f], geo["L"][side][f])
                flags[ok, j] |= F_FINGERS
        moved = np.abs(out_a[s, j] - arm[s, j]).max(axis=1) if len(s) else np.zeros(0)
        hs = np.isfinite(hand[:, j]).all(axis=1)
        stats[side] = {"arm_steps": int(len(s)), "offpicture_steps": int((flags[:, j] & F_OFFPIC).astype(bool).sum()),
                       "low_confidence_steps": int((flags[:, j] & F_LOWCONF).astype(bool).sum()),
                       "arm_moved_rad_p50_p90_max": [round(float(x), 4) for x in np.percentile(moved, [50, 90, 100])] if len(moved) else None,
                       "clamp_binding_steps_left": clamp_left,
                       "claw_share_raw_cleaned": [round(float(claw(hand[hs, j]).mean()), 4), round(float(claw(out_h[hs, j]).mean()), 4)]
                       if hs.any() else None}
    return out_a, out_h, flags, stats


def provenance(stats: dict) -> dict:
    src = Path(tp.__file__)
    return {"transform": TRANSFORM, "source": "local/twin_clean.py with local/twin_playback.py arm_fit and finger_prior (read only)",
            "twin_playback_sha256": hashlib.sha256(src.read_bytes()).hexdigest()[:16],
            "params": {"arm": {"order": tp.ORDER, "q_arm": tp.Q_ARM, "sig_arm_rad": tp.SIG_ARM, "wcap": tp.WCAP,
                               "huber_c": tp.HUBER_C, "huber_iters": tp.HUBER_ITERS, "clamp_gain": tp.CLAMP_GAIN,
                               "clamp_win_s": tp.CLAMP_WIN_S, "clamp_iters": tp.CLAMP_ITERS, "arm_step_cap_rad": tp.ARM_STEP_CAP,
                               "speed_rad_s": tp.LIMITS["arm"][1]},
                       "anchor_weight": {"kind": KIND_W, "invalid_reach_x": tp.W_INVALID_REACH,
                                         "target_inside_body_x": tp.W_INSIDE_BODY, "offpicture_x": tp.OFFPIC_W},
                       "fingers": {k: tp.HAND[k] for k in ("C", "THUMB_IP_MAX", "A", "ABD_CLOSE", "SOFT")}},
            "flags": FLAGS, "not_done": "no gap filling (unanswered steps stay masked), no grasp hold, no mirrored-left "
                                        "prior, no soft-stop band; branch flips found on the raw answers", "stats": stats}


def _check():
    """No geometry file needed: a noisy arm with an off-picture burst and a claw hand."""
    rng = np.random.default_rng(0)
    n = 200
    t = np.arange(n) / 25
    truth = 0.5 * np.sin(t)[:, None] * np.ones(7)
    arm = np.stack([truth + rng.normal(0, 0.03, (n, 7))] * 2, axis=1)
    arm[80:100, 1] += 0.6  # off-picture jam
    arm[120:140] = np.nan  # a gap: stays NaN
    w = np.where(np.isfinite(arm[:, :, 0]), 1.0, 0.0)
    off = np.zeros((n, 2), bool)
    off[80:100, 1] = True
    w[off] *= tp.OFFPIC_W
    hand = np.tile([0.3, 0.0, 0.3, 0.2] + [0.2, 0.0, 0.3, 1.55] * 4, (n, 2, 1))
    geo = {"lo": np.tile(np.r_[[-3.0] * 7, [-0.16, -0.37, -0.47, -0.47] * 5], 2), "hi": np.tile(np.r_[[3.0] * 7, [1.56, 0.37, 1.55, 1.57] * 5], 2),
           "L": {s: [[0.035, 0.0295, 0.025]] + [[0.0477, 0.0295, 0.025]] * 4 for s in ("left", "right")}}
    a, h, fl, st = clean(t, arm, hand, w, off, geo)
    assert np.isnan(a[120:140]).all() and np.isfinite(a[:120]).all(), "gaps must stay NaN"
    ok = np.isfinite(a[:, 0, 0])
    assert np.abs(a[ok, 0] - truth[ok]).mean() < np.abs(arm[ok, 0] - truth[ok]).mean(), "smoothing must lower noise"
    jam = np.abs(a[80:100, 1] - truth[80:100]).mean()
    assert jam < 0.5, f"off-picture jam must be pulled toward the track ({jam:.3f})"
    assert claw(hand[:, 0]).all() and not claw(h[:, 0]).any(), "the prior must remove the claw"
    assert (fl[80:100, 1] & F_OFFPIC).all() and not (fl[:, 0] & F_OFFPIC).any()
    # a gap whose ends differ by 1 rad must not bend the answers next to it
    t2 = np.arange(200) / 25
    arm2 = np.zeros((200, 2, 7))
    arm2[100:, :] = 1.0
    arm2[90:100] = np.nan
    w2 = np.where(np.isfinite(arm2[:, :, 0]), 1.0, 0.0)
    a2, _, _, _ = clean(t2, arm2, hand, w2, np.zeros((200, 2), bool), geo)
    assert np.abs(a2[:90] - 0.0).max() < 1e-3 and np.abs(a2[100:] - 1.0).max() < 1e-3, "answers bent across a gap"
    return st


if __name__ == "__main__":
    print(_check())
