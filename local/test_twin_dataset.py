"""Self-check for twin_dataset.py on synthetic worker twins and videos (never written to real outputs):
- on the grid (8 samples 1/25 s apart): one row per sample; the T2 joints, the wrists (rot6d of the palm pose put in)
  and the hand joints come back; masks from source / kind / reach; an unplaced finger is NaN; action = the next row's
  state, with the absent-hand and arm-jump action masks; the YS gripper fields; sub-task annotations from a segments
  file; the capture's label as the default task; the video's pictures in row order at k / fps;
- off the grid (irregular samples with a stall): nearest-sample rows, the stall's rows NaN and not fresh, showing the
  picture before them;
- a twin whose picture times do not match the video is refused; rot6d and relative_wrist (GR00T) round trips.

    python -I local/test_twin_dataset.py
"""
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lerobot_export as le  # noqa: E402
import twin_dataset as td  # noqa: E402

SIDES = ("left", "right")
ARM = ["shoulder_pitch", "shoulder_roll", "elbow_pitch", "elbow_yaw", "wrist_pitch", "wrist_yaw", "wrist_roll"]
JOINTS = {side: [f"{side}_{j}_joint" for j in ARM] for side in SIDES}
FINGERS = {side: [f"{side}_finger{f}_joint{k}" for f in range(1, 6) for k in range(1, 5)] for side in SIDES}
CAPTURE, RUN = "c" * 32, "mentra-glasses-test"
EYE = [0.09, 0.0, 1.66]


def grey(i: int) -> int:
    return 20 + 25 * i  # picture i of a synthetic video


GREY_TOL = 8  # OpenCV's mp4v writer darkens ~3 levels, the H.264 round trip +-1; pictures are 25 apart


def rot(axis, deg):
    return cv2.Rodrigues(np.array(axis, float) / np.linalg.norm(axis) * math.radians(deg))[0]


def head_r(i):
    """cam -> worker for picture i: looking forward (cam +Z = worker +X), pitched down 50 + 2 i deg."""
    return rot([0, 1, 0], 50 + 2 * i) @ np.array([[0.0, 0, 1], [-1, 0, 0], [0, -1, 0]])


def palm(i, s):
    return rot([0, 0, 1], 10 * i + 40 * s) @ rot([1, 0, 0], 20)  # the palm frame in cam


def wrist_cam(i, s):
    return [-0.15 + 0.3 * s, 0.2, round(0.45 + 0.01 * i, 4)]


def joints_cam(i, s):
    return [[round(c + d, 4) for c, d in zip(wrist_cam(i, s), (0.01 * j, 0.002 * j, 0.0))] for j in range(21)]


def arm_q(i, s, jump=0.0):
    return [round(0.1 * i + 0.01 * j + 0.5 * s + (jump if j == 0 else 0.0), 4) for j in range(7)]


def hand_q(i, s):
    return [round(0.02 * i + 0.001 * f + 0.3 * s, 4) for f in range(20)]


def hand(i, s, source="tracked", reach=0.001, reach_ok=True, jump=0.0, missing=None, gripper=False, axes=(1.0, 2.0)):
    """One placed hand of the twin as worker_twin.py writes it (the fields twin_dataset reads)."""
    tracked = source == "tracked"
    return {"wrist": [round(float(v), 4) for v in head_r(i) @ wrist_cam(i, s) + EYE],
            "wrist_q": [round(float(v), 7) for v in le.quat_xyzw(head_r(i) @ palm(i, s))],
            "wrist_cam": wrist_cam(i, s), "joints_cam": joints_cam(i, s), "source": source, "reach_ok": reach_ok,
            "kind": {"joints_2d": "measured" if tracked else "none", "wrist": "estimated" if tracked else source},
            "t2": {"q": arm_q(i, s, jump), "hand_q": hand_q(i, s), "reach_error_m": reach, "kind": "estimated",
                   "approach_error_deg": axes[0], "closing_error_deg": axes[1],
                   "finger_tip_miss_m": {str(f): None if f == missing else 0.001 for f in range(1, 6)}},
            "t2_gripper": {"q": [round(0.2 * i + 0.01 * j, 4) for j in range(7)], "grip_q": round(0.1 * i, 4), "gap_m": 0.05,
                           "reach_error_m": 0.001} if gripper else None}


