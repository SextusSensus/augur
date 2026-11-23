"""Self-check for twin_train.py on a tiny synthetic twin (no capture needed; MuJoCo and the robot models are):
BC fits it (loss falls), the env resets and steps deterministically for a seed, the reward is highest when the robot
tracks the demo exactly, a few PPO iterations run, an objects folder is attached, and the CLI keeps its job contract
(status JSON, metrics.json, curve.json, the last stdout line a JSON summary); two twins join into one reference with
hard run boundaries (two_twin_checks); --synth makes and keeps MimicGen-style variants of a scripted pick-and-place
twin's training instance only, and --randomize trains end to end on the CPU (synth_checks; gpu_synth_checks for the
GPU env, where mujoco_warp is installed).

    /mnt/models/venv/bin/python spatial/service/test_twin_train.py
"""
from __future__ import annotations

import contextlib
import io
import json
import math
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import twin_train as tt  # noqa: E402

# Hands in front of the body: the median arm answers of twin 12db572f's seen, in-reach samples (clear of the trunk).
POSE = {"left": [0.31, -1.18, 0.25, -1.35, 0.88, -0.5, 0.62], "right": [0.92, 1.43, 0.45, 1.88, 1.45, 0.07, -0.85]}
SPANS = [[1.0, 4.0], [10.0, 14.0], [20.5, 24.5]]  # the last overlaps held-out block 7 (21-24 s with BLOCK_S 3)
SEGMENTS = {"schema": "augur.task-segments.v1", "task": "synthetic", "summary": "Moving cups: a test",
            "segments": [{"start_s": a, "end_s": b, "action": "pick cup, place in rack", "objects": ["cup"], "grasp": "right hand"}
                         for a, b in SPANS],
            "primitives": {"pick_place_segments_s": SPANS}}


LENS = {"kind": "assumed", "k": [[700.0, 0.0, 640.0], [0.0, 700.0, 360.0], [0.0, 0.0, 1.0]], "dist": [-0.01, -0.08, 0.001, -0.0005],
        "image_size": [1280, 720]}
# the worker's shoulder height, the T2 trunk's lean and yaw (deg) and hip pivot (Augur frame), the robot's scale
NECK, LEAN, YAW, PIVOT, SCALE = 1.3, 10.0, 20.0, [0.0, 0.72, 0.0], 1.15


def camera() -> tuple[np.ndarray, np.ndarray, list]:
    """A head looking 50 deg down from 22 cm above and 10 cm ahead of the shoulders: (cam -> worker R, eye, q xyzw)."""
    import mujoco
    a = math.radians(50)
    z = np.array([math.cos(a), 0.0, -math.sin(a)])  # optical axis
    x = np.array([0.0, -1.0, 0.0])  # picture right = the worker's right
    rot = np.column_stack([x, np.cross(z, x), z])
    wxyz = np.zeros(4)
    mujoco.mju_mat2Quat(wxyz, rot.ravel())
    return rot, np.array([0.1, 0.0, NECK + 0.22]), [*wxyz[1:], wxyz[0]]


def synthetic_twin(path: Path, seconds: float = 30.0, fps: float = 30.0) -> None:
    """A worker_twin.json in the twin's shape: both hands seen and tracked, the arms swaying about POSE, the fingers
    curling and opening; the right palm's IK answer misses the worker's palm axes (approach 40 deg) for 12 <= t < 18 s.
    The video: a camera (head p, q; LENS) and per hand 2D landmarks that are the robot's own matched keypoints at its
    answer, taken to the worker frame as worker_twin's T2 is posed (shoulders at NECK / SCALE, trunk leaned LEAN and
    turned YAW about PIVOT, then x SCALE) and projected with OpenCV here, independently of twin_train's projection:
    replaying the answers is 0 px off."""
    import cv2
    sim = tt.build_sim()
    rot, eye, quat = camera()
    yaw, lean = math.radians(YAW), math.radians(LEAN)
    turn = np.array([[math.cos(yaw), -math.sin(yaw), 0], [math.sin(yaw), math.cos(yaw), 0], [0, 0, 1]]) @ \
        np.array([[math.cos(lean), 0, math.sin(lean)], [0, 1, 0], [-math.sin(lean), 0, math.cos(lean)]])
    pivot = np.array([PIVOT[0], -PIVOT[2], PIVOT[1]])
    lift = np.array([0.0, 0.0, NECK / SCALE - sim.shoulders[2]])
    samples, answers = [], []
    for i, t in enumerate(np.arange(0.0, seconds, 1.0 / fps)):
        s = {"t": round(float(t), 4), "photo": {"video": 0, "t_s": round(float(t), 4)}}
        for j, side in enumerate(tt.SIDES):
            q = [v + 0.15 * math.sin(2 * math.pi * 0.3 * t + k + j) for k, v in enumerate(POSE[side])]
            hand = [0.25 + 0.2 * math.sin(2 * math.pi * 0.4 * t + 0.3 * k) for k in range(20)]
            wrong = side == "right" and 12.0 <= t < 18.0
            s[side] = {"wrist_q": [0.0, 0.0, 0.0, 1.0],
                       "t2": {"q": q, "hand_q": hand, "kind": "estimated", "finger_tip_miss_m": {str(f): 0.0 for f in range(1, 6)},
                              "reach_error_m": 0.001, "approach_error_deg": 40.0 if wrong else 5.0, "closing_error_deg": 5.0}}
        s["head"], s["t2_head"] = {"p": eye.tolist(), "q": quat}, {"lean_deg": LEAN, "yaw_deg": YAW}
        answers.append(np.concatenate([[*s[side]["t2"]["q"], *s[side]["t2"]["hand_q"]] for side in tt.SIDES]))
        samples.append(s)
    kp = tt.fk(sim, np.clip(answers, sim.lo, sim.hi))  # (samples, 18, 3), sim frame
    world = SCALE * (pivot + (kp + lift - pivot) @ turn.T)  # worker metres
    for s, w in zip(samples, world):
        for j, side in enumerate(tt.SIDES):
            pts = w[tt.NK * j:tt.NK * (j + 1)]  # wrist, then VID_LM's order
            cam = (pts - eye) @ rot
            if (cam[:, 2] < 0.1).any() or (np.hypot(cam[:, 0], cam[:, 1]) > cam[:, 2]).any():  # a hand within 45 deg of the axis
                continue
            uv = cv2.projectPoints(cam.reshape(-1, 1, 3), np.zeros(3), np.zeros(3), np.array(LENS["k"]), np.array(LENS["dist"]))[0][:, 0]
            j2 = [[*uv[0], 0.9]] * 21  # the wrist and the unmatched landmarks: the robot wrist's point
            j3 = [pts[0].tolist()] * 21
            for n, lm in enumerate(tt.VID_LM):
                j2[lm], j3[lm] = [*uv[n + 1], 0.9], pts[n + 1].tolist()
            s[side].update(joints_2d=[[round(float(v), 3) for v in p] for p in j2], joints=j3)
    names = {side: [n for n in tt.NAMES[tt.NS * j:tt.NS * j + 7]] for j, side in enumerate(tt.SIDES)}
    hands = {side: [n for n in tt.NAMES[tt.NS * j + 7:tt.NS * (j + 1)]] for j, side in enumerate(tt.SIDES)}
    path.write_text(json.dumps({"schema": "augur.worker-twin.v1", "synthetic": True, "source": {"capture_id": "synthetic"},
                                "lens": LENS, "body": {"neck_height_m": NECK},
                                "robot": {"scale": SCALE, "reach_ok_m": 0.02, "pivot_m": PIVOT, "joints": names, "hand": {"joints": hands}},
                                "samples": samples}))


