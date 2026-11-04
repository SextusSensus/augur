import asyncio
import hashlib
import json
import os
import queue
import threading
import time
import uuid
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse, Response
from fastapi.staticfiles import StaticFiles
from google.api_core.exceptions import NotFound
from google.cloud import compute_v1, storage
from pydantic import BaseModel, Field
from service.prompt_director import direct_prompt

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = Path(os.getenv("OUTPUT_DIR", ROOT / "outputs"))
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

PROJECT_ID = os.getenv("GCP_PROJECT", "").strip()
WORKER_ZONE = os.getenv("WORKER_ZONE", "asia-southeast1-c").strip()
WORKER_TEMPLATE = os.getenv("WORKER_TEMPLATE", "qwen-360-worker-v1").strip()
WORKER_IMAGE = os.getenv("WORKER_IMAGE", "hy-pano-2-worker:latest").strip()
WORLD_WORKER_TEMPLATE = os.getenv("WORLD_WORKER_TEMPLATE", "worldgen-a100-v1").strip()
WORLD_WORKER_IMAGE = os.getenv("WORLD_WORKER_IMAGE", "host-venv").strip()
MODEL_WORKER_TEMPLATE = os.getenv("MODEL_WORKER_TEMPLATE", "aetheria-object-l4-v1").strip()
MODEL_TEXT_WORKER_TEMPLATE = os.getenv("MODEL_TEXT_WORKER_TEMPLATE", "aetheria-object-a100-v1").strip()
ARTIFACT_REGION = os.getenv("ARTIFACT_REGION", "asia-southeast1").strip()
GCS_BUCKET = os.getenv("GCS_BUCKET", "").strip()
POLL_SECONDS = float(os.getenv("JOB_POLL_SECONDS", "3"))
MAX_JOB_SECONDS = int(os.getenv("MAX_JOB_SECONDS", "10800"))

app = FastAPI(title="Aetheria Spatial Studio", version="4.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://playcanvas.com", "https://superspl.at"],
    allow_methods=["GET", "HEAD"],
    allow_headers=["*"],
)
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")

_jobs_lock = threading.Lock()
_jobs: dict[str, threading.Event] = {}
_model_jobs: dict[str, threading.Event] = {}


class GenerateRequest(BaseModel):
    prompt: str = Field(min_length=3, max_length=2000)
    seed: int = Field(default=0, ge=0, le=2**32 - 1)
    steps: int = Field(default=50, ge=30, le=70)
    detail_mode: str = Field(default="tangent", pattern="^(tangent|standard|native)$")
    candidate_count: int = Field(default=3, ge=2, le=4)


class PromptRequest(BaseModel):
    prompt: str = Field(min_length=3, max_length=2000)


class WorldBuildRequest(BaseModel):
    panorama_url: str = Field(pattern=r"^/outputs/[A-Za-z0-9._-]+$")
    quality: str = Field(default="marble", pattern="^(balanced|maximum|marble)$")
    description: str = Field(default="", max_length=2000)
    scene_type: str = Field(default="indoor", pattern="^(indoor|outdoor)$")


@app.post("/api/direct-prompt")
def direct_user_prompt(payload: PromptRequest):
    return direct_prompt(payload.prompt).json()


def event(kind: str, progress: int, message: str, **extra):
    return {"type": kind, "progress": progress, "message": message, **extra}


def bucket():
    if not GCS_BUCKET:
        raise RuntimeError("GCS_BUCKET is not configured")
    return storage.Client(project=PROJECT_ID or None).bucket(GCS_BUCKET)


def job_blob(job_id: str, name: str):
    return bucket().blob(f"jobs/{job_id}/{name}")


def instance_name(job_id: str):
    return f"hy-pano-{job_id[:18]}"


def world_instance_name(job_id: str):
    return f"hy-world-{job_id[:17]}"


def model_instance_name(job_id: str):
    return f"aetheria-object-{job_id[:14]}"


def model_blob(job_id: str, name: str):
    return bucket().blob(f"model-jobs/{job_id}/{name}")


