"""Turns a Sixthsense iOS capture run (a zipped Documents/Runs/<runId>/ folder) into Augur inputs.

Stdlib only; ffmpeg/ffprobe run as subprocesses with argument lists. The bundle format and its
sources are in README.md, "iOS capture bundles". Every path inside an upload is untrusted: zip
entries are checked here and resolved through localgcs, which refuses names that escape storage.
"""
from __future__ import annotations

import bisect
import hashlib
import json
import math
import operator
import os
import shutil
import stat
import statistics
import struct
import subprocess
import sys
import tempfile
import time
import uuid
import zipfile
from pathlib import Path

import localgcs
import mentra_import
import npu_annotate

sys.path.append(str(Path(__file__).resolve().parent.parent / "spatial" / "service"))  # the Docker image copies both
import hardware  # noqa: E402  (stdlib; never touches CUDA)

LIMITS = hardware.limits(hardware.profile())  # this box's frames per scan, fit side and LiDAR seeds
MAX_CAPTURE = int(os.environ.get("AUGUR_MAX_CAPTURE_BYTES", 64 * 1024**3))
MAX_ENTRIES = int(os.environ.get("AUGUR_MAX_CAPTURE_ENTRIES", 200_000))  # a long run is tens of thousands of depth PNGs
STREAMS = ("video", "depth", "imu", "audio", "mesh", "metadata")  # CaptureRunPackager.swift:228-238
APPLE_EPOCH = 978307200  # Swift's default JSONEncoder writes Date as seconds since 2001-01-01
CHUNK = 1024 * 1024
# Capture vetting knobs (CAPTURE_DEPTH.md). Video, pose and depth records meet on ARKit frame time.
SYNC_TOLERANCE = float(os.environ.get("AUGUR_SYNC_TOLERANCE_MS", 5)) / 1000  # one frame is 33 ms at 30 Hz
JUMP_SPEED = float(os.environ.get("AUGUR_POSE_JUMP_M_S", 3))  # faster than anyone walks: a tracking snap
JUMP_TURN = float(os.environ.get("AUGUR_POSE_JUMP_DEG_S", 360))
BLUR_TURN = float(os.environ.get("AUGUR_MAX_ANGULAR_DEG_S", 90))  # motion blur / rolling shutter cut-off
FRAME_GAP = float(os.environ.get("AUGUR_FRAME_GAP_S", 0.1))  # a longer pause between video frames is a stall
HOLDOUT_EVERY = int(os.environ.get("AUGUR_CAPTURE_HOLDOUT_EVERY", 10))  # every k-th chosen frame scores the fit; 0 = off
# Motion blur from the gyro: the turn during a frame's exposure (rotation rate across the optical
# axis x exposure time). Shake at 8 Hz aliases away in 30 Hz pose differences; the 100 Hz gyro sees it.
MAX_BLUR_DEG = float(os.environ.get("AUGUR_MAX_BLUR_DEG", 0.15))  # ~1 px across a 640 px frame at 74 deg FOV;
# on b55e9c11 any floor up to 0.4 drops the same 203 frames: the neighbour ratio decides there.
BLUR_NEIGHBOUR_RATIO = float(os.environ.get("AUGUR_BLUR_NEIGHBOUR_RATIO", 2.0))  # ...and this x its +-0.5 s neighbours
MIN_SHARPNESS_RATIO = float(os.environ.get("AUGUR_MIN_SHARPNESS_RATIO", 0.6))  # x median sharpness within +-0.5 s
MIN_VIEW_SEP = float(os.environ.get("AUGUR_MIN_VIEW_SEP", 0.01))  # metres (view direction weighted 1 m/rad)
SEED_HOLDOUT_GAP_S = 0.1  # seed depth this close to a held-out frame is left out: no held-out depth in the fit
MAX_FIT_FRAMES = LIMITS["fit_frames_cap"]  # RAM-derived: 1000 on today's 12 GiB container (hardware.py)
# LiDAR job defaults (CAPTURE_DEPTH.md "Results"): 600 frames at 20 steps per frame beat 300 by
# 0.8 dB held-out on b55e9c11 in ~11 min of fit; `fit_frames` 300 is the fast option (~5 min).
DEFAULT_FIT_FRAMES = int(os.environ.get("AUGUR_FIT_FRAMES", 600))
STEPS_PER_FIT_FRAME = 40  # 2x since 2026-11-09 (max-quality default: job 27f6ef91)
# `frame_pick` "time" (LiDAR jobs): the sharpest frame in every 1/`fit_fps` s slot, at most
# `fit_frames` (default TIME_FIT_CAP; slots widen to fit). "pose" is the farthest-point picker.
# Cap: the refiner keeps targets on the host (uint8), so views cost RAM (~1.6 MB each at 960 px,
# twice with gaussian_use_original_images), not VRAM; time is the limit. 22287c60 (600 views,
# 12000 steps) took 34 min of the spatial job's 60 min timeout: ~2.1 s fit per view + ~10 s per
# held-out view's scoring, ~2.9 s per picked frame. 1000 frames is ~52 min, so 1000 was the cap; the
# spatial timeout now grows with the planned work (hardware.spatial_timeout_s) and RAM sets the cap.
FRAME_PICK = os.environ.get("AUGUR_FRAME_PICK", "time")  # default since 2026-11-09: same quality, 29% faster on the corridor
FIT_FPS = float(os.environ.get("AUGUR_FIT_FPS", 4.0))
TIME_FIT_CAP = int(os.environ.get("AUGUR_TIME_FIT_CAP", MAX_FIT_FRAMES))
DECODE_CACHE_MB = float(os.environ.get("AUGUR_DECODE_CACHE_MB", 4096))  # per capture (decode_cached); 0 = off
MIN_FIT_STEPS = int(os.environ.get("AUGUR_MIN_FIT_STEPS", 6000))  # short scans: 40 frames x 20 = 800 steps under-trains
# Sharpness is scored on grey frames this many pixels on the long side, aspect kept, area-scaled. The
# 160x120 thumbnail used before (4K squashed to 4:3) ranked frames unlike their fit-size sharpness:
# Spearman 0.31-0.76 on two iPhone segments against 0.88-0.92 at 480, which picks the fit-size
# sharpest frame in 23-27 of 30 slots (10-18 before), for ~25 ms more per scored frame on top of a
# ~65-85 ms 4K decode (measured 2026-11-09, scratchpad fix-import/sharpbench.py).
SCORE_SIDE = 480
LIDAR_MAX_POINTS = LIMITS["lidar_max_points"]  # 2M on today's box
# DepthCaptureImpl.swift:12-21: the app records ARFrame.smoothedSceneDepth and/or sceneDepth.
DEPTH_MODES = {"sceneDepth": "sceneDepth", "smoothedSceneDepth": "smoothedSceneDepth (temporally filtered)",
               "both": "smoothedSceneDepth (temporally filtered), sceneDepth when ARKit had no smoothed map"}


class ApiError(Exception):
    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code


def ffmpeg() -> str | None:
    return shutil.which(os.environ.get("AUGUR_FFMPEG", "ffmpeg"))


def ffprobe() -> str | None:
    return shutil.which(os.environ.get("AUGUR_FFPROBE", "ffprobe"))


def _bucket(bucket_name: str):
    return localgcs.Client().bucket(bucket_name)


def _dir(bucket_name: str, capture_id: str) -> Path:
    return _bucket(bucket_name).blob(f"captures/{capture_id}/capture.json").path.parent


# ---- upload ---------------------------------------------------------------------------------