# A pinch from above (found by a search over the Wuji finger joints): PINCH has the thumb and index tips 7.6 cm apart,
# 9.6 cm below the palm point, SQUEEZE 3 cm apart at about the same place. Finger order as NAMES: thumb first.
PINCH = np.array([1.08, -0.126, -0.286, -0.037] + [0.823, 0.093, 0.627, 0.016] + [0.823, 0.0, 0.627, 0.016] * 3)
SQUEEZE = np.array([1.111, 0.113, 0.064, 0.127] + [0.858, 0.093, 0.737, 0.012] + [0.858, 0.0, 0.737, 0.012] * 3)
PICK_SPANS = [[10.5, 15.5], [20.0, 25.0]]  # the second overlaps held-out block 7 (21-24 s with BLOCK_S 3)
PICK_SEGMENTS = {"schema": "augur.task-segments.v1", "task": "synthetic", "summary": "Moving bowls: a scripted test",
                 "segments": [{"start_s": a, "end_s": b, "action": "pick cup, place in rack", "objects": ["cup"], "grasp": "right hand"}
                              for a, b in PICK_SPANS],
                 "primitives": {"pick_place_segments_s": PICK_SPANS}}
PICK_AT, CARRY = np.array([0.30, -0.15, 0.84]), np.array([0.0, 0.10, 0.0])  # robot metres, sim frame
PICK_CUP = dict(radius=(0.02, 0.045), half=0.02, mass=0.1)  # the stand-in for pick_twin: a low bowl that slides upright


def pick_twin(path: Path, seconds: float = 30.0, fps: float = 30.0) -> None:
    """A worker_twin.json whose right hand really moves a stand-in (PICK_CUP, as wide as its grip) in the sim: per
    PICK_SPANS segment it comes down over it with the pinch wide open, closes onto it and holds still (the grasp step,
    so the stand-in is centred between those tips), slides it CARRY along the support with a slight squeeze, holds still
    (the release step), opens and rises. The arm by twin_train.ik_arm (the palm kept facing down); the left hand is never
    seen; no video."""
    import mujoco
    sim, ease = tt.build_sim(), lambda x: x * x * (3 - 2 * x)
    d = mujoco.MjData(sim.m)
    q0 = sim.default.copy()
    q0[tt.NS:tt.NS + 7] = POSE["right"]
    lo, hi = sim.lo[tt.NS + 7:], sim.hi[tt.NS + 7:]
    wide, hold, carry = (np.clip(PINCH + x * (SQUEEZE - PINCH), lo, hi) for x in (-0.5, 0.1, 0.25))

    def at(fingers):  # base keypoints and the thumb-index midpoint with the arm at POSE
        q = q0.copy()
        q[tt.NS + 7:] = fingers
        kp = tt.fk(sim, q[None])[0][tt.NK:]
        return kp[:4], (kp[4] + kp[5]) / 2
    base, mid = at(hold)
    d_h, d_w = PICK_AT - mid, PICK_AT - at(wide)[1]  # hand shifts putting the held / wide pinch's centre on the stand-in
    up = np.array([0.0, 0.0, 0.15])
    keys = [(0.0, d_w + up, wide)]
    for s in (a for a, _ in PICK_SPANS):
        keys += [(s, d_w + up, wide), (s + 1.0, d_w, wide), (s + 1.5, d_h, hold), (s + 1.9, d_h, hold), (s + 2.2, d_h, carry),
                 (s + 3.4, d_h + CARRY, carry), (s + 3.7, d_h + CARRY, carry), (s + 4.2, d_h + CARRY, wide), (s + 5.0, d_h + CARRY + up, wide)]
    keys.append((seconds, keys[-1][1], wide))
    samples, q = [], q0.copy()
    for t in np.arange(0.0, seconds, 1.0 / fps):
        n = max(i for i, k in enumerate(keys) if k[0] <= t)
        (ta, da, fa), (tb, db, fb) = keys[n], keys[min(n + 1, len(keys) - 1)]
        x = ease(min(max((t - ta) / (tb - ta), 0.0), 1.0)) if tb > ta else 1.0
        q[tt.NS + 7:] = (1 - x) * fa + x * fb
        q, _ = tt.ik_arm(sim, d, q, base + (1 - x) * da + x * db, 1)
        samples.append({"t": round(float(t), 4), "photo": {"video": 0, "t_s": round(float(t), 4)},
                        "right": {"t2": {"q": q[tt.NS:tt.NS + 7].tolist(), "hand_q": q[tt.NS + 7:].tolist(), "kind": "estimated",
                                         "finger_tip_miss_m": {str(f): 0.0 for f in range(1, 6)}, "reach_error_m": 0.001,
                                         "approach_error_deg": 5.0, "closing_error_deg": 5.0}}})
    names = {side: tt.NAMES[tt.NS * j:tt.NS * j + 7] for j, side in enumerate(tt.SIDES)}
    hands = {side: tt.NAMES[tt.NS * j + 7:tt.NS * (j + 1)] for j, side in enumerate(tt.SIDES)}
    path.write_text(json.dumps({"schema": "augur.worker-twin.v1", "synthetic": True, "source": {"capture_id": "synthetic-pick"},
                                "robot": {"scale": 1.0, "reach_ok_m": 0.02, "joints": names, "hand": {"joints": hands}},
                                "samples": samples}))


def gpu_checks(sim, ref, policy) -> None:
    """The batched MuJoCo Warp env (twin_gpu.py), on Warp's CPU device so no GPU slot is needed; skipped where
    mujoco_warp is not installed (it lives in the sim GPU venv, AUGUR_PYTHON_SIM_GPU)."""
    try:
        import mujoco_warp  # noqa: F401
        import twin_gpu
    except ImportError:
        print("test_twin_train: GPU sim checks skipped (no mujoco_warp in this Python)")
        return
    inst = ref.instances[0]
    specs = [(100, 30, []), (inst["appear"], 30, [inst["id"]])]
    a, b = twin_gpu.GpuVecEnv(sim, ref, 2, 0, device="cpu"), twin_gpu.GpuVecEnv(sim, ref, 2, 0, device="cpu")
    oa, ta = a.reset(specs)
    ob, _ = b.reset(specs)
    assert oa.shape == (2, tt.NO) and np.array_equal(oa, ob) and list(ta) == [100, inst["appear"]]
    cpu = tt.TwinEnv(sim, ref, 0, terminate=False)
    assert np.allclose(oa[0], cpu.reset(*specs[0]), atol=1e-4)  # the same observation as the CPU env at a reset
    for _ in range(10):
        act = np.array([ref.q[t + 1] for t in a.t])
        sa, sb = a.step(act, auto=False), b.step(act, auto=False)
        assert np.array_equal(sa[0], sb[0]) and np.array_equal(sa[1], sb[1]), "repeatable on the Warp CPU device"
    gap = twin_gpu.sim_gap(sim, ref, twin_gpu.GpuVecEnv(sim, ref, 2, 0, device="cpu"), specs, ref.scale)
    assert gap["palm_m"]["p90"] < 0.01 and gap["self_collision_agreement"] > 0.8, gap  # the same robot, within a cm
    # the video term: the same function on both; on the same actions the two sims' pixel errors agree within a few px
    g = twin_gpu.GpuVecEnv(sim, ref, 1, 0, device="cpu")
    g.reset([(100, 20, [])])
    cpu.reset(100, 20, [])
    for _ in range(20):
        act = ref.q[cpu.t + 1]
        ic, ig = cpu.step(act)[3], g.step(act[None], auto=False)[3][0]
        assert ((ic[29:31] >= 0) == (ig[29:31] >= 0)).all() and np.abs(ic[29:31] - ig[29:31]).max() < 5, (ic[29:31], ig[29:31])
    # an episode that ends is followed by a new one (auto reset), observed from its own start
    a.reset([(100, 2, []), (300, 50, [])])
    for _ in range(3):
        o, _, done, _, t = a.step(np.array([ref.q[x + 1] for x in a.t]), auto=True)
    assert a.t[1] == 303 and a.t[0] != 103 and np.isfinite(o).all(), list(a.t)
    # a twin without pick-and-place instances (no segments) steps too
    bare = SimpleNamespace(**vars(ref))
    bare.instances = []
    g = twin_gpu.GpuVecEnv(sim, bare, 2, 0, device="cpu")
    g.reset([(100, 5, []), (200, 5, [])])
    assert np.isfinite(g.step(np.array([ref.q[x + 1] for x in g.t]))[1]).all()
    a.config({"primitive": 0.5, "chain": 0.0}, True)
    ac, curve, _, (its, _), _ = tt.train_rl(a, ref, policy, seconds=600, seed=0, device="cpu", iterations_max=2)
    assert its == 2 and all(math.isfinite(c["mean_reward"]) for c in curve), curve


