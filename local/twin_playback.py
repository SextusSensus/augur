"""Display-only playback of a finished worker twin: smooth, gap-free Booster T2 arms, hands and head on every sample,
made for the dashboard's Workers viewer (first person over the glasses video above all). Never training data: the
twin's own answers (samples[].<side>.t2 / t2_gripper, t2_head) are not touched; this only says how to draw them.

    python local/twin_playback.py <worker_twin.json> [--out <file or dir>] [--in-place]

Writes the playback object to worker_twin.playback.json beside the twin (or --out), atomically. --in-place puts it in the
twin as top-level "playback" instead (what workers.js reads), after writing the bytes it read to <name>.bak-<UTC stamp>,
and only if the twin was not changed meanwhile. Prints a summary line.
Self-check: local/test_twin_playback.py. CPU only: MuJoCo through worker_twin.T2Arms (the twin's own robot).

Per arm set (t2: Wuji hands; t2_gripper: YS grippers, when present) and side, on frame time (each step clipped to
[MIN_DT, one frame]: a stream stall counts as one frame, as the viewer shows it):
1. Anchors: the twin's answers, weighted by source (W_SOURCE: tracked > interpolated > predicted), times W_INVALID_REACH
   where the wearer's own arm does not reach the wrist, W_INSIDE_BODY where the target lay inside the robot and
   OFFPIC_W where a tracked hand's 2D wrist lies outside the picture (a cut-off hand's lift is a guess; still "seen").
2. Flips (keep_mask): the branch-consistent anchors are kept, by dynamic programming over the anchors (a jump over
   FLIP_RAD costs FLIP_S worth of tracked frames over two): an IK branch excursion shorter than FLIP_S is dropped, a
   branch change that lasts is kept and swung through, alternating branches keep the heavier one.
3. Arm: a joint-space Rauch-Tung-Striebel smoother (forward Kalman, backward pass: zero phase) over an ORDER-state
   integrator chain (position .. jerk, white snap Q_ARM). An anchor's variance is SIG_ARM^2 / min(weight, WCAP)
   (WCAP_REPAIR for body-repair anchors): the relax and repair boosts below cannot pin an anchor exactly. Gaps carry
   no anchor, only a prior (GAP_SIG) on the blend between the anchors around them (held, then eased over
   ARM_GAP_EASE_S), held past the ends;
   the T2's rest pose only where a side has no anchor at all. Huber re-weighting (HUBER_C sigma, HUBER_ITERS rounds)
   against branch outliers the DP kept. (Until 2026-11-23 the unseen right arm was also pulled toward the worker's
   mirrored left-arm posture, MIRROR_PRIOR; off: it snapped back when the hand reappeared.)
   Soft stop: where an arm is not seen (on off-picture tracked samples too it cost 34 px of right overlay p90 on
   66d945dd), its targets leave the last SOFT_BAND of each joint's range by 1 - confidence (anchor weight, Gaussian-smoothed over CONF_SIGMA_S). Where the smoothed arm would pass the speed
   limit or ARM_STEP_CAP, the samples within CLAMP_WIN_S (anchors and gap prior) weigh CLAMP_GAIN times less and it is smoothed again
   (CLAMP_ITERS); then every step is clamped (safety net, zero phase; quality: clamp_binding_frames).
4. Fingers (Wuji): every answer projected onto a human hand (fingers 2-5: DIP = HAND C x PIP with the fingertip kept,
   no hyperextension, abduction soft-limited and narrowed in a fist; thumb IP capped, its tip direction kept; every
   joint off its stops); predicted answers are not anchors. Gaps hold the hand (a grasp stays closed), then ease to the
   worker's own median posture mixed with a relaxed curl, never a flat hand; re-acquired anchors fade in. While the
   twin's held_objects says this hand holds a dish, the fingers close on its mesh (curled until each is CONTACT_M
   inside it, a squeeze, or touches a part thinner than that; the viewer hides the dish; thumb opposing), easing in and out over GRASP_EASE_S. Weighted Gaussian smoothing (LIMITS finger) with
   the speed clamp. The gripper's hinge: anchors, a slide easing to open in gaps, the same smoothing.
5. First person (camera-aware): the twin's answers put the palm on the hand as the camera (samples[].head, the viewer's)
   placed it, camera jitter included, so the track keeps to them: where the smoothed palm point lands over RELAX_PX
   from the answer's on that sample's picture, that answer's weight goes up RELAX_GAIN times and the arm is fitted
   again (RELAX_ROUNDS). Jitter of the estimated camera then moves the robot with the picture, not off the hand.
   Where the hand link turns over SPIN_DEG_S or the palm point moves over PALM_M_S, the samples within SPIN_WIN_S
   (doubling each round) weigh SPIN_GAIN times less and the arm is fitted again (SPIN_ROUNDS; once more after the body
   repair below, its anchors kept firm): no wrist twist, no flung hand, without a clamp. Where the arm ends up over PEN_OK_M inside the robot's body (MuJoCo,
   t2_arm_gpu.body_penetration), that sample becomes a heavy anchor (REPAIR_W) at the nearest clear kept answer within
   REPAIR_S, else halfway to rest, and the arm is fitted again (REPAIR_ROUNDS); what stays inside is counted (quality,
   demo_windows.penetration_frames).
6. Forward kinematics with the twin's own T2 (T2Arms.repose) at the smoothed trunk lean and yaw: bodies in the frame and
   link order of samples[].<side>.<set>.bodies (checked against the twin's own on anchors: quality.fk_check_m).
The trunk lean and yaw and the neck pitch (samples[].t2_head) keep the answers' own values (the arms were solved at
them), only their steps clamped (LIMITS trunk, neck: stream stalls).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "spatial" / "service")]  # worker_twin, t2_arm_gpu; twin_train

SCHEMA = "augur.twin-playback.v1"
FLIP_RAD, FLIP_S, FLIP_RATE = 0.6, 0.3, 2.0  # rad, s, rad/s
HOLD_S, EASE_S = 1.0, 1.0
W_SOURCE = {"tracked": 1.0, "phone": 1.0, "interpolated": 0.5, "predicted": 0.02}
# Arm smoother (council plan 2026-11-20, prototypes /data/local/council/kalman k6 and physics C1; tuned on twin 66d945dd
# only, ponytail: knobs): state order, snap noise, anchor sigma (rad), weight caps, gap prior sigma, Huber threshold.
# GAP_SIG 0.12 since 2026-11-23 (1.0 before): with the weak prior the jerk-order smoother carried the arm's momentum
# through a lost hand into its stops (dishes twin 1cda6d04, right arm 72.5-75.9 s: shoulder roll -0.6 -> -2.06 ->
# +2.06 -> 0.8 rad). At 0.12: worst gap 1.8 -> 0.73 rad off the straight blend, right jerk max 2357 -> 817 rad/s^3,
# palm_ok_share_tracked unchanged (0.738 / 0.737); 0.3 was between. The straight blend in gaps runs between anchors
# firmer than it (weight >= (SIG_ARM / GAP_SIG)^2: not predicted or off-picture ones), and the speed clamp loosens it.
ORDER, Q_ARM, SIG_ARM, WCAP, WCAP_REPAIR, GAP_SIG, HUBER_C, HUBER_ITERS = 4, 1e4, 0.05, 10.0, 100.0, 0.12, 4.0, 2
# CONF_SIGMA_S 0.5 since 2026-11-23 (0.08 before), and the mirrored-left prior off (MIRROR_PRIOR): on twin 1cda6d04 (w17)
# the right arm, unseen, was pulled to the left arm's mirrored posture and snapped back within ~0.1 s when the hand
# appeared (0.5 s: 2.5 rad, 72 s: 3.3 rad, 69 s: 2.9 rad of shoulder/elbow with the hand still). Off with 0.5 s: right
# idle-swing windows 18 -> 13, jerk p95 117 -> 110 rad/s^3, palm_ok_share_tracked 0.797 -> 0.792.
OFFPIC_W, SOFT_BAND, CONF_SIGMA_S = 0.1, 0.10, 0.5
MIRROR_PRIOR = False
CLAMP_GAIN, CLAMP_WIN_S, CLAMP_ITERS = 10.0, 0.15, 2
SPIN_DEG_S, PALM_M_S, SPIN_GAIN, SPIN_WIN_S, SPIN_ROUNDS = 330.0, 1.4, 10.0, 0.25, 4  # the council's bars: 360 deg/s, 1.5 m/s
MIRROR_CONF, MIRROR_SIG, MIRROR_CHECK_M = 0.7, 0.3, 0.005  # left samples the prior learns from; trust in the right's own target
# Finger prior (council fingers_wrist hz5): DIP/PIP ratio, thumb IP cap, abduction soft limit and fist narrowing, soft
# end share; gaps: hold, ease, grasp margin over the median curl, re-acquisition fade, relaxed share of the gap posture.
HAND = {"C": 0.70, "THUMB_IP_MAX": 1.1, "A": 0.28, "ABD_CLOSE": 0.4, "SOFT": 0.08, "HOLD_S": 1.0, "EASE_S": 1.5,
        "GRASP_MARGIN": 0.4, "XFADE_S": 0.3, "XFADE_W0": 0.15, "RELAX_MIX": 0.5}
RELAXED = np.array([0.35, 0.10, 0.20, 0.15] + [0.30, 0.0, 0.40, 0.28] * 4)  # a resting human hand (thumb, then MCP abd PIP DIP)
# CONTACT_M -0.008 since 2026-11-23 (0.004 before): the viewer no longer draws the held dishes (user's call), so a grasp
# squeezes 8 mm into the hidden mesh and reads as a firm grip, not fingers hovering short of it.
GRASP_EASE_S, GRASP_W, CONTACT_M, GRASP_NEAR_M, GRASP_STEPS, GRASP_CURL = 0.2, 5.0, -0.008, 0.015, 40, 1.45
W_INVALID_REACH, W_INSIDE_BODY, W_FILL = 0.3, 0.2, 0.02
# Per channel group: (smoothing cutoff Hz, speed rad/s, acceleration rad/s^2, jerk rad/s^3). Chosen, not measured on
# this worker (ponytail: knobs): a minimum-jerk reach of 1 rad in 0.5 s peaks at 3.8 rad/s, 23 rad/s^2, 480 rad/s^3,
# brisk everyday arm motion; 4 rad/s over one 30 fps frame is 0.13 rad, under the demo's 0.15 rad visible-pop bar.
# Fingers close faster (1.5 rad in 0.25 s: 11 rad/s). Cutoffs are high (5-6 Hz): in first person the twin's answers
# already sit on the hand through the camera as estimated, so the track keeps to them and only flips, steps and gaps
# are reworked. The trunk and neck keep the answers' own lean, yaw and pitch (the arms were solved at them: smoothing
# the trunk would move every hand off its picture), only their steps clamped (stream stalls). quality reports what
# the output reaches against these.
LIMITS = {"arm": (6.0, 4.0, 40.0, 800.0), "finger": (5.0, 8.0, 150.0, 4000.0), "grip": (6.0, 4.0, 60.0, 1500.0),
          "trunk": (15.0, 3.0, 30.0, 600.0), "neck": (15.0, 3.0, 30.0, 600.0)}
STEP_MAX_RAD, ARM_STEP_CAP = 0.15, 0.135  # the visible-pop bar for an arm joint between frames; the cap kept under it
MIN_DT, LIMIT_ITERS, LIMIT_GROW, SIGMA_MAX_X, SIGMA_AT_HALF_GAIN = 1 / 60, 4, 3, 4.0, 0.1874
RELAX_PX, RELAX_GAIN, RELAX_ROUNDS, REPAIR_ROUNDS, REPAIR_S, REPAIR_W = 8.0, 10.0, 3, 4, 0.5, 1000.0
REACH_OK_M, PEN_OK_M, PALM_OK_DEG, PX_BUDGET = 0.02, 0.01, 20.0, 25.0  # PX_BUDGET: px a sample may add over the raw answer
WINDOW_S, WINDOW_STEP_S, WINDOW_STALL_S, WINDOWS = (20, 30, 45, 60), 1.0, 0.5, 5
PALM_JOINT = 9  # middleMCP: the T2 palm's target


def frame_time(t) -> tuple[np.ndarray, float]:
    """(time with every step clipped to [MIN_DT, one frame], one frame = the median step)."""
    t = np.asarray(t, float)
    if len(t) < 2:
        return t.copy(), 1 / 30
    dt = np.diff(t)
    h = max(float(np.median(dt)), MIN_DT)
    return np.r_[0.0, np.cumsum(np.clip(dt, MIN_DT, h))], h


def derivs(te, x):
    """Speed, acceleration and jerk (rows: pairs, triples, quads of samples) by finite differences on times te."""
    x = np.asarray(x, float).reshape(len(te), -1)
    v = np.diff(x, axis=0) / np.diff(te)[:, None]
    tm = (te[1:] + te[:-1]) / 2
    a = np.diff(v, axis=0) / np.diff(tm)[:, None]
    ta = (tm[1:] + tm[:-1]) / 2
    return v, a, np.diff(a, axis=0) / np.diff(ta)[:, None]


def over_limits(te, x, vmax, amax, jmax, margin=1.0) -> np.ndarray:
    """Per sample: whether a speed, acceleration or jerk touching it is over margin x its limit (any channel)."""
    flag = np.zeros(len(te), bool)
    for k, (d, lim) in enumerate(zip(derivs(te, x), (vmax, amax, jmax))):
        bad = (np.abs(d) > margin * lim).any(axis=1)
        for s in range(k + 2):
            flag[s:s + len(bad)] |= bad
    return flag


def kernel_smooth(te, r, w, sigma) -> np.ndarray:
    """Weighted Gaussian smoothing on times te, zero phase: each output a convex combination of the inputs within 4
    sigma (so it never overshoots them, unlike a spline or Whittaker fit whose free polynomials ring through gaps).
    sigma: a number or one per output sample (s)."""
    n, r = len(te), np.asarray(r, float).reshape(len(te), -1)
    sigma = np.broadcast_to(np.asarray(sigma, float), (n,))
    num, den = np.zeros_like(r), np.zeros(n)
    for off in range(-int(math.ceil(4 * sigma.max() / MIN_DT)), int(math.ceil(4 * sigma.max() / MIN_DT)) + 1):
        i = np.arange(max(0, -off), min(n, n - off))
        k = w[i + off] * np.exp(-0.5 * ((te[i + off] - te[i]) / sigma[i]) ** 2)
        num[i] += k[:, None] * r[i + off]
        den[i] += k
    return num / den[:, None]


def clamp_steps(x, cap) -> np.ndarray:
    """x (N, d) with each step k -> k+1 scaled down, all channels together, until every channel moves at most cap[k]:
    the mean of a forward and a backward pass, both within the caps, so it is too (and zero phase)."""
    x, cap = np.asarray(x, float), np.broadcast_to(np.asarray(cap, float).reshape(len(x) - 1, -1), (len(x) - 1, x.shape[1]))

    def one(y, c):
        y = y.copy()
        for i in range(1, len(y)):
            step = y[i] - y[i - 1]
            big = np.abs(step) > c[i - 1]
            if big.any():
                y[i] = y[i - 1] + step * float(np.min(c[i - 1][big] / np.abs(step[big])))
        return y

    return (one(x, cap) + one(x[::-1], cap[::-1])[::-1]) / 2 if len(x) > 1 else x.copy()


def fit(te, h, r, w, group, lo=None, hi=None) -> np.ndarray:
    """r (N, d) smoothed for `group` (LIMITS) within [lo, hi]: weighted Gaussian at the group's cutoff, its width doubled
    (up to SIGMA_MAX_X times) around samples whose acceleration or jerk is over the limit, then every step clamped to the
    speed limit over that step and smoothed once more at half the width (which keeps the steps within the clamp)."""
    fc, vmax, amax, jmax = LIMITS[group]
    base = SIGMA_AT_HALF_GAIN / fc  # a Gaussian's gain is one half at 0.187 / sigma
    r = np.asarray(r, float).reshape(len(te), -1)
    if lo is not None:
        r = np.clip(r, lo, hi)
    sigma = np.full(len(te), base)
    for _ in range(LIMIT_ITERS):
        x = kernel_smooth(te, r, w, sigma)
        bad = over_limits(te, x, np.inf, amax, jmax)
        if not bad.any() or sigma[bad].min() >= SIGMA_MAX_X * base:
            break
        grow = np.convolve(bad, np.ones(2 * LIMIT_GROW + 1), "same") > 0
        sigma[grow] = np.minimum(sigma[grow] * 2.0, SIGMA_MAX_X * base)
    if len(x) > 1:
        cap = vmax * np.diff(te)[:, None]
        if group == "arm":  # at any frame rate: 4 rad/s over a 24 fps frame would be 0.167 rad
            cap = np.minimum(cap, ARM_STEP_CAP)
        x = clamp_steps(kernel_smooth(te, clamp_steps(x, cap), w, sigma / 2), cap)
    return np.clip(x, lo, hi) if lo is not None else x


def keep_mask(te, h, idx, values, weights) -> np.ndarray:
    """Anchors kept: the subsequence with the most anchor weight less a cost per jump (consecutive kept anchors under
    HOLD_S apart whose step on some channel is over FLIP_RAD + FLIP_RATE x their time apart), by dynamic programming.
    A jump costs FLIP_S / (2 frames) of tracked weight, so an excursion onto another IK branch lighter than FLIP_S of
    tracked frames (it pays two jumps) is dropped, a branch change that lasts pays once and stays, and where the answers
    alternate between two branches the heavier consistent one is kept (a per-joint median there is neither branch)."""
    m, tt = len(idx), te[idx]
    if m == 0:
        return np.zeros(0, bool)
    cost = FLIP_S / (2 * h)
    best, back = np.zeros(m), np.full(m, -1)
    far_best, far_arg, ptr = 0.0, -1, 0  # the best path ending HOLD_S or more before: no jump cost from there
    for j in range(m):
        while ptr < j and tt[j] - tt[ptr] > HOLD_S:
            if best[ptr] > far_best:
                far_best, far_arg = best[ptr], ptr
            ptr += 1
        lead, arg = far_best, far_arg
        if ptr < j:
            near = best[ptr:j] - cost * (np.abs(values[ptr:j] - values[j]).max(axis=1) > FLIP_RAD + FLIP_RATE * (tt[j] - tt[ptr:j]))
            k = int(np.argmax(near))
            if near[k] > lead:
                lead, arg = near[k], ptr + k
        best[j], back[j] = weights[j] + lead, arg
    keep, j = np.zeros(m, bool), int(np.argmax(best))
    while j >= 0:
        keep[j], j = True, back[j]
    return keep


def fill(te, idx, values, weights, rest) -> tuple[np.ndarray, np.ndarray]:
    """(target (N, d), weight (N,)) on every sample: anchors as given; elsewhere a slide from the anchor before to the one
    after, eased to `rest` once HOLD_S from both (EASE_S, smoothstep), at weight W_FILL. No anchor at all: rest."""
    n, rest = len(te), np.asarray(rest, float)
    if len(idx) == 0:
        return np.tile(rest, (n, 1)), np.full(n, W_FILL)
    after = np.searchsorted(idx, np.arange(n), "left")
    nxt, prv = np.minimum(after, len(idx) - 1), np.maximum(after - 1, 0)
    has_n, has_p = after < len(idx), after > 0
    ta, tb = np.where(has_p, te[idx[prv]], -np.inf), np.where(has_n, te[idx[nxt]], np.inf)
    with np.errstate(invalid="ignore"):  # inf - inf where a side has no anchor: not used there
        frac = np.where(has_p & has_n, (te - ta) / np.maximum(tb - ta, 1e-9), np.where(has_p, 0.0, 1.0))
    base = values[prv] + frac[:, None] * (values[nxt] - values[prv])
    s = np.clip((np.minimum(te - ta, tb - te) - HOLD_S) / EASE_S, 0.0, 1.0)
    rho = (s * s * (3 - 2 * s))[:, None]
    r, w = (1 - rho) * base + rho * rest, np.full(n, W_FILL)
    r[idx], w[idx] = values, weights
    return r, w


# Unseen hand (2026-11-23, user: at 39 s of 1cda6d04 the right arm kept moving with the hand out of the picture): in a
# gap the arm holds where the hand was last seen and eases (smoothstep) to where it is seen next over the last
# ARM_GAP_EASE_S of frame time, longer where the arm has far to go (its largest joint change at ARM_GAP_SPEED rad/s),
# the whole gap at most: not a straight blend across the picture.
ARM_GAP_EASE_S, ARM_GAP_SPEED = 1.0, 1.5


def blend(te, idx, values, ease=None) -> np.ndarray:
    """On every sample the blend between the anchors before and after (held past the first and last): straight, or with
    ease (s) held at the one before and eased (smoothstep) to the one after over the last `ease` of the gap."""
    after = np.searchsorted(idx, np.arange(len(te)), "left")
    nxt, prv = np.minimum(after, len(idx) - 1), np.maximum(after - 1, 0)
    ta, tb = te[idx[prv]], te[idx[nxt]]
    if ease:
        need = np.abs(values[nxt] - values[prv]).max(axis=1) / ARM_GAP_SPEED
        e = np.minimum(np.maximum(ease, need), np.maximum(tb - ta, 1e-9))
        u = np.clip((te - (tb - e)) / e, 0.0, 1.0)
        frac = np.where((after > 0) & (after < len(idx)), u * u * (3 - 2 * u), np.where(after > 0, 0.0, 1.0))
    else:
        frac = np.where((after > 0) & (after < len(idx)), (te - ta) / np.maximum(tb - ta, 1e-9), np.where(after > 0, 0.0, 1.0))
    return values[prv] + frac[:, None] * (values[nxt] - values[prv])


def fq(dt, q, m):
    """Transition and white-noise covariance of an m-state integrator chain over dt (m=4: constant jerk, white snap q)."""
    f = math.factorial
    F = np.array([[dt ** (j - i) / f(j - i) if j >= i else 0.0 for j in range(m)] for i in range(m)])
    Q = np.array([[q * dt ** (2 * m - 1 - i - j) / ((2 * m - 1 - i - j) * f(m - 1 - i) * f(m - 1 - j)) for j in range(m)] for i in range(m)])
    return F, Q


def rts(te, z, R, q, m=ORDER) -> np.ndarray:
    """Rauch-Tung-Striebel smoother, channels independent and batched: z (N, d) measured with variance R (N, d) on times
    te, an m-state integrator chain with white noise q on its last derivative. The smoothed positions (N, d)."""
    n, d = z.shape
    x = np.zeros((d, m))
    x[:, 0] = z[0]
    P = np.tile(np.diag([1.0, 4.0, 100.0, 1e4][:m]), (d, 1, 1))
    xf, Pf, xp, Pp, Fs = np.zeros((n, d, m)), np.zeros((n, d, m, m)), np.zeros((n, d, m)), np.zeros((n, d, m, m)), np.zeros((n, m, m))
    cache = {}  # frame steps repeat (one frame, MIN_DT): the same F, Q
    for k in range(n):
        if k:
            dt = round(float(te[k] - te[k - 1]), 9)
            F, Q = cache[dt] if dt in cache else cache.setdefault(dt, fq(dt, q, m))
            x, P, Fs[k] = x @ F.T, F @ P @ F.T + Q, F
        xp[k], Pp[k] = x, P
        S = P[:, 0, 0] + R[k]
        K = P[:, :, 0] / S[:, None]
        x = x + K * (z[k] - x[:, 0])[:, None]
        P = P - K[:, :, None] * P[:, 0, :][:, None, :]
        xf[k], Pf[k] = x, P
    xs = xf.copy()
    for k in range(n - 2, -1, -1):
        C = Pf[k] @ Fs[k + 1].T @ np.linalg.inv(Pp[k + 1])
        xs[k] = xf[k] + np.einsum("dij,dj->di", C, xs[k + 1] - xp[k + 1])
    return xs[:, :, 0]


def near(te, mask, win) -> np.ndarray:
    """Samples within win (s, frame time) of any sample in mask."""
    hits = te[np.asarray(mask, bool)]
    if not len(hits):
        return np.zeros(len(te), bool)
    k = np.clip(np.searchsorted(hits, te), 1, len(hits) - 1) if len(hits) > 1 else np.zeros(len(te), int)
    return np.minimum(np.abs(te - hits[k]), np.abs(te - hits[np.maximum(k - 1, 0)])) <= win


def arm_fit(te, r, w, wcap, lo, hi, inflate=None) -> tuple[np.ndarray, int]:
    """(arm joints (N, 7), clamp-binding steps left) by the RTS smoother: anchors (w > 0) at SIG_ARM^2 / min(w, wcap),
    the rest at GAP_SIG^2 on r (the gap prior), all times `inflate`; Huber re-weighting; then where a step would pass
    the speed limit or ARM_STEP_CAP, nearby samples (anchors and gap prior) inflated CLAMP_GAIN times and smoothed again; the hard clamp last."""
    r = np.clip(np.asarray(r, float).reshape(len(te), -1), lo, hi)
    anchor = np.asarray(w) > 0
    var = np.where(anchor, SIG_ARM ** 2 / np.maximum(np.minimum(w, wcap), 1e-9), GAP_SIG ** 2) * (1.0 if inflate is None else inflate)
    R = var[:, None] * np.ones(r.shape[1])
    for k in range(HUBER_ITERS + 1):
        x = rts(te, r, R, Q_ARM)
        u = np.abs(r - x) / np.sqrt(R)
        bad = anchor[:, None] & (u > HUBER_C)
        if k == HUBER_ITERS or not bad.any():
            break
        R = np.where(bad, R * u / HUBER_C, R)
    cap = np.minimum(LIMITS["arm"][1] * np.diff(te), ARM_STEP_CAP)[:, None] if len(te) > 1 else np.zeros((0, 1))
    binding = lambda y: (np.abs(np.diff(np.clip(y, lo, hi), axis=0)) > cap).any(axis=1)  # noqa: E731
    for _ in range(CLAMP_ITERS):
        b = binding(x)
        if not b.any():
            break
        R[near(te, np.r_[b, False] | np.r_[False, b], CLAMP_WIN_S)] *= CLAMP_GAIN  # gap samples too: the gap prior is firm
        x = rts(te, r, R, Q_ARM)
    left = int(binding(x).sum()) if len(te) > 1 else 0
    x = np.clip(x, lo, hi)
    return (np.clip(clamp_steps(x, cap), lo, hi) if len(te) > 1 else x), left


def confidence(te, w) -> np.ndarray:
    """Per sample how far it is seen: anchor weight in [0, 1], Gaussian-smoothed over CONF_SIGMA_S (ramps over ~1 s)."""
    c = np.clip(np.asarray(w, float), 0.0, 1.0)
    return np.clip(kernel_smooth(te, c, np.ones(len(te)), CONF_SIGMA_S)[:, 0], 0.0, 1.0)


def soft(x, lo, hi, frac):
    """Squash into [lo, hi] smoothly: identity in the middle, tanh in the last `frac` of the range at each end."""
    m = frac * (np.asarray(hi) - np.asarray(lo))
    a, b = lo + m, hi - m
    return np.where(x > b, b + m * np.tanh((x - b) / m), np.where(x < a, a - m * np.tanh((a - x) / m), x))


def chain(L, angles):
    """Planar tip (complex) of a straight-at-zero chain: segment lengths L, cumulative joint angles."""
    return sum(seg * np.exp(1j * a) for seg, a in zip(L, angles))


def finger_prior(v, f, lo, hi, L) -> np.ndarray:
    """Finger f (0 thumb .. 4 little) answers v (m, 4; robot.hand.joints order) on a human hand, the fingertip kept
    where the retarget put it (planar flexion chain, the hand's own link lengths L) where the ranges allow: fingers
    2-5 DIP = C x PIP (PIP from the tip's distance, MCP from its direction), MCP >= -0.1, PIP and DIP >= 0, abduction
    soft-limited and narrowed up to ABD_CLOSE as the MCP flexes; thumb IP capped to [-0.05, THUMB_IP_MAX], its MCP
    re-aimed to keep the tip's direction. Every joint then squashed off its stops (SOFT)."""
    v = np.array(v, float).reshape(-1, 4)
    if f == 0:
        tip = chain(L[1:], [v[:, 2], v[:, 2] + v[:, 3]])
        v[:, 3] = np.clip(v[:, 3], -0.05, HAND["THUMB_IP_MAX"])
        v[:, 2] = np.angle(tip) - np.angle(chain(L[1:], [0 * v[:, 3], v[:, 3]]))
    else:
        c = HAND["C"]
        tip = chain(L, [v[:, 0], v[:, 0] + v[:, 2], v[:, 0] + v[:, 2] + v[:, 3]])
        g = np.linspace(0.0, hi[2], 400)
        p = np.interp(-np.abs(tip), -np.abs(chain(L, [0 * g, g, (1 + c) * g])), g)  # the reach shrinks as PIP flexes
        v[:, 2], v[:, 3] = p, c * p
        v[:, 0] = np.maximum(np.angle(tip) - np.angle(chain(L, [0 * p, p, (1 + c) * p])), -0.1)
        v[:, 1] = HAND["A"] * np.tanh(v[:, 1] / HAND["A"]) * (1 - HAND["ABD_CLOSE"] * np.clip(v[:, 0] / 1.4, 0, 1))
    return np.column_stack([soft(np.clip(v[:, k], lo[k], hi[k]), lo[k], hi[k], HAND["SOFT"]) for k in range(4)])


def hand_fill(te, idx, values, weights, tracked, rest) -> tuple[np.ndarray, np.ndarray]:
    """One finger's (target, weight) on every sample: anchors as given, the first XFADE_S after a gap of 0.3 s or more
    fading in from XFADE_W0; a gap holds the hand, then eases (EASE_S after HOLD_S, smoothstep) to `rest` (the worker's
    median mixed with a relaxed curl), but a grasp (curl over the median + GRASP_MARGIN) stays closed through it."""
    n = len(te)
    if len(idx) == 0:
        return np.tile(rest, (n, 1)), np.full(n, W_FILL)
    weights, tt = np.array(weights, float), te[idx]
    gap_before, start = np.r_[np.inf, np.diff(tt)], None
    for m in range(len(idx)):
        if gap_before[m] >= 0.3:
            start = tt[m]
        if start is not None and tt[m] - start < HAND["XFADE_S"]:
            u = (tt[m] - start) / HAND["XFADE_S"]
            weights[m] *= HAND["XFADE_W0"] + (1 - HAND["XFADE_W0"]) * u * u * (3 - 2 * u)
    after = np.searchsorted(idx, np.arange(n), "left")
    nxt, prv = np.minimum(after, len(idx) - 1), np.maximum(after - 1, 0)
    has_n, has_p = after < len(idx), after > 0
    ta, tb = np.where(has_p, te[idx[prv]], -np.inf), np.where(has_n, te[idx[nxt]], np.inf)
    curl = lambda x: x[..., 0] + x[..., 2] + x[..., 3]  # noqa: E731
    med = np.median(values[tracked], axis=0) if tracked.sum() >= 10 else rest
    grasp_p, grasp_n = has_p & (curl(values[prv]) > curl(med) + HAND["GRASP_MARGIN"]), has_n & (curl(values[nxt]) > curl(med) + HAND["GRASP_MARGIN"])
    goal = np.where(grasp_p[:, None], values[prv], np.where(grasp_n[:, None], values[nxt], rest))
    s = np.clip((np.minimum(te - ta, tb - te) - HAND["HOLD_S"]) / HAND["EASE_S"], 0.0, 1.0)
    rho = (s * s * (3 - 2 * s))[:, None]
    r, w = (1 - rho) * blend(te, idx, values) + rho * goal, np.full(n, W_FILL)
    r[idx], w[idx] = values, weights
    return r, w


# Grip lock (2026-11-23, user: once the robot grips something its fingers must not get noisy and move about until the
# item is about to be placed). Where no held_objects says so, a grip is read off the hand's own answers: the mean MCP
# and PIP flexion of fingers 2-5 on seen samples, Gaussian-smoothed over GRIP_SMOOTH_S; a grip starts where it rises
# over GRIP_ON of the way from the run's median to its p90 and ends where it falls back under GRIP_OFF of that way
# (hysteresis), lasting GRIP_MIN_S at least. Inside, each finger's target is its median posture over the grip, at
# GRASP_W, easing in and out over GRASP_EASE_S (as a held dish). ponytail: thresholds chosen, not fitted.
# A grip also ends at a gap in the seen samples over GRIP_GAP_S (the hand unseen: not held through), and GRIP_MIN_S
# counts seen time only.
GRIP_SMOOTH_S, GRIP_ON, GRIP_OFF, GRIP_MIN_S, GRIP_GAP_S = 0.3, 0.6, 0.25, 0.6, 0.5


def grips(t, idx, curl, seen) -> list[tuple[float, float]]:
    """(start, end) times where the hand grips (GRIP_*), from per-answer curl at samples idx (seen: tracked)."""
    ii, cv = idx[seen], curl[seen]
    if len(ii) < 20:
        return []
    tt_ = t[ii]
    sm = np.array([np.average(cv, weights=np.exp(-0.5 * ((tt_ - x) / GRIP_SMOOTH_S) ** 2)) for x in tt_])
    med, hi = np.median(sm), np.percentile(sm, 90)
    if hi - med < 0.1:  # the hand hardly closes in this run
        return []
    on, off = med + GRIP_ON * (hi - med), med + GRIP_OFF * (hi - med)
    out, start, prev, seen_s = [], None, None, 0.0
    for x, v in zip(tt_, sm):
        if start is not None and x - prev > GRIP_GAP_S:  # unseen for a while: the grip ends where last seen
            out.append((start, prev, seen_s))
            start = None
        if start is None and v >= on:
            start, seen_s = x, 0.0
        elif start is not None and v < off:
            out.append((start, x, seen_s))
            start = None
        elif start is not None:
            seen_s += x - prev
        prev = x
    if start is not None:
        out.append((start, tt_[-1], seen_s))
    return [(a, b) for a, b, s_ in out if s_ >= GRIP_MIN_S]


def hold_share(t, holds) -> np.ndarray:
    """Per sample how far the hand is closed on a held object: 1 from grasp_s to release_s, smoothstep over
    GRASP_EASE_S before the grasp and after the release."""
    a = np.zeros(len(t))
    for g, rel in holds:
        u = np.clip(np.minimum((t - (g - GRASP_EASE_S)) / GRASP_EASE_S, ((rel + GRASP_EASE_S) - t) / GRASP_EASE_S), 0.0, 1.0)
        a = np.maximum(a, u * u * (3 - 2 * u))
    return a


def mirror_map(prior, q) -> np.ndarray:
    """The most likely arm posture (N, 7) under the prior (mean, covariance) given targets q seen with sigma MIRROR_SIG."""
    mu, cov = prior
    K = cov @ np.linalg.inv(cov + MIRROR_SIG ** 2 * np.eye(len(mu)))
    return mu + (np.asarray(q, float) - mu) @ K.T


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def to_worker(a, scale):
    """Augur frame (+X forward, +Y up, +Z right; robot metres, as bodies) -> worker frame (REP-103, worker metres)."""
    a = np.asarray(a, float)
    return scale * np.stack([a[..., 0], -a[..., 2], a[..., 1]], axis=-1)


def pixels(c, k, dist) -> np.ndarray:
    """Cam-frame (OpenCV) points (..., 3) -> picture pixels (..., 2) through the twin's lens (k1 k2 p1 p2 when it has
    them); NaN behind the camera."""
    c = np.asarray(c, float)
    z = np.where(c[..., 2] > 0.02, c[..., 2], np.nan)
    x, y = c[..., 0] / z, c[..., 1] / z
    if dist is not None:
        k1, k2, p1, p2 = (list(dist) + [0.0] * 4)[:4]
        r2 = x * x + y * y
        rad = 1 + k1 * r2 + k2 * r2 * r2
        x, y = x * rad + 2 * p1 * x * y + p2 * (r2 + 2 * x * x), y * rad + p1 * (r2 + 2 * y * y) + 2 * p2 * x * y
    return np.stack([k[0][0] * x + k[0][2], k[1][1] * y + k[1][2]], axis=-1)


def angle_deg(a, b, either_way=False):
    c = np.sum(unit(a) * unit(b), axis=-1)
    return np.degrees(np.arccos(np.clip(np.abs(c) if either_way else c, -1.0, 1.0)))


class Robot:
    """One end-effector set of the twin's T2 (worker_twin.T2Arms) as this pass uses it: ranges, rest, posing."""

    def __init__(self, arms):
        import t2_arm_gpu  # body_penetration: MuJoCo, as the twin measures it

        self.arms, self.hand, self.pen = arms, arms.tool == "hand", t2_arm_gpu.body_penetration
        self.wrist = False  # the twin's robot.ik_solver.retarget is "wrist" (set by build): targets() as worker_twin's
        mj, m = arms.mj, arms.task.m
        self.range = {s: m.jnt_range[[mj.mj_name2id(m, mj.mjtObj.mjOBJ_JOINT, n) for n in arms.joint_names[s]]].T for s in ("left", "right")}
        if self.hand:
            fingers = {s: arms.palm[s]["fingers"] for s in ("left", "right")}
            self.extra_range = {s: np.concatenate([fingers[s][f]["range"] for f in range(1, 6)]).T for s in fingers}
            self.extra_rest = {s: np.clip(arms.hand.qpos0[np.concatenate([fingers[s][f]["qadr"] for f in range(1, 6)])], *self.extra_range[s])
                               for s in fingers}
            self.tips = {s: np.array([fingers[s][f]["tip"] for f in range(1, 6)]) for s in fingers}
            self.link4 = [arms.body_names.index(f"finger{f}_link4") for f in range(1, 6)]
            self.link3 = [arms.body_names.index(f"finger{f}_link3") for f in range(1, 6)]
            self.bases = [arms.body_names.index(n) for n in ("finger3_link1", "finger2_link1", "finger5_link1")]
            self.fadr = {s: np.concatenate([fingers[s][f]["qadr"] for f in range(1, 6)]) for s in fingers}
            hd = arms.hand_d  # flexion-chain lengths at the hand's zero pose: link1 -> link3, link3 -> link4, link4 -> tip
            hd.qpos[:] = arms.hand.qpos0
            mj.mj_kinematics(arms.hand, hd)
            self.L = {s: [[float(np.linalg.norm(hd.xpos[fg["links"][1]] - hd.xpos[fg["links"][0]])), float(np.linalg.norm(hd.xpos[fg["links"][2]] - hd.xpos[fg["links"][1]])),
                           float(np.linalg.norm(fg["tip"]))] for fg in (fingers[s][f] for f in range(1, 6))] for s in fingers}
        else:
            self.extra_range = {s: tuple(np.array([v]) for v in sorted((0.0, arms.shut))) for s in ("left", "right")}
            self.extra_rest = {s: np.array([0.0]) for s in ("left", "right")}

    def _set(self, side, lean, yaw, q, extra, hand_model=True) -> None:
        """T2Arms.repose's posing without its overlap check (a MuJoCo collision pass this does not use, ~3x the cost):
        trunk lean and yaw, the gripper's site at its opening, the arm in ik_data, then (hand_model) the end-effector
        model's root, arm and fingers or hinges in hand_d, positions not yet computed there."""
        arms = self.arms
        mj, m, site, ik = arms.mj, arms.task.m, arms.site[side], arms.task.ik_data
        arms.yaw = float(yaw)
        arms._lean(float(lean))
        if not self.hand:
            m.site_pos[site] = [np.interp(float(extra[0]), arms.q_grid, arms.table[side][1][:, i]) for i in range(3)]
        ik.qpos[:] = arms.task.d.qpos
        ik.qpos[arms.robot.qadr(arms.joint_names[side])] = q
        mj.mj_kinematics(m, ik)
        if hand_model:
            hd = arms.hand_d
            hd.qpos[:] = arms.hand.qpos0
            hd.qpos[arms.copy[0]] = ik.qpos[arms.copy[1]]
            adr = np.concatenate([arms.palm[side]["fingers"][f]["qadr"] for f in range(1, 6)]) if self.hand else arms.hinges[side]
            hd.qpos[adr] = extra if self.hand else float(extra[0])

    def site(self, side, lean, yaw, q, extra) -> np.ndarray:
        """The site point (worker m) only: kinematics, no collisions."""
        self._set(side, lean, yaw, q, extra, hand_model=False)
        return self.arms.task.ik_data.site_xpos[self.arms.site[side]] * self.arms.scale

    def hand_motion(self, side, lean, yaw, q, extra) -> tuple[np.ndarray, np.ndarray]:
        """Per sample the wrist roll link's rotation (N, 3, 3; the hand the viewer turns) and the site point (N, 3;
        worker m): kinematics only."""
        arms = self.arms
        b = arms.mj.mj_name2id(arms.task.m, arms.mj.mjtObj.mjOBJ_BODY, f"{side}_wrist_roll_link")
        rot, p = np.zeros((len(q), 3, 3)), np.zeros((len(q), 3))
        for i in range(len(q)):
            self._set(side, lean[i], yaw[i], q[i], extra[i], hand_model=False)
            rot[i], p[i] = arms.task.ik_data.xmat[b].reshape(3, 3), arms.task.ik_data.site_xpos[arms.site[side]] * arms.scale
        return rot, p

    def bodies_fast(self, side, lean, yaw, q, extra) -> np.ndarray:
        """Bodies as pose() gives them, kinematics only (no penetration pass)."""
        self._set(side, lean, yaw, q, extra)
        self.arms.mj.mj_kinematics(self.arms.hand, self.arms.hand_d)
        return np.array(self.arms._poses(self.arms.hand_d, self.arms.bodies[side]), float)

    def hand_points(self, side, bodies, link) -> np.ndarray:
        """(..., 5 fingers, 3, 3): each finger's link3 and link4 origins and its tip, in body `link`'s frame (robot m)."""
        b = np.asarray(bodies, float)
        rot = lambda x: Rotation.from_quat(x.reshape(-1, 4)).as_matrix().reshape(x.shape[:-1] + (3, 3))  # noqa: E731
        l4 = b[..., self.link4, :]
        tips = l4[..., :3] + np.einsum("...ij,...j->...i", rot(l4[..., 3:]), self.tips[side])
        pts = np.stack([b[..., self.link3, :3], l4[..., :3], tips], axis=-2)
        base = b[..., link, :]
        return np.einsum("...ji,...fkj->...fki", rot(base[..., 3:]), pts - base[..., None, None, :3])

    def pose(self, side, lean, yaw, q, extra) -> dict:
        """The robot posed as T2Arms.repose poses it: bodies, its site point (worker m) and axes, and how deep the arm and
        hand are in the body (t2_arm_gpu.body_penetration, which runs the end-effector model's kinematics and contacts)."""
        arms = self.arms
        self._set(side, lean, yaw, q, extra)
        ik, site = arms.task.ik_data, arms.site[side]
        pen = self.pen(arms, side, rounded=False)
        return {"bodies": np.array(arms._poses(arms.hand_d, arms.bodies[side]), float), "site_w": ik.site_xpos[site] * arms.scale,
                "axes": ik.site_xmat[site].reshape(3, 3).copy(), "pen": pen}

    def keypoints_w(self, side, bodies) -> np.ndarray:
        """twin_train's video keypoints (worker m) from `bodies`: the palm point (finger3_link1), the index and little
        bases (finger2_link1, finger5_link1), then the five tips (link4 poses and each tip in its link's frame)."""
        b = np.asarray(bodies, float)
        tips = b[self.link4]
        tips = tips[:, :3] + np.einsum("nij,nj->ni", Rotation.from_quat(tips[:, 3:]).as_matrix(), self.tips[side])
        return to_worker(np.vstack([b[self.bases, :3], tips]), self.arms.scale)

    def arm_vs_arm(self, lean, yaw, qs, extras) -> float:
        """Deepest overlap (worker m) between the left and right arms (shoulder down, hands or grippers), both posed."""
        arms = self.arms
        mj, hand, hd, task = arms.mj, arms.hand, arms.hand_d, arms.task
        arms.yaw = float(yaw)
        arms._lean(float(lean))
        ik = task.ik_data
        ik.qpos[:] = task.d.qpos
        for side in ("left", "right"):
            ik.qpos[arms.robot.qadr(arms.joint_names[side])] = qs[side]
        hd.qpos[:] = hand.qpos0
        hd.qpos[arms.copy[0]] = ik.qpos[arms.copy[1]]
        for side in ("left", "right"):
            adr = np.concatenate([arms.palm[side]["fingers"][f]["qadr"] for f in range(1, 6)]) if self.hand else arms.hinges[side]
            hd.qpos[adr] = extras[side] if self.hand else float(extras[side][0])
        if not hasattr(self, "_limbs"):
            root = lambda s: mj.mj_name2id(hand, mj.mjtObj.mjOBJ_BODY, f"{s}_shoulder_pitch_link")  # noqa: E731
            self._limbs = [np.array([arms._under(hand, b, root(s)) for b in range(hand.nbody)]) for s in ("left", "right")]
        mj.mj_fwdPosition(hand, hd)
        left, right = self._limbs
        b1, b2 = hand.geom_bodyid[hd.contact.geom1[:hd.ncon]], hand.geom_bodyid[hd.contact.geom2[:hd.ncon]]
        sel = (left[b1] & right[b2]) | (right[b1] & left[b2])
        return max(0.0, -float(hd.contact.dist[:hd.ncon][sel].min())) * arms.scale if sel.any() else 0.0


def in_picture(samples, side, lens) -> np.ndarray:
    """Per sample: the hand's 2D wrist (joints_2d[0]) lies inside the picture (lens.image_size); True without one."""
    w, h = (lens.get("image_size") or [math.inf, math.inf])[:2]
    out = np.ones(len(samples), bool)
    for i, s in enumerate(samples):
        p = ((s[side] or {}).get("joints_2d") or [None])[0]
        if p:
            out[i] = 0 <= p[0] < w and 0 <= p[1] < h
    return out


def mirror_prior(robot, key, samples, lens, log=print) -> dict | None:
    """The worker's own left arm as a posture prior for the right: the joint signs that mirror a left posture onto the
    right (searched over all 2^7, checked by forward kinematics: every right arm link, shoulder to wrist roll, and the
    palm or grasp site at the left's reflected across the sagittal plane, relative to each shoulder), and the mean and covariance of the confidently tracked left answers
    (source tracked, confidence >= MIRROR_CONF, wrist in the picture, reachable, not inside the body) so mirrored."""
    pic = in_picture(samples, "left", lens)
    qs = np.array([s["left"][key]["q"] for i, s in enumerate(samples) if (s["left"] or {}).get(key) and pic[i]
                   and s["left"].get("source") in ("tracked", "phone") and (s["left"].get("confidence") or 0) >= MIRROR_CONF
                   and not str(s["left"][key].get("kind", "")).endswith("invalid_reach") and not s["left"][key].get("target_inside_body")], float)
    if len(qs) < 50:
        return None
    test = qs[:: max(1, len(qs) // 12)][:12]
    arms = robot.arms
    arm_links = arms.body_names.index("wrist_roll_link") + 1  # shoulder to wrist: the end effectors need not be mirror images

    def rel(side, q):  # the arm links and the palm (grasp) site, off the roll axis, relative to the shoulder (Augur, robot m)
        b = robot.bodies_fast(side, 0.0, 0.0, q, robot.extra_rest[side])
        return np.vstack([b[:arm_links, :3], arms.rs.to_augur(arms.task.ik_data.site_xpos[arms.site[side]], 0.0)]) - b[0, :3]
    ref = np.array([rel("left", q) for q in test]) * [1.0, 1.0, -1.0]  # Augur +Z right: the sagittal mirror negates z
    best = (np.inf, None)
    for k in range(128):
        sign = np.array([-1.0 if k >> j & 1 else 1.0 for j in range(7)])
        err = max(float(np.abs(rel("right", sign * q) - r).max()) for q, r in zip(test, ref))
        best = min(best, (err, tuple(sign)), key=lambda x: x[0])
    err, sign = best[0], np.array(best[1])
    if err > MIRROR_CHECK_M:
        log(f"  {key}: no joint signs mirror the left arm onto the right (best {err * 1000:.1f} mm): no mirror prior")
        return None
    lo, hi = robot.range["right"]
    m = np.clip(qs * sign, lo, hi)
    return {"mean": m.mean(axis=0), "cov": np.cov(m.T) + 1e-4 * np.eye(7), "sign": sign, "check_m": err, "samples": len(qs)}


def mesh_gap(tris, pts) -> np.ndarray:
    """Signed distance (m) of points (..., 3) to a closed triangle mesh (T, 3, 3): + outside, - inside (winding number).
    Brute force (no spatial index installed): fine for the held stand-ins' few thousand faces."""
    import trimesh

    p, out = np.asarray(pts, float).reshape(-1, 3), []
    for c in range(0, len(p), 64):
        q = p[c:c + 64]
        near_pt = trimesh.triangles.closest_point(np.repeat(tris[None], len(q), 0).reshape(-1, 3, 3), np.repeat(q, len(tris), 0))
        d = np.linalg.norm(near_pt - np.repeat(q, len(tris), 0), axis=1).reshape(len(q), -1).min(axis=1)
        v = tris[None] - q[:, None, None]
        n = np.linalg.norm(v, axis=-1)
        a, b, e = v[:, :, 0], v[:, :, 1], v[:, :, 2]
        num = np.einsum("ptk,ptk->pt", a, np.cross(b, e))
        den = n[..., 0] * n[..., 1] * n[..., 2] + (a * b).sum(-1) * n[..., 2] + (b * e).sum(-1) * n[..., 0] + (e * a).sum(-1) * n[..., 1]
        out.append(np.where(np.abs(2 * np.arctan2(num, den).sum(axis=1)) / (4 * math.pi) > 0.5, -d, d))
    return np.concatenate(out).reshape(np.shape(pts)[:-1])


def held_tris(obj, units_scale) -> np.ndarray:
    """A held object's mesh (twin held_objects: GLB in metres at 1 / units_scale, posed by in_hand) in its hand link's
    frame, robot metres: triangles (T, 3, 3)."""
    import trimesh
    from urllib.parse import unquote

    url = obj["glb"]
    path = (Path(os.environ.get("LOCAL_STORAGE_ROOT") or "/data") / "local" / unquote(url[len("/files/"):])) if url.startswith("/files/") else Path(url)
    mesh = trimesh.load(path, force="mesh")
    pose = np.asarray(obj["in_hand"], float)
    return (np.asarray(mesh.triangles, float) / units_scale) @ Rotation.from_quat(pose[3:]).as_matrix().T + pose[:3]


def grasp_posture(robot, side, tris, link) -> tuple[np.ndarray, list]:
    """The Wuji fingers closed on a held object (tris in the hand link's frame): from a relaxed hand, fingers 2-5 curl
    (MCP and PIP toward GRASP_CURL, DIP = C x PIP) at one of five abductions within the hand prior's soft limit
    (narrowed as the MCP flexes), each finger to the first posture where its link3, link4 or tip is CONTACT_M inside the
    mesh (a squeeze), else where it first touches it (a part thinner than the squeeze: a handle; a sweep ends once the
    finger is out the far side) (least curl, then least abduction); one that only comes within GRASP_NEAR_M stops where it is nearest;
    one that never does (the object posed out of its reach, e.g. a handle on the thumb side) closes fully. The
    thumb is aimed to oppose the index and middle tips (the thumb pose nearest their midpoint) and curls the same way.
    Every joint off its stops (HAND SOFT). Returns the 20 joints and per finger the gap (m; - inside) at that posture."""
    lo, hi = robot.extra_range[side]
    rest_q, start = robot.arms.rest[side], np.clip(RELAXED, lo, hi)
    pts = lambda x: robot.hand_points(side, robot.bodies_fast(side, 0.0, 0.0, rest_q, x), link)  # noqa: E731

    def close(x, goal, fingers, abds):
        best = {f: ((np.inf,), None) for f in fingers}  # worse than every rank below: the first step always takes it
        for a in abds:
            inside, done = {f: False for f in fingers}, {f: False for f in fingers}  # this sweep: touched it / passed through
            for s in np.linspace(0, 1, GRASP_STEPS + 1):
                y = x.copy()
                for f in fingers:
                    c = slice(4 * f, 4 * f + 4)
                    y[c] = start[c] + s * (goal[c] - start[c])
                    if a is not None:
                        y[4 * f + 1] = a * (1 - HAND["ABD_CLOSE"] * np.clip(y[4 * f] / 1.4, 0, 1))
                gap = mesh_gap(tris, pts(y)).min(axis=1)
                for f in fingers:
                    g = float(gap[f])
                    if done[f] or (inside[f] and g > 0):  # out the far side of a thin part (a handle): this sweep ends
                        done[f] = True
                        continue
                    inside[f] |= g <= 0
                    rank = ((0, s, abs(a or 0.0)) if g <= CONTACT_M else (1, s, abs(a or 0.0)) if g <= 0  # squeezed; else touching
                            else (2, g, s) if g <= GRASP_NEAR_M else (3, -s, g))
                    if rank < best[f][0]:
                        best[f] = (rank, y[4 * f:4 * f + 4].copy())
        x = x.copy()
        for f in fingers:
            x[4 * f:4 * f + 4] = best[f][1]
        return x

    goal = start.copy()
    for f in range(1, 5):
        goal[4 * f:4 * f + 4] = [GRASP_CURL, 0.0, GRASP_CURL, HAND["C"] * GRASP_CURL]
    x = close(start, np.clip(goal, lo, hi), range(1, 5), np.linspace(-HAND["A"], HAND["A"], 5))
    aim = pts(x)[[1, 2], 2].mean(axis=0)  # index and middle tips
    best = (np.inf, None)
    for j1 in np.linspace(lo[0], hi[0], 7):
        for j2 in np.linspace(lo[1], hi[1], 5):
            for j3 in (0.0, 0.4, 0.8):
                for j4 in (0.0, 0.4, 0.8):
                    y = x.copy()
                    y[:4] = [j1, j2, j3, j4]
                    best = min(best, (float(np.linalg.norm(pts(y)[0, 2] - aim)), y[:4].copy()), key=lambda v: v[0])
    goal[:4] = best[1]
    x = close(x, goal, [0], [None])
    x = soft(np.clip(x, lo, hi), lo, hi, HAND["SOFT"])
    return x, [round(float(g), 4) for g in mesh_gap(tris, pts(x)).min(axis=1)]


HAND_LM = [[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12], [13, 14, 15, 16], [17, 18, 19, 20]]  # per finger: link1, link3, link4, tip
SCALED_NOTE = ("robot hand drawn at the worker's hand size (not the robot's real size); display only, never training data. "
               "Arm links as playback.t2, at the robot's size; the palm (wrist roll link) too, unless retarget is \"wrist\" (below); each finger (links index >= 7) "
               "drawn scaled by scale from its own base on the palm (node.scale = link_scale; scaling about the wrist moved "
               "the knuckles 7 cm off the worker's: the Wuji wrist link sits 16 cm behind them; with the twin's "
               "robot.ik_solver.retarget \"wrist\" the robot's wrist is on the worker's, so the palm (wrist roll link) is "
               "scaled about the wrist too, per axis of its own frame: link_scale[6] = [x, y, z], its length (wrist to middle "
               "knuckle) and width (index to little knuckle) each the worker's), its joints solved so the "
               "scaled PIP, DIP and tip land on the worker's measured 3D hand joints.")


def hand_chain(robot, side) -> dict:
    """The Wuji hand below the wrist roll link as a batched kinematic chain: per hand link (body index >= 7, in
    body_names order) its parent's index, offset and rotation from the parent, hinge axis and finger column."""
    arms = robot.arms
    mj, m = arms.mj, arms.hand
    ids = arms.bodies[side]
    out = {"parent": [], "pos": [], "rot": [], "axis": [], "col": []}
    for k in range(7, len(ids)):
        b = ids[k]
        j = [i for i in range(m.njnt) if m.jnt_bodyid[i] == b]
        assert len(j) == 1 and np.allclose(m.jnt_pos[j[0]], 0), f"{mj.mj_id2name(m, mj.mjtObj.mjOBJ_BODY, b)}: not one hinge at its origin"
        out["parent"].append(ids.index(int(m.body_parentid[b])))
        out["pos"].append(m.body_pos[b].copy())
        out["rot"].append(Rotation.from_quat(np.r_[m.body_quat[b][1:], m.body_quat[b][:1]]).as_matrix())
        out["axis"].append(m.jnt_axis[j[0]].copy())
        out["col"].append(int(np.where(robot.fadr[side] == m.jnt_qposadr[j[0]])[0][0]))
    return {k: np.array(v) for k, v in out.items()}


def hand_fk(chain, tips, q, s=1.0, palm=None) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Batched forward kinematics in the wrist roll link's frame for finger joints q (N, 20), each finger's chain below
    its base (link1, kept on the palm; with palm, a per-axis scale (3,) of the palm in that frame: link1 at palm x its
    offset from the wrist) scaled by s: link positions (N, 20, 3) and rotations (N, 20, 3, 3) (links 7.. of body_names)
    and fingertips (N, 5, 3)."""
    n = len(q)
    P, R = np.zeros((n, 21, 3)), np.zeros((n, 21, 3, 3))
    R[:, 0] = np.eye(3)
    for k in range(len(chain["parent"])):
        p = chain["parent"][k] - 6  # 0: the wrist roll link
        a, th = chain["axis"][k], q[:, chain["col"][k]]
        K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
        rj = np.eye(3) + np.sin(th)[:, None, None] * K + (1 - np.cos(th))[:, None, None] * (K @ K)
        sk = s if p != 0 else (1.0 if palm is None else np.asarray(palm, float))  # a finger's base on the (scaled) palm; its chain scales
        P[:, k + 1] = P[:, p] + np.einsum("nij,j->ni", R[:, p], sk * chain["pos"][k])
        R[:, k + 1] = R[:, p] @ chain["rot"][k] @ rj
    l4 = 1 + np.array([4 * f + 3 for f in range(5)])  # finger f's link4 (body_names 7 + 4f + 3)
    tip = P[:, l4] + np.einsum("nfij,fj->nfi", R[:, l4], s * np.asarray(tips))
    return P[:, 1:], R[:, 1:], tip


def finger_points(P, tip) -> np.ndarray:
    """(N, 5, 4, 3): per finger link1, link3, link4 and tip: the worker's HAND_LM joints."""
    return np.stack([np.stack([P[:, 4 * f], P[:, 4 * f + 2], P[:, 4 * f + 3], tip[:, f]], axis=1) for f in range(5)], axis=1)


def worker_size_hand(robot, side, samples, r, te, h, cams, lens, holds, scale, palm=False) -> tuple[dict, dict]:
    """playback.t2_scaled for one side and its first-person check: the Wuji hand scaled by s = the worker's middle finger
    (MCP -> PIP -> DIP -> tip, median over tracked samples) over the Wuji's (link1 -> link3 -> link4 -> tip, x
    robot.scale), its finger joints solved per sample (damped Gauss-Newton, batched) so the scaled link3, link4 and tip
    land on the worker's 3D PIP, DIP and tip in the wrist roll link's frame, smoothed as the fingers are (LIMITS finger;
    without hand joints, and while a dish is held, the playback's own fingers). Pixels: all 21 landmarks through each
    sample's camera, normal (playback.t2) vs scaled, tracked samples."""
    import twin_train as tt

    chain, n = hand_chain(robot, side), len(samples)
    elo, ehi = robot.extra_range[side]
    b0, q0 = np.asarray(r["bodies"], float), np.asarray(r["extra"], float)
    p6, R6 = b0[:, 6, :3], Rotation.from_quat(b0[:, 6, 3:]).as_matrix()
    P0, R0, _ = hand_fk(chain, robot.tips[side], q0)  # check: the chain reproduces the playback's own hand
    fk_err = float(np.abs(p6[:, None] + np.einsum("nij,nkj->nki", R6, P0) - b0[:, 7:, :3]).max())
    joints = [(s[side] or {}).get("joints") if (s[side] or {}).get("source") in ("tracked", "phone") else None for s in samples]
    have = np.array([bool(j) and len(j) == 21 and all(j[k] is not None for k in range(21)) for j in joints])
    W = np.full((n, 21, 3), np.nan)
    if have.any():
        W[have] = [joints[i] for i in np.where(have)[0]]
    aug = np.stack([W[..., 0], W[..., 2], -W[..., 1]], axis=-1) / scale  # worker frame -> Augur, robot metres
    mid = np.nansum(np.linalg.norm(np.diff(W[:, [9, 10, 11, 12]], axis=1), axis=-1), axis=1)
    worker_len = float(np.median(mid[have])) if have.sum() >= 10 else float("nan")
    wuji_len = float(sum(robot.L[side][2])) * scale
    s = worker_len / wuji_len if math.isfinite(worker_len) else 1.0
    if palm:  # the palm per axis, in the wrist roll link's frame: its length (wrist -> middle knuckle) and its width
        # (index -> little knuckle) each to the worker's; one scale for both left the knuckles 2.6 cm long and 1 cm narrow
        # per side (worker palm 0.46 x the Wuji's long, 0.79 x wide)
        rest = hand_fk(chain, robot.tips[side], np.zeros((1, 20)))[0][0] * scale  # worker m
        ok = have & ~np.isnan(W[:, [0, 5, 9, 17]]).any(axis=(1, 2))
        if ok.sum() >= 10:
            wl = float(np.median(np.linalg.norm(W[ok, 9] - W[ok, 0], axis=1)))
            ww = float(np.median(np.linalg.norm(W[ok, 5] - W[ok, 17], axis=1)))
            palm = np.full(3, ww / np.linalg.norm(rest[4] - rest[16]))
            palm[int(np.argmax(np.abs(rest[8])))] = wl / np.linalg.norm(rest[8])  # the distal axis
            if not ((palm >= 0.3) & (palm <= 1.5)).all():  # a run of bad tracks: no wild palm, the finger scale
                palm = np.full(3, s)
        else:
            palm = np.full(3, s)
    else:
        palm = None
    target = np.einsum("nji,nkj->nki", R6, aug - p6[:, None])  # wrist roll link frame
    tgt = np.stack([target[:, lm[1:]] for lm in HAND_LM], axis=1)  # (N, 5, 3, 3): PIP, DIP, tip
    q, ii = q0.copy(), np.where(have)[0]
    res = lambda x: (finger_points(*hand_fk(chain, robot.tips[side], x, s, palm)[::2])[:, :, 1:] - tgt[ii]).reshape(len(ii), 5, 9)  # noqa: E731
    x = q0[ii].copy()
    for _ in range(15):  # every finger at once: joint k of all five perturbed together (fingers are independent)
        e = res(x)
        J = np.zeros((len(ii), 5, 9, 4))
        for k in range(4):
            dx = x.copy()
            dx[:, k::4] += 1e-4
            J[..., k] = (res(dx) - e) / 1e-4
        step = np.linalg.solve(np.einsum("nfij,nfik->nfjk", J, J) + 1e-5 * np.eye(4), -np.einsum("nfij,nfi->nfj", J, e))
        x = np.clip(x + step.reshape(len(ii), 20), elo, ehi)
    q[ii] = x
    held = hold_share(np.array([smp["t"] for smp in samples], float), [(o["grasp_s"], o["release_s"]) for o in holds])
    w = np.where(have, 1.0, W_FILL) * (1 - held) + held * GRASP_W
    q = np.where(have[:, None] & (held[:, None] < 1), (1 - held[:, None]) * q + held[:, None] * q0, q0)
    for f in range(5):
        c = slice(4 * f, 4 * f + 4)
        q[:, c] = fit(te, h, q[:, c], w, "finger", elo[c], ehi[c])
    P, Rl, tip = hand_fk(chain, robot.tips[side], q, s, palm)
    bodies = b0.copy()
    bodies[:, 7:, :3] = p6[:, None] + np.einsum("nij,nkj->nki", R6, P)
    bodies[:, 7:, 3:] = Rotation.from_matrix((R6[:, None] @ Rl).reshape(-1, 3, 3)).as_quat().reshape(n, -1, 4)
    e, rot = cams
    dist = np.asarray((list(lens.get("dist") or []) + [0.0] * 4)[:4], float)
    j2d = [(lambda v: v if v and len(v) == 21 else [None] * 21)((smp[side] or {}).get("joints_2d")) for smp in samples]
    uv = np.array([[(p[:2] if p else [np.nan, np.nan]) for p in pts] for pts in j2d], float)
    conf = np.array([[(p[2] if p and len(p) > 2 else (1.0 if p else 0.0)) for p in pts] for pts in j2d], float)
    tracked = np.array([(smp[side] or {}).get("source") in ("tracked", "phone") for smp in samples]) & (conf.sum(axis=1) > 0)

    def px(pts_local):  # (N, 21, 3) wrist-frame robot m -> mean px miss per sample and per landmark
        a = p6[:, None] + np.einsum("nij,nkj->nki", R6, pts_local)
        pw = to_worker(a, scale)
        err = np.linalg.norm(tt.project(np.einsum("nji,nkj->nki", rot, pw - e[:, None]), np.asarray(lens["k"], float), dist) - uv, axis=-1)
        err = np.minimum(np.nan_to_num(err, nan=tt.VID_CAP_PX), tt.VID_CAP_PX)
        return err

    def lm21(Pl, tl):
        out = np.zeros((n, 21, 3))
        out[:, 1:] = finger_points(Pl, tl).reshape(n, 20, 3)
        return out

    Pn, _, tn = hand_fk(chain, robot.tips[side], q0)
    errs = {"normal": px(lm21(Pn, tn)), "scaled": px(lm21(P, tip))}
    sel = tracked
    groups = {"all_21": list(range(21)), "knuckles_mcp": [1, 5, 9, 13, 17], "pip_dip": [2, 3, 6, 7, 10, 11, 14, 15, 18, 19], "tips": [4, 8, 12, 16, 20]}
    check = {}
    for name, err in errs.items():
        check[name] = {}
        for g, cols in groups.items():
            c = conf[sel][:, cols]
            v = (c * err[sel][:, cols]).sum(axis=1) / np.maximum(c.sum(axis=1), 1e-9)
            check[name][g] = pct(v[c.sum(axis=1) > 0], [50, 90])
    block = {"bodies": np.round(bodies, 4).tolist(), "link_scale": [1.0] * 6 + [1.0 if palm is None else np.round(palm, 4).tolist()] + [round(s, 4)] * (bodies.shape[1] - 7)}
    return block, {"scale": round(s, 4), "palm_scale_xyz": None if palm is None else np.round(palm, 4).tolist(), "worker_middle_finger_m": round(worker_len, 4) if math.isfinite(worker_len) else None, "wuji_middle_finger_m": round(wuji_len, 4),
                   "fk_check_m": round(fk_err, 6), "solved_samples": int(have.sum()), "landmark_px_p50_p90_tracked": check}


def head_track(samples, te, h, arms) -> dict:
    """The T2's trunk lean and yaw and its neck pitch (samples[].t2_head) smoothed (LIMITS trunk, neck); the neck's yaw
    turns the trunk's back within its range, as T2Arms.posture does; head bodies by forward kinematics."""
    th = [s.get("t2_head") or {} for s in samples]
    w = np.array([1.0 if x else W_FILL for x in th])  # a sample without one: carried by its neighbours
    trunk = fit(te, h, np.radians([[x.get("lean_deg", 0.0), x.get("yaw_deg", 0.0)] for x in th]), w, "trunk")
    lean, yaw = np.maximum(trunk[:, 0], 0.0), trunk[:, 1]
    pitch = fit(te, h, [[(x.get("q") or [0.0, 0.0])[1]] for x in th], w, "neck", *arms.neck_range)[:, 0]
    ik, bodies = arms.task.ik_data, []
    for i in range(len(samples)):
        arms.yaw = float(yaw[i])
        arms._lean(float(lean[i]))
        ik.qpos[:] = arms.task.d.qpos
        ik.qpos[arms.robot.qadr(arms.neck)] = [float(np.clip(-yaw[i], *arms.head_yaw_range)), pitch[i]]
        arms.mj.mj_kinematics(arms.task.m, ik)
        bodies.append([np.r_[arms.rs.to_augur(ik.xpos[b], 0.0), arms.rs.quat_to_augur_xyzw(ik.xquat[b])] for b in arms.head_bodies])
    return {"lean": lean, "yaw": yaw, "pitch": pitch, "bodies": np.array(bodies)}


def targets(samples, side, hand, robot=None) -> tuple[np.ndarray, np.ndarray]:
    """Per sample the worker-frame target of the palm point (hand: the middle knuckle, or with robot.wrist the palm
    point that puts the robot's wrist on the worker's, T2Arms.palm_on_wrist) or grasp point (gripper: the claw, else 3 cm
    out from the knuckle) and the axes it should take (palm: X, Y palmar, Z distal; claw: X, Y closing, Z approach), as
    worker_twin.process sets them; NaN where the side has no hand."""
    n = len(samples)
    tgt, axes = np.full((n, 3), np.nan), np.full((n, 3, 3), np.nan)
    for i, s in enumerate(samples):
        d = s[side]
        if not d or not d.get("joints") or d["joints"][PALM_JOINT] is None or not d.get("wrist_q"):
            continue
        palm = Rotation.from_quat(d["wrist_q"]).as_matrix()
        knuckle = np.asarray(d["joints"][PALM_JOINT], float)
        if hand:  # distal: wrist -> middle knuckle, else the palm frame's own y (as twin_train)
            distal = unit(knuckle - np.asarray(d["joints"][0], float)) if d["joints"][0] is not None else palm[:, 1]
            palmar = unit(palm[:, 2] - (palm[:, 2] @ distal) * distal)
            tgt[i], axes[i] = knuckle, np.column_stack([np.cross(palmar, distal), palmar, distal])
            if robot is not None and robot.wrist and d["joints"][0] is not None:
                tgt[i] = robot.arms.palm_on_wrist(side, np.asarray(d["joints"][0], float), axes[i])
        elif d.get("claw"):
            tgt[i], axes[i] = d["claw"]["p"], Rotation.from_quat(d["claw"]["q"]).as_matrix()
        else:
            gy, gz = -palm[:, 2], palm[:, 1]
            tgt[i], axes[i] = knuckle + 0.03 * gz, np.column_stack([np.cross(gy, gz), gy, gz])
    return tgt, axes


def landmarks(samples, side, hand) -> tuple[np.ndarray, np.ndarray]:
    """Per sample the measured 2D points (raw lens px) the robot should cover and their confidences (0: none). Hand: the
    training's video term (twin_train.VID_LM: middle knuckle, index and little bases, five tips; all eight or none);
    gripper: midway between the thumb and index tips."""
    import twin_train as tt

    lm = tt.VID_LM if hand else (4, 8)
    m = len(lm) if hand else 1
    uv, conf = np.full((len(samples), m, 2), np.nan), np.zeros((len(samples), m))
    for i, s in enumerate(samples):
        pts = (s[side] or {}).get("joints_2d") or []
        if len(pts) != 21 or not all(pts[j] for j in lm):
            continue
        xy, c = np.array([pts[j][:2] for j in lm], float), np.array([pts[j][2] if len(pts[j]) > 2 else 1.0 for j in lm])
        uv[i], conf[i] = (xy, c) if hand else (xy.mean(axis=0, keepdims=True), c.min(keepdims=True))
    return uv, conf


def overlay(robot, side, bodies, site_w, cams, lens, uv, conf) -> tuple[np.ndarray, np.ndarray]:
    """Per sample (px, palm px): the confidence-weighted mean pixel miss of the robot's keypoints (hand: palm point,
    index and little bases, five tips, as twin_train.video_terms; gripper: its grasp point) projected through that
    sample's camera and the twin's lens (twin_train.project) against the measured landmarks; the palm point's alone. NaN
    where the picture has no landmarks of that hand."""
    import twin_train as tt

    e, rot = cams
    n, m = len(site_w), uv.shape[1]
    pts = np.full((n, m, 3), np.nan)
    for i in np.where(conf.sum(axis=1) > 0)[0]:
        if not (np.isnan(bodies[i]).any() or np.isnan(site_w[i]).any()):
            pts[i] = robot.keypoints_w(side, bodies[i]) if robot.hand else site_w[i][None]
    dist = np.asarray((list(lens.get("dist") or []) + [0.0] * 4)[:4], float)
    err = np.linalg.norm(tt.project(np.einsum("nji,nkj->nki", rot, pts - e[:, None]), np.asarray(lens["k"], float), dist) - uv, axis=-1)
    err = np.minimum(np.nan_to_num(err, nan=tt.VID_CAP_PX), tt.VID_CAP_PX)  # behind the camera or folded back: the cap
    has = conf.sum(axis=1) > 0
    px = np.where(has, (conf * err).sum(axis=1) / np.maximum(conf.sum(axis=1), 1e-9), np.nan)
    return px, np.where(conf[:, 0] > 0, err[:, 0], np.nan)


def side_track(robot, key, side, samples, te, h, head, cams, lens, log=print, prior=None, holds=()) -> dict:
    """One side of one arm set on every sample: q, extra (finger joints or hinge), bodies and the per-sample gate.
    prior: mirror_prior's left-arm posture prior (right side only); holds: this hand's held objects (Wuji only), each
    {name, grasp_s, release_s, q: grasp_posture's joints, gap, tris: mesh in the hand link's frame, link}."""
    n, hand, arms = len(samples), robot.hand, robot.arms
    lo, hi = robot.range[side]
    elo, ehi = robot.extra_range[side]
    rest = arms.rest[side]
    ans = [(s[side] or {}).get(key) for s in samples]
    src = np.array([(s[side] or {}).get("source") or "none" for s in samples])
    pic = in_picture(samples, side, lens)
    idx = np.array([i for i, a in enumerate(ans) if a], int)
    w = np.array([W_SOURCE.get(samples[i][side].get("source"), W_SOURCE["predicted"])
                  * (W_INVALID_REACH if str(ans[i].get("kind", "")).endswith("invalid_reach") else 1.0)
                  * (W_INSIDE_BODY if ans[i].get("target_inside_body") else 1.0)
                  * (1.0 if pic[i] else OFFPIC_W) for i in idx])
    q_raw = np.array([ans[i]["q"] for i in idx], float).reshape(-1, 7)
    keep = keep_mask(te, h, idx, q_raw, w)
    kk, qk, wk = idx[keep], q_raw[keep], w[keep].copy()
    seen = np.zeros(n, bool)
    seen[kk] = np.isin(src[kk], ("tracked", "phone"))
    e_raw = np.array([np.atleast_1d(ans[i]["hand_q" if hand else "grip_q"]) for i in idx], float).reshape(len(idx), len(elo))
    extra = np.zeros((n, len(elo)))
    t = np.array([s["t"] for s in samples], float)
    held = hold_share(t, [(o["grasp_s"], o["release_s"]) for o in holds])
    grip_spans = []
    if hand and len(idx):  # grip lock where no held dish says so (GRIP_*)
        curl = e_raw[:, [4 * f + k for f in range(1, 5) for k in (0, 2)]].mean(axis=1)
        grip_spans = grips(t, idx, curl, np.isin(src[idx], ("tracked", "phone")))
        grip_spans = [(a_, b_) for a_, b_ in grip_spans if not (held[(t >= a_) & (t <= b_)] > 0.5).any()]  # a held dish decides
    for g, cols in enumerate([list(range(4 * f, 4 * f + 4)) for f in range(5)] if hand else [[0]]):
        if not hand:
            k = keep_mask(te, h, idx, e_raw, w)
            extra[:, cols] = fit(te, h, *fill(te, idx[k], e_raw[k], w[k], robot.extra_rest[side]), "grip", elo, ehi)
            continue
        ok = np.array([(ans[i].get("finger_tip_miss_m") or {}).get(str(g + 1), 0) is not None for i in idx], bool) & (src[idx] != "predicted")
        vals = finger_prior(e_raw[ok][:, cols], g, elo[cols], ehi[cols], robot.L[side][g])
        k = keep_mask(te, h, idx[ok], vals, w[ok])
        ii = idx[ok][k]
        tracked = np.isin(src[ii], ("tracked", "phone"))
        med = np.median(vals[k][tracked], axis=0) if tracked.sum() >= 10 else RELAXED[cols]
        r, wf = hand_fill(te, ii, vals[k], w[ok][k], tracked, np.clip(HAND["RELAX_MIX"] * RELAXED[cols] + (1 - HAND["RELAX_MIX"]) * med, elo[cols], ehi[cols]))
        for a_, b_ in grip_spans:  # gripping: each finger held at its median posture over the grip
            inside = (t[ii] >= a_) & (t[ii] <= b_)
            if inside.sum() >= 3:
                span = (t >= a_ - GRASP_EASE_S) & (t <= b_ + GRASP_EASE_S)
                gripped = hold_share(t, [(a_, b_)]) * (1 - held)  # this span's own share
                goal = np.median(vals[k][inside], axis=0)
                r[span] = (1 - gripped[span, None]) * r[span] + gripped[span, None] * goal
                wf[span] = (1 - gripped[span]) * wf[span] + gripped[span] * GRASP_W
        if len(holds):  # holding a dish: the fingers closed on it, easing in and out
            which = np.argmax([(t >= o["grasp_s"] - GRASP_EASE_S) & (t <= o["release_s"] + GRASP_EASE_S) for o in holds], axis=0)
            goal = np.array([o["q"] for o in holds])[which][:, cols]
            r, wf = (1 - held[:, None]) * r + held[:, None] * goal, (1 - held) * wf + held * GRASP_W
        extra[:, cols] = fit(te, h, r, wf, "finger", elo[cols], ehi[cols])
    import twin_train as tt

    lean, yaw = head["lean"], head["yaw"]
    e, rot = cams
    k_lens, dist = np.asarray(lens["k"], float), np.asarray((list(lens.get("dist") or []) + [0.0] * 4)[:4], float)
    in_px = lambda i, p: tt.project(rot[i].T @ (np.asarray(p) - e[i]), k_lens, dist)  # noqa: E731
    anchors = {int(i): [qk[m], wk[m]] for m, i in enumerate(kk)}  # sample -> [joints, weight]
    base_w = np.zeros(n)
    base_w[kk] = wk
    c = confidence(te, base_w)
    band = SOFT_BAND * (hi - lo)
    inflate, repairs, stats = np.ones(n), set(), {"clamp_binding_frames": 0}

    def refit():
        ii = np.array(sorted(anchors), int)
        if not len(ii):  # never seen: the T2's rest pose
            return np.tile(np.clip(rest, lo, hi), (n, 1))
        vals = np.array([anchors[i][0] for i in ii], float).reshape(-1, 7)
        strong = np.array([anchors[i][1] for i in ii]) >= (SIG_ARM / GAP_SIG) ** 2  # anchors firmer than the gap prior
        r, ww = (blend(te, ii[strong], vals[strong], ARM_GAP_EASE_S) if strong.any() else blend(te, ii, vals, ARM_GAP_EASE_S)), np.zeros(n)  # gaps lean on those only
        r[ii], ww[ii] = vals, [anchors[i][1] for i in ii]
        if prior is not None:  # the left arm's style where the right is not seen at all
            r = r + np.where(seen, 0.0, 1 - c)[:, None] * (mirror_map((prior["mean"], prior["cov"]), r) - r)
        r = r + np.where(seen, 0.0, 1 - c)[:, None] * (np.clip(r, lo + band, hi - band) - r)
        x, stats["clamp_binding_frames"] = arm_fit(te, r, ww, np.where(np.isin(np.arange(n), list(repairs)), WCAP_REPAIR, WCAP), lo, hi, inflate)
        return x

    raw_px = np.array([in_px(i, to_worker(ans[i]["grasp"], arms.scale)) for i in kk]).reshape(-1, 2)
    relaxed = set()
    q = refit()
    for _ in range(RELAX_ROUNDS):  # camera-aware: where the palm left the answer's on the picture, keep closer to it
        drift = np.array([np.linalg.norm(in_px(i, robot.site(side, lean[i], yaw[i], q[i], extra[i])) - raw_px[m]) for m, i in enumerate(kk)])
        bad = ~(np.nan_to_num(drift, nan=np.inf) <= RELAX_PX) & ~np.isnan(raw_px[:, 0])
        if not bad.any():
            break
        for i in kk[bad]:
            anchors[int(i)][1] *= RELAX_GAIN
            relaxed.add(int(i))
        q = refit()
    def too_fast(q):  # samples the hand reached turning over SPIN_DEG_S or its palm point moving over PALM_M_S
        if n < 2:
            return np.zeros(n, bool)
        m, p = robot.hand_motion(side, lean, yaw, q, extra)
        deg = np.degrees(Rotation.from_matrix(np.einsum("nji,njk->nik", m[:-1], m[1:])).magnitude()) / np.diff(te)
        return np.r_[False, (deg > SPIN_DEG_S) | (np.linalg.norm(np.diff(p, axis=0), axis=1) / np.diff(te) > PALM_M_S)]

    def calm(q, firm=()):  # no wrist twist or flung palm: trust the targets around it less, wider each round
        fast = too_fast(q)
        counts = [int(fast.sum())]
        for k in range(SPIN_ROUNDS):
            if not fast.any():
                break
            m = near(te, fast | np.r_[fast[1:], False], SPIN_WIN_S * 2 ** k)
            m[list(firm)] = False
            inflate[m] *= SPIN_GAIN
            q = refit()
            fast = too_fast(q)
            counts.append(int(fast.sum()))
        return q, counts

    q, spins = calm(q)
    pose = lambda i: (q[i].copy(), robot.pose(side, lean[i], yaw[i], q[i], extra[i]))  # noqa: E731
    posed = [pose(i) for i in range(n)]
    clear = {int(i): ans[i]["body_penetration_m"] <= PEN_OK_M for i in kk if ans[i].get("body_penetration_m") is not None}
    tried = repairs
    for _ in range(REPAIR_ROUNDS):  # an arm in the body: a heavy anchor at the nearest clear kept answer, else toward rest
        bad = [i for i in range(n) if posed[i][1]["pen"] > PEN_OK_M]
        if not bad:
            break
        for i in bad:
            clear_near = [int(j) for j in kk[np.abs(te[kk] - te[i]) <= REPAIR_S] if clear.get(int(j))]
            goal = ans[min(clear_near, key=lambda j: abs(te[j] - te[i]))]["q"] if clear_near else q[i] + 0.5 * (rest - q[i])
            anchors[i] = [np.asarray(goal, float), REPAIR_W]
            tried.add(i)
        q = refit()
        posed = [p if np.abs(p[0] - q[i]).max() <= 1e-12 else pose(i) for i, p in enumerate(posed)]
    if tried:  # the repairs can bring a fast turn back: calm again, the repair anchors kept firm
        q, more = calm(q, tried)
        spins += more
        posed = [p if np.abs(p[0] - q[i]).max() <= 1e-12 else pose(i) for i, p in enumerate(posed)]
    repaired = sum(posed[i][1]["pen"] <= PEN_OK_M for i in tried)
    posed = [p for _, p in posed]
    tgt, axes = targets(samples, side, hand, robot)
    has_t = ~np.isnan(tgt[:, 0])
    bodies = np.array([p["bodies"] for p in posed])
    site_w = np.array([p["site_w"] for p in posed])
    reach = np.where(has_t, np.linalg.norm(site_w - tgt, axis=1), np.nan)
    errs = np.full((n, 2), np.nan)
    for i in np.where(has_t)[0]:
        errs[i] = angle_deg(posed[i]["axes"][:, 2], axes[i][:, 2]), angle_deg(posed[i]["axes"][:, 1], axes[i][:, 1], either_way=not hand)
    grasps = []
    for o in holds:  # how the fingers sit on each held dish while it is held (this track's own bodies)
        sel = np.where((t >= o["grasp_s"]) & (t <= o["release_s"]))[0]
        gap = mesh_gap(o["tris"], robot.hand_points(side, bodies[sel], o["link"])).min(axis=-1) if len(sel) else np.zeros((0, 5))
        grasps.append({"name": o["name"], "frames": len(sel), "posture_gap_m": o["gap"],
                       "finger_gap_mm_p50": [round(float(x), 1) for x in np.median(gap, axis=0) * 1000] if len(sel) else None,
                       "fingers_within_1cm_p50": float(np.median((gap <= 0.01).sum(axis=1))) if len(sel) else None,
                       "inside_mm_max": round(float(max(0.0, -gap.min()) * 1000), 1) if len(sel) else None})
    log(f"  {key} {side}: {len(idx)} answers, {int((~keep).sum())} flips dropped, {len(relaxed)} relaxed, {repaired} of {len(tried)} repaired, "
        f"too-fast frames {spins}, clamp-binding {stats['clamp_binding_frames']}, {len(holds)} holds, {len(grip_spans)} grips ({sum(b - a for a, b in grip_spans):.1f} s)")
    return {"q": q, "extra": extra, "bodies": bodies, "site_w": site_w, "seen": seen, "reach_m": reach, "axes_deg": errs,
            "pen": np.array([p["pen"] for p in posed]), "flips_dropped": int((~keep).sum()), "relaxed": len(relaxed),
            "repaired": int(repaired), "repair_tried": len(tried), "spin_frames": spins, "grasps": grasps, **stats,
            **dict(zip(("overlay", "overlay_palm"), overlay(robot, side, bodies, site_w, cams, lens, *landmarks(samples, side, hand))))}


def pct(v, q):
    v = np.asarray(v, float)
    v = v[~np.isnan(v)]
    return [round(float(x), 4) for x in np.percentile(v, q)] if len(v) else None


def raw_quality(robot, key, side, samples, te, cams, lens) -> tuple[dict, np.ndarray]:
    """The twin's own answers as the viewer draws them today (nearest sample, an arm hidden where its hand is not seen):
    their summary, and their overlay px per sample."""
    n, hand = len(samples), robot.hand
    ans = [(s[side] or {}).get(key) for s in samples]
    have = np.array([a is not None for a in ans])
    steps, jerks = [], []
    lo, hi = robot.range[side]
    for i in range(1, n):
        if have[i] and have[i - 1]:
            steps.append(float(np.abs(np.subtract(ans[i]["q"], ans[i - 1]["q"])).max()))
    for i in range(3, n):
        if have[i - 3:i + 1].all():
            jerks.append(float(np.abs(derivs(te[i - 3:i + 1], [ans[j]["q"] for j in range(i - 3, i + 1)])[2]).max()))
    tracked = np.array([bool(a) and samples[i][side].get("source") in ("tracked", "phone") for i, a in enumerate(ans)])
    tgt, _ = targets(samples, side, hand, robot)
    site_w = np.full((n, 3), np.nan)
    bodies = np.full((n, len(robot.arms.body_names), 7), np.nan)
    for i, a in enumerate(ans):
        if a:
            site_w[i] = to_worker(a["grasp"], robot.arms.scale)
            bodies[i] = a["bodies"]
    px, palm_px = overlay(robot, side, bodies, site_w, cams, lens, *landmarks(samples, side, hand))
    palm_ok = [max(a.get("approach_error_deg", 180.0), a.get("closing_error_deg", 180.0)) <= PALM_OK_DEG for a, t in zip(ans, tracked) if t]
    out_of_range = sum(int(((np.asarray(a["q"]) < lo - 1e-4) | (np.asarray(a["q"]) > hi + 1e-4)).any()) for a in ans if a)
    return summarize(np.array(steps), np.array(jerks), [ans[i].get("reach_error_m", 1.0) for i in np.where(tracked)[0]],
                     [a["body_penetration_m"] for a in ans if a and a.get("body_penetration_m") is not None], px[tracked], palm_px[tracked],
                     palm_ok, out_of_range, extra={"answers": int(have.sum()), "shown_hidden_switches": int(np.abs(np.diff(have.astype(int))).sum())}), px


def summarize(steps, jerks, reach, pen, px, palm_px, palm_ok, out_of_range, extra=None) -> dict:
    reach, pen = np.asarray(reach, float), np.asarray(pen, float)
    return {**(extra or {}), "frame_steps": len(steps), "step_rad_max": round(float(steps.max()), 4) if len(steps) else None,
            "steps_over_0_15_rad": int((steps > STEP_MAX_RAD).sum()), "steps_over_0_3_rad": int((steps > 0.3).sum()),
            "steps_over_1_rad": int((steps > 1.0).sum()), "jerk_rad_s3_p50_p95_max": pct(jerks, [50, 95, 100]),
            "reach_m_p50_p90_tracked": pct(reach, [50, 90]),
            "reach_within_2cm_share_tracked": round(float(np.mean(reach <= REACH_OK_M)), 4) if len(reach) else None,
            "penetration_m_max": round(float(pen.max()), 4) if len(pen) else None,
            "penetration_over_5mm": int((pen > 0.005).sum()), "penetration_over_1cm": int((pen > PEN_OK_M).sum()),
            "joint_range_breaches": int(out_of_range),
            "overlay_px_p50_p90_tracked": {"keypoints": pct(px, [50, 90]), "palm": pct(palm_px, [50, 90])},
            "palm_ok_share_tracked": round(float(np.mean(palm_ok)), 4) if len(palm_ok) else None}


def windows(t, te, per_side, gate_fail, step_max, pen_fail, n_best=WINDOWS) -> list:
    """The best demo clips (20-60 s, no stall over WINDOW_STALL_S inside), first-person quality first: score = share of
    samples with both hands seen x reach-ok share x palm-ok share x 1 / (1 + overlay p90 / 100 px) x (1 - share of
    frames an arm joint moves over half its speed limit); clips with a gate failure (a frame first person shows wrong:
    an arm step over STEP_MAX_RAD, arm through arm, a joint past its range) rank after all without. penetration_frames:
    frames with an arm over PEN_OK_M inside the trunk, seen in third person only (first person hides the trunk)."""
    t = np.asarray(t, float)
    seen = np.array([per_side[s]["seen"] for s in ("left", "right")])
    both = seen.all(axis=0) if seen.any(axis=1).all() else seen.any(axis=0)  # a capture with one hand only: that hand
    reach_ok = np.array([np.nan_to_num(per_side[s]["reach_m"], nan=1.0) <= REACH_OK_M for s in ("left", "right")])
    palm_ok = np.array([np.nan_to_num(per_side[s]["axes_deg"], nan=180.0).max(axis=1) <= PALM_OK_DEG for s in ("left", "right")])
    px = np.array([per_side[s]["overlay"] for s in ("left", "right")])
    fast = np.r_[np.array([np.abs(np.diff(per_side[s]["q"], axis=0) / np.diff(te)[:, None]).max(axis=1) for s in ("left", "right")]).max(axis=0)
                 > LIMITS["arm"][1] / 2, False]
    stall = np.r_[np.diff(t) > WINDOW_STALL_S, False]
    cands = []
    for length in WINDOW_S:
        for start in np.arange(t[0], t[-1] - length + 1e-9, WINDOW_STEP_S):
            a = np.searchsorted(t, start)
            b = np.searchsorted(t, t[min(a, len(t) - 1)] + length, "right")
            if t[b - 1] - t[a] < 0.95 * length:
                continue
            if b - a < 10 or stall[a:b - 1].any():
                continue
            s = seen[:, a:b]
            n_seen = int(s.sum())
            if not n_seen:
                continue
            p90 = float(np.nanpercentile(np.where(s, px[:, a:b], np.nan), 90)) if not np.isnan(np.where(s, px[:, a:b], np.nan)).all() else float("nan")
            row = {"start_s": round(float(t[a]), 3), "end_s": round(float(t[b - 1]), 3), "both_seen_share": round(float(both[a:b].mean()), 4),
                   "reach_ok_share": round(float(reach_ok[:, a:b][s].mean()), 4), "palm_ok_share": round(float(palm_ok[:, a:b][s].mean()), 4),
                   "overlay_px_p90": None if math.isnan(p90) else round(p90, 1), "max_step_rad": round(float(step_max[a:b - 1].max()), 4),
                   "fast_share": round(float(fast[a:b].mean()), 4), "gate_failures": int(gate_fail[a:b].sum()),
                   "penetration_frames": int(pen_fail[a:b].sum())}
            row["score"] = round(row["both_seen_share"] * row["reach_ok_share"] * row["palm_ok_share"]
                                 * (0.0 if math.isnan(p90) else 1 / (1 + p90 / 100)) * (1 - row["fast_share"]), 4)
            cands.append(row)
    cands.sort(key=lambda r: (r["gate_failures"] > 0, -r["score"], -(r["end_s"] - r["start_s"])))
    best = []
    for r in cands:
        if all(r["end_s"] < o["start_s"] or r["start_s"] > o["end_s"] for o in best):
            best.append(r)
        if len(best) == n_best:
            break
    return best


def build(twin: dict, robots: dict | None = None, log=print) -> dict:
    """The playback object for a loaded twin. robots: {"t2": T2Arms, "t2_gripper": T2Arms or None}, built here if None."""
    import worker_twin as wt

    started = time.time()
    samples = twin.get("samples") or []
    if not samples or not twin.get("robot", {}).get("hand") or not any(s.get("t2_head") for s in samples):
        raise SystemExit("twin_playback: this twin has no Booster T2 with Wuji hands (robot.hand, samples[].t2_head): nothing to play back")
    if len(samples) < 8 or not (twin.get("lens") or {}).get("k") or not all((s.get("head") or {}).get("q") and (s.get("head") or {}).get("p") for s in samples):
        raise SystemExit("twin_playback: needs 8+ samples, the lens (lens.k) and every sample's camera (head.p, head.q)")
    t = np.array([s["t"] for s in samples], float)
    te, h = frame_time(t)
    if robots is None:
        neck = twin["body"]["neck_height_m"]
        log(f"building the T2 (hand{' and gripper' if any((s.get(x) or {}).get('t2_gripper') for s in samples for x in ('left', 'right')) else ''}) ...")
        robots = {"t2": wt.T2Arms(neck)}
        if twin["robot"].get("gripper", {}).get("bodies") and any((s.get(x) or {}).get("t2_gripper") for s in samples for x in ("left", "right")):
            robots["t2_gripper"] = wt.T2Arms(neck, tool="gripper")
    arms = robots["t2"]
    if abs(arms.scale - twin["robot"]["scale"]) > 1e-3:
        raise SystemExit(f"twin_playback: this T2 scales by {arms.scale:.4f}, the twin's by {twin['robot']['scale']}: not the twin's robot")
    lens = twin["lens"]
    cams = (np.array([s["head"]["p"] for s in samples], float), Rotation.from_quat([s["head"]["q"] for s in samples]).as_matrix())
    log(f"head: {len(samples)} samples, {time.time() - started:.0f} s")
    head = head_track(samples, te, h, arms)
    out = {"schema": SCHEMA, "display_only": True,
           "note": "Smoothed for display only (the dashboard's worker twin viewer); never training data. The twin's own answers "
                   "(samples[].<side>.t2 / t2_gripper, samples[].t2_head) are the data and stay as they were.",
           "t": [round(float(x), 4) for x in t],
           "t2_head": {"lean_deg": np.round(np.degrees(head["lean"]), 4).tolist(), "yaw_deg": np.round(np.degrees(head["yaw"]), 4).tolist(),
                       "q": np.round(np.c_[np.clip(-head["yaw"], *arms.head_yaw_range), head["pitch"]], 4).tolist(),
                       "bodies": np.round(head["bodies"], 4).tolist()}}
    quality, fk_check, fk_turn, gate_t2, per_t2 = {}, 0.0, 0.0, None, None
    for key, robot_arms in robots.items():
        if robot_arms is None:
            continue
        robot = Robot(robot_arms)
        robot.wrist = (twin["robot"].get("ik_solver") or {}).get("retarget") == "wrist"
        want = len(robot_arms.body_names)
        sides, raw_q, raw_px = {}, {}, {}
        prior = mirror_prior(robot, key, samples, lens, log) if MIRROR_PRIOR else None
        held = (twin.get("held_objects") or {}) if robot.hand else {}
        holds = {"left": [], "right": []}
        for o in held.get("objects") or []:
            if o.get("side") in holds and o.get("in_hand") and o.get("glb") and o.get("grasp_s") is not None and o.get("release_s") is not None:
                try:
                    tris = held_tris(o, float(held.get("units_scale") or 1.0))
                except (OSError, ValueError) as exc:  # a missing mesh: that hand is drawn as tracked
                    log(f"  held {o.get('name')}: mesh not read ({exc}); fingers not closed on it")
                    continue
                link = int(o.get("hand_link", robot_arms.body_names.index("wrist_roll_link")))
                q_grasp, gap = grasp_posture(robot, o["side"], tris, link)
                holds[o["side"]].append({"name": o.get("name"), "grasp_s": float(o["grasp_s"]), "release_s": float(o["release_s"]),
                                         "q": q_grasp, "gap": gap, "tris": tris, "link": link})
                log(f"  held {o.get('name')} ({o['side']}): finger gaps at the grasp posture {[round(g * 1000, 1) for g in gap]} mm")
        for side in ("left", "right"):
            some = next(((s[side] or {}).get(key) for s in samples if (s[side] or {}).get(key)), None)
            if some is not None and len(some["bodies"]) != want:
                raise SystemExit(f"twin_playback: {key} has {len(some['bodies'])} links a side, this T2 poses {want}: link order unknown")
            # forward kinematics check: the twin's own answers posed here must give its own bodies
            for i in [i for i, s in enumerate(samples) if (s[side] or {}).get(key)][::997][:6]:
                a, th = samples[i][side][key], samples[i].get("t2_head") or {}
                p = robot.pose(side, math.radians(th.get("lean_deg", 0.0)), math.radians(th.get("yaw_deg", 0.0)), a["q"],
                               np.atleast_1d(a["hand_q"] if robot.hand else a["grip_q"]))
                fk_check = max(fk_check, float(np.abs(p["bodies"][:, :3] - np.asarray(a["bodies"])[:, :3]).max()))
                fk_turn = max(fk_turn, float(np.degrees(2 * np.arccos(np.clip(np.abs(np.sum(p["bodies"][:, 3:] * np.asarray(a["bodies"])[:, 3:], axis=1)), 0, 1))).max()))
            if fk_check > 0.005 or fk_turn > 2.0:
                raise SystemExit(f"twin_playback: posing the twin's own {key} answers misses its bodies by {fk_check:.4f} m, {fk_turn:.1f} deg: "
                                 "frame or link order differs")
            log(f"{key} {side}: {time.time() - started:.0f} s")
            sides[side] = side_track(robot, key, side, samples, te, h, head, cams, lens, log,
                                     prior=prior if side == "right" else None, holds=holds[side])
            raw_q[side], raw_px[side] = raw_quality(robot, key, side, samples, te, cams, lens)
        if robot.hand:  # the hand drawn at the worker's size (viewer option)
            wrist_on_wrist = (twin["robot"].get("ik_solver") or {}).get("retarget") == "wrist"
            out["t2_scaled"] = {"note": SCALED_NOTE, "display_only": True, "scale": {}}
            quality["t2_scaled"] = {}
            for side in sides:
                out["t2_scaled"][side], quality["t2_scaled"][side] = worker_size_hand(robot, side, samples, sides[side], te, h, cams, lens,
                                                                                       holds[side], arms.scale, palm=wrist_on_wrist)
                out["t2_scaled"]["scale"][side] = quality["t2_scaled"][side]["scale"]
                log(f"  t2_scaled {side}: {quality['t2_scaled'][side]}")
        avsa = np.array([robot.arm_vs_arm(head["lean"][i], head["yaw"][i], {s: sides[s]["q"][i] for s in sides}, {s: sides[s]["extra"][i] for s in sides})
                         for i in range(len(samples))])
        fail, pen_fail = avsa > PEN_OK_M, np.zeros(len(samples), bool)
        step_max = np.zeros(len(samples) - 1)
        q_all = {}
        for side, r in sides.items():
            lo, hi = robot.range[side]
            st = np.abs(np.diff(r["q"], axis=0)).max(axis=1)
            step_max = np.maximum(step_max, st)
            bad_step = np.r_[st > STEP_MAX_RAD, False] | np.r_[False, st > STEP_MAX_RAD]
            fail |= bad_step | ((r["q"] < lo - 1e-4) | (r["q"] > hi + 1e-4)).any(axis=1)
            pen_fail |= r["pen"] > PEN_OK_M
            v, a_, j = derivs(te, r["q"])
            lim = LIMITS["arm"]
            q_all[side] = {"speed_rad_s_max": round(float(np.abs(v).max()), 3), "accel_rad_s2_max": round(float(np.abs(a_).max()), 2),
                           "jerk_rad_s3_max": round(float(np.abs(j).max()), 1),
                           "frames_over_speed_accel_jerk": [int((np.abs(d) > lim[k + 1] * 1.001).any(axis=1).sum()) for k, d in enumerate((v, a_, j))]}
            tracked = r["seen"]
            jerks = np.abs(j).max(axis=1)
            out_of_range = int(((r["q"] < lo - 1e-4) | (r["q"] > hi + 1e-4)).any(axis=1).sum())
            q_all[side]["after"] = summarize(st, jerks, r["reach_m"][tracked], r["pen"], r["overlay"][tracked], r["overlay_palm"][tracked],
                                             list(np.nan_to_num(r["axes_deg"][tracked], nan=180.0).max(axis=1) <= PALM_OK_DEG), out_of_range,
                                             extra={"flips_dropped": r["flips_dropped"], "relaxed": r["relaxed"], "penetration_repair_tried": r["repair_tried"],
                                                    "penetration_repaired": r["repaired"], "clamp_binding_frames": r["clamp_binding_frames"],
                                                    "hand_too_fast_frames_by_round": r["spin_frames"]})
            if r["grasps"]:
                q_all[side]["held"] = r["grasps"]
            q_all[side]["before"] = raw_q[side]
            added = (r["overlay"] - raw_px[side])[tracked]  # what this track adds over the twin's answers on the picture
            added = added[~np.isnan(added)]
            q_all[side]["overlay_added_px"] = {"p50_p90": pct(added, [50, 90]), "within_budget_share": round(float(np.mean(added <= PX_BUDGET)), 4) if len(added) else None,
                                               "budget_px": PX_BUDGET, "samples": len(added)}
            ext = r["extra"]
            out.setdefault(key, {})[side] = {
                "bodies": np.round(r["bodies"], 4).tolist(), "seen": [bool(x) for x in r["seen"]],
                "reach_ok": [None if math.isnan(x) else bool(x <= REACH_OK_M) for x in r["reach_m"]],
                "q": np.round(r["q"], 4).tolist(), ("hand_q" if robot.hand else "grip_q"): (np.round(ext, 4).tolist() if robot.hand else np.round(ext[:, 0], 4).tolist()),
                "overlay_px": [None if math.isnan(x) else round(float(x), 1) for x in r["overlay"]],
                "palm_ok": [None if np.isnan(x).any() else bool(x.max() <= PALM_OK_DEG) for x in r["axes_deg"]]}
        quality[key] = {**q_all, "mirror_prior": None if prior is None else {"left_samples": prior["samples"], "joint_signs": prior["sign"].tolist(),
                                                                               "mirror_check_m": round(prior["check_m"], 6)},
                        "arm_vs_arm_m_max": round(float(avsa.max()), 4), "arm_vs_arm_over_1cm": int((avsa > PEN_OK_M).sum()),
                        "gate_failure_samples": int(fail.sum()), "penetration_samples": int(pen_fail.sum()),
                        "gate_note": "gate failures: an arm step over step_max_rad, arm through arm or a joint past its range "
                                     "(first person shows these); penetration: an arm over penetration_ok_m in the trunk "
                                     "(third person only: first person hides the trunk)"}
        if key == "t2":
            gate_t2, per_t2, step_t2, pen_t2 = fail, sides, step_max, pen_fail
    best = windows(t, te, per_t2, gate_t2, step_t2, pen_t2)
    out["demo_windows"] = [{k: r[k] for k in ("start_s", "end_s", "score", "both_seen_share", "reach_ok_share", "max_step_rad", "gate_failures",
                                               "overlay_px_p90", "palm_ok_share", "fast_share", "penetration_frames")} for r in best]
    out["quality"] = {"fk_check_m": round(fk_check, 5), "fk_check_deg": round(fk_turn, 3), **quality,
                      "notes": {"before": "the twin's own answers as the viewer drew them: nearest sample, an arm hidden while its hand is not "
                                          "seen (steps only between consecutive samples that both have an answer)",
                                "after": "this track on every sample; reach, overlay and palm on seen (tracked) samples",
                                "overlay": "twin_train.video_terms' measure: the robot's palm point, index and little bases and five tips (gripper: "
                                           "grasp point vs midway between the thumb and index tips) through each sample's camera (samples[].head) and "
                                           "the twin's lens (twin_train.project), confidence-weighted mean px to the measured 2D landmarks; the bases "
                                           "and tips are off by the finger retarget even at the twin's answers, so overlay_added_px (this track minus "
                                           "the answers, same samples) is what smoothing costs",
                                "not_checked": "no room or table is modelled (the twin is body-centred): an arm through a table cannot be seen here"}}
    out["provenance"] = {
        "tool": "local/twin_playback.py", "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "display_only": True,
        "made_from": {"schema": twin.get("schema"), "capture_id": twin.get("source", {}).get("capture_id"), "run": twin.get("source", {}).get("run"),
                      "twin_created_at": twin.get("source", {}).get("created_at"), "samples": len(samples)},
        "robot": {"model": twin["robot"].get("model"), "scale": twin["robot"].get("scale"), "bodies": {k: robots[k].body_names for k in robots if robots[k]}},
        "method": "display smoothing (RTS arm + hand prior): " + __doc__.split("\n\n", 2)[2].strip(),
        "params": {"arm_smoother": {"order": ORDER, "q_arm": Q_ARM, "sig_arm_rad": SIG_ARM, "wcap": WCAP, "wcap_repair": WCAP_REPAIR, "gap_sig_rad": GAP_SIG,
                                    "huber_c": HUBER_C, "huber_iters": HUBER_ITERS, "w_predicted": W_SOURCE["predicted"], "offpic_w": OFFPIC_W,
                                    "soft_band": SOFT_BAND, "conf_sigma_s": CONF_SIGMA_S, "clamp_gain": CLAMP_GAIN, "clamp_win_s": CLAMP_WIN_S,
                                    "clamp_iters": CLAMP_ITERS, "spin_deg_s": SPIN_DEG_S, "palm_m_s": PALM_M_S, "spin_gain": SPIN_GAIN, "spin_win_s": SPIN_WIN_S,
                                    "spin_rounds": SPIN_ROUNDS, "mirror_prior": MIRROR_PRIOR, "arm_gap_ease_s": ARM_GAP_EASE_S, "arm_gap_speed_rad_s": ARM_GAP_SPEED},
                   "hand_prior": {**HAND, "relaxed": RELAXED.tolist(), "link_lengths": "Robot.L: the hand model at its zero pose"},
                   "grasp": {"ease_s": GRASP_EASE_S, "weight": GRASP_W, "contact_m": CONTACT_M, "near_m": GRASP_NEAR_M, "steps": GRASP_STEPS, "curl_rad": GRASP_CURL},
                   "grip_lock": {"smooth_s": GRIP_SMOOTH_S, "on": GRIP_ON, "off": GRIP_OFF, "min_seen_s": GRIP_MIN_S, "gap_s": GRIP_GAP_S},
                   "knobs_tuned_on": "twin 66d945dd only (council 2026-11-20)", "flip_rad": FLIP_RAD, "flip_s": FLIP_S, "flip_rate_rad_s": FLIP_RATE, "repair_s": REPAIR_S, "hold_s": HOLD_S, "ease_s": EASE_S, "weights": W_SOURCE, "w_invalid_reach": W_INVALID_REACH,
                   "w_inside_body": W_INSIDE_BODY, "w_fill": W_FILL, "limits_cutoff_hz_speed_accel_jerk": LIMITS, "limits_kind": "chosen, not measured",
                   "step_max_rad": STEP_MAX_RAD, "min_dt_s": MIN_DT, "frame_s": round(h, 5), "relax_px": RELAX_PX, "relax_gain": RELAX_GAIN, "relax_rounds": RELAX_ROUNDS, "repair_rounds": REPAIR_ROUNDS,
                   "reach_ok_m": REACH_OK_M, "penetration_ok_m": PEN_OK_M, "palm_ok_deg": PALM_OK_DEG, "overlay_added_budget_px": PX_BUDGET},
        "fields": {"t": "samples[].t", "seen": "an observed (tracked) answer anchors this sample", "reach_ok": "the palm (grasp) point within reach_ok_m "
                   "of the hand's target; null without a hand", "overlay_px": "mean pixel miss of the palm point and fingertips (gripper: grasp point) "
                   "on the picture; null without 2D points", "palm_ok": "both palm (claw) axes within palm_ok_deg of the worker's; null without a hand",
                   "q": "arm joints (robot.joints order)", "hand_q / grip_q": "finger joints (robot.hand.joints order) / gripper hinge",
                   "bodies": "as samples[].<side>.<set>.bodies: [x, y, z, qx, qy, qz, qw] per link, Augur frame, robot metres before robot.scale"},
        "seconds": round(time.time() - started, 1)}
    return out


def write_json(path: Path, obj, expect_sha: str | None = None) -> None:
    """Atomically: a temp file beside it (no NaN: browsers reject it), then a rename; with expect_sha, only if the file
    there still has those bytes."""
    tmp = path.with_name(f".{path.name}.tmp-{os.getpid()}")
    try:
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            json.dump(obj, f, separators=(",", ":"), allow_nan=False)
            f.flush()
            os.fsync(f.fileno())
        if expect_sha and hashlib.sha256(path.read_bytes()).hexdigest() != expect_sha:
            raise SystemExit(f"twin_playback: {path} changed while this ran; not overwritten (run again)")
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("twin", type=Path, help="a finished worker_twin.json")
    p.add_argument("--out", help="file, or directory (existing, or ending in /) for <twin name>.playback.json (default: beside the twin)")
    p.add_argument("--in-place", action="store_true", help="add the block to the twin itself (backed up first)")
    a = p.parse_args(argv)
    if a.in_place and a.out:
        p.error("--out and --in-place: pick one")
    raw = a.twin.read_bytes()
    twin = json.loads(raw)
    log = lambda m: print(m, flush=True)  # noqa: E731
    pb = build(twin, log=log)
    sha = hashlib.sha256(raw).hexdigest()
    pb["provenance"]["made_from"].update(file=str(a.twin), sha256=sha)
    if a.in_place:
        backup = a.twin.with_name(f"{a.twin.name}.bak-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')}")
        with open(backup, "xb") as f:  # the bytes this run read, never over an earlier backup
            f.write(raw)
        twin["playback"] = pb
        write_json(a.twin, twin, expect_sha=sha)
        dest = a.twin
        log(f"backed up to {backup}")
    else:
        dest = Path(a.out) if a.out else a.twin.with_name(a.twin.stem + ".playback.json")
        if dest.is_dir() or (a.out or "").endswith(("/", "\\")):
            dest.mkdir(parents=True, exist_ok=True)
            dest = dest / (a.twin.stem + ".playback.json")
        dest.parent.mkdir(parents=True, exist_ok=True)
        write_json(dest, pb)
    log(f"wrote {dest}")
    print(json.dumps({"out": str(dest), "demo_windows": pb["demo_windows"], "fk_check_m": pb["quality"]["fk_check_m"],
                      "seconds": pb["provenance"]["seconds"]}))


if __name__ == "__main__":
    main()
