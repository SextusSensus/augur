"""Self-check for lerobot_export.py: a tiny synthetic capture (2 s of rotated video, a walking and
turning camera) and a synthetic Mentra run become a dataset, which is read back and checked.

    python test_lerobot_export.py [keep_dir]

Needs ffmpeg/ffprobe, numpy, pyarrow, pandas. If lerobot is importable it also loads the result
with LeRobotDataset(root=...).
"""
import json
import math
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import capture_import as ci  # noqa: E402
import lerobot_export as le  # noqa: E402

FPS_IN, SECONDS, SPEED, YAW_RATE = 30, 2.0, 0.5, 0.3  # m/s along +X, rad/s about +Y (up)
T0 = 100.0  # device uptime of the first frame
LIMITED = (0, 1, 2, 30)  # ARKit "limited / initializing": 3 frames cut off at the start, one dip later
START = 3 / FPS_IN  # the episode starts at the first normally tracked frame
MENTRA_START = datetime(2026, 11, 4, 21, 0, 0, tzinfo=timezone.utc).timestamp()


def make_capture(root: Path) -> None:
    run = root / "capture" / "bundle" / "RUN"
    (run / "video" / "capture_bundle").mkdir(parents=True)
    (run / "metadata" / "capture_bundle" / "video").mkdir(parents=True)
    # The first exported iPhone frame (START after the first frame) lands on the Mentra clock at MENTRA_START.
    (run / "run.json").write_text(json.dumps({"id": "RUN", "startedAt": MENTRA_START - START - ci.APPLE_EPOCH}))
    movie = run / "video" / "capture_bundle" / "seg-000001.mov"
    plain = root / "plain.mov"
    subprocess.run([ci.ffmpeg(), "-v", "error", "-f", "lavfi", "-i", f"testsrc=size=64x48:rate={FPS_IN}", "-t", str(SECONDS),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(plain)], check=True)
    # Tag it like an upright iPhone (ffprobe: rotate=90). ffmpeg 4.4's mov muxer writes the tag inverted, so try both.
    for tag in ("270", "90"):
        subprocess.run([ci.ffmpeg(), "-v", "error", "-y", "-i", str(plain), "-c", "copy", "-metadata:s:v:0", f"rotate={tag}",
                        str(movie)], check=True)
        if ci.probe(movie)["rotation"] == 90:
            break
    assert ci.probe(movie)["rotation"] == 90
    n = int(SECONDS * FPS_IN)
    stamps, poses = [], []
    for i in range(n):
        t = T0 + i / FPS_IN
        th = YAW_RATE * (t - T0)
        r = [[math.cos(th), 0, math.sin(th)], [0, 1, 0], [-math.sin(th), 0, math.cos(th)]]
        m = {f"m{a}{b}": (r[a][b] if a < 3 and b < 3 else 0.0) for a in range(4) for b in range(4)}
        m.update({"m03": SPEED * (t - T0), "m13": 1.5, "m23": 0.0, "m33": 1.0})
        stamps.append({"frameID": i, "segmentID": "seg-000001", "sourceTimestampSeconds": t, "dropped": False})
        poses.append({"frameID": i, "rgbFrameTimestamp": t, "transform": m,
                      "intrinsics": {"fx": 50.0, "fy": 50.0, "cx": 32.0, "cy": 24.0},
                      **({"trackingState": "limited", "trackingStateReason": "initializing"} if i in LIMITED else {})})
    lines = lambda rows: "\n".join(json.dumps(r) for r in rows) + "\n"  # noqa: E731
    (run / "metadata" / "capture_bundle" / "video" / "seg-000001_frames.ndjson").write_text(lines(stamps))
    (run / "metadata" / "capture_bundle" / "pose.jsonl").write_text(lines(poses))


