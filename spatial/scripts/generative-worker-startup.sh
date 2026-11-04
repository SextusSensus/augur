#!/usr/bin/env bash
set -euo pipefail
exec >>/var/log/spatial-atlas-generative.log 2>&1

meta(){ curl -fsS -H 'Metadata-Flavor: Google' "http://metadata.google.internal/computeMetadata/v1/$1"; }
JOB_ID="$(meta instance/attributes/JOB_ID)"
GCS_BUCKET="$(meta instance/attributes/GCS_BUCKET)"
INSTANCE_NAME="$(meta instance/name)"
ZONE="$(meta instance/zone)"; ZONE="${ZONE##*/}"

finish(){
  code=$?
  if [[ $code -ne 0 ]]; then
    gsutil -q cp /var/log/spatial-atlas-generative.log "gs://$GCS_BUCKET/spatial-jobs/$JOB_ID/generative-startup.log" || true
  fi
  cd /
  sync
  umount /mnt/models || true
  gcloud compute instances delete "$INSTANCE_NAME" --zone "$ZONE" --quiet || shutdown -h now || true
}
trap finish EXIT

mkdir -p /mnt/models /mnt/work
MODEL_DEVICE=/dev/disk/by-id/google-spatial-atlas-da3-models
mount "$MODEL_DEVICE" /mnt/models
export HF_HOME=/mnt/models/huggingface TORCH_HOME=/mnt/models/torch
export CUDA_VISIBLE_DEVICES=0 JOB_ID GCS_BUCKET SPATIAL_MODELS=/mnt/models

apt-get update -qq
DEBIAN_FRONTEND=noninteractive apt-get install -y -qq \
  git git-lfs python3-venv python3-dev build-essential wget ffmpeg pkg-config \
  libavformat-dev libavcodec-dev libavdevice-dev libavutil-dev libswscale-dev \
  libswresample-dev libavfilter-dev libgl1 libglib2.0-0

if [[ ! -f /mnt/models/.spatial-atlas-viewcrafter-97cdb86-ready ]]; then
  gsutil cp "gs://$GCS_BUCKET/spatial-runtime/viewcrafter-bootstrap.sh" /tmp/viewcrafter-bootstrap.sh
  chmod +x /tmp/viewcrafter-bootstrap.sh
  timeout --signal=TERM --kill-after=60s 10800 /tmp/viewcrafter-bootstrap.sh
fi

# ViewCrafter's vendored DUSt3R loader still references the Pillow<10 alias.
sed -i 's/Image\.ANTIALIAS/Image.Resampling.LANCZOS/g' \
  /mnt/models/viewcrafter/extern/dust3r/dust3r/utils/image.py

gsutil cp "gs://$GCS_BUCKET/spatial-runtime/generative-worker.py" /tmp/generative-worker.py
gsutil cp "gs://$GCS_BUCKET/spatial-runtime/worker.py" /tmp/reconstruction-worker.py
gsutil cp "gs://$GCS_BUCKET/spatial-runtime/gaussian-refiner.py" /tmp/gaussian_refiner.py
export PYTHONPATH=/mnt/models/depth-anything-3/src
timeout --signal=TERM --kill-after=60s 7200 /mnt/models/viewcrafter-venv/bin/python /tmp/generative-worker.py
