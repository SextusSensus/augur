"""Local job server for the Augur GPU workers: one GPU, one job on it at a time, stdlib only.

The Sixthsense backend calls this over HTTP instead of the cloud controllers. Each job runs the
worker script unchanged as a subprocess with LOCAL_STORAGE_ROOT set, so its "GCS" reads and
writes land in a local directory through localgcs.py. Run: python local/server.py (set AUGUR_API_KEY
to require "Authorization: Bearer <key>" on everything but /health, the dashboard page and its /static/ code).
"""
from __future__ import annotations

import base64
import contextlib
import dataclasses
import hmac
import importlib.util
import json
import math
import mimetypes
import os
import queue
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
import traceback
import uuid
import zipfile
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, unquote, urlparse

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
SPATIAL = REPO / "spatial" / "service"
WORLD = REPO / "worldbuilder"
WORLDMODEL = REPO / "worldmodel"
# Absolute, because workers run in other working directories and inherit this variable.
os.environ["LOCAL_STORAGE_ROOT"] = str(Path(os.environ.get("LOCAL_STORAGE_ROOT") or Path.home() / "xl-local-storage").resolve())
import localgcs  # noqa: E402  (lives next to this file)
import capture_import  # noqa: E402
from capture_import import ApiError  # noqa: E402
import hardware  # noqa: E402  (spatial/service/hardware.py: capture_import put it on sys.path)
LIMITS = capture_import.LIMITS  # this box's profile-derived limits (no CUDA in this process)

BUCKET = "local"
API_KEY = os.environ.get("AUGUR_API_KEY", "").strip()
MAX_BODY = int(os.environ.get("AUGUR_MAX_BODY_BYTES", 256 * 1024 * 1024))
MAX_UPLOAD = int(os.environ.get("AUGUR_MAX_UPLOAD_BYTES", 200 * 1024 * 1024))  # per streamed photo
CANCEL_GRACE = float(os.environ.get("AUGUR_CANCEL_GRACE", 60))
# ponytail: one capture import at a time below ~24 GiB of RAM; a 4K HEVC decode is memory heavy
# (hardware.limits import_workers: RAM / 24 GiB, at most threads / 8).
IMPORT_WORKERS = max(1, int(os.environ.get("AUGUR_IMPORT_WORKERS") or LIMITS["import_workers"]))
# The GPU slot. Workers of a "gpu_lock" kind flock GPU_LOCK themselves, only around their GPU work
# (worker.py gpu_slot), so up to GPU_SLOTS of them run at once: one on the card, the others
# downloading, seeding or solving SfM on the CPU. Every other kind runs alone. No fcntl (Windows):
# one job at a time, as before. AUGUR_GPU_SLOTS=1 also restores that.
try:
    import fcntl  # noqa: F401  (the workers take the lock; this only checks they can)
    GPU_SLOTS = max(1, int(os.environ.get("AUGUR_GPU_SLOTS") or LIMITS["gpu_slots"]))  # 2 on 12 GiB, 3 from ~24 GiB
except ImportError:
    GPU_SLOTS = 1
GPU_LOCK = Path(os.environ.get("AUGUR_GPU_LOCK") or Path(os.environ["LOCAL_STORAGE_ROOT"]) / ".gpu.lock")
KILL_GRACE = 60  # SIGTERM -> SIGKILL, like `timeout --kill-after=60s` in the startup scripts
JOB_RE = re.compile(r"[0-9a-f]{32}")
SERVER_ID = os.environ.get("AUGUR_SERVER_ID") or f"port-{os.environ.get('AUGUR_PORT', '8787')}"
SAFE_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")
TERMINAL = {"complete", "error", "cancelled"}
mimetypes.add_type("model/gltf-binary", ".glb")
mimetypes.add_type("text/plain", ".log")
STATIC = HERE / "static"  # the dashboard's viewer code and vendored libraries (static/vendor/README.md)
OFFLINE = HERE / "offline"  # the offline viewer page and its little server, for GET /jobs/<id>/viewer.zip
OFFLINE_FILES = ("index.html", "serve.py", "README.txt")
VIEWER_FILES = ("viewer.js", "walk.js", "vendor/three/build/three.module.min.js", "vendor/three/build/three.core.min.js",
                "vendor/three/examples/jsm/controls/OrbitControls.js", "vendor/three/LICENSE",
                "vendor/gaussian-splats-3d/build/gaussian-splats-3d.module.js", "vendor/gaussian-splats-3d/LICENSE")
STATIC_TYPES = {".js": "application/javascript", ".wasm": "application/wasm"}  # nothing else is served from it
# The dashboard page's policy. Each source beyond 'self' is there for one named need.
PAGE_CSP = "; ".join([
    "default-src 'none'",
    # 'unsafe-inline': the page's own inline script, styles and import map. 'wasm-unsafe-eval':
    # gaussian-splats-3d compiles its WebAssembly splat sorter, in a worker that inherits this policy.
    "script-src 'self' 'unsafe-inline' 'wasm-unsafe-eval'",
    "worker-src blob:",  # gaussian-splats-3d starts its sort and splat-tree workers from blob: URLs of its own code
    "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com", "font-src https://fonts.gstatic.com",
    "img-src 'self' blob:", "media-src 'self' blob:",
    # blob:: gaussian-splats-3d fetch()es the scene from the blob: URL the page makes of the authenticated
    # download, and GLTFLoader fetch()es a GLB's embedded textures from blob: URLs.
    "connect-src 'self' blob:",
    "frame-ancestors 'none'", "base-uri 'none'", "form-action 'none'",
])

# How the cloud startup scripts launch each worker (README "Job kinds" has the file:line sources).
# argv follows the kind's python; status_key is the field the worker writes its state into;
# cancel_marker means the worker polls <prefix>/cancel; extra are artifact globs outside <prefix>.
# Model caches the startup scripts export (worker-startup.sh:29, object-startup.sh:7, ...). These are defaults:
# a variable set in the server's own environment wins, so one shared HF_HOME also works.
MODELS_CACHE = {"HF_HOME": "/mnt/models/huggingface", "TORCH_HOME": "/mnt/models/torch"}
KINDS = {
    "spatial": dict(argv=[str(SPATIAL / "worker.py")], cwd=SPATIAL, prefix="spatial-jobs/{id}",
                    status_key="state", cancel_marker=False, timeout=3600, env=MODELS_CACHE, extra=[], gpu_lock=True),
    "framecrafter": dict(argv=[str(SPATIAL / "framecrafter_worker.py")], cwd=SPATIAL, prefix="spatial-jobs/{id}",
                         status_key="state", cancel_marker=False, timeout=10800,
                         env={"DIFFSYNTH_DOWNLOAD_SOURCE": "huggingface", "RECONSTRUCTION_WORKER": str(SPATIAL / "worker.py"),
                              "HF_HOME": "/mnt/framecrafter/huggingface", "TORCH_HOME": "/mnt/framecrafter/torch"}, extra=[]),
    "viewcrafter": dict(argv=[str(SPATIAL / "generative_worker.py")], cwd=SPATIAL, prefix="spatial-jobs/{id}",
                        status_key="state", cancel_marker=False, timeout=7200,
                        env={**MODELS_CACHE, "RECONSTRUCTION_WORKER": str(SPATIAL / "worker.py")}, extra=[]),
    "panorama": dict(argv=["-m", "service.hy_pano_worker"], cwd=WORLD, prefix="jobs/{id}",
                     status_key="type", cancel_marker=True, timeout=10800,  # low-VRAM block streaming runs 40-75 min
                     env={**MODELS_CACHE, "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True"}, extra=["panoramas/{id}-*"]),
    "worldgen": dict(argv=[str(WORLD / "service" / "worldgen_worker.py")], cwd=WORLD / "service", prefix="jobs/{id}",
                     status_key="type", cancel_marker=True, timeout=3600, env=MODELS_CACHE, extra=["worlds/{id}-*"]),
    "object": dict(argv=[str(WORLD / "service" / "object_worker.py")], cwd=WORLD / "service", prefix="model-jobs/{id}",
                   status_key="type", cancel_marker=True, timeout=10800,
                   env={"ATTN_BACKEND": "xformers", "HF_HOME": "/mnt/object-models/huggingface",
                        "TRITON_CACHE_DIR": "/mnt/object-models/triton-cache"}, extra=["model-delivery/{id}/*"]),
    # CPU jobs through the same queue, so they never share the machine with a fit (one job at a time).
    # The stdlib wrapper runs world_clean.py in the models venv (AUGUR_PYTHON_SPATIAL); about 45 min on a big scan.
    "clean": dict(argv=[str(SPATIAL / "clean_worker.py")], cwd=SPATIAL, prefix="clean-jobs/{id}",
                  status_key="state", cancel_marker=False, timeout=14400, env={}, extra=[]),
    # local/cpu_worker.py: a recording to a LeRobot episode (lerobot_export.py), and a Mentra run placed in an
    # iPhone LiDAR world (mentra_align.py). Their own files: datasets/<name>/..., and the align job's folder.
    "export": dict(argv=[str(HERE / "cpu_worker.py")], cwd=HERE, prefix="export-jobs/{id}",
                   status_key="state", cancel_marker=False, timeout=14400, env={}, extra=[]),
    "align": dict(argv=[str(HERE / "cpu_worker.py")], cwd=HERE, prefix="align-jobs/{id}",
                  status_key="state", cancel_marker=False, timeout=14400, env={}, extra=[]),
    # A Mentra glasses run on its own path (no room): worker_twin.py, the wearer's head, arms and hands over time.
    # side: CPU work in its own lane beside whatever holds the GPU (hands tracked on every video picture, the twin with its
    # robot arms: ~15 min for 3 min of video); NVIDIA EgoHand, when installed, waits for the GPU slot like a fit (~20 min
    # more for 3 min of video, plus the wait), hence the long limit.
    # A finished worker twin taught to the robot (spatial/service/twin_train.py: imitation, then RL in simulation), from the
    # twin viewer's "Train robot" button. Main lane: one job at a time, so it never shares the machine with a fit; its
    # worker also takes the GPU slot while it trains.
    "twin_train": dict(argv=[str(HERE / "cpu_worker.py")], cwd=HERE, prefix="twin-train/{id}",
                       status_key="state", cancel_marker=False, timeout=14400, env={}, extra=[]),
    # The objects a worker twin's hands handle, rebuilt as holdable simulation assets (local/twin_objects.py: the best
    # view of each from the video, the object engine (TRELLIS.2) on the GPU, scaled, collision shapes, renders), from the
    # Workers page's "Build 3D objects". Main lane, and its worker holds the GPU slot: it runs only when the GPU is free.
    "twin_objects": dict(argv=[str(HERE / "cpu_worker.py")], cwd=HERE, prefix="twin-objects/{id}",
                         status_key="state", cancel_marker=False, timeout=14400, env={}, extra=[]),
    "worker_twin": dict(argv=[str(HERE / "cpu_worker.py")], cwd=HERE, prefix="worker-twins/{id}",
                        status_key="state", cancel_marker=False, timeout=14400, env={}, extra=[], side=True),
}

