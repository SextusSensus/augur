# Google Cloud deployment

Target project: `project-8e475b68-ec55-4b20-a2d`  
Region: `asia-southeast1`  
Worker: ephemeral Spot A100 80 GB (`a2-ultragpu-1g`)  
Model: Qwen-Image 20B + Qwen 360 Diffusion LoRA, Quanto INT8/BF16

## Provision

The persistent `qwen-360-models` disk contains Qwen-Image, the Qwen 360 Diffusion LoRA, and `QWEN-360-MODEL-READY`. Build the controller and worker containers through `cloudbuild.yaml`. The active `qwen-360-worker-v1` instance template mounts that disk read-only and uses `scripts/hy-pano-worker-startup.sh` as its startup script.

Deploy the controller with `GCP_PROJECT`, `GCS_BUCKET`, `WORKER_ZONE`, `WORKER_TEMPLATE`, `WORKER_IMAGE`, and `ARTIFACT_REGION`.

## Cost controls

- No GPU VM exists while idle.
- The controller always deletes the job VM.
- The startup script also self-deletes the VM on success or failure.
- The worker process has a 3,600-second hard timeout.
- Spot termination action is `DELETE`, never `STOP`.
- Model weights remain on a persistent disk, avoiding repeated downloads.

## WorldGen world worker

Run `scripts/provision-worldgen-a100.ps1` to create the `worldgen-a100-v1` Spot A100 template. It runs DA-2 spherical depth plus six-face SHARP reconstruction and exports full Gaussian attributes. Models are cached on `worldgen-a100-models`; every job VM deletes itself at its terminal state.

## Verification

`GET /health` must report `Qwen-Image-20B-Qwen-360-Diffusion`, `quanto-int8-bf16`, `qwen-360-worker-v1`, and `worldgen-a100-v1`. The OpenAPI schema must expose both panorama and world-generation routes.