def receive(bucket_name: str, name: str, stream, length: int) -> dict:
    """Stream `length` bytes of a zip from `stream` to disk, unpack it safely, and summarize it."""
    if length > MAX_CAPTURE:
        raise ApiError(413, f"capture is over AUGUR_MAX_CAPTURE_BYTES ({MAX_CAPTURE})")
    capture_id = uuid.uuid4().hex
    bucket = _bucket(bucket_name)
    upload = bucket.blob(f"captures/{capture_id}/upload.zip").path
    upload.parent.mkdir(parents=True, exist_ok=True)
    try:
        with open(upload, "wb") as out:
            left = length
            while left:
                chunk = stream.read(min(CHUNK, left))
                if not chunk:
                    raise ApiError(400, f"upload ended after {length - left} of {length} bytes")
                out.write(chunk)
                left -= len(chunk)
        try:
            extract(upload, bucket_name, capture_id)
        except zipfile.BadZipFile:
            raise ApiError(400, "upload is not a zip file; zip the run folder (Files app: long-press it, Compress)") from None
        upload.unlink()
        # A zip of the whole Runs folder (or several runs compressed together) holds one run.json
        # per run: give each run its own capture so each can become its own job.
        bundle = upload.parent / "bundle"
        runs = sorted({path.parent for path in bundle.glob("**/run.json") if len(path.relative_to(bundle).parts) <= 5})
        records, moved = [], []
        for index, run in enumerate(runs[1:], start=1):
            other = uuid.uuid4().hex
            target = bucket.blob(f"captures/{other}/bundle/{run.name}").path
            target.parent.mkdir(parents=True)
            moved.append(target.parent.parent)
            shutil.move(str(run), str(target))
            records.append({"capture_id": other, "name": f"{name} ({run.name})", "uploaded_at": time.time() - index * 1e-3,
                            "bytes": None, "jobs": [], "summary": summarize(target)})
        first_name = f"{name} ({runs[0].name})" if len(runs) > 1 else name
        records.insert(0, {"capture_id": capture_id, "name": first_name, "uploaded_at": time.time(), "bytes": length,
                           "jobs": [], "summary": summarize(root_of(bundle))})
    except BaseException:
        shutil.rmtree(upload.parent, ignore_errors=True)
        for folder in locals().get("moved", []):
            shutil.rmtree(folder, ignore_errors=True)
        raise
    for record in records:
        _save(bucket_name, record)
    if len(records) > 1:
        records[0]["also_imported"] = [record["capture_id"] for record in records[1:]]
    return records[0]


def extract(zip_path: Path, bucket_name: str, capture_id: str) -> None:
    """Unpack into captures/<id>/bundle/, refusing traversal, symlinks and archives over the caps."""
    bucket = _bucket(bucket_name)
    with zipfile.ZipFile(zip_path) as archive:
        entries = archive.infolist()
        if len(entries) > MAX_ENTRIES:
            raise ApiError(413, f"zip has {len(entries)} entries; the cap is AUGUR_MAX_CAPTURE_ENTRIES ({MAX_ENTRIES})")
        if sum(entry.file_size for entry in entries) > MAX_CAPTURE:
            raise ApiError(413, f"zip unpacks to more than AUGUR_MAX_CAPTURE_BYTES ({MAX_CAPTURE})")
        for entry in entries:  # check every name before writing anything
            parts = entry.filename.split("/")
            if (entry.filename.startswith("/") or "\\" in entry.filename or ":" in entry.filename
                    or ".." in parts or "\0" in entry.filename):
                raise ApiError(400, f"zip entry has an unsafe path: {entry.filename!r}")
            if stat.S_ISLNK(entry.external_attr >> 16):
                raise ApiError(400, f"zip entry is a symlink: {entry.filename!r}")
        written = 0
        for entry in entries:
            parts = entry.filename.split("/")
            if entry.is_dir() or parts[0] == "__MACOSX" or parts[-1] == ".DS_Store":
                continue
            target = bucket.blob(f"captures/{capture_id}/bundle/{entry.filename}").path  # ValueError if it escapes
            target.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(entry) as source, open(target, "wb") as out:
                # Count real bytes too: a forged header can understate an entry's size.
                while chunk := source.read(CHUNK):
                    written += len(chunk)
                    if written > MAX_CAPTURE:
                        raise ApiError(413, f"zip unpacks to more than AUGUR_MAX_CAPTURE_BYTES ({MAX_CAPTURE})")
                    out.write(chunk)


def root_of(bundle: Path) -> Path:
    """The run folder inside the unpacked zip: the shallowest folder with run.json or a stream folder."""
    level = [bundle]
    for _ in range(4):
        for folder in level:
            if (folder / "run.json").is_file() or any((folder / name).is_dir() for name in STREAMS) \
                    or mentra_import.is_run(folder):
                return folder
        level = [child for folder in level for child in sorted(folder.iterdir()) if child.is_dir()]
    return bundle


def _save(bucket_name: str, record: dict) -> None:
    # ponytail: capture.json is rewritten whole; two jobs made from one capture at the same instant
    # could drop one job id from its list (the jobs themselves are unaffected).
    _bucket(bucket_name).blob(f"captures/{record['capture_id']}/capture.json").upload_from_string(json.dumps(record))


def load(bucket_name: str, capture_id: str) -> dict:
    try:
        return json.loads(_bucket(bucket_name).blob(f"captures/{capture_id}/capture.json").download_as_text())
    except localgcs.NotFound:
        raise ApiError(404, "unknown capture id") from None


def list_all(bucket_name: str) -> list[dict]:
    records = []
    for path in (_bucket(bucket_name).path / "captures").glob("*/capture.json"):
        try:
            records.append(json.loads(path.read_text()))
        except (OSError, ValueError):
            continue
    return sorted(records, key=lambda record: record["uploaded_at"], reverse=True)


# ---- parse ----------------------------------------------------------------------------------

def _jsonl(path: Path):
    with open(path, encoding="utf-8", errors="replace") as lines:
        for line in lines:
            try:
                value = json.loads(line)
            except ValueError:
                continue
            if isinstance(value, dict):
                yield value


def _time(pose: dict) -> float | None:
    """ARFrame.timestamp of a PoseRecord, in seconds on the device's uptime clock."""
    value = pose.get("rgbFrameTimestamp", pose.get("captureTimestamp"))
    return float(value) if isinstance(value, (int, float)) else None


def _nearest(times: list[float], values: list, t: float):
    """(value, |dt| in seconds) for the entry whose time is closest to t; `times` sorted, non-empty."""
    i = bisect.bisect_left(times, t)
    best = min((j for j in (i - 1, i) if 0 <= j < len(times)), key=lambda j: abs(times[j] - t))
    return values[best], abs(times[best] - t)


def png_header(path: Path) -> tuple[int, int, int, int] | None:
    """(width, height, bit depth, colour type) from a PNG's IHDR chunk, or None if it is not a PNG."""
    try:
        with open(path, "rb") as stream:
            head = stream.read(26)
    except OSError:
        return None
    if len(head) < 26 or head[:8] != b"\x89PNG\r\n\x1a\n" or head[12:16] != b"IHDR":
        return None
    return (*struct.unpack(">II", head[16:24]), head[24], head[25])


def jpeg_size(data: bytes) -> tuple[int, int] | None:
    """(width, height) from a JPEG's start-of-frame marker."""
    i = 2
    while i + 9 <= len(data) and data[i] == 0xFF:
        if data[i + 1] in (0xC0, 0xC1, 0xC2):
            height, width = struct.unpack(">HH", data[i + 5:i + 9])
            return width, height
        i += 2 + struct.unpack(">H", data[i + 2:i + 4])[0]
    return None