# ponytail: GPU_SLOTS runner threads, one job on the GPU at a time (startable(), GPU_LOCK), and one side runner for the
# quick CPU kinds (KINDS side=True: worker_twin), which run beside them. Run one
# server per GPU, pinned with CUDA_VISIBLE_DEVICES; add per-GPU queues only if a box must serve several GPUs from one URL.
# ponytail: jobs live in memory plus their files; a restart forgets preparing/queued/running jobs (files stay)
# and reloads finished ones from their files (restore_jobs), so a restart never hides a run.
# A job's phase goes preparing (capture jobs only: its import is running) -> queued -> running -> finished.
jobs: dict[str, dict] = {}
pending: deque[str] = deque()
cond = threading.Condition()
# Capture imports waiting for an importer thread: (job, capture_id, options). It is a queue of its
# own, so importers never wait on `cond` and never take the GPU runner's notify().
imports: queue.Queue = queue.Queue()


def _load_spatial_schema():
    """spatial/service/schema.py needs only pydantic; use it when this Python has pydantic."""
    spec = importlib.util.spec_from_file_location("spatial_schema", SPATIAL / "schema.py")
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except ImportError:
        return None
    return module


schema = _load_spatial_schema()


def blob(name: str):
    return localgcs.Client().bucket(BUCKET).blob(name)


def prefix_of(job: dict) -> str:
    return KINDS[job["kind"]]["prefix"].format(id=job["id"])


def read_status(job: dict):
    try:
        return json.loads(blob(f"{prefix_of(job)}/status.json").download_as_text())
    # OSError beyond NotFound: Windows refuses to open a file in the instant a worker replaces it;
    # the next poll reads it. Linux never raises it here.
    except (OSError, ValueError):
        return None


def write_status(job: dict, state: str, message: str, **extra) -> None:
    key = KINDS[job["kind"]]["status_key"]
    blob(f"{prefix_of(job)}/status.json").upload_from_string(
        json.dumps({"job_id": job["id"], key: state, "progress": 100, "message": message, **extra}))


