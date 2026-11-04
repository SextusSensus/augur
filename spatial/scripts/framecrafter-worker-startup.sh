#!/usr/bin/env bash
set -euo pipefail
exec >>/var/log/spatial-atlas-framecrafter.log 2>&1

meta(){ curl -fsS -H 'Metadata-Flavor: Google' "http://metadata.google.internal/computeMetadata/v1/$1"; }
JOB_ID="$(meta instance/attributes/JOB_ID)"
GCS_BUCKET="$(meta instance/attributes/GCS_BUCKET)"
INSTANCE_NAME="$(meta instance/name)"
ZONE="$(meta instance/zone)"; ZONE="${ZONE##*/}"

finish(){
  code=$?
  if [[ $code -ne 0 ]]; then
    gsutil -q cp /var/log/spatial-atlas-framecrafter.log "gs://$GCS_BUCKET/spatial-jobs/$JOB_ID/framecrafter-startup.log" || true
    printf '{"job_id":"%s","state":"error","progress":100,"message":"FrameCrafter worker startup failed; inspect framecrafter-startup.log"}' "$JOB_ID" >/tmp/framecrafter-status.json
    gsutil -q -h 'Content-Type:application/json' cp /tmp/framecrafter-status.json "gs://$GCS_BUCKET/spatial-jobs/$JOB_ID/status.json" || true
  fi
  cd /
  sync
  umount /mnt/framecrafter || true
  umount /mnt/models || true
  gcloud compute instances delete "$INSTANCE_NAME" --zone "$ZONE" --quiet || shutdown -h now || true
}
trap finish EXIT

mkdir -p /mnt/framecrafter /mnt/models
FC_DEVICE=/dev/disk/by-id/google-spatial-atlas-framecrafter-models
DA3_DEVICE=/dev/disk/by-id/google-spatial-atlas-da3-models
if ! blkid "$FC_DEVICE" >/dev/null 2>&1; then mkfs.ext4 -F "$FC_DEVICE"; fi
mount "$FC_DEVICE" /mnt/framecrafter
mount "$DA3_DEVICE" /mnt/models
export HF_HOME=/mnt/framecrafter/huggingface TORCH_HOME=/mnt/framecrafter/torch
export DIFFSYNTH_DOWNLOAD_SOURCE=huggingface CUDA_VISIBLE_DEVICES=0
export JOB_ID GCS_BUCKET SPATIAL_MODELS=/mnt/models FRAMECRAFTER_ROOT=/mnt/framecrafter

apt-get -o DPkg::Lock::Timeout=300 update -qq
DEBIAN_FRONTEND=noninteractive apt-get -o DPkg::Lock::Timeout=300 install -y -qq --no-install-recommends git git-lfs python3-venv python3-dev build-essential libgl1 libglib2.0-0
REVISION=7b64e98a045fe076354958cddcdeea08bcd432f3
if [[ ! -f "/mnt/framecrafter/.framecrafter-$REVISION-ready" ]]; then
  gsutil cp "gs://$GCS_BUCKET/spatial-runtime/framecrafter-bootstrap.sh" /tmp/framecrafter-bootstrap.sh
  chmod +x /tmp/framecrafter-bootstrap.sh
  timeout --signal=TERM --kill-after=60s 14400 /tmp/framecrafter-bootstrap.sh
fi

gsutil cp "gs://$GCS_BUCKET/spatial-runtime/framecrafter-worker.py" /tmp/framecrafter-worker.py
gsutil cp "gs://$GCS_BUCKET/spatial-runtime/worker.py" /tmp/reconstruction-worker.py
gsutil cp "gs://$GCS_BUCKET/spatial-runtime/gaussian-refiner.py" /tmp/gaussian_refiner.py
export PYTHONPATH=/mnt/framecrafter/FrameCrafter:/mnt/models/depth-anything-3/src
timeout --signal=TERM --kill-after=60s 10800 /mnt/framecrafter/venv/bin/python /tmp/framecrafter-worker.py