def depth_index(root: Path, poses: dict) -> tuple[list[dict], str | None]:
    """LiDAR frames that have a 16-bit depth PNG, an 8-bit confidence PNG and an ARKit time, sorted
    by time, plus the recorded depth mode. Files are named after the camera frame id
    (DepthCaptureImpl.swift:284, 371) and stamped with that ARFrame's time (:823-833)."""
    times, mode = {}, None
    stream = root / "metadata" / "capture_bundle" / "metadata" / "depth_metadata_stream.ndjson"
    if stream.is_file():  # one record per depth frame (DepthCaptureImpl.swift:871-886)
        for record in _jsonl(stream):
            sync = record.get("synchronization") or {}
            if isinstance(record.get("frameID"), int) and isinstance(sync.get("depthTimestamp"), (int, float)):
                times[record["frameID"]] = float(sync["depthTimestamp"])
            if mode is None and isinstance(record.get("mode"), dict) and record["mode"]:
                mode = next(iter(record["mode"]))  # Swift encodes the enum case as {"both": {}}
    folder = root / "depth" / "capture_bundle" / "depth"
    entries = []
    for path in sorted(folder.glob("frame_*.png")) if folder.is_dir() else []:
        if not path.stem[6:].isdigit():
            continue
        frame_id = int(path.stem[6:])
        confidence = folder.parent / "confidence" / path.name
        t = times.get(frame_id, _time(poses.get(frame_id, {})))
        header = png_header(path)  # 16-bit grey depth, 8-bit grey confidence of the same size
        if t is None or not header or header[2:] != (16, 0) or png_header(confidence) != (*header[:2], 8, 0):
            continue
        entries.append({"frame_id": frame_id, "timestamp": t, "depth": path, "confidence": confidence, "size": header[:2]})
    entries.sort(key=lambda entry: entry["timestamp"])
    return entries, mode


def _rotation_deg(a: list[list[float]], b: list[list[float]]) -> float:
    """Angle in degrees between the rotations of two camera-to-world matrices."""
    trace = sum(a[r][c] * b[r][c] for r in range(3) for c in range(3))  # trace(Ra^T Rb)
    return math.degrees(math.acos(max(-1.0, min(1.0, (trace - 1) / 2))))


def gyro_track(root: Path) -> list[tuple[float, float]]:
    """(time, rad/s across the optical axis) from imu.jsonl, sorted. CoreMotion device axes: x
    right, y up the screen, z out of it; the back camera looks down -z, so x and y turns smear the
    image and z turns (roll) barely do. `captureTimestamp` is on the ARFrame uptime clock."""
    path = root / "imu" / "capture_bundle" / "imu.jsonl"
    samples = []
    for record in _jsonl(path) if path.is_file() else ():
        rate, t = record.get("gyroscope") or record.get("rotationRate"), record.get("captureTimestamp")
        if isinstance(rate, dict) and isinstance(t, (int, float)) and all(isinstance(rate.get(a), (int, float)) for a in "xy"):
            samples.append((float(t), math.hypot(rate["x"], rate["y"])))
    return sorted(samples)


def smear_deg(gyro: list[tuple[float, float]], times: list[float], frame: dict) -> float | None:
    """Degrees the camera turned during this frame's exposure (exposure ~centred on ARFrame time):
    the fastest gyro rate in that window, interpolated at its edges, times the exposure."""
    pose, t = frame["pose"] or {}, frame["timestamp"]
    exposure = (pose.get("exposure") or {}).get("exposureDurationSeconds")
    if not gyro or not isinstance(t, (int, float)) or not isinstance(exposure, (int, float)):
        return None
    lo, hi = t - exposure / 2, t + exposure / 2

    def at(s):
        i = min(max(bisect.bisect_left(times, s), 1), len(times) - 1)
        (t0, r0), (t1, r1) = gyro[i - 1], gyro[i]
        return r0 if t1 <= t0 else r0 + (r1 - r0) * min(max((s - t0) / (t1 - t0), 0.0), 1.0)

    inside = [rate for _, rate in gyro[bisect.bisect_left(times, lo):bisect.bisect_right(times, hi)]]
    return math.degrees(max([at(lo), at(hi), *inside]) * exposure)


def vet(frames: list[dict], poses: dict, gyro: list[tuple[float, float]] | None = None) -> tuple[list[dict], dict]:
    """The video frames whose ARKit pose can be trusted, and a record of everything set aside:
    frames without a pose, with tracking other than normal, turning fast enough to smear (motion
    blur, rolling shutter), smeared by a shake the gyro saw during the exposure, and frames on the
    far side of a pose jump (only the longest run of frames between jumps is kept, so one fit never
    mixes poses across a tracking snap)."""
    stream = sorted((pose for pose in poses.values() if _time(pose) is not None), key=_time)
    matrices = [_arkit_c2w(pose) for pose in stream]
    jumps, jump_times, rates = [], [], [0.0] * (len(stream) + 1)  # rates[i]: deg/s from pose i-1 to i
    for i in range(1, len(stream)):
        dt = _time(stream[i]) - _time(stream[i - 1])
        if dt <= 0:
            continue
        speed = math.dist([matrices[i][r][3] for r in range(3)], [matrices[i - 1][r][3] for r in range(3)]) / dt
        rates[i] = _rotation_deg(matrices[i - 1], matrices[i]) / dt
        if speed > JUMP_SPEED or rates[i] > JUMP_TURN:
            jump_times.append(_time(stream[i]))
            jumps.append({"frame_id": stream[i]["frameID"], "t": round(_time(stream[i]) - _time(stream[0]), 3),
                          "m_s": round(speed, 2), "deg_s": round(rates[i], 1)})
    # A frame turns as fast as the faster of its two neighbouring pose steps: a one-frame spike counts.
    turn_rate = {pose["frameID"]: max(rates[i], rates[i + 1]) for i, pose in enumerate(stream)}
    counts = {"no_pose": 0, "tracking": 0, "fast_rotation": 0}
    usable = []
    for frame in frames:
        pose = frame["pose"]
        if not pose or not isinstance(pose.get("intrinsics"), dict):
            counts["no_pose"] += 1
        elif pose.get("trackingState", "normal") != "normal" or pose.get("relocalizationState", "stable") != "stable":
            counts["tracking"] += 1  # limited (initializing, excessive motion, ...) or relocalizing
        elif turn_rate.get(pose["frameID"], 0.0) > BLUR_TURN:
            counts["fast_rotation"] += 1
        else:
            usable.append(frame)
    # A shake smears a frame far more than its neighbours; steady walking blur is shared by all of
    # them (the real walk's median is already ~0.45 deg at 1/60 s), so only the outliers go.
    gyro_times = [t for t, _ in gyro or ()]
    for frame in usable:
        frame["smear_deg"] = smear_deg(gyro or [], gyro_times, frame)
    stamped = [frame for frame in usable if frame["smear_deg"] is not None]
    smeared, lo, hi = set(), 0, 0
    for frame in stamped:
        while stamped[lo]["timestamp"] < frame["timestamp"] - 0.5:
            lo += 1
        while hi < len(stamped) and stamped[hi]["timestamp"] <= frame["timestamp"] + 0.5:
            hi += 1
        local = statistics.median(other["smear_deg"] for other in stamped[lo:hi])
        if frame["smear_deg"] > MAX_BLUR_DEG and frame["smear_deg"] > BLUR_NEIGHBOUR_RATIO * local:
            smeared.add(id(frame))
    counts["motion_blur"] = len(smeared)
    usable = [frame for frame in usable if id(frame) not in smeared]
    runs = [[]]
    for frame in usable:
        last = runs[-1][-1]["timestamp"] if runs[-1] else None
        if last is not None and frame["timestamp"] is not None and any(last < t <= frame["timestamp"] for t in jump_times):
            runs.append([])
        runs[-1].append(frame)
    kept = max(runs, key=len)
    stamps = sorted(frame["timestamp"] for frame in frames if isinstance(frame["timestamp"], (int, float)))
    gaps = [b - a for a, b in zip(stamps, stamps[1:]) if b - a > FRAME_GAP]
    start = stamps[0] if stamps else 0.0
    report = {"video_frames": len(frames), "usable_frames": len(kept), **{f"dropped_{k}": v for k, v in counts.items()},
              "dropped_other_runs": len(usable) - len(kept), "pose_jump_count": len(jumps), "pose_jumps": jumps[:50],
              "runs": [[round(run[0]["timestamp"] - start, 3), round(run[-1]["timestamp"] - start, 3), len(run)]
                       for run in runs if run and run[0]["timestamp"] is not None],
              "frame_gaps": {"count": len(gaps), "max_s": round(max(gaps), 3) if gaps else 0.0,
                             "total_s": round(sum(gaps), 3)}}
    return kept, report


