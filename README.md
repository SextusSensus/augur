# Augur

Augur is Sixth Sense Labs' local GPU job server. It runs on one consumer card: RTX 5060 8 GB, or RTX 3080 10/12 GB. It turns captures and prompts into 3D Gaussian worlds, camera-move videos, panoramas and 3D objects. The Sixthsense backend calls it through its `augur` queue (see SextusSensus/backend, `docker-compose.augur.yml`).

## Quick start

From the repo root:

```bash
cp local/.env.example local/.env      # AUGUR_API_KEY is optional; empty = open, host-only port
docker compose -f local/docker-compose.yml up -d --build
```

Open **http://localhost:8787/** for the dashboard. It shows GPU status, the job queue, results and worker logs, and has an iOS capture uploader.

Each engine's venv and weights live on the `augur-mnt` volume. Install an engine once by running its bootstrap script inside the container:

```bash
docker compose -f local/docker-compose.yml exec -e HF_HOME=/mnt/models/huggingface augur \
  bash spatial/scripts/worker-bootstrap.sh
```

In Git Bash on Windows, prefix that command with `MSYS_NO_PATHCONV=1`. Without it, Git Bash rewrites `/mnt/...` into a Windows path, and the weights land outside the volume.

Verified on an RTX 5060 Laptop (8 GB): a 2-view spatial job peaks at 6.8 GiB of GPU memory, including the Windows desktop's share, and produces the PLY, splat, GLB and cinematic.

`local/README.md` covers:
- the hardware table (VRAM and RAM per job kind);
- every engine's bootstrap;
- the HTTP API;
- the iOS capture bundle format.

## Layout

| Path | What |
|---|---|
| `local/` | Job server (stdlib Python), dashboard, iOS capture importer, Docker image and compose, self-test (`python -I local/test_server.py`) |
| `spatial/` | Photos or captures to 3D Gaussian world (Depth Anything 3 + gsplat), camera-move video (FrameCrafter / Wan2.1) |
| `worldbuilder/` | Text to 360° panorama (Qwen-Image), panorama to 3D world (WorldGen), text/image to 3D object (FLUX + TRELLIS.2) |
| `worldmodel/` | CPU physical world model behind `POST /decide` (trained artifacts not included) |

Every worker picks a low-VRAM profile on 8–12 GB cards automatically. On cloud-size cards it keeps the original behavior.

## Licensing

- The GPU workers and the world model come from an upstream research codebase (XL-Prototype). That codebase has no license file, so this repo stays private until redistribution rights are confirmed.
- Some model weights are non-commercial: Depth Anything 3 Giant (CC BY-NC 4.0), DUSt3R (CC BY-NC-SA 4.0) and RMBG-2.0 (Bria).
- DINOv3 is gated under Meta's license.