def create_model_worker(job_id: str, template_name: str):
    template = compute_v1.InstanceTemplatesClient().get(project=PROJECT_ID, instance_template=template_name)
    startup_items = [item for item in list(template.properties.metadata.items or []) if item.key == "startup-script"]
    if not startup_items:
        raise RuntimeError(f"Object worker template {template_name!r} has no startup script")
    instance = compute_v1.Instance(name=model_instance_name(job_id), metadata=compute_v1.Metadata(items=startup_items + [
        compute_v1.Items(key="JOB_ID", value=job_id),
        compute_v1.Items(key="GCS_BUCKET", value=GCS_BUCKET),
    ]))
    compute_v1.InstancesClient().insert(request=compute_v1.InsertInstanceRequest(
        project=PROJECT_ID, zone=WORKER_ZONE, instance_resource=instance,
        source_instance_template=f"projects/{PROJECT_ID}/global/instanceTemplates/{template_name}",
    )).result(timeout=600)


def delete_model_worker(job_id: str):
    try:
        compute_v1.InstancesClient().delete(project=PROJECT_ID, zone=WORKER_ZONE, instance=model_instance_name(job_id)).result(timeout=600)
    except NotFound:
        pass


def read_model_status(job_id: str):
    try:
        return json.loads(model_blob(job_id, "status.json").download_as_text())
    except NotFound:
        return None


def expire_model_delivery(job_id: str, delay_seconds: int = 900):
    """Delete abandoned object inputs and delivery assets after a short grace period."""
    if threading.Event().wait(delay_seconds):
        return
    for prefix in (f"model-delivery/{job_id}/", f"model-jobs/{job_id}/"):
        for blob in bucket().list_blobs(prefix=prefix):
            try: blob.delete()
            except NotFound: pass


def model_worker_thread(job_id: str, events: queue.Queue, cancel: threading.Event, template_name: str):
    completed = False
    failed = False
    try:
        create_model_worker(job_id, template_name)
        events.put(event("progress", 5, "Starting object creation"))
        started = time.monotonic(); signature = None
        while not cancel.wait(POLL_SECONDS):
            if time.monotonic() - started > MAX_JOB_SECONDS:
                model_blob(job_id, "cancel").upload_from_string("timeout")
                events.put(event("error", 100, "Object creation exceeded the cost limit")); break
            status = read_model_status(job_id)
            if not status: continue
            current = hashlib.sha1(json.dumps(status, sort_keys=True).encode()).hexdigest()
            if current == signature: continue
            signature = current; events.put(status)
            if status.get("type") == "complete":
                completed = True
                threading.Thread(target=expire_model_delivery, args=(job_id,), daemon=True).start()
            if status.get("type") == "error":
                failed = True
                threading.Thread(target=expire_model_delivery, args=(job_id,), daemon=True).start()
            if status.get("type") in {"complete", "error", "cancelled"}: break
        if cancel.is_set():
            model_blob(job_id, "cancel").upload_from_string("cancelled")
            events.put(event("cancelled", 100, "Object creation cancelled"))
    except Exception as exc:
        events.put(event("error", 100, str(exc)))
    finally:
        delete_model_worker(job_id)
        if not completed and not failed:
            for blob in bucket().list_blobs(prefix=f"model-jobs/{job_id}/"):
                blob.delete()
        with _jobs_lock: _model_jobs.pop(job_id, None)
        events.put(None)


def model_stream(events: queue.Queue):
    async def stream():
        while True:
            try: item = events.get_nowait()
            except queue.Empty:
                await asyncio.sleep(.15); continue
            if item is None: break
            yield json.dumps(item) + "\n"
    return StreamingResponse(stream(), media_type="application/x-ndjson")