def probe(movie: Path) -> dict | None:
    tool = ffprobe()
    if not tool:
        return None
    try:
        # -show_streams, not -show_entries: side-data section names differ between ffmpeg 4.x and 6.x.
        out = subprocess.run([tool, "-v", "error", "-select_streams", "v:0", "-show_streams", "-of", "json", str(movie)], capture_output=True, text=True, timeout=120, check=True).stdout
        info = json.loads(out)["streams"][0]
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, IndexError):
        return {"error": "ffprobe could not read it"}
    # "rotation" here is the clockwise turn ffmpeg's autorotate gives the coded frame for display.
    # ffmpeg 4.x reports it as the clockwise `rotate` tag; newer builds only as the display
    # matrix's counter-clockwise `rotation`, hence the sign flip. An iPhone held upright records
    # rotate=90 / rotation=-90, and autorotate then turns the 3840x2160 frame clockwise.
    tag = info.get("tags", {}).get("rotate")
    side = next((side.get("rotation") for side in info.get("side_data_list", []) if "rotation" in side), 0)
    rotation = float(tag) if tag else -float(side or 0)
    return {"width": int(info["width"]), "height": int(info["height"]), "frames": int(info.get("nb_frames") or 0),
            "duration": float(info.get("duration") or 0), "rotation": int(rotation) % 360}


def scan(root: Path) -> dict:
    """Everything the summary and the frame picker need, read from the run folder."""
    problems = []
    run = {}
    if (root / "run.json").is_file():
        try:
            run = json.loads((root / "run.json").read_text())
        except ValueError:
            problems.append("run.json is not valid JSON")
    else:
        problems.append("no run.json: this may not be a Capture app run folder (Documents/Runs/<runId>/)")
    # Movies are named after their segment, so sorting by name is capture order (HEVCRecordingImpl.swift:508-514).
    movies = sorted((root / "video").rglob("*.mov")) if (root / "video").is_dir() else []
    poses = {}
    pose_file = root / "metadata" / "capture_bundle" / "pose.jsonl"
    if pose_file.is_file():
        for record in _jsonl(pose_file):
            if isinstance(record.get("frameID"), int) and isinstance(record.get("transform"), dict):
                poses[record["frameID"]] = record
    # Every stream stamps its record with the same ARFrame.timestamp (CaptureRunRecorder.swift:274-330),
    # so a video frame gets the pose whose time is nearest; frame ids are only the fallback.
    timed = sorted((record for record in poses.values() if _time(record) is not None), key=_time)
    pose_times = [_time(record) for record in timed]
    segments, frames = [], []  # frames: one per decoded movie frame, in order
    dropped = sync_rejected = 0
    for movie in movies:
        info = probe(movie)
        stamps = root / "metadata" / "capture_bundle" / "video" / f"{movie.stem}_frames.ndjson"
        written = []
        if stamps.is_file():  # one record per camera frame offered to the encoder (HEVCRecordingPipeline.swift:114-123)
            records = [record for record in _jsonl(stamps)
                       if record.get("segmentID", movie.stem) == movie.stem and isinstance(record.get("frameID"), int)]
            dropped += sum(1 for record in records if record.get("dropped"))  # never written to the movie
            written = sorted((record for record in records if not record.get("dropped")), key=lambda record: record["frameID"])
        else:
            problems.append(f"{movie.name}: no frame timestamps ({stamps.relative_to(root).as_posix()}); poses cannot be matched")
        count = len(written)
        if info and "error" not in info:
            if written and info["frames"] != count:
                problems.append(f"{movie.name}: {count} frames in its timestamps file but {info['frames']} in the movie; "
                                "poses are not matched for it")
                written = []
            count = info["frames"]
        elif info:
            problems.append(f"{movie.name}: {info['error']}")
        segments.append({"name": movie.name, "frames": count, **(info or {})})
        for index in range(count):
            record = written[index] if written else {}
            frame_id, timestamp = record.get("frameID"), record.get("sourceTimestampSeconds")
            pose, sync = poses.get(frame_id), None
            if isinstance(timestamp, (int, float)) and pose_times:
                pose, sync = _nearest(pose_times, timed, timestamp)
                if sync > SYNC_TOLERANCE:  # no pose was taken from this camera frame
                    pose, sync_rejected = None, sync_rejected + 1
            frames.append({"movie": movie, "index": index, "frame_id": frame_id, "timestamp": timestamp,
                           "pose": pose, "pose_sync_s": sync})
    if not movies:
        problems.append("no video (video/**/*.mov): there is nothing to sample photos from")
    if poses and movies and not any(frame["pose"] for frame in frames):
        problems.append("pose.jsonl has poses but none matches a video frame's time or id")
    return {"run": run, "segments": segments, "frames": frames, "poses": poses, "problems": problems,
            "dropped": dropped, "sync_rejected": sync_rejected}


def _device(root: Path) -> str | None:
    """deviceModel from the on-device bundle metadata.json, when the app wrote one (CaptureBundleAssembly.swift:162-165)."""
    path = root / "metadata" / "capture_bundle" / "metadata.json"
    try:
        value = json.loads(path.read_text()).get("deviceModel")
    except (OSError, ValueError, AttributeError):
        return None
    return value if isinstance(value, str) else None


def summarize(root: Path) -> dict:
    if mentra_import.is_run(root):
        return mentra_import.summarize(root, jpeg_size)
    found = scan(root)
    run, segments, frames, poses = found["run"], found["segments"], found["frames"], found["poses"]
    problems = list(found["problems"])
    if not ffprobe():
        problems.append("ffprobe is not installed: resolution and frame checks were skipped")
    started, ended = run.get("startedAt"), run.get("endedAt")
    started = started + APPLE_EPOCH if isinstance(started, (int, float)) else None
    ended = ended + APPLE_EPOCH if isinstance(ended, (int, float)) else None
    stamps = [frame["timestamp"] for frame in frames if isinstance(frame["timestamp"], (int, float))]
    duration = (ended - started if started and ended else max(stamps) - min(stamps) if len(stamps) > 1
                else sum(segment.get("duration") or 0 for segment in segments) or None)
    streams = [name for name in STREAMS if (root / name).is_dir() and any(
        path.is_file() and path.stat().st_size for path in (root / name).rglob("*"))]
    depth = sum(1 for _ in (root / "depth").rglob("depth/frame_*.png")) if (root / "depth").is_dir() else 0
    imu = root / "imu" / "capture_bundle" / "imu.jsonl"
    first = next((segment for segment in segments if segment.get("width")), {})
    return {
        "run_id": run.get("id"), "device": _device(root), "synthetic": run.get("synthetic") is True, "started_at": started, "ended_at": ended,
        "duration_s": round(duration, 3) if duration else None, "streams": streams,
        "video": {"segments": len(segments), "frames": len(frames), "width": first.get("width"),
                  "height": first.get("height"), "rotation": first.get("rotation")},
        "poses": len(poses), "posed_frames": sum(1 for frame in frames if frame["pose"]),
        "has_poses": bool(poses), "has_intrinsics": any(isinstance(p.get("intrinsics"), dict) for p in poses.values()),
        "has_depth": depth > 0, "depth_frames": depth,
        "imu_samples": sum(1 for _ in open(imu, "rb")) if imu.is_file() else 0,
        "has_mesh": (root / "mesh" / "capture_bundle" / "mesh" / "mesh.ply").is_file(),
        "has_audio": (root / "audio" / "capture_bundle" / "audio.wav").is_file(),
        "problems": problems,
    }


