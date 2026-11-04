"""Local job server for the Augur GPU workers: one GPU, one job at a time, stdlib only.

The Sixthsense backend calls this over HTTP instead of the cloud controllers. Each job runs the
worker script unchanged as a subprocess with LOCAL_STORAGE_ROOT set, so its "GCS" reads and
writes land in a local directory through localgcs.py. Run: python local/server.py (set AUGUR_API_KEY
to require "Authorization: Bearer <key>" on everything but /health and the dashboard page).
"""
from __future__ import annotations

import base64
import contextlib
import dataclasses
import hmac
import importlib.util
import json
import mimetypes
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
import traceback
import uuid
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

BUCKET = "local"
API_KEY = os.environ.get("AUGUR_API_KEY", "").strip()
MAX_BODY = int(os.environ.get("AUGUR_MAX_BODY_BYTES", 256 * 1024 * 1024))
CANCEL_GRACE = float(os.environ.get("AUGUR_CANCEL_GRACE", 60))
KILL_GRACE = 60  # SIGTERM -> SIGKILL, like `timeout --kill-after=60s` in the startup scripts
JOB_RE = re.compile(r"[0-9a-f]{32}")
SAFE_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")
TERMINAL = {"complete", "error", "cancelled"}
mimetypes.add_type("model/gltf-binary", ".glb")
mimetypes.add_type("text/plain", ".log")

# How the cloud startup scripts launch each worker (README "Job kinds" has the file:line sources).
# argv follows the kind's python; status_key is the field the worker writes its state into;
# cancel_marker means the worker polls <prefix>/cancel; extra are artifact globs outside <prefix>.
# Model caches the startup scripts export (worker-startup.sh:29, object-startup.sh:7, ...). These are defaults:
# a variable set in the server's own environment wins, so one shared HF_HOME also works.
MODELS_CACHE = {"HF_HOME": "/mnt/models/huggingface", "TORCH_HOME": "/mnt/models/torch"}
KINDS = {
    "spatial": dict(argv=[str(SPATIAL / "worker.py")], cwd=SPATIAL, prefix="spatial-jobs/{id}",
                    status_key="state", cancel_marker=False, timeout=3600, env=MODELS_CACHE, extra=[]),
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
}

# ponytail: one runner thread = one GPU job at a time. Run one server per GPU, pinned with
# CUDA_VISIBLE_DEVICES; add per-GPU queues only if a box must serve several GPUs from one URL.
# ponytail: jobs live in memory plus their files; a restart forgets queued/running jobs (files stay).
jobs: dict[str, dict] = {}
pending: deque[str] = deque()
cond = threading.Condition()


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
    except (localgcs.NotFound, ValueError):
        return None


def write_status(job: dict, state: str, message: str) -> None:
    key = KINDS[job["kind"]]["status_key"]
    blob(f"{prefix_of(job)}/status.json").upload_from_string(
        json.dumps({"job_id": job["id"], key: state, "progress": 100, "message": message}))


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
        if not 1 <= len(urls) <= 100 or not all(
                isinstance(url, str) and urlparse(url).scheme in ("https", "gs") and urlparse(url).netloc for url in urls):
            raise ApiError(400, "give 1-100 images as files and/or https:// or gs:// image_urls")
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


def enqueue(kind: str, request: dict, files: dict[str, bytes]) -> dict:
    job_id = uuid.uuid4().hex
    kind, writes = prepare(kind, job_id, request, files)
    for name, value in writes.items():
        blob(name).upload_from_string(json.dumps(value) if isinstance(value, dict) else value)
    with cond:
        jobs[job_id] = {"id": job_id, "kind": kind, "phase": "queued", "proc": None, "cancel_at": None,
                        "submitted_at": time.time()}
        pending.append(job_id)
        cond.notify()
    return {"job_id": job_id, "kind": kind, "status_url": f"/jobs/{job_id}"}


def artifacts(job: dict) -> list[dict]:
    root = localgcs.Client().bucket(BUCKET).path
    spec = KINDS[job["kind"]]
    patterns = [spec["prefix"] + "/**/*", *spec["extra"]]
    paths = {path for pattern in patterns for path in root.glob(pattern.format(id=job["id"]))
             if path.is_file() and not path.name.startswith(".tmp-")}
    names = sorted(path.relative_to(root).as_posix() for path in paths)
    return [{"name": name, "url": "/files/" + quote(name), "bytes": (root / name).stat().st_size} for name in names]


def job_view(job_id: str, with_artifacts: bool = True) -> dict:
    with cond:
        job = jobs.get(job_id)
        if job is None:
            raise ApiError(404, "unknown job id (jobs are kept in memory until the server restarts)")
        phase = job["phase"]
        position = pending.index(job_id) if phase == "queued" else None
    status = None if phase == "queued" else read_status(job)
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


