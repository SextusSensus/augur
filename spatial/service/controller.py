from __future__ import annotations

import json
import logging
import os
import secrets
from datetime import timedelta
from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, UploadFile, Request
from fastapi.responses import RedirectResponse
import google.auth
from google.auth import iam
from google.auth.transport.requests import Request as GoogleAuthRequest
from google.oauth2 import service_account
from google.cloud import storage
from googleapiclient import discovery
from schema import CinematicRequest, JOB_RE, ReconstructionRequest


PROJECT_ID = os.environ.get("GCP_PROJECT", "")
BUCKET = os.environ.get("GCS_BUCKET", "")
WORKER_ZONE = os.environ.get("WORKER_ZONE", "asia-southeast1-c")
WORKER_TEMPLATE = os.environ.get("WORKER_TEMPLATE", "spatial-atlas-da3-a100-v1")
GENERATOR_TEMPLATE = os.environ.get("GENERATOR_TEMPLATE", "")
MULTI_GENERATOR_TEMPLATE = os.environ.get("MULTI_GENERATOR_TEMPLATE", "")
WORKER_SERVICE_ACCOUNT = os.environ.get("WORKER_SERVICE_ACCOUNT", "")
CONTROLLER_SERVICE_ACCOUNT = os.environ.get("CONTROLLER_SERVICE_ACCOUNT", "")
SPATIAL_API_KEY = os.environ.get("SPATIAL_API_KEY", "")
JOB_PREFIX = "spatial-jobs"

app = FastAPI(title="Spatial Atlas Reconstruction API", version="0.2.0")
logger = logging.getLogger(__name__)


def _require_config() -> None:
    missing = [name for name, value in {
        "GCP_PROJECT": PROJECT_ID,
        "GCS_BUCKET": BUCKET,
        "WORKER_SERVICE_ACCOUNT": WORKER_SERVICE_ACCOUNT,
        "CONTROLLER_SERVICE_ACCOUNT": CONTROLLER_SERVICE_ACCOUNT,
        "SPATIAL_API_KEY": SPATIAL_API_KEY,
    }.items() if not value]
    if missing:
        raise HTTPException(503, f"service configuration missing: {', '.join(missing)}")


def require_api_key(x_spatial_key: str = Header(default="")) -> None:
    _require_config()
    # Secret Manager versions created from a shell pipeline can retain a final
    # newline. Normalize surrounding whitespace without weakening comparison.
    if not secrets.compare_digest(x_spatial_key.strip(), SPATIAL_API_KEY.strip()):
        raise HTTPException(401, "invalid spatial API key")


def _blob(job_id: str, filename: str):
    return storage.Client(project=PROJECT_ID).bucket(BUCKET).blob(
        f"{JOB_PREFIX}/{job_id}/{filename}"
    )


def _write_json(job_id: str, filename: str, value: dict) -> None:
    _blob(job_id, filename).upload_from_string(
        json.dumps(value, separators=(",", ":")), content_type="application/json"
    )


def _read_json(job_id: str, filename: str) -> dict:
    blob = _blob(job_id, filename)
    if not blob.exists():
        raise HTTPException(404, "reconstruction job not found")
    return json.loads(blob.download_as_text())


def _launch_worker(job_id: str, worker_template: str = WORKER_TEMPLATE) -> str:
    compute = discovery.build("compute", "v1", cache_discovery=False)
    active = compute.instances().list(
        project=PROJECT_ID,
        zone=WORKER_ZONE,
        filter='name eq "spatial-atlas-.*" AND status != TERMINATED',
    ).execute().get("items", [])
    if active:
        raise HTTPException(
            429,
            "the dedicated model disk is busy; retry after the active reconstruction completes",
        )
    instance_name = f"spatial-atlas-{job_id[:12]}"
    template = (
        f"projects/{PROJECT_ID}/global/instanceTemplates/{worker_template}"
    )
    template_resource = compute.instanceTemplates().get(
        project=PROJECT_ID, instanceTemplate=worker_template
    ).execute()
    template_metadata = template_resource.get("properties", {}).get(
        "metadata", {}
    ).get("items", [])
    metadata = {
        item["key"]: item["value"] for item in template_metadata
    }
    metadata.update({"JOB_ID": job_id, "GCS_BUCKET": BUCKET})
    body = {
        "name": instance_name,
        "metadata": {"items": [
            {"key": key, "value": value} for key, value in metadata.items()
        ]},
        "serviceAccounts": [{
            "email": WORKER_SERVICE_ACCOUNT,
            "scopes": ["https://www.googleapis.com/auth/cloud-platform"],
        }],
    }
    compute.instances().insert(
        project=PROJECT_ID, zone=WORKER_ZONE,
        sourceInstanceTemplate=template, body=body
    ).execute()
    return instance_name


