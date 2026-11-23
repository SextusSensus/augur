"""Self-check for twin_held.py on a synthetic twin, CPU only: the T2's left Wuji hand (its own MJCF, open, posed by
MuJoCo) moves rigidly, stops at t 1.0 (grasp), carries while turning 90 deg, stops at t 3.0 (release) and moves off; a
detector track's box has the left hand's thumb and index tips on it from 1.0 to 3.0 s; the object is a 7 x 10 cm
textured cylinder (cup) in a twin_objects-style job. Checks the block's exact shape, the hand and times picked, that the
object never jumps (rest = hand x in_hand at the grasp and the release), the hold's penetration check, the GLB (metric,
centred, textured), the props under the rests, the /files/ URL and the place words. Needs MuJoCo and the robot models
(robot_sim.ROBOTS_DIR), as worker_twin's T2 does.

    /mnt/models/venv/bin/python -I local/test_twin_held.py
"""
import json
import math
import os
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "spatial" / "service")]
import twin_held as th  # noqa: E402

KEYS = {"schema", "display_only", "synthetic", "note", "units_scale", "provenance", "objects", "props"}
OBJECT_KEYS = {"name", "glb", "side", "hand_link", "grasp_s", "release_s", "show_s", "rest_before", "rest_after", "in_hand"}
SCALE, FPS, T_END, G, R = 1.25, 30, 5.0, 1.0, 3.0


def arm_at_rest() -> list:
    """The left arm and hand's T2_BODIES poses (Augur frame, robot metres) at the MJCF's zero pose."""
    import mujoco
    import robot_sim as rs
    import worker_twin as wt

    m = mujoco.MjModel.from_xml_path(str(rs.ROBOTS_DIR / wt.HAND_MJCF))
    d = mujoco.MjData(m)
    mujoco.mj_kinematics(m, d)
    ids = [mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, f"left_{n}") for n in wt.T2_BODIES]
    return wt.T2_BODIES, np.array([np.r_[rs.to_augur(d.xpos[b], 0.0), rs.quat_to_augur_xyzw(d.xquat[b])] for b in ids])


def ease(x: float) -> float:
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)  # smoothstep: still at both ends


def motion(t: float) -> np.ndarray:
    """The arm's rigid move (4x4): reach in, still at G, lift 15 cm while turning 90 deg about +Y, still at R, back off."""
    m = np.eye(4)
    if t < G:
        m[:3, 3] = [0.3 * (ease(t / G) - 1), 0.0, 0.0]
    elif t < R:
        f = ease((t - G) / (R - G))
        m[:3, :3] = th.Rotation.from_euler("y", f * math.pi / 2).as_matrix()
        m[:3, 3] = [0.0, 0.15 * f, 0.0]
    else:
        m[:3, :3] = th.Rotation.from_euler("y", math.pi / 2).as_matrix()
        m[:3, 3] = [-0.3 * ease((t - R) / (T_END - R)), 0.15, 0.0]
    return m