def body(i):
    """The T2's trunk and neck at sample i, as worker_twin's samples[].t2_head."""
    return {"yaw_deg": 3.0 * i - 10, "lean_deg": 2.0 * i, "q": [round(-0.05 * i, 4), round(0.1 + 0.02 * i, 4)], "kind": "estimated"}


def make_twin(folder: Path, times, picture_t, left, right, head_kind=lambda i: "estimated") -> Path:
    samples = [{"t": t, "frame_id": 1000 + i, "photo": {"frame_id": 1000 + i, "video": 0, "t_s": ts, "dt_s": 0.0},
                "head": {"kind": head_kind(i), "p": EYE, "q": [round(float(v), 7) for v in le.quat_xyzw(head_r(i))]},
                "t2_head": body(i),
                "left": left(i), "right": right(i)} for i, (t, ts) in enumerate(zip(times, picture_t))]
    twin = {"schema": "augur.worker-twin.v1", "synthetic": False, "frame": {"name": "worker", "joint_order": le.HAND_JOINTS},
            "source": {"capture_id": CAPTURE, "run": RUN, "device": "Mentra_Live_TEST", "app": "mentra-live",
                       "video": [{"file": "video/001.mp4", "frame_id": 1000, "frames": len(times)}], "hands": {"name": "test"}},
            "lens": {"kind": "assumed", "k": [[100.0, 0, 64], [0, 100.0, 36], [0, 0, 1]]}, "body": {"height_m": 1.7},
            "head": {"kind": "test", "photos": [{"frame_id": 1000}]}, "rules": {"clock": "test clock"}, "fields": {"measured": "test"},
            "robot": {"model": "Booster T2 (test)", "scale": 1.0, "joints": JOINTS, "hand": {"joints": FINGERS}, "reach_ok_m": 0.02},
            "licences": {}, "limits": "test", "summary": {"samples": len(times)}, "samples": samples}
    folder.mkdir(parents=True)
    (folder / "worker_twin.json").write_text(json.dumps(twin))
    (folder / "request.json").write_text(json.dumps({"job_id": folder.name}))
    return folder / "worker_twin.json"


def make_run(folder: Path, pictures: int) -> Path:
    (folder / "video").mkdir(parents=True)
    (folder / "manifest.json").write_text(json.dumps({"session": RUN}))
    out = cv2.VideoWriter(str(folder / "video" / "001.mp4"), cv2.VideoWriter_fourcc(*"mp4v"), 25, (128, 72))
    assert out.isOpened(), "OpenCV cannot write mp4v here"
    for i in range(pictures):
        out.write(np.full((72, 128, 3), grey(i), np.uint8))
    out.release()
    return folder


def video(out: Path) -> tuple[list[float], tuple, list[float]]:
    """(each frame's mean grey, frame size, each frame's time) of the dataset's episode video."""
    path = out / "videos" / td.KEY / "chunk-000" / "file-000.mp4"
    cap, greys, size = cv2.VideoCapture(str(path)), [], None
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        greys.append(float(frame.mean()))
        size = (frame.shape[1], frame.shape[0])
    times = subprocess.run([le.ci.ffprobe(), "-v", "error", "-select_streams", "v:0", "-show_entries", "frame=best_effort_timestamp_time",
                            "-of", "csv=p=0", str(path)], capture_output=True, text=True, check=True).stdout.split()
    return greys, size, [float(x) for x in times]


def read(out: Path) -> tuple[dict, dict]:
    import pyarrow.parquet as pq
    info = json.loads((out / "meta" / "info.json").read_text())
    return info, {k: np.array(v, float) for k, v in pq.read_table(out / "data" / "chunk-000" / "file-000.parquet").to_pydict().items()}


