"""Self-check for LiDAR depth in capture jobs (local/CAPTURE_DEPTH.md): frame vetting, video/pose/
depth matching on ARKit time, upright cameras, depth intrinsics and the job request. Stdlib only;
ffmpeg is stubbed. With numpy it also runs worker.py's numpy LiDAR helpers (read straight from
the file, so torch is not needed). Run: python -I local/test_capture_depth.py"""
import ast
import json
import math
import os
import random
import struct
import sys
import tempfile
import zlib
from pathlib import Path

TMP = Path(tempfile.mkdtemp(prefix="augur-depth-test-"))
os.environ["LOCAL_STORAGE_ROOT"] = str(TMP / "storage")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import capture_import  # noqa: E402
assert capture_import.FRAME_PICK == "time" or os.environ.get("AUGUR_FRAME_PICK")  # the default since 2026-11-09
capture_import.FRAME_PICK = "pose"  # the pose-picker checks below; time mode is tested with explicit options
import localgcs  # noqa: E402

try:
    import numpy as np
except ImportError:
    np = None


def close(a, b, tol=1e-9):
    return all(abs(x - y) <= tol for x, y in zip(a, b))


def matmul(a, b):
    return [[sum(a[r][k] * b[k][c] for k in range(len(b))) for c in range(len(b[0]))] for r in range(len(a))]


def project(k, w2c, point):
    """Pixel of a world point: OpenCV camera (+Z forward, +Y down), pixel centres at integers."""
    x, y, z = (sum(w2c[r][c] * v for c, v in enumerate([*point, 1.0])) for r in range(3))
    return (k[0][0] * x / z + k[0][2], k[1][1] * y / z + k[1][2]), z


def unproject_pixel(k, w2c, u, v, depth):
    """World point of pixel (u, v) at z-depth `depth`: worker.unproject() for one pixel."""
    camera = [(u - k[0][2]) * depth / k[0][0], (v - k[1][2]) * depth / k[1][1], depth]
    shifted = [camera[r] - w2c[r][3] for r in range(3)]
    return [sum(w2c[r][c] * shifted[r] for r in range(3)) for c in range(3)]  # R^T (x - t)


def turn_pixel(u, v, size, turns):
    """Where pixel (u, v) of a W x H image lands after `turns` clockwise quarter turns. ffmpeg's
    autorotate for rotate=90 equals numpy.rot90(frame, -1), checked on the real capture."""
    width, height = size
    for _ in range(turns % 4):
        u, v, width, height = height - 1 - v, u, height, width
    return u, v


def arkit_pose(position, yaw_deg, pitch_deg):
    """ARKit camera-to-world (right-handed, +Y up, camera looks down -Z): yaw about world +Y,
    then pitch about the camera's +X."""
    a, b = math.radians(yaw_deg), math.radians(pitch_deg)
    yaw = [[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]]
    pitch = [[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]]
    rotation = matmul(yaw, pitch)
    rows = [rotation[r] + [position[r]] for r in range(3)] + [[0, 0, 0, 1]]
    return {"transform": {f"m{r}{c}": float(rows[r][c]) for r in range(4) for c in range(4)}}, rotation


# ---- 1. Upright cameras: K and w2c turn with the image, for every quarter turn ----------------
SIZE = (256, 192)  # sensor-layout W x H, like 3840x2160
K = [[200.0, 0.0, 120.3], [0.0, 210.0, 90.7], [0.0, 0.0, 1.0]]
pose, _ = arkit_pose([0.4, 1.2, -0.3], 35.0, -12.0)
W2C = capture_import.opencv_w2c(pose)
cam = [pose["transform"][f"m{r}3"] for r in range(3)]
rng = random.Random(1)
for turns in range(4):
    k2, w2c2 = capture_import.turn_camera(K, W2C, SIZE, turns)
    for _ in range(20):
        # A point in front of the camera: unproject a random pixel at a random depth.
        point = unproject_pixel(K, W2C, rng.uniform(0, SIZE[0] - 1), rng.uniform(0, SIZE[1] - 1), rng.uniform(0.3, 6))
        (u, v), z = project(K, W2C, point)
        (u2, v2), z2 = project(k2, w2c2, point)
        assert close((u2, v2, z2), (*turn_pixel(u, v, SIZE, turns), z), 1e-6), (turns, (u, v), (u2, v2))
    rotation = [row[:3] for row in w2c2[:3]]
    det = (rotation[0][0] * (rotation[1][1] * rotation[2][2] - rotation[1][2] * rotation[2][1])
           - rotation[0][1] * (rotation[1][0] * rotation[2][2] - rotation[1][2] * rotation[2][0])
           + rotation[0][2] * (rotation[1][0] * rotation[2][1] - rotation[1][1] * rotation[2][0]))
    assert abs(det - 1) < 1e-9, det  # still a proper rotation: no mirror sneaks in
assert capture_import.turn_camera(K, W2C, SIZE, 0) == (K, W2C)

# Resizing keeps every pixel's ray (pixel centres at integers).
half = capture_import.scale_k(K, 0.5, 0.25)
assert close([half[0][0], half[0][2], half[1][1], half[1][2]], [100.0, 59.9, 52.5, 22.3]), half
assert capture_import.scale_k(K, 1, 1) is K

# ---- 2. A depth plane in front of a known pose lands where it should in ARKit world --------------
# The phone is upright (portrait), so the video carries rotate=90 and frames turn clockwise once.
pose, rotation = arkit_pose([1.0, 1.5, 2.0], 30.0, -10.0)
right, up, back = ([rotation[r][c] for r in range(3)] for c in range(3))  # ARKit camera axes in world
position = [1.0, 1.5, 2.0]
depth_size = (64, 48)
k_depth, w2c_depth = capture_import.turn_camera(capture_import.scale_k(K, 0.25, 0.25), capture_import.opencv_w2c(pose),
                                                depth_size, 1)
cu, cv = k_depth[0][2], k_depth[1][2]
centre = unproject_pixel(k_depth, w2c_depth, cu, cv, 2.0)
# The principal point's ray is the optical axis: 2 m along the camera's -Z (ARKit looks down -Z).
assert close(centre, [position[i] - 2.0 * back[i] for i in range(3)], 1e-9), centre
# One pixel right in the upright image is the device's +Y (up when held in landscape-right), one
# pixel down its +X: holding the phone upright turns it a quarter clockwise from landscape-right.
assert close(unproject_pixel(k_depth, w2c_depth, cu + 1, cv, 2.0),
             [centre[i] + 2.0 / k_depth[0][0] * up[i] for i in range(3)], 1e-9)
assert close(unproject_pixel(k_depth, w2c_depth, cu, cv + 1, 2.0),
             [centre[i] + 2.0 / k_depth[1][1] * right[i] for i in range(3)], 1e-9)
assert up[1] > 0.9  # sanity: the pose is only slightly pitched, so the device's +Y is near world up


# ---- 3. A synthetic capture: vetting, ARKit-time matching, depth fields of the job ------------
def png(width, height, rows, bits):
    """Grey PNG; rows: lists of ints (16- or 8-bit)."""
    raw = b"".join(b"\0" + (struct.pack(f">{width}H", *row) if bits == 16 else bytes(row)) for row in rows)

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, bits, 0, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def jpeg_header(width, height):
    """Just enough JPEG for jpeg_size(): SOI, APP0 and a baseline SOF0."""
    app0 = b"\xff\xe0" + struct.pack(">H", 16) + b"JFIF\0\x01\x01\0\0\x01\0\x01\0\0"
    sof0 = b"\xff\xc0" + struct.pack(">HBHHB", 17, 8, height, width, 3) + b"\x01\x22\x00\x02\x11\x01\x03\x11\x01"
    return b"\xff\xd8" + app0 + sof0 + b"\xff\xd9"


SEG, RUN, FRAMES, VIDEO = "seg-0001", "RUN-DEPTH", 60, (256, 192)
cid = "c" * 32
run = TMP / "storage" / "local" / "captures" / cid / "bundle" / RUN
for folder in ("video/capture_bundle", "metadata/capture_bundle/video", "metadata/capture_bundle/metadata",
               "depth/capture_bundle/depth", "depth/capture_bundle/confidence"):
    (run / folder).mkdir(parents=True)
(run / "run.json").write_text(json.dumps({"id": RUN, "startedAt": 783000000.0, "endedAt": 783000002.0}))
(run / "video" / "capture_bundle" / f"{SEG}.mov").write_bytes(b"stub")
localgcs.Client().bucket("local").blob(f"captures/{cid}/capture.json").upload_from_string(json.dumps({"capture_id": cid}))


def t(frame_id):  # ARKit frame time: 30 Hz with a 0.2 s stall (thermal, say) before frame 56
    return 5000.0 + frame_id / 30 + (0.2 if frame_id >= 56 else 0.0)


def x(frame_id):  # walking along world +X at 0.6 m/s; ARKit snaps 1 m at frame 24
    return 0.02 * frame_id + (1.0 if frame_id >= 24 else 0.0)


fx = 200.0
fov = 2 * math.degrees(math.atan(VIDEO[0] / (2 * fx)))
poses, frames_log, depth_log = [], [], []
for frame_id in range(FRAMES):
    yaw = 10.0 if frame_id == 45 else 0.0  # a one-frame 10 degree spike: 300 deg/s
    record, _ = arkit_pose([x(frame_id), 1.4, 0.0], yaw, 0.0)
    record.update(frameID=frame_id, rgbFrameTimestamp=t(frame_id), relocalizationState="stable",
                  trackingState="limited" if frame_id < 3 else "normal",
                  intrinsics={"fx": fx, "fy": fx, "cx": 127.5, "cy": 95.5, "matrix": [fx, 0, 127.5, 0, fx, 95.5, 0, 0, 1]},
                  optics={"fieldOfViewDegreesHorizontal": fov}, exposure={"exposureDurationSeconds": 1 / 60})
    poses.append(json.dumps(record))
    # Frame 50's video stamp is 10 ms off its pose: over AUGUR_SYNC_TOLERANCE_MS, so it has none.
    frames_log.append(json.dumps({"frameID": frame_id, "segmentID": SEG, "dropped": False,
                                  "sourceTimestampSeconds": t(frame_id) + (0.010 if frame_id == 50 else 0.0)}))
    if frame_id % 2 == 0:  # depth every second camera frame, named by the camera frame id
        name = f"frame_{frame_id:08d}.png"
        rows = [[2000] * 64 for _ in range(48)]
        (run / "depth/capture_bundle/depth" / name).write_bytes(png(64, 48, rows, 16))
        (run / "depth/capture_bundle/confidence" / name).write_bytes(png(64, 48, [[2] * 64 for _ in range(48)], 8))
        skew = {40: 0.003, 42: 0.008}.get(frame_id, 0.0)  # 3 ms is matched; 8 ms is not
        depth_log.append(json.dumps({"frameID": frame_id, "mode": {"both": {}}, "width": 64, "height": 48,
                                     "synchronization": {"depthTimestamp": t(frame_id) + skew}}))
frames_log.append(json.dumps({"frameID": FRAMES, "segmentID": SEG, "dropped": True, "dropReason": "backpressure"}))
(run / "metadata/capture_bundle/pose.jsonl").write_text("\n".join(poses))
(run / "metadata/capture_bundle/video" / f"{SEG}_frames.ndjson").write_text("\n".join(frames_log))
(run / "metadata/capture_bundle/metadata/depth_metadata_stream.ndjson").write_text("\n".join(depth_log))
# Gyro at 100 Hz on the ARFrame clock: a steady 0.05 rad/s (0.05 deg per 1/60 s exposure), and an
# 8 Hz-style shake of 2 rad/s across the optical axis that lands only inside frame 30's exposure.
# Pose differences cannot see it (frame 30's pose is on the straight walk); the gyro must.
(run / "imu" / "capture_bundle").mkdir(parents=True)
imu = []
for n in range(260):
    stamp = 5000.0 - 0.3 + n * 0.01
    rate = 2.0 if abs(stamp - t(30)) < 0.006 else 0.05
    imu.append(json.dumps({"captureTimestamp": stamp, "gyroscope": {"x": rate * 0.6, "y": rate * 0.8, "z": 3.0}}))