def prepare(kind: str, job_id: str, request: dict, files: dict[str, bytes]):
    """Lay out the request file and uploads the way the cloud controller did. Returns (kind, writes)."""
    if files and kind not in ("spatial", "worldgen", "object"):
        raise ApiError(400, f"{kind} jobs take no files")
    now = time.time()
    if kind == "spatial":  # controller.py:134-159 (image_urls) and 205-256 (uploads)
        prefix = f"spatial-jobs/{job_id}"
        writes = {f"{prefix}/inputs/{name}": data for name, data in files.items()}
        given = request.get("image_urls", [])
        urls = (given if isinstance(given, list) else [given]) + [f"gs://{BUCKET}/{name}" for name in writes]
        # LiDAR fits skip DA3: up to this box's frames per scan (1000 on today's; schema.py allows 4000), DA3 100.
        cap = max(1000, LIMITS["fit_frames_cap"]) if request.get("geometry") == "lidar" else 100
        if not 1 <= len(urls) <= cap or not all(
                isinstance(url, str) and urlparse(url).scheme in ("https", "gs") and urlparse(url).netloc for url in urls):
            raise ApiError(400, f"give 1-{cap} images as files and/or https:// or gs:// image_urls")
        upload_fit = {"optimize_gaussians": True, "optimization_steps": 3000, "gaussian_use_original_images": True,
                      "gaussian_render_max_side": 960, "gaussian_max_gaussians": 500_000} if files else {}
        payload = {**upload_fit, "output_format": "splat", "confidence_percentile": 50.0, "max_points": 1_000_000,
                   **request, "image_urls": urls, "job_id": job_id}
        if schema:
            schema.ReconstructionRequest(**payload)
        return kind, {**writes, f"{prefix}/request.json": payload}
    if kind in ("cinematic", "framecrafter", "viewcrafter"):  # controller.py:162-202
        source = str(request.get("source_job_id", ""))
        if not JOB_RE.fullmatch(source):
            raise ApiError(400, "source_job_id must be the job id of a spatial reconstruction")
        try:
            source_request = json.loads(blob(f"spatial-jobs/{source}/request.json").download_as_text())
            source_status = json.loads(blob(f"spatial-jobs/{source}/status.json").download_as_text())
        except localgcs.NotFound:
            raise ApiError(404, "source reconstruction job not found") from None
        if source_status.get("state") != "complete":
            raise ApiError(409, "source reconstruction is not complete")
        urls = source_request.get("image_urls", [])
        if kind == "cinematic":  # the controller's own choice, controller.py:116-119
            kind = "framecrafter" if len(urls) >= 3 else "viewcrafter"
        if kind == "framecrafter" and len(urls) < 3:
            raise ApiError(409, "framecrafter needs a source reconstruction with at least 3 images")
        camera = {"preset": "orbit", "duration": 8, "focal_length": 35, "seed": 123, "fidelity": 0.75,
                  "resolution": "standard", **{k: v for k, v in request.items() if k != "source_job_id"}}
        if schema:
            schema.CinematicRequest(**camera)
        elif camera["preset"] not in ("orbit", "dolly", "crane", "drone"):
            raise ApiError(400, "preset must be orbit, dolly, crane or drone")
        payload = {"task": "generative_cinematic", "job_id": job_id, "source_job_id": source, "image_urls": urls,
                   "camera_path": camera, "confidence_percentile": source_request.get("confidence_percentile", 50.0),
                   "max_points": source_request.get("max_points", 1_000_000), "generator_backend": kind}
        return kind, {f"spatial-jobs/{job_id}/request.json": payload}
    if kind == "clean":  # spatial/service/clean_worker.py: world_clean.py on a finished spatial job
        source = str(request.get("source_job_id", ""))
        if not JOB_RE.fullmatch(source):
            raise ApiError(400, "source_job_id must be the job id of a finished spatial reconstruction")
        try:
            source_status = json.loads(blob(f"spatial-jobs/{source}/status.json").download_as_text())
        except localgcs.NotFound:
            raise ApiError(404, "world not found") from None
        if source_status.get("state") != "complete":
            raise ApiError(409, "the world is not finished yet")
        if not blob(f"spatial-jobs/{source}/scene-detail.ply").exists():
            raise ApiError(409, "this world has no detail mesh (scene-detail.ply), which the cleaner needs; "
                                "LiDAR captures make one by default")
        with cond:
            others = [job["id"] for job in jobs.values() if job["kind"] == "clean" and job["phase"] != "finished"]
        for other in others:
            with contextlib.suppress(OSError, ValueError):
                if json.loads(blob(f"clean-jobs/{other}/request.json").download_as_text()).get("source_job_id") == source:
                    raise ApiError(409, f"this world is already being cleaned (job {other})")
        payload = {"source_job_id": source, "remove_floor_reflections": bool(request.get("remove_floor_reflections")),
                   "job_id": job_id, "created_at": now}
        return kind, {f"clean-jobs/{job_id}/request.json": payload}
    if kind in ("twin_train", "twin_objects"):  # local/cpu_worker.py, on a finished worker twin
        twin = str(request.get("twin_job_id", ""))
        if not JOB_RE.fullmatch(twin):
            raise ApiError(400, "twin_job_id must be a worker twin job id")
        twin_json = blob(f"worker-twins/{twin}/worker_twin.json").path
        if not twin_json.is_file():
            raise ApiError(409, "that worker twin has no worker_twin.json yet (not finished, or failed)")
        twin_request = json.loads(blob(f"worker-twins/{twin}/request.json").path.read_text())
        segments = capture_import._dir(BUCKET, twin_request["capture_id"]) / "annotations" / "task_segments.json"
        segments = str(segments) if segments.is_file() else None  # what the worker does when (watched), if annotated
        if kind == "twin_objects":
            top = request.get("top", 4)
            if isinstance(top, bool) or not isinstance(top, int) or not 1 <= top <= 12:
                raise ApiError(400, "top: how many objects to build, 1 to 12")
            payload = {"tool": "twin_objects", "twin_job_id": twin, "twin_json": str(twin_json),
                       "mentra_root": twin_request["mentra_root"], "capture_id": twin_request["capture_id"], "top": top,
                       "segments": segments, "job_id": job_id, "created_at": now}
            return kind, {f"twin-objects/{job_id}/request.json": payload}
        # The newest finished "Build 3D objects" job for this twin, if any (never a path from the request).
        objects = None
        with cond:
            built = [(j.get("submitted_at") or 0, j["id"]) for j in jobs.values()
                     if j["kind"] == "twin_objects" and j["phase"] == "finished"]
        for _, other in sorted(built, reverse=True):
            manifest = blob(f"twin-objects/{other}/manifest.json").path
            with contextlib.suppress(OSError, ValueError):
                if manifest.is_file() and json.loads(blob(f"twin-objects/{other}/request.json").path.read_text()).get("twin_job_id") == twin:
                    objects = str(manifest.parent)
                    break
        # Each press improves on the last: resume from this twin's newest finished training run with a checkpoint,
        # unless the request asks to start fresh.
        resume = None
        if not request.get("fresh"):
            with cond:
                runs = [(j.get("submitted_at") or 0, j["id"]) for j in jobs.values() if j["kind"] == "twin_train" and j["phase"] == "finished"]
            for _, other in sorted(runs, reverse=True):
                checkpoint = blob(f"twin-train/{other}/checkpoint.pt").path
                with contextlib.suppress(OSError, ValueError):
                    if checkpoint.is_file() and json.loads(blob(f"twin-train/{other}/request.json").path.read_text()).get("twin_job_id") == twin:
                        resume = str(checkpoint.parent)
                        break
        minutes = request.get("minutes", 20)
        if isinstance(minutes, bool) or not isinstance(minutes, (int, float)) or not 1 <= minutes <= 180:
            raise ApiError(400, "minutes: the training time budget, 1 to 180 (the job's 4 h limit also covers up to 30 min waiting for the GPU)")
        stage = str(request.get("stage", "both"))
        if stage not in ("bc", "rl", "both"):
            raise ApiError(400, "stage: bc, rl or both")
        task = str(request.get("task") or "").strip()  # what the robot learns to do: given, else the recording's label
        if not task:
            with contextlib.suppress(OSError, ValueError, ApiError):
                task = str((capture_import.load(BUCKET, twin_request["capture_id"]).get("label") or {}).get("task") or "").strip()
        if len(task) > 200:
            raise ApiError(400, "task: at most 200 characters")
        payload = {"tool": "twin_train", "twin_job_id": twin, "twin_json": str(twin_json), "minutes": minutes, "stage": stage,
                   "task": task or "unlabeled", "objects": objects, "segments": segments, "resume": resume,
                   "job_id": job_id, "created_at": now}
        return kind, {f"twin-train/{job_id}/request.json": payload}
    if kind in ("export", "align", "worker_twin"):  # local/cpu_worker.py
        def recording(key):
            value = str(request.get(key, ""))
            if not JOB_RE.fullmatch(value):
                raise ApiError(400, f"{key} must be a capture id")
            record = capture_import.load(BUCKET, value)  # 404 for an unknown one
            return record, capture_import._dir(BUCKET, value)
        mentra = lambda record: (record.get("summary") or {}).get("source") == "mentra-live"
        if kind == "align":
            phone, phone_dir = recording("iphone_capture_id")
            glasses, glasses_dir = recording("mentra_capture_id")
            if not (phone.get("summary") or {}).get("has_depth") or mentra(phone):
                raise ApiError(409, "iphone_capture_id must be an iPhone recording with LiDAR depth")
            if not mentra(glasses):
                raise ApiError(409, "mentra_capture_id must be a Mentra glasses recording")
            payload = {"tool": "align", "iphone_capture_id": phone["capture_id"], "mentra_capture_id": glasses["capture_id"],
                       "iphone_root": str(capture_import.root_of(phone_dir / "bundle")),
                       "mentra_root": str(capture_import.root_of(glasses_dir / "bundle")), "job_id": job_id, "created_at": now}
            return kind, {f"align-jobs/{job_id}/request.json": payload}
        record, folder = recording("capture_id")
        if kind == "worker_twin":
            if not mentra(record):
                raise ApiError(409, "capture_id must be a Mentra glasses recording")
            height = request.get("height_m", 1.70)
            if isinstance(height, bool) or not isinstance(height, (int, float)) or not 1.2 <= height <= 2.2:
                raise ApiError(400, "height_m: the wearer's height in metres, 1.2 to 2.2")
            run_root = capture_import.root_of(folder / "bundle")
            payload = {"tool": "worker_twin", "capture_id": record["capture_id"], "mentra_root": str(run_root), "height_m": height,
                       "photo_root": run_root.relative_to(localgcs.Client().bucket(BUCKET).path).as_posix(),  # for /files/
                       "job_id": job_id, "created_at": now}
            return kind, {f"worker-twins/{job_id}/request.json": payload}
        name, task = str(request.get("dataset", "")), str(request.get("task") or (record.get("label") or {}).get("task") or "").strip()
        if not SAFE_NAME.fullmatch(name) or len(name) > 64:
            raise ApiError(400, "dataset must be a plain name: letters, digits, . _ - (at most 64)")
        if not 1 <= len(task) <= 200:
            raise ApiError(400, "task: say in words what the recording shows (1-200 characters)")
        seconds = request.get("seconds")
        if seconds is not None and not (isinstance(seconds, (int, float)) and 0 < seconds <= 36000):
            raise ApiError(400, "seconds must be a positive number")
        # Real captures and synthetic ones (test scenes) never share a dataset.
        made = "synthetic" if (record.get("summary") or {}).get("synthetic") else "real"
        dataset_dir = blob(f"datasets/{name}/dataset.json").path.parent
        existing = None
        with contextlib.suppress(OSError, ValueError):
            existing = json.loads((dataset_dir / "dataset.json").read_text()).get("kind")
        if existing and existing != made:
            raise ApiError(409, f"dataset {name} holds {existing} data; a {made} recording needs its own dataset")
        payload = {"tool": "export", "capture_id": record["capture_id"], "dataset": name, "task": task, "kind": made,
                   "device": "mentra" if mentra(record) else "iphone", "mentra_only": mentra(record),
                   "source": str(capture_import.root_of(folder / "bundle") if mentra(record) else folder),
                   "seconds": seconds, "dataset_dir": str(dataset_dir), "out": str(dataset_dir / "episodes" / job_id),
                   "job_id": job_id, "created_at": now}
        return kind, {f"export-jobs/{job_id}/request.json": payload}
    if kind == "panorama":  # hy_pano_app.py:51-56, 294-300
        prompt = request.get("prompt")
        if not isinstance(prompt, str) or not 3 <= len(prompt) <= 2000:
            raise ApiError(400, "prompt must be a string of 3-2000 characters")
        payload = {"seed": 0, "steps": 50, "detail_mode": "tangent", "candidate_count": 3, **request,
                   "job_id": job_id, "created_at": now}
        return kind, {f"jobs/{job_id}/request.json": payload}
    if kind == "worldgen":  # hy_pano_app.py:63-67, 349-353
        writes = {}
        if len(files) > 1:
            raise ApiError(400, "worldgen takes at most one panorama file")
        for name, data in files.items():  # an uploaded panorama goes where panorama jobs put theirs
            writes[f"panoramas/{job_id}-{name}"] = data
            request = {**request, "panorama_url": f"/outputs/{job_id}-{name}"}
        url = str(request.get("panorama_url", ""))
        if not re.fullmatch(r"/outputs/[A-Za-z0-9._-]+", url) or not (writes or blob("panoramas/" + url[9:]).exists()):
            raise ApiError(400, "panorama_url must be the /outputs/<name> image_url of a finished panorama job")
        payload = {"quality": "marble", "description": "", "scene_type": "indoor", **request,
                   "job_id": job_id, "created_at": now}
        return kind, {**writes, f"jobs/{job_id}/world-request.json": payload}
    if kind == "object":  # hy_pano_app.py:192-201, 391-412
        mode = request.get("mode")
        if mode not in ("text", "image", "scan"):
            raise ApiError(400, "mode must be text, image or scan")
        if mode == "text" and not isinstance(request.get("prompt"), str):
            raise ApiError(400, "text mode needs a prompt")
        if (mode == "image" and len(files) != 1) or (mode == "scan" and not files):
            raise ApiError(400, "image mode takes one file; scan mode takes photos or one video")
        payload = {"quality": "high", **request, "inputs": list(files), "job_id": job_id, "created_at": now}
        if mode == "text":
            payload["prompt"] = payload["prompt"][:1600]
        writes = {f"model-jobs/{job_id}/inputs/{name}": data for name, data in files.items()}
        return kind, {**writes, f"model-jobs/{job_id}/request.json": payload}


def submit(kind: str, body: dict) -> dict:
    if kind not in KINDS and kind != "cinematic":
        raise ApiError(404, f"unknown job kind; use one of: cinematic, {', '.join(KINDS)}")
    request, files = body.get("request", {}), body.get("files", {})
    if not isinstance(request, dict) or not isinstance(files, dict):
        raise ApiError(400, '"request" and "files" must be JSON objects')
    decoded = {}
    for name, data in files.items():
        if not SAFE_NAME.fullmatch(name) or not isinstance(data, str):
            raise ApiError(400, f"files must map plain basenames [A-Za-z0-9._-] to base64 strings: {name!r}")
        decoded[name] = base64.b64decode(data, validate=True)
    return enqueue(kind, request, decoded)