def check_math() -> None:
    rng = np.random.default_rng(0)
    for _ in range(20):
        r = cv2.Rodrigues(rng.normal(size=3))[0]
        assert np.allclose(td.rot6d(r), r[:2].ravel()) and np.allclose(td.rot6d_matrix(td.rot6d(r)), r, atol=1e-12)
        assert np.allclose(td.qmat(le.quat_xyzw(r)), r, atol=1e-12)
    eef = lambda m: np.r_[m[:3, 3], td.rot6d(m[:3, :3])]  # noqa: E731
    t0, d = td.pose([0.1, 0.2, 0.5], rot([0.3, -0.2, 0.9], 40)), td.pose([0.01, -0.02, 0.03], rot([0, 0, 1], 15))
    rel = td.relative_wrist([eef(t0), eef(t0 @ d), eef(t0 @ d @ d)])
    assert np.allclose(rel, [eef(np.eye(4)), eef(d), eef(d @ d)], atol=1e-12)
    # A hand still in the worker frame, seen by a head pitching 20 deg: no motion once the cameras are given.
    w = td.pose([0.4, 0.1, 1.1], rot([1, 1, 0], 30))
    cams = [np.r_[EYE, le.quat_xyzw(head_r(i))] for i in (0, 5, 10)]
    chunk = [eef(np.linalg.inv(td.pose(EYE, head_r(i))) @ w) for i in (0, 5, 10)]
    assert np.allclose(td.relative_wrist(chunk, cams), eef(np.eye(4)), atol=1e-9)
    assert np.abs(td.relative_wrist(chunk)[2, :3]).max() > 0.05  # without them the head's pitch reads as hand motion