(run / "imu/capture_bundle/imu.jsonl").write_text("\n".join(imu))  # z (roll) is fast but smears nothing
# A broken depth file (not a PNG) is skipped, never trusted.
(run / "depth/capture_bundle/depth/frame_00000059.png").write_bytes(b"PNG")
(run / "depth/capture_bundle/confidence/frame_00000059.png").write_bytes(b"PNG")

# Stub ffmpeg: the movie is 256x192 with rotate=90; decoded frames report their upright size.
decoded = []
capture_import.ffmpeg = capture_import.ffprobe = lambda: "stub"
capture_import.probe = lambda movie: {"width": VIDEO[0], "height": VIDEO[1], "frames": FRAMES, "duration": 2.0, "rotation": 90}


def fake_decode(movie, indices, out_dir, *, small, size=None):
    if not small:
        decoded.append(size)
    paths = []
    for n, index in enumerate(sorted(indices)):
        path = Path(out_dir) / f"{movie.stem}-{'s' if small else 'f'}-{n:05d}"
        if small:  # a 160x120 grey thumbnail whose sharpness varies by frame
            noise = random.Random(index)
            path.write_bytes(b"P5 160 120 255\n" + bytes(noise.randrange(256) for _ in range(160 * 120)))
        else:
            path.write_bytes(jpeg_header(*(size or (VIDEO[1], VIDEO[0]))))  # autorotate: 192 x 256
        paths.append(path)
    return paths


# Sharpness frames: SCORE_SIDE on the long side, aspect kept, area-scaled (not 4K squashed to a 160x120 thumbnail).
argv_seen, real_run = [], capture_import.subprocess.run
capture_import.subprocess.run = lambda argv, **kw: argv_seen.append(argv)
try:
    capture_import._decode(Path("x.mov"), [3], Path(tempfile.mkdtemp()), small=True)
except capture_import.ApiError:  # the stub wrote no frames
    pass
capture_import.subprocess.run = real_run
assert capture_import.SCORE_SIDE == 480 and argv_seen[0][argv_seen[0].index("-vf") + 1] == \
    "select=eq(n\\,3),scale=480:480:force_original_aspect_ratio=decrease:flags=area,format=gray", argv_seen
pixels = bytes(random.Random(5).randrange(256) for _ in range(7 * 5))  # the fast score is the plain Laplacian variance
lap = [4 * pixels[i] - pixels[i - 1] - pixels[i + 1] - pixels[i - 7] - pixels[i + 7] for y in range(1, 4) for i in range(y * 7 + 1, y * 7 + 6)]
assert abs(capture_import.sharpness(b"P5 7 5 255\n" + pixels) - sum((v - sum(lap) / 15) ** 2 for v in lap) / 15) < 1e-9

capture_import._decode = fake_decode
capture_import.DECODE_CACHE_MB = 0  # these checks count real decodes; the decode cache has its own below
request, files, report = capture_import.spatial_inputs("local", cid, {"fit_frames": 10, "gaussian_render_max_side": 128})
vet = report["vetting"]
assert request["geometry"] == "lidar" and report["geometry"] == "lidar", report
assert vet["dropped_tracking"] == 3 and vet["dropped_fast_rotation"] == 3 and vet["dropped_no_pose"] == 1, vet
assert vet["sync_rejected"] == 1 and vet["dropped_by_recorder"] == 1, vet
assert vet["pose_jump_count"] == 1 and vet["pose_jumps"][0]["frame_id"] == 24 and vet["pose_jumps"][0]["m_s"] > 3, vet
assert vet["dropped_motion_blur"] == 1, vet  # frame 30's shake, from the gyro alone
assert vet["dropped_other_runs"] == 21 and vet["usable_frames"] == 31, vet  # frames 3-23 sit before the jump
assert vet["frame_gaps"]["count"] == 1 and 0.2 < vet["frame_gaps"]["max_s"] < 0.25, vet
assert report["depth_frames"] == 30, report  # 30 good depth PNGs; the broken one is ignored
ids = [frame["frame_id"] for frame in report["frames"]]
assert len(ids) == len(files) == 10 and ids == sorted(set(ids)), ids
assert all(24 <= i and i % 2 == 0 and i not in (30, 42, 44, 46, 50) for i in ids), ids  # vetted, with depth
assert all(abs(frame["smear_deg"] - math.degrees(0.05 / 60)) < 1e-3 for frame in report["frames"]), report["frames"]
# Seed depth: every vetted frame with depth, not just the 10 picked, minus those within 0.1 s of the held-out one.
with_depth = [24, 26, 28, 32, 34, 36, 38, 40, 48, 52, 54, 56, 58]
seed_ids = [int(u.rsplit("_", 1)[1][:8]) for u in request["seed_depth_urls"]]
assert seed_ids == [f for f in with_depth if abs(t(f) - t(ids[5])) > 0.1], (seed_ids, ids[5])
assert report["seed_depth_frames"] == len(seed_ids) == len(request["seed_depth_extrinsics"]) == len(request["seed_depth_intrinsics"])
for n, frame_id in enumerate(ids):
    if frame_id in seed_ids:  # the same ARFrame camera as the fitted frame's depth fields
        s = seed_ids.index(frame_id)
        assert close(sum(request["seed_depth_extrinsics"][s], []), sum(request["extrinsics"][n][:3], []), 1e-6)
        assert close(sum(request["seed_depth_intrinsics"][s], []), sum(request["depth_intrinsics"][n], []), 1e-4)
        assert request["seed_depth_confidence_urls"][s] == request["depth_confidence_urls"][n]
# Near-duplicate views stop the picker early: 1000 asked, only the spread-out ones come back.
still = [{"pose": arkit_pose([0.001 * (i % 3), 1.4, 0.0], 0.0, 0.0)[0]} for i in range(30)]
moving = [{"pose": arkit_pose([0.5 * (i + 1), 1.4, 0.0], 0.0, 0.0)[0]} for i in range(5)]
assert len(capture_import.spread(still + moving, 1000, True, min_sep=0.01)) == 6  # 1 of the 30 copies + 5
assert len(capture_import.spread(still + moving, 1000, True)) == 8  # only exact copies go: 3 spots + 5
assert [frame["depth_frame_id"] for frame in report["frames"]] == ids  # same ARFrame
assert report["sync_ms"]["depth"]["max"] <= 5 and report["sync_ms"]["pose"]["max"] == 0, report["sync_ms"]
assert request["holdout_views"] == [5] and [f["holdout"] for f in report["frames"]] == [n == 5 for n in range(10)]
assert decoded == [(96, 128)], decoded  # one movie, decoded once, upright at the fit size (128 px long side)
# Upright fit-size cameras: 256x192 -> 128x96 (scale 0.5) -> one clockwise turn -> 96x128.
for frame_id, k, w2c in zip(ids, request["intrinsics"], request["extrinsics"]):
    assert close(sum(k, []), [100, 0, 47.5, 0, 100, 63.5, 0, 0, 1]), k
    # Identity ARKit rotation: OpenCV w2c is diag(1,-1,-1); the turn makes its rows (y, x, -z).
    assert close(sum(w2c, []), [0, 1, 0, -1.4, 1, 0, 0, -x(frame_id), 0, 0, -1, 0, 0, 0, 0, 1]), (frame_id, w2c)
# Depth: 64x48 sensor-layout PNGs, K scaled by 1/4 then turned like the frames.
assert request["depth_turns_cw"] == 1 and "smoothedSceneDepth" in request["depth_source"]
assert len(request["depth_urls"]) == len(request["depth_confidence_urls"]) == len(request["depth_intrinsics"]) == 10
for frame_id, url, confidence, k in zip(ids, request["depth_urls"], request["depth_confidence_urls"], request["depth_intrinsics"]):
    assert url.startswith(f"gs://local/captures/{cid}/bundle/{RUN}/depth/capture_bundle/depth/") and url.endswith(f"frame_{frame_id:08d}.png")
    for link in (url, confidence):
        assert localgcs.Client().bucket("local").blob(link[len("gs://local/"):]).download_as_bytes()[:4] == b"\x89PNG"
    assert close(sum(k, []), [50, 0, 23.5, 0, 50, 31.5, 0, 0, 1]), k
assert request["view_timestamps"][0] == 0 and request["view_timestamps"] == sorted(request["view_timestamps"])
assert request["capture_report"] is report and "fit_frames" not in request
# LiDAR defaults: 20 steps per fitted frame, never under MIN_FIT_STEPS; 2M seed points.
assert request["optimization_steps"] == max(capture_import.MIN_FIT_STEPS, 20 * 10) and request["max_points"] == 2_000_000
json.dumps(request)  # the request must be plain JSON

# frame_pick "time": the sharpest frame per 1/fit_fps slot, slots widened to respect the cap.
assert capture_import.time_slots([0, .1, .2, .3, .4, .5], [1, 5, 2, 9, 3, 4], 4, 100) == ([1, 3, 5], 0.25)
picks, width = capture_import.time_slots([i / 30 for i in range(3000)], [i % 7 for i in range(3000)], 4, 50)
assert len(picks) <= 50 and width >= 0.25 and all(p % 7 == 6 or p > 2990 for p in picks), (len(picks), width)
timed, _, report = capture_import.spatial_inputs("local", cid, {"frame_pick": "time", "fit_fps": 4, "gaussian_render_max_side": 128})
ids = [frame["frame_id"] for frame in report["frames"]]
assert report["frame_pick"]["mode"] == "time" and report["frame_pick"]["slot_s"] == 0.25, report["frame_pick"]
slots = [int((t(i) - t(with_depth[0])) / 0.25 + 1e-9) for i in ids]
assert set(ids) <= set(with_depth) and slots == sorted(set(slots)), (ids, slots)  # one vetted depth frame per slot
assert [frame["depth_frame_id"] for frame in report["frames"]] == ids  # each pick keeps its own ARFrame's depth
for frame_id, w2c in zip(ids, timed["extrinsics"]):  # ...and its own ARKit pose
    assert close(sum(w2c, []), [0, 1, 0, -1.4, 1, 0, 0, -x(frame_id), 0, 0, -1, 0, 0, 0, 0, 1]), (frame_id, w2c)
assert timed["optimization_steps"] == max(capture_import.MIN_FIT_STEPS, 20 * len(ids))
assert "frame_pick" not in timed and "fit_fps" not in timed and report["frame_pick"]["cap"] == capture_import.TIME_FIT_CAP
capped, _, report = capture_import.spatial_inputs("local", cid, {"frame_pick": "time", "fit_fps": 15, "fit_frames": 3})
assert len(report["frames"]) <= 3 and report["frame_pick"]["slot_s"] > 0.5, report["frame_pick"]

no_seed, _, _ = capture_import.spatial_inputs("local", cid, {"fit_frames": 10, "seed_all_depth": False,
                                                               "optimization_steps": 77, "max_points": 50_000})
assert "seed_depth_urls" not in no_seed and "seed_all_depth" not in no_seed
assert no_seed["optimization_steps"] == 77 and no_seed["max_points"] == 50_000  # the caller's values win

# geometry da3 on the same capture: full-size upright frames, depth still attached where matched.
decoded.clear()
request, files, report = capture_import.spatial_inputs("local", cid, {"geometry": "da3", "frames": 6})
assert request["geometry"] == "da3" and len(files) == 6 and decoded == [None], (request["geometry"], decoded)
assert all(close(sum(k, []), [200, 0, 95.5, 0, 200, 127.5, 0, 0, 1]) for k in request["intrinsics"])
assert all(url for url in request["depth_urls"]) and request["holdout_views"] == [5]
# No poses: DA3 alone, no cameras and no depth; asking for lidar without poses is refused.
request, _, report = capture_import.spatial_inputs("local", cid, {"use_poses": False, "frames": 6})
assert request["geometry"] == "da3" and "extrinsics" not in request and "depth_urls" not in request, request
try:
    capture_import.spatial_inputs("local", cid, {"use_poses": False, "geometry": "lidar"})
    raise AssertionError("lidar without poses was accepted")
