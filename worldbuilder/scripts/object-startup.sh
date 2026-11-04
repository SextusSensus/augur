#!/usr/bin/env bash
set -euo pipefail
exec >>/var/log/aetheria-object.log 2>&1
META=http://metadata.google.internal/computeMetadata/v1/instance/attributes
JOB_ID=$(curl -fsS -H 'Metadata-Flavor: Google' "$META/JOB_ID")
GCS_BUCKET=$(curl -fsS -H 'Metadata-Flavor: Google' "$META/GCS_BUCKET")
export JOB_ID GCS_BUCKET CUDA_VISIBLE_DEVICES=0 PYTHONPATH=/mnt/object-models/TRELLIS.2 HF_HOME=/mnt/object-models/huggingface
export CUDA_HOME=/usr/local/cuda
export CPATH="$CUDA_HOME/include${CPATH:+:$CPATH}"
export LIBRARY_PATH="$CUDA_HOME/lib64:$CUDA_HOME/lib64/stubs${LIBRARY_PATH:+:$LIBRARY_PATH}"
export TRITON_CACHE_DIR=/mnt/object-models/triton-cache
export ATTN_BACKEND=xformers
mkdir -p "$TRITON_CACHE_DIR"
cleanup(){ gsutil -q cp /var/log/aetheria-object.log "gs://$GCS_BUCKET/model-jobs/$JOB_ID/startup.log" || true; gcloud compute instances delete "$(hostname)" --zone="$(curl -fsS -H 'Metadata-Flavor: Google' http://metadata.google.internal/computeMetadata/v1/instance/zone | awk -F/ '{print $NF}')" --quiet || true; }
trap cleanup EXIT
DEVICE=/dev/disk/by-id/google-aetheria-object-models
mkdir -p /mnt/object-models /mnt/object-work
if ! blkid "$DEVICE" >/dev/null 2>&1; then mkfs.ext4 -F "$DEVICE"; fi
mount "$DEVICE" /mnt/object-models
# The boot disk is disposable, so OS headers and tools must be restored on
# every worker even when model weights and Python packages are already cached.
apt-get update -qq
DEBIAN_FRONTEND=noninteractive apt-get install -y -qq git python3-venv python3.10-dev build-essential ninja-build ffmpeg colmap libgl1 libglib2.0-0
if [[ ! -f /mnt/object-models/.aetheria-object-v4-ready ]]; then
  gsutil cp "gs://$GCS_BUCKET/runtime/object-bootstrap.sh" /tmp/object-bootstrap.sh
  chmod +x /tmp/object-bootstrap.sh
  if ! timeout --signal=TERM --kill-after=60s 10800 /tmp/object-bootstrap.sh; then
    printf '{"type":"error","progress":100,"message":"Object engine setup failed; inspect startup.log"}' | gsutil -q cp - "gs://$GCS_BUCKET/model-jobs/$JOB_ID/status.json"
    exit 1
  fi
fi
gsutil cp "gs://$GCS_BUCKET/runtime/object_worker.py" /tmp/object_worker.py
if ! timeout --signal=TERM --kill-after=60s 10800 /mnt/object-models/venv/bin/python /tmp/object_worker.py; then
  if ! gsutil -q stat "gs://$GCS_BUCKET/model-jobs/$JOB_ID/status.json"; then
    printf '{"type":"error","progress":100,"message":"Object generation worker exited unexpectedly"}' | gsutil -q cp - "gs://$GCS_BUCKET/model-jobs/$JOB_ID/status.json"
  fi
  exit 1
fi