def two_twin_checks(tmp: Path) -> None:
    """Two runs of one worker (30 s without task segments, 24 s with two pick-and-place segments) joined into one
    reference: each keeps its own held-out blocks, nothing (stretch, BC window, look-ahead, episode, chain, replay target)
    crosses the join, training runs end to end on the CPU, metrics come overall and per run, the split key covers both
    twins (a resume with another set is refused), and one twin goes through join untouched."""
    import torch
    a, b, c = (tmp / f"run_{x}" / "worker_twin.json" for x in "abc")
    for p in (a, b, c):
        p.parent.mkdir()
    synthetic_twin(a, seconds=30.0)
    synthetic_twin(b, seconds=24.0)
    spans = SPANS[:2]
    segs_b = dict(SEGMENTS, segments=SEGMENTS["segments"][:2], primitives={"pick_place_segments_s": spans})
    (b.parent / "task_segments.json").write_text(json.dumps(segs_b))  # run a: none beside it
    sim = tt.build_sim()
    refs = [tt.load_twin(p) for p in (a, b)]
    tt.prepare(refs[0], sim, None)
    tt.prepare(refs[1], sim, segs_b)
    ka, kb = refs[0].K, refs[1].K
    assert tt.join(refs[:1]) is refs[0] and (refs[0].last == ka - 1).all()  # one twin: as before
    j = tt.join(refs)
    assert j.K == ka + kb == 1350 and list(j.run_start) == [0, ka] and j.last[ka - 1] == ka - 1 and j.last[ka] == j.K - 1
    # each run's own held-out blocks, unchanged by the join, with training and held-out steps in both
    for r, s in zip(refs, (0, ka)):
        part = j.val[s:s + r.K]
        assert np.array_equal(part, r.val) and part.any() and (~part).any() and np.array_equal(j.q[s:s + r.K], r.q)
    runs = j.provenance["runs"]
    assert [x["seconds"] for x in runs] == [30.0, 24.0] and all(x["held_out_steps"] > 0 and x["train_steps"] > 0 for x in runs), runs
    assert runs[0]["segments"] is None and j.provenance["twin"] == [str(a), str(b)]
    # no stretch spans the join, and BC sees exactly each run's own windows (held-out samples bit for bit)
    assert all(j.last[x] == j.last[y - 1] for x, y, _ in j.stretches)
    rng = np.random.default_rng(0)
    data = tt.bc_data(sim, j, rng)
    alone = [tt.bc_data(sim, r, np.random.default_rng(0)) for r in refs]
    for n in range(3):
        assert np.array_equal(data["val"][n], np.concatenate([x["val"][n] for x in alone]))
    assert len(data["train"][0]) == sum(len(x["train"][0]) for x in alone)
    # the look-ahead pads at run a's end exactly as run a alone does, and run b's first step looks into run b only
    for t in (ka - 6, ka - 1):
        assert np.array_equal(tt.base_obs(j.q[t], j.qd[t], j.kp[t], j, t), tt.base_obs(j.q[t], j.qd[t], j.kp[t], refs[0], t))
    assert np.array_equal(tt.base_obs(j.q[ka], j.qd[ka], j.kp[ka], j, ka), tt.base_obs(j.q[ka], j.qd[ka], j.kp[ka], refs[1], 0))
    # instances: run b's, at their own steps after run a's; episodes, chains and RL resets stay in one run
    assert [i["a"] - ka for i in j.instances] == [i["a"] for i in refs[1].instances] and len(j.instances) == 2
    assert all(i["run"] == 1 and j.last[i["appear"]] == j.last[i["end"]] for i in j.instances)
    sim2 = tt.build_sim(None, j.instances)
    env = tt.TwinEnv(sim2, j, seed=0)
    look = max(tt.FUTURE)
    assert all(j.last[s] == j.last[s + tt.TRACK_STEPS + look] for s in env.track_starts) and env.primitives
    assert all(j.last[j.instances[x]["a"]] == j.last[j.instances[y]["a"]] for x, y in env.chains)
    env.reset(ka - 5, 50, [])
    assert env.end == ka - 1  # an episode asked to run past run a's end stops there
    assert np.array_equal(tt.controllers(j)["replay"](None, np.array([ka - 1])), j.q[[ka - 1]])
    assert (j.slew >= tt.SLEW_MIN).all() and np.isfinite(j.slew).all()
    # several twins must be one robot at one size: another scale is refused, naming that twin
    other = json.loads(a.read_text())
    other["robot"]["scale"] = 1.3
    c.write_text(json.dumps(other))
    try:
        tt.same_robot([refs[0], tt.load_twin(c)])
        raise AssertionError("a twin at another robot scale must be refused")
    except ValueError as error:
        assert "run_c" in str(error) and "scale" in str(error), error
    # the split key covers both twins; one twin's keeps its shape
    key = tt.split_key(j, SimpleNamespace(segments=None, objects=None))
    assert key["twin"] == [str(a.resolve()), str(b.resolve())] and key["segments"][0] is None and key["segments_sha"][1], key
    assert isinstance(tt.split_key(refs[0], SimpleNamespace(segments=None, objects=None))["twin"], str)
    moved = dict(key, twin=["/elsewhere/a.json", "/elsewhere/b.json"], segments=[None, "/elsewhere/task_segments.json"])
    tt.check_key(moved, key, Path("checkpoint.pt"))  # the same twins at other paths (a ledger moved to another machine)
    try:
        tt.check_key(dict(key, twin_sha=[key["twin_sha"][0], "0" * 16]), key, Path("checkpoint.pt"))
        raise AssertionError("another twin's content must be refused")
    except tt.ResumeRefused as error:
        assert str(error).startswith("start fresh") and "twin_sha" in str(error), error
    # BC, PPO and the evaluation over the joined runs, on the CPU; metrics per run
    policy, _ = tt.train_bc(data, seconds=60, seed=0, device="cpu", epochs_max=3)
    vec = tt.VecEnv(sim2, j, workers=1, seed=0)
    try:
        ac, curve, opt, (its, steps), _ = tt.train_rl(vec, j, policy, seconds=120, seed=0, device="cpu", iterations_max=2)
        assert its == 2 and all(math.isfinite(x["mean_reward"]) for x in curve), curve
        m = tt.evaluate(vec, j, tt.controllers(j, policy, ac, torch)["rl"])
        assert [x["twin"] for x in m["per_run"]] == [str(a), str(b)], m["per_run"]
        assert all(x[s]["scored_hand_steps"] > 0 for x in m["per_run"] for s in ("train", "val")), m["per_run"]
        assert m["per_run"][1]["task"]["train"]["instances"] == 2 and m["per_run"][0]["task"]["train"]["instances"] == 0
        assert m["train"]["scored_hand_steps"] == sum(x["train"]["scored_hand_steps"] for x in m["per_run"])
    finally:
        vec.close()
    # the CLI with two twins: metrics overall and per run, every twin in provenance and the split key
    out, buf = tmp / "out_two", io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = tt.main([str(a), str(b), str(out), "--stage", "bc", "--minutes", "0.5", "--workers", "1",
                        "--status", str(tmp / "status_two.json")])
    last = json.loads(buf.getvalue().strip().splitlines()[-1])
    assert code == 0 and last["ok"], last
    metrics = json.loads((out / "metrics.json").read_text())
    assert len(metrics["metrics"]["bc"]["per_run"]) == 2 and len(metrics["headline"]["bc"]["per_run"]) == 2
    assert metrics["headline"]["bc"]["per_run"][0]["val_fingertip_error_m"] is not None
    prov = metrics["provenance"]
    assert [x["twin"] for x in prov["runs"]] == [str(a), str(b)] and prov["split_key"] == key, prov["split_key"]
    assert prov["segments"] == [None, str(b.parent / "task_segments.json")] and "task_segments.json" in prov["join"]
    assert torch.load(out / "bc.pt", map_location="cpu", weights_only=False)["provenance"]["twin"] == [str(a), str(b)]
    # a resume of these two runs with run a alone is refused (another set of twins, so another split)
    torch.save({"schema": tt.SCHEMA, "kind": "rl_checkpoint", "ac": ac.state_dict(), "opt": opt.state_dict(), "iterations": its,
                "env_steps": steps, "rl_minutes": 0.1, "obs": tt.NO, "joints": tt.NAMES, "residual_rad": dict(tt.RES),
                "twin": prov["twin"], "lineage": [], "split": key}, out / "checkpoint.pt")
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        code = tt.main([str(a), str(tmp / "out_one"), "--resume", str(out), "--minutes", "3", "--workers", "1",
                        "--status", str(tmp / "status_one.json")])
    status = json.loads((tmp / "status_one.json").read_text())
    assert code == 1 and "twin" in status["message"] and "start fresh" in status["message"], status
    # --segments is for one twin only
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        code = tt.main([str(a), str(b), str(tmp / "out_seg"), "--segments", str(b.parent / "task_segments.json"),
                        "--status", str(tmp / "status_seg.json")])
    assert code == 1 and "--segments" in json.loads((tmp / "status_seg.json").read_text())["message"]