def start_model_job(body: dict, uploads: list[tuple[str, bytes, str]]):
    with _jobs_lock:
        if _jobs or _model_jobs:
            raise HTTPException(409, "Another GPU creation job is active; wait for it to finish to avoid cloud quota collision")
    job_id = uuid.uuid4().hex; events = queue.Queue(); cancel = threading.Event()
    with _jobs_lock: _model_jobs[job_id] = cancel
    body |= {"job_id": job_id, "created_at": time.time()}
    model_blob(job_id, "request.json").upload_from_string(json.dumps(body), content_type="application/json")
    for name, data, content_type in uploads:
        model_blob(job_id, f"inputs/{name}").upload_from_string(data, content_type=content_type)
    events.put(event("accepted", 1, "Object job accepted", id=job_id))
    template_name = MODEL_TEXT_WORKER_TEMPLATE if body.get("mode") == "text" else MODEL_WORKER_TEMPLATE
    threading.Thread(target=model_worker_thread, args=(job_id, events, cancel, template_name), daemon=True).start()
    return model_stream(events)


def template_url():
    if WORKER_TEMPLATE.startswith("projects/"):
        return WORKER_TEMPLATE
    return f"projects/{PROJECT_ID}/global/instanceTemplates/{WORKER_TEMPLATE}"


def create_worker(job_id: str):
    if not PROJECT_ID:
        raise RuntimeError("GCP_PROJECT is not configured")

    # Supplying per-instance metadata alongside source_instance_template replaces
    # the template's metadata map in Compute Engine. Preserve the startup script
    # explicitly or the GPU VM boots successfully but never starts the worker.
    template = compute_v1.InstanceTemplatesClient().get(
        project=PROJECT_ID,
        instance_template=WORKER_TEMPLATE.rsplit("/", 1)[-1],
    )
    template_metadata = list(template.properties.metadata.items or [])
    startup_items = [item for item in template_metadata if item.key == "startup-script"]
    if not startup_items:
        raise RuntimeError(f"Worker template {WORKER_TEMPLATE!r} has no startup-script metadata")

    instance = compute_v1.Instance(
        name=instance_name(job_id),
        metadata=compute_v1.Metadata(items=startup_items + [
            compute_v1.Items(key="JOB_ID", value=job_id),
            compute_v1.Items(key="GCS_BUCKET", value=GCS_BUCKET),
            compute_v1.Items(key="REGION", value=ARTIFACT_REGION),
            compute_v1.Items(
                key="WORKER_IMAGE",
                value=WORKER_IMAGE,
            ),
        ]),
    )
    request = compute_v1.InsertInstanceRequest(
        project=PROJECT_ID,
        zone=WORKER_ZONE,
        instance_resource=instance,
        source_instance_template=template_url(),
    )
    # Waiting for the extended operation prevents quota/capacity failures from
    # looking like an indefinitely loading model when no VM was ever created.
    compute_v1.InstancesClient().insert(request=request).result(timeout=600)


def create_world_worker(job_id: str):
    template = compute_v1.InstanceTemplatesClient().get(project=PROJECT_ID, instance_template=WORLD_WORKER_TEMPLATE)
    startup_items = [item for item in list(template.properties.metadata.items or []) if item.key == "startup-script"]
    if not startup_items:
        raise RuntimeError(f"World worker template {WORLD_WORKER_TEMPLATE!r} has no startup script")
    instance = compute_v1.Instance(name=world_instance_name(job_id), metadata=compute_v1.Metadata(items=startup_items + [
        compute_v1.Items(key="JOB_ID", value=job_id),
        compute_v1.Items(key="GCS_BUCKET", value=GCS_BUCKET),
        compute_v1.Items(key="REGION", value=ARTIFACT_REGION),
        compute_v1.Items(key="WORKER_IMAGE", value=WORLD_WORKER_IMAGE),
    ]))
    compute_v1.InstancesClient().insert(request=compute_v1.InsertInstanceRequest(
        project=PROJECT_ID, zone=WORKER_ZONE, instance_resource=instance,
        source_instance_template=f"projects/{PROJECT_ID}/global/instanceTemplates/{WORLD_WORKER_TEMPLATE}",
    )).result(timeout=600)


def delete_worker(job_id: str):
    if not PROJECT_ID:
        return
    try:
        operation = compute_v1.InstancesClient().delete(
            project=PROJECT_ID,
            zone=WORKER_ZONE,
            instance=instance_name(job_id),
        )
        # GPU quota remains allocated until Compute Engine finishes deleting
        # the VM. Waiting here prevents a following one-GPU job from racing
        # the asynchronous deletion and receiving a false quota-exceeded error.
        operation.result(timeout=600)
    except NotFound:
        pass


