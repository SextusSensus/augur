#!/usr/bin/env bash
set -euo pipefail

ROOT=/mnt/models/WorldGen
VENV=/mnt/models/worldgen-venv
export HF_HOME=/mnt/models/huggingface
export TORCH_HOME=/mnt/models/torch

apt-get update -qq
DEBIAN_FRONTEND=noninteractive apt-get install -y -qq git python3-venv python3-dev build-essential ninja-build libgl1 libglib2.0-0

# Pinned to the WorldGen commit worldgen_worker.py was checked against (pano_depth, splat_utils).
if [[ ! -d "$ROOT/.git" ]]; then
  git init -q "$ROOT"
  git -C "$ROOT" fetch -q --depth=1 https://github.com/ZiYang-xie/WorldGen.git 7ce7b2767fdf31e2727b69a2e61e2e950e3a017f
  git -C "$ROOT" checkout -q FETCH_HEAD
fi
git -C "$ROOT" submodule update --init --depth=1 submodules/DA-2

python3 -m venv "$VENV"
"$VENV/bin/pip" install -q --upgrade pip setuptools wheel
"$VENV/bin/pip" install -q torch==2.8.0 torchvision==0.23.0 --index-url https://download.pytorch.org/whl/cu128
"$VENV/bin/pip" install -q --no-deps -e "$ROOT/submodules/DA-2/src"
"$VENV/bin/pip" install -q google-cloud-storage huggingface-hub gsplat imageio imageio-ffmpeg matplotlib pillow-heif plyfile scipy timm py360convert einops scikit-image opencv-python open3d click trimesh accelerate omegaconf tabulate transformers==4.46.3 diffusers==0.32.0 'utils3d @ git+https://github.com/EasternJournalist/utils3d.git@3913c65d81e05e47b9f367250cf8c0f7462a0900'
# WorldGen's panorama path only imports pytorch3d.transforms (plain PyTorch ops), so skip
# pytorch3d's CUDA kernels: nothing in this venv then needs an sm_86/sm_120-specific build.
PYTORCH3D_FORCE_NO_CUDA=1 "$VENV/bin/pip" install -q 'git+https://github.com/facebookresearch/pytorch3d.git@v0.7.9' --no-build-isolation

# Importing worldgen normally initializes its unused FLUX panorama stack. Keep
# package initialization lightweight and expose the source tree directly.
printf '%s\n' '# Panorama reconstruction package; text generation intentionally disabled.' > "$ROOT/src/worldgen/__init__.py"

PYTHONPATH="$ROOT/src:$ROOT/submodules/DA-2/src" \
  "$VENV/bin/python" - <<'PY'
import torch
assert torch.cuda.is_available(), "CUDA unavailable"
from worldgen.pano_depth import build_depth_model
depth = build_depth_model(torch.device("cuda"))
del depth
torch.cuda.empty_cache()
print("WORLDGEN-MODELS-READY")
PY

touch /mnt/models/.worldgen-da2-rgbd-v1-ready