def synth_checks(tmp: Path) -> None:
    """pick_twin (one training instance, one held out): --synth varies the training one only, keeps the variants its
    replay completes, every kept window copied from training steps; BC gets them as their own split (the real samples
    bit for bit as without), RL resets reach them; --randomize draws per episode, leaves the shared model nominal and a
    given spec nominal; the CLI with --synth, --synth-focus and --randomize trains BC and RL end to end on the CPU and
    writes the gate (real held-out numbers only) and the synthetic block."""
    import torch
    cup, tt.CUP = tt.CUP, PICK_CUP
    try:
        path = tmp / "pick" / "worker_twin.json"
        path.parent.mkdir()
        pick_twin(path)
        (path.parent / "task_segments.json").write_text(json.dumps(PICK_SEGMENTS))
        ref = tt.load_twin(path)
        tt.prepare(ref, tt.build_sim(), PICK_SEGMENTS)
        assert [i["val"] for i in ref.instances] == [False, True], ref.instances
        sim = tt.build_sim(None, ref.instances)
        focus = [1, {"run": 0, "steps": [300, 310]}]
        syn = tt.make_synthetic(sim, ref, 4, 0.5, focus, 0, 2, cache=tmp / "synth_cache")
        b = syn.block
        again = tt.make_synthetic(sim, ref, 4, 0.5, focus, 0, 2, cache=tmp / "synth_cache")  # a later round: all reused
        assert again.block["cache"] == {"dir": str(tmp / "synth_cache"), "variants_reused": 12, "variants_made": 0}, again.block["cache"]
        assert again.block["kept"] == b["kept"] and np.array_equal(again.ref.q, syn.ref.q)
        print(f"test_twin_train: --synth {b['asked']} variants in {b['seconds']} s ({b['seconds_per_variant']} s each, 2 workers); "
              f"from the cache {again.block['seconds']} s")
        assert 0 < b["kept"] <= b["generated"] <= b["asked"] == 4 * tt.SYNTH_FOCUS_X and b["success_rate"] > 0, b
        assert [r["id"] for r in b["per_instance"]] == [0] and b["per_instance"][0]["focus"] and b["per_instance"][0]["source_replay_success"], b
        assert b["excluded"] == [{"id": 1, "name": "cup", "reason": "held out"}] and b["focus"]["held_out_ignored"] == [1], b
        assert b["cache"]["variants_made"] == 12 and b["cache"]["variants_reused"] == 0
        # nothing from held-out steps: every kept window is instance 0's, copied from its training window, after the real steps
        src, out, look = ref.instances[0], syn.ref, max(tt.FUTURE)
        assert not ref.val[src["appear"]:src["end"] + look + 1].any() and len(syn.windows) == b["kept"] == len(out.instances) - 2
        assert all(x is y for x, y in zip(out.instances, ref.instances)) and out.stretches is ref.stretches
        for k in tt.STEP_KEYS:  # the real steps untouched
            assert np.array_equal(getattr(out, k)[:ref.K], getattr(ref, k), equal_nan=getattr(ref, k).dtype.kind == "f"), k
        grip = lambda r, k: r.kp[k, [tt.NK + g for g in tt.GRASP]].mean(axis=0)  # noqa: E731  the right hand's grasp point
        for (a, e), inst in zip(syn.windows, out.instances[2:]):
            assert inst["synthetic"] and inst["source"] == 0 and not inst["val"] and a >= ref.K and (out.last[a:e] == e - 1).all()
            assert np.array_equal(out.seen[a:e], ref.seen[src["appear"]:src["end"] + 1]) and not out.val[a:e].any() and not out.uvc[a:e].any()
            assert a == inst["appear"] < inst["kg"] < inst["kr"] < inst["end"] == e - 1 and inst["slot"] == src["slot"]
            # the hand grasps and lets go where the moved object and target are (the IK's tolerance on the hand's base
            # keypoints, about doubled out at the fingertips)
            assert max(np.linalg.norm(grip(out, inst["kg"]) - inst["pick"]), np.linalg.norm(grip(out, inst["kr"]) - inst["place"])) < 2 * tt.SYNTH_IK_M
            assert np.linalg.norm(inst["pick"] - src["pick"]) > 1e-4 and np.allclose(grip(ref, src["kg"]), src["pick"])
        # BC: the real samples exactly as without --synth, the synthetic ones their own split at weight x 0.5
        data, plain = tt.bc_data(sim, out, np.random.default_rng(0), syn.windows), tt.bc_data(sim, ref, np.random.default_rng(0))
        assert all(np.array_equal(data[s][n], plain[s][n]) for s in ("train", "val") for n in range(3))
        assert len(data["synthetic"][0]) > 0 and 0 < data["synthetic"][2].max() <= 0.5 + 1e-6
        policy, _ = tt.train_bc(data, seconds=60, seed=0, device="cpu", epochs_max=2)
        # RL resets: the real primitive and the kept variants (W x their count against it)
        env = tt.TwinEnv(sim, out, seed=0)
        assert env.primitives == [0] and env.synth == [i["id"] for i in out.instances[2:]]
        env.mix = {"primitive": 1.0, "chain": 0.0}
        starts = set()
        for _ in range(40):
            env.reset_random()
            starts.add(env.t)
        assert src["appear"] in starts and starts & {i["appear"] for i in out.instances[2:]}, starts
        # --randomize: a drawn episode has its own model fields (inside its reset and step only) and moved object start
        nominal = {k: getattr(sim.m, k).copy() for k in tt.DR_FIELDS}
        rnd = tt.TwinEnv(sim, ref, seed=1, terminate=False, randomize=True)
        rnd.mix = {"primitive": 1.0, "chain": 0.0}
        rnd.reset_random()
        first, slot = rnd.dr, sim.slots[src["slot"]]
        node = int(sim.m.body_bvhadr[slot["body"]])  # the CPU's own bounding box of the cup body, compiled at the nominal radius
        bvh0 = sim.m.bvh_aabb[node].copy()
        with rnd._params():
            assert np.isclose(sim.m.geom_friction[0, 0], nominal["geom_friction"][0, 0] * first["friction"])
            g = int(np.flatnonzero(slot["geoms"])[0])
            assert np.isclose(sim.m.geom_size[g, 0], nominal["geom_size"][g, 0] * first["radius"][src["slot"]])
            assert np.isclose(sim.m.bvh_aabb[node, 3], bvh0[3] * first["radius"][src["slot"]])
        assert np.allclose(rnd.d.xpos[slot["body"]][:2], src["pick"][:2] + first["object"][0, :2], atol=1e-6)
        for _ in range(30):
            _, r, _, _ = rnd.step(ref.q[min(rnd.t + 1, ref.last[rnd.t])])
            assert math.isfinite(r)
        rnd.reset_random()
        assert rnd.dr["friction"] != first["friction"] and all(np.array_equal(getattr(sim.m, k), v) for k, v in nominal.items())
        assert np.array_equal(sim.m.bvh_aabb[node], bvh0)
        assert np.array_equal(rnd.reset(100, 10, []), tt.TwinEnv(sim, ref, 0).reset(100, 10, [])) and rnd.dr is None
        plain_env = tt.TwinEnv(sim, ref, 0, terminate=False)  # no randomize, but given a draw: applied, then nominal again
        plain_env.reset(src["appear"], 20, [0], dr=first)
        plain_env.step(ref.q[plain_env.t + 1])
        with plain_env._params():
            assert np.isclose(sim.m.geom_friction[0, 0], nominal["geom_friction"][0, 0] * first["friction"])
        assert all(np.array_equal(getattr(sim.m, k), v) for k, v in nominal.items()) and np.array_equal(sim.m.bvh_aabb[node], bvh0)
        # PPO on randomized envs over the kept variants, then the evaluation on the real reference only
        vec = tt.VecEnv(sim, out, workers=1, seed=0, randomize=True)
        try:
            ac, curve, _, (its, _), _ = tt.train_rl(vec, ref, policy, seconds=120, seed=0, device="cpu", iterations_max=2)
            assert its == 2 and all(math.isfinite(c["mean_reward"]) for c in curve), curve
            m = tt.evaluate(vec, ref, tt.controllers(ref, policy, ac, torch)["rl"])
            assert m["task"]["train"]["instances"] == 1 and m["task"]["val"]["instances"] == 1 and len(m["task"]["per_instance"]) == 2
        finally:
            vec.close()
        gpu_synth_checks(sim, ref, syn)
        # the CLI: --synth with a focus file, --randomize, BC and RL; the gate holds the real held-out numbers
        focus = tmp / "focus.json"
        focus.write_text(json.dumps([0]))
        run, buf = tmp / "pick_out", io.StringIO()
        with contextlib.redirect_stdout(buf):
            os.environ["AUGUR_TWIN_SYNTH_CACHE"] = str(tmp / "synth_cache")
            try:
                code = tt.main([str(path), str(run), "--minutes", "5", "--workers", "1", "--synth", "2", "--synth-weight", "0.5",
                                "--synth-focus", str(focus), "--randomize", "--seed", "3", "--synth-seed", "0",
                                "--status", str(tmp / "status_pick.json")])
            finally:
                del os.environ["AUGUR_TWIN_SYNTH_CACHE"]
        last = json.loads(buf.getvalue().strip().splitlines()[-1])
        metrics = json.loads((run / "metrics.json").read_text())
        assert code == 0 and last["ok"], last
        sb, gate = metrics["synthetic"], metrics["gate"]
        rl_ran = metrics["metrics"].get("rl") is not None  # PPO with --randomize ran above already (train_rl on VecEnv)
        assert sb["simulation"] and sb["asked"] == 2 * tt.SYNTH_FOCUS_X and sb["kept"] > 0 and sb["bc_samples"] > 0, sb
        assert sb["used_for"] == ["bc", "rl_resets"][:2 if rl_ran else 1] and sb["focus"]["instances"] == [0] and sb["excluded"][0]["id"] == 1, sb
        assert gate["schema"] == tt.GATE_SCHEMA and gate["policy"] == ("rl" if rl_ran else "bc") and len(gate["split_key_sha"]) == 16, gate
        assert gate["backend"] == "mujoco" and gate["device"] == "cpu"
        if not rl_ran:
            print("test_twin_train: the --synth --randomize CLI run had no time left for RL (loaded host): BC and the gate checked")
        for name in ("replay", "bc", "rl")[:3 if rl_ran else 2]:  # the gate is the real held-out numbers: one held-out instance, real stretches
            val = metrics["metrics"][name]["val"]
            assert gate[name]["fingertip_error_m"]["p90"] == val["fingertip_error_m"]["p90"] and gate[name]["task_success"]["n"] == 1, gate[name]
            assert gate[name]["scored_hand_steps"] == val["scored_hand_steps"] and gate[name]["jitter"] == val["jitter"]
            assert len(metrics["metrics"][name]["task"]["per_instance"]) == 2
        assert gate["replay"]["task_success"]["k"] == 1 and gate["replay"]["task_success"]["wilson95"] == tt.wilson(1, 1)
        assert metrics["settings"]["randomize"] == json.loads(json.dumps(tt.DR)) and metrics["provenance"]["randomize"]["fields"]
        assert metrics["provenance"]["synthetic_demos"]["kept"] == sb["kept"] and (not rl_ran or metrics["training"]["this_run"]["iterations"] > 0)
        assert sb["cache"] == {"dir": str(tmp / "synth_cache"), "variants_reused": 6, "variants_made": 0} and sb["seed"] == 0, sb["cache"]
        bc_prov = torch.load(run / "bc.pt", map_location="cpu", weights_only=False)["provenance"]
        assert metrics["provenance"]["bc_samples"]["synthetic"] == sb["bc_samples"] and bc_prov["synthetic_demos"]["kept"] == sb["kept"]
        assert metrics["provenance"]["split_key"] == tt.split_key(ref, SimpleNamespace(segments=None, objects=None))  # synth not in it
    finally:
        tt.CUP = cup