# ---- spatial job ----------------------------------------------------------------------------

def _arkit_c2w(pose: dict) -> list[list[float]]:
    """ARCamera.transform, row r column c = m<r><c> (PoseCaptureImpl.swift:32-50)."""
    t = pose["transform"]
    return [[float(t[f"m{r}{c}"]) for c in range(4)] for r in range(4)]


def opencv_w2c(pose: dict) -> list[list[float]]:
    """ARKit camera-to-world (camera x right, y up, looks down -z) -> OpenCV world-to-camera
    (x right, y down, looks down +z), the convention worker.py unproject() and DA3 take."""
    m = _arkit_c2w(pose)
    rotation = [[m[r][0], -m[r][1], -m[r][2]] for r in range(3)]  # c2w @ diag(1, -1, -1)
    position = [m[r][3] for r in range(3)]
    inverse = [[rotation[c][r] for c in range(3)] for r in range(3)]  # R^T
    translation = [-sum(inverse[r][k] * position[k] for k in range(3)) for r in range(3)]
    return [inverse[0] + [translation[0]], inverse[1] + [translation[1]], inverse[2] + [translation[2]],
            [0.0, 0.0, 0.0, 1.0]]


def intrinsic(pose: dict) -> list[list[float]]:
    """3x3 K in pixels of ARFrame.capturedImage; `matrix` is row-major (PoseCaptureImpl.swift:61-72)."""
    k = pose["intrinsics"]
    if isinstance(k.get("matrix"), list) and len(k["matrix"]) == 9:
        values = [float(v) for v in k["matrix"]]
        return [values[0:3], values[3:6], values[6:9]]
    return [[float(k["fx"]), 0.0, float(k["cx"])], [0.0, float(k["fy"]), float(k["cy"])], [0.0, 0.0, 1.0]]


def scale_k(k: list[list[float]], sx: float, sy: float) -> list[list[float]]:
    """K of the same camera after its image is resized by (sx, sy); pixel centres sit at integers,
    the convention worker.py unproject() uses, so (c + 0.5) * s - 0.5 keeps each pixel's ray."""
    if sx == sy == 1:
        return k
    return [[k[0][0] * sx, 0.0, (k[0][2] + 0.5) * sx - 0.5], [0.0, k[1][1] * sy, (k[1][2] + 0.5) * sy - 0.5],
            [0.0, 0.0, 1.0]]


def turn_camera(k: list[list[float]], w2c: list[list[float]], size: tuple[int, int], turns: int):
    """(K, OpenCV world-to-camera) for a W x H image turned `turns` quarter turns clockwise, the way
    ffmpeg's autorotate shows it. One turn moves pixel (u, v) to (H-1-v, u): the camera's new +x is
    its old -y and its new +y its old +x, a rotation about the optical axis, so depth is unchanged."""
    width, height = size
    for _ in range(turns % 4):
        k = [[k[1][1], 0.0, height - 1 - k[1][2]], [0.0, k[0][0], k[0][2]], [0.0, 0.0, 1.0]]
        w2c = [[-value for value in w2c[1]], list(w2c[0]), *w2c[2:]]
        width, height = height, width
    return k, w2c


def pose_problem(frames: list[dict], segments: list[dict]) -> str | None:
    """Why these frames' poses cannot be used, or None when they can."""
    if not ffprobe():
        return "ffprobe is not installed, so the video size cannot be checked against the intrinsics"
    if not all(frame["pose"] and isinstance(frame["pose"].get("intrinsics"), dict) for frame in frames):
        return "not every sampled frame has a pose with intrinsics"
    sizes = {(s.get("width"), s.get("height"), s.get("rotation")) for s in segments
             if s["name"] in {f["movie"].name for f in frames}}
    if len(sizes) != 1 or None in next(iter(sizes)):
        return "the sampled segments differ in size or display rotation"
    width, _, _ = next(iter(sizes))
    for frame in frames:
        # The pose records no image size; recover it from the horizontal field of view (PoseCaptureImpl.swift:75-79).
        fov = (frame["pose"].get("optics") or {}).get("fieldOfViewDegreesHorizontal")
        fx = intrinsic(frame["pose"])[0][0]
        if not fov or abs(2 * fx * math.tan(math.radians(fov) / 2) - width) > 0.01 * width:
            return f"intrinsics describe a different image width than the {width}px video"
    return None


def _decode(movie: Path, indices: list[int], out_dir: Path, *, small: bool, size: tuple[int, int] | None = None) -> list[Path]:
    """Write the frames at `indices` (0-based decode order) of `movie` as upright JPEGs (resized to
    `size`, upright width x height, when given), in index order; `small` gives sensor-layout
    grey thumbnails for the sharpness score."""
    # Frame n is the n-th sample of the movie: the writer never reorders frames (HEVCRecordingImpl.swift:28).
    # ffmpeg applies the display rotation before -vf, so `size` is already the upright size.
    select = "select=" + "+".join(f"eq(n\\,{index})" for index in sorted(indices))
    filters = select + (f",scale={SCORE_SIDE}:{SCORE_SIDE}:force_original_aspect_ratio=decrease:flags=area,format=gray" if small
                        else f",scale={size[0]}:{size[1]}:flags=area" if size else "")
    pattern = out_dir / f"{movie.stem}-{'s' if small else 'f'}-%05d.{'pgm' if small else 'jpg'}"
    argv = [ffmpeg(), "-v", "error", "-nostdin", *(["-noautorotate"] if small else []), "-i", str(movie),
            "-vf", filters, "-vsync", "0", *([] if small else ["-q:v", "2"]), str(pattern)]
    try:
        subprocess.run(argv, capture_output=True, timeout=1800, check=True)
    except subprocess.CalledProcessError as error:
        raise ApiError(500, f"ffmpeg failed on {movie.name}: {error.stderr.decode(errors='replace')[-400:]}") from None
    paths = sorted(out_dir.glob(pattern.name.replace("%05d", "*")))
    if len(paths) != len(indices):
        raise ApiError(500, f"ffmpeg returned {len(paths)} of {len(indices)} frames from {movie.name}")
    return paths