def check_on_grid(tmp: Path) -> None:
    import pandas as pd

    run = make_run(tmp / "captures" / CAPTURE / "bundle" / RUN, 8)
    (tmp / "captures" / CAPTURE / "capture.json").write_text(json.dumps({"capture_id": CAPTURE, "label": {"task": "labelled task"}}))
    times = [round(i / 25, 3) for i in range(8)]
    right = {0: dict(gripper=True), 1: dict(gripper=True), 2: dict(gripper=True), 3: dict(source="interpolated"),
             4: dict(source="predicted"), 5: dict(reach=0.05), 6: dict(axes=(20.0, 1.0)), 7: dict(jump=1.0)}
    left = {1: dict(missing=2), 2: dict(reach_ok=False)}
    twin = make_twin(tmp / "jobA", times, times, lambda i: None if i == 3 else hand(i, 0, **left.get(i, {})),
                     lambda i: hand(i, 1, **right.get(i, {})), head_kind=lambda i: "assumed" if i == 5 else "estimated")
    segments = tmp / "segments.json"
    segments.write_text(json.dumps({"schema": "augur.task-segments.v1", "capture_id": CAPTURE, "run": RUN, "how": "test",
                                    "segments": [{"start_s": 0.0, "end_s": 0.1, "action": "reach"},  # both ends of
                                                 {"start_s": 0.2, "end_s": 0.24, "action": "grasp"}]}))  # this one on rows
    out = tmp / "dataset-a"
    summary = td.export(twin, run, out, fps=25, long_side=64, segments=segments)
    n = 8
    assert summary["frames"] == n and not summary["resampled"] and summary["task"] == "labelled task", summary
    assert summary["samples_used"] == n and summary["segments"] == 2 and summary["labelled_share"] == 0.625, summary
    info, d = read(out)
    feats = info["features"]
    assert info["codebase_version"] == "v3.0" and info["fps"] == 25 and info["total_frames"] == n and info["total_tasks"] == 4
    names = feats["observation.state"]["names"]
    assert feats["observation.state"]["shape"] == [76] and feats["action"]["names"] == names and info["robot_type"] == "booster_t2_wuji"
    assert names[:7] == JOINTS["left"] and names[14:34] == FINGERS["left"] and names[54:57] == ["left_wrist.x", "left_wrist.y", "left_wrist.z"]
    assert feats["observation.state.hand_left_cam"]["shape"] == [63] and feats[td.KEY]["shape"] == [36, 64, 3]
    assert set(d) == {k for k, f in feats.items() if f["dtype"] != "video"}, set(d) ^ {k for k in feats}

    state, action = d["observation.state"], d["action"]
    assert state.shape == (n, 76) and action.shape == (n, 76) and names[72:] == td.BODY
    assert np.allclose(state[:, 72:76], [[math.radians(b["yaw_deg"]), math.radians(b["lean_deg"]), *b["q"]] for b in map(body, range(n))], atol=1e-6)
    assert np.allclose(d["robot_axis_error_deg"][6], [1.0, 2.0, 20.0, 1.0]) and np.isnan(d["robot_axis_error_deg"][3, :2]).all()
    assert np.allclose(d["next_source_dt_s"][:-1], 0.04, atol=1e-3) and np.isnan(d["next_source_dt_s"][-1])
    assert np.isnan(state[3, :7]).all() and np.isnan(state[3, 14:34]).all() and np.isnan(state[3, 54:63]).all()
    for i in range(n):
        for s in (0, 1):
            if s == 0 and i == 3:
                continue
            assert np.allclose(state[i, 7 * s:7 * s + 7], arm_q(i, s, 1.0 if (s, i) == (1, 7) else 0.0), atol=1e-6)
            fingers = np.array(hand_q(i, s))
            if (s, i) == (0, 1):
                fingers[4:8] = np.nan  # finger 2 (the index) not placed
            assert np.allclose(state[i, 14 + 20 * s:34 + 20 * s], fingers, atol=1e-6, equal_nan=True)
            eef = state[i, 54 + 9 * s:63 + 9 * s]
            assert np.allclose(eef[:3], wrist_cam(i, s), atol=1e-6)
            assert np.allclose(td.rot6d_matrix(eef[3:]), palm(i, s), atol=2e-5)
            assert np.allclose(d[f"observation.state.hand_{('left', 'right')[s]}_cam"][i], np.ravel(joints_cam(i, s)), atol=1e-6)
        assert np.allclose(td.qmat(d["observation.state.camera_rotation"][i]), head_r(i), atol=2e-5)
    assert np.allclose(d["observation.state.camera_position"], EYE, atol=1e-6)
    assert np.array_equal(action[:-1], state[1:], equal_nan=True) and np.array_equal(action[-1], state[-1], equal_nan=True)

    masks = {k[5:]: d[k] for k in d if k.startswith("mask.")}
    expect = {"valid": ([1, 1, 1, 0, 1, 1, 1, 1], [1] * 8), "observed": ([1, 1, 1, 0, 1, 1, 1, 1], [1, 1, 1, 0, 0, 1, 1, 1]),
              "interpolated": ([0] * 8, [0, 0, 0, 1, 0, 0, 0, 0]), "predicted": ([0] * 8, [0, 0, 0, 0, 1, 0, 0, 0]),
              "robot_reach_ok": ([1, 1, 1, 0, 1, 1, 1, 1], [1, 1, 1, 1, 1, 0, 1, 1]),
              "robot_pose_ok": ([1, 1, 1, 0, 1, 1, 1, 1], [1, 1, 1, 1, 1, 0, 0, 1]),
              "wearer_reach_ok": ([1, 1, 0, 0, 1, 1, 1, 1], [1] * 8),
              # left: row 1 has a NaN finger (rows 0, 1), row 3 no hand (2, 3); right: the 1 rad jump 6 -> 7; the last row
              "action_valid": ([0, 0, 0, 0, 1, 1, 1, 0], [1, 1, 1, 1, 1, 1, 0, 0]),
              "ys_reach_ok": ([0] * 8, [1, 1, 1, 0, 0, 0, 0, 0]), "ys_action_valid": ([0] * 8, [1, 1, 0, 0, 0, 0, 0, 0])}
    for key, (l, r) in expect.items():
        assert masks[key].T.tolist() == [l, r], (key, masks[key].T.tolist())
    assert masks["fresh"].tolist() == [1] * n and masks["head_estimated"].tolist() == [1, 1, 1, 1, 1, 0, 1, 1]
    assert np.abs(d["sample_dt_s"]).max() <= 1e-3 and d["stream_frame_id"].tolist() == list(range(1000, 1000 + n))
    ys = d["ys_gripper.state"]
    assert np.allclose(ys[:3, 7:14], [[0.2 * i + 0.01 * j for j in range(7)] for i in range(3)], atol=1e-6)
    assert np.allclose(ys[:3, 15], [0.0, 0.1, 0.2], atol=1e-6) and np.isnan(ys[3:, 7:]).all() and np.isnan(ys[:, :7]).all()
    assert np.array_equal(d["ys_gripper.action"][:-1], ys[1:], equal_nan=True)

    assert d[td.LANGUAGE].tolist() == [1, 1, 1, 3, 3, 2, 2, 3] and d["segment_index"].tolist() == [0, 0, 0, -1, -1, 1, 1, -1]
    tasks = pd.read_parquet(out / "meta" / "tasks.parquet")
    assert list(tasks.index) == ["labelled task", "reach", "grasp", "none"] and tasks["task_index"].tolist() == [0, 1, 2, 3]
    assert d["task_index"].tolist() == [0] * n
    modality = json.loads((out / "meta" / "modality.json").read_text())
    assert modality["state"] == modality["action"] == {k: {"start": a, "end": b} for k, (a, b) in td.LAYOUT.items()}
    assert modality["video"] == {"ego_view": {"original_key": td.KEY}} and modality["annotation"] == {"human.action.task_description": {}}
    stats = json.loads((out / "meta" / "stats.json").read_text())
    assert not np.isnan(np.array(stats["observation.state"]["mean"], float)).any() and stats["observation.state"]["count"] == [n]
    assert np.array(stats[td.KEY]["mean"]).shape == (3, 1, 1)
    episodes = pd.read_parquet(out / "meta" / "episodes" / "chunk-000" / "file-000.parquet")
    assert episodes["length"].tolist() == [n] and list(episodes["tasks"][0]) == ["labelled task"]

    prov = json.loads((out / "meta" / "augur_provenance.json").read_text())
    assert prov["capture_id"] == CAPTURE and prov["twin_job_id"] == "jobA" and prov["task_source"] == "capture.json label"
    assert prov["synthetic"] is False and "RETARGETED" in prov["robot_data"] and prov["frames"]["up"] == [0, 0, 1]
    assert prov["twin"]["lens"]["kind"] == "assumed" and "photos" not in prov["twin"]["head"]
    assert prov["segments"]["content"]["segments"][1]["action"] == "grasp" and len(prov["segments"]["sha256"]) == 64
    steady = prov["quality"]["head_steadiness"]  # the head pitches 2 deg a row; the wrist moves 1 cm a row in the camera
    assert np.allclose(steady["camera_turn_deg_per_row_p50_p90_p99"], [2, 2, 2], atol=1e-3), steady
    assert np.allclose(steady["wrist_step_m_per_row_p50_p90_p99"]["right"]["cam"], [0.01] * 3, atol=1e-4), steady
    limits = prov["joint_limits"]
    if "rad" in limits:  # MuJoCo and the robot models are here
        assert all(limits["rad"][name] for name in JOINTS["left"] + FINGERS["right"]), limits
        assert prov["ys_gripper_joint_limits"]["rad"]["left_gripper_joint"] == [0.0, 1.155], prov["ys_gripper_joint_limits"]
    else:
        print(f"joint limits not checked: {limits['error']}")

    greys, size, frame_t = video(out)
    assert len(greys) == n and size == (64, 36) and np.allclose(frame_t, np.arange(n) / 25, atol=1e-3), (len(greys), size, frame_t)
    assert np.allclose(greys, [grey(i) for i in range(n)], atol=GREY_TOL), greys

    # The twin's picture times are checked against the video: a twin made from another video is refused.
    bad = json.loads(twin.read_text())
    bad["samples"][3]["photo"]["t_s"] += 0.5
    (tmp / "jobBad").mkdir()
    (tmp / "jobBad" / "worker_twin.json").write_text(json.dumps(bad))
    try:
        td.export(tmp / "jobBad" / "worker_twin.json", run, tmp / "dataset-bad", task="x", long_side=64)
    except SystemExit as refused:
        assert "not the video the twin was made from" in str(refused), refused
    else:
        raise AssertionError("a twin whose picture times do not match its video was exported")

    try:
        from lerobot.datasets import LeRobotDataset
    except ImportError:
        print("lerobot not installed: skipped the LeRobotDataset load")
        return
    item = LeRobotDataset("local/twin", root=out)[2]
    assert tuple(item[td.KEY].shape) == (3, 36, 64) and tuple(item["observation.state"].shape) == (76,)
    print("LeRobotDataset loaded it")


