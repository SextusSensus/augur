#!/usr/bin/env bash
set -euo pipefail

# Do not stream verbose model progress through Compute Engine's startup-script
# scanner: long tqdm records exceed its token limit and close Python's stdout.
exec >>/var/log/aetheria-worldgen.log 2>&1

meta(){ curl -fsS -H 'Metadata-Flavor: Google' "http://metadata.google.internal/computeMetadata/v1/$1"; }
JOB_ID="$(meta instance/attributes/JOB_ID)"
GCS_BUCKET="$(meta instance/attributes/GCS_BUCKET)"
INSTANCE_NAME="$(meta instance/name)"
ZONE="$(meta instance/zone)"; ZONE="${ZONE##*/}"

finish(){
  code=$?
  if [[ $code -ne 0 ]]; then
    if [[ ! -f /tmp/worldgen-worker-started ]]; then
      printf '{"type":"error","progress":100,"message":"WorldGen bootstrap failed; see startup.log"}\n' >/tmp/worldgen-status.json
      gsutil -q cp /tmp/worldgen-status.json "gs://$GCS_BUCKET/jobs/$JOB_ID/status.json" || true
    fi
    gsutil -q cp /var/log/aetheria-worldgen.log "gs://$GCS_BUCKET/jobs/$JOB_ID/startup.log" || true
  fi
  cd /
  sync
  umount /mnt/models || true
  gcloud compute instances delete "$INSTANCE_NAME" --zone "$ZONE" --quiet || shutdown -h now || true
}
trap finish EXIT

mkdir -p /mnt/models /mnt/work
MODEL_DEVICE=/dev/disk/by-id/google-worldgen-a100-models
if ! blkid "$MODEL_DEVICE" >/dev/null 2>&1; then
  mkfs.ext4 -F "$MODEL_DEVICE"
fi
mount "$MODEL_DEVICE" /mnt/models
export HF_HOME=/mnt/models/huggingface TORCH_HOME=/mnt/models/torch
export CUDA_VISIBLE_DEVICES=0

# The model environment persists on the attached disk, but OS libraries do
# not: every scale-to-zero VM starts with a fresh boot disk.
apt-get update -qq
DEBIAN_FRONTEND=noninteractive apt-get install -y -qq libgl1 libglib2.0-0

if [[ ! -f /mnt/models/.worldgen-da2-rgbd-v1-ready ]]; then
  gsutil cp "gs://$GCS_BUCKET/runtime/worldgen-bootstrap.sh" /tmp/worldgen-bootstrap.sh
  chmod +x /tmp/worldgen-bootstrap.sh
  timeout --signal=TERM --kill-after=60s 7200 /tmp/worldgen-bootstrap.sh
fi

gsutil cp "gs://$GCS_BUCKET/runtime/worldgen_worker.py" /tmp/worldgen_worker.py
export JOB_ID GCS_BUCKET WORLDGEN_ROOT=/mnt/models/WorldGen
export PYTHONPATH=/mnt/models/WorldGen/src:/mnt/models/WorldGen/submodules/DA-2/src:/mnt/models/WorldGen/submodules/ml-sharp/src
touch /tmp/worldgen-worker-started
timeout --signal=TERM --kill-after=60s 3600 /mnt/models/worldgen-venv/bin/python /tmp/worldgen_worker.py
