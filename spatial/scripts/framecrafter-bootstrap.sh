#!/usr/bin/env bash
set -euo pipefail

ROOT=${FRAMECRAFTER_ROOT:-/mnt/framecrafter}
VENV="$ROOT/venv"
REPO="$ROOT/FrameCrafter"
REVISION=7b64e98a045fe076354958cddcdeea08bcd432f3
export HF_HUB_DISABLE_XET=1

python3 -m venv --clear "$VENV"
"$VENV/bin/pip" install --upgrade pip wheel hatchling
"$VENV/bin/pip" install torch==2.7.1 torchvision==0.22.1 --index-url https://download.pytorch.org/whl/cu128
if [[ ! -d "$REPO/.git" ]]; then
  git clone --recursive https://github.com/szqwu/FrameCrafter.git "$REPO"
fi
git -C "$REPO" fetch --depth 1 origin "$REVISION"
git -C "$REPO" checkout --detach "$REVISION"
git -C "$REPO" submodule update --init --recursive
"$VENV/bin/pip" install -e "$REPO"
"$VENV/bin/pip" install google-cloud-storage==3.3.0 scipy pillow imageio-ffmpeg
mkdir -p "$REPO/ckpt" "$ROOT/models/Wan-AI"
"$VENV/bin/hf" download szqwu/FrameCrafter framecrafter.safetensors --max-workers 2 --local-dir "$REPO/ckpt"
"$VENV/bin/hf" download Wan-AI/Wan2.1-I2V-14B-480P --max-workers 2 --local-dir "$ROOT/models/Wan-AI/Wan2.1-I2V-14B-480P"
"$VENV/bin/hf" download Wan-AI/Wan2.1-T2V-1.3B --include 'google/umt5-xxl/*' --max-workers 2 --local-dir "$ROOT/models/Wan-AI/Wan2.1-T2V-1.3B"
# Cards under 76 GiB (framecrafter_worker.py low-VRAM profiles) stream T5 from this safetensors
# copy instead of holding the 11 GB .pth in RAM. Same keys as DiffSynth's T5 hash and same bytes
# as DiffSynth's own converted file; 80 GB cards keep the .pth and skip the download.
vram_mib=$(nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits -i 0 || echo 0)
if (( vram_mib < 77824 )); then
  "$VENV/bin/hf" download Kijai/WanVideo_comfy umt5-xxl-enc-bf16.safetensors \
    --revision 8260d429d19fd7a72304cad059160b95d843913f --max-workers 2 --local-dir "$ROOT/models/Kijai/WanVideo_comfy"
fi
touch "$ROOT/.framecrafter-$REVISION-ready"
