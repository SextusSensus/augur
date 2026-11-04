#!/usr/bin/env bash
set -euo pipefail

VC_ROOT=/mnt/models/viewcrafter
VC_VENV=/mnt/models/viewcrafter-venv
VC_REVISION=97cdb8634b28708cbd50912d57c52f23c5ffbf09

if [[ ! -d "$VC_ROOT/.git" ]]; then
  GIT_LFS_SKIP_SMUDGE=1 git clone https://github.com/Drexubery/ViewCrafter.git "$VC_ROOT"
fi
git -C "$VC_ROOT" fetch --depth 1 origin "$VC_REVISION"
git -C "$VC_ROOT" checkout --detach "$VC_REVISION"

# No sm_90+ kernels (Hopper, Blackwell/RTX 50xx) in torch 1.13.1+cu117, xformers 0.0.16 or the
# pytorch3d 0.7.3 cu117 wheel; generative_worker.py refuses those GPUs and cards under 24 GB.
python3 -m venv --clear "$VC_VENV"
"$VC_VENV/bin/pip" install --upgrade pip wheel "Cython<3"
"$VC_VENV/bin/pip" install \
  torch==1.13.1+cu117 torchvision==0.14.1+cu117 \
  --extra-index-url https://download.pytorch.org/whl/cu117
cat >/tmp/viewcrafter-constraints.txt <<'EOF'
torch==1.13.1+cu117
torchvision==0.14.1+cu117
numpy==1.23.5
protobuf==3.20.3
kornia==0.6.12
torchmetrics==0.11.4
Pillow==9.4.0
EOF
grep -vE '^(torch|torchvision|xformers|triton|av)(==|$)' "$VC_ROOT/requirements.txt" > /tmp/viewcrafter-requirements.txt
"$VC_VENV/bin/pip" install numpy==1.23.5
"$VC_VENV/bin/pip" install av==10.0.0 --no-build-isolation
"$VC_VENV/bin/pip" install -r /tmp/viewcrafter-requirements.txt \
  -c /tmp/viewcrafter-constraints.txt --extra-index-url https://download.pytorch.org/whl/cu117
"$VC_VENV/bin/pip" install google-cloud-storage==2.10.0 "protobuf<4"
"$VC_VENV/bin/pip" install pytorch3d==0.7.3 \
  -f https://dl.fbaipublicfiles.com/pytorch3d/packaging/wheels/py310_cu117_pyt1131/download.html
"$VC_VENV/bin/pip" install xformers==0.0.16 --no-deps
"$VC_VENV/bin/pip" install --force-reinstall \
  torch==1.13.1+cu117 torchvision==0.14.1+cu117 numpy==1.23.5 protobuf==3.20.3 Pillow==9.4.0 \
  --extra-index-url https://download.pytorch.org/whl/cu117

mkdir -p "$VC_ROOT/checkpoints"
"$VC_VENV/bin/huggingface-cli" download Drexubery/ViewCrafter_25 model.ckpt \
  --local-dir "$VC_ROOT/checkpoints"
if [[ ! -f "$VC_ROOT/checkpoints/DUSt3R_ViTLarge_BaseDecoder_512_dpt.pth" ]]; then
  wget -q --show-progress \
    https://download.europe.naverlabs.com/ComputerVision/DUSt3R/DUSt3R_ViTLarge_BaseDecoder_512_dpt.pth \
    -O "$VC_ROOT/checkpoints/DUSt3R_ViTLarge_BaseDecoder_512_dpt.pth"
fi
"$VC_VENV/bin/python" - <<'PY'
import open_clip
open_clip.create_model_and_transforms('ViT-H-14', pretrained='laion2b_s32b_b79k')
PY
touch /mnt/models/.spatial-atlas-viewcrafter-97cdb86-ready