def decode_cached(cache: Path | None, movie: Path, indices: list[int], out_dir: Path, *, small: bool,
                  size: tuple[int, int] | None = None, stats: dict | None = None) -> list:
    """_decode through a disk cache (None: no cache), one value per index in `indices` order: the
    sharpness score when `small`, else the JPEG bytes. Keys: the movie (name, bytes, mtime) and per
    frame its index and decode size, so picks with different settings share frames and never mix
    sizes; only misses are decoded. Keeps at most DECODE_CACHE_MB, least recently used out first."""
    if cache is None:
        return [sharpness(path.read_bytes()) if small else path.read_bytes()
                for path in _decode(movie, indices, out_dir, small=small, size=size)]
    info = movie.stat()
    key = hashlib.sha256(f"{movie.name}|{info.st_size}|{info.st_mtime_ns}".encode()).hexdigest()[:16]
    cache.mkdir(parents=True, exist_ok=True)
    book = cache / f"{key}-scores-{SCORE_SIDE}.json"  # scores of another size are never reused
    frame = lambda index: cache / f"{key}-{index:06d}-{'x'.join(map(str, size)) if size else 'native'}.jpg"
    known = {}
    for index in [None] if small else indices:  # a hit is touched: recently used
        try:
            if small:
                known = {int(k): v for k, v in json.loads(book.read_text()).items()}
                os.utime(book)
            else:
                known[index] = frame(index).read_bytes()
                os.utime(frame(index))
        except (OSError, ValueError):
            pass
    missing = sorted({index for index in indices if index not in known})
    if missing:
        for index, path in zip(missing, _decode(movie, missing, out_dir, small=small, size=size)):
            known[index] = sharpness(path.read_bytes()) if small else path.read_bytes()
            if not small:
                _write_atomic(frame(index), known[index])
        if small:
            _write_atomic(book, json.dumps({str(k): v for k, v in sorted(known.items())}).encode())
        held = sorted(((p.stat().st_mtime_ns, p.stat().st_size, p) for p in cache.iterdir() if p.suffix != ".tmp"),
                      key=lambda row: row[:2])
        total = sum(row[1] for row in held)
        for _, nbytes, path in held:  # least recently used first
            if total <= DECODE_CACHE_MB * 2**20:
                break
            path.unlink(missing_ok=True)
            total -= nbytes
    if stats is not None:
        stats["hits"] = stats.get("hits", 0) + len(indices) - len(missing)
        stats["misses"] = stats.get("misses", 0) + len(missing)
    return [known[index] for index in indices]


def _write_atomic(path: Path, data: bytes) -> None:
    temp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    temp.write_bytes(data)
    os.replace(temp, path)


def sharpness(pgm: bytes) -> float:
    """Variance of the 4-neighbour Laplacian over a binary PGM: low means blurred."""
    header = pgm.split(maxsplit=3)  # P5 width height maxval, then width*height pixel bytes
    width, height = int(header[1]), int(header[2])
    pixels = pgm[-width * height:]
    rows = [pixels[y * width:(y + 1) * width] for y in range(height)]
    values = []  # row slices zipped: ~2x faster than indexing, the same numbers
    for up, row, down in zip(rows, rows[1:], rows[2:]):
        values += [4 * c - left - right - u - d for c, left, right, u, d in zip(row[1:-1], row, row[2:], up[1:-1], down[1:-1])]
    mean = sum(values) / len(values)
    return max(0.0, sum(map(operator.mul, values, values)) / len(values) - mean * mean)


def spread(frames: list[dict], count: int, by_pose: bool, min_sep: float = 0.0) -> list[int]:
    """Positions of up to `count` well-spread frames: farthest-point over camera position and view
    direction when posed, else even spacing in time. Posed picking stops early once every frame
    left is within `min_sep` of a chosen one (a near-duplicate view adds a copy, not coverage)."""
    if not by_pose:
        if len(frames) <= count:
            return list(range(len(frames)))
        return sorted({round(i * (len(frames) - 1) / (count - 1)) for i in range(count)})
    # ponytail: 6-D farthest point with the view direction weighted as 1 m; O(count * frames) is
    # fine for a run's ~18k frames. Swap for a coverage score if scenes come out lopsided.
    def feature(frame):
        m = _arkit_c2w(frame["pose"])
        return [m[0][3], m[1][3], m[2][3], -m[0][2], -m[1][2], -m[2][2]]
    points = [feature(frame) for frame in frames]
    chosen = [0]
    nearest = [sum((a - b) ** 2 for a, b in zip(point, points[0])) for point in points]
    while len(chosen) < min(count, len(points)):
        best = max(range(len(points)), key=nearest.__getitem__)
        if nearest[best] <= min_sep ** 2:
            break
        chosen.append(best)
        nearest = [min(d, sum((a - b) ** 2 for a, b in zip(point, points[best]))) for d, point in zip(nearest, points)]
    return sorted(chosen)


def pose_neighbours(stamps: list[float], timed: list[dict], t, camera, max_gap: float = 0.05):
    """[w2c before, w2c after (3x4), seconds between] from the ARKit poses either side of time t
    (the nearest other ones, each within max_gap s), cameras from camera(pose); None if one is missing."""
    if not isinstance(t, (int, float)) or not stamps:
        return None
    before, after = bisect.bisect_left(stamps, t - 1e-4) - 1, bisect.bisect_right(stamps, t + 1e-4)
    if before < 0 or after >= len(stamps) or t - stamps[before] > max_gap or stamps[after] - t > max_gap:
        return None
    rows = lambda w2c: [[round(v, 6) for v in row] for row in w2c[:3]]
    return [rows(camera(timed[before])), rows(camera(timed[after])), round(stamps[after] - stamps[before], 6)]


def time_slots(times: list[float], scores: list[float], fps: float, cap: int) -> tuple[list[int], float]:
    """Positions of the sharpest frame in each slot of 1/fps seconds, slots widened so at most `cap`
    (>= 2) come back, and the slot length used. Empty slots (pauses, vetted-out spans) give nothing."""
    if not times:
        return [], 0.0
    start, span = min(times), max(times) - min(times)
    width = max(1 / fps, span / (cap - 1))  # floor(span / width) + 1 <= cap slots
    best = {}
    for p, (t, score) in enumerate(zip(times, scores)):
        slot = int((t - start) / width)
        if slot not in best or score > scores[best[slot]]:
            best[slot] = p
    return sorted(best.values()), width


def npu_store(bucket_name: str, capture_id: str):
    """store(name, data) for npu_annotate: saves under captures/<id>/npu/ and returns its gs:// URL."""
    def store(name: str, data: bytes) -> str:
        path = f"captures/{capture_id}/npu/{name}"
        _bucket(bucket_name).blob(path).upload_from_string(data)
        return f"gs://{bucket_name}/{path}"
    return store


def _seed_all_depth_default() -> bool:
    return os.environ.get("AUGUR_SEED_ALL_DEPTH", "1") not in ("0", "false")


def resolve_options(bucket_name: str, capture_id: str, options: dict) -> dict:
    """`options` with this server's AUGUR_* defaults for the import filled in. The server keeps them in
    job.json at submit, so an import requeued after a restart runs as it was asked for, not with
    whatever the environment says by then. Mentra runs read none of these."""
    if mentra_import.is_run(root_of(_dir(bucket_name, capture_id) / "bundle")):
        return dict(options)
    out = {"frame_pick": FRAME_PICK, "fit_fps": FIT_FPS, "seed_all_depth": _seed_all_depth_default(), **options}
    out.setdefault("fit_frames", TIME_FIT_CAP if out["frame_pick"] == "time" else DEFAULT_FIT_FRAMES)
    return out