def write_inputs(kind: str, job_id: str, request: dict, files: dict[str, bytes]) -> str:
    """Write the job's request file and inputs to storage. Returns the kind it runs as."""
    kind, writes = prepare(kind, job_id, request, files)
    for name, value in writes.items():
        blob(name).upload_from_string(json.dumps(value) if isinstance(value, dict) else value)
    # What restore_jobs() needs after a restart: several kinds share one storage prefix.
    save_job_record(job_id, kind, submitted_at=time.time())
    return kind


def save_job_record(job_id: str, kind: str, **fields) -> None:
    """job.json: kind, owner server and (capture jobs) the import to redo, merged into what is there."""
    path = blob(f"{KINDS[kind]['prefix'].format(id=job_id)}/job.json")
    try:
        record = json.loads(path.download_as_text())
    except (localgcs.NotFound, OSError, ValueError):
        record = {}
    path.upload_from_string(json.dumps({**record, "kind": kind, "server": SERVER_ID, **fields}))


def restore_jobs() -> int:
    """After a restart: finished jobs (complete or error) come back listed and viewable; cancelled ones
    stay hidden (files untouched). Jobs this server had queued, importing or running when it stopped
    are queued again from their saved inputs (job.json "server" says whose they are: 8787 and 8788
    share /data, and the other server's jobs are left alone). Returns how many were restored."""
    root = localgcs.Client().bucket(BUCKET).path
    restored, requeued = 0, []
    for prefix in dict.fromkeys(spec["prefix"] for spec in KINDS.values()):
        for status_path in (root / prefix.split("/{id}")[0]).glob("*/status.json"):
            folder, job_id = status_path.parent, status_path.parent.name
            if not JOB_RE.fullmatch(job_id) or job_id in jobs:
                continue
            try:
                meta = json.loads((folder / "job.json").read_text())
            except (OSError, ValueError):
                meta = {}
            try:
                status = json.loads(status_path.read_text())
                request = json.loads((folder / "request.json").read_text()) if (folder / "request.json").is_file() else {}
            except (OSError, ValueError):
                continue
            kind = meta.get("kind") or guess_kind(prefix, request)
            if kind not in KINDS or KINDS[kind]["prefix"] != prefix:
                continue
            state = status.get(KINDS[kind]["status_key"])
            if state == "cancelled":
                continue
            if state not in TERMINAL:
                if meta.get("server") == SERVER_ID and (request or meta.get("capture_id")):
                    requeued.append((meta.get("submitted_at") or status_path.stat().st_mtime, job_id, kind, meta, request))
                continue
            submitted = meta.get("submitted_at") or ((folder / "request.json").stat().st_mtime
                                                     if (folder / "request.json").is_file() else status_path.stat().st_mtime)
            jobs[job_id] = {"id": job_id, "kind": kind, "phase": "finished", "proc": None, "cancel_at": None,
                            "submitted_at": submitted}
            restored += 1
    # Jobs that never wrote a status (queued, or still importing) have job.json but no status.json.
    for prefix in dict.fromkeys(spec["prefix"] for spec in KINDS.values()):
        for meta_path in (root / prefix.split("/{id}")[0]).glob("*/job.json"):
            folder, job_id = meta_path.parent, meta_path.parent.name
            if not JOB_RE.fullmatch(job_id) or job_id in jobs or (folder / "status.json").exists():
                continue
            try:
                meta = json.loads(meta_path.read_text())
                request = json.loads((folder / "request.json").read_text()) if (folder / "request.json").is_file() else {}
            except (OSError, ValueError):
                continue
            if meta.get("server") == SERVER_ID and meta.get("kind") in KINDS and (request or meta.get("capture_id")):
                requeued.append((meta.get("submitted_at") or meta_path.stat().st_mtime, job_id, meta["kind"], meta, request))
    for submitted, job_id, kind, meta, request in sorted(requeued, key=lambda item: item[0]):
        job = {"id": job_id, "kind": kind, "proc": None, "cancel_at": None, "submitted_at": submitted}
        if request:  # inputs are written: back in the GPU queue, in submission order
            job["phase"] = "queued"
            jobs[job_id] = job
            pending.append(job_id)
        else:  # the capture import never finished: redo it
            job.update(phase="preparing", message="Waiting for another capture import to finish")
            jobs[job_id] = job
            imports.put((job, meta["capture_id"], meta.get("options") or {}))
        restored += 1
    return restored


def guess_kind(prefix: str, request: dict) -> str:
    """Kind of a job written before job.json, from its storage prefix and request (prepare's payloads)."""
    if prefix.startswith("spatial-jobs"):
        if request.get("task") == "generative_cinematic":
            return "framecrafter" if len(request.get("image_urls") or []) >= 3 else "viewcrafter"
        return "spatial"
    if prefix.startswith("model-jobs"):
        return "object"
    if prefix.startswith("clean-jobs"):
        return "clean"
    if prefix.startswith(("export-jobs", "align-jobs")):
        return prefix.split("-")[0]
    if prefix.startswith("twin-train"):
        return "twin_train"
    if prefix.startswith("twin-objects"):
        return "twin_objects"
    if prefix.startswith("worker-twins"):
        return "worker_twin"
    return "worldgen" if "scene_type" in request else "panorama"


def enqueue(kind: str, request: dict, files: dict[str, bytes]) -> dict:
    job_id = uuid.uuid4().hex
    kind = write_inputs(kind, job_id, request, files)
    with cond:
        jobs[job_id] = {"id": job_id, "kind": kind, "phase": "queued", "proc": None, "cancel_at": None,
                        "submitted_at": time.time()}
        pending.append(job_id)
        cond.notify_all()  # both lanes' runners wait on cond: notify() could wake the wrong one
    return {"job_id": job_id, "kind": kind, "status_url": f"/jobs/{job_id}"}


def artifacts(job: dict) -> list[dict]:
    root = localgcs.Client().bucket(BUCKET).path
    spec = KINDS[job["kind"]]
    patterns = [spec["prefix"] + "/**/*", *spec["extra"]]
    paths = {path for pattern in patterns for path in root.glob(pattern.format(id=job["id"]))
             if path.is_file() and not path.name.startswith(".tmp-")
             and path.relative_to(root).as_posix() != f"{prefix_of(job)}/job.json"}  # bookkeeping, not output
    names = sorted(path.relative_to(root).as_posix() for path in paths)
    return [{"name": name, "url": "/files/" + quote(name), "bytes": (root / name).stat().st_size} for name in names]


def job_view(job_id: str, with_artifacts: bool = True) -> dict:
    with cond:
        job = jobs.get(job_id)
        if job is None:
            raise ApiError(404, "unknown job id (jobs are kept in memory until the server restarts)")
        phase = job["phase"]
        position = [i for i in pending if lane_of(jobs[i]) == lane_of(job)].index(job_id) if phase == "queued" else None
        # A preparing job has no status.json yet; the importer's note stands in for one.
        status = {"state": "preparing", "message": job["message"]} if phase == "preparing" else None
    if phase not in ("queued", "preparing"):
        status = read_status(job)
    state = (status or {}).get(KINDS[job["kind"]]["status_key"])
    view = {"job_id": job_id, "kind": job["kind"],
            "state": phase if phase != "finished" else state if state in TERMINAL else "error",
            "status": status, "submitted_at": job["submitted_at"]}
    if with_artifacts:
        view["artifacts"] = artifacts(job)
    if position is not None:
        view["queue_position"] = position
    return view


def job_list() -> list[dict]:
    # ponytail: reads every job's status.json per call; fine for the hundreds of jobs one GPU box runs
    # between restarts. Page it if the dashboard ever lists thousands.
    with cond:
        ids = sorted(jobs, key=lambda job_id: jobs[job_id]["submitted_at"], reverse=True)
    return [job_view(job_id, with_artifacts=False) for job_id in ids]


def cancel(job_id: str) -> dict:
    with cond:
        job = jobs.get(job_id)
        if job is None:
            raise ApiError(404, "unknown job id")
        if job["phase"] in ("queued", "preparing"):
            # A preparing job's import runs on to its end in the background; importer() then drops it.
            if job["phase"] == "queued":
                pending.remove(job_id)
            job["phase"] = "finished"
            write_status(job, "cancelled", "cancelled before it started")
            return {"job_id": job_id, "state": "cancelled"}
        if job["phase"] == "running":
            if job["cancel_at"] is None:
                polls = KINDS[job["kind"]]["cancel_marker"]
                if polls:  # same marker the cloud controller wrote (hy_pano_app.py:336, 369, 168)
                    blob(f"{prefix_of(job)}/cancel").upload_from_string("cancelled")
                job["cancel_at"] = time.monotonic() + (CANCEL_GRACE if polls else 0)
            return {"job_id": job_id, "state": "cancelling"}
    return {"job_id": job_id, "state": job_view(job_id)["state"]}


def stop(proc: subprocess.Popen) -> None:
    """SIGTERM the worker's process group, then SIGKILL after KILL_GRACE."""
    def send(sig):
        with contextlib.suppress(ProcessLookupError):
            if os.name == "posix":
                os.killpg(proc.pid, sig)  # whole group: cinematic workers spawn DA3/ViewCrafter children
            else:
                proc.terminate()
    send(signal.SIGTERM)
    try:
        proc.wait(timeout=KILL_GRACE)
    except subprocess.TimeoutExpired:
        send(getattr(signal, "SIGKILL", signal.SIGTERM))
        proc.wait()


SUSPEND_GAP_S = 30.0  # the wait loop wakes every second; a longer gap means the host was suspended
# A worker that changes neither its log nor its status for this long is hung and is stopped (0 = never).
# The longest quiet phase measured is about 20 min (detail mesh of an 879-frame scan); the fit reports every 30 s.
STALL_S = float(os.environ.get("AUGUR_STALL_S", 3600))