def run(job: dict) -> None:
    kind, spec = job["kind"], KINDS[job["kind"]]
    upper = kind.upper()
    env = {**spec["env"], **os.environ, "JOB_ID": job["id"], "GCS_BUCKET": BUCKET, "PYTHONUNBUFFERED": "1",
           "PYTHONPATH": os.pathsep.join(filter(None, [str(HERE), os.environ.get(f"AUGUR_PYTHONPATH_{upper}")]))}
    env.pop("AUGUR_API_KEY", None)
    argv = [os.environ.get(f"AUGUR_PYTHON_{upper}", sys.executable), *spec["argv"]]
    timeout = float(os.environ.get(f"AUGUR_TIMEOUT_{upper}", spec["timeout"]))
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
        while code is None:
            try:
                code = proc.wait(timeout=1)
            except subprocess.TimeoutExpired:
                now = time.monotonic()
                if now > deadline:
                    reason = f"timed out after {timeout:.0f} s; see worker.log"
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


def runner() -> None:
    while True:
        with cond:
            while not pending:
                cond.wait()
            job = jobs[pending.popleft()]
            job["phase"] = "running"
        try:
            run(job)
        except Exception:
            traceback.print_exc()  # keep the queue moving; job_view reports a non-terminal job as error
        with cond:
            job["phase"] = "finished"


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
        return {"status": "ok", "auth": bool(API_KEY), "gpus": gpus, "queue_length": len(pending), "running": running[0] if running else None}


WORLDMODEL_FILES = (  # read by PhysicalWorldModel.__init__ and FrozenRound676EnsembleAdapter; not in the repo
    "build-round736-factorized-belief-value/training-result.json",
    "build-round741-distributional-tail/training-result.json",
    "build-round741-distributional-tail/hybrid-freeze.json",
    "build-round676-evaluation/evaluation-custody.json",
)
_world_model = None
_world_model_lock = threading.Lock()


def capture_spatial_job(capture_id: str, options: dict) -> dict:
    """Sample photos (and ARKit poses) from an uploaded capture and queue an ordinary spatial job."""
    request, files, report = capture_import.spatial_inputs(BUCKET, capture_id, options)
    job = enqueue("spatial", request, files)
    capture_import.add_job(BUCKET, capture_id, job["job_id"])
    return {**job, "capture_id": capture_id, **report}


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
            if API_KEY and not hmac.compare_digest(self.headers.get("Authorization", "").encode(), f"Bearer {API_KEY}".encode()):
                raise ApiError(401, "missing or wrong Authorization: Bearer <AUGUR_API_KEY>")
            if method == "GET" and path.startswith("/files/"):
                return self.send_file(unquote(path[len("/files/"):]))
            if method == "GET" and path == "/jobs":
                return self.send_json(200, {"jobs": job_list()})
            if method == "GET" and (match := re.fullmatch(r"/jobs/([0-9a-f]{32})", path)):
                return self.send_json(200, job_view(match[1]))
            if method == "POST" and (match := re.fullmatch(r"/jobs/([0-9a-f]{32})/cancel", path)):
                return self.send_json(200, cancel(match[1]))
            if method == "POST" and (match := re.fullmatch(r"/jobs/([a-z]+)", path)):
                return self.send_json(202, submit(match[1], self.read_json()))
            if method == "PUT" and (match := re.fullmatch(r"/captures/([^/]+)", path)):
                return self.send_json(201, self.receive_capture(unquote(match[1])))
            if method == "GET" and path == "/captures":
                return self.send_json(200, {"captures": capture_import.list_all(BUCKET)})
            if method == "GET" and (match := re.fullmatch(r"/captures/([0-9a-f]{32})", path)):
                return self.send_json(200, capture_import.load(BUCKET, match[1]))
            if method == "POST" and (match := re.fullmatch(r"/captures/([0-9a-f]{32})/jobs/spatial", path)):
                return self.send_json(202, capture_spatial_job(match[1], self.read_json()))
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


    def send_page(self) -> None:
        data = (HERE / "dashboard.html").read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'self' 'unsafe-inline'; "
                         "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; "
                         "img-src 'self' blob:; media-src 'self' blob:; "
                         "connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def make_server(host: str, port: int) -> ThreadingHTTPServer:
    if not API_KEY:
        print("no AUGUR_API_KEY: every endpoint is open; keep the port bound to 127.0.0.1", flush=True)
    threading.Thread(target=runner, name="gpu-runner", daemon=True).start()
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
