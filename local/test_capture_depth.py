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


capture_import._decode = fake_decode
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
for bad in ({"fit_frames": 2}, {"fit_frames": 1001}, {"geometry": "nerf"}, {"gaussian_render_max_side": 10}):
    try:
        capture_import.spatial_inputs("local", cid, bad)
        raise AssertionError(f"{bad} was accepted")
    except capture_import.ApiError as error:
        assert error.code == 400, (bad, error)
assert capture_import.png_header(run / "depth/capture_bundle/depth/frame_00000000.png") == (64, 48, 16, 0)
assert capture_import.jpeg_size(jpeg_header(96, 128)) == (96, 128)

# ---- 4. worker.py's numpy LiDAR helpers (read from the file; no torch needed) -----------------
if np is None:
    print("SKIP: numpy is not installed, so worker.py's LiDAR helpers were not run")
else:
    source = (HERE.parent / "spatial" / "service" / "worker.py").read_text(encoding="utf-8")
    wanted = {"usable_depth", "unproject", "lidar_points", "voxel_downsample", "flythrough", "voxel_fuse", "clear_path",
              "rotation_to_y", "level_rotation", "matrix_quaternion", "rotate_gaussians",
              "free_space_votes", "transient", "transient_pixels", "dilate", "rotate_sh1",
              "depth_consensus", "moving_content", "resize_mask", "on_masked_surface", "add_boxes", "widen"}
    nodes = [node for node in ast.parse(source).body
             if (isinstance(node, ast.FunctionDef) and node.name in wanted)
             or (isinstance(node, ast.Assign) and any(getattr(target, "id", "").startswith(("LIDAR_", "TRANSIENT_", "PERSON_"))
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

print("capture depth self-check passed")