def signs_of_life(job: dict, log: Path) -> list:
    """Size and time of the worker's log and status file: a working worker changes one of them."""
    signs = []
    for path in (log, blob(f"{prefix_of(job)}/status.json").path):
        try:
            stat = path.stat()
            signs.append((stat.st_size, stat.st_mtime_ns))
        except OSError:
            signs.append(None)
    return signs


def doing(job: dict) -> str:
    """For an error reason: what the worker last said it was doing."""
    message = (read_status(job) or {}).get("message")
    return f" during '{message}'" if message else ""


# ponytail: flat 12 h floor because a browser tab can hold the GPU and slow a fit about 5x (2026-11-11:
# three fits timed out at 11202 s near step 9000 of 17960). Scale by measured steps/s if hung jobs matter.
SPATIAL_MIN_TIMEOUT = 43200


def planned_timeout(job: dict, spec: dict) -> float:
    """A spatial job's timeout grows with its planned work (frames x steps, hardware.spatial_timeout_s;
    never under 3600 s); every other kind keeps its fixed one."""
    if job["kind"] != "spatial":
        return spec["timeout"]
    try:
        return max(SPATIAL_MIN_TIMEOUT, hardware.spatial_timeout_s(json.loads(blob(f"{prefix_of(job)}/request.json").download_as_text()), LIMITS))
    except (OSError, ValueError, TypeError, AttributeError):  # unreadable request: the worker fails on it anyway
        return spec["timeout"]


def run(job: dict) -> None:
    kind, spec = job["kind"], KINDS[job["kind"]]
    upper = kind.upper()
    env = {**spec["env"], **os.environ, "JOB_ID": job["id"], "GCS_BUCKET": BUCKET, "PYTHONUNBUFFERED": "1",
           "PYTHONPATH": os.pathsep.join(filter(None, [str(HERE), os.environ.get(f"AUGUR_PYTHONPATH_{upper}")]))}
    env.pop("AUGUR_API_KEY", None)
    shares = spec.get("gpu_lock") and GPU_SLOTS > 1
    if shares:
        env["AUGUR_GPU_LOCK"] = str(GPU_LOCK)
    else:  # runs alone; a worker.py it starts itself (framecrafter, viewcrafter) must not wait for a lock
        env.pop("AUGUR_GPU_LOCK", None)
    argv =[os.environ.get(f"AUGUR_PYTHON_{upper}", sys.executable), *spec["argv"]]
    timeout = float(os.environ.get(f"AUGUR_TIMEOUT_{upper}") or planned_timeout(job, spec))
    log = blob(f"{prefix_of(job)}/worker.log").path
    code = reason = None
    try:
        log.parent.mkdir(parents=True, exist_ok=True)
        with open(log, "wb") as out:
            proc = subprocess.Popen(argv, cwd=spec["cwd"], env=env, stdin=subprocess.DEVNULL, stdout=out,
                                    stderr=subprocess.STDOUT, start_new_session=True)
    except OSError as error:
        reason = f"worker failed to start: {error}"
    else:
        with cond:
            job["proc"] = proc
        deadline = time.monotonic() + timeout
        last = moved = time.monotonic()
        seen = None
        while code is None:
            try:
                code = proc.wait(timeout=1)
            except subprocess.TimeoutExpired:
                now = time.monotonic()
                # Neither counts against the timeout: the machine slept (laptop lid), or the worker is
                # prepared and waiting for another job to leave the GPU (status gpu_wait).
                paused = now - last > SUSPEND_GAP_S or (shares and (read_status(job) or {}).get("gpu_wait"))
                if paused:
                    deadline += now - last
                last = now
                signs = signs_of_life(job, log)
                if paused or signs != seen:
                    seen, moved = signs, now
                if now > deadline:
                    reason = f"timed out after {timeout:.0f} s{doing(job)}; see worker.log"
                elif STALL_S and now - moved > STALL_S:
                    reason = f"stalled: no log or status output for {STALL_S / 60:.0f} min{doing(job)}; see worker.log"
                elif job["cancel_at"] is not None and now > job["cancel_at"]:
                    reason = "cancelled"
                else:
                    continue
                stop(proc)
                code = proc.returncode
    # Every finished job ends with a terminal status.json, like the startup scripts' error traps.
    if (read_status(job) or {}).get(spec["status_key"]) not in TERMINAL:
        if job["cancel_at"] is not None and reason in (None, "cancelled"):
            write_status(job, "cancelled", "cancelled by request")
        else:
            write_status(job, "error", reason or f"worker exited with code {code} without a final status; see worker.log")


def gpu_lock_free() -> bool:
    """Nothing outside the queue holds GPU_LOCK right now: robot_camera.py renders take it between jobs."""
    try:
        import fcntl
        with open(GPU_LOCK, "a") as handle:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            fcntl.flock(handle, fcntl.LOCK_UN)
        return True
    except BlockingIOError:
        return False
    except (ImportError, OSError):  # no flock here (Windows) or no lock file: nothing to wait for
        return True


def lane_of(job: dict) -> str:
    """"side" for the quick CPU kinds (KINDS side=True), which run beside the GPU queue; else "gpu"."""
    return "side" if KINDS[job["kind"]].get("side") else "gpu"


def startable(lane: str = "gpu") -> str | None:
    """(Under cond.) The id of the job this lane may start now, or None. "gpu": the lane's head may start when
    nothing of the lane runs, or it and every running job take the GPU lock themselves and a slot is free;
    first in, first out, the head is never passed; a head that does not take the lock also waits while someone
    else holds it (a robot-camera render). "side": one quick CPU job at a time, whatever the GPU lane runs."""
    waiting = [job_id for job_id in pending if lane_of(jobs[job_id]) == lane]
    if not waiting:
        return None
    running = [job for job in jobs.values() if job["phase"] == "running" and lane_of(job) == lane]
    if lane == "side":
        return None if running else waiting[0]
    head = jobs[waiting[0]]
    shares = [KINDS[job["kind"]].get("gpu_lock") for job in running + [head]]
    if not running and not KINDS[head["kind"]].get("gpu_lock") and not gpu_lock_free():
        return None
    return waiting[0] if not running or (len(running) < GPU_SLOTS and all(shares)) else None


def runner(lane: str = "gpu") -> None:
    while True:
        with cond:
            while (job_id := startable(lane)) is None:
                cond.wait(30)  # also re-check on a timer: a render's GPU lock lets go without a notify
            pending.remove(job_id)
            job = jobs[job_id]
            job["phase"] = "running"
        try:
            run(job)
        except Exception:
            traceback.print_exc()  # keep the queue moving; job_view reports a non-terminal job as error
        with cond:
            job["phase"] = "finished"
            cond.notify_all()  # a slot is free: the other runners re-check the head


def stop_running() -> None:
    with cond:
        procs = [job["proc"] for job in jobs.values() if job["phase"] == "running" and job["proc"]]
    for proc in procs:
        stop(proc)


def health() -> dict:
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"],
                             capture_output=True, text=True, timeout=10, check=True).stdout
        gpus = [dict(zip(("name", "memory_total"), (part.strip() for part in line.rsplit(",", 1))))
                for line in out.splitlines() if line.strip()]
    except (OSError, subprocess.SubprocessError):
        gpus = []
    with cond:
        running = [{"job_id": job["id"], "kind": job["kind"]} for job in jobs.values() if job["phase"] == "running"]
        running.sort(key=lambda job: KINDS[job["kind"]].get("side", False))  # the GPU lane's job first
        return {"status": "ok", "auth": bool(API_KEY), "gpus": gpus, "queue_length": len(pending), "running": running[0] if running else None,
                # Imports in progress are work too: anything about to restart the server must wait for them.
                "preparing": sum(job["phase"] == "preparing" for job in jobs.values())}


ROBOTS_DIR = Path(os.environ.get("AUGUR_ROBOTS_DIR") or "/mnt/models/robots")  # robot_sim.py's models; web/ has the GLBs
ROBOT_ID = re.compile(r"[a-z0-9_]{1,32}")
ROBOT_SIM_TIMEOUT = float(os.environ.get("AUGUR_ROBOT_SIM_TIMEOUT", 900))
_robot_sim_lock = threading.Lock()  # ponytail: one robot simulation at a time keeps the CPU free for the GPU jobs' prep