def gpu_synth_checks(sim, ref, syn) -> None:
    """twin_gpu.GpuVecEnv with --randomize over the kept --synth variants, on Warp's CPU device (skipped where
    mujoco_warp is not installed): a given spec is nominal (as the plain GPU env), a drawn world holds its own model
    fields and follows the CPU env given the same draw within the sims' gap, and drawn episodes reach the variants."""
    try:
        import mujoco_warp  # noqa: F401
        import twin_gpu
    except ImportError:
        print("test_twin_train: GPU --randomize / --synth checks skipped (no mujoco_warp in this Python)")
        return
    specs = [(ref.instances[0]["appear"], 40, [0]), (100, 40, [])]
    plain = twin_gpu.GpuVecEnv(sim, ref, 2, 0, device="cpu")
    rnd = twin_gpu.GpuVecEnv(sim, syn.ref, 2, 0, device="cpu", randomize=True)
    assert np.allclose(plain.reset(specs)[0], rnd.reset(specs)[0], atol=1e-5) and not rnd.drawn.any()
    for _ in range(20):
        act = np.array([ref.q[t + 1] for t in plain.t])
        a, b = plain.step(act, auto=False), rnd.step(act, auto=False)
    assert np.allclose(a[0], b[0], atol=1e-3) and np.allclose(a[1], b[1], atol=1e-3), (np.abs(a[0] - b[0]).max(), np.abs(a[1] - b[1]).max())
    rnd.config({"primitive": 1.0, "chain": 0.0}, True)
    rnd.reset([None, (100, 40, [])])
    friction = rnd.m.geom_friction.numpy()[:, 0, 0]
    assert rnd.drawn[0] and not rnd.drawn[1] and not np.isclose(friction[0], friction[1]) and np.isclose(friction[1], sim.m.geom_friction[0, 0])
    cpu = tt.TwinEnv(sim, syn.ref, 0, terminate=False, randomize=True)
    start, end, plan = int(rnd.t[0]), int(rnd.end[0]), [int(x) for x in rnd.plan[0] if x >= 0]
    cpu.reset(start, end - start, plan, dr={"model": {k: v[0] for k, v in rnd.params.items()}, "object": rnd.obj_off[0]})
    for _ in range(min(30, end - start)):
        act = syn.ref.q[min(cpu.t + 1, syn.ref.last[cpu.t])]
        cpu.step(act)
        rnd.step(np.array([act, syn.ref.q[min(rnd.t[1] + 1, syn.ref.last[rnd.t[1]])]]), auto=False)
    gap = np.linalg.norm(rnd._kp()[0] - tt.keypoints(sim, cpu.d), axis=1).max()
    assert gap < 0.01, gap  # the same draw (gains, trunk, friction, the object) in both sims
    if plan:
        body = sim.slots[syn.ref.instances[plan[0]]["slot"]]["body"]
        assert np.linalg.norm(rnd.xpos[0, body] - cpu.d.xpos[body]) < 0.01
    many = twin_gpu.GpuVecEnv(sim, syn.ref, 8, 0, device="cpu", randomize=True)
    many.config({"primitive": 1.0, "chain": 0.0}, True)
    many.reset()
    assert (many.t >= ref.K).any() and many.drawn.all(), list(many.t)  # some worlds start on a variant
    for _ in range(5):
        o, r, *_ = many.step(np.array([syn.ref.q[min(t + 1, syn.ref.last[t])] for t in many.t]))
        assert np.isfinite(o).all() and np.isfinite(r).all()