def make_mentra(root: Path) -> Path:
    run = root / "mentra-glasses-test"
    (run / "frames").mkdir(parents=True)
    (run / "manifest.json").write_text(json.dumps({"source": "mentra-live", "device": "Mentra_Live_TEST"}))
    stamp = lambda s: datetime.fromtimestamp(MENTRA_START + s, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: E731
    frames = []
    for n, (frame_id, second) in enumerate([(1, 0), (31, 1)]):
        path = run / "frames" / f"V{frame_id:09d}.jpg"
        subprocess.run([ci.ffmpeg(), "-v", "error", "-f", "lavfi", "-i", f"color=c={'red' if n == 0 else 'blue'}:size=128x72",
                        "-frames:v", "1", str(path)], check=True)
        frames.append({"frameId": frame_id, "file": f"frames/{path.name}", "timestamp": stamp(second)})
    (run / "frames.jsonl").write_text("\n".join(json.dumps(f) for f in frames) + "\n")
    # frameId 16 sits half way through second 0 (ids 1..31), 46 half way through second 1 (ids 31..61).
    hand = lambda side: {"chirality": side, "joints": [{"name": j, "x": float(k), "y": 2.0 * k, "confidence": 0.9}  # noqa: E731
                                                       for k, j in enumerate(le.HAND_JOINTS)]}
    records = [{"frameId": 16, "timestamp": stamp(0), "hands": [hand("right")]},
               {"frameId": 46, "timestamp": stamp(1), "hands": [hand("left"), hand("left"), hand("right")]},  # two lefts: ambiguous
               {"frameId": 61, "timestamp": stamp(2), "hands": []}]
    (run / "hand_arm_poses.jsonl").write_text("\n".join(json.dumps(r) for r in records) + "\n")
    return run


def frames_in(movie: Path) -> int:
    out = subprocess.run([ci.ffprobe(), "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
                          "stream=nb_read_frames,width,height", "-of", "json", str(movie)], capture_output=True, text=True, check=True)
    stream = json.loads(out.stdout)["streams"][0]
    return int(stream["nb_read_frames"]), (stream["width"], stream["height"])


def check_clock() -> None:
    """A camera that stalls (second 2 has only 5 frame ids) must not drag times out of their stamps."""
    stamp = lambda s: datetime.fromtimestamp(MENTRA_START + s, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: E731
    ids = {0: (1, 10, 20), 1: (31, 40), 2: (45,), 3: (50, 60, 70), 4: (100, 105)}
    records = [{"frameId": i, "timestamp": stamp(s)} for s, group in ids.items() for i in group]
    le.clock(records)
    t = {r["frameId"]: r["t"] - MENTRA_START for r in records}
    for s, group in ids.items():
        assert all(s <= t[i] < s + 1 for i in group), (s, [t[i] for i in group])
    assert np.allclose([t[45], t[60], t[10]], [2.0, 3.2, 0.3], atol=1e-6), t
    assert sorted(t, key=t.get) == sorted(t)
    # Frames before a stall (second 5, then nothing until second 9) keep their spacing at the run's
    # rate; the old clock interpolated toward second 9 and clamped all of them to 5.999.
    records = [{"frameId": i, "timestamp": stamp(s)} for s, group in {**ids, 5: (130, 140, 150), 9: (160,)}.items() for i in group]
    le.clock(records)
    t = {r["frameId"]: r["t"] - MENTRA_START for r in records}
    assert 5 <= t[130] < t[140] < t[150] < 5.999 and len({round(t[i], 6) for i in t}) == len(t), t


def check(tmp: Path) -> None:
    check_clock()
    import pandas as pd
    import pyarrow.parquet as pq

    make_capture(tmp)
    mentra = make_mentra(tmp)
    out = tmp / "dataset"
    result = le.export(tmp / "capture", out, fps=10, task="walk the corridor", long_side=64, mentra=mentra)
    n = 19  # START + 0.0 .. 1.8 s at 10 fps (the last source frame is at 1.967 s)
    assert result["frames"] == n, result
    assert result["size"] == (48, 64), result  # 64x48 sensor turned upright

    info = json.loads((out / "meta" / "info.json").read_text())
    assert info["codebase_version"] == "v3.0" and info["fps"] == 10 and info["total_frames"] == n
    feats = info["features"]
    assert feats["observation.images.third"]["shape"] == [64, 48, 3]
    assert feats["observation.images.ego"]["shape"] == [36, 64, 3]  # 1280x720 at long side 64
    assert feats["observation.state"]["shape"] == [7] and feats["action"]["shape"] == [7]
    assert feats["observation.hands.ego_2d"]["shape"] == [84]

    for key, size in (("observation.images.third", (48, 64)), ("observation.images.ego", (64, 36))):
        assert frames_in(out / "videos" / key / "chunk-000" / "file-000.mp4") == (n, size), key

    data = pq.read_table(out / "data" / "chunk-000" / "file-000.parquet").to_pydict()
    assert set(data) == {k for k, f in feats.items() if f["dtype"] != "video"}, set(data)
    assert np.allclose(data["timestamp"], np.arange(n) / 10) and data["index"] == list(range(n))
    state, action = np.array(data["observation.state"]), np.array(data["action"])
    assert state.shape == (n, 7) and action.shape == (n, 7)
    k = 7
    th = YAW_RATE * (START + k / 10)
    assert np.allclose(state[k], [SPEED * (START + k / 10), 1.5, 0, 0, math.sin(th / 2), 0, math.cos(th / 2)], atol=1e-5), state[k]
    assert np.allclose(action[k], [SPEED / 10, 0, 0, 0, math.sin(YAW_RATE / 20), 0, math.cos(YAW_RATE / 20)], atol=1e-5)
    assert np.allclose(action[-1], [0, 0, 0, 0, 0, 0, 1])
    assert np.abs(np.array(data["third_dt_s"])).max() <= 0.5 / 30 + 1e-6
    assert np.flatnonzero(np.array(data["third_valid"]) == 0).tolist() == [9]  # frame 30 = START + 0.9 s
    # action_valid: both ends valid (8->9 and 9->10 touch the invalid row), and the last row has no k+1.
    assert np.flatnonzero(np.array(data["action_valid"]) == 0).tolist() == [8, 9, n - 1], data["action_valid"]
    snap = action.copy()
    snap[3, :3] = [1.0, 0, 0]  # 1 m in one 0.1 s step: a tracking snap, not a motion
    assert le.action_valid(snap, np.ones(n), 10).tolist() == [1, 1, 1, 0] + [1] * (n - 5) + [0]

    hands, valid = np.array(data["observation.hands.ego_2d"]), np.array(data["ego_valid"])
    joints = [[j, 2 * j] for j in range(21)]
    assert np.isnan(hands[0]).all() and np.isnan(hands[10]).all()
    for row in (5, 15):  # row 15: the two "left" hands are dropped, the right one kept
        assert np.allclose(hands[row, 42:].reshape(21, 2), joints) and np.isnan(hands[row, :42]).all()
        assert valid[row].tolist() == [1, 0, 1]
    assert valid[0].tolist() == [1, 0, 0] and valid[18].tolist() == [0, 0, 0]

    tasks = pd.read_parquet(out / "meta" / "tasks.parquet")
    assert list(tasks.index) == ["walk the corridor"] and tasks["task_index"].tolist() == [0]
    episodes = pq.read_table(out / "meta" / "episodes" / "chunk-000" / "file-000.parquet").to_pylist()
    assert len(episodes) == 1 and episodes[0]["length"] == n and episodes[0]["dataset_to_index"] == n
    assert episodes[0]["videos/observation.images.ego/to_timestamp"] == n / 10
    stats = json.loads((out / "meta" / "stats.json").read_text())
    assert np.array(stats["observation.images.third"]["mean"]).shape == (3, 1, 1)
    assert stats["observation.images.third"]["count"] == [n] == stats["observation.state"]["count"]
    assert set(stats["action"]) == {"min", "max", "mean", "std", "count", "q01", "q10", "q50", "q90", "q99"}
    assert not np.isnan(np.array(stats["observation.hands.ego_2d"]["mean"], float)).any()
    prov = json.loads((out / "meta" / "augur_provenance.json").read_text())
    assert prov["synthetic"] is False and prov["up"] == [0, 1, 0] and prov["units"] == "metres"
    assert prov["capture_id"] == "capture" and len(prov["source_frames"]) == n
    assert prov["third_camera"]["K_video_first_frame"][0][0] == 50.0  # 64 px wide sensor -> 64 px tall video, scale 1
    assert prov["time"]["cut_at_start_tracking_not_normal"]["frames"] == 3 and prov["time"]["rows_third_invalid"] == [9]
    assert prov["time"]["rows_action_invalid"] == [8, 9, n - 1]
    assert prov["ego"]["ambiguous_hand_records"] == 1 and prov["ego"]["clock_offset_source"] == "assumed 0"

    try:
        from lerobot.datasets import LeRobotDataset
    except ImportError:
        print("lerobot not installed: skipped the LeRobotDataset load")
        return
    ds = LeRobotDataset("local/test", root=out)
    item = ds[7]
    assert tuple(item["observation.images.third"].shape) == (3, 64, 48) and tuple(item["observation.state"].shape) == (7,)
    assert item["task"] == "walk the corridor"
    print("LeRobotDataset loaded it")


def check_mentra_only(tmp: Path) -> None:
    """export_mentra on a synthetic run: the claw / arm chains are stubbed with known rows (their own tests
    check them); this checks the grid, sample-and-hold JPEGs, head interpolation, the k+1 action and stalls."""
    import cv2
    import mentra_arm as ma
    import mentra_retarget as mr
    import pyarrow.parquet as pq

    run, job = tmp / "mentra-only" / "mentra-glasses-x", tmp / "mentra-only" / "job"
    (run / "frames").mkdir(parents=True)
    (job / "inputs").mkdir(parents=True)
    stamp = lambda s: datetime.fromtimestamp(MENTRA_START + s, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: E731
    jpegs = [(1, 0), (31, 1), (61, 2), (91, 3), (121, 13), (151, 14)]  # 10 s stall before frameId 121
    for n, (f, sec) in enumerate(jpegs):
        cv2.imwrite(str(run / "frames" / f"V{f}.jpg"), np.full((720, 1280, 3), 30 * n, np.uint8))
        (job / "inputs" / f"in-{n}.jpg").write_bytes((run / "frames" / f"V{f}.jpg").read_bytes())
    lines = lambda rows: "".join(json.dumps(r) + "\n" for r in rows)  # noqa: E731
    (run / "frames.jsonl").write_text(lines({"frameId": f, "file": f"frames/V{f}.jpg", "timestamp": stamp(sec)} for f, sec in jpegs))
    (run / "hand_arm_poses.jsonl").write_text(lines({"frameId": f, "timestamp": stamp(sec), "hands": []} for f, sec in jpegs))
    (run / "manifest.json").write_text(json.dumps({"source": "mentra-live", "device": "Mentra_Live_TEST"}))
    (run / "detections.jsonl").write_text(lines([{"frameId": 1, "boxes": []}]))
    c2w = {}
    for f, deg in ((1, 0), (61, 40), (91, 60), (121, 60), (151, 60)):  # frameId 31 (view 1) held out: no camera
        m = np.eye(4)
        m[:3, :3] = cv2.Rodrigues(np.array([0, math.radians(deg), 0]))[0] @ np.diag([1.0, -1, -1])  # upright OpenCV camera
        m[:3, 3] = [f / 100, 1.6, 0]
        c2w[f] = m
    (job / "request.json").write_text(json.dumps({"image_urls": [f"gs://x/inputs/in-{n}.jpg" for n in range(6)],
                                                  "capture_report": {"frames": [{"frame_id": f, "file": f"V{f}.jpg"} for f, _ in jpegs]}}))
    (job / "reconstruction.json").write_text(json.dumps({
        "job_id": "j", "pose_source": "sfm", "up_source": "floor_plane", "scale_source": "da3_estimate", "fitted_views": [0, 2, 3, 4, 5],
        "extrinsic": [np.linalg.inv(c2w[f])[:3].tolist() for f in (1, 61, 91, 121, 151)], "evaluation": {"holdout_views": [1]}}))

    claw = lambda f, x, g: {"frame_id": f, "hand": "right", "valid": True, "pos_ros": [x, 0, 0], "quat_ros": [0, 0, 0, 1],  # noqa: E731
                            "gripper_open_0_1": g, "grasp": g < 0.3}
    claws = [claw(30, 0.3, 0.8), claw(34, 0.31, 0.2), {"frame_id": 34, "hand": "left", "valid": False}, claw(119, 0.4, 0.5)]
    angles = {k: {"rad": 0.1 * (i + 1), "valid": True} for i, k in enumerate(le.ARM_NAMES[:4])}
    arm_rows = [{"frame_id": 34, "hand": "right", "valid": True, "reach_ok": True, "angles": angles,
                 "joints": {"elbow": {"ros": [0.1, -0.2, -0.3]}}}]

    def fake(name, rows):
        def process(root, out, *a, **kw):
            out.mkdir(parents=True)
            (out / name).write_text(lines(rows))
            return {"provenance": {"estimator": "test"}, "summary": {}}
        return process

    real = mr.process, ma.process
    mr.process, ma.process = fake("claw_actions.jsonl", claws), fake("arm_chain.jsonl", arm_rows)
    try:
        out = tmp / "mentra-only" / "dataset"
        result = le.export_mentra(run, out, job / "reconstruction.json", task="pick")
    finally:
        mr.process, ma.process = real
    step = mr.STREAM_FPS / 8
    n = round(150 / step) + 1  # the last JPEG gets its own row
    assert result["rows"] == n and result["jpegs"] == 6, result
    info = json.loads((out / "meta" / "info.json").read_text())
    assert info["fps"] == 8 and info["total_frames"] == n and info["features"]["observation.state"]["shape"] == [23]
    assert info["features"]["action"]["shape"] == [32] and info["robot_type"] == "human_mentra_ego"
    movie = cv2.VideoCapture(str(out / "videos" / "observation.images.ego" / "chunk-000" / "file-000.mp4"))
    assert int(movie.get(cv2.CAP_PROP_FRAME_COUNT)) == n and int(movie.get(cv2.CAP_PROP_FRAME_WIDTH)) == 640
    d = {k: np.array(v, float) for k, v in pq.read_table(out / "data" / "chunk-000" / "file-000.parquet").to_pydict().items()}
    assert np.allclose(d["timestamp"], np.arange(n) / 8, atol=1e-6)
    fresh = np.flatnonzero(d["ego_image_fresh"])
    assert fresh.tolist() == [round((f - 1) / step) for f, _ in jpegs], fresh  # one fresh row per real JPEG
    assert (d["ego_image_age_s"] >= -step / 2 / mr.STREAM_FPS - 1e-6).all()
    k31 = round(30 / step)  # the held-out JPEG's row: head yaw interpolated between frameIds 1 and 61
    yaw = 40 * (k31 * step) / 60
    head = cv2.Rodrigues(np.array([0, math.radians(yaw), 0]))[0] @ np.diag([1.0, -1, -1]) @ mr.CAM_TO_ROS.T  # head_link in world
    assert abs(abs(d["observation.state"][k31, 3:7] @ le.quat_xyzw(head)) - 1) < 1e-5
    assert np.allclose(d["observation.state"][k31, :3], [(1 + k31 * step) / 100, 1.6, 0], atol=1e-5)
    assert d["head_pose_valid"][k31].tolist() == [1, 1, 1] and d["head_pose_valid"][0].tolist() == [1, 0, 0]
    r30, r34 = round(29 / step), round(33 / step)
    assert r34 == r30 + 1
    assert np.allclose(d["observation.state"][r30, 15:], [0.3, 0, 0, 0, 0, 0, 1, 0.8]) and np.isnan(d["observation.state"][r30, 7:15]).all()
    assert np.allclose(d["action"][r30, 16:25], [0.31, 0, 0, 0, 0, 0, 1, 0.2, 1])  # row k+1's claw, grasp closed
    assert np.allclose(d["action"][r30, 25:], [0.1, 0.2, 0.3, 0.4, 0.1, -0.2, -0.3])  # and its arm chain
    assert d["action_valid"][r30].tolist() == [0, 1, 0, 1] and d["hand_valid"][r34].tolist() == [0, 1, 0, 1]
    stall = np.flatnonzero(d["stream_stall_after"])
    assert len(stall) == 1 and 1 + stall[0] * step < 121 <= 1 + (stall[0] + 1) * step
    r119 = round(118 / step)
    assert r119 == stall[0] and d["hand_valid"][r119, 1] == 1 and d["action_valid"][r119, 1] == 0  # stall: no next moment
    assert d["head_pose_valid"][r119, 2] == 1  # its head pose bracket 91 -> 121 spans the stall: flagged far
    prov = json.loads((out / "meta" / "augur_provenance.json").read_text())
    assert prov["mentra_only"] and prov["sfm_job"]["frame_mapping"].startswith("md5 of 6")
    assert prov["frames"]["holdout_jpeg_frame_ids"] == [31] and prov["time"]["stalls"]["count"] == 1
    assert "ESTIMATE" in prov["scale"] and prov["detections"]["license"] == "AGPL-3.0"
    assert (out / "meta" / "detections.jsonl").read_text() == (run / "detections.jsonl").read_text()
    try:
        from lerobot.datasets import LeRobotDataset
    except ImportError:
        print("lerobot not installed: skipped the Mentra-only LeRobotDataset load")
        return
    ds = LeRobotDataset("local/mentra", root=out)
    item = ds[k31]
    assert tuple(item["observation.images.ego"].shape) == (3, 360, 640) and tuple(item["action"].shape) == (32,)
    assert item["task"] == "pick"
    print("LeRobotDataset loaded the Mentra-only episode")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        check_mentra_only(Path(tmp))
    if not (ci.ffmpeg() and ci.ffprobe()):
        print("no ffmpeg/ffprobe on PATH (or AUGUR_FFMPEG / AUGUR_FFPROBE): skipped the iPhone capture export check")
    elif len(sys.argv) > 1:
        Path(sys.argv[1]).mkdir(parents=True, exist_ok=True)
        check(Path(sys.argv[1]))
    else:
        with tempfile.TemporaryDirectory() as tmp:
            check(Path(tmp))
    print("ok")