def robot_sim(job_id: str, body: dict) -> dict:
    """POST /jobs/<id>/robot_sim: run spatial/service/robot_sim.py on a finished spatial job's scene, on the
    CPU (CUDA_VISIBLE_DEVICES empty, nice 10) in the models venv, and return its outcome. Outputs land in
    spatial-jobs/<id>/robot_sim/<run>/ (rollout.json, outcome.json, scene.xml, scene.hfield)."""
    view = job_view(job_id, with_artifacts=False)
    if view["kind"] != "spatial" or view["state"] != "complete":
        raise ApiError(409, "robot_sim needs a finished spatial job")
    try:
        robot = str(body.get("robot", "k1"))
        spawn = [0.0, 0.0, 0.0] if body.get("follow") is True and "spawn" not in body else [float(v) for v in body["spawn"]]
        yaw = float(body.get("yaw", 0.0))
        cmd = body.get("cmd") or {}
        vx, wz = float(cmd.get("vx", 0.5)), float(cmd.get("wz", 0.0))
        seconds = float(body.get("seconds", 10.0))
        goal = None if body.get("goal") is None else [float(v) for v in body["goal"]]
        follow = body.get("follow") is True  # walk the recording's own route (robot_sim.py --follow)
    except (KeyError, TypeError, ValueError) as error:
        raise ApiError(400, f"invalid robot_sim request: {type(error).__name__}: {error}") from None
    if not ROBOT_ID.fullmatch(robot) or len(spawn) != 3 or not all(map(math.isfinite, [*spawn, yaw, vx, wz, seconds])):
        raise ApiError(400, "robot must be a robot id from GET /robots; spawn [x, y, z], yaw, cmd.vx, cmd.wz finite numbers")
    if goal is not None and (len(goal) != 3 or not all(map(math.isfinite, goal))):
        raise ApiError(400, "goal must be [x, y, z], finite numbers (a point on the floor, the job's world frame)")
    if not 0 < seconds <= (120 if follow else 60) or abs(vx) > 2 or abs(wz) > 2:
        raise ApiError(400, "seconds must be in (0, 60] (120 when following a route), |cmd.vx| <= 2 m/s, |cmd.wz| <= 2 rad/s")
    run = f"{time.strftime('%Y%m%d-%H%M%S')}-{robot}-{uuid.uuid4().hex[:6]}"
    folder = f"spatial-jobs/{job_id}"
    out = blob(f"{folder}/robot_sim/{run}").path
    python = os.environ.get("AUGUR_PYTHON_ROBOT_SIM") or os.environ.get("AUGUR_PYTHON_SPATIAL") or sys.executable
    argv = [python, str(SPATIAL / "robot_sim.py"), str(blob(folder).path), "--robot", robot,
            *([] if follow and "spawn" not in body else ["--spawn", *map(str, spawn)]), *(["--follow"] if follow else []), "--yaw", str(yaw), "--vx", str(vx), "--wz", str(wz), "--seconds", str(seconds), "--out", str(out)]
    if goal is not None:
        argv += ["--goal", *map(str, goal)]
    env = {**os.environ, "CUDA_VISIBLE_DEVICES": "", "AUGUR_ROBOTS_DIR": str(ROBOTS_DIR), "PYTHONUNBUFFERED": "1",
           "OMP_NUM_THREADS": "2", "PYTHONPATH": str(SPATIAL)}
    env.pop("AUGUR_API_KEY", None)
    if not _robot_sim_lock.acquire(blocking=False):
        raise ApiError(409, "a robot simulation is already running; try again when it finishes")
    try:
        out.mkdir(parents=True, exist_ok=True)
        with open(out / "robot_sim.log", "wb") as log:
            proc = subprocess.run(argv, cwd=SPATIAL, env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                                  timeout=ROBOT_SIM_TIMEOUT, start_new_session=True)
    except subprocess.TimeoutExpired:
        raise ApiError(504, f"robot_sim timed out after {ROBOT_SIM_TIMEOUT:.0f} s; see robot_sim/{run}/robot_sim.log") from None
    finally:
        _robot_sim_lock.release()
    if proc.returncode != 0 or not (out / "outcome.json").is_file():
        tail = (out / "robot_sim.log").read_text(errors="replace").strip().splitlines()[-1:] or ["no output"]
        raise ApiError(500, f"robot_sim failed (exit {proc.returncode}): {tail[0][:300]}")
    files = {name: "/files/" + quote(f"{folder}/robot_sim/{run}/{name}") for name in ("rollout.json", "outcome.json", "scene.xml", "robot_sim.log")}
    return {"run": run, "outcome": json.loads((out / "outcome.json").read_text()), "files": files}


OBJECT_ID = re.compile(r"[0-9a-f]{32}")
DATASET_NAME = re.compile(r"[a-z0-9][a-z0-9_-]{0,47}")


def assets() -> list[dict]:
    """GET /assets: generated objects to place in a world (finished object jobs' GLBs in model-delivery/<id>/),
    newest first. Synthetic: text or image -> FLUX.1-schnell / RMBG-2.0 / TRELLIS.2 (spatial/service/assets.py).
    assets-catalogue.json (written when the robot session submits them) adds what each one is: kind ("table", or
    an assets.CATALOGUE kind), real size (longest_m or size_m), mass_kg and whether the gripper can pick it."""
    catalogue = {}
    with contextlib.suppress(OSError, ValueError):
        catalogue = json.loads(blob("assets-catalogue.json").path.read_text())
    catalogue = catalogue if isinstance(catalogue, dict) else {}
    found = []
    for glb in blob("model-delivery/x").path.parent.glob("*/*.glb"):
        if not OBJECT_ID.fullmatch(glb.parent.name):
            continue
        request = {}
        with contextlib.suppress(OSError, ValueError):
            request = json.loads(blob(f"model-jobs/{glb.parent.name}/request.json").path.read_text())
        stat = glb.stat()
        about = catalogue.get(glb.parent.name) if isinstance(catalogue.get(glb.parent.name), dict) else {}
        found.append({"id": glb.parent.name, "prompt": request.get("prompt") or "", "mode": request.get("mode"),
                      "glb": "/files/" + quote(f"model-delivery/{glb.parent.name}/{glb.name}"), "bytes": stat.st_size,
                      "created_at": stat.st_mtime, "synthetic": True,
                      **{k: about[k] for k in ("kind", "longest_m", "size_m", "mass_kg", "pick", "lie_flat") if k in about}})
    return sorted(found, key=lambda item: item["created_at"], reverse=True)


def robot_task(job_id: str, body: dict) -> dict:
    """POST /jobs/<id>/robot_task {plan, prompt?, dataset?}: run spatial/service/robot_task.py (a plan of steps: go,
    face, pick, place, release, grip, wait, with props, generated assets and objects; see its docstring) in a
    finished spatial job's scene, on the CPU like robot_sim, and return the outcome and the rollout's URL. The
    plan's world is always this job, and its assets are object job ids. With "dataset" (a name) and "prompt", the
    episode is added to robot-datasets/<name> (robot_dataset.py add; the head video renders later, under the GPU
    lock); otherwise it lands in spatial-jobs/<id>/robot_task/<run>/.
    ponytail: like robot_sim, the request holds its HTTP thread for the whole run (up to ROBOT_SIM_TIMEOUT) and the
    shared lock allows one simulation at a time; a job (submit, then poll) when more than one person uses it."""
    view = job_view(job_id, with_artifacts=False)
    if view["kind"] != "spatial" or view["state"] != "complete":
        raise ApiError(409, "robot_task needs a finished spatial job")
    plan, prompt, dataset = body.get("plan"), body.get("prompt"), body.get("dataset")
    if not isinstance(plan, dict) or not ROBOT_ID.fullmatch(str(plan.get("robot", ""))):
        raise ApiError(400, "plan: an object with a robot id from GET /robots (robot_task.py's plan format)")
    objects, steps = plan.get("objects") or [], plan.get("steps")
    if not isinstance(objects, list) or not isinstance(steps, list) or len(objects) > 40 or not 0 < len(steps) <= 60:
        raise ApiError(400, "plan: up to 40 objects and 1 to 60 steps")
    if not all(isinstance(item, dict) and (item.get("asset") is None or OBJECT_ID.fullmatch(str(item["asset"]))) for item in objects):
        raise ApiError(400, "plan objects: each an object; an asset is an object job id from GET /assets")
    if dataset is not None and (not DATASET_NAME.fullmatch(str(dataset)) or not isinstance(prompt, str) or not 0 < len(prompt.strip()) <= 300):
        raise ApiError(400, "dataset: a name (a-z, 0-9, - and _, up to 48 characters) and a prompt of up to 300 characters")
    folder = f"spatial-jobs/{job_id}"
    run = f"{time.strftime('%Y%m%d-%H%M%S')}-{plan['robot']}-{uuid.uuid4().hex[:6]}"
    out = blob(f"{folder}/robot_task/{run}").path
    out.mkdir(parents=True, exist_ok=True)
    (out / "plan.json").write_text(json.dumps({**plan, "job": str(blob(folder).path)}, indent=2))
    python = os.environ.get("AUGUR_PYTHON_ROBOT_SIM") or os.environ.get("AUGUR_PYTHON_SPATIAL") or sys.executable
    if dataset is None:
        argv = [python, str(SPATIAL / "robot_task.py"), str(out / "plan.json"), "--out", str(out)]
    else:
        target = blob(f"robot-datasets/{dataset}").path
        argv = [python, str(SPATIAL / "robot_dataset.py"), "add", str(target), "--prompt", prompt.strip(), "--plan",
                str(out / "plan.json"), "--labelled-by", "a person, by clicking tasks in the dashboard's robot panel"]
        before = {p.name for p in (target / "raw").iterdir()} if (target / "raw").is_dir() else set()
    env = {**os.environ, "CUDA_VISIBLE_DEVICES": "", "AUGUR_ROBOTS_DIR": str(ROBOTS_DIR), "PYTHONUNBUFFERED": "1",
           "OMP_NUM_THREADS": "2", "PYTHONPATH": str(SPATIAL)}
    env.pop("AUGUR_API_KEY", None)
    if not _robot_sim_lock.acquire(blocking=False):
        raise ApiError(409, "a robot simulation is already running; try again when it finishes")
    try:
        with open(out / "robot_task.log", "wb") as log:
            proc = subprocess.run(argv, cwd=SPATIAL, env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                                  timeout=ROBOT_SIM_TIMEOUT, start_new_session=True)
    except subprocess.TimeoutExpired:
        raise ApiError(504, f"robot_task timed out after {ROBOT_SIM_TIMEOUT:.0f} s; see robot_task/{run}/robot_task.log") from None
    finally:
        _robot_sim_lock.release()
    where, episode = f"{folder}/robot_task/{run}", None
    if dataset is not None and proc.returncode == 0:
        added = sorted({p.name for p in (target / "raw").iterdir()} - before) if (target / "raw").is_dir() else []
        episode = added[-1] if added else None
        where = f"robot-datasets/{dataset}/raw/{episode}"
    if proc.returncode != 0 or not blob(f"{where}/outcome.json").path.is_file():
        tail = (out / "robot_task.log").read_text(errors="replace").strip().splitlines()[-1:] or ["no output"]
        raise ApiError(400 if "Error" in tail[0] else 500, f"robot_task failed (exit {proc.returncode}): {tail[0][:300]}")
    files = {name: "/files/" + quote(f"{where}/{name}") for name in ("rollout.json", "outcome.json")}
    files["robot_task.log"] = "/files/" + quote(f"{folder}/robot_task/{run}/robot_task.log")
    return {"run": run, "outcome": json.loads(blob(f"{where}/outcome.json").path.read_text()), "files": files,
            "dataset": None if dataset is None else {"name": dataset, "episode": episode, "video": "renders when the GPU is free"}}