def make(root: Path) -> tuple[Path, Path]:
    from PIL import Image

    names, rest = arm_at_rest()
    samples, tracks = [], []
    for i in range(int(T_END * FPS) + 1):
        t = i / FPS
        bodies = [th.pose7(motion(t) @ th.pose4(b)) for b in rest]
        uv = [[300.0, 500.0, 0.9]] * 21
        uv[0], uv[9], uv[4], uv[8] = [300.0, 500.0, 0.9], [340.0, 440.0, 0.9], [395.0, 410.0, 0.9], [410.0, 400.0, 0.9]
        for k in (12, 16, 20):
            uv[k] = [330.0, 420.0, 0.9]
        joints = [[0.0, 0.0, 1.0]] * 21
        joints[4], joints[8] = [0.3, 0.1, 1.0], [0.3, 0.16, 1.0]  # the worker's thumb and index tips 6 cm apart
        samples.append({"t": round(t, 4), "frame_id": 1000 + i, "photo": {"frame_id": 1000 + i, "video": 0, "t_s": round(t, 4)},
                        "left": {"source": "tracked", "joints": joints, "joints_2d": uv, "joints_cam": None,
                                 "t2": {"bodies": bodies, "kind": "estimated"}},
                        "right": None})
        held = G - 1e-6 <= t <= R + 1e-6
        box = [380, 380, 460, 460] if held else [900, 100, 980, 180]  # under the thumb and index tips while held
        tracks.append({"frameId": 1000 + i, "tracks": [{"trackId": 7, "state": "active", "className": "cup", "confidence": 0.8,
                                                        "x": box[0], "y": box[1], "width": 80, "height": 80}]})
    twin_dir, run, objects = root / "local" / "worker-twins" / "job1", root / "run", root / "local" / "twin-objects" / "obj1"
    for d in (twin_dir, run, objects / "00_test_cup"):
        d.mkdir(parents=True)
    (run / "tracks.jsonl").write_text("\n".join(json.dumps(r) for r in tracks))
    twin = {"schema": "augur.worker-twin.v1", "source": {"capture_id": "cap1", "run": "run1"}, "samples": samples,
            "robot": {"bodies": names, "scale": SCALE, "licence": "BSD-3-Clause"}}
    (twin_dir / "worker_twin.json").write_text(json.dumps(twin))
    # a 7 x 10 cm cylinder in the asset's frame (MuJoCo body: +Z up), textured, as twin_objects writes visual.obj
    k = 24
    ring = [(0.035 * math.cos(2 * math.pi * j / k), 0.035 * math.sin(2 * math.pi * j / k)) for j in range(k)]
    v = [(x, y, z) for z in (-0.05, 0.05) for x, y in ring] + [(0, 0, -0.05), (0, 0, 0.05)]
    f = [(j, (j + 1) % k, k + j) for j in range(k)] + [((j + 1) % k, k + (j + 1) % k, k + j) for j in range(k)]
    f += [(2 * k, (j + 1) % k, j) for j in range(k)] + [(2 * k + 1, k + j, k + (j + 1) % k) for j in range(k)]
    lines = [f"v {x:.5f} {y:.5f} {z:.5f}" for x, y, z in v] + [f"vt {(j % k) / k:.4f} {0.0 if j < k else 1.0}" for j in range(len(v))]
    lines += [f"f {a + 1}/{a + 1} {b + 1}/{b + 1} {c + 1}/{c + 1}" for a, b, c in f]
    (objects / "00_test_cup" / "visual.obj").write_text("\n".join(lines) + "\n")
    Image.fromarray(np.full((8, 8, 3), (200, 40, 40), np.uint8)).save(objects / "00_test_cup" / "albedo.png")
    (objects / "manifest.json").write_text(json.dumps({
        "schema": "augur.twin-objects.v1", "synthetic": True, "source": {"capture_id": "cap1", "run_dir": str(run)},
        "detector": {"licence": "AGPL-3.0 (test)"}, "objects": [{
            "name": "test cup", "kind": "holdable", "prior_key": "cup", "track": 7, "segment_s": [0.5, 3.5],
            "action": "pick test cup from counter, place in upper rack", "grasp": "right hand, side grip",  # touches say left
            "asset": {"dims_m": [0.1, 0.07, 0.07], "scale_source": "hand"},
            "files": {"visual.obj": "00_test_cup/visual.obj", "albedo.png": "00_test_cup/albedo.png"}}]}))
    return twin_dir / "worker_twin.json", objects