except capture_import.ApiError as error:
    assert error.code == 409 and "poses" in str(error), error
for bad in ({"fit_frames": 2}, {"fit_frames": 1001}, {"geometry": "nerf"}, {"gaussian_render_max_side": 10},
            {"frame_pick": "random"}, {"fit_fps": 0.1}, {"fit_fps": True}):
    try:
        capture_import.spatial_inputs("local", cid, bad)
        raise AssertionError(f"{bad} was accepted")
    except capture_import.ApiError as error:
        assert error.code == 400, (bad, error)
assert capture_import.png_header(run / "depth/capture_bundle/depth/frame_00000000.png") == (64, 48, 16, 0)

# Decode cache: a re-run of the same capture and settings decodes nothing and gives byte-identical
# frames and the same capture_report; other picks reuse what overlaps; sizes never mix; bounded.
calls = []


def tagged_decode(movie, indices, out_dir, *, small, size=None):  # each JPEG ends with its own frame index
    calls.append((small, size, tuple(sorted(indices))))
    paths = fake_decode(movie, indices, out_dir, small=small, size=size)
    for index, path in zip(sorted(indices), paths):
        if not small:
            path.write_bytes(path.read_bytes() + f"#{movie.name}:{index}".encode())
    return paths


def tags_match(result):  # every file holds the frame its report row names
    files, report = result[1], result[2]
    return [data.split(b"#")[-1].decode() for data in files.values()] == [f"{f['segment']}:{f['index']}" for f in report["frames"]]


capture_import._decode, capture_import.DECODE_CACHE_MB = tagged_decode, 64
cache_dir = capture_import._dir("local", cid) / "decode-cache"
timed_opts = {"frame_pick": "time", "fit_fps": 4, "gaussian_render_max_side": 128}
first = capture_import.spatial_inputs("local", cid, timed_opts)
assert calls and first[2]["decode_cache"]["hits"] == 0 and first[2]["decode_cache"]["misses"] > 0 and tags_match(first)
assert [p.name[16:] for p in cache_dir.glob("*-scores*")] == ["-scores-480.json"]  # keyed by score size: old scores are not reused
calls.clear()
again = capture_import.spatial_inputs("local", cid, timed_opts)
assert calls == [] and again[2]["decode_cache"]["misses"] == 0, calls  # no ffmpeg at all
assert again[1] == first[1]  # byte-identical frames, same names
same = lambda report: {**report, "decode_cache": None, "frame_pick": {**report["frame_pick"], "score_s": None}}
assert same(again[2]) == same(first[2]) and same(again[0]["capture_report"]) == same(first[0]["capture_report"])
assert {k: v for k, v in again[0].items() if k != "capture_report"} == {k: v for k, v in first[0].items() if k != "capture_report"}
calls.clear()
posed = capture_import.spatial_inputs("local", cid, {"fit_frames": 10, "gaussian_render_max_side": 128})
assert tags_match(posed) and posed[2]["decode_cache"]["hits"] > 0  # scores (and overlapping frames) reused
assert all(set(indices) <= {f["index"] for f in posed[2]["frames"]} for small, _, indices in calls if not small)
calls.clear()
smaller = capture_import.spatial_inputs("local", cid, {**timed_opts, "gaussian_render_max_side": 64})
assert [small for small, _, _ in calls] == [False] and calls[0][1] == (48, 64) and tags_match(smaller)  # new size: frames only
assert all(capture_import.jpeg_size(data) == (48, 64) for data in smaller[1].values())
assert all(capture_import.jpeg_size(data) == (96, 128) for data in first[1].values())
movie = run / "video" / "capture_bundle" / f"{SEG}.mov"
os.utime(movie, ns=(movie.stat().st_atime_ns, movie.stat().st_mtime_ns + 10**9))  # a changed movie is a new key
calls.clear()
changed = capture_import.spatial_inputs("local", cid, timed_opts)
assert changed[2]["decode_cache"]["hits"] == 0 and tags_match(changed) and changed[1] == first[1]
capture_import.DECODE_CACHE_MB = 300 / 2**20  # room for a handful of tiny test frames: least recently used go
bounded = capture_import.spatial_inputs("local", cid, {**timed_opts, "gaussian_render_max_side": 96})
assert tags_match(bounded) and sum(p.stat().st_size for p in cache_dir.iterdir()) <= 300
assert not list(cache_dir.glob("*.tmp"))
capture_import.DECODE_CACHE_MB = 0
assert capture_import.spatial_inputs("local", cid, timed_opts)[2]["decode_cache"] is None
capture_import._decode = fake_decode
assert capture_import.jpeg_size(jpeg_header(96, 128)) == (96, 128)

# ---- 4. worker.py's numpy LiDAR helpers (read from the file; no torch needed) -----------------
if np is None:
    print("SKIP: numpy is not installed, so worker.py's LiDAR helpers were not run")