def label_capture(capture_id: str, body: dict) -> dict:
    """POST /captures/<id>/label {task, tags}: what the recording shows, kept in its capture.json ("label").
    The label is the task text of the LeRobot episodes exported from it."""
    task, tags = body.get("task", ""), body.get("tags", [])
    if not isinstance(task, str) or len(task) > 200 or not isinstance(tags, list) or len(tags) > 20 \
            or not all(isinstance(tag, str) and 1 <= len(tag) <= 40 for tag in tags):
        raise ApiError(400, "task: text up to 200 characters; tags: up to 20 short strings")
    record = capture_import.load(BUCKET, capture_id)
    record["label"] = {"task": task.strip(), "tags": [tag.strip() for tag in tags], "labelled_at": time.time()}
    capture_import._save(BUCKET, record)
    return record


def datasets() -> list[dict]:
    """GET /datasets: every datasets/<name>/dataset.json (written by cpu_worker.py), newest first."""
    found = []
    for path in blob("datasets/x").path.parent.glob("*/dataset.json"):
        with contextlib.suppress(OSError, ValueError):
            found.append(json.loads(path.read_text()))
    return sorted(found, key=lambda item: item.get("created_at", 0), reverse=True)


def robots_file(name: str) -> Path:
    """GET /robots (robots.json) and /robots/<id>.glb from ROBOTS_DIR/web, nothing else."""
    path = ROBOTS_DIR / "web" / name
    if not (name == "robots.json" or (name.endswith(".glb") and ROBOT_ID.fullmatch(name[:-4]))) or not path.is_file():
        raise ApiError(404, "no such robot file; build them with spatial/service/robot_sim.py --build-web")
    return path


WORLDMODEL_FILES = (  # read by PhysicalWorldModel.__init__ and FrozenRound676EnsembleAdapter; not in the repo
    "build-round736-factorized-belief-value/training-result.json",
    "build-round741-distributional-tail/training-result.json",
    "build-round741-distributional-tail/hybrid-freeze.json",
    "build-round676-evaluation/evaluation-custody.json",
)
_world_model = None
_world_model_lock = threading.Lock()


def capture_spatial_job(capture_id: str, options: dict) -> dict:
    """Create a spatial job from an uploaded capture and return at once. An importer thread samples
    its photos (and ARKit poses), then queues it for the GPU like any other spatial job."""
    job_id = uuid.uuid4().hex
    capture_import.add_job(BUCKET, capture_id, job_id)  # 404 for an unknown capture, before any job exists
    options = capture_import.resolve_options(BUCKET, capture_id, options)  # env defaults fixed now, not at a requeue
    job = {"id": job_id, "kind": "spatial", "phase": "preparing", "proc": None, "cancel_at": None,
           "submitted_at": time.time(), "message": "Waiting for another capture import to finish"}
    save_job_record(job_id, "spatial", submitted_at=job["submitted_at"], capture_id=capture_id, options=options)
    with cond:
        jobs[job_id] = job
    imports.put((job, capture_id, options))
    return {"job_id": job_id, "kind": "spatial", "status_url": f"/jobs/{job_id}", "capture_id": capture_id,
            "state": "preparing"}


def importer() -> None:
    """Capture-import thread. The import (minutes of ffmpeg for a long 4K run) runs here, on the CPU,
    while the GPU runner works through other jobs; then the job joins the GPU queue."""
    while True:
        job, capture_id, options = imports.get()
        with cond:
            if job["phase"] != "preparing":
                continue  # cancelled while it waited for this thread
            job["message"] = "Importing the capture: choosing and decoding frames from its video"
        try:
            request, files, _ = capture_import.spatial_inputs(BUCKET, capture_id, options)
            with cond:
                if job["phase"] != "preparing":
                    continue  # cancelled during the import: its frames are dropped, it never queues
            write_inputs("spatial", job["id"], request, files)
            code = None
        except ApiError as error:  # the import's own code and message, as the HTTP reply had them
            code, message = error.code, str(error)
        except ValueError as error:  # mapped the way Handler.dispatch maps it
            code, message = 400, str(error)
        except Exception as error:
            traceback.print_exc()
            code, message = 500, f"capture import failed: {type(error).__name__}: {error}; see the server log"
        with cond:
            if job["phase"] != "preparing":
                continue  # cancelled while its inputs were being written
            if code is None:
                job["phase"] = "queued"
                pending.append(job["id"])
                cond.notify_all()  # both lanes' runners wait on cond: notify() could wake the wrong one
            else:
                job["phase"] = "finished"  # first: a finished job without a final status still reads as error
                with contextlib.suppress(OSError):  # keep this thread alive if storage itself fails
                    write_status(job, "error", message, code=code)


def decide(body: dict) -> dict:
    """CPU Physical World Model: PhysicalWorldModel().decide(state, history, candidate_actions, goal)."""
    global _world_model
    missing = [str(WORLDMODEL / name) for name in WORLDMODEL_FILES if not (WORLDMODEL / name).is_file()]
    if missing:
        raise ApiError(503, "world model trained artifacts are not installed (they are not in the repo); "
                            "missing: " + ", ".join(missing))
    # ponytail: one lock around load and inference; ~0.5M params on CPU, so serial calls are cheap.
    with _world_model_lock:
        if _world_model is None:
            try:
                if str(WORLDMODEL) not in sys.path:
                    sys.path.append(str(WORLDMODEL))  # it imports `src.*` and top-level round scripts
                from src.physical_world_model import PhysicalWorldModel
                _world_model = PhysicalWorldModel()
            except Exception as error:
                raise ApiError(503, f"world model cannot load: {type(error).__name__}: {error}") from None
        try:  # decide() turns the JSON lists into numpy arrays itself
            decision = _world_model.decide(body["state"], body["history"], body["candidate_actions"], body["goal"])
        except FileNotFoundError as error:
            raise ApiError(503, f"world model checkpoint missing: {error}") from None
        except (KeyError, TypeError, ValueError) as error:
            raise ApiError(400, f"invalid decide request: {type(error).__name__}: {error}") from None
    return dataclasses.asdict(decision)


