"""Turns a Sixthsense iOS capture run (a zipped Documents/Runs/<runId>/ folder) into Augur inputs.

Stdlib only; ffmpeg/ffprobe run as subprocesses with argument lists. The bundle format and its
sources are in README.md, "iOS capture bundles". Every path inside an upload is untrusted: zip
entries are checked here and resolved through localgcs, which refuses names that escape storage.
"""
from __future__ import annotations

import json
import math
import os
import shutil
import stat
import subprocess
import tempfile
import time
import uuid
import zipfile
from pathlib import Path

import localgcs

MAX_CAPTURE = int(os.environ.get("AUGUR_MAX_CAPTURE_BYTES", 64 * 1024**3))
MAX_ENTRIES = int(os.environ.get("AUGUR_MAX_CAPTURE_ENTRIES", 200_000))  # a long run is tens of thousands of depth PNGs
STREAMS = ("video", "depth", "imu", "audio", "mesh", "metadata")  # CaptureRunPackager.swift:228-238
APPLE_EPOCH = 978307200  # Swift's default JSONEncoder writes Date as seconds since 2001-01-01
CHUNK = 1024 * 1024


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
            if (folder / "run.json").is_file() or any((folder / name).is_dir() for name in STREAMS):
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
    rotation = info.get("tags", {}).get("rotate") or next(
        (side.get("rotation") for side in info.get("side_data_list", []) if "rotation" in side), 0)
    return {"width": int(info["width"]), "height": int(info["height"]), "frames": int(info.get("nb_frames") or 0),
            "duration": float(info.get("duration") or 0), "rotation": int(float(rotation or 0))}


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
    segments, frames = [], []  # frames: one per decoded movie frame, in order
    for movie in movies:
        info = probe(movie)
        stamps = root / "metadata" / "capture_bundle" / "video" / f"{movie.stem}_frames.ndjson"
        written = []
        if stamps.is_file():  # one record per camera frame offered to the encoder (HEVCRecordingPipeline.swift:114-123)
            written = sorted((record for record in _jsonl(stamps) if not record.get("dropped")
                              and record.get("segmentID", movie.stem) == movie.stem and isinstance(record.get("frameID"), int)),
                             key=lambda record: record["frameID"])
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
            frame_id = record.get("frameID")
            frames.append({"movie": movie, "index": index, "frame_id": frame_id,
                           "timestamp": record.get("sourceTimestampSeconds"), "pose": poses.get(frame_id)})
    if not movies:
        problems.append("no video (video/**/*.mov): there is nothing to sample photos from")
    if poses and movies and not any(frame["pose"] for frame in frames):
        problems.append("pose.jsonl has poses but none matches a video frame id")
    return {"run": run, "segments": segments, "frames": frames, "poses": poses, "problems": problems}


def _device(root: Path) -> str | None:
    """deviceModel from the on-device bundle metadata.json, when the app wrote one (CaptureBundleAssembly.swift:162-165)."""
    path = root / "metadata" / "capture_bundle" / "metadata.json"
    try:
        value = json.loads(path.read_text()).get("deviceModel")
    except (OSError, ValueError, AttributeError):
        return None
    return value if isinstance(value, str) else None


def summarize(root: Path) -> dict:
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
        "run_id": run.get("id"), "device": _device(root), "started_at": started, "ended_at": ended,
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


def pose_problem(frames: list[dict], segments: list[dict]) -> str | None:
    """Why these frames' poses cannot go to DA3, or None when they can."""
    if not ffprobe():
        return "ffprobe is not installed, so the video size cannot be checked against the intrinsics"
    if not all(frame["pose"] and isinstance(frame["pose"].get("intrinsics"), dict) for frame in frames):
        return "not every sampled frame has a pose with intrinsics"
    sizes = {(s.get("width"), s.get("height")) for s in segments if s["name"] in {f["movie"].name for f in frames}}
    if len(sizes) != 1 or None in next(iter(sizes)):
        return "the sampled segments differ in size"
    width, _ = next(iter(sizes))
    for frame in frames:
        # The pose records no image size; recover it from the horizontal field of view (PoseCaptureImpl.swift:75-79).
        fov = (frame["pose"].get("optics") or {}).get("fieldOfViewDegreesHorizontal")
        fx = intrinsic(frame["pose"])[0][0]
        if not fov or abs(2 * fx * math.tan(math.radians(fov) / 2) - width) > 0.01 * width:
            return f"intrinsics describe a different image width than the {width}px video"
    return None


def _decode(movie: Path, indices: list[int], out_dir: Path, *, small: bool, upright: bool) -> list[Path]:
    """Write the frames at `indices` (0-based decode order) of `movie` as JPEGs, in index order."""
    # Frame n is the n-th sample of the movie: the writer never reorders frames (HEVCRecordingImpl.swift:28).
    select = "select=" + "+".join(f"eq(n\\,{index})" for index in sorted(indices))
    filters = select + (",scale=160:120,format=gray" if small else "")
    pattern = out_dir / f"{movie.stem}-{'s' if small else 'f'}-%05d.{'pgm' if small else 'jpg'}"
    argv = [ffmpeg(), "-v", "error", "-nostdin", *([] if upright else ["-noautorotate"]), "-i", str(movie),
            "-vf", filters, "-vsync", "0", *([] if small else ["-q:v", "2"]), str(pattern)]
    try:
        subprocess.run(argv, capture_output=True, timeout=1800, check=True)
    except subprocess.CalledProcessError as error:
        raise ApiError(500, f"ffmpeg failed on {movie.name}: {error.stderr.decode(errors='replace')[-400:]}") from None
    paths = sorted(out_dir.glob(pattern.name.replace("%05d", "*")))
    if len(paths) != len(indices):
        raise ApiError(500, f"ffmpeg returned {len(paths)} of {len(indices)} frames from {movie.name}")
    return paths