else:
    source = (HERE.parent / "spatial" / "service" / "worker.py").read_text(encoding="utf-8")
    wanted = {"usable_depth", "unproject", "lidar_points", "voxel_downsample", "flythrough", "smooth_window", "voxel_fuse", "clear_path",
              "rotation_to_y", "level_rotation", "matrix_quaternion", "rotate_gaussians",
              "free_space_votes", "transient", "transient_pixels", "dilate", "rotate_sh1",
              "depth_consensus", "moving_content", "resize_mask", "on_masked_surface", "add_boxes", "widen", "lidar_fog", "nearest_depth",
              "walk_path", "catmull_rom", "by_length", "gauss", "rate_limit", "nearest_on", "look_matrices", "spread",
              "steer_walk", "walk_json"}
    nodes = [node for node in ast.parse(source).body
             if (isinstance(node, ast.FunctionDef) and node.name in wanted)
             or (isinstance(node, ast.Assign) and any(getattr(target, "id", "").startswith(("LIDAR_", "TRANSIENT_", "PERSON_", "PATH_", "WALK_"))
                                                       for target in node.targets))]
    worker = {"np": np, "os": os, "math": math}
    future = ast.parse("from __future__ import annotations").body
    exec(compile(ast.Module(future + nodes, []), "worker.py", "exec"), worker)
    assert wanted <= set(worker), set(worker)

    # Depth honesty: low/medium confidence, past 5 m, invalid and depth-edge pixels are not measurements.
    depth_mm = np.full((12, 16), 2000, np.uint16)
    depth_mm[:, 8:] = 3000  # a step: the columns either side of it are flying-pixel territory
    depth_mm[0, 0] = 6000  # beyond SPATIAL_LIDAR_MAX_M
    depth_mm[11, 15] = 0  # invalid (the app writes 0)
    confidence = np.full((12, 16), 2, np.uint8)
    confidence[5, 3] = 1
    usable = worker["usable_depth"](depth_mm, confidence)
    assert usable[5, 3] == 0 and usable[0, 0] == 0 and usable[11, 15] == 0 and usable[10, 14] == 0  # hole border too
    assert (usable[:, 7] == 0).all() and (usable[:, 8] == 0).all(), usable
    assert usable[6, 2] == np.float32(2.0) and usable[6, 12] == np.float32(3.0)
    # Zeroed: 2 step columns, the far pixel and the invalid one (each with 3 neighbours), 1 low-confidence.
    assert np.count_nonzero(usable) == 12 * 16 - 24 - 4 - 4 - 1, np.count_nonzero(usable)

    # The full depth map of section 2's plane lands on that plane in ARKit world.
    plane = np.full((64, 48), 2.0, np.float32)  # the 64x48 sensor map turned upright: 48 wide, 64 tall
    world, index = worker["lidar_points"](plane, w2c_depth, k_depth)
    assert len(world) == plane.size and (index == np.arange(plane.size)).all()
    assert np.allclose((world - np.asarray(position)) @ -np.asarray(back), 2.0, atol=1e-5)  # 2 m ahead, everywhere
    assert np.allclose(world[29 * 48 + 24], unproject_pixel(k_depth, w2c_depth, 24, 29, 2.0), atol=1e-5)

    # Voxel downsampling: one point per cell, the first seen, capped at random.
    points = np.array([[0.01, 0.01, 0.01], [0.015, 0.012, 0.0], [0.5, 0, 0], [-0.01, 0, 0]], np.float32)
    kept, colors = worker["voxel_downsample"](points, np.arange(12, dtype=np.uint8).reshape(4, 3), 0.02, 10)
    assert len(kept) == 3 and (colors[0] == [0, 1, 2]).all(), kept
    assert len(worker["voxel_downsample"](points, np.zeros((4, 3), np.uint8), 0.001, 2)[0]) == 2

    # Voxel fusion: the weighted mean per cell, its weight, and its first point.
    fused, weight, first = worker["voxel_fuse"](points, 0.02, np.array([1.0, 3.0, 1.0, 1.0]))
    assert len(fused) == 3 and sorted(weight.tolist()) == [1.0, 1.0, 4.0], weight
    cell = int(np.argmax(weight))
    assert np.allclose(fused[cell], (points[0] + 3 * points[1]) / 4, atol=1e-6) and first[cell] == 0
    again, total, _ = worker["voxel_fuse"](fused, 10.0, weight)  # re-fusing fused cells keeps the weighting
    assert len(again) == 2 and total.sum() == 6  # the point at x = -0.01 sits in the cell below zero
    assert np.allclose((again * total[:, None]).sum(0), (points * [[1], [3], [1], [1]]).sum(0), atol=1e-6)

    # Flight clearance: a path 0.1 m from a wall is pushed out to 0.3 m; one far from it is left alone.
    wall = np.stack(np.meshgrid(np.linspace(-2, 2, 81), np.linspace(0, 2.5, 51), indexing="ij"), -1).reshape(-1, 2)
    wall = np.column_stack([wall[:, 0], wall[:, 1], np.zeros(len(wall))])  # the plane z = 0, 5 cm spacing

    def nearest(query):  # brute force; the worker uses a KD-tree
        distance = np.linalg.norm(query[:, None] - wall[None], axis=2)
        return distance.min(1), wall[distance.argmin(1)]

    route = np.column_stack([np.linspace(-1, 1, 21), np.full(21, 1.4), np.where(np.arange(21) < 10, 0.1, 1.0)])
    cleared, moved = worker["clear_path"](route, nearest, 0.3)
    assert moved == 10 and (nearest(cleared)[0] >= 0.3 - 1e-6).all(), nearest(cleared)[0]
    assert np.allclose(cleared[10:], route[10:]) and np.allclose(cleared[:10, :2], route[:10, :2], atol=1e-6)

    # The fly-through follows the walk, level, looking where the walker goes (not where the phone
    # pointed: here 20 deg to the side and 5 deg down), with proper rotations.
    path = np.stack([np.asarray(capture_import.opencv_w2c(arkit_pose([0.1 * i, 1.4, 0], 20, -5)[0])) for i in range(30)])
    cameras, moved = worker["flythrough"](path[:, :3, :4], 90)
    rot = cameras[:, :3, :3]
    assert moved == 0 and np.allclose(rot @ rot.transpose(0, 2, 1), np.eye(3), atol=1e-5)
    assert np.allclose(np.linalg.det(rot), 1, atol=1e-5)
    assert np.allclose(rot[:, 2], [1, 0, 0], atol=1e-6) and np.allclose(rot[:, 1], [0, -1, 0], atol=1e-6)  # +X, level
    centres = -np.einsum("nji,nj->ni", rot, cameras[:, :3, 3])
    assert np.allclose(centres[:, 1:], [1.4, 0], atol=1e-5) and np.all(np.diff(centres[:, 0]) >= -1e-6)
    # Standing still and turning: the smoothed view direction (made level) takes over.
    spin = np.stack([np.asarray(capture_import.opencv_w2c(arkit_pose([0, 1.4, 0], 30, -10)[0])) for _ in range(12)])
    cameras, _ = worker["flythrough"](spin[:, :3, :4], 20)
    forward = -np.array(arkit_pose([0, 1.4, 0], 30, 0)[1])[:, 2]  # ARKit looks down -Z
    assert np.allclose(cameras[:, 2, :3], forward, atol=1e-6), cameras[0, 2, :3]
    # Clearance applies to the flight: the same walk 0.15 m in front of the wall at z = 0.
    near_wall = np.stack([np.asarray(capture_import.opencv_w2c(arkit_pose([-1 + 0.07 * i, 1.4, 0.15], 0, 0)[0]))
                          for i in range(30)])
    cameras, moved = worker["flythrough"](near_wall[:, :3, :4], 40, nearest=nearest, clearance=0.3)
    centres = -np.einsum("nji,nj->ni", cameras[:, :3, :3], cameras[:, :3, 3])
    assert moved == 40 and (nearest(centres)[0] >= 0.3 - 1e-6).all()
    # A long smoothing window must not cut a corner: an L-shaped walk stays within PATH_MAX_OFFSET_M.
    walk = np.concatenate([np.stack([np.linspace(0, 10, 300), np.zeros(300), np.zeros(300)], 1),
                           np.stack([np.full(300, 10.0), np.zeros(300), np.linspace(0, 10, 300)], 1)])
    corner = np.tile(np.eye(4), (600, 1, 1))[:, :3, :4].copy()
    corner[:, :3, 3] = -walk
    cameras, _ = worker["flythrough"](corner, 450, window=21)
    centres = -np.einsum("nji,nj->ni", cameras[:, :3, :3], cameras[:, :3, 3])
    gap = np.min(np.linalg.norm(centres[:, None] - walk[None], axis=2), axis=1).max()
    assert gap <= worker["PATH_MAX_OFFSET_M"] + 1e-3, gap
    assert worker["smooth_window"](88) == 21 and worker["smooth_window"](540) == 45 and worker["smooth_window"](300) == 25
    jitter = walk + np.random.default_rng(3).normal(scale=0.02, size=walk.shape)  # 2 cm hand shake
    corner[:, :3, 3] = -jitter
    cameras, _ = worker["flythrough"](corner, 600, window=0)
    centres = -np.einsum("nji,nj->ni", cameras[:, :3, :3], cameras[:, :3, 3])
    shake = np.linalg.norm(np.diff(centres, 2, axis=0), axis=1)
    assert np.median(shake) < 0.002, np.median(shake)  # second difference: smooth, no frame-to-frame shake

    # cinematic_mode "walk": a synthetic walk along the capture at walking pace, view turning at most
    # WALK_MAX_YAW_DEG_S, never further than WALK_MAX_OFFSET_M from the real walk, at eye height.
    rng = np.random.default_rng(7)

    def capture(track, look_jitter_deg):  # world-to-camera rows along `track`, the phone looking around wildly
        heading = np.arctan2(np.gradient(track[:, 2]), np.gradient(track[:, 0]))
        swing = np.radians(rng.normal(scale=look_jitter_deg, size=len(track)))
        rows = [worker["look_matrices"](centre[None], np.array([yaw]), math.radians(rng.normal(-10, 8)))[0][:3, :4]
                for centre, yaw in zip(track, heading + swing)]
        return np.array(rows)

    floor, ceiling, fps = 0.0, 2.6, 30
    ell = np.concatenate([np.stack([np.linspace(0, 12, 400), np.zeros(400), np.zeros(400)], 1),
                          np.stack([np.full(400, 12.0), np.zeros(400), np.linspace(0, 10, 400)], 1)])
    zig = np.stack([np.linspace(0, 16, 900), np.zeros(900), 1.5 * np.abs(((np.linspace(0, 16, 900) / 2) % 2) - 1)], 1)
    for name, track in (("L", ell), ("zig-zag", zig)):
        track = track + [0, 1.45, 0] + rng.normal(scale=[0.03, 0.05, 0.03], size=track.shape)  # hand shake, bobbing
        walk = worker["walk_path"](capture(track, 35), fps=fps)
        position, yaw, stats = walk["position"], walk["yaw"], walk["stats"]
        rate = np.degrees(np.abs(np.diff(yaw))) * fps
        assert rate.max() <= worker["WALK_MAX_YAW_DEG_S"] + 1e-6, (name, rate.max())
        assert np.abs(np.diff(yaw, 2)).max() * fps * fps < math.radians(120), name  # no snap into or out of a turn
        pace = np.linalg.norm(np.diff(position[:, [0, 2]], axis=0), axis=1) * fps
        cruising = pace[(np.arange(len(pace)) > 3 * fps) & (np.arange(len(pace)) < len(pace) - 3 * fps)]
        # Constant cruise; slower only through corners (the zig-zag turns every 2 m, so it slows often).
        steady = cruising[cruising > 0.97 * worker["WALK_SPEED_M_S"]]
        assert pace.max() < worker["WALK_SPEED_M_S"] + 0.02 and steady.std() < 0.02, (name, pace.max(), steady.std())
        assert len(steady) > (0.6 if name == "L" else 0.1) * len(cruising) and np.median(cruising) > 0.6, (name, len(steady) / len(cruising))
        assert cruising.min() > 0.1, (name, cruising.min())  # slows into a sharp corner, never stops mid-walk
        assert np.abs(np.diff(pace)).max() * fps <= worker["WALK_ACCEL_M_S2"] + 0.15, (name, np.abs(np.diff(pace)).max() * fps)  # no jolts (+ frame-chord noise)
        assert pace[0] < 0.1 and pace[-1] < 0.1 and (np.diff(pace[:fps]) >= -1e-3).all(), (name, pace[:3], pace[-3:])  # eased
        gap = worker["nearest_on"](position[:, [0, 2]], track[:, [0, 2]])[1]
        assert gap.max() <= worker["WALK_MAX_OFFSET_M"] + 0.03, (name, gap.max())  # (+ the 5 cm polyline between cameras)
        assert floor + 1.0 < position[:, 1].min() and position[:, 1].max() < ceiling - 0.8, name
        assert position[:, 1].std() < 0.03, (name, position[:, 1].std())  # eye height, not the phone's bobbing
        assert abs(stats["duration_s"] - (len(yaw) - 1) / fps) < 0.1 and worker["WALK_MIN_S"] <= stats["duration_s"] <= worker["WALK_MAX_S"]
        rot = worker["look_matrices"](position, yaw, walk["pitch"])[:, :3, :3]
        assert np.allclose(rot @ rot.transpose(0, 2, 1), np.eye(3), atol=1e-9) and np.allclose(np.linalg.det(rot), 1)
        assert np.abs(rot[:, 0, 1]).max() < 1e-9  # no roll: the camera's x axis stays level
        assert np.allclose(rot[:, 2, 1], math.sin(walk["pitch"]))  # constant pitch
    # The L: 22 m (a little less: the corner is rounded) at 1.1 m/s plus easing and the corner; looks down the first leg at the start, the second at the end.
    walk = worker["walk_path"](capture(ell + [0, 1.45, 0], 0), fps=fps)
    assert 20.5 < walk["stats"]["path_length_m"] < 22.2 and 20 < walk["stats"]["duration_s"] < 30, walk["stats"]
    assert abs(math.degrees(walk["yaw"][-1]) - 90) < 2 and abs(math.degrees(walk["yaw"][0])) < 2
    assert worker["walk_path"](capture(np.tile([0, 1.4, 0], (50, 1)) + rng.normal(scale=0.02, size=(50, 3)), 30)) is None  # stood still
    # Long walks speed up to fit WALK_MAX_S; short ones slow down to last WALK_MIN_S.
    long = worker["walk_path"](capture(np.stack([np.linspace(0, 400, 4000), np.full(4000, 1.4), np.zeros(4000)], 1), 0))
    short = worker["walk_path"](capture(np.stack([np.linspace(0, 6, 60), np.full(60, 1.4), np.zeros(60)], 1), 0))
    assert abs(long["stats"]["duration_s"] - worker["WALK_MAX_S"]) < 1 and abs(short["stats"]["duration_s"] - worker["WALK_MIN_S"]) < 1

    # Coverage steering: where the walk's view shows unfitted space (fake coverage: only views within 30
    # deg of the capture's look are fitted), it turns toward the capture's view, then zooms, rate-limited.
    walk = worker["walk_path"](capture(ell + [0, 1.45, 0], 0), fps=fps)
    walk["assist_yaw"] = walk["yaw"] + np.where(np.arange(len(walk["yaw"])) < 300, 0.0, math.radians(60))
    first = walk["yaw"].copy()

    def coverage(mats, zoom):
        forward = mats[:, 2, :3]
        seen = np.arctan2(forward[:, 2], forward[:, 0])
        index = [int(np.argmin(np.linalg.norm(walk["position"] - -m[:3, :3].T @ m[:3, 3], axis=1))) for m in mats]
        off = np.abs(np.angle(np.exp(1j * (seen - walk["assist_yaw"][index]))))
        return np.where(off < math.radians(30), 1.0, 0.5) + 0.04 * (np.asarray(zoom) - 1)

    stats = worker["steer_walk"](walk, coverage, 0.9, 1.5)
    turned = np.angle(np.exp(1j * (walk["yaw"] - first)))
    assert np.abs(turned[:200]).max() < 1e-6 and stats["pulled_frames"] > 0, stats  # untouched where coverage was fine
    assert np.degrees(np.abs(turned[400:-60])).min() > 40, np.degrees(turned[400:-60]).min()
    rate = np.degrees(np.abs(np.diff(walk["yaw"]))) * fps
    assert rate.max() <= worker["WALK_MAX_YAW_DEG_S"] + 1e-6 and walk["stats"]["yaw_rate_max_deg_s"] == round(float(rate.max()), 2)
    assert stats["coverage_p10_after"] >= stats["coverage_p10_before"]

    # walk_path.json: three.js cameras (looking down -Z) that look where the planned OpenCV cameras look.
    saved = worker["walk_json"](walk, 65.0, 1512 / 840)
    json.dumps(saved)
    assert saved["schema"] == "augur.walk_path.v1" and saved["fps"] == 10 and len(saved["t"]) == len(saved["position"]) == len(saved["quaternion"])
    assert abs(saved["t"][-1] - (len(walk["yaw"]) - 1) / fps) < 1e-3 and saved["duration_s"] == walk["stats"]["duration_s"]
    for when, (qx, qy, qz, qw), place in zip(saved["t"][::25], saved["quaternion"][::25], saved["position"][::25]):
        frame = int(round(when * fps))
        forward = -np.array([2 * (qx * qz + qw * qy), 2 * (qy * qz - qw * qx), 1 - 2 * (qx * qx + qy * qy)])  # R @ -Z
        planned = worker["look_matrices"](walk["position"][frame:frame + 1], walk["yaw"][frame:frame + 1], walk["pitch"])[0]
        assert np.allclose(forward, planned[2, :3], atol=1e-3) and np.allclose(place, walk["position"][frame], atol=1e-3)

    # Levelling (photo uploads without ARKit gravity): tilt a level room by a known rotation and
    # recover up within 1 degree, from the floor plane and from the cameras alone.
    def turn(axis, degrees):
        axis = np.asarray(axis, float) / np.linalg.norm(axis)
        k = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
        a = math.radians(degrees)
        return np.eye(3) + math.sin(a) * k + (1 - math.cos(a)) * k @ k

    def angle(a, b):
        return math.degrees(math.acos(max(-1.0, min(1.0, float(a @ b / np.linalg.norm(a) / np.linalg.norm(b))))))

    gen = np.random.default_rng(3)
    floor = np.column_stack([gen.uniform(-4, 4, 6000), gen.normal(0, 0.003, 6000), gen.uniform(-4, 4, 6000)])
    walls = np.column_stack([gen.choice([-4.0, 4.0], 4000), gen.uniform(0, 2.6, 4000), gen.uniform(-4, 4, 4000)])
    ceiling = np.column_stack([gen.uniform(-4, 4, 3000), np.full(3000, 2.6), gen.uniform(-4, 4, 3000)])
    room = np.concatenate([floor, walls, ceiling])
    # Handheld photos at 1.5 m, pitched 3-12 deg down (so the camera mean alone is biased), yawed anywhere.
    cams = []
    for yaw in np.linspace(0, 330, 12):
        c2w = np.eye(4)
        c2w[:3, :3] = turn([0, 1, 0], yaw) @ turn([1, 0, 0], -gen.uniform(3, 12)) @ np.diag([1.0, -1.0, -1.0])  # OpenCV axes
        c2w[:3, 3] = [gen.uniform(-1, 1), 1.5, gen.uniform(-1, 1)]
        cams.append(np.linalg.inv(c2w))
    cams = np.stack(cams)
    tilt = turn([0.3, 0.2, 1.0], 23.0)  # the unknown DA3 world: the room seen from a tilted first photo
    tilted_cams = cams.copy()
    tilted_cams[:, :3, :3] = cams[:, :3, :3] @ tilt.T
    level, source = worker["level_rotation"](tilted_cams[:, :3, :4], room @ tilt.T)
    assert source == "floor_plane" and angle(level @ tilt @ [0, 1, 0], np.array([0, 1, 0])) < 1.0, (source, level @ tilt)
    camera_only, source = worker["level_rotation"](tilted_cams[:, :3, :4])
    assert source == "camera_roll" and angle(camera_only @ tilt @ [0, 1, 0], np.array([0, 1, 0])) < 1.0, source
    # A dominant plane above the cameras is a ceiling: never taken for the floor.
    _, source = worker["level_rotation"](tilted_cams[:, :3, :4], np.concatenate([ceiling, ceiling, walls[:500]]) @ tilt.T)
    assert source == "camera_roll", source
    # Head-worn glasses at a counter (Mentra job 02f7a088): pitched 20-80 deg down, rolled a few
    # degrees, yawed over 150 deg. The camera mean is ~50 deg off there; zero roll must land within 3.
    head = []
    for yaw in gen.uniform(-75, 75, 24):
        c2w = np.eye(4)
        c2w[:3, :3] = (turn([0, 1, 0], yaw) @ turn([1, 0, 0], -gen.uniform(20, 80)) @ turn([0, 0, 1], gen.normal(0, 4))
                       @ np.diag([1.0, -1.0, -1.0]))
        head.append(np.linalg.inv(c2w))
    head = np.stack(head)
    head[:, :3, :3] = head[:, :3, :3] @ tilt.T
    roll_up, source = worker["level_rotation"](head[:, :3, :4])
    assert source == "camera_roll" and angle(roll_up @ tilt @ [0, 1, 0], np.array([0, 1, 0])) < 3.0, source
    mean_up = -head[:, 1, :3].mean(axis=0)
    assert angle(worker["rotation_to_y"](mean_up) @ tilt @ [0, 1, 0], np.array([0, 1, 0])) > 30  # what camera_mean gave
    # One viewing direction (a sweep without turning): zero roll is ill-posed, so the camera mean stays.
    same_way = []
    for _ in range(10):
        c2w = np.eye(4)
        c2w[:3, :3] = turn([0, 1, 0], gen.normal(0, 2)) @ turn([1, 0, 0], -10) @ np.diag([1.0, -1.0, -1.0])
        same_way.append(np.linalg.inv(c2w))
    assert worker["level_rotation"](np.stack(same_way)[:, :3, :4])[1] == "camera_mean"
    # Portrait photos never EXIF-turned (6 of 24 frames rolled 90 deg): not trusted as zero roll.
    rolled_mix = head.copy()
    rolled_mix[:6, :3, :3] = turn([0, 0, 1], 90) @ rolled_mix[:6, :3, :3]
    assert worker["level_rotation"](rolled_mix[:, :3, :4])[1] == "camera_mean"

    # Transient filter (photo/glasses worlds): six views of a wall 3 m away, sliding sideways; in
    # view 0 a hand sits 0.5 m from the lens. The other views saw the wall through the hand's
    # place, so exactly the hand's pixels go; the wall (and the occluded wall behind the hand) stays.
    size, focal = (48, 64), 40.0
    k = np.array([[focal, 0, 31.5], [0, focal, 23.5], [0, 0, 1]])
    views = [np.hstack([np.eye(3), [[-0.1 * i], [0.0], [0.0]]]) for i in range(6)]  # camera i at x = 0.1 i
    walls_seen = [np.full(size, 3.0) for _ in views]
    hand = np.zeros(size, bool)
    hand[18:30, 26:38] = True
    walls_seen[0] = np.where(hand, 0.5, 3.0)
    trusted_depth = np.ones((6, *size), bool)
    moved_px = worker["transient_pixels"](np.stack(walls_seen), views, [k] * 6, trusted_depth)
    assert (moved_px[0] == hand).all() and not moved_px[1:].any(), (moved_px[0].sum(), moved_px[1:].sum())
    votes = worker["free_space_votes"](np.array([[0.0, 0.0, 3.0], [0.0, 0.0, 0.5]]), np.stack(walls_seen)[1:],
                                       views[1:], [k] * 5, trusted_depth[1:])
    assert list(worker["transient"](*votes)) == [False, True], votes
    assert worker["dilate"](hand).sum() == hand.sum() + 2 * (12 + 12)  # one pixel on each side

    # DA3 reads each view with its own scale error. A static wall whose views read 4% long or short
    # (the size seen on real Mentra data) must not be flagged; the hand still must be.
    drifted = np.stack(walls_seen) * np.array([1.04, 0.96, 1.04, 0.96, 1.04, 0.96])[:, None, None]
    flagged, _, report = worker["moving_content"](drifted, views, [k] * 6, trusted_depth)
    assert not flagged[1:].any() and (flagged[0] == hand).all(), (flagged[1:].sum(), (flagged[0] ^ hand).sum(), report)
    assert report["tolerance"] >= 0.06 and report["views_skipped"] == []
    static_only = np.stack([np.full(size, 3.0) for _ in views]) * np.array([1.04, 0.96, 1.04, 0.96, 1.04, 0.96])[:, None, None]
    assert not worker["moving_content"](static_only, views, [k] * 6, trusted_depth)[0].any()
    # Without the consensus scale the old fixed tolerance flags the static wall (what the review found).
    assert worker["transient_pixels"](static_only, views, [k] * 6, trusted_depth).any()

    # NPU person masks: a point is dropped only where it is the visible surface of a masked pixel.
    mask_a = np.zeros(size, bool)
    mask_a[18:30, 26:38] = True  # a person in view 0, in front of the wall
    centre = np.array([0.0, 0.0, 3.0])  # wall point at view 0's image centre (pixel 31.5, 23.5 -> 32, 24)
    hits = worker["on_masked_surface"](np.array([centre, [1.5, 0.0, 3.0], [0.0, 0.0, 1.5]]), np.stack(walls_seen)[1:2] * 0 + 3.0,
                                       views[:1], [k], [mask_a])
    assert list(hits) == [True, False, False], hits  # masked wall surface; unmasked wall; masked pixel but off the surface
    assert worker["resize_mask"](mask_a, (24, 32)).sum() == mask_a.sum() // 4
    boxed = worker["add_boxes"](np.zeros((10, 20), bool), [[0.5, 0.5, 0.25, 0.5]])  # x 10..15, y 5..10
    assert boxed.sum() == 5 * 5 and boxed[5:, 10:15].all()
    grown = worker["widen"](mask_a, 2 / 64)  # 2 pixels at 64 wide
    assert grown[16, 30] and grown[31, 30] and grown[24, 24] and grown[24, 39] and not grown[15, 30] and not grown[16, 24]

    # LiDAR fog carve: eight views sliding sideways see a wall 3 m away and a 0.6 m box 2 m away
    # (both measured by the LiDAR). Fog Gaussians float at 1-1.6 m, in front of the wall and of the
    # box; a patch of the wall has no LiDAR (a hole), and fog in front of only that patch has no
    # evidence. The fog seen through goes; box, wall and the unprovable fog stay.
    fsize, ffocal = (48, 64), 40.0
    fk = np.array([[ffocal, 0, 31.5], [0, ffocal, 23.5], [0, 0, 1]])
    fviews = [np.hstack([np.eye(3), [[-0.08 * i], [0.0], [0.0]]]) for i in range(8)]  # camera i at x = 0.08 i
    fv, fu = np.mgrid[0:fsize[0], 0:fsize[1]]
    fdepths = []
    for i in range(8):
        x_at_box, y_at_box = 0.08 * i + 2.0 * (fu - 31.5) / ffocal, 2.0 * (fv - 23.5) / ffocal
        on_box = (np.abs(x_at_box) <= 0.3) & (np.abs(y_at_box) <= 0.3)
        x_at_wall = 0.08 * i + 3.0 * (fu - 31.5) / ffocal
        hole = (x_at_wall > 0.85) & (x_at_wall < 1.8)  # dark, shiny or out of range: no LiDAR there
        fdepths.append(np.where(on_box, 2.0, np.where(hole, 0.0, 3.0)))
    fgen = np.random.default_rng(7)
    box = np.column_stack([fgen.uniform(-0.28, 0.28, 300), fgen.uniform(-0.28, 0.28, 300), np.full(300, 2.0)])
    wall = np.column_stack([fgen.uniform(-1.0, 1.0, 300), fgen.uniform(-0.8, 0.8, 300), np.full(300, 3.0)])
    fog_pts = np.column_stack([fgen.uniform(-0.4, 0.6, 300), fgen.uniform(-0.3, 0.3, 300), fgen.uniform(1.0, 1.6, 300)])
    blind_fog = np.column_stack([np.full(20, 0.75), fgen.uniform(-0.2, 0.2, 20), np.full(20, 1.5)])  # ray to the hole
    fmeans = np.vstack([box, wall, fog_pts, blind_fog])
    fog_mask, seen_through = worker["lidar_fog"](fmeans, fdepths, fviews, [fk] * 8, tol=0.1, min_views=3)
    assert not fog_mask[:600].any(), (fog_mask[:300].sum(), fog_mask[300:600].sum())  # real surfaces stay
    in_view = np.zeros(300, bool)  # fog in at least 3 views' frustum (else nothing could prove it)
    for view in fviews:
        cam = fog_pts + view[:, 3]
        px, py = ffocal * cam[:, 0] / cam[:, 2] + 31.5, ffocal * cam[:, 1] / cam[:, 2] + 23.5
        in_view = in_view + ((px >= 0) & (px < 63.5) & (py >= 0) & (py < 47.5)).astype(int)
    assert fog_mask[600:900][in_view >= 3].mean() > 0.95, fog_mask[600:900][in_view >= 3].mean()
    assert not fog_mask[900:].any(), fog_mask[900:].sum()  # no LiDAR behind it: no evidence, kept
    assert len(seen_through) == 8 and sum(seen_through) >= 3 * fog_mask.sum()
    # Strict settings remove less, never more.
    assert not (worker["lidar_fog"](fmeans, fdepths, fviews, [fk] * 8, tol=0.3, min_views=6)[0] & ~fog_mask).any()

    # Levelling a fitted splat turns its degree-1 view-dependent colour with the world: the colour
    # seen along direction d before equals the colour seen along R d after (3DGS SH convention).
    def sh1(rest, direction):  # (3 colours) = sum_k c_k b_k(d), b = (-y, z, -x)
        x, y, z = direction
        return rest.reshape(3, 3) @ np.array([-y, z, -x])
    rest = gen.normal(size=(1, 9))
    spin = turn([0.3, -0.8, 0.5], 67.0)
    for direction in gen.normal(size=(5, 3)):
        direction /= np.linalg.norm(direction)
        assert np.allclose(sh1(worker["rotate_sh1"](rest, spin)[0], spin @ direction), sh1(rest[0], direction))
    assert np.allclose(worker["rotation_to_y"](np.array([0, -1.0, 0])) @ [0, -1, 0], [0, 1, 0])
    # Gaussians turn with the world: rotation matrices compose, scales stay in the Gaussian's frame.
    quat = np.array([[0.9, 0.1, -0.3, 0.2]]) / np.linalg.norm([0.9, 0.1, -0.3, 0.2])

    def quat_matrix(q):
        w, x, y, z = q
        return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
                         [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
                         [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])

    assert np.allclose(quat_matrix(worker["matrix_quaternion"](tilt)), tilt, atol=1e-9)
    means, quats = worker["rotate_gaussians"](np.array([[1.0, 2.0, 3.0]]), quat, level)
    assert np.allclose(means[0], level @ [1, 2, 3]) and np.allclose(quat_matrix(quats[0]), level @ quat_matrix(quat[0]), atol=1e-9)
    # Levelled cameras still see the levelled points where they saw the tilted ones.
    point = room[123] @ tilt.T
    w2c, w2c_level = tilted_cams[0], tilted_cams[0].copy()
    w2c_level[:3, :3] = w2c[:3, :3] @ level.T
    assert np.allclose(w2c_level[:3, :3] @ (level @ point) + w2c_level[:3, 3], w2c[:3, :3] @ point + w2c[:3, 3])