def delete_world_worker(job_id: str):
    try:
        compute_v1.InstancesClient().delete(project=PROJECT_ID, zone=WORKER_ZONE, instance=world_instance_name(job_id)).result(timeout=600)
    except NotFound:
        pass


def upload_request(job_id: str, payload: GenerateRequest):
    body = payload.model_dump()
    body["job_id"] = job_id
    body["created_at"] = time.time()
    job_blob(job_id, "request.json").upload_from_string(
        json.dumps(body), content_type="application/json"
    )


def read_status(job_id: str):
    blob = job_blob(job_id, "status.json")
    try:
        blob.reload()
        return json.loads(blob.download_as_text())
    except NotFound:
        return None


def worker_thread(payload: GenerateRequest, events: queue.Queue, cancel: threading.Event, job_id: str):
    started_at = time.monotonic()
    try:
        events.put(event("progress", 2, "Creating generation job"))
        upload_request(job_id, payload)
        create_worker(job_id)
        events.put(event("progress", 5, "Starting the panorama engine"))
        last_signature = None
        while not cancel.wait(POLL_SECONDS):
            if time.monotonic() - started_at >= MAX_JOB_SECONDS:
                job_blob(job_id, "cancel").upload_from_string("timeout")
                events.put(event("error", 100, "Generation exceeded the one-hour cost limit and was stopped"))
                break
            status = read_status(job_id)
            if not status:
                continue
            signature = hashlib.sha1(json.dumps(status, sort_keys=True).encode()).hexdigest()
            if signature == last_signature:
                continue
            last_signature = signature
            events.put(status)
            if status.get("type") in {"complete", "error", "cancelled"}:
                break
        if cancel.is_set():
            job_blob(job_id, "cancel").upload_from_string("cancelled")
            events.put(event("cancelled", 100, "Generation cancelled"))
    except Exception as exc:
        events.put(event("error", 100, str(exc)))
    finally:
        # Always remove the ephemeral VM. The model and outputs live on
        # persistent storage, so no useful state is lost with the instance.
        delete_worker(job_id)
        with _jobs_lock:
            _jobs.pop(job_id, None)
        events.put(None)


def world_worker_thread(payload: WorldBuildRequest, events: queue.Queue, cancel: threading.Event, job_id: str):
    try:
        events.put(event("progress", 2, "Preparing panorama for reconstruction"))
        body = payload.model_dump() | {"job_id": job_id, "created_at": time.time()}
        job_blob(job_id, "world-request.json").upload_from_string(json.dumps(body), content_type="application/json")
        create_world_worker(job_id)
        events.put(event("progress", 5, "Starting spatial reconstruction"))
        last_signature = None
        started = time.monotonic()
        while not cancel.wait(POLL_SECONDS):
            if time.monotonic() - started > MAX_JOB_SECONDS:
                job_blob(job_id, "cancel").upload_from_string("timeout")
                events.put(event("error", 100, "World build exceeded the cost limit")); break
            status = read_status(job_id)
            if not status: continue
            signature = hashlib.sha1(json.dumps(status, sort_keys=True).encode()).hexdigest()
            if signature == last_signature: continue
            last_signature = signature; events.put(status)
            if status.get("type") in {"complete", "error", "cancelled", "quality_rejected"}: break
        if cancel.is_set():
            job_blob(job_id, "cancel").upload_from_string("cancelled")
            events.put(event("cancelled", 100, "World build cancelled"))
    except NotFound:
        events.put(event("error", 100, "The 3DGS cloud worker is not provisioned yet"))
    except Exception as exc:
        events.put(event("error", 100, str(exc)))
    finally:
        delete_world_worker(job_id)
        with _jobs_lock: _jobs.pop(job_id, None)
        events.put(None)


@app.get("/")
def index():
    return FileResponse(ROOT / "static" / "index.html")


@app.get("/model")
def model_studio():
    return FileResponse(ROOT / "static" / "model.html")