def spatial_inputs(bucket_name: str, capture_id: str, options: dict) -> tuple[dict, dict[str, bytes], dict]:
    """Pick and decode frames. Returns (spatial request, {jpeg name: bytes}, report for the caller).

    With ARKit poses and LiDAR depth the job defaults to geometry "lidar": `fit_frames` upright
    frames at the fit size, each with its LiDAR depth, fitted without DA3. Otherwise "da3":
    `frames` full-size frames. Either way every HOLDOUT_EVERY-th frame only scores the result."""
    load(bucket_name, capture_id)  # 404 for unknown ids
    mentra_root = root_of(_dir(bucket_name, capture_id) / "bundle")
    if mentra_import.is_run(mentra_root):
        return mentra_import.spatial_inputs(mentra_root, capture_id, options, ApiError,
                                            store=npu_store(bucket_name, capture_id))
    count = options.get("frames", 24)
    if not isinstance(count, int) or not 3 <= count <= 100:
        raise ApiError(400, "frames must be an integer from 3 to 100")
    frame_pick = options.get("frame_pick", FRAME_PICK)
    if frame_pick not in ("pose", "time"):
        raise ApiError(400, 'frame_pick must be "pose" or "time"')
    fit_fps = options.get("fit_fps", FIT_FPS)
    if isinstance(fit_fps, bool) or not isinstance(fit_fps, (int, float)) or not 0.5 <= fit_fps <= 15:
        raise ApiError(400, "fit_fps must be a number from 0.5 to 15")
    # A named profile (hardware.PROFILES, e.g. "rental") is the box the job will run on: its frame cap, not this one's.
    max_frames = (hardware.apply_profile({"profile": options["profile"]}).get("fit_frames_cap", MAX_FIT_FRAMES)
                  if options.get("profile") else MAX_FIT_FRAMES)
    fit_count = options.get("fit_frames", (max_frames if options.get("profile") else TIME_FIT_CAP) if frame_pick == "time"
                            else DEFAULT_FIT_FRAMES)
    if not isinstance(fit_count, int) or not 3 <= fit_count <= max_frames:
        raise ApiError(400, f"fit_frames must be an integer from 3 to {max_frames}")
    seed_all_depth = options.get("seed_all_depth", _seed_all_depth_default())
    side = options.get("gaussian_render_max_side", LIMITS["fit_max_side"])  # 960 below 15 GiB of VRAM
    if not isinstance(side, int) or not 64 <= side <= 4096:
        raise ApiError(400, "gaussian_render_max_side must be an integer from 64 to 4096")
    geometry = options.get("geometry")
    if geometry not in (None, "lidar", "da3"):
        raise ApiError(400, 'geometry must be "lidar" or "da3"')
    use_poses = options.get("use_poses", True) is not False
    if not ffmpeg():
        raise ApiError(503, "ffmpeg is not installed on this server; it is needed to sample photos from the video")
    root = root_of(_dir(bucket_name, capture_id) / "bundle")
    found = scan(root)
    frames, segments = found["frames"], found["segments"]
    if len(frames) < 3:
        raise ApiError(409, "the capture has fewer than 3 video frames: " + "; ".join(found["problems"]))
    vetted, vetting = vet(frames, found["poses"], gyro_track(root))
    vetting.update(dropped_by_recorder=found["dropped"], sync_rejected=found["sync_rejected"])
    pose_note = (pose_problem(vetted, segments) if vetted else "no video frame has a usable pose") \
        if use_poses else "use_poses was false"
    depth, depth_mode = depth_index(root, found["poses"]) if pose_note is None else ([], None)
    first = next((s for s in segments if s.get("width")), {})
    width, height = first.get("width"), first.get("height")
    if depth:  # sceneDepth is aligned with the whole captured image: same aspect, no crop
        fits = [entry for entry in depth if abs(entry["size"][0] * height - entry["size"][1] * width) <= 0.01 * width * entry["size"][1]]
        vetting["depth_aspect_rejected"], depth = len(depth) - len(fits), fits
    times = [entry["timestamp"] for entry in depth]
    for frame in vetted:
        match, gap = _nearest(times, depth, frame["timestamp"]) if times and frame["timestamp"] is not None else (None, None)
        frame["depth"], frame["depth_sync_s"] = (match, gap) if gap is not None and gap <= SYNC_TOLERANCE else (None, None)
    with_depth = [frame for frame in vetted if frame["depth"]]
    geometry = geometry or ("lidar" if len(with_depth) >= 3 else "da3")
    if geometry == "lidar":
        if len(with_depth) < 3:
            raise ApiError(409, "geometry lidar needs ARKit poses and LiDAR depth within AUGUR_SYNC_TOLERANCE_MS of "
                                "the video frames: " + (pose_note or f"only {len(with_depth)} usable frames have depth"))
        candidates, count = with_depth, fit_count
    elif pose_note is None and len(vetted) >= count:
        candidates = with_depth if len(with_depth) >= count else vetted  # frames with depth first
    else:
        candidates = frames
    by_time = geometry == "lidar" and frame_pick == "time"
    if by_time:  # every candidate is scored; time_slots() picks below
        groups = [[p] for p in range(len(candidates))]
    else:
        anchors = spread(candidates, count, by_pose=candidates is not frames, min_sep=MIN_VIEW_SEP)
        vetting["dropped_near_duplicates"] = max(0, min(count, len(candidates)) - len(anchors))
        # Each anchor competes with the frames 2 and 4 either side of it (near-identical viewpoints);
        # the sharpest wins, so a motion-blurred anchor is swapped for a crisp neighbour.
        groups = [[p for p in (a - 4, a - 2, a, a + 2, a + 4) if 0 <= p < len(candidates)] for a in anchors]
    started = time.monotonic()
    # Re-runs of a capture skip HEVC decoding: scores and frames are cached under its folder.
    cache, cache_stats = (_dir(bucket_name, capture_id) / "decode-cache" if DECODE_CACHE_MB > 0 else None), {"hits": 0, "misses": 0}
    with tempfile.TemporaryDirectory(prefix="augur-capture-") as temp:
        scores = {}
        wanted = sorted({p for group in groups for p in group})
        for movie in {candidates[p]["movie"] for p in wanted}:
            mine = [p for p in wanted if candidates[p]["movie"] == movie]
            scores.update(zip(mine, decode_cached(cache, movie, [candidates[p]["index"] for p in mine], Path(temp),
                                                  small=True, stats=cache_stats)))

        def crisp(p):  # not much softer than the frames scored within 0.5 s of it
            t = candidates[p]["timestamp"]
            near = [scores[q] for q in wanted if t is None or abs((candidates[q]["timestamp"] or t) - t) <= 0.5]
            return scores[p] >= MIN_SHARPNESS_RATIO * statistics.median(near)

        scored_s = time.monotonic() - started
        picking = {"mode": "pose"}
        if by_time:
            slots, slot_s = time_slots([c["timestamp"] for c in candidates], [scores[p] for p in range(len(candidates))],
                                       fit_fps, fit_count)
            groups = [[p] for p in slots]
            picking = {"mode": "time", "fit_fps": fit_fps, "cap": fit_count, "slot_s": round(slot_s, 4),
                       "scored_frames": len(scores), "score_s": round(scored_s, 1)}
        picked, taken, soft = [], set(), 0
        for group in groups:
            best = max((p for p in group if p not in taken), key=scores.__getitem__, default=None)
            if best is not None and not crisp(best):
                best, soft = None, soft + 1
            if best is not None:
                taken.add(best)
                picked.append(best)
        vetting["dropped_soft_anchors"] = soft
        picked.sort()
        chosen = [candidates[p] for p in picked]
        problem = None if candidates is not frames else pose_note or (
            f"only {len(vetted)} video frames have a usable pose; {count} were asked for")
        # Frames decode upright (the track's display rotation applied), the orientation DA3 was
        # trained on and the user sees; the cameras below are turned to match.
        turns = round((first.get("rotation") or 0) / 90) % 4
        scale = min(1.0, side / max(width, height)) if geometry == "lidar" else 1.0  # LiDAR jobs decode at the fit size
        sensor_size = (round(width * scale), round(height * scale)) if problem is None else None
        upright_size = sensor_size and (sensor_size[::-1] if turns % 2 else sensor_size)
        images = {}
        for movie in sorted({frame["movie"] for frame in chosen}):
            mine = [p for p in picked if candidates[p]["movie"] == movie]
            images.update(zip(mine, decode_cached(cache, movie, [candidates[p]["index"] for p in mine], Path(temp),
                                                  small=False, size=upright_size if scale < 1 else None, stats=cache_stats)))
    if upright_size:  # the cameras below describe exactly this image size
        for p, data in images.items():
            if jpeg_size(data) != tuple(upright_size):
                raise ApiError(500, f"ffmpeg decoded a {jpeg_size(data)} frame where {tuple(upright_size)} was expected "
                                    "(display rotation not applied?)")
    files = {f"capture-{capture_id[:8]}-{n:03d}.jpg": images[p] for n, p in enumerate(picked)}
    request = {k: v for k, v in options.items() if k not in ("frames", "fit_frames", "use_poses", "seed_all_depth",
                                                             "frame_pick", "fit_fps")}
    request["geometry"] = geometry
    if geometry == "lidar":  # each fitted frame is seen ~20 times whatever the count
        request.setdefault("optimization_steps", max(MIN_FIT_STEPS, STEPS_PER_FIT_FRAME * (len(picked) if by_time else fit_count)))
        request.setdefault("max_points", LIDAR_MAX_POINTS)
        request.setdefault("gaussian_render_max_side", side)  # the size the frames were decoded at
        # Held-out frames are scored at 960 whatever this box fits at (comparable across boxes); a
        # requested fit side is also the scoring side, as before.
        request.setdefault("eval_max_side", side if "gaussian_render_max_side" in options else hardware.EVAL_MAX_SIDE)
    holdout = []
    if problem is None:
        # Frames: ARKit pose = camera-to-world, right-handed, +Y up, camera looking down -Z, metres.
        # opencv_w2c() turns it into world-to-camera with the camera looking down +Z, +Y down;
        # turn_camera() then rotates that camera about +Z to match the upright image.
        sx, sy = sensor_size[0] / width, sensor_size[1] / height
        cameras = [turn_camera(scale_k(intrinsic(frame["pose"]), sx, sy), opencv_w2c(frame["pose"]), sensor_size, turns)
                   for frame in chosen]
        request["extrinsics"] = [w2c for _, w2c in cameras]
        request["intrinsics"] = [k for k, _ in cameras]
        # Rolling shutter (worker view_pose_rates): each frame's ARKit poses either side, as the same
        # upright camera, and the seconds between them.
        timed = sorted((pose for pose in found["poses"].values() if _time(pose) is not None), key=_time)
        stamps = [_time(pose) for pose in timed]
        upright = lambda pose: turn_camera([[1.0, 0, 0], [0, 1.0, 0], [0, 0, 1.0]], opencv_w2c(pose), sensor_size, turns)[1]
        request["view_pose_neighbours"] = [pose_neighbours(stamps, timed, frame["timestamp"], upright) for frame in chosen]
        holdout = [n for n in range(len(chosen)) if HOLDOUT_EVERY > 0 and n % HOLDOUT_EVERY == HOLDOUT_EVERY // 2]
        if 0 < len(holdout) < len(chosen):
            request["holdout_views"] = holdout
        else:
            holdout = []
        if all(isinstance(frame["timestamp"], (int, float)) for frame in chosen):
            request["view_timestamps"] = [round(frame["timestamp"] - chosen[0]["timestamp"], 4) for frame in chosen]
        matched = [frame.get("depth") for frame in chosen]
        if any(matched):
            # Depth PNGs stay in the capture; the worker reads them by URL (gs:// = this storage).
            url = lambda path: f"gs://{bucket_name}/{path.relative_to(_bucket(bucket_name).path).as_posix()}"
            request["depth_urls"] = [url(entry["depth"]) if entry else None for entry in matched]
            request["depth_confidence_urls"] = [url(entry["confidence"]) if entry else None for entry in matched]
            # sceneDepth covers the whole captured image (aspect checked above), so its K is the
            # colour K scaled to the depth size, then turned like the image.
            request["depth_intrinsics"] = [
                turn_camera(scale_k(intrinsic(frame["pose"]), entry["size"][0] / width, entry["size"][1] / height),
                            opencv_w2c(frame["pose"]), entry["size"], turns)[0] if entry else None
                for frame, entry in zip(chosen, matched)]
            request["depth_turns_cw"] = turns
            request["depth_source"] = DEPTH_MODES.get(depth_mode, depth_mode)
            if geometry == "lidar" and seed_all_depth:
                # Seed geometry from every vetted depth frame, not only the fitted ones (the worker
                # filters and voxel-fuses them), minus those next to a held-out frame.
                held_times = [chosen[n]["timestamp"] for n in holdout if isinstance(chosen[n]["timestamp"], (int, float))]
                seeds = [frame for frame in with_depth
                         if not any(abs(frame["timestamp"] - t) <= SEED_HOLDOUT_GAP_S for t in held_times)]
                cameras = [turn_camera(scale_k(intrinsic(frame["pose"]), frame["depth"]["size"][0] / width,
                                               frame["depth"]["size"][1] / height),
                                       opencv_w2c(frame["pose"]), frame["depth"]["size"], turns) for frame in seeds]
                request["seed_depth_urls"] = [url(frame["depth"]["depth"]) for frame in seeds]
                request["seed_depth_confidence_urls"] = [url(frame["depth"]["confidence"]) for frame in seeds]
                request["seed_depth_extrinsics"] = [[[round(v, 6) for v in row] for row in w2c[:3]] for _, w2c in cameras]
                request["seed_depth_intrinsics"] = [[[round(v, 4) for v in row] for row in k] for k, _ in cameras]
    pose_sync = [frame["pose_sync_s"] * 1000 for frame in chosen if frame.get("pose_sync_s") is not None]
    depth_sync = [frame["depth_sync_s"] * 1000 for frame in chosen if frame.get("depth_sync_s") is not None]
    stats = lambda values: {"max": round(max(values), 3), "median": round(statistics.median(values), 3)} if values else None
    report = {"frames": [{"segment": frame["movie"].name, "index": frame["index"], "frame_id": frame["frame_id"],
                          "timestamp": frame["timestamp"], "sharpness": round(scores[p], 1), "holdout": n in holdout,
                          "smear_deg": None if frame.get("smear_deg") is None else round(frame["smear_deg"], 3),
                          "depth_frame_id": (frame.get("depth") or {}).get("frame_id") if problem is None else None}
                         for n, (p, frame) in enumerate(zip(picked, chosen))],
              "poses": problem is None, "poses_note": problem, "geometry": geometry, "frame_pick": picking,
              "depth_frames": len(depth), "depth_source": request.get("depth_source"),
              "seed_depth_frames": len(request.get("seed_depth_urls") or []),
              "sync_ms": {"tolerance": SYNC_TOLERANCE * 1000, "pose": stats(pose_sync), "depth": stats(depth_sync)},
              "vetting": vetting, "decode_cache": {**cache_stats, "max_mb": DECODE_CACHE_MB} if cache else None}
    # NPU (Windows service, optional): person masks keep people and the wearer's arms out of the world;
    # boxes are labelled objects for the robotics data. Names carry the decode size: a mask fits one size.
    names = [f"{candidates[p]['movie'].stem}-{candidates[p]['index']:06d}-{'x'.join(map(str, jpeg_size(images[p]) or (0, 0)))}"
             for p in picked]
    npu = npu_annotate.annotate([images[p] for p in picked], names, npu_store(bucket_name, capture_id))
    if npu and npu.get("mask_urls"):
        request["mask_urls"] = npu.pop("mask_urls")
        request["mask_boxes"] = npu.pop("mask_boxes")
    report["npu"] = npu
    request["capture_report"] = report
    return request, files, report


def add_job(bucket_name: str, capture_id: str, job_id: str) -> None:
    record = load(bucket_name, capture_id)
    record["jobs"] = [*record.get("jobs", []), job_id]
    _save(bucket_name, record)