# ---- 5. gaussian_refiner.py's pure maths (read from the file; needs torch, runs on the CPU) ------
try:
    import torch
except ImportError:
    torch = None
if torch is None:
    print("SKIP: torch is not installed, so the SE(3) delta and colour transform maths were not run "
          "(run this file with /mnt/models/venv/bin/python in the container)")
else:
    source = (HERE.parent / "spatial" / "service" / "gaussian_refiner.py").read_text(encoding="utf-8")
    wanted = {"se3_exp", "apply_affine", "fit_affine"}
    nodes = [node for node in ast.parse(source).body if isinstance(node, ast.FunctionDef) and node.name in wanted]
    refiner = {"torch": torch}
    exec(compile(ast.Module(ast.parse("from __future__ import annotations").body + nodes, []), "gaussian_refiner.py", "exec"), refiner)
    se3_exp, apply_affine, fit_affine = refiner["se3_exp"], refiner["apply_affine"], refiner["fit_affine"]
    double = torch.float64

    # SE(3) delta: zero is the identity, and its gradient there is finite (the fit starts at zero).
    delta = torch.zeros(6, dtype=double, requires_grad=True)
    nudge = se3_exp(delta)
    assert torch.equal(nudge, torch.eye(4, dtype=double))
    (nudge[:3] @ torch.tensor([0.3, -0.2, 2.0, 1.0], dtype=double)).sum().backward()
    assert torch.isfinite(delta.grad).all() and delta.grad.abs().sum() > 0, delta.grad
    # A pure turn about the optical axis (OpenCV +Z) and a pure shift.
    a = 0.3
    turn = se3_exp(torch.tensor([0, 0, a, 0, 0, 0], dtype=double))
    expected = torch.tensor([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]], dtype=double)
    assert torch.allclose(turn[:3, :3], expected, atol=1e-12) and torch.allclose(turn[:3, 3], torch.zeros(3, dtype=double))
    shift = se3_exp(torch.tensor([0, 0, 0, 0.01, -0.02, 0.03], dtype=double))
    assert torch.allclose(shift[:3, :3], torch.eye(3, dtype=double)) and torch.allclose(shift[:3, 3], torch.tensor([0.01, -0.02, 0.03], dtype=double))
    # Any delta is a proper rigid motion, and nudging a world-to-camera matrix moves the camera
    # in its own frame: a camera-frame shift t moves its world centre by -R^T t.
    xi = torch.tensor([0.02, -0.05, 0.01, 0.04, 0.01, -0.03], dtype=double)
    motion = se3_exp(xi)
    assert torch.allclose(motion[:3, :3] @ motion[:3, :3].T, torch.eye(3, dtype=double), atol=1e-12)
    assert abs(float(torch.linalg.det(motion[:3, :3])) - 1) < 1e-9, float(torch.linalg.det(motion[:3, :3]))
    assert torch.allclose(motion[3], torch.tensor([0, 0, 0, 1.0], dtype=double), atol=1e-12), motion[3]
    assert torch.allclose(se3_exp(-xi) @ motion, torch.eye(4, dtype=double), atol=1e-12)  # exp(-xi) undoes exp(xi)
    w2c = torch.as_tensor(W2C, dtype=double)  # section 1's camera, 4x4
    moved = shift @ w2c
    centre = lambda m: -m[:3, :3].T @ m[:3, 3]
    assert torch.allclose(centre(moved) - centre(w2c), -w2c[:3, :3].T @ shift[:3, 3], atol=1e-12)
    batch = se3_exp(torch.stack([xi, torch.zeros(6, dtype=double)]))
    assert batch.shape == (2, 4, 4) and torch.allclose(batch[0], motion) and torch.equal(batch[1], torch.eye(4, dtype=double))

    # Colour transform: zeros change nothing; a known exposure/white-balance change is recovered
    # exactly by the evaluation's least-squares fit, which then scores like a perfect render.
    generator = torch.Generator().manual_seed(0)
    render = torch.rand(40, 30, 3, generator=generator, dtype=double)
    assert torch.equal(apply_affine(render, torch.zeros(3, 4, dtype=double)), render)
    known = torch.tensor([[0.2, 0.05, 0, 0.03], [0, -0.1, 0.02, -0.01], [0.01, 0, 0.15, 0.02]], dtype=double)
    photo = apply_affine(render, known)
    assert torch.allclose(photo[3, 4], (torch.eye(3, dtype=double) + known[:, :3]) @ render[3, 4] + known[:, 3])
    fitted = fit_affine(render, photo)
    assert torch.allclose(fitted, known, atol=1e-4), fitted
    assert torch.allclose(apply_affine(render, fitted), photo, atol=1e-4)
    assert torch.allclose(fit_affine(render, render), torch.zeros(3, 4, dtype=double), atol=1e-4)
    flat = fit_affine(torch.full((10, 10, 3), 0.5, dtype=double), torch.full((10, 10, 3), 0.7, dtype=double))
    assert torch.isfinite(flat).all() and torch.allclose(apply_affine(torch.full((1, 3), 0.5, dtype=double), flat), torch.full((1, 3), 0.7, dtype=double), atol=1e-3)

    # ---- fit-side options (exposure model, LiDAR normals, flatten, MCMC detail budget) ----------
    import torch.nn.functional as F

    wanted = {"_hat", "exposure_gains", "depth_normals", "detail_weights"}
    nodes = [node for node in ast.parse(source).body if isinstance(node, ast.FunctionDef) and node.name in wanted]
    extra = {"torch": torch, "np": np, "F": F}
    exec(compile(ast.Module(ast.parse("from __future__ import annotations").body + nodes, []), "gaussian_refiner.py", "exec"), extra)
    assert wanted <= set(extra), wanted - set(extra)
    hat, exposure_gains, depth_normals, detail_weights = (extra[name] for name in ("_hat", "exposure_gains", "depth_normals", "detail_weights"))

    # Exposure: knots reproduce exactly, interpolate linearly, hold their value past the ends.
    model = {"knot_times": [0.0, 1.0, 3.0], "log_gains": [[0.0, 0.0, 0.0], [0.2, -0.1, 0.4], [-0.2, 0.1, 0.0]]}
    got = np.log(exposure_gains(model, [0.0, 1.0, 3.0, 0.5, 2.0, -5.0, 9.0]))
    want = np.array([[0, 0, 0], [0.2, -0.1, 0.4], [-0.2, 0.1, 0], [0.1, -0.05, 0.2], [0.0, 0.0, 0.2], [0, 0, 0], [-0.2, 0.1, 0]])
    assert np.allclose(got, want, atol=1e-12), got
    j, a = hat([0.0, 1.0, 3.0], [1.0])
    assert j[0] == 1 and a[0] == 0.0  # a frame on a knot uses that knot alone (its neighbour gets no gradient)
    # Held-out frames corrected from training frames only: a capture whose auto-exposure / white balance
    # drifts smoothly (10 s, 3 frames a second), every 6th frame held out. Least squares of the knots to
    # the training frames' log gains (what the photometric loss converges to), one knot per 4 training
    # frames, then the median training frame pinned at gain 1 (the fit's gauge). The held-out gains,
    # predicted without them, land within 1.5% of the truth relative to that reference, where an
    # uncorrected render is off by up to ~35%.
    times = np.arange(30) / 3.0
    true = np.stack([0.3 * np.sin(times / 2.0), 0.15 * np.cos(times / 3.0), -0.2 * np.sin(times / 4.0 + 1)], axis=1)
    held = np.arange(2, 30, 6)
    train = np.setdiff1d(np.arange(30), held)
    knot_times = np.unique(np.quantile(times[train], np.linspace(0, 1, math.ceil(len(train) / 4) + 1)))
    j, a = hat(knot_times, times[train])
    basis = np.zeros((len(train), len(knot_times)))
    basis[np.arange(len(train)), j] += 1 - a
    basis[np.arange(len(train)), j + 1] += a
    knots = np.linalg.lstsq(basis, true[train], rcond=None)[0]
    knots -= np.median(basis @ knots, axis=0)
    model = {"knot_times": knot_times.tolist(), "log_gains": knots.tolist()}
    assert np.allclose(np.median(np.log(exposure_gains(model, times[train])), axis=0), 0, atol=1e-12)  # gauge
    reference = true - np.median(true[train], axis=0)
    error = np.abs(np.log(exposure_gains(model, times[held])) - reference[held]).max()
    assert error < 0.015 and np.abs(reference[held]).max() > 0.2, (error, np.abs(reference[held]).max())

    # LiDAR / rendered-depth normals: a tilted plane comes back as its own normal (facing the camera),
    # holes and depth edges are invalid, and the 1 - cos loss pulls a mis-tilted render toward it.
    K = torch.tensor([[60.0, 0, 32], [0, 60.0, 24], [0, 0, 1]], dtype=double)
    v, u = torch.meshgrid(torch.arange(48, dtype=double) + 0.5, torch.arange(64, dtype=double) + 0.5, indexing="ij")
    rays = torch.stack([(u - 32) / 60, (v - 24) / 60, torch.ones_like(u)], -1)

    def plane(normal, offset=-2.0):  # z-depth of n . P = offset
        normal = F.normalize(torch.as_tensor(normal, dtype=double), dim=0)
        return offset / (rays @ normal), normal

    depth, normal = plane([0.3, -0.2, -1.0])
    normals, valid = depth_normals(depth, K)
    assert valid[1:-1, 1:-1].all() and not valid[0].any() and not valid[:, -1].any()
    assert torch.allclose(normals[valid], normal.expand(int(valid.sum()), 3), atol=1e-6), normals[valid][:3]
    holed, edged = depth.clone(), depth.clone()
    holed[10, 10] = 0  # an unmeasured LiDAR pixel: it and its 4 neighbours have no normal
    edged[:, 40:] += 1.0  # a step in depth (an object in front of the wall): no normal across it
    assert not depth_normals(holed, K)[1][9:12, 10].any() and depth_normals(holed, K)[1][10, 13]
    assert not depth_normals(edged, K)[1][5:-5, 39:41].any() and depth_normals(edged, K)[1][5:-5, 20].all()
    rendered = plane([0.0, 0.0, -1.0])[0].clone().requires_grad_(True)  # a fronto-parallel render of the tilted wall
    loss = lambda d: (1 - (depth_normals(d, K)[0][valid] * normals[valid]).sum(-1)).mean()
    before = loss(rendered)
    before.backward()
    assert torch.isfinite(rendered.grad).all() and before > 0.01
    with torch.no_grad():
        assert loss(rendered - 1.0 * rendered.grad) < before  # a descent step turns it toward the LiDAR normal

    # Flatten: the term's gradient (on log scales) only touches each Gaussian's shortest axis, shrinking it.
    log_scales = torch.log(torch.tensor([[0.02, 0.01, 0.03], [0.005, 0.02, 0.02]], dtype=double)).requires_grad_(True)
    torch.exp(log_scales).amin(dim=1).mean().backward()
    assert torch.allclose(log_scales.grad[0], torch.tensor([0, 0.005, 0], dtype=double)) and log_scales.grad[0, 0] == log_scales.grad[0, 2] == 0 and log_scales.grad[1, 0] > 0 and (log_scales.grad[1, 1:] == 0).all()

    # Detail budget: sampling multiplier ~ mean screen-space gradient relative to the seen Gaussians',
    # 1 where never rendered, clamped to [0.1, 10]; power 0 leaves gsplat's opacity sampling alone.
    grad_sum = torch.tensor([4.0, 1.0, 0.0, 90.0, 0.003])
    count = torch.tensor([2.0, 1.0, 0.0, 3.0, 1.0])  # means 2, 1, unseen, 30, 0.003: seen mean 8.25075
    weights = detail_weights(grad_sum, count, 1.0)
    assert weights[2] == 1.0 and torch.allclose(weights[[0, 1, 3]], torch.tensor([2, 1, 30]) / 8.25075) and torch.isclose(weights[4], torch.tensor(0.1)), weights
    assert torch.allclose(detail_weights(grad_sum, count, 3.0), torch.tensor([0.1, 0.1, 1.0, 10.0, 0.1]))  # clamped both ways
    assert weights[0] > weights[1] and torch.equal(detail_weights(grad_sum, count, 0.0), torch.ones(5))
    assert torch.equal(detail_weights(torch.zeros(3), torch.zeros(3), 1.0), torch.ones(3))

    # worker.py: the four options default off, a request turns each on, and frames are timed in seconds.
    worker_source = (HERE.parent / "spatial" / "service" / "worker.py").read_text(encoding="utf-8")
    nodes = [node for node in ast.parse(worker_source).body if isinstance(node, ast.FunctionDef) and node.name in ("option", "fit_options", "view_times")]
    plumbing = {"os": os}
    exec(compile(ast.Module(nodes, []), "worker.py", "exec"), plumbing)
    knobs = ("exposure_knot_frames", "flatten_reg", "normal_reg", "detail_budget")
    saved = {name: os.environ.pop(name) for name in list(os.environ) if name.startswith("SPATIAL_")}
    try:
        assert [plumbing["fit_options"]({})[key] for key in knobs] == [0, 0.0, 0.0, 0.0]
        on = plumbing["fit_options"]({"exposure_knot_frames": "4", "flatten_reg": 0.5, "normal_reg": 0.1, "detail_budget": 1})
        assert [on[key] for key in knobs] == [4, 0.5, 0.1, 1.0] and isinstance(on["detail_budget"], float)
    finally:
        os.environ.update(saved)
    assert plumbing["view_times"]({"view_timestamps": [0.0, 0.4]}, 2) == [0.0, 0.4] and plumbing["view_times"]({}, 3) == [0.0, 1.0, 2.0]