@app.post("/api/models/text")
def model_from_text(prompt: str = Form(...), quality: str = Form("high")):
    return start_model_job({"mode": "text", "prompt": prompt[:1600], "quality": quality}, [])


@app.post("/api/models/image")
async def model_from_image(image: UploadFile = File(...), quality: str = Form("high")):
    data = await image.read()
    if len(data) > 25 * 1024 * 1024: raise HTTPException(413, "Image exceeds 25 MB")
    return start_model_job({"mode": "image", "quality": quality, "inputs": [Path(image.filename or "image.png").name]}, [(Path(image.filename or "image.png").name, data, image.content_type or "image/png")])


@app.post("/api/models/scan")
async def model_from_scan(files: list[UploadFile] = File(...), quality: str = Form("high")):
    video = len(files) == 1 and (files[0].content_type or "").startswith("video/")
    if not video and not 12 <= len(files) <= 240: raise HTTPException(422, "Upload 12 to 240 overlapping photos or one video")
    uploads = []
    for index, source in enumerate(files):
        data = await source.read()
        name = f"{index:04d}-{Path(source.filename or 'capture.jpg').name}"
        uploads.append((name, data, source.content_type or "application/octet-stream"))
    return start_model_job({"mode": "scan", "quality": quality, "inputs": [item[0] for item in uploads]}, uploads)


@app.delete("/api/models/jobs/{job_id}")
def cancel_model(job_id: str):
    with _jobs_lock: flag = _model_jobs.get(job_id)
    if flag is None: raise HTTPException(404, "Object job is no longer active")
    flag.set(); return {"status": "cancelling", "job_id": job_id}


@app.get("/api/models/delivery/{job_id}/{filename}")
def deliver_model_once(job_id: str, filename: str):
    safe = Path(filename).name
    if not job_id.isalnum() or not safe.lower().endswith(".glb"):
        raise HTTPException(400, "Invalid delivery path")
    delivery = bucket().blob(f"model-delivery/{job_id}/{safe}")
    try: delivery.reload()
    except NotFound as exc: raise HTTPException(404, "This one-time object delivery has expired") from exc

    # Materialize the modest GLB before deleting its one-time cloud copy. Direct
    # GCS streaming could stall on Windows and its finally block then deleted a
    # partially delivered asset when the browser disconnected.
    payload = delivery.download_as_bytes()
    try: delivery.delete()
    except NotFound: pass
    for blob in bucket().list_blobs(prefix=f"model-jobs/{job_id}/"):
        blob.delete()

    return Response(content=payload, media_type="model/gltf-binary", headers={
        "Cache-Control": "no-store", "Content-Disposition": f'attachment; filename="{safe}"',
    })


@app.get("/health")
def health():
    return {
        "status": "ok",
        "version": "4.1.0",
        "engine": "Aetheria Panorama Engine",
        "execution": "ephemeral-compute-engine",
        "worker_zone": WORKER_ZONE,
        "worker_template": WORKER_TEMPLATE,
        "generation_active": bool(_jobs),
        "max_job_seconds": MAX_JOB_SECONDS,
        "native": {"width": 2048, "height": 1024},
        "precision": "optimized",
        "configured": bool(PROJECT_ID and GCS_BUCKET),
        "world_worker_template": WORLD_WORKER_TEMPLATE,
    }


@app.get("/outputs/{filename}")
def output(filename: str):
    safe_name = Path(filename).name
    local = OUTPUT_DIR / safe_name
    if not local.exists():
        remote = bucket().blob(f"panoramas/{safe_name}")
        try:
            remote.download_to_filename(local)
        except NotFound as exc:
            raise HTTPException(404, "Panorama not found") from exc
    media = "image/jpeg" if local.suffix.lower() in {".jpg", ".jpeg"} else "image/png"
    return FileResponse(local, media_type=media, headers={"Cache-Control": "public, max-age=31536000, immutable"})