def main() -> None:
    tt.BLOCK_S = 3.0  # ten blocks in 30 s: blocks 2 and 7 held out
    with tempfile.TemporaryDirectory(prefix="twin-train-test-") as tmp:
        tmp = Path(tmp)
        synthetic_twin(tmp / "worker_twin.json")
        ref = tt.load_twin(tmp / "worker_twin.json")
        sim = tt.build_sim()
        tt.prepare(ref, sim, SEGMENTS)
        assert ref.K == 750 and ref.scored.mean() > 0.6, ref.scored.mean()  # the sway touches the body at times
        # the split: blocks 2 and 7 held out, block 7 widened to the whole third segment and no further
        assert 0.15 < ref.val.mean() < 0.4, ref.val.mean()
        assert ref.val[tt.step_at(ref, 6.0):tt.step_at(ref, 8.9)].all() and ref.val[tt.step_at(ref, 20.5):tt.step_at(ref, 24.5)].all()
        assert not ref.val[:tt.step_at(ref, 5.9)].any() and not ref.val[tt.step_at(ref, 9.1):tt.step_at(ref, 20.4)].any()
        assert all(ref.val[a:b].all() == v and not (ref.val[a:b].any() and not v) for a, b, v in ref.stretches)
        assert [i["val"] for i in ref.instances] == [False, False, True] and all(i["side"] == 1 for i in ref.instances), ref.instances
        # the video: the robot's keypoints at the twin's own answers land on the landmarks (the camera, lens, trunk turn
        # and shoulder lift composed as worker_twin poses its T2; projected independently above with OpenCV)
        vref = ref.video_reference
        assert vref["twin_answers"]["train"]["p50"] < 0.5 and vref["twin_answers"]["train"]["hand_steps"] > 200, vref
        assert vref["twin_3d_hand"]["train"]["p50"] < 0.5 and vref["reference_low_passed"]["train"]["p50"] < 15, vref
        twin_json = json.loads((tmp / "worker_twin.json").read_text())
        # a grid step on a sample exactly (every 5th step is every 6th sample at 30 fps) with a hand's landmarks; the
        # reward averages over the sides that have them, so one exact side scores the full weight
        k = next(k for k in range(0, ref.K, 5) if (ref.uvc[k].sum(-1) > 0).any())
        i, has = k * 6 // 5, ref.uvc[k].sum(-1) > 0
        q50 = np.concatenate([[*twin_json["samples"][i][s]["t2"]["q"], *twin_json["samples"][i][s]["t2"]["hand_q"]] for s in tt.SIDES])
        kp50 = tt.fk(sim, np.clip(q50, sim.lo, sim.hi)[None])
        r_exact, px_exact = tt.video_terms(ref, np.array([k]), kp50)
        assert (px_exact[0, ~has] == -1).all() and px_exact[0, has].max() < 0.05 and abs(r_exact[0] - tt.W_VID) < 1e-4, (px_exact, r_exact)
        r_off, px_off = tt.video_terms(ref, np.array([k]), kp50 + [0.03, 0.0, 0.0])  # 3 cm off: worse, still bounded
        assert px_off[0, has].min() > 5 and 0 < r_off[0] < r_exact[0], (px_off, r_off)
        turned = SimpleNamespace(**vars(ref))
        turned.cam_A = ref.cam_A.copy()
        turned.cam_A[k] = ref.cam_A[k] @ ref.turn[k].T  # without the trunk's lean and yaw the projection misses
        assert tt.video_terms(turned, np.array([k]), kp50)[1][0, has].min() > 5
        assert ref.provenance["video"]["used"] and "NOT measured" in ref.provenance["video"]["camera"]
        # --reference cleaned: a labelled transform of the same answers; the raw kept, gaps still masked, flips found on raw
        assert ref.reference == "raw" and ref.provenance["reference"]["variant"] == "raw"
        cref = tt.load_twin(tmp / "worker_twin.json", "cleaned")
        assert np.array_equal(np.isnan(cref.q), np.isnan(cref.q_raw)) and np.array_equal(cref.q_raw, ref.q_raw, equal_nan=True)
        cp = cref.provenance["reference"]
        assert cp["variant"] == "cleaned" and cp["transform"] == "augur.twin-clean.v2" and cp["params"]["arm"]["wcap"] > 0, cp
        moved = np.abs(cref.q - cref.q_raw)[cref.seen[:, 1]][:, tt.NS:tt.NS + 7]
        assert 0 < np.nanmax(moved) < 0.3 and (cref.ref_flags[cref.seen] & 1).all(), np.nanmax(moved)
        tt.prepare(cref, sim, SEGMENTS)
        assert not (cref.scored & ~cref.seen).any() and cp["stats"]["right"]["claw_share_raw_cleaned"][1] == 0.0, cp["stats"]
        assert cref.provenance["jumps_masked"] == ref.provenance["jumps_masked"]  # branch flips found on the raw answers
        try:
            tt.load_twin(tmp / "worker_twin.json", "smoothed")
            raise AssertionError("an unknown reference must be refused")
        except ValueError:
            pass
        # the palm flag: wrong-palm rows keep a tenth of their arm weight, fingers and the other side untouched
        k0, k1 = tt.step_at(ref, 13.0), tt.step_at(ref, 17.0)
        assert ref.flagged[k0:k1, 1].all() and not ref.flagged[:, 0].any() and not ref.flagged[:tt.step_at(ref, 11.9), 1].any()
        k = next(k for k in range(k0, k1) if ref.w[k, tt.NS + 7] > 0)
        assert abs(ref.w[k, tt.NS] - tt.PALM_W_FLAGGED * ref.w[k, tt.NS + 7]) < 1e-9 and ref.label_err.shape == (ref.K, 2, 2)
        assert np.allclose(np.linalg.norm(ref.waxes[k], axis=-1), 1.0)
        # the palm-axis conventions: the robot's own axes score 0 deg, turned 30 deg about the palmar axis 30 / 0 deg;
        # distal runs wrist -> palm point; _quat_xyzw inverts MuJoCo's own matrix -> quaternion
        import mujoco
        rng = np.random.default_rng(1)
        for k in (50, 400):
            q = np.clip(ref.q[k] + rng.normal(0, 0.2, tt.NJ), sim.lo, sim.hi)
            ax, kp = tt.fk_axes(sim, q[None])[0], tt.fk(sim, q[None])[0]
            assert np.allclose(tt.axis_errors(ax, ax), 0.0, atol=1e-3)
            for j in range(2):
                d_, p_ = ax[j]
                c, s_ = np.cos(np.radians(30)), np.sin(np.radians(30))
                turned = np.array([c * d_ + s_ * np.cross(p_, d_), p_])
                assert np.allclose(tt.axis_errors(ax[j], turned), [30.0, 0.0], atol=1e-3)
                w = kp[tt.NK * j + tt.PALM] - kp[tt.NK * j]
                assert d_ @ w / np.linalg.norm(w) > 0.999
                rot = np.column_stack([np.cross(d_, p_), d_, p_])  # the twin's palm frame: x = y x z, y distal, z palmar
                wxyz = np.zeros(4)
                mujoco.mju_mat2Quat(wxyz, rot.ravel())
                assert np.allclose(tt._quat_xyzw([*wxyz[1:], wxyz[0]]), rot, atol=1e-9)
        # each hand's palmar axis points where its fingers curl: mirrored across the body, not copied
        both = tt.fk_axes(sim, sim.default[None])[0]
        assert both[0, 1] @ both[1, 1] < 0.999
        # an objects folder: its MJCF's body becomes the instance's object (the name shares "cup")
        (tmp / "objects").mkdir()
        (tmp / "objects" / "cup.xml").write_text('<mujoco><worldbody><body name="cup"><geom type="cylinder" size=".03 .05" mass=".2"/>'
                                                  '</body></worldbody></mujoco>')
        (tmp / "objects" / "manifest.json").write_text(json.dumps({"objects": [{"name": "white cup", "files": {"asset.xml": "cup.xml"}}]}))
        with_asset = tt.build_sim(tmp / "objects", ref.instances)
        assert not with_asset.slots[0]["standin"] and with_asset.assets_note is None, with_asset.slots[0]
        assert abs(with_asset.slots[0]["bottom"] - 0.05) < 1e-6, with_asset.slots[0]["bottom"]
        sim = tt.build_sim(None, ref.instances)
        assert sim.slots[0]["standin"]

        # the reference keypoints are the model's own: the robot set on the demo's joints is on its keypoints
        env = tt.TwinEnv(sim, ref, seed=3, terminate=False)
        env.reset(40, 10, [])
        assert np.allclose(tt.keypoints(sim, env.d), ref.kp[40], atol=1e-9)
        # training windows, with their look-ahead, never touch held-out steps
        look = max(tt.FUTURE)
        assert not any(ref.val[s:s + tt.TRACK_STEPS + look + 1].any() for s in env.track_starts)
        assert env.primitives and not any(ref.val[ref.instances[i]["appear"]:ref.instances[i]["end"] + look + 1].any() for i in env.primitives)
        # alignment: replay commands the next step's answers, and a step is scored against the reference at the new t
        assert np.array_equal(tt.controllers(ref)["replay"](None, np.array([5])), ref.q[[6]])
        env.reset(100, 10, [])
        _, _, _, info = env.step(ref.q[101])
        assert env.t == 101 and abs(info[0] - np.abs(env.d.qpos[sim.qadr][:7] - ref.q[101, :7]).mean()) < 1e-12
        if (ref.uvc[101].sum(-1) > 0).any():  # the step's video error is the one video_terms gives for the robot's keypoints
            assert np.allclose(info[29:31], tt.video_terms(ref, np.array([101]), tt.keypoints(sim, env.d)[None])[1][0])
        env.reset(tt.step_at(ref, 14.0), 5, [])
        _, _, _, info = env.step(ref.q[env.t + 1])
        assert info[27] == 0 and info[28] == 1 and np.isfinite(info[23:27]).all()  # the right hand's flagged row

        # determinism: same seed, same episode and same steps; replaying the same spec twice gives the same rollout
        a, b = tt.TwinEnv(sim, ref, seed=3), tt.TwinEnv(sim, ref, seed=3)
        oa, ob = a.reset_random(), b.reset_random()
        assert np.array_equal(oa, ob) and a.t == b.t
        for _ in range(15):
            act = ref.q[min(a.t + 1, ref.K - 1)] + 0.02
            sa, sb = a.step(act), b.step(act)
            assert np.array_equal(sa[0], sb[0]) and sa[1] == sb[1]
        inst, runs = ref.instances[0], []
        for _ in range(2):  # with the instance's object in play
            env.reset(inst["appear"], 40, [0])
            runs.append(np.array([env.step(ref.q[min(env.t + 1, ref.K - 1)])[1] for _ in range(40)]))
        assert np.array_equal(*runs)

        # the reward is highest when the robot is exactly on the demo and steps as the demo does
        rng = np.random.default_rng(0)
        for t in (20, 60, 120):
            q, kp, rate = ref.q[t], ref.kp[t], ref.q[t] - ref.q[t - 1]
            exact, track = tt.reward(q, kp, q, kp, q, q, ref.q[t - 1], rate)
            assert abs(exact - (tt.W_POSE + tt.W_KP)) < 1e-9 and track == exact
            for _ in range(20):
                qn = np.clip(q + rng.normal(0, 0.05, tt.NJ), sim.lo, sim.hi)
                worse, _ = tt.reward(qn, tt.fk(sim, qn[None])[0], q, kp, qn, qn, ref.q[t - 1], rate)
                assert worse < exact
            off, _ = tt.reward(q, kp, q, kp, q + 0.3, q, ref.q[t - 1], rate)  # targets past the limits cost
            assert off < exact

        # BC fits the demo: its loss falls
        data = tt.bc_data(sim, ref, rng)
        policy, curve = tt.train_bc(data, seconds=60, seed=0, device="cpu", epochs_max=12)
        assert curve[-1]["train_loss"] < 0.5 * curve[0]["train_loss"], curve
        assert len(data["val"][0]) and all(math.isfinite(c["val_loss"]) for c in curve)
        torch, _, ActorCritic = tt._nets()
        obs = torch.as_tensor(np.stack([env.reset(s, 5, []) for s in (30, 300, 600)]))
        acts0 = tt.controllers(ref, policy, ActorCritic(), torch)
        fresh = np.ones(3, bool)
        assert np.allclose(acts0["rl"](obs.numpy(), None, fresh), acts0["bc"](obs.numpy(), None, fresh))  # the residual starts at zero

        # smoothing: the first step is the newest chunk's first target; then targets for one step from several chunks
        # average (k 0: equal weights), the slew limit holds a target near the last, a fresh env starts from its joints
        sm = tt.Smoother(SimpleNamespace(ensemble_k=0.0, slew=np.full(tt.NJ, 0.1), lo=sim.lo - 9, hi=sim.hi + 9))
        chunk = lambda v: np.full((1, tt.CHUNK, tt.NJ), v)  # noqa: E731
        assert np.allclose(sm(chunk(0.05), 0.0, np.zeros((1, tt.NJ)), [True]), 0.05)
        assert np.allclose(sm(chunk(0.15), 0.0, np.zeros((1, tt.NJ)), [False]), 0.10)  # mean of 0.05 and 0.15
        assert np.allclose(sm(chunk(0.95), 0.0, np.zeros((1, tt.NJ)), [False]), 0.20)  # mean 0.383, slewed to 0.10 + 0.1
        assert np.allclose(sm(chunk(1.05), 0.02, np.ones((1, tt.NJ)), [True]), 1.07)  # fresh: newest chunk + residual
        newest = tt.Smoother(SimpleNamespace(ensemble_k=None, slew=None, lo=sim.lo - 9, hi=sim.hi + 9))
        newest(chunk(0.0), 0.0, np.zeros((1, tt.NJ)), [True])
        assert np.allclose(newest(chunk(0.7), 0.0, np.zeros((1, tt.NJ)), [False]), 0.7)  # off: as before 2026-11-20
        # the reference's steps fit its own slew limit (p99 x margin), and every masked step is unweighted
        assert (np.abs(np.diff(ref.q, axis=0)) <= ref.slew + 1e-9).mean() > 0.98 and (ref.slew >= tt.SLEW_MIN).all()
        masked = ref.track_w < 1
        assert all(not ref.w[masked[:, j], tt.NS * j:tt.NS * (j + 1)].any() for j in range(2))
        assert ref.provenance["reference_masked"]["right"]["masked"] == int(masked[:, 1].sum())
        # jitter: one joint stepping +-0.02 rad each step flips every step; the other six of its arm do not move
        x = np.zeros((20, tt.NINFO + tt.NJ))
        x[:, 4] = 1
        x[:, tt.NINFO] = 0.02 * (-1) ** np.arange(20)
        jt = tt.jitter([x])
        assert jt["flip_share"] == round(19 / (19 * 7), 4) and jt["max_step_rad"] == 0.02 and jt["joint_steps"] == 140, jt
        assert jt["speed_rad_s"]["p99"] == round(0.02 / tt.DT, 3) and jt["jerk_rad_s3_p90"] > 0
        assert tt.reference_jitter(ref, False)["joint_steps"] > 0

        # a few PPO iterations on the residual, then the closed-loop evaluation of all three controllers
        vec = tt.VecEnv(sim, ref, workers=1, seed=0)
        try:
            saved = {}
            save = lambda ac_, opt_, it_, st_, *_: saved.update(ac={k: v.clone() for k, v in ac_.state_dict().items()},  # noqa: E731
                                                                  opt=opt_.state_dict(), iterations=it_, env_steps=st_)
            ac, rl_curve, opt, (its, steps), _ = tt.train_rl(vec, ref, policy, seconds=120, seed=0, device="cpu", iterations_max=3)
            assert len(rl_curve) == 3 and its == 3 and all(math.isfinite(c["mean_reward"]) for c in rl_curve), rl_curve
            assert rl_curve[-1]["palm_axes_ok_share"] is not None
            save(ac, opt, its, steps)
            # resume: the same weights and running obs statistics, the counts continue
            ac2, curve2, _, (its2, steps2), _ = tt.train_rl(vec, ref, policy, seconds=120, seed=1, device="cpu", iterations_max=1, init=saved)
            assert its2 == 4 and steps2 > steps and curve2[0]["iteration"] == 4, (its2, curve2)
            assert torch.equal(ac2.o_n, saved["ac"]["o_n"] + len(curve2) * tt.ROLLOUT * vec.n)
            acts = tt.controllers(ref, policy, ac, torch)
            for name in ("replay", "bc", "rl"):
                m = tt.evaluate(vec, ref, acts[name])
                assert m["train"]["scored_hand_steps"] > 0 and "task" in m, m
            replay = tt.evaluate(vec, ref, acts["replay"])["train"]
            assert replay["palm_error_m"]["mean"] < 0.03, replay  # PD on the demo's own joints follows it
            assert replay["video_reprojection_px"]["p50"] < 40 and replay["video_reprojection_px"]["hand_steps"] > 100, replay
            assert replay["jitter"]["joint_steps"] > 0 and m["train"]["jitter"]["speed_rad_s"]["p99"] >= 0, replay["jitter"]
        finally:
            vec.close()

        gpu_checks(sim, ref, policy)

        # the CLI as a job: status JSON, outputs, the last stdout line a JSON summary
        (tmp / "task_segments.json").write_text(json.dumps(SEGMENTS))
        out, buf = tmp / "out", io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = tt.main([str(tmp / "worker_twin.json"), str(out), "--stage", "bc", "--minutes", "0.5", "--workers", "1",
                            "--status", str(tmp / "status.json")])
        last = json.loads(buf.getvalue().strip().splitlines()[-1])
        status = json.loads((tmp / "status.json").read_text())
        assert code == 0 and last["ok"] and status["state"] == "complete" and status["progress"] == 100, (last, status)
        metrics = json.loads((out / "metrics.json").read_text())
        assert metrics["synthetic"] and metrics["task"].startswith("synthetic") and {"replay", "bc"} <= set(metrics["metrics"])
        assert metrics["headline"]["bc"]["val_fingertip_error_m"] is not None and metrics["metrics"]["bc"]["task"]["val"]["instances"] == 1
        assert (out / "bc.pt").is_file() and json.loads((out / "curve.json").read_text())["bc"]
        assert metrics["headline"]["bc"]["jitter"]["val"]["joint_steps"] > 0 and metrics["headline"]["reference_jitter"]["train"]
        for name in ("replay", "bc"):
            assert metrics["headline"][name]["video_reprojection_px"]["val"]["hand_steps"] > 0, metrics["headline"][name]
        assert metrics["headline"]["video_reference"]["twin_answers"]["val"]["p50"] < 0.5
        assert metrics["settings"]["reward"]["w_video"] == tt.W_VID and metrics["provenance"]["video"]["used"]
        assert metrics["headline"]["reference"] == "raw" and "finger_claw_share" in metrics["headline"]["bc"], metrics["headline"]["bc"]
        assert torch.load(out / "bc.pt", map_location="cpu", weights_only=False)["smoothing"]["on"]
        # defaults: no --synth or --randomize anywhere; the gate is the real held-out numbers, its shape fixed
        assert metrics["synthetic"]["simulation"] and metrics["synthetic"]["asked"] == metrics["synthetic"]["kept"] == 0
        assert "randomize" not in metrics["settings"] and not {"randomize", "synthetic_demos"} & set(metrics["provenance"])
        gate = metrics["gate"]
        assert gate["schema"] == tt.GATE_SCHEMA and gate["policy"] == "bc" and gate["rl"] is None and set(gate["bc"]) == set(gate["replay"])
        assert gate["backend"] == "mujoco" and gate["device"] == "cpu", gate
        assert gate["bc"]["palm_error_m"]["p50"] == metrics["metrics"]["bc"]["val"]["palm_error_m"]["p50"] and gate["bc"]["task_success"]["n"] == 1
        assert gate["split_key_sha"] == tt.gate({}, metrics["provenance"]["split_key"], "bc")["split_key_sha"]
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):  # its traceback is expected
            code = tt.main([str(tmp / "missing.json"), str(out), "--status", str(tmp / "status2.json")])
        status = json.loads((tmp / "status2.json").read_text())
        assert code == 1 and status["state"] == "error" and "missing.json" in status["message"], status
        # --resume from a folder with bc.pt and checkpoint.pt (here the PPO above): it continues and says so
        torch.save({"schema": tt.SCHEMA, "kind": "rl_checkpoint", **saved, "rl_minutes": 0.5, "obs": tt.NO, "joints": tt.NAMES,
                    "residual_rad": dict(tt.RES), "twin": str(ref.path), "lineage": [],
                    "split": tt.split_key(ref, SimpleNamespace(segments=None, objects=None))}, out / "checkpoint.pt")
        out2, buf = tmp / "out2", io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = tt.main([str(tmp / "worker_twin.json"), str(out2), "--resume", str(out), "--minutes", "3.4", "--workers", "1",
                            "--status", str(tmp / "status3.json")])
        last = json.loads(buf.getvalue().strip().splitlines()[-1])
        metrics2 = json.loads((out2 / "metrics.json").read_text())
        training = metrics2["training"]
        assert code == 0 and last["resumed_from"] == str(out) and training["lineage"] == [str(out)], (last, training)
        ck = torch.load(out2 / "checkpoint.pt", map_location="cpu", weights_only=False)  # what the next run would resume from
        assert ck["split"]["val_steps_sha"]
        if "cumulative" in training:  # RL fitted in its minutes: it continued the parent's counts
            assert training["cumulative"]["iterations"] > 3 and training["cumulative"]["rl_minutes"] > 0.5
            assert "palm_axes_ok_share" in metrics2["headline"]["rl"]
            assert ck["lineage"] == [str(out)] and ck["iterations"] == training["cumulative"]["iterations"]
        else:  # a loaded host left no time for RL: the parent's checkpoint goes on unchanged, and the run says why
            assert metrics2["provenance"]["rl_note"].startswith("skipped") and ck["iterations"] == saved["iterations"], metrics2["provenance"]
        # a resume onto another split is refused, with a readable error
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
            code = tt.main([str(tmp / "worker_twin.json"), str(tmp / "out3"), "--resume", str(out2), "--minutes", "3", "--workers", "1",
                            "--objects", str(tmp / "objects"), "--status", str(tmp / "status4.json")])
        status, last = json.loads((tmp / "status4.json").read_text()), json.loads(buf.getvalue().strip().splitlines()[-1])
        assert code == 1 and status["state"] == "error" and status["message"].startswith("ResumeRefused: start fresh"), status
        assert last["error_kind"] == status["error_kind"] == "resume_refused" and "objects" in last["error"], last
        # ... and so is one onto another video weight (a checkpoint from before the video term has none: refused alike)
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            code = tt.main([str(tmp / "worker_twin.json"), str(tmp / "out4"), "--resume", str(out2), "--minutes", "3", "--workers", "1",
                            "--video-weight", "0", "--status", str(tmp / "status5.json")])
        status = json.loads((tmp / "status5.json").read_text())
        assert code == 1 and "w_video" in status["message"] and "start fresh" in status["message"], status
        # ... and so is one onto the other reference (raw <-> cleaned)
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            code = tt.main([str(tmp / "worker_twin.json"), str(tmp / "out5"), "--resume", str(out2), "--minutes", "3", "--workers", "1",
                            "--reference", "cleaned", "--status", str(tmp / "status6.json")])
        status = json.loads((tmp / "status6.json").read_text())
        assert code == 1 and "reference" in status["message"] and "start fresh" in status["message"], status
        two_twin_checks(tmp)
        synth_checks(tmp)
    print("test_twin_train: ok")


if __name__ == "__main__":
    tt.ensure_gl()  # the offscreen renderer's EGL, as twin_train.py's own CLI (re-runs this script once)
    main()