def sharpness(pgm: bytes) -> float:
    """Variance of the 4-neighbour Laplacian over a binary PGM: low means blurred."""
    header = pgm.split(maxsplit=3)  # P5 width height maxval, then width*height pixel bytes
    width, height = int(header[1]), int(header[2])
    pixels = pgm[-width * height:]
    values = [4 * pixels[i] - pixels[i - 1] - pixels[i + 1] - pixels[i - width] - pixels[i + width]
              for y in range(1, height - 1) for i in range(y * width + 1, y * width + width - 1)]
    mean = sum(values) / len(values)
    return sum((v - mean) ** 2 for v in values) / len(values)


def spread(frames: list[dict], count: int, by_pose: bool) -> list[int]:
    """Positions of `count` well-spread frames: farthest-point over camera position and view
    direction when posed, else even spacing in time."""
    if len(frames) <= count:
        return list(range(len(frames)))
    if not by_pose:
        return sorted({round(i * (len(frames) - 1) / (count - 1)) for i in range(count)})
    # ponytail: 6-D farthest point with the view direction weighted as 1 m; O(count * frames) is
    # fine for a run's ~18k frames. Swap for a coverage score if scenes come out lopsided.
    def feature(frame):
        m = _arkit_c2w(frame["pose"])
        return [m[0][3], m[1][3], m[2][3], -m[0][2], -m[1][2], -m[2][2]]
    points = [feature(frame) for frame in frames]
    chosen = [0]
    nearest = [sum((a - b) ** 2 for a, b in zip(point, points[0])) for point in points]
    while len(chosen) < count:
        best = max(range(len(points)), key=nearest.__getitem__)
        chosen.append(best)
        nearest = [min(d, sum((a - b) ** 2 for a, b in zip(point, points[best]))) for d, point in zip(nearest, points)]
    return sorted(chosen)


def spatial_inputs(bucket_name: str, capture_id: str, options: dict) -> tuple[dict, dict[str, bytes], dict]:
    """Pick and decode frames. Returns (spatial request, {jpeg name: bytes}, report for the caller)."""
    load(bucket_name, capture_id)  # 404 for unknown ids
    count = options.get("frames", 24)
    if not isinstance(count, int) or not 3 <= count <= 100:
        raise ApiError(400, "frames must be an integer from 3 to 100")
    use_poses = options.get("use_poses", True) is not False
    if not ffmpeg():
        raise ApiError(503, "ffmpeg is not installed on this server; it is needed to sample photos from the video")
    found = scan(root_of(_dir(bucket_name, capture_id) / "bundle"))
    frames, segments = found["frames"], found["segments"]
    if len(frames) < 3:
        raise ApiError(409, "the capture has fewer than 3 video frames: " + "; ".join(found["problems"]))
    posed = [frame for frame in frames if frame["pose"] and frame["pose"].get("trackingState", "normal") == "normal"]
    candidates = posed if use_poses and len(posed) >= count else frames
    anchors = spread(candidates, count, by_pose=candidates is posed)
    # Each anchor competes with the frames 2 and 4 either side of it (near-identical viewpoints);
    # the sharpest wins, so a motion-blurred anchor is swapped for a crisp neighbour.
    groups = [[p for p in (a - 4, a - 2, a, a + 2, a + 4) if 0 <= p < len(candidates)] for a in anchors]
    with tempfile.TemporaryDirectory(prefix="augur-capture-") as temp:
        scores = {}
        wanted = sorted({p for group in groups for p in group})
        for movie in {candidates[p]["movie"] for p in wanted}:
            mine = [p for p in wanted if candidates[p]["movie"] == movie]
            paths = _decode(movie, [candidates[p]["index"] for p in mine], Path(temp), small=True, upright=False)
            scores.update({p: sharpness(path.read_bytes()) for p, path in zip(mine, paths)})
        picked, taken = [], set()
        for group in groups:
            best = max((p for p in group if p not in taken), key=scores.__getitem__, default=None)
            if best is not None:
                taken.add(best)
                picked.append(best)
        picked.sort()
        chosen = [candidates[p] for p in picked]
        problem = pose_problem(chosen, segments) if use_poses else "use_poses was false"
        upright = problem is not None  # posed frames stay in the sensor layout the intrinsics describe
        images = {}
        for movie in sorted({frame["movie"] for frame in chosen}):
            mine = [p for p in picked if candidates[p]["movie"] == movie]
            paths = _decode(movie, [candidates[p]["index"] for p in mine], Path(temp), small=False, upright=upright)
            images.update({p: path.read_bytes() for p, path in zip(mine, paths)})
    files = {f"capture-{capture_id[:8]}-{n:03d}.jpg": images[p] for n, p in enumerate(picked)}
    request = {k: v for k, v in options.items() if k not in ("frames", "use_poses")}
    if problem is None:
        request["extrinsics"] = [opencv_w2c(frame["pose"]) for frame in chosen]
        request["intrinsics"] = [intrinsic(frame["pose"]) for frame in chosen]
    report = {"frames": [{"segment": frame["movie"].name, "index": frame["index"], "frame_id": frame["frame_id"],
                          "timestamp": frame["timestamp"], "sharpness": round(scores[p], 1)}
                         for p, frame in zip(picked, chosen)],
              "poses": problem is None, "poses_note": problem}
    return request, files, report


def add_job(bucket_name: str, capture_id: str, job_id: str) -> None:
    record = load(bucket_name, capture_id)
    record["jobs"] = [*record.get("jobs", []), job_id]
    _save(bucket_name, record)
