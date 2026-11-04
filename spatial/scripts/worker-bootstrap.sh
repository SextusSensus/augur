#!/usr/bin/env bash
set -euo pipefail

# Pinned to what this script resolved unpinned in Nov 2026. cu128 wheels carry sm_80/86/120
# kernels (A100, RTX 30xx, RTX 50xx); xformers 0.0.35 accepts torch>=2.10, so pip keeps this torch.
DA3_COMMIT=3d835ec1a5802d64a8b8b15f817a1ab54809bfe4
python3 -m venv /mnt/models/venv
/mnt/models/venv/bin/pip install --upgrade pip wheel
/mnt/models/venv/bin/pip install \
  torch==2.11.0 torchvision==0.26.0 --index-url https://download.pytorch.org/whl/cu128
/mnt/models/venv/bin/pip install \
  google-cloud-storage==3.3.0 pillow==11.3.0 numpy==2.2.6 \
  huggingface-hub==0.34.4 safetensors==0.6.2 einops==0.8.1 \
  "imageio[ffmpeg]" plyfile gsplat==1.5.3 ninja \
  addict==2.4.0 scikit-learn==1.7.2
# addict and scikit-learn: DA3 imports both but does not declare them (older open3d pulled them in).

if [[ ! -d /mnt/models/depth-anything-3/.git ]]; then
  git clone --depth 1 https://github.com/ByteDance-Seed/Depth-Anything-3.git /mnt/models/depth-anything-3
fi
git -C /mnt/models/depth-anything-3 fetch --depth 1 origin "$DA3_COMMIT"
git -C /mnt/models/depth-anything-3 checkout --detach "$DA3_COMMIT"
/mnt/models/venv/bin/pip install xformers==0.0.35
/mnt/models/venv/bin/pip install -e /mnt/models/depth-anything-3
/mnt/models/venv/bin/python - <<'PY'
from depth_anything_3.api import DepthAnything3
DepthAnything3.from_pretrained("depth-anything/DA3NESTED-GIANT-LARGE")
PY
# gsplat JIT-compiles its CUDA kernels on first use. Build them once here for A100 (8.0), RTX 30xx
# (8.6) and RTX 50xx (12.0); worker.py uses the same arch list on small cards so the build is reused.
# Needs nvcc 12.8+ (CUDA 12.x, matching torch's cu128). MAX_JOBS bounds nvcc's RAM on 16 GB hosts.
PATH="/mnt/models/venv/bin:$PATH" TORCH_CUDA_ARCH_LIST="${TORCH_CUDA_ARCH_LIST:-8.0;8.6;12.0}" MAX_JOBS="${MAX_JOBS:-4}" \
  /mnt/models/venv/bin/python -c "from gsplat.cuda._backend import _C; assert _C is not None, 'gsplat CUDA build failed; is nvcc installed?'"
touch /mnt/models/.spatial-atlas-da3-splat-v3-ready