def _select_generator(image_count: int) -> tuple[str, str]:
    if image_count >= 3:
        return MULTI_GENERATOR_TEMPLATE, "framecrafter"
    return GENERATOR_TEMPLATE, "viewcrafter"


@app.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "model": "depth-anything/DA3NESTED-GIANT-LARGE",
        "worker_template": WORKER_TEMPLATE,
        "generator_template": GENERATOR_TEMPLATE or None,
        "multi_generator_template": MULTI_GENERATOR_TEMPLATE or None,
        "job_prefix": JOB_PREFIX,
    }


@app.post("/v1/reconstructions", status_code=202, dependencies=[Depends(require_api_key)])
def create_reconstruction(request: ReconstructionRequest) -> dict:
    job_id = secrets.token_hex(12)
    payload = request.model_dump()
    payload["job_id"] = job_id
    _write_json(job_id, "request.json", payload)
    _write_json(job_id, "status.json", {
        "job_id": job_id, "state": "queued", "progress": 0,
        "message": "GPU worker is being created",
    })
    try:
        instance = _launch_worker(job_id)
    except HTTPException as exc:
        _write_json(job_id, "status.json", {
            "job_id": job_id, "state": "deferred", "progress": 0,
            "message": str(exc.detail),
        })
        raise
    except Exception as exc:
        logger.exception("worker launch failed for job %s", job_id)
        _write_json(job_id, "status.json", {
            "job_id": job_id, "state": "error", "progress": 100,
            "message": f"worker launch failed: {type(exc).__name__}",
        })
        raise HTTPException(500, "failed to launch reconstruction worker") from exc
    return {"job_id": job_id, "state": "queued", "worker": instance}


@app.post("/v1/reconstructions/{source_job_id}/cinematics", status_code=202, dependencies=[Depends(require_api_key)])
def create_cinematic(source_job_id: str, request: CinematicRequest) -> dict:
    if not JOB_RE.fullmatch(source_job_id):
        raise HTTPException(400, "invalid source job id")
    source_request = _read_json(source_job_id, "request.json")
    selected_template, generator_backend = _select_generator(len(source_request.get("image_urls", [])))
    if not selected_template:
        raise HTTPException(503, "camera-conditioned generator is not configured")
    source_status = _read_json(source_job_id, "status.json")
    if source_status.get("state") != "complete":
        raise HTTPException(409, "source reconstruction is not complete")
    job_id = secrets.token_hex(12)
    payload = {
        "task": "generative_cinematic",
        "job_id": job_id,
        "source_job_id": source_job_id,
        "image_urls": source_request["image_urls"],
        "camera_path": request.model_dump(),
        "confidence_percentile": source_request.get("confidence_percentile", 50.0),
        "max_points": source_request.get("max_points", 1_000_000),
        "generator_backend": generator_backend,
    }
    _write_json(job_id, "request.json", payload)
    _write_json(job_id, "status.json", {
        "job_id": job_id, "source_job_id": source_job_id,
        "state": "queued", "progress": 0,
        "message": "camera-conditioned world worker is being created",
    })
    try:
        instance = _launch_worker(job_id, selected_template)
    except Exception as exc:
        logger.exception("generator launch failed for job %s", job_id)
        _write_json(job_id, "status.json", {
            "job_id": job_id, "source_job_id": source_job_id,
            "state": "error", "progress": 100,
            "message": f"generator launch failed: {type(exc).__name__}",
        })
        if isinstance(exc, HTTPException):
            raise
        raise HTTPException(500, "failed to launch camera-conditioned worker") from exc
    return {"job_id": job_id, "source_job_id": source_job_id, "state": "queued", "worker": instance, "generator_backend": generator_backend}