# ---- 7. Capture options: rolling shutter rates, person boxes/seeds, DA3 far depth (CPU) ---------
if np is None:
    print("SKIP: numpy is not installed, so the capture-option helpers were not run")
else:
    import urllib.request
    from urllib.parse import urlparse

    source = (HERE.parent / "spatial" / "service" / "worker.py").read_text(encoding="utf-8")
    wanted = {"option", "capture_options", "rotation_vector", "pose_rates", "view_pose_rates", "person_boxes", "add_boxes",
              "seed_people", "on_masked_surface", "lidar_fog", "free_space_votes", "nearest_depth", "resize_mask",
              "resample_depth", "lidar_scale", "far_region", "unproject", "lidar_points"}
    nodes = [node for node in ast.parse(source).body
             if (isinstance(node, ast.FunctionDef) and node.name in wanted)
             or (isinstance(node, ast.Assign) and any(getattr(target, "id", "").startswith(("LIDAR_", "TRANSIENT_"))
                                                       for target in node.targets))]
    cap = {"np": np, "os": os, "math": math, "json": json, "Path": Path, "urllib": urllib, "urlparse": urlparse}
    exec(compile(ast.Module(ast.parse("from __future__ import annotations").body + nodes, []), "worker.py", "exec"), cap)
    assert wanted <= set(cap), wanted - set(cap)
    # Every option is off unless asked for: the old fit, byte for byte.
    defaults = cap["capture_options"]({})
    assert defaults["rolling_shutter_s"] == 0 and defaults["person_boxes"] and defaults["seed_people"] and defaults["da3_far"]  # masks and far depth on by default since 2026-11-09
    assert cap["capture_options"]({"rolling_shutter_s": "0.015", "da3_far": "yes"})["rolling_shutter_s"] == 0.015

    # Twist rates: a camera nudged by se3 exp(rate * dt) gives rate back (rotation exactly, translation to first order).
    def twist(xi):  # numpy se3_exp for small motions: Rodrigues + V t
        w, t = np.asarray(xi[:3], float), np.asarray(xi[3:], float)
        a = np.linalg.norm(w)
        k = np.array([[0, -w[2], w[1]], [w[2], 0, -w[0]], [-w[1], w[0], 0]])
        r = np.eye(3) + (np.sin(a) / a if a else 1) * k + ((1 - np.cos(a)) / a**2 if a else 0.5) * k @ k
        v = np.eye(3) + ((1 - np.cos(a)) / a**2 if a else 0.5) * k + ((a - np.sin(a)) / a**3 if a else 1 / 6) * k @ k
        m = np.eye(4)
        m[:3, :3], m[:3, 3] = r, v @ t
        return m
    rate = np.array([0.4, -1.1, 0.3, 0.5, 0.1, -0.9])  # 70 deg/s turn while walking 1 m/s
    before = np.asarray(W2C, float)
    after = twist(rate * 0.033) @ before
    got = cap["pose_rates"](before[None, :3], after[None, :3], 0.033)[0]
    assert np.allclose(got[:3], rate[:3], atol=1e-9) and np.allclose(got[3:], rate[3:], atol=0.02), got
    assert np.allclose(cap["rotation_vector"](twist([0, 0, 2.5, 0, 0, 0])[:3, :3]), [0, 0, 2.5], atol=1e-9)
    # The importer sends each picked frame's ARKit neighbours; the walk along +X at 0.6 m/s comes back
    # (camera-frame rate, world centre speed = |rate|), and frame 24's 1 m tracking snap is zeroed.
    walk, _, walk_report = capture_import.spatial_inputs("local", cid, {"fit_frames": 10, "gaussian_render_max_side": 128})
    neighbours = walk["view_pose_neighbours"]
    walk_ids = [frame["frame_id"] for frame in walk_report["frames"]]
    assert len(neighbours) == len(walk_ids) and all(n is None or abs(n[2] - 2 / 30) < 1e-6 for n in neighbours), neighbours
    assert [n is None for n in neighbours] == [i == 56 for i in walk_ids], walk_ids  # frame 56 follows a 0.2 s stall
    rates, src = cap["view_pose_rates"](walk, list(range(len(walk_ids))))
    assert src == "arkit_neighbours"
    for frame_id, r in zip(walk_ids, rates):
        assert np.allclose(r, 0) if frame_id in (24, 56) else (abs(np.linalg.norm(r[3:]) - 0.6) < 1e-3 and np.allclose(r[:3], 0, atol=1e-6)), (frame_id, r)
    # Without them, neighbouring picked frames and view_timestamps (only when close enough in time).
    walk.pop("view_pose_neighbours")
    rates, src = cap["view_pose_rates"](walk, list(range(len(walk_ids))))
    assert src == "picked_frames" and np.allclose(rates[0], 0) and np.allclose(rates[-1], 0)  # no neighbour on one side
    inner = [n for n in range(1, len(walk_ids) - 1) if walk_ids[n - 1] >= 24 and 56 not in walk_ids[n - 1:n + 2]]
    assert inner and all(abs(np.linalg.norm(rates[n, 3:]) - 0.6) < 1e-3 for n in inner), rates

    # Person boxes: a bystander the segmenter missed is boxed in from detections.json (>= min_conf only).
    npu_dir = TMP / "npu"
    npu_dir.mkdir()
    (npu_dir / "detections.json").write_text(json.dumps({"frames": [{"frame": "seg-000012-40x80", "frameWidth": 40, "frameHeight": 80,
        "detections": [{"className": "person", "confidence": 0.8, "x": 10, "y": 20, "width": 8, "height": 30},
                       {"className": "person", "confidence": 0.2, "x": 0, "y": 0, "width": 5, "height": 5},
                       {"className": "chair", "confidence": 0.9, "x": 30, "y": 60, "width": 9, "height": 9}]}]}))
    boxed_request = {"mask_urls": [(npu_dir / "seg-000012-40x80.mask.png").as_uri(), None, (npu_dir / "seg-000099-40x80.mask.png").as_uri()],
                     "capture_report": {"npu": {"detections_url": (npu_dir / "detections.json").as_uri()}}}
    empty = np.zeros((80, 40), bool)
    boxed, added = cap["person_boxes"](boxed_request, TMP, [empty, None, empty], 0.4)
    assert added == 1 and boxed[0][20:50, 10:18].all() and boxed[0].sum() == 30 * 8, boxed[0].sum()
    assert boxed[1] is None and not boxed[2].any() and not empty.any()

    # Seeds without the person: a bystander at 2 m in view 0 only (views 1 and 2 see the wall at 4 m
    # through that spot, so the person moved on) is dropped; the wall inside the same box is kept.
    dk = np.array([[20.0, 0, 15.5], [0, 20.0, 11.5], [0, 0, 1]])
    cams = [np.hstack([np.eye(3), [[-x], [0], [0]]]) for x in (0.0, 0.5, -0.5)]
    walls = [np.full((24, 32), 4.0, np.float32) for _ in cams]
    walls[0][8:16, 12:20] = 2.0  # the person
    seed_points = np.concatenate([cap["lidar_points"](walls[0], cams[0], dk)[0], cap["lidar_points"](walls[1], cams[1], dk)[0]])
    person = np.zeros((24, 32), bool)
    person[6:18, 10:22] = True  # the detector's box: person plus some wall around it
    drop, seed_report = cap["seed_people"](seed_points, walls, cams, [dk] * 3, [None] * 3, [person, None, None])
    on_person = np.isclose(seed_points[:, 2], 2.0)
    assert on_person.sum() == 64 and (drop == on_person).all(), (drop.sum(), seed_report)
    assert seed_report["boxed_seen_through"] == 64 and seed_report["boxed_candidates"] > 64, seed_report
    # A segmented (not boxed) person goes even when nobody saw through it (they stood still).
    drop, seed_report = cap["seed_people"](seed_points, [walls[0]] * 3, cams, [dk] * 3, [person & (walls[0] < 3)] + [None] * 2, [None] * 3)
    assert seed_report["segmented"] >= 64 and drop[on_person].all(), seed_report

    # DA3 far depth: resampling between K's, a robust LiDAR scale, and the far region.
    big = np.arange(48 * 64, dtype=np.float32).reshape(48, 64)
    k_big = np.array([[40.0, 0, 31.5], [0, 40.0, 23.5], [0, 0, 1]])
    assert np.array_equal(cap["resample_depth"](big, k_big, k_big, (48, 64)), big)
    k_small = np.array([[20.0, 0, 15.5], [0, 20.0, 11.5], [0, 0, 1]])  # same camera, half size
    small = cap["resample_depth"](big, k_big, k_small, (24, 32))
    assert small[5, 7] == big[10, 14], small[5, 7]  # centre (14.5, 10.5) in the big image: nearest, ties to even
    rng = np.random.default_rng(3)
    truth = rng.uniform(1.0, 12.0, (60, 80)).astype(np.float32)
    lidar = np.where(truth <= 5.0, truth * (1 + rng.normal(0, 0.01, truth.shape)), 0).astype(np.float32)
    da3 = truth / 1.37
    da3[:5] *= 3  # edge bleed / wrong rows: outliers the trimmed median ignores
    scale, spread, used = cap["lidar_scale"](da3, lidar)
    assert abs(scale - 1.37) < 0.005 and spread < 0.02 and used > 1000, (scale, spread, used)
    assert cap["lidar_scale"](da3, np.zeros_like(lidar))[0] is None  # no LiDAR: no scale, no far depth
    smooth = np.tile(np.linspace(2.0, 14.0, 80, dtype=np.float32), (60, 1))  # a hallway wall running away
    measured = np.where(smooth <= 5.0, smooth, 0).astype(np.float32)
    far = cap["far_region"](smooth, measured, None, 25.0)
    assert not far[measured > 0].any() and far[:, smooth[0] > 6].all(), far.sum()  # beyond LiDAR only, 2 px clear of it
    walker = np.zeros_like(far)
    walker[20:30, 60:70] = True
    assert not cap["far_region"](smooth, measured, walker, 25.0)[walker].any()
    assert not cap["far_region"](smooth, measured, None, 10.0)[:, smooth[0] > 10].any()

    # da3_far_depth end to end with a stand-in DA3 (CPU): a hallway whose far wall (9 m) the LiDAR never
    # reaches. DA3 sees it at 1/1.3 scale; the frame's LiDAR (3 m floor band) fixes the scale, and only the
    # far wall becomes far depth and seeds, in the right place in the world.
    import time as _time
    try:
        import torch as _torch
    except ImportError:
        _torch = None
    if _torch is not None:
        fnodes = [node for node in ast.parse(source).body if isinstance(node, ast.FunctionDef)
                  and node.name in ("da3_far_depth", "da3_budget", "voxel_downsample", "homogeneous")]
        far_ns = dict(cap, torch=_torch, time=_time)
        exec(compile(ast.Module(ast.parse("from __future__ import annotations").body + fnodes, []), "worker.py", "exec"), far_ns)
        H, W, k_full = 160, 120, np.array([[100.0, 0, 59.5], [0, 100.0, 79.5], [0, 0, 1]])
        def scene(k, shape):  # rows below the middle: floor band at 3 m; above: the far wall at 9 m
            return np.where(np.arange(shape[0])[:, None] >= shape[0] // 2, 3.0, 9.0) * np.ones(shape, np.float32)

        class FakeDA3:
            def inference(self, paths, extrinsics, intrinsics, **kwargs):
                assert np.asarray(extrinsics).shape[1:] == (4, 4), np.asarray(extrinsics).shape  # DA3 wants 4x4 (crashed on 3x4)
                k = np.asarray(intrinsics, np.float64).copy()
                k[:, :2] *= 0.5
                k[:, :2, 2] += 0.5  # DA3's own convention: pixel centres at +0.5
                depth = np.stack([scene(None, (80, 60)) / 1.3 for _ in paths])
                return type("Prediction", (), {"depth": depth, "intrinsics": k})()
        far_ns["load_da3"] = lambda device, low_vram: FakeDA3()
        lidar_k = np.array([[25.0, 0, 14.5], [0, 25.0, 19.5], [0, 0, 1]])
        lidar_map = np.where(scene(None, (40, 30)) <= 5, scene(None, (40, 30)), 0).astype(np.float32)
        n_views = 5
        poses = [np.hstack([np.eye(3), [[-0.1 * i], [0], [0]]]).astype(np.float32) for i in range(n_views)]
        rgb = [np.full((H, W, 3), 200, np.uint8) for _ in range(n_views)]
        opts = dict(cap["capture_options"]({"da3_far": True}), da3_far_views=4)
        far_maps, far_pts, far_rgb, far_rep = far_ns["da3_far_depth"](
            [f"v{i}.jpg" for i in range(n_views)], list(range(n_views)), rgb, poses, [k_full] * n_views,
            [lidar_map] * n_views, [lidar_k] * n_views, [None] * n_views, "cpu", True, 7.6, opts)
        assert far_rep["views"] == 4 and far_rep["views_used"] == 4 and abs(far_rep["scale_q10_50_90"][1] - 1.3) < 1e-3, far_rep
        used_maps = [m for m in far_maps if m is not None]
        assert len(used_maps) == 4 and all(m.shape == (H // 4, W // 4) for m in used_maps)
        for m in used_maps:
            assert np.allclose(m[m > 0], 9.0, atol=1e-3) and not m[H // 8 + 3:].any() and m[:H // 8 - 3].all(), m
        assert len(far_pts) > 0 and np.allclose(far_pts[:, 2], 9.0, atol=1e-3) and (far_rgb == 200).all()
        assert far_rep["chunk"] == 4 and far_rep["peak_vram_mb"] is None  # 4 views in one even chunk; no CUDA here

    # Rolling shutter warp (gaussian_refiner.rolling_shutter, torch on the CPU): zero motion changes
    # nothing; with motion the warped mid-exposure render matches a true rolling-shutter image of a
    # textured wall far better than the unwarped one, for every image turn.
    try:
        import torch
        import torch.nn.functional as F
    except ImportError:
        torch = None
    if torch is None:
        print("SKIP: torch is not installed, so the rolling shutter warp was not run")
    else:
        rsource = (HERE.parent / "spatial" / "service" / "gaussian_refiner.py").read_text(encoding="utf-8")
        rnodes = [node for node in ast.parse(rsource).body if isinstance(node, ast.FunctionDef) and node.name in ("rolling_shutter", "se3_exp")]
        rs = {"torch": torch, "F": F}
        exec(compile(ast.Module(ast.parse("from __future__ import annotations").body + rnodes, []), "gaussian_refiner.py", "exec"), rs)
        height, width, depth_m = 96, 72, 2.0
        kk = torch.tensor([[80.0, 0, 36.0], [0, 80.0, 48.0], [0, 0, 1]], dtype=torch.float64)
        texture = lambda x, y: torch.sin(9 * x) + torch.cos(7 * y) + 0.5 * torch.sin(5 * (x + y))
        v, u = torch.meshgrid(torch.arange(height, dtype=torch.float64) + 0.5, torch.arange(width, dtype=torch.float64) + 0.5, indexing="ij")
        ray = torch.stack([(u - kk[0, 2]) / kk[0, 0], (v - kk[1, 2]) / kk[1, 1], torch.ones_like(u)], dim=-1)
        mid = texture(ray[..., 0] * depth_m, ray[..., 1] * depth_m)  # wall z = 2 m in the mid-exposure camera
        render = torch.stack([mid, mid, mid, torch.full_like(mid, depth_m)], dim=-1)[None].float()
        alpha = torch.ones(1, height, width, 1)
        rate = torch.tensor([0.3, 1.2, -0.2, 0.6, -0.1, 0.4], dtype=torch.float64)  # 70 deg/s, 0.7 m/s
        same, same_alpha = rs["rolling_shutter"](render, alpha, kk.float(), torch.zeros(6), 0.03)
        assert torch.allclose(same, render, atol=1e-5) and torch.allclose(same_alpha, alpha)
        for turns in range(4):
            line = (v / height, 1 - u / width, 1 - v / height, u / width)[turns]
            tau = (line - 0.5) * 0.03
            # Truth: pixel p's ray in the camera at its own row time, met with the wall (z = 2 in the mid frame).
            motion = rs["se3_exp"](rate * tau[..., None])  # [H, W, 4, 4]: w2c(tau) = motion @ w2c(mid)
            back = torch.linalg.inv(motion)
            origin, direction = back[..., :3, 3], (back[..., :3, :3] @ ray[..., None])[..., 0]
            hit = origin + direction * ((depth_m - origin[..., 2:]) / direction[..., 2:])
            truth = texture(hit[..., 0], hit[..., 1])
            warped, _ = rs["rolling_shutter"](render, alpha, kk.float(), rate.float(), 0.03, turns)
            inner = (slice(8, -8), slice(8, -8))
            error = (warped[0, ..., 0].double() - truth)[inner].abs().mean()
            raw = (mid - truth)[inner].abs().mean()
            assert error < 0.15 * raw and raw > 0.05, (turns, float(error), float(raw))

# ---- 8. seed_discs: LiDAR seeds as flat discs on their surface (gaussian_refiner.orient_discs, numpy) ----
if np is None:
    print("SKIP: numpy is not installed, so orient_discs was not run")
else:
    class BruteTree:  # scipy's cKDTree.query, brute force (scipy is optional here)
        def __init__(self, points):
            self.points = points

        def query(self, query, k, workers=-1):
            distance = ((query[:, None] - self.points[None]) ** 2).sum(-1)
            index = np.argsort(distance, axis=1)[:, :k]
            return np.sqrt(np.take_along_axis(distance, index, 1)), index

    rsource = (HERE.parent / "spatial" / "service" / "gaussian_refiner.py").read_text(encoding="utf-8")
    dnodes = [node for node in ast.parse(rsource).body if (isinstance(node, ast.FunctionDef) and node.name in ("seed_rows", "orient_discs"))
              or (isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") in ("SH_C0", "SEED_FIELDS"))]
    discs = {"np": np, "math": math, "cKDTree": BruteTree}
    exec(compile(ast.Module(ast.parse("from __future__ import annotations").body + dnodes, []), "gaussian_refiner.py", "exec"), discs)
    gen = np.random.default_rng(3)
    normal = np.array([0.3, -0.5, 0.81])
    normal /= np.linalg.norm(normal)
    across = np.cross(normal, [1.0, 0, 0])
    across /= np.linalg.norm(across)
    grid = np.stack(np.meshgrid(np.arange(20.0), np.arange(20.0)), -1).reshape(-1, 2) * 0.02  # a 2 cm voxel wall
    wall = grid[:, :1] * across + grid[:, 1:] * np.cross(normal, across) + gen.normal(0, 0.001, (400, 1)) * normal
    blob = gen.normal(0, 0.05, (60, 3)) + [3.0, 0, 0]  # clutter: no plane
    rows = discs["seed_rows"](np.vstack([wall, blob]), np.full((460, 3), 128), log_scale=math.log(0.02))
    before = rows.copy()
    fraction = discs["orient_discs"](rows, opacity=0.9)
    flat = rows["scale_2"] < rows["scale_0"] - 1
    assert flat[:400].mean() > 0.97 and not flat[400:].any() and abs(fraction - flat.mean()) < 1e-12, (flat[:400].mean(), flat[400:].sum())
    assert np.array_equal(rows[400:], before[400:])  # round seeds untouched: 0.5 opacity, identity, equal axes
    assert np.allclose(rows["scale_0"], math.log(0.02)) and np.allclose(rows["scale_1"], math.log(0.02))
    assert np.allclose(rows["scale_2"][flat], math.log(0.002), atol=1e-6)  # 10% of the in-plane size
    assert np.allclose(1 / (1 + np.exp(-rows["opacity"][flat])), 0.9, atol=1e-6)  # off binary_reg's 0.5 tie
    q = np.column_stack([rows[f"rot_{i}"] for i in range(4)]).astype(np.float64)[flat]
    assert np.allclose(np.linalg.norm(q, axis=1), 1, atol=1e-5)
    w, x, y, z = q.T  # each disc's z axis (the thin one, as gsplat builds R from (w, x, y, z)) is the wall normal
    z_axis = np.stack([2 * (x * z + w * y), 2 * (y * z - w * x), 1 - 2 * (x * x + y * y)], 1)
    assert np.abs(z_axis @ normal).min() > 0.99, np.abs(z_axis @ normal).min()
    assert discs["orient_discs"](discs["seed_rows"](np.zeros((3, 3)), np.zeros((3, 3)), log_scale=0.0)) == 0.0
    # worker.py: off by default; a request turns them on (the photo path never reads them).
    wsource = (HERE.parent / "spatial" / "service" / "worker.py").read_text(encoding="utf-8")
    knob_nodes = [node for node in ast.parse(wsource).body if isinstance(node, ast.FunctionDef) and node.name in ("option", "fit_options")]
    knob = {"os": os}
    exec(compile(ast.Module(knob_nodes, []), "worker.py", "exec"), knob)
    saved = {name: os.environ.pop(name) for name in list(os.environ) if name.startswith("SPATIAL_")}
    try:
        assert (knob["fit_options"]({})["seed_discs"], knob["fit_options"]({})["seed_disc_opacity"]) == (False, 0.9)
        assert knob["fit_options"]({"seed_discs": True, "seed_disc_opacity": "0.8"})["seed_disc_opacity"] == 0.8
        assert knob["fit_options"]({"seed_discs": "true"})["seed_discs"] is True
    finally:
        os.environ.update(saved)
    lidar_fn = next(node for node in ast.parse(wsource).body if isinstance(node, ast.FunctionDef) and node.name == "lidar_world")
    assert "orient_discs" in ast.unparse(lidar_fn) and "seed_disc_fraction" in ast.unparse(lidar_fn)

print("capture depth self-check passed")