class Handler(BaseHTTPRequestHandler):
    server_version = "augur"

    def do_GET(self):
        self.dispatch("GET")

    def do_POST(self):
        self.dispatch("POST")

    def do_PUT(self):
        self.close_connection = True  # an upload refused early leaves its body unread on the socket
        self.dispatch("PUT")

    def dispatch(self, method: str) -> None:
        path = urlparse(self.path).path
        try:
            if method == "GET" and path == "/health":
                return self.send_json(200, health())
            if method == "GET" and path == "/":  # the dashboard page; it sends the key itself on every call
                return self.send_page()
            if method == "GET" and path.startswith("/static/"):  # public page code: module imports carry no key
                return self.send_static(unquote(path[len("/static/"):]))
            if API_KEY and not hmac.compare_digest(self.headers.get("Authorization", "").encode(), f"Bearer {API_KEY}".encode()):
                raise ApiError(401, "missing or wrong Authorization: Bearer <AUGUR_API_KEY>")
            if method == "GET" and path.startswith("/files/"):
                return self.send_file(unquote(path[len("/files/"):]))
            if method == "GET" and (match := re.fullmatch(r"/jobs/([0-9a-f]{32})/viewer\.zip", path)):
                return self.send_viewer_zip(match[1])
            if method == "GET" and path == "/jobs":
                return self.send_json(200, {"jobs": job_list()})
            if method == "GET" and (match := re.fullmatch(r"/jobs/([0-9a-f]{32})", path)):
                return self.send_json(200, job_view(match[1]))
            if method == "POST" and (match := re.fullmatch(r"/jobs/([0-9a-f]{32})/cancel", path)):
                return self.send_json(200, cancel(match[1]))
            if method == "POST" and (match := re.fullmatch(r"/jobs/([a-z_]+)", path)):
                return self.send_json(202, submit(match[1], self.read_json()))
            if method == "PUT" and (match := re.fullmatch(r"/uploads/([0-9a-f]{32})/([^/]+)", path)):
                return self.send_json(201, self.receive_upload(match[1], unquote(match[2])))
            if method == "PUT" and (match := re.fullmatch(r"/captures/([^/]+)", path)):
                return self.send_json(201, self.receive_capture(unquote(match[1])))
            if method == "GET" and path == "/captures":
                return self.send_json(200, {"captures": capture_import.list_all(BUCKET)})
            if method == "POST" and (match := re.fullmatch(r"/captures/([0-9a-f]{32})/label", path)):
                return self.send_json(200, label_capture(match[1], self.read_json()))
            if method == "GET" and path == "/datasets":
                return self.send_json(200, {"datasets": datasets()})
            if method == "GET" and (match := re.fullmatch(r"/captures/([0-9a-f]{32})", path)):
                return self.send_json(200, capture_import.load(BUCKET, match[1]))
            if method == "POST" and (match := re.fullmatch(r"/captures/([0-9a-f]{32})/jobs/spatial", path)):
                return self.send_json(202, capture_spatial_job(match[1], self.read_json()))
            if method == "POST" and (match := re.fullmatch(r"/jobs/([0-9a-f]{32})/robot_sim", path)):
                return self.send_json(200, robot_sim(match[1], self.read_json()))
            if method == "POST" and (match := re.fullmatch(r"/jobs/([0-9a-f]{32})/robot_task", path)):
                return self.send_json(200, robot_task(match[1], self.read_json()))
            if method == "GET" and path == "/assets":
                return self.send_json(200, {"assets": assets()})
            if method == "GET" and path == "/robots":
                return self.send_bytes(robots_file("robots.json").read_bytes(), "application/json")
            if method == "GET" and (match := re.fullmatch(r"/robots/([^/]+)", path)):
                return self.send_bytes(robots_file(unquote(match[1])).read_bytes(), "model/gltf-binary")
            if method == "POST" and path == "/decide":
                return self.send_json(200, decide(self.read_json()))
            raise ApiError(404, "no such endpoint")
        except ApiError as error:
            self.send_json(error.code, {"error": str(error)})
        except ValueError as error:  # bad JSON/base64, schema violations, names that escape storage
            self.send_json(400, {"error": str(error)})
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception:
            traceback.print_exc()
            self.send_json(500, {"error": "internal server error; see server log"})

    def receive_capture(self, name: str) -> dict:
        """PUT /captures/<name>: the raw zip is the body, streamed to disk (never held in memory)."""
        if not SAFE_NAME.fullmatch(name):
            raise ApiError(400, "capture name must be a plain file name [A-Za-z0-9._-], e.g. the run folder's zip")
        if self.headers.get("Transfer-Encoding") or not (self.headers.get("Content-Length") or "").isdigit():
            raise ApiError(411, "send the zip with a Content-Length (chunked uploads are not supported)")
        return capture_import.receive(BUCKET, name, self.rfile, int(self.headers["Content-Length"]))

    def receive_upload(self, batch: str, name: str) -> dict:
        """PUT /uploads/<batch>/<name>: one photo streamed to disk, so a 100-photo job never has to fit in
        one JSON body. Returns the gs:// URL to list in a spatial request's image_urls."""
        if not SAFE_NAME.fullmatch(name):
            raise ApiError(400, "file name must be a plain name [A-Za-z0-9._-]")
        if self.headers.get("Transfer-Encoding") or not (self.headers.get("Content-Length") or "").isdigit():
            raise ApiError(411, "send the file with a Content-Length (chunked uploads are not supported)")
        length = int(self.headers["Content-Length"])
        if length > MAX_UPLOAD:
            raise ApiError(413, f"file is over AUGUR_MAX_UPLOAD_BYTES ({MAX_UPLOAD})")
        target = blob(f"uploads/{batch}/{name}")
        target.path.parent.mkdir(parents=True, exist_ok=True)
        part = target.path.with_name(f".tmp-{uuid.uuid4().hex}")
        try:
            with open(part, "wb") as out:
                left = length
                while left:
                    chunk = self.rfile.read(min(1 << 20, left))
                    if not chunk:
                        raise ApiError(400, f"upload ended after {length - left} of {length} bytes")
                    out.write(chunk)
                    left -= len(chunk)
            os.replace(part, target.path)
        finally:
            part.unlink(missing_ok=True)
        return {"url": f"gs://{BUCKET}/uploads/{batch}/{name}", "bytes": length}

    def read_json(self) -> dict:
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY:
            raise ApiError(413, f"body is over AUGUR_MAX_BODY_BYTES ({MAX_BODY})")
        body = json.loads(self.rfile.read(max(length, 0)) or b"{}")
        if not isinstance(body, dict):
            raise ApiError(400, "body must be a JSON object")
        return body

    def send_json(self, code: int, value) -> None:
        data = json.dumps(value, default=lambda item: item.tolist()).encode()  # tolist: numpy from /decide
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def send_file(self, name: str) -> None:
        path = blob(name).path  # localgcs raises ValueError (-> 400) for names that escape storage
        if not path.is_file() or path.name.startswith(".tmp-"):
            raise ApiError(404, "no such file")
        # ponytail: whole-file responses only; add Range support if clients need video seeking.
        with path.open("rb") as stream:
            self.send_response(200)
            kind = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
            self.send_header("Content-Type", kind)
            self.send_header("X-Content-Type-Options", "nosniff")
            if kind == "image/svg+xml" or not kind.startswith(("image/", "video/", "text/plain", "application/json")):
                # Worker output is untrusted: never let a stored .html/.svg render on this origin.
                self.send_header("Content-Disposition", f'attachment; filename="{path.name}"')
            self.send_header("Content-Length", str(os.fstat(stream.fileno()).st_size))
            self.end_headers()
            shutil.copyfileobj(stream, self.wfile)


    def send_viewer_zip(self, job_id: str) -> None:
        """GET /jobs/<id>/viewer.zip: a spatial job's splat with the dashboard's own viewer, to open offline.
        Streamed (the splat can be hundreds of MB), so there is no Content-Length: the connection ends it."""
        folder = f"spatial-jobs/{job_id}"
        splat = next((blob(f"{folder}/{name}").path for name in ("scene-splat.ply", "scene.splat")
                      if blob(f"{folder}/{name}").path.is_file()), None)
        if splat is None:
            raise ApiError(404, "no splat for that job; viewer.zip is for finished spatial jobs")
        scene = {}
        for name in ("status.json", "reconstruction.json"):  # reconstruction.json wins where both have a field
            with contextlib.suppress(OSError, ValueError):
                scene.update(json.loads(blob(f"{folder}/{name}").path.read_text()))
        walk = None  # walk_path.json (the worker's smoothed walk), else the viewer's walk mode uses the cameras
        with contextlib.suppress(OSError, ValueError):
            walk = json.loads(blob(f"{folder}/walk_path.json").path.read_text())
        scene = {"splat": splat.name, "format": "ply" if splat.suffix == ".ply" else "splat", "job_id": job_id,
                 "viewer_camera": scene.get("viewer_camera"), "up": scene.get("up"),
                 "extrinsic": scene.get("extrinsic"), "walk_path": walk}  # walk mode's nodes (static/walk.js)
        top = f"augur-{job_id[:8]}"
        self.send_response(200)
        self.send_header("Content-Type", "application/zip")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Disposition", f'attachment; filename="{top}-viewer.zip"')
        self.end_headers()
        self.close_connection = True
        # wfile can't seek, so zipfile writes data descriptors after each entry; the splat is stored as is.
        with zipfile.ZipFile(self.wfile, "w", zipfile.ZIP_STORED) as archive:
            for name in OFFLINE_FILES:
                archive.write(OFFLINE / name, f"{top}/{name}", zipfile.ZIP_DEFLATED)
            for name in VIEWER_FILES:
                archive.write(STATIC / name, f"{top}/{name}", zipfile.ZIP_DEFLATED)
            archive.writestr(f"{top}/scene.json", json.dumps(scene, indent=2), zipfile.ZIP_DEFLATED)
            with splat.open("rb") as source, archive.open(f"{top}/{splat.name}", "w", force_zip64=True) as target:
                shutil.copyfileobj(source, target, 1 << 20)

    def send_page(self) -> None:
        self.send_bytes((HERE / "dashboard.html").read_bytes(), "text/html; charset=utf-8", PAGE_CSP)

    def send_static(self, name: str) -> None:
        """GET /static/<name>: a .js or .wasm file under local/static, nothing outside it."""
        root = STATIC.resolve()
        path = (root / name).resolve()  # resolves "..", symlinks and absolute names before the check
        if not path.is_relative_to(root) or path.suffix not in STATIC_TYPES or not path.is_file():
            raise ApiError(404, "no such file")
        self.send_bytes(path.read_bytes(), STATIC_TYPES[path.suffix])

    def send_bytes(self, data: bytes, kind: str, csp: str | None = None) -> None:
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("X-Content-Type-Options", "nosniff")
        if csp:
            self.send_header("Content-Security-Policy", csp)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def make_server(host: str, port: int) -> ThreadingHTTPServer:
    if not API_KEY:
        print("no AUGUR_API_KEY: every endpoint is open; keep the port bound to 127.0.0.1", flush=True)
    print(f"restored {restore_jobs()} jobs from storage (finished, and this server's unfinished ones requeued)", flush=True)
    for n in range(GPU_SLOTS):
        threading.Thread(target=runner, name=f"gpu-runner-{n}", daemon=True).start()
    threading.Thread(target=runner, args=("side",), name="side-runner", daemon=True).start()  # quick CPU kinds
    # ponytail: daemon threads; a server stop abandons an import mid-decode (its ffmpeg child runs
    # to its end on its own) and forgets preparing jobs, like queued ones.
    for n in range(IMPORT_WORKERS):
        threading.Thread(target=importer, name=f"capture-import-{n}", daemon=True).start()
    return ThreadingHTTPServer((host, port), Handler)


def main() -> None:
    httpd = make_server(os.environ.get("AUGUR_HOST", "127.0.0.1"), int(os.environ.get("AUGUR_PORT", "8787")))
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))  # so a service stop still reaches stop_running()
    host, port = httpd.server_address[:2]
    print(f"Augur job server on http://{host}:{port}, storage {os.environ['LOCAL_STORAGE_ROOT']}", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        stop_running()  # workers run in their own session, so they would otherwise outlive the server


if __name__ == "__main__":
    main()