def check_off_grid(tmp: Path) -> None:
    run = make_run(tmp / "runB" / RUN, 7)
    times = [0.0, 0.034, 0.068, 0.102, 0.136, 0.6, 0.634]  # ~29 a second, then a stall before 0.6 s
    twin = make_twin(tmp / "jobB", times, [round(i * 0.04, 4) for i in range(7)], lambda i: hand(i, 0), lambda i: None)
    out = tmp / "dataset-b"
    summary = td.export(twin, run, out, task="off grid", long_side=64)
    n = 16  # rows at 0.00 .. 0.60 s
    shown = [0, 1, 2, 4] + [4] * 11 + [5]  # nearest sample; in the stall, the picture before it
    fresh = [1, 1, 1, 1] + [0] * 11 + [1]
    assert summary["frames"] == n and summary["resampled"] and summary["samples_used"] == 5, summary
    assert summary["task"] == "off grid" and summary["mask_share"]["fresh"] == round(5 / 16, 3), summary
    _, d = read(out)
    assert d["mask.fresh"].tolist() == fresh and d["stream_frame_id"].tolist() == [1000 + j for j in shown]
    assert d["mask.valid"][:, 0].tolist() == fresh and d["mask.valid"][:, 1].tolist() == [0] * n
    assert np.allclose(d["sample_dt_s"], np.array(times)[shown] - np.arange(n) / 25, atol=1e-6)
    assert np.allclose(d["next_source_dt_s"][:-1], np.diff(np.array(times)[shown]), atol=1e-6)  # 0.034, 0.068, ...
    stall = np.array(fresh) == 0
    assert np.isnan(d["observation.state"][stall]).all() and np.isnan(d["observation.state.camera_rotation"][stall]).all()
    assert np.allclose(d["observation.state"][3, :7], arm_q(4, 0), atol=1e-6)  # row 3 (0.12 s) is sample 4 (0.136 s)
    assert d["mask.action_valid"][:, 0].tolist() == [1, 1, 1] + [0] * 13
    greys, size, frame_t = video(out)
    assert len(greys) == n and np.allclose(greys, [grey(j) for j in shown], atol=GREY_TOL), greys
    prov = json.loads((out / "meta" / "augur_provenance.json").read_text())
    assert prov["time"]["rows_not_fresh"] == [[4, 14]] and prov["time"]["seconds_not_fresh"] == 0.44
    assert prov["features"]["ys_gripper.state / ys_gripper.action"].startswith("absent") and prov["segments"] is None


