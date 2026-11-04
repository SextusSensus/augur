#!/usr/bin/env bash
set -euo pipefail
exec >>/var/log/spatial-atlas-worker.log 2>&1

meta(){ curl -fsS -H 'Metadata-Flavor: Google' "http://metadata.google.internal/computeMetadata/v1/$1"; }
JOB_ID="$(meta instance/attributes/JOB_ID)"
GCS_BUCKET="$(meta instance/attributes/GCS_BUCKET)"
INSTANCE_NAME="$(meta instance/name)"
ZONE="$(meta instance/zone)"; ZONE="${ZONE##*/}"

finish(){
  code=$?
  if [[ $code -ne 0 ]]; then
    gsutil -q cp /var/log/spatial-atlas-worker.log "gs://$GCS_BUCKET/spatial-jobs/$JOB_ID/startup.log" || true
  fi
  cd /
  sync
  umount /mnt/models || true
  gcloud compute instances delete "$INSTANCE_NAME" --zone "$ZONE" --quiet || shutdown -h now || true
}
trap finish EXIT

mkdir -p /mnt/models /mnt/work
MODEL_DEVICE=/dev/disk/by-id/google-spatial-atlas-da3-models
if ! blkid "$MODEL_DEVICE" >/dev/null 2>&1; then
  mkfs.ext4 -F "$MODEL_DEVICE"
fi
mount "$MODEL_DEVICE" /mnt/models
export HF_HOME=/mnt/models/huggingface TORCH_HOME=/mnt/models/torch
export CUDA_VISIBLE_DEVICES=0 JOB_ID GCS_BUCKET

apt-get -o DPkg::Lock::Timeout=300 update -qq
DEBIAN_FRONTEND=noninteractive apt-get -o DPkg::Lock::Timeout=300 install -y -qq git python3-venv python3-dev build-essential libgl1 libglib2.0-0

if [[ ! -f /mnt/models/.spatial-atlas-da3-splat-v3-ready ]]; then
  gsutil cp "gs://$GCS_BUCKET/spatial-runtime/worker-bootstrap.sh" /tmp/worker-bootstrap.sh
  chmod +x /tmp/worker-bootstrap.sh
  timeout --signal=TERM --kill-after=60s 7200 /tmp/worker-bootstrap.sh
fi

gsutil cp "gs://$GCS_BUCKET/spatial-runtime/worker.py" /tmp/worker.py
gsutil cp "gs://$GCS_BUCKET/spatial-runtime/gaussian-refiner.py" /tmp/gaussian_refiner.py
export PYTHONPATH=/mnt/models/depth-anything-3/src
timeout --signal=TERM --kill-after=60s 3600 /mnt/models/venv/bin/python /tmp/worker.py