@app.get("/worlds/{filename}")
def world_output(filename: str):
    safe_name = Path(filename).name
    local = OUTPUT_DIR / safe_name
    if not local.exists() or local.stat().st_size == 0:
        partial = local.with_suffix(local.suffix + ".partial")
        try:
            bucket().blob(f"worlds/{safe_name}").download_to_filename(partial)
            partial.replace(local)
        except NotFound as exc:
            partial.unlink(missing_ok=True)
            raise HTTPException(404, "World not found") from exc
    return FileResponse(local, media_type="application/octet-stream", headers={"Cache-Control": "public, max-age=31536000, immutable"})


@app.head("/worlds/{filename}")
def world_output_head(filename: str):
    safe_name = Path(filename).name
    local = OUTPUT_DIR / safe_name
    if not local.exists() or local.stat().st_size == 0:
        partial = local.with_suffix(local.suffix + ".partial")
        try:
            bucket().blob(f"worlds/{safe_name}").download_to_filename(partial)
            partial.replace(local)
        except NotFound as exc:
            partial.unlink(missing_ok=True)
            raise HTTPException(404, "World not found") from exc
    return Response(headers={"Content-Length": str(local.stat().st_size), "Cache-Control": "public, max-age=31536000, immutable", "Content-Type": "application/octet-stream"})


@app.delete("/api/jobs/{job_id}")
def cancel(job_id: str):
    with _jobs_lock:
        flag = _jobs.get(job_id)
    if flag is None:
        raise HTTPException(404, "Generation is no longer active")
    flag.set()
    return {"status": "cancelling", "job_id": job_id}


@app.post("/api/generate")
async def generate(payload: GenerateRequest, request: Request):
    missing = [name for name, value in (("GCP_PROJECT", PROJECT_ID), ("GCS_BUCKET", GCS_BUCKET)) if not value]
    if missing:
        raise HTTPException(
            503,
            f"Local controller is missing {', '.join(missing)}. Start it with run-local.ps1.",
        )
    with _jobs_lock:
        if _model_jobs:
            raise HTTPException(409, "An object job is using the shared GPU quota; wait for it to finish")
    events: queue.Queue = queue.Queue()
    cancel_flag = threading.Event()
    job_id = uuid.uuid4().hex
    with _jobs_lock:
        _jobs[job_id] = cancel_flag
    threading.Thread(
        target=worker_thread,
        args=(payload, events, cancel_flag, job_id),
        daemon=True,
    ).start()

    async def stream():
        yield json.dumps(event("accepted", 1, "Request accepted", id=job_id)) + "\n"
        last = time.monotonic()
        while True:
            # Do not terminate this generator when the browser disconnects.
            # Cloud Run cancels request-scoped work after the response ends, and
            # this process currently owns the worker monitor/cleanup thread. Keep
            # the response alive until the durable job reaches a terminal state;
            # clients may disconnect safely and reconnect through persisted GCS
            # status without killing a cold model load.
            try:
                item = events.get_nowait()
            except queue.Empty:
                if time.monotonic() - last >= 10:
                    yield "\n"
                    last = time.monotonic()
                await asyncio.sleep(0.15)
                continue
            if item is None:
                break
            yield json.dumps(item) + "\n"
            last = time.monotonic()

    return StreamingResponse(stream(), media_type="application/x-ndjson")


@app.post("/api/worlds/generate")
async def generate_world(payload: WorldBuildRequest):
    with _jobs_lock:
        if _model_jobs:
            raise HTTPException(409, "An object job is using the shared GPU quota; wait for it to finish")
    events: queue.Queue = queue.Queue(); cancel_flag = threading.Event(); job_id = uuid.uuid4().hex
    with _jobs_lock: _jobs[job_id] = cancel_flag
    threading.Thread(target=world_worker_thread, args=(payload, events, cancel_flag, job_id), daemon=True).start()

    async def stream():
        yield json.dumps(event("accepted", 1, "World build accepted", id=job_id)) + "\n"
        while True:
            try: item = events.get_nowait()
            except queue.Empty:
                await asyncio.sleep(.15); continue
            if item is None: break
            yield json.dumps(item) + "\n"
    return StreamingResponse(stream(), media_type="application/x-ndjson")