def main() -> None:
    import trimesh

    assert th.place_kinds("pick red mug from counter, place upside-down in upper rack") == ("counter", "rack")
    for name, ext in (("red mug", (0.08, 0.085)), ("tall green cup", (0.07, 0.13)), ("frying pan", (0.25 + 0.17, 0.04))):
        ob, up, _, grip, _ = th.primitive_object({"name": name}, Path("."))  # stand-ins: width x height, +Y up, centred
        assert abs(ob.obb_ext[0] - ext[0]) < 0.03 and abs(ob.obb_ext[1] - ext[1]) < 0.002 and np.abs(ob.v.min(0) + ob.v.max(0)).max() < 1e-6, (name, ob.obb_ext)
        assert (grip[0] > 0.15) == (name == "frying pan"), grip  # a pan is held at its handle
    # a pan held by its handle: a power grip, the handle across the palm at power_grip's centre, the palm and thumb clear
    names, rest = arm_at_rest()
    hm, hand = th.hand_meshes(list(names))["left"], list(names).index(th.HAND_LINK)
    track = [[list(b) for b in rest]] * 3
    ob, up, either, grip, _ = th.primitive_object({"name": "frying pan"}, Path("."))
    fit = th.fit_in_hand(track, hm, hand, [0, 1, 2], ob.v / SCALE, up, either, grip / SCALE, list(names), handle=ob.handle_axis)
    centre, across = th.power_grip(track, hm, hand, 0, list(names))
    m = fit["in_hand"]
    assert abs(across @ m[:3, :3] @ ob.handle_axis) > 0.95, across @ m[:3, :3] @ ob.handle_axis
    assert np.linalg.norm(m[:3, :3] @ (grip / SCALE) + m[:3, 3] - centre) < 0.015, m
    pen = th.check_hold(track, hm, hand, [0, 1, 2], m, ob.v / SCALE, list(names), SCALE, th.WRAP)
    assert pen["max_m"] <= th.PEN_OK_M, pen
    cube = np.array([[x, y, z] for x in (0, 1) for y in (0, 1) for z in (0, 1)], float)  # depth signs: inside > 0, outside 0
    assert np.allclose(th.depth_in(th.hull_planes(cube), np.array([[0.5, 0.5, 0.8], [2.0, 0.5, 0.5]])), [0.2, 0.0])
    d, h = th.kdop(cube)
    assert ((np.array([[0.5, 0.5, 0.5]]) @ d.T - h).max() < 0) and ((np.array([[1.5, 0.5, 0.5]]) @ d.T - h).max() > 0)
    assert th.place_kinds("pick white cup from sink, place in upper rack") == ("sink", "rack")
    assert th.place_kinds("pick second frying pan from beside sink, place in lower rack") == ("counter", "rack")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        os.environ["LOCAL_STORAGE_ROOT"] = str(root)
        twin_path, objects = make(root)
        out = root / "local" / "twin-demo" / "x"
        summary = th.main([str(twin_path), "--objects", str(objects), "--out", str(out)])
        twin = json.loads((out / "worker_twin.json").read_text())
        block = twin["held_objects"]
        assert set(block) == KEYS and block["display_only"] and block["synthetic"] and block["schema"] == th.SCHEMA, sorted(block)
        assert block["units_scale"] == SCALE and len(twin["samples"]) == int(T_END * FPS) + 1
        (o,) = block["objects"]
        assert set(o) == OBJECT_KEYS | {"track"}, sorted(o)  # a cup's per-sample poses: rigid in the hand
        tr = o["track"]
        ig = min(range(len(twin["samples"])), key=lambda i: abs(twin["samples"][i]["t"] - o["grasp_s"]))
        assert tr["start_index"] == ig and len(tr["poses"]) == round((o["release_s"] - o["grasp_s"]) * FPS) + 1, (tr["start_index"], len(tr["poses"]))
        assert tr["poses"][0] == o["rest_before"] and tr["poses"][-1] == o["rest_after"]  # no jump at either end
        hands = [th.pose4(twin["samples"][tr["start_index"] + n]["left"]["t2"]["bodies"][o["hand_link"]]) for n in range(len(tr["poses"]))]
        local = [np.linalg.inv(hp) @ th.pose4(p) for hp, p in zip(hands, tr["poses"])]  # in the hand: shifts at most CUP_STEP_M a sample
        assert (np.linalg.norm(np.diff([m[:3, 3] for m in local], axis=0), axis=1) * SCALE).max() <= th.CUP_STEP_M + 2e-4
        names = twin["robot"]["bodies"]
        assert o["side"] == "left" and o["hand_link"] == names.index("wrist_roll_link"), o  # touches beat the annotation
        assert abs(o["grasp_s"] - G) <= 0.1 and abs(o["release_s"] - R) <= 0.1, (o["grasp_s"], o["release_s"])
        assert o["show_s"][0] <= o["grasp_s"] - 1.0 and o["show_s"][1] >= o["release_s"] + 1.0, o["show_s"]
        for p in (o["rest_before"], o["rest_after"], o["in_hand"], *(x["pose"] for x in block["props"])):
            assert len(p) == 7 and abs(np.linalg.norm(p[3:]) - 1) < 1e-4, p
        # no jump: at the grasp and the release the hand's pose x in_hand is the rest pose
        at = lambda s: min(range(len(twin["samples"])), key=lambda i: abs(twin["samples"][i]["t"] - s))  # noqa: E731
        for s, rest in ((o["grasp_s"], o["rest_before"]),):  # in_hand (the fallback) is exact at the grasp
            held = th.pose4(twin["samples"][at(s)]["left"]["t2"]["bodies"][o["hand_link"]]) @ th.pose4(o["in_hand"])
            assert np.abs(held - th.pose4(rest)).max() < 2e-4, (s, held, rest)
        # it turned with the hand: 90 deg about +Y between the rests, and rose 15 cm
        turn = th.Rotation.from_matrix(th.pose4(o["rest_after"])[:3, :3] @ th.pose4(o["rest_before"])[:3, :3].T).as_rotvec()
        assert abs(turn[1] - math.pi / 2) < 0.02 and abs(turn[0]) + abs(turn[2]) < 0.02, turn
        note = block["provenance"]["objects"][0]
        checks = note["checks"]
        assert checks["penetration"]["pass"] and checks["penetration"]["samples"] >= 55, checks["penetration"]
        assert checks["grasp_gaps_m"]["index_or_middle"] < 0.012, checks["grasp_gaps_m"]  # on the fingers (this open hand's thumb splays 15 cm)
        assert checks["continuity"]["step_at_grasp_m"] < 1e-3 and checks["continuity"]["step_at_release_m"] < 1e-3, checks["continuity"]
        assert "first grasp-like touch" in note["grasp"]["rule"] and "last grasp-like touch" in note["release"]["rule"], note
        # the cup stands upright at the pick (+Y as generated) and the props sit right under both rests
        up = th.pose4(o["rest_before"])[:3, :3] @ [0.0, 1.0, 0.0]
        assert up[1] > math.cos(math.atan2(1 - th.CUP_UP_BLEND, th.CUP_UP_BLEND) + 0.02), up  # up blended with the knuckle line
        glb = out / "held" / "test_cup.glb"
        assert o["glb"] == "/files/twin-demo/x/held/test_cup.glb" and glb.is_file(), o["glb"]
        mesh = trimesh.load(glb, force="mesh")
        assert np.allclose(sorted(mesh.extents), [0.07, 0.07, 0.1], atol=0.002), mesh.extents  # metric, +Y up (height on Y)
        assert abs(mesh.extents[1] - 0.1) < 0.002 and np.abs(mesh.bounds.mean(axis=0)).max() < 1e-3, mesh.bounds
        assert getattr(mesh.visual, "uv", None) is not None, "texture coordinates"
        v = np.asarray(mesh.vertices) / SCALE
        for prop, rest, kind in zip(block["props"], (o["rest_before"], o["rest_after"]), ("counter", "rack")):
            low = (v @ th.pose4(rest)[:3, :3].T + th.pose4(rest)[:3, 3])[:, 1].min()
            assert prop["kind"] == kind and abs(prop["pose"][1] + prop["size_m"][1] / 2 - low) < 1e-3, (prop, low)
            assert abs(prop["size_m"][0] - th.PROP_SIZE_M[kind][0] / SCALE) < 1e-3, prop
        assert summary["objects"][0]["side"] == "left" and summary["pose_track"]["left"] == "samples[].<side>.t2.bodies"
    print(json.dumps({"ok": True, "grasp_s": o["grasp_s"], "release_s": o["release_s"], "penetration_max_m": checks["penetration"]["max_m"],
                      "grasp_gaps_m": {k: v for k, v in checks["grasp_gaps_m"].items() if k != "note"}}))


if __name__ == "__main__":
    main()
