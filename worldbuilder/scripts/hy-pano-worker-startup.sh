#!/usr/bin/env bash
set -euo pipefail

metadata() {
  curl -fsS -H 'Metadata-Flavor: Google' "http://metadata.google.internal/computeMetadata/v1/$1"
}

JOB_ID="$(metadata instance/attributes/JOB_ID)"
PROJECT_ID="$(metadata project/project-id)"
INSTANCE_NAME="$(metadata instance/name)"
INSTANCE_ZONE_URL="$(metadata instance/zone)"
INSTANCE_ZONE="${INSTANCE_ZONE_URL##*/}"
REGION="${REGION:-$(metadata instance/attributes/REGION)}"
REPOSITORY="${REPOSITORY:-worldbuilder}"
WORKER_IMAGE="${WORKER_IMAGE:-$(metadata instance/attributes/WORKER_IMAGE)}"
GCS_BUCKET="${GCS_BUCKET:-$(metadata instance/attributes/GCS_BUCKET)}"

cleanup() {
  gcloud compute instances delete "$INSTANCE_NAME" --zone="$INSTANCE_ZONE" --quiet || shutdown -h now || true
}
trap cleanup EXIT

# Google Deep Learning VM images include the NVIDIA driver and container
# toolkit, but the selected common CUDA image does not include Docker itself.
# Install only the missing engine, then register the already-present NVIDIA
# runtime. This keeps the worker image reproducible without changing model
# precision or generation quality.
if ! command -v docker >/dev/null 2>&1; then
  apt-get update -qq
  DEBIAN_FRONTEND=noninteractive apt-get install -y -qq docker.io
fi
nvidia-ctk runtime configure --runtime=docker
systemctl restart docker

# Fail cheaply if host or container GPU access is unavailable. Use the worker
# image itself so this validates the exact PyTorch/CUDA stack without pulling a
# second diagnostic image. Model loading starts only after this succeeds.
timeout 30 nvidia-smi >/dev/null

gcloud auth configure-docker "${REGION}-docker.pkg.dev" --quiet
mkdir -p /mnt/models
mkdir -p /mnt/offload
mount -o ro /dev/disk/by-id/google-qwen-360-models /mnt/models
if [[ ! -f /mnt/models/QWEN-360-MODEL-READY ]]; then
  echo "Qwen 360 model cache is incomplete; refusing to spend GPU time downloading weights." >&2
  exit 2
fi
docker pull "${REGION}-docker.pkg.dev/${PROJECT_ID}/${REPOSITORY}/${WORKER_IMAGE}"
timeout 60 docker run --rm --gpus all --entrypoint python3 \
  "${REGION}-docker.pkg.dev/${PROJECT_ID}/${REPOSITORY}/${WORKER_IMAGE}" \
  -c 'import torch; assert torch.cuda.is_available(); x=torch.empty((1024,1024),device="cuda",dtype=torch.bfloat16); torch.cuda.synchronize(); print(torch.cuda.get_device_name(0))'
# A completed render has identical model settings on Spot and standard VMs.
# The timeout is a billing guard against a wedged model process.
timeout --signal=TERM --kill-after=60s 3600 docker run --rm --gpus all --ipc=host \
  -e PYTORCH_CUDA_ALLOC_CONF="expandable_segments:True" \
  -e JOB_ID="$JOB_ID" \
  -e GCS_BUCKET="$GCS_BUCKET" \
  -e MODEL_ROOT=/mnt/models/Qwen-Image \
  -e LORA_ROOT=/mnt/models/qwen-360-diffusion \
  -v /mnt/models:/mnt/models:ro \
  -v /mnt/offload:/mnt/offload \
  "${REGION}-docker.pkg.dev/${PROJECT_ID}/${REPOSITORY}/${WORKER_IMAGE}"