def check_cleaned(tmp: Path) -> None:
    """--cleaned: cleaned.state / cleaned.action beside the raw ones (untouched), only the joint columns changed, NaN where
    the raw is NaN, flags and the transform's provenance; refused for a robot other than the T2 with Wuji hands."""
    run = make_run(tmp / "runC" / RUN, 12)
    times = [round(i * 0.04, 4) for i in range(12)]
    twin = make_twin(tmp / "jobC", times, times, lambda i: hand(i, 0), lambda i: hand(i, 1) if i < 8 else None)
    try:
        td.export(twin, run, tmp / "dataset-c0", long_side=64, cleaned=True)
        raise AssertionError("--cleaned must refuse a robot without Wuji hands")
    except SystemExit as e:
        assert "Wuji" in str(e), e
    doc = json.loads(twin.read_text())
    doc["robot"]["model"] = "booster_assets_hands/robots/T2/T2_31dof_WujiHand/T2_31dof_WujiHand.xml"
    twin.write_text(json.dumps(doc))
    raw_out, out = tmp / "dataset-c-raw", tmp / "dataset-c"
    td.export(twin, run, raw_out, long_side=64)
    td.export(twin, run, out, long_side=64, cleaned=True)
    _, r = read(raw_out)
    _, d = read(out)
    assert "cleaned.state" not in r and np.array_equal(d["observation.state"], r["observation.state"], equal_nan=True)
    c, raw = d["cleaned.state"], d["observation.state"]
    assert np.array_equal(np.isnan(c), np.isnan(raw)) and np.array_equal(c[:, 54:], raw[:, 54:], equal_nan=True)
    assert not np.allclose(c[:, :54], raw[:, :54], equal_nan=True) and np.isnan(c[8:, 7:14]).all()
    assert np.allclose(d["cleaned.action"][:-1], c[1:], equal_nan=True)
    assert (d["cleaned.flags"][:, 0].astype(int) & 1).all() and (d["cleaned.flags"][8:, 1] == 0).all()
    prov = json.loads((out / "meta" / "augur_provenance.json").read_text())["cleaned_reference"]
    assert prov["transform"] == "augur.twin-clean.v2" and prov["stats"]["left"]["arm_steps"] == 12, prov["stats"]


if __name__ == "__main__":
    check_math()
    with tempfile.TemporaryDirectory() as tmp:
        check_on_grid(Path(tmp))
        check_off_grid(Path(tmp))
        check_cleaned(Path(tmp))
    print("ok")
