"""Self-check of local/twin_playback.py on a synthetic twin: a short branch flip is dropped, a gap is bridged without a
jump or a dive to rest (RTS smoother, no overshoot), the finger prior keeps fingertips and stays off the stops, a hand
in a gap is never flat and a held grasp stays closed, every frame stays within the step, speed and joint limits, a side
never seen rests, the JSON block has the viewer's shape, and --in-place backs the twin up before an atomic write.

    python -I local/test_twin_playback.py      (in the container: MuJoCo and the robot models; ~2 min, CPU)
"""
import json
import math
import sys
import tempfile
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parent))
import twin_playback as tp  # noqa: E402

FPS, SECONDS = 30.0, 25.0
FLIP = slice(60, 66)  # 0.2 s on another branch
GAP = (300, 402)      # 3.4 s unseen: eases to rest in the middle


def core_checks():
    t = np.arange(0, 20, 1 / FPS)
    te, h = tp.frame_time(t)
    rng = np.random.default_rng(0)
    # a noisy arm with a lasting 2 rad branch change: the change is swung through within every limit
    r = np.where(t[:, None] < 10, 0.0, 2.0) + rng.normal(0, 0.03, (len(t), 7))
    x = tp.fit(te, h, r, np.ones(len(t)), "arm", -3.0, 3.0)
    v, a, j = tp.derivs(te, x)
    _, vmax, amax, jmax = tp.LIMITS["arm"]
    assert np.abs(np.diff(x, axis=0)).max() <= tp.STEP_MAX_RAD and np.abs(v).max() <= vmax * 1.001, np.abs(v).max()
    assert np.abs(a).max() <= amax * 1.05 and np.abs(j).max() <= jmax * 1.05, (np.abs(a).max(), np.abs(j).max())
    assert abs(x[-1].mean() - 2.0) < 0.05 and abs(x[0].mean()) < 0.05
    # a stall (5 s between two pictures) counts as one frame: no bigger step across it
    t2 = np.r_[np.arange(0, 3, 1 / FPS), 8 + np.arange(0, 3, 1 / FPS)]
    te2, h2 = tp.frame_time(t2)
    x2 = tp.fit(te2, h2, np.where(t2[:, None] < 5, 0.0, 1.5), np.ones(len(t2)), "arm")
    assert np.abs(np.diff(x2, axis=0)).max() <= vmax * h2 * 1.001
    # flips: a 0.2 s excursion goes, a lasting change stays
    vals = np.zeros((len(t), 7))
    vals[200:206, 2] = 1.2
    vals[400:, 3] = 1.2
    assert set(np.where(~tp.keep_mask(te, h, np.arange(len(t)), vals, np.ones(len(t))))[0]) == set(range(200, 206))
    # two branches alternating every 0.2 s, one heavier: the heavier one is kept whole, the other dropped
    alt = np.where((np.arange(len(t)) // 6) % 3 == 2, 1.5, 0.0)[:, None] * np.ones(7)
    k = tp.keep_mask(te, h, np.arange(len(t)), alt, np.ones(len(t)))
    assert (alt[k] == 0).all() and k.sum() == (alt[:, 0] == 0).sum()
    # gaps: slide, ease to rest after HOLD_S, back; continuous
    idx = np.r_[np.arange(0, 100), np.arange(250, 600)]
    r3, w3 = tp.fill(te, idx, np.ones((len(idx), 1)), np.ones(len(idx)), np.zeros(1))
    assert np.abs(np.diff(r3[:, 0])).max() < 0.05 and r3[175, 0] < 0.15 and r3[110, 0] > 0.95 and w3[175] == tp.W_FILL
    print("core: limits, stall, flips, gap fill ok")


def arm_and_hand_checks():
    t = np.arange(0, 12, 1 / FPS)
    te, h = tp.frame_time(t)
    rng = np.random.default_rng(1)
    # RTS arm: a noisy sine with a 2 s gap is followed, bridged without overshoot, and stays within the step cap
    truth = 0.8 * np.sin(2 * math.pi * 0.25 * t)[:, None] * np.ones(7)
    gap = (t >= 5) & (t < 7)
    idx = np.where(~gap)[0]
    w = np.zeros(len(t))
    w[idx] = 1.0
    r = truth + rng.normal(0, 0.03, truth.shape)
    r[gap] = tp.blend(te, idx, r[idx])[gap]
    x, left = tp.arm_fit(te, r, w, tp.WCAP, -3.0 * np.ones(7), 3.0 * np.ones(7))
    ends = truth[[idx[idx < 150][-1], idx[idx >= 210][0]]]
    assert x[gap].max() <= ends.max() + 0.1 and x[gap].min() >= ends.min() - 0.1, (x[gap].min(), x[gap].max(), ends)
    assert np.abs(x - truth)[~gap].max() < 0.1 and np.abs(np.diff(x, axis=0)).max() <= tp.ARM_STEP_CAP + 1e-9 and left == 0
    assert np.abs(x).max() <= 0.8 + 0.1  # no overshoot past the signal
    # a 0.3 s spike of weight-boosted wrong anchors cannot pin the arm (WCAP) and the clamp still holds
    w2 = w.copy()
    r2 = truth.copy()
    r2[100:109] += 1.5
    w2[100:109] = 1000.0
    x2, _ = tp.arm_fit(te, r2, w2, tp.WCAP, -3.0 * np.ones(7), 3.0 * np.ones(7))
    assert np.abs(np.diff(x2, axis=0)).max() <= tp.ARM_STEP_CAP + 1e-9
    # fingers: the prior keeps each fingertip within 4 mm, no joint within 2 % of a stop, DIP follows PIP
    lo, hi = np.array([-0.16, -0.37, -0.477, -0.468]), np.array([1.56, 0.37, 1.549, 1.574])
    L = [0.0477, 0.0295, 0.025]
    v0 = np.array([[0.3, 0.37, 0.6, 1.57], [0.2, -0.37, -0.3, 0.1], [1.2, 0.1, 1.0, 0.2], [0.0, 0.0, 0.0, 0.0]])
    v = tp.finger_prior(v0, 2, lo, hi, L)
    tip = lambda a: tp.chain(L, [a[:, 0], a[:, 0] + a[:, 2], a[:, 0] + a[:, 2] + a[:, 3]])  # noqa: E731
    assert (np.abs(tip(v) - tip(v0)) < 0.004).all(), np.abs(tip(v) - tip(v0))
    assert (v - lo >= 0.02 * (hi - lo)).all() and (hi - v >= 0.02 * (hi - lo)).all(), v
    assert np.allclose(v[:, 3], tp.HAND["C"] * v[:, 2], atol=0.06), v
    # finger gaps: never the all-zero hand, a grasp held through a gap, a hold closes the hand
    vals = np.tile([0.3, 0.0, 0.4, 0.28], (len(idx), 1))
    vals[(t[idx] > 4) & (t[idx] < 8)] = [1.3, 0.0, 1.3, 0.9]  # closed around the gap: a grasp
    rf, _ = tp.hand_fill(te, idx, vals, np.ones(len(idx)), np.ones(len(idx), bool), tp.RELAXED[4:8])
    assert np.abs(rf).sum(axis=1).min() > 0.3 and rf[gap][:, 0].min() > 1.2, rf[gap][:, 0].min()
    rf2, _ = tp.hand_fill(te, np.zeros(0, int), np.zeros((0, 4)), np.zeros(0), np.zeros(0, bool), tp.RELAXED[4:8])
    assert np.abs(rf2).sum(axis=1).min() > 0.3  # never seen: a relaxed hand, not a flat one
    a = tp.hold_share(t, [(3.0, 4.0)])
    assert a[(t >= 3) & (t <= 4)].min() == 1.0 and a[t < 2.8 - 1e-9].max() == 0.0 and a[t > 4.2 + 1e-9].max() == 0.0 and 0 < a[np.argmin(np.abs(t - 2.9))] < 1
    # mesh distance: + outside, - inside a unit cube
    import trimesh

    cube = np.asarray(trimesh.creation.box((1, 1, 1)).triangles)
    assert np.allclose(tp.mesh_gap(cube, np.array([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0]])), [-0.5, 0.5])
    print(f"arm and hand: RTS bridges a 2 s gap within {x[gap].max() - ends.max():+.3f} rad of its ends, fingertips kept, grasps held")


def synthetic_twin(arms):
    """A worker whose left hand is the T2's own hand moving near rest (every answer reaches; its 2D landmarks are the
    robot's own keypoints on the picture), with one flip and one gap; the right hand never seen. Camera: looking 60 deg
    down from the eye, pinhole."""
    import twin_train as tt

    n = int(SECONDS * FPS)
    t = np.arange(n) / FPS
    rest = arms.rest["left"]
    q_true = rest + np.c_[0.4 + 0.15 * np.sin(2 * math.pi * 0.3 * t), np.zeros(n), 0.25 * np.sin(2 * math.pi * 0.2 * t), np.zeros((n, 4))]
    k = [[700.0, 0.0, 640.0], [0.0, 700.0, 360.0], [0.0, 0.0, 1.0]]
    eye = np.array([0.09, 0.0, arms.scale * 1.3])
    cam = Rotation.from_matrix(np.column_stack([[0, -1, 0], [0, 0, -1], [1, 0, 0]])) * Rotation.from_euler("x", -60, degrees=True)
    cam_m = cam.as_matrix()  # cam (OpenCV) -> worker
    hand_q = np.zeros(20)
    robot = tp.Robot(arms)
    samples = []
    for i in range(n):
        q = q_true[i].copy()
        if FLIP.start <= i < FLIP.stop:
            q[2] += 1.3
        lean, yaw = 0.15 + 0.1 * math.sin(2 * math.pi * 0.1 * t[i]), 0.2 * math.sin(2 * math.pi * 0.07 * t[i])
        head = arms.posture(lean, 60.0, 0.0, yaw)[1]
        a = arms.repose("left", math.radians(head["lean_deg"]), q, hand_q)
        site = arms.task.ik_data.site_xpos[arms.site["left"]] * arms.scale
        axes = arms.task.ik_data.site_xmat[arms.site["left"]].reshape(3, 3)
        palm = np.column_stack([np.cross(axes[:, 2], axes[:, 1]), axes[:, 2], axes[:, 1]])  # palm frame: y distal, z palmar
        joints = [None] * 21
        joints[0], joints[9] = (site - 0.09 * axes[:, 2]).tolist(), site.tolist()
        uv = [None] * 21
        for j, p in zip(tt.VID_LM, robot.keypoints_w("left", a["bodies"])):
            c = cam_m.T @ (p - eye)
            uv[j] = [700 * c[0] / c[2] + 640, 700 * c[1] / c[2] + 360, 0.9]
        left = None
        if not GAP[0] <= i < GAP[1]:
            left = {"source": "tracked", "joints": joints, "joints_2d": uv, "wrist_q": Rotation.from_matrix(palm).as_quat().tolist(),
                    "t2": {"q": q.tolist(), "hand_q": hand_q.tolist(), "bodies": a["bodies"], "grasp": a["grasp"], "kind": "estimated",
                           "reach_error_m": 0.0, "approach_error_deg": 0.0, "closing_error_deg": 0.0, "body_penetration_m": 0.0,
                           "finger_tip_miss_m": {str(f): 0.0 for f in range(1, 6)}, "target_inside_body": False}}
        samples.append({"t": round(float(t[i]), 4), "head": {"p": eye.tolist(), "q": cam.as_quat().tolist()},
                        "t2_head": head, "left": left, "right": None})
    twin = {"schema": "augur.worker-twin.v1", "samples": samples, "source": {"capture_id": "synthetic"},
            "body": {"neck_height_m": 1.3906},
            "lens": {"k": k, "image_size": [1280, 720]}, "robot": {"hand": {"model": "T2_31dof_WujiHand"}, "scale": arms.scale}}
    return twin, q_true, rest


def end_to_end():
    import worker_twin as wt

    arms = wt.T2Arms(1.3906)
    twin, q_true, rest = synthetic_twin(arms)
    pb = tp.build(twin, robots={"t2": arms}, log=lambda m: None)
    n = len(twin["samples"])
    json.dumps(pb, allow_nan=False)  # what the browser can parse: no NaN anywhere
    lean = np.radians([s["t2_head"]["lean_deg"] for s in twin["samples"]])
    assert np.abs(np.radians(pb["t2_head"]["lean_deg"]) - lean).max() < 0.01  # the trunk the arms were solved at
    assert pb["display_only"] is True and pb["schema"] == tp.SCHEMA and pb["t"] == [s["t"] for s in twin["samples"]]
    assert all(len(pb["t2_head"][k]) == n for k in ("lean_deg", "yaw_deg", "bodies"))
    for side in ("left", "right"):
        blk = pb["t2"][side]
        assert all(len(blk[k]) == n for k in ("bodies", "seen", "reach_ok", "q", "hand_q", "overlay_px", "palm_ok"))
        assert all(len(b) == 27 and all(len(link) == 7 and None not in link for link in b) for b in blk["bodies"])
    q = np.array(pb["t2"]["left"]["q"])
    assert np.abs(np.diff(q, axis=0)).max() <= tp.STEP_MAX_RAD, np.abs(np.diff(q, axis=0)).max()
    assert np.abs(q[FLIP] - q_true[FLIP]).max() < 0.15, np.abs(q[FLIP] - q_true[FLIP]).max()  # the flip is gone
    mid = (GAP[0] + GAP[1]) // 2
    span = q_true[[GAP[0] - 1, GAP[1]]]
    assert (q[mid] >= span.min(axis=0) - 0.1).all() and (q[mid] <= span.max(axis=0) + 0.1).all(), (q[mid], span)  # bridged, no dive to rest
    hq = np.array(pb["t2"]["left"]["hand_q"])
    assert np.abs(hq[mid]).sum() > 0.3, hq[mid]  # this worker's hand is flat, but a gap eases toward a relaxed curl
    assert not any(pb["t2"]["left"]["seen"][GAP[0]:GAP[1]]) and all(pb["t2"]["left"]["seen"][:FLIP.start])
    assert not pb["t2"]["left"]["seen"][FLIP.start]  # a dropped flip does not anchor
    right = np.array(pb["t2"]["right"]["q"])
    assert np.abs(right - arms.rest["right"]).max() < 1e-6 and not any(pb["t2"]["right"]["seen"])
    assert all(x is None for x in pb["t2"]["right"]["reach_ok"])
    after = pb["quality"]["t2"]["left"]["after"]
    assert after["penetration_over_1cm"] == 0 and after["joint_range_breaches"] == 0 and after["steps_over_0_15_rad"] == 0
    assert after["reach_within_2cm_share_tracked"] > 0.95 and pb["quality"]["fk_check_m"] < 0.002, (after, pb["quality"]["fk_check_m"])
    px = [x for x, s in zip(pb["t2"]["left"]["overlay_px"], pb["t2"]["left"]["seen"]) if s]
    assert np.percentile(px, 90) < 10, np.percentile(px, 90)  # the robot's hand stays on its own picture
    assert pb["quality"]["t2"]["left"]["overlay_added_px"]["p50_p90"][1] < 10
    sc = pb["t2_scaled"]  # the worker-size hand: same layout, arm links untouched, chain FK = MuJoCo's at scale 1
    assert sc["display_only"] and len(sc["left"]["bodies"]) == n and len(sc["left"]["link_scale"]) == 27
    assert np.abs(np.array(sc["left"]["bodies"])[:, :7] - np.array(pb["t2"]["left"]["bodies"])[:, :7]).max() < 1e-9
    assert pb["quality"]["t2_scaled"]["left"]["fk_check_m"] < 2e-4, pb["quality"]["t2_scaled"]["left"]["fk_check_m"]
    # palm per axis: [1, 1, 1] is the unscaled palm; [a, b, c] moves each finger base (link1) by those factors in the wrist
    # roll link's frame, while the finger chains below keep the finger scale
    chain, tips = tp.hand_chain(tp.Robot(arms), "left"), tp.Robot(arms).tips["left"]
    qz = np.zeros((1, 20))
    base = tp.hand_fk(chain, tips, qz)[0][0]
    assert np.allclose(tp.hand_fk(chain, tips, qz, 1.0, palm=[1.0, 1.0, 1.0])[0][0], base)
    k = np.array([0.8, 0.46, 0.8])
    P = tp.hand_fk(chain, tips, qz, 0.6, palm=k)[0][0]
    assert np.allclose(P[[0, 4, 8, 12, 16]], base[[0, 4, 8, 12, 16]] * k), (P[[0, 4, 8]], base[[0, 4, 8]] * k)
    assert np.allclose(P[9] - P[8], 0.6 * (base[9] - base[8]))  # middle finger link2 off link1: the finger scale
    w = pb["demo_windows"]
    assert w and {"start_s", "end_s", "score", "both_seen_share", "reach_ok_share", "max_step_rad", "gate_failures",
                  "overlay_px_p90", "palm_ok_share"} <= set(w[0]) and w[0]["max_step_rad"] <= tp.STEP_MAX_RAD
    print(f"end to end: flip dropped, gap bridged, steps <= {np.abs(np.diff(q, axis=0)).max():.3f} rad, overlay p90 {np.percentile(px, 90):.1f} px")


def in_place():
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "worker_twin.json"
        path.write_text(json.dumps({"samples": [], "x": 1}))
        build = tp.build
        tp.build = lambda twin, pin=True, log=print: {"provenance": {"made_from": {}, "seconds": 0}, "demo_windows": [], "quality": {"fk_check_m": 0}}
        try:
            tp.main([str(path), "--in-place"])
        finally:
            tp.build = build
        backups = list(Path(d).glob("worker_twin.json.bak-*"))
        assert len(backups) == 1 and backups[0].read_bytes() == b'{"samples": [], "x": 1}'
        after = json.loads(path.read_text())
        assert after["x"] == 1 and after["samples"] == [] and after["playback"]["demo_windows"] == [] and not list(Path(d).glob(".*tmp*"))
    print("in place: backed up, written atomically")


if __name__ == "__main__":
    core_checks()
    arm_and_hand_checks()
    in_place()
    end_to_end()
    print("ok")