@app.post("/v1/reconstructions/upload", status_code=202, dependencies=[Depends(require_api_key)])
def upload_reconstruction(
    files: list[UploadFile] = File(...),
    confidence_percentile: float = Form(50.0),
    max_points: int = Form(1_000_000),
) -> dict:
    if not 1 <= len(files) <= 100:
        raise HTTPException(400, "upload between 1 and 100 images")
    job_id = secrets.token_hex(12)
    urls = []
    for index, upload in enumerate(files):
        if not upload.content_type or not upload.content_type.startswith("image/"):
            raise HTTPException(400, "all inputs must be images")
        data = upload.file.read(30_000_001)
        if len(data) > 30_000_000:
            raise HTTPException(413, "each image must be 30 MB or smaller")
        name = f"input-{index:04d}"
        blob = _blob(job_id, name)
        blob.upload_from_string(data, content_type=upload.content_type)
        urls.append(f"gs://{BUCKET}/{JOB_PREFIX}/{job_id}/{name}")
    request = ReconstructionRequest(
        image_urls=urls,
        confidence_percentile=confidence_percentile,
        max_points=max_points,
    )
    payload = request.model_dump() | {
        "job_id": job_id,
        # Production uploads should receive the same photometric Gaussian
        # fitting used by the validated Atlas-style path, not DA3's raw seed
        # cloud. Supervise from the uploaded pixels while DA3 still supplies
        # geometry and calibrated cameras.
        "optimize_gaussians": True,
        "optimization_steps": 3000,
        "gaussian_use_original_images": True,
        "gaussian_render_max_side": 960,
        "gaussian_max_gaussians": 500_000,
    }
    _write_json(job_id, "request.json", payload)
    _write_json(job_id, "status.json", {
        "job_id": job_id, "state": "queued", "progress": 0,
        "message": "GPU worker is being created",
    })
    try:
        instance = _launch_worker(job_id)
    except Exception as exc:
        logger.exception("worker launch failed for upload job %s", job_id)
        _write_json(job_id, "status.json", {
            "job_id": job_id, "state": "error", "progress": 100,
            "message": f"worker launch failed: {type(exc).__name__}",
        })
        raise HTTPException(500, "failed to launch reconstruction worker") from exc
    return {"job_id": job_id, "state": "queued", "worker": instance}


@app.get("/v1/reconstructions/{job_id}", dependencies=[Depends(require_api_key)])
def get_reconstruction(job_id: str) -> dict:
    if not JOB_RE.fullmatch(job_id):
        raise HTTPException(400, "invalid job id")
    result = _read_json(job_id, "status.json")
    if result.get("state") == "complete":
        for key, filename in {
            "pointcloud_url": "scene.ply",
            "splat_url": "scene.splat",
            "splat_ply_url": "scene-splat.ply",
            "cinematic_url": "cinematic.mp4",
            "glb_url": "scene.glb",
            "metadata_url": "reconstruction.json",
        }.items():
            if _blob(job_id, filename).exists():
                result[key] = f"gs://{BUCKET}/{JOB_PREFIX}/{job_id}/{filename}"
    return result


@app.get("/v1/reconstructions/{job_id}/artifacts/{name}", dependencies=[Depends(require_api_key)])
def get_artifact(job_id: str, name: str, request: Request):
    allowed = {"scene.ply", "scene.splat", "scene-splat.ply", "scene.glb", "cinematic.mp4", "reconstruction.json"}
    if not JOB_RE.fullmatch(job_id) or name not in allowed:
        raise HTTPException(400, "invalid artifact")
    blob = _blob(job_id, name)
    if not blob.exists():
        raise HTTPException(404, "artifact not found")
    credentials, _ = google.auth.default()
    auth_request = GoogleAuthRequest()
    credentials.refresh(auth_request)
    signer = iam.Signer(auth_request, credentials, CONTROLLER_SERVICE_ACCOUNT)
    signing_credentials = service_account.Credentials(
        signer=signer,
        service_account_email=CONTROLLER_SERVICE_ACCOUNT,
        token_uri="https://oauth2.googleapis.com/token",
    )
    signed_url = blob.generate_signed_url(
        version="v4",
        expiration=timedelta(minutes=15),
        method="GET",
        credentials=signing_credentials,
    )
    return RedirectResponse(signed_url, status_code=307, headers={"Cache-Control": "private, max-age=300"})
