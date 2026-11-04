# Aetheria Object Studio

## Product routes

- UI: `/model`
- Text to object: `POST /api/models/text`
- Image to object: `POST /api/models/image`
- Scan to object: `POST /api/models/scan`
- Cancellation: `DELETE /api/models/jobs/{job_id}`
- One-time GLB delivery: `/api/models/delivery/{job_id}/{filename}`

## Pipelines

- Text: isolated studio concept image -> high-fidelity image-conditioned 3D -> remesh -> UV/PBR bake -> GLB.
- Image: source image -> high-fidelity image-conditioned 3D -> remesh -> UV/PBR bake -> GLB.
- Scan: 12–240 overlapping photos or one orbit video -> frame extraction -> camera solve -> dense reconstruction -> mesh -> GLB.

## GPU sizing

- Local RTX 4060 8 GB: insufficient for the final generative object engine; suitable only for lightweight previews and moderate feature matching.
- Text worker: `a2-ultragpu-1g`, one A100 80 GB. FLUX stays GPU-resident so the concept stage remains fast and bit-for-bit uses the existing full weights.
- Image/scan worker: `g2-standard-12`, one L4 24 GB with 48 GB system RAM. The official low-VRAM execution path moves one unchanged 3D stage to CUDA at a time.
- Final object engine minimum: 24 GB VRAM.
- Object scanning has data-dependent memory use and shares the L4 template; unusually large scans may need a separately sized reconstruction worker later.

## Isolation contract

The object pipeline does not share runtime files, job folders, output folders, instances, templates, or model disks with panorama or world generation.

- Text template: `aetheria-object-a100-v1`
- Image/scan template: `aetheria-object-l4-v1`
- Persistent disk: `aetheria-object-models` (400 GB `pd-standard`)
- Instance prefix: `aetheria-object-`
- Requests/status: `model-jobs/{job_id}/`
- Temporary delivery: `model-delivery/{job_id}/` (deleted after browser retrieval)
- Runtime uploads: `runtime/object_worker.py`, `runtime/object-bootstrap.sh`
- Worker log: `/var/log/aetheria-object.log`

The project currently has one global GPU quota. A controller-level lock prevents object jobs and panorama/world jobs from launching concurrently. Each object GPU VM is Spot, created per request, and deletes itself after success, failure, cancellation, or timeout. Only the persistent model disk remains allocated between jobs.

The routing is intentionally asymmetric. A live L4 text test showed that full-quality FLUX CPU offload underused the GPU and increased latency too much, so text generation remains on the proven 80 GB template. Image-to-3D completed end to end on the L4 using the same TRELLIS.2 weights, `1024_cascade`, 1M-face high-quality target, and 4096px PBR texture target. The measured cold UI run took about 14m46s from VM insertion to deletion request, including boot, package restore, model load, inference, PBR export, one-time delivery, and shutdown.

User prompts, uploaded photos/videos, generated concepts, job status, and generated GLBs are temporary. The browser fetches the GLB into an in-memory Blob URL; the one-time endpoint then deletes the cloud GLB and job folder. Failures and cancellations also delete their job folders. If the browser never retrieves a completed object, an automatic 15-minute expiry removes both its delivery and job data. AI checkpoints remain on the dedicated disk because they are infrastructure rather than user-generated assets.
