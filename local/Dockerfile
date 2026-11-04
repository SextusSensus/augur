# Augur GPU box: the job server, with every engine's venv, weights and caches on the /mnt volume.
# The engine bootstrap scripts were written for Ubuntu 22.04 GPU VMs with disks under /mnt, so this
# image recreates that layout and they run unmodified (README "Docker"). Build from the repo root:
#   docker compose -f local/docker-compose.yml up -d --build
# devel (not runtime) because the bootstraps compile CUDA extensions (gsplat, TRELLIS.2 deps).
FROM nvidia/cuda:12.8.1-cudnn-devel-ubuntu22.04

ENV DEBIAN_FRONTEND=noninteractive PYTHONUNBUFFERED=1
RUN apt-get update && apt-get install -y --no-install-recommends \
        python3 python3-venv python3-dev python3-pip python3.10-dev git git-lfs curl wget ca-certificates \
        build-essential ninja-build pkg-config ffmpeg colmap libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY spatial/service spatial/service
COPY spatial/scripts spatial/scripts
COPY worldbuilder/service worldbuilder/service
COPY worldbuilder/scripts worldbuilder/scripts
COPY worldbuilder/requirements-worker.txt worldbuilder/
COPY worldmodel worldmodel
COPY local local

# Where each engine's bootstrap script puts its venv and code (the same paths its startup script uses).
# TORCH_EXTENSIONS_DIR keeps JIT-built CUDA kernels (gsplat) on the volume, so a container restart
# doesn't recompile them.
ENV AUGUR_HOST=0.0.0.0 AUGUR_PORT=8787 LOCAL_STORAGE_ROOT=/data CUDA_HOME=/usr/local/cuda \
    TORCH_EXTENSIONS_DIR=/mnt/torch_extensions \
    SPATIAL_MODELS=/mnt/models FRAMECRAFTER_ROOT=/mnt/framecrafter WORLDGEN_ROOT=/mnt/models/WorldGen \
    DA3_PYTHON=/mnt/models/venv/bin/python VIEWCRAFTER_PYTHON=/mnt/models/viewcrafter-venv/bin/python \
    AUGUR_PYTHON_SPATIAL=/mnt/models/venv/bin/python \
    AUGUR_PYTHONPATH_SPATIAL=/mnt/models/depth-anything-3/src \
    AUGUR_PYTHON_FRAMECRAFTER=/mnt/framecrafter/venv/bin/python \
    AUGUR_PYTHONPATH_FRAMECRAFTER=/mnt/framecrafter/FrameCrafter:/mnt/models/depth-anything-3/src \
    AUGUR_PYTHON_VIEWCRAFTER=/mnt/models/viewcrafter-venv/bin/python \
    AUGUR_PYTHONPATH_VIEWCRAFTER=/mnt/models/depth-anything-3/src \
    AUGUR_PYTHON_PANORAMA=/mnt/models/panorama-venv/bin/python \
    MODEL_ROOT=/mnt/models/Qwen-Image LORA_ROOT=/mnt/models/qwen-360-diffusion \
    UPSCALER_MODEL_DIR=/mnt/models/realesrgan WORK_ROOT=/mnt/work \
    AUGUR_PYTHON_WORLDGEN=/mnt/models/worldgen-venv/bin/python \
    AUGUR_PYTHONPATH_WORLDGEN=/mnt/models/WorldGen/src:/mnt/models/WorldGen/submodules/DA-2/src:/mnt/models/WorldGen/submodules/ml-sharp/src \
    AUGUR_PYTHON_OBJECT=/mnt/object-models/venv/bin/python \
    AUGUR_PYTHONPATH_OBJECT=/mnt/object-models/TRELLIS.2

EXPOSE 8787
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s \
    CMD python3 -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8787/health', timeout=4)"
CMD ["python3", "local/server.py"]
