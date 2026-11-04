#!/usr/bin/env bash
set -euo pipefail
ROOT=/mnt/object-models/TRELLIS.2
VENV=/mnt/object-models/venv
export HF_HOME=/mnt/object-models/huggingface
# Build the CUDA extensions for A100 (8.0), RTX 30xx (8.6; the L4's 8.9 runs these too) and
# RTX 50xx (12.0). sm_120 needs a CUDA 12.8/12.9 toolkit; CuMesh does not build with CUDA 13 yet.
export TORCH_CUDA_ARCH_LIST="${TORCH_CUDA_ARCH_LIST:-8.0;8.6;12.0}"
# Pinned to the TRELLIS.2 commit object_worker.py was checked against (pipeline types, low_vram).
if [[ ! -d "$ROOT/.git" ]]; then
  git init -q "$ROOT"
  git -C "$ROOT" fetch -q --depth=1 https://github.com/microsoft/TRELLIS.2.git 75fbf0183001ed9876c8dbb35de6b68552ee08bd
  git -C "$ROOT" checkout -q FETCH_HEAD
  git -C "$ROOT" submodule update --init --recursive
fi
python3 -m venv "$VENV"
"$VENV/bin/pip" install -q --upgrade pip setuptools wheel
# cu128 is the first PyTorch CUDA build that runs on Blackwell (sm_120); it still covers sm_80-sm_90.
"$VENV/bin/pip" install -q torch==2.8.0 torchvision==0.23.0 --index-url https://download.pytorch.org/whl/cu128
cd "$ROOT"
# Import check, not `pip show a b ...`: pip show succeeds when any one of several packages exists.
EXTS='import cumesh, flex_gemm, o_voxel, nvdiffrast.torch, nvdiffrec_render, utils3d'
if ! "$VENV/bin/python" -c "$EXTS" >/dev/null 2>&1; then
  # setup.sh clones into /tmp/extensions and skips (or nests) existing copies; start clean on a re-run.
  rm -rf /tmp/extensions
  PATH="$VENV/bin:$PATH" bash -lc '. ./setup.sh --basic --nvdiffrast --nvdiffrec --cumesh --o-voxel --flexgemm'
  "$VENV/bin/python" -c "$EXTS"  # setup.sh ignores its own failures; stop here if an extension did not build
fi
# xformers 0.0.32.post2 is the release built for torch 2.8.0. bitsandbytes 0.48.2 ships
# sm_86/sm_120 kernels for cu128 and backs the low-VRAM FLUX path; diffusers/accelerate are
# pinned to the versions whose quantization and offload APIs object_worker.py uses.
"$VENV/bin/pip" install -q google-cloud-storage 'diffusers==0.38.0' 'transformers==4.57.3' 'accelerate==1.11.0' 'bitsandbytes==0.48.2' sentencepiece protobuf trimesh pillow 'xformers==0.0.32.post2'
# TRELLIS' basic installer adds pillow-simd; mixing its compiled extension with
# modern Pillow breaks WebP export. Keep one clean binary-compatible build.
"$VENV/bin/pip" uninstall -q -y pillow-simd pillow || true
"$VENV/bin/pip" install -q 'pillow==11.3.0'
# A prebuilt flash-attn wheel can bind to a different Torch C++ ABI and break
# otherwise unrelated Diffusers imports through Kornia.  TRELLIS.2 uses its
# own attention path here, so keep this optional package absent.
"$VENV/bin/pip" uninstall -q -y flash-attn || true
PYTHONPATH="$ROOT" HF_HOME="$HF_HOME" "$VENV/bin/python" - <<'PY'
from huggingface_hub import snapshot_download
snapshot_download('microsoft/TRELLIS.2-4B')
# FluxPipeline reads only the diffusers subfolders; skip the 24 GB single-file checkpoint and ae.
snapshot_download('frankjoshua/FLUX.1-schnell', ignore_patterns=['flux1-schnell.safetensors','ae.safetensors','*.jpeg'])
snapshot_download('camenduru/dinov3-vitl16-pretrain-lvd1689m')
snapshot_download('camenduru/RMBG-2.0')
print('AETHERIA-OBJECT-MODELS-READY')
PY
touch /mnt/object-models/.aetheria-object-v4-ready
