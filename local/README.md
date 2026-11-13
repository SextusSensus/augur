# Augur GPU job server

`local/server.py` lets the Sixthsense backend run the Augur GPU workers (derived from an upstream research codebase) on one local
consumer-GPU box over HTTP, instead of the cloud controllers that boot an ephemeral VM per job.

- Each job runs the existing worker script as a subprocess, launched the way the cloud startup
  scripts launch it (same entry point, working directory and environment).
- Workers read and write through `local/localgcs.py`, a directory-backed stand-in for the
  Google Cloud Storage calls they make. Every worker switches to it when `LOCAL_STORAGE_ROOT` is
  set, and the server always sets it.
- Jobs run one at a time from a FIFO queue. Run one server per GPU.
- The server uses only the standard library. Each engine keeps its own virtualenv.
- `POST /decide` serves the CPU Physical World Model from the server process itself.
- `PUT /captures/<name>` takes a zipped Sixthsense iOS capture run; `POST /captures/<id>/jobs/spatial`
  turns it into a spatial (3D Gaussian world) job. See "Captures" and "iOS capture bundles".

Self-check (stdlib only, no GPU): `python -I local/test_server.py`. With `ffmpeg`/`ffprobe` on PATH it also
samples frames from a synthetic capture video; without them it prints `SKIP:` for that part.

## Hardware floors

Estimates from reading the code and library sources; nothing here has been measured on a GPU yet.
Each worker picks its low-VRAM profile automatically; the knob in Notes overrides the detected size.
On WSL2 / Docker Desktop the container sees only the memory WSL gives its VM (see "Hardware profile").

| Job kind | Models | 8 GB card | Min system RAM | Notes |
|---|---|---|---|---|
| spatial | DA3NESTED-GIANT-LARGE + gsplat fit | ~7.4 GiB peak; 12 views at 504 px, more views at lower res | ~11 GB | `SPATIAL_VRAM_GB`, `SPATIAL_REFINE_MAX_GAUSSIANS`, `SPATIAL_REFINE_MAX_SIDE`. DA3 Giant weights are CC BY-NC 4.0 |
| framecrafter | Wan2.1-I2V-14B + FrameCrafter LoRA, then DA3 | VRAM - 2 GiB limit | fp8: ~26 GB; disk: ~10 GB (slow, ~60 GB reads/step) | `FRAMECRAFTER_PROFILE=full/bf16/fp8/disk`; ~17 min for 20 steps on a 5060 |
| viewcrafter | ViewCrafter_25 + DUSt3R | refused below 24 GB and on RTX 50 | - | torch 1.13/cu117 stack; DUSt3R is CC BY-NC-SA. Use 3+ views (FrameCrafter) |
| panorama | Qwen-Image 20B INT8 + 360 LoRA, Real-ESRGAN | ~6.5-7 GiB (blocks streamed from RAM) | ~32 GB | `PANO_VRAM_GB`; 40-75 min per job; the 15 GB laptop cannot hold the INT8 transformer |
| worldgen | WorldGen DA-2 depth | ~3 GiB; back-projection on CPU below 12 GB | 2K ~3 GB, 8K ~13 GB | `WORLDGEN_LOW_VRAM_GIB` |
| object | FLUX.1-schnell NF4 + TRELLIS.2-4B (512) | ~6.8 GiB | ~16 GB (swap on 16 GB boxes) | `OBJECT_LOW_VRAM_GIB`; 512 geometry and 4096 textures below 20 GB. RMBG-2.0 is non-commercial |
| decide | Physical World Model | none (CPU) | <1 GB | needs its trained artifacts, which are not in the repo |

### Hardware profile

`spatial/service/hardware.py` measures the machine (card size from `nvidia-smi` or, in the GPU job, torch; the
container's `MemTotal`; CPU threads; free disk) and derives the spatial limits from it: Gaussian cap, fit
side, frames per scan, LiDAR seed points and voxel, GPU slots, capture imports and the spatial timeout. Its
docstring has the table for 8/12/16/24 GB cards x 12/16/32/64 GB of RAM. On today's laptop (RTX 5060 8 GB,
11.7 GiB container) it gives the old constants: 2.98M Gaussians, 960 px, 1000 frames, 2M seeds at 2 cm, 2 slots.
Every job's `reconstruction.json` has `hardware`: the profile, the derived limits, the request fields and env
knobs that overrode them, the values the job ran with, its planned timeout, and the largest
`bytes_per_gaussian_observed` of the last 10 fits (pass it as `bytes_per_gaussian` to size the cap from
measurement; it is never applied on its own). Per-job options and the env knobs below still win.

- **Adding RAM (WSL2):** the container sees what WSL gives its VM, by default half of the machine's RAM. After
  an upgrade, set it in `%UserProfile%\.wslconfig` and restart WSL (`wsl --shutdown`, then start Docker Desktop):

  ```ini
  [wsl2]
  memory=56GB      # leave Windows ~8 GB
  processors=16
  ```

  `docker exec augur-augur-1 head -1 /proc/meminfo` shows what the profile will see.
- **Simulating a smaller box:** `sim_vram_gb` / `sim_ram_gb` in a spatial request (one job), or
  `AUGUR_SIM_VRAM_GB` / `AUGUR_SIM_RAM_GB` (every job; the server's frame cap, slots and imports read them at
  start). A simulated card also caps torch's allocator at that size, so an out-of-memory is real. Never above
  the real hardware.

## Setup (Linux or WSL2)

1. **Machine.** You need an NVIDIA driver; on WSL2 that is the Windows driver, so do not install
   one inside Linux. Also install `git git-lfs ffmpeg build-essential python3-venv python3-dev
   libgl1 libglib2.0-0`, plus `colmap` if you need object scans. Keep the models and
   `LOCAL_STORAGE_ROOT` on the Linux filesystem, not under `/mnt/c`.
2. **One venv per engine.** Each bootstrap script installs its engine under hard-coded `/mnt/...`
   paths. Rewrite that prefix and drop the `apt-get` lines (you did step 1 yourself). Also drop
   the scripts' own `HF_HOME`/`TORCH_HOME` exports, so every engine shares the model cache that
   the server uses at run time:
   ```bash
   export AUGUR_MODELS=$HOME/xl-models HF_HOME=$HOME/xl-models/huggingface TORCH_HOME=$HOME/xl-models/torch
   run() { sed -e "s#/mnt/#$AUGUR_MODELS/#g" -e '/apt-get/d' -e '/^export \(HF_HOME\|TORCH_HOME\)=/d' "$1" | bash; }
   run spatial/scripts/worker-bootstrap.sh          # $AUGUR_MODELS/models/venv + depth-anything-3
   run spatial/scripts/framecrafter-bootstrap.sh    # $AUGUR_MODELS/framecrafter/venv + FrameCrafter + Wan weights
   run spatial/scripts/viewcrafter-bootstrap.sh     # $AUGUR_MODELS/models/viewcrafter-venv + viewcrafter
   run worldbuilder/scripts/worldgen-bootstrap.sh   # $AUGUR_MODELS/models/worldgen-venv + WorldGen
   run worldbuilder/scripts/object-bootstrap.sh     # $AUGUR_MODELS/object-models/venv + TRELLIS.2
   ```
   - **ViewCrafter** also needs the Pillow patch from `generative-worker-startup.sh:42-43`:
     `sed -i 's/Image\.ANTIALIAS/Image.Resampling.LANCZOS/g' $AUGUR_MODELS/models/viewcrafter/extern/dust3r/dust3r/utils/image.py`
   - **Panorama** has no bootstrap script:
     - Create a venv and run `pip install -r worldbuilder/requirements-worker.txt` in it.
     - Copy Qwen-Image to `MODEL_ROOT` and the Qwen 360 LoRA
       (`qwen-360-diffusion-int8-bf16-v1.safetensors`) to `LORA_ROOT`. Both come from the
       `qwen-360-models` disk.
     - Put `RealESRGAN_x4plus.pth` in `UPSCALER_MODEL_DIR` (see `Dockerfile.worker:8-12`).
3. **Scratch directories.** The worldgen and object workers hard-code their scratch directories.
   Create them until those workers read the path from the environment:
   `sudo mkdir -p /mnt/work /mnt/object-work && sudo chown $USER /mnt/work /mnt/object-work`
4. **Run the server.**
   ```bash
   export AUGUR_API_KEY=$(openssl rand -hex 32)   # optional; share it with the backend
   export LOCAL_STORAGE_ROOT=$HOME/xl-storage CUDA_VISIBLE_DEVICES=0
   export HF_HOME=$AUGUR_MODELS/huggingface TORCH_HOME=$AUGUR_MODELS/torch WORK_ROOT=/mnt/work
   export SPATIAL_MODELS=$AUGUR_MODELS/models FRAMECRAFTER_ROOT=$AUGUR_MODELS/framecrafter
   export MODEL_ROOT=$AUGUR_MODELS/qwen/Qwen-Image LORA_ROOT=$AUGUR_MODELS/qwen/qwen-360-diffusion
   export UPSCALER_MODEL_DIR=$AUGUR_MODELS/realesrgan WORLDGEN_ROOT=$SPATIAL_MODELS/WorldGen
   export AUGUR_PYTHON_SPATIAL=$SPATIAL_MODELS/venv/bin/python
   export AUGUR_PYTHONPATH_SPATIAL=$SPATIAL_MODELS/depth-anything-3/src
   export AUGUR_PYTHON_FRAMECRAFTER=$FRAMECRAFTER_ROOT/venv/bin/python
   export AUGUR_PYTHONPATH_FRAMECRAFTER=$FRAMECRAFTER_ROOT/FrameCrafter:$SPATIAL_MODELS/depth-anything-3/src
   export AUGUR_PYTHON_VIEWCRAFTER=$SPATIAL_MODELS/viewcrafter-venv/bin/python
   export AUGUR_PYTHONPATH_VIEWCRAFTER=$SPATIAL_MODELS/depth-anything-3/src
   export AUGUR_PYTHON_PANORAMA=$AUGUR_MODELS/pano-venv/bin/python
   export AUGUR_PYTHON_WORLDGEN=$SPATIAL_MODELS/worldgen-venv/bin/python
   export AUGUR_PYTHONPATH_WORLDGEN=$WORLDGEN_ROOT/src:$WORLDGEN_ROOT/submodules/DA-2/src:$WORLDGEN_ROOT/submodules/ml-sharp/src
   export AUGUR_PYTHON_OBJECT=$AUGUR_MODELS/object-models/venv/bin/python
   export AUGUR_PYTHONPATH_OBJECT=$AUGUR_MODELS/object-models/TRELLIS.2
   python3 local/server.py
   ```
   The PYTHONPATH values are the ones the startup scripts export.
   - Use absolute paths everywhere: workers run in other working directories.
   - The framecrafter and viewcrafter workers run their nested reconstruction with
     `$SPATIAL_MODELS/venv/bin/python /tmp/reconstruction-worker.py`. Before those jobs, the
     server copies `worker.py` and `gaussian_refiner.py` into `/tmp`, as the cloud startup
     scripts do.

## Environment variables

| Variable | Default | Meaning |
|---|---|---|
| `AUGUR_API_KEY` | empty (no auth) | Optional bearer token for every endpoint except `/health`, the dashboard page `/` and its code under `/static/`. Empty: every endpoint is open and the server prints a warning at start; keep the port bound to 127.0.0.1. Never passed to workers. |
| `AUGUR_HOST`, `AUGUR_PORT` | `127.0.0.1`, `8787` | Bind address. |
| `LOCAL_STORAGE_ROOT` | `~/xl-local-storage` | Storage root. The bucket is the subfolder `local/`, so `gs://local/<name>` is `$LOCAL_STORAGE_ROOT/local/<name>`. |
| `AUGUR_MAX_BODY_BYTES` | `268435456` (256 MB) | Request body cap. Base64 adds about 33% to file sizes. |
| `AUGUR_MAX_CAPTURE_BYTES` | `68719476736` (64 GiB) | Cap on a capture zip upload, and separately on what it unpacks to. |
| `AUGUR_MAX_CAPTURE_ENTRIES` | `200000` | Cap on files in a capture zip (a run has one depth PNG per two camera frames). |
| `AUGUR_FFMPEG`, `AUGUR_FFPROBE` | `ffmpeg`, `ffprobe` on PATH | Used for capture summaries and frame sampling (the Docker image has them). |
| `AUGUR_IMPORT_WORKERS` | hardware profile: `1` below ~24 GiB of RAM | Capture imports (`POST /captures/<id>/jobs/spatial`) that run at once, on the CPU beside the GPU job. Each 4K decode is memory heavy. |
| `AUGUR_GPU_SLOTS` | hardware profile: `2` on 12 GiB, `3` from ~24 GiB (`1` without `fcntl`, e.g. Windows) | Spatial jobs that run at once. Each worker flocks `AUGUR_GPU_LOCK` before its first CUDA call, so only one is on the GPU; the others download, seed LiDAR or solve SfM on the CPU meanwhile (their wait does not count against the timeout). Every other kind runs alone. `1`: one job at a time. Each extra slot holds a prepared job's frames in RAM. |
| `AUGUR_GPU_LOCK` | `$LOCAL_STORAGE_ROOT/.gpu.lock` | The GPU lock file. reconstruction.json `gpu_slot` records each job's prepare, wait and held seconds. |
| `AUGUR_CANCEL_GRACE` | `60` | Seconds a worker that polls its cancel marker gets before the server kills it. |
| `AUGUR_PYTHON_<KIND>` | the server's Python | Interpreter (venv) for that kind. |
| `AUGUR_PYTHONPATH_<KIND>` | empty | Extra import paths, placed after `local/`. |
| `AUGUR_TIMEOUT_<KIND>` | spatial: 1.5x its planned work (frames x steps), at least 3600; panorama/worldgen 3600, viewcrafter 7200, framecrafter/object 10800 | Seconds. These are the cloud defaults; consumer GPUs may need more. |

`<KIND>` is one of `SPATIAL FRAMECRAFTER VIEWCRAFTER PANORAMA WORLDGEN OBJECT`.

- **Passed through to workers unchanged:** `CUDA_VISIBLE_DEVICES HF_HOME TORCH_HOME
  SPATIAL_MODELS FRAMECRAFTER_ROOT MODEL_ROOT LORA_ROOT WORK_ROOT UPSCALER_MODEL_DIR WORLDGEN_ROOT
  CUDA_HOME CPATH LIBRARY_PATH TRITON_CACHE_DIR`.
- **Set by the server for each job:** `JOB_ID`, `GCS_BUCKET=local`, `LOCAL_STORAGE_ROOT`,
  `PYTHONPATH`, `PYTHONUNBUFFERED=1`.
- **Defaults copied from the startup scripts** (your own environment overrides them):
  `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True` (panorama),
  `DIFFSYNTH_DOWNLOAD_SOURCE=huggingface` (framecrafter), `ATTN_BACKEND=xformers` (object).

## Dashboard

Open `http://127.0.0.1:8787/` in a browser. The tab and the open job live in the URL hash (`#tab=objects`,
`#tab=jobs&job=<id>`), and the tabs take arrow keys.

- **Worlds**: Captures (see below) and the spatial, cinematic and worldgen jobs, with **View in 3D**
  and **Play cinematic**.
- **Objects**: make a model from a text prompt or one reference image at preview, high or ultra
  quality (`POST /jobs/object`), and browse the object jobs.
- **Panoramas**: render a 360° image from a prompt; **Make 3D world** turns a finished one into a
  worldgen job.
- **Jobs**: every job, the raw New job form, and job detail (artifacts, worker log, View in 3D).

**View in 3D** opens a full-window viewer (Esc closes it). It downloads the file with the API key,
then draws it in the browser:

- **Splat**: `scene-splat.ply` (else `scene.splat`, or a worldgen `worlds/<id>-world.ply`) with
  `@mkkellogg/gaussian-splats-3d`, starting at `reconstruction.json`'s `viewer_camera` (worldgen:
  its manifest's `start`). The orbit axis is world up, never the camera's own up (that carries the
  phone's roll and pitch): `reconstruction.json` `"up"` when present, else +Y, except older DA3 jobs
  whose world is the first camera's OpenCV frame (y down), detected by `viewer_camera.up` pointing
  down. The arrow keys pan and no longer roll; **Level** turns the view to the horizon with no roll.
- **Walk mode** (on by default when the job has cameras; the **Walk** button toggles it): Street-View-like
  moves at eye height along the capture path (`static/walk.js`). Points ~1 m apart are built in the
  browser from `walk_path.json` when the job has one, else from `reconstruction.json` `extrinsic` (the fitted
  cameras, smoothed); a point within 0.6 m of an earlier one is reused, which links passes that revisit a
  place. You only ever move along those links, so never through a wall the capture did not cross. Drag
  looks around (yaw/pitch about world up, no roll), a click on the floor, a dot or an arrow glides there
  (0.6-4 s, eased), Up/W and Down/S step, Left/Right/A/D turn 30°, the wheel zooms the field of view, and
  **Play walk** replays `walk_path.json` (its timing, view and hfov), else the capture walk at 1.2 m/s.
  Floor dots and clicks assume the floor 1.4 m below the camera (`EYE_DROP_M`); dots of other passes show
  through walls, but a click on one still walks the linked path.
- **Points** (`scene.ply`), **GLB** (`scene.glb`) and **Cinematic** (`cinematic.mp4`) are one click
  away; use them if a splat fails to load.
- **Objects**: the delivered `.glb` with three.js under neutral studio lighting (RoomEnvironment).
  Textures are WebP (`EXT_texture_webp`), which the browser decodes. No Draco, meshopt or KTX2
  decoders are bundled, because the object worker doesn't produce them.

Closing the viewer or switching views frees its WebGL context, workers and blob URLs at once. The
same GPU runs the jobs.

**Download** (in the viewer, and on a finished job's detail): the splat (`scene-splat.ply`), the compact
`scene.splat`, the point cloud (`scene.ply`), the `.glb` when there is one, and **Offline viewer (.zip)**.
That zip, `GET /jobs/<id>/viewer.zip`, holds `index.html`, the same `viewer.js` and vendored libraries,
the splat and `scene.json` (splat file, start camera, world up, cameras and `walk_path.json` for walk mode), and opens the same level view with no
Augur server and no network. Browsers block module scripts and `fetch()` on `file://` pages, and the
splat can be hundreds of MB, so it is not embedded: run the bundled `serve.py` (Python 3 stdlib; it
serves the folder on `127.0.0.1:8800` and opens the browser) or any static server in the folder.

The libraries are vendored under `static/vendor/` (versions, sources and hashes are in its
README), so the dashboard works offline. Only the Geist fonts come from Google Fonts, with a system
font fallback. `GET /static/<path>` serves `.js` and `.wasm` files from `local/static/` and nothing
else. It needs no key, like `/`, because module imports can't send one.

## API

When `AUGUR_API_KEY` is set, every endpoint except `/health`, `/` and `/static/` needs
`Authorization: Bearer $AUGUR_API_KEY`; when it is empty, drop the header. All bodies and
responses are JSON. Errors come back as `{"error": "..."}` with one of these codes:

| Code | Meaning |
|---|---|
| 400 | Invalid input |
| 401 | Missing or wrong bearer token |
| 404 | Unknown job, kind or file |
| 409 | Source job is not complete; capture has too few video frames |
| 411 | Capture upload without a Content-Length |
| 413 | Body, capture or unpacked capture too large |
| 503 | World model is not available |

```bash
export AUGUR=http://127.0.0.1:8787 AUTH="Authorization: Bearer $AUGUR_API_KEY"
```

### `POST /jobs/{kind}`: submit a job

The body is `{"request": {...}, "files": {"<name>": "<base64>"}}`.

- `request` is the same JSON body the cloud controller endpoint took.
- File names must be plain basenames matching `[A-Za-z0-9._-]`.
- The response is `202 {"job_id", "kind", "status_url"}`. Job ids are server-generated
  (32 hex characters).

| Kind | `request` | `files` |
|---|---|---|
| `spatial` | `image_urls` (https:// or gs://), `output_format`, `confidence_percentile`, `max_points` | Images. Each is stored at `spatial-jobs/<id>/inputs/<name>` and appended to `image_urls` as a `gs://local/...` URL, in the order given. Uploads also turn on the Gaussian fit that the cloud upload endpoint enabled. |
| `cinematic` | `source_job_id` (a complete spatial job), `preset` (orbit, dolly, crane or drone), `duration`, `focal_length`, `seed`, `fidelity`, `resolution` | None. Like the cloud controller, this runs `framecrafter` when the source job has 3 or more images and `viewcrafter` otherwise. |
| `framecrafter`, `viewcrafter` | Same as `cinematic`, but forces that engine | None |
| `panorama` | `prompt` (3-2000 characters), `seed`, `steps`, `detail_mode`, `candidate_count` | None |
| `worldgen` | `panorama_url`: the `image_url` from a complete panorama job's status (`/outputs/<name>`). Also `quality`, `description`, `scene_type`. | Optional: one exact 2:1 panorama image instead of `panorama_url` |
| `object` | `mode` (text, image or scan), `prompt` (text mode), `quality` (preview, high or ultra) | Image mode: one image. Scan mode: 12-240 photos, or one video. |

```bash
# reconstruction from uploaded photos
{ printf '{"request":{},"files":{"a.jpg":"%s",' "$(base64 -w0 a.jpg)"
  printf '"b.jpg":"%s"}}' "$(base64 -w0 b.jpg)"; } | curl -s -H "$AUTH" --data-binary @- $AUGUR/jobs/spatial
# cinematic from that reconstruction once it is complete
curl -s -H "$AUTH" -d '{"request":{"source_job_id":"'$JOB'","preset":"orbit","duration":8}}' $AUGUR/jobs/cinematic
curl -s -H "$AUTH" -d '{"request":{"prompt":"a sunlit reading room with oak shelves"}}' $AUGUR/jobs/panorama
curl -s -H "$AUTH" -d '{"request":{"panorama_url":"/outputs/'$PANO'-panorama-8k.png"}}' $AUGUR/jobs/worldgen
curl -s -H "$AUTH" -d '{"request":{"mode":"text","prompt":"a brass desk lamp"}}' $AUGUR/jobs/object
printf '{"request":{"mode":"image"},"files":{"lamp.png":"%s"}}' "$(base64 -w0 lamp.png)" |
  curl -s -H "$AUTH" --data-binary @- $AUGUR/jobs/object
```

### `GET /jobs/{id}`: status and artifacts

```bash
curl -s -H "$AUTH" $AUGUR/jobs/$JOB
```

The response looks like this:

```json
{"job_id": "...", "kind": "panorama", "state": "running", "queue_position": 0,
 "status": {"type": "progress", "progress": 34, "message": "Generating panorama candidate 1/3"},
 "artifacts": [{"name": "jobs/<id>/worker.log", "url": "/files/jobs/<id>/worker.log", "bytes": 1234}]}
```

- **`state`** is set by the server: `preparing` (capture jobs only, see Captures), `queued`,
  `running`, `complete`, `error` or `cancelled`. `queue_position` appears only while the job is queued;
  while it is preparing, `status` is the server's `{"state": "preparing", "message"}`.
- **`status`** is the worker's own `status.json`, unchanged:
  - spatial, framecrafter and viewcrafter use `state`/`progress`/`message`;
  - panorama, worldgen and object use `type`/`progress`/`message`.

  If a worker dies, times out or is killed without writing a final status, the server writes an
  `error` or `cancelled` status for it in the same format.
- **`artifacts`** lists every file of the job:
  - `request.json`, `status.json`, inputs, outputs, and `worker.log` (the worker's
    stdout/stderr);
  - panorama, worldgen and object also include files under `panoramas/<id>-*`,
    `worlds/<id>-*` and `model-delivery/<id>/`.

  URLs inside `status` are still the cloud controller's paths. Map them to `/files/` like this:

  | URL in `status` | Download from |
  |---|---|
  | `/outputs/<n>` | `/files/panoramas/<n>` |
  | `/worlds/<n>` | `/files/worlds/<n>` |
  | `/api/models/delivery/<id>/<n>` | `/files/model-delivery/<id>/<n>` |

  Spatial `status.artifacts` names are relative to `spatial-jobs/<id>/`.

### `POST /jobs/{id}/cancel`

```bash
curl -s -H "$AUTH" -X POST $AUGUR/jobs/$JOB/cancel
```

- **Queued job:** removed from the queue. Response `{"state": "cancelled"}`.
- **Running job:** response `{"state": "cancelling"}`.
  - Panorama, worldgen and object get their `cancel` marker file and `AUGUR_CANCEL_GRACE` seconds
    to stop themselves.
  - Spatial, framecrafter and viewcrafter have no cancel support and are stopped at once.
  - Stopping means SIGTERM to the worker's whole process group, then SIGKILL 60 s later.
- **Finished job:** nothing changes; the response carries its final state.

### `GET /jobs/{id}/viewer.zip`: offline 3D view

A spatial job's splat with the dashboard's viewer (see Dashboard). Same key rule as `/files/`; 404 when
the job has no `scene-splat.ply` or `scene.splat`. Streamed without a Content-Length (the connection end
marks the end), the splat stored uncompressed.

```bash
curl -s -H "$AUTH" -o viewer.zip $AUGUR/jobs/$JOB/viewer.zip && unzip viewer.zip && python augur-*/serve.py
```

### `POST /jobs/{id}/robot_sim`, `GET /robots`: robots in the captured scene

Runs `spatial/service/robot_sim.py` (CPU MuJoCo 3.9 in the models venv, never the GPU, one run at a time)
on a finished spatial job: the scene's collision geometry becomes a heightfield (geometry above the robot
is dropped, so doorways stay open), the robot is placed at `spawn` (Augur world, metres, +Y up) facing
`yaw` (radians about +Y, 0 = +X), and its walking policy follows `cmd` for `seconds` (at most 60).
Booster K1/T1/T2 use booster_deploy's policies, Unitree G1/H1/H1-2 unitree_rl_gym's, Go2/B2 only stand.
Blocks until done (tens of seconds); 409 while another run is going. The answer has `outcome` (fell,
collisions, distance) and `files`; outputs stay in `spatial-jobs/<id>/robot_sim/<run>/`: `rollout.json`
(50 Hz world poses of every body, `[x, y, z, qx, qy, qz, qw]`), `outcome.json`, `scene.xml` + `scene.hfield`.
A rollout is simulated (synthetic) data. `GET /robots` lists the robots (`/mnt/models/robots/web/robots.json`,
with each one's licence and a measured flat-floor check); `GET /robots/<id>.glb` is its model, one node per body.

```bash
curl -s -H "$AUTH" --json '{"robot":"k1","spawn":[-7.3,-1.07,-5.7],"yaw":0,"cmd":{"vx":0.5,"wz":0},"seconds":8}' $AUGUR/jobs/$JOB/robot_sim
```

### `GET /files/<path>`: download

The path is relative to the bucket, for example `spatial-jobs/<id>/scene.splat`. Paths that
escape the storage root get a 400. The content type comes from the file extension.

```bash
curl -s -H "$AUTH" -o scene.splat $AUGUR/files/spatial-jobs/$JOB/scene.splat
```

### `GET /health` (no auth)

```bash
curl -s $AUGUR/health
# {"status":"ok","auth":true,"gpus":[{"name":"NVIDIA GeForce RTX 3080","memory_total":"10240 MiB"}],"queue_length":0,"running":null}
```

`gpus` comes from `nvidia-smi` and is empty if it is not installed. `auth` says whether the server
wants a bearer token; the dashboard hides its key box when it is false.

### Captures: iOS capture runs to spatial jobs

The dashboard's **Captures** panel (Worlds tab) does all of this with a progress bar. A capture with
ARKit poses and LiDAR depth becomes a `"geometry": "lidar"` job (up to 1000 frames, no DA3); see
[CAPTURE_DEPTH.md](CAPTURE_DEPTH.md). By hand:

```bash
# 1. Upload a zipped run folder. The body is the raw zip, streamed to disk (not base64, not JSON).
curl -s -H "$AUTH" -T 6F1A...zip $AUGUR/captures/6F1A...zip      # 201 {"capture_id": ..., "summary": {...}}
# 2. List, or read one.
curl -s -H "$AUTH" $AUGUR/captures
curl -s -H "$AUTH" $AUGUR/captures/$CAPTURE
# 3. Make a spatial job from it: 202 at once, then the server samples photos (and poses) and queues it.
curl -s -H "$AUTH" -d '{"frames": 24}' $AUGUR/captures/$CAPTURE/jobs/spatial
```

- **`PUT /captures/<name>`.** `<name>` is a plain file name (`[A-Za-z0-9._-]`), kept as a label.
  It needs a `Content-Length`. The zip lands in `captures/<capture_id>/`, is unpacked into
  `bundle/` and deleted. The upload is refused (and nothing is kept) if the zip:
  - is over `AUGUR_MAX_CAPTURE_BYTES`, or unpacks to more than that;
  - has more than `AUGUR_MAX_CAPTURE_ENTRIES` entries;
  - has an entry with an absolute, drive-letter, backslash or `..` path, or a symlink.
  Every target path also goes through `localgcs`, which refuses names that escape storage.
  The run folder may be at the zip root or one or more folders down (Files' Compress adds one).
- **Summary** (`capture.json`, returned by all three reads): `run_id`, `device` (only if the
  on-device `metadata.json` exists), `started_at`/`ended_at` (Unix seconds), `duration_s`,
  `streams`, `video` (`segments`, `frames`, `width`, `height`, `rotation`), `poses`,
  `posed_frames`, `has_poses`, `has_intrinsics`, `has_depth`/`depth_frames`, `imu_samples`,
  `has_mesh`, `has_audio`, `problems` (plain-English findings), and `jobs` made from it.
- **`POST /captures/<id>/jobs/spatial`.** Body, all optional: `frames` (3-100, default 24),
  `use_poses` (default true), plus any spatial request field (`max_points`, ...). Needs
  `ffmpeg`. The response is `202 {"job_id", "kind", "status_url", "capture_id", "state": "preparing"}`,
  sent before any frame is decoded (an unknown capture is still a 404).
  - **Preparing.** The import (minutes of ffmpeg decoding for a long 4K HEVC run) runs on its own
    CPU thread pool, `AUGUR_IMPORT_WORKERS` (default 1) imports at a time, so it overlaps whatever
    job is on the GPU; the GPU runner takes the next queued job as soon as one finishes. Meanwhile
    the job reads as `preparing`, with a message (waiting for a free import slot, or importing).
    capture_import reports no finer progress. When the import ends, the job joins the GPU queue.
    If it fails, the job ends in `error` and its `status` keeps the import's `message` and HTTP
    `code` (400 bad options, 409 too few usable frames, 503 no `ffmpeg`, ...). Cancelling a
    preparing job ends it at once; an import already running finishes in the background and is
    thrown away. The import's report (`frames`: segment, index, frame id, timestamp, sharpness of
    each photo; `poses`, `poses_note`, `geometry`, `vetting`) is `capture_report` in the job's
    `request.json`.
  - **Which frames.** With poses: farthest-point sampling over camera position plus view
    direction (1 m per unit of direction), among frames whose tracking was `normal`. Without:
    even spacing in time. Each pick then competes with the frames 2 and 4 either side of it,
    scored by variance of the Laplacian on a grey decode 480 px on the long side (aspect kept); the sharpest wins.
  - **Poses.** Passed as `extrinsics`/`intrinsics` only when every chosen frame has a pose and the
    video size matches the intrinsics (checked through the recorded field of view). Then the
    frames are decoded with `-noautorotate`, in the sensor layout the intrinsics describe.
    Conversion: ARKit camera-to-world `T` (camera x right, y up, looking down -z) becomes
    OpenCV world-to-camera `inv(T @ diag(1, -1, -1, 1))`, 4x4. That is what
    `spatial/service/worker.py` `unproject()` and DA3 `inference(extrinsics=(N,4,4) w2c,
    intrinsics=(N,3,3) pixels)` take (DA3 `docs/API.md` "extrinsics"/"intrinsics"). `K` is the
    pose's 3x3 in pixels of the captured image, which is the movie's coded size. Otherwise the
    photos are decoded upright and DA3 estimates cameras itself.
  - The photos become the job's uploaded inputs (`spatial-jobs/<job>/inputs/`), so the job gets
    the same Gaussian-refinement defaults as any upload.

### `POST /decide`: Physical World Model

```bash
curl -s -H "$AUTH" --data-binary @decide.json $AUGUR/decide
```

Request body (nested JSON lists):

| Field | Shape / values |
|---|---|
| `state` | [4][31] |
| `history` | [1..8][204] |
| `candidate_actions` | [8][8] |
| `goal.task_id` | `PickCube-v1`, `PushCube-v1` or `PegInsertionSide-v1` |
| `goal.task_geometry` | [6] |
| `goal.task_geometry_mask` | [6] |
| `goal.previous_action` | [8], optional |
| `goal.decision_index` | optional |

The response has every `Decision` field:

- `selected_index`, `selected_action` [8], `predicted_successor` [4][31]
- `expected_utility`, `uncertainty`, `regret_q90`, `catastrophic_probability`
- `decision_source` (`learned` or `analytic_fallback`)
- `diagnostics`, where `execution_authorized` is always false

## iOS capture bundles

What the Sixthsense capture app (`capture-app-ios`, commit 46473d4) leaves on the phone, read from
its source. Paths are under `Sources/CaptureApp/` unless noted. No real capture file was available,
so this is the format as the code writes it.

**Container.** There is no export or share feature. Each finished run is a plain folder,
`Documents/Runs/<runId>/`, shown in the Files app as On My iPhone › Capture › Runs
(`App/AppContainerBootstrap.swift:323-328`, `Infrastructure/Upload/CaptureRunCollector.swift:114-116`;
`UIFileSharingEnabled` in `App/Capture-Info.plist:14`). Get it off the phone as a zip: in Files,
long-press the run folder, Compress, then AirDrop or copy the `.zip`. Or copy the folder through
Finder / iTunes file sharing and zip it on the computer. Augur takes the zip. Folders, tars and
single files are not accepted.

**Layout.** Stream files keep their path below their type folder
(`CaptureRunCollector.swift:205-224`). Folder names are `StorageAssetType`
(`Domain/Protocols/StorageProvider.swift:3-10`).

| Path in the run folder | Content | Source |
|---|---|---|
| `run.json` | `{"id": UUID, "startedAt", "endedAt"}`. Dates are Swift's default: seconds since 2001-01-01. `sealed.json`, `upload-error.json` and `claiming.json` are upload bookkeeping. | `CaptureRunCollector.swift:18-28, 91-99, 199-200` |
| `video/capture_bundle/<segmentID>.mov` | HEVC, one file per rolling segment, named so they sort in capture order. | `Infrastructure/HEVC/HEVCRecordingImpl.swift:508-520` |
| `metadata/capture_bundle/video/<segmentID>_frames.ndjson` | One line per frame offered to that segment: `frameID`, `sourceTimestampSeconds`, `segmentID`, `dropped`, `dropReason`, monotonic encode times. | `HEVCRecordingImpl.swift:516-520, 773-837`; `Domain/Protocols/HEVCRecordingPipeline.swift:114-123` |
| `metadata/capture_bundle/pose.jsonl` | One `PoseRecord` per posed camera frame (below). | `Infrastructure/Pose/PoseCaptureImpl.swift:290-299`; `Domain/Protocols/PoseCapturePipeline.swift:30-110` |
| `metadata/capture_bundle/tracking_interruptions.json` | Limited / not-available tracking spans. | `PoseCaptureImpl.swift:362-380` |
| `depth/capture_bundle/depth/frame_%08d.png` | LiDAR depth, 16-bit PNG in millimetres, every 2nd camera frame (15 Hz). | `Infrastructure/Depth/DepthCaptureImpl.swift:280-292`; `Infrastructure/Services/CaptureRunRecorder.swift:39-43, 306-317` |
| `depth/capture_bundle/confidence/frame_%08d.png` | ARKit depth confidence. | `DepthCaptureImpl.swift:370-377` |
| `metadata/capture_bundle/metadata/depth_metadata_stream.ndjson` | Per-depth-frame records. | `DepthCaptureImpl.swift:470-489` |
| `imu/capture_bundle/imu.jsonl` | ~100 Hz: `sampleID`, `sourceTimestamp`, `synchronizedTimestamp`, `accelerometer`, `gyroscope`, `gravity`, `rotationRate`, `attitudeQuaternion`, `attitudeEuler`, `references` (nearest RGB/depth/pose ids). | `Infrastructure/IMU/IMUCaptureImpl.swift:410-427`; `Domain/Protocols/IMUCapturePipeline.swift:83-95` |
| `audio/capture_bundle/audio.wav` | Microphone, if allowed. | `Infrastructure/Audio/AudioCaptureImpl.swift:481-488` |
| `mesh/capture_bundle/mesh/mesh.ply` (+ `.obj`, `.mtl`) | ARKit scene mesh, binary PLY, anchors appended. | `Infrastructure/Mesh/MeshCaptureImpl.swift:1147-1149`; `CaptureRunRecorder.swift:130-137` |
| `metadata/capture_bundle/synchronization/sync.json` | Lockstep sidecar, schema 2.0.0. The backend rejects it, so the uploader skips it. | `Infrastructure/Lockstep/SyncMetadataWriter.swift:13`; `Infrastructure/Upload/CaptureRunPackager.swift:134-138` |
| `metadata/capture_bundle/{manifest,metadata}.json` | On-device bundle documents with `deviceModel`, if the bundle assembler ran. | `Infrastructure/BundleAssembly/CaptureBundleAssemblyImpl.swift:447-460`; `Domain/Protocols/CaptureBundleAssembly.swift:162-165` |

**Manifest.** The run folder has no backend manifest. `manifest.json` (schema `1.0`: `capturedAt`,
`assets[] {key, type, bytes, sha256, timestamp, stream}`, `sync {referenceClock, maxSkewMs,
streams[] {id, offsetMs, rateHz}}`) and `signature.json` are built in memory at upload
(`Domain/Protocols/Upload/BackendManifest.swift:10-71`; backend `src/validation/schema/manifest.schema.ts:17-62`).
There, multi-file streams are tarred one asset per stream: `rgb` 30 Hz, `depth` 15, `imu` 100,
`audio` 48000, `mesh` 1, `metadata` 30 (`CaptureRunPackager.swift:228-238`).
`shared-schemas` (`schemas/v1/pose-line.schema.json`) describes a different pose line
(`timestamp_ns`, `position_m`, `orientation_xyzw`) that the iOS app does not write.

**Video.** Each movie is `ARFrame.capturedImage` at the camera's own size (e.g. 1920x1440,
4:3), in the sensor's landscape layout. How the phone was held is only a display rotation on the
track (90 for portrait) (`CaptureRunRecorder.swift:280-303, 384-420`;
`HEVCRecordingPipeline.swift:30-34`). Frames are not reordered (`HEVCRecordingImpl.swift:28`;
default `allowsFrameReordering: false`, `HEVCRecordingPipeline.swift:41`). Sample PTS is
`ARFrame.timestamp` (`CaptureRunRecorder.swift:441-445`), and the movie starts at the first
frame's PTS (`HEVCRecordingImpl.swift:69`).

**Poses and intrinsics.** These are per frame, not fixed.
- `frameID` is the recorder's camera-frame counter. The video timestamps share it, so a pose
  joins a movie frame by `frameID`. Each recorder skips frames while busy, so ids have gaps
  (`CaptureRunRecorder.swift:274-335`).
- `transform.m<row><col>` is `ARCamera.transform`: camera-to-world, ARKit world (y up, gravity
  aligned, metres), camera axes x right, y up, looking down -z. `translationX/Y/Z` and
  `rotationQuaternionX/Y/Z/W` repeat it (`PoseCaptureImpl.swift:10-19, 32-55`).
- `intrinsics` (`fx fy cx cy`, row-major `matrix`) are `ARCamera.intrinsics` in pixels of
  `capturedImage` (`PoseCaptureImpl.swift:61-72`). The record has no image size, but
  `optics.fieldOfViewDegreesHorizontal = 2 atan(width / 2fx)` recovers it (`PoseCaptureImpl.swift:75-79`).
- `trackingState` is `normal`, `limited` or `notAvailable` (`PoseCapturePipeline.swift:5-9`).

**Clock.** Every stream stamps against the device-monotonic ARKit/`CMClock` clock (seconds), with
zero offsets between streams (`CaptureRunPackager.swift:173-187`).

**Glasses.** The smart-glasses camera only reaches this app as a live picture-in-picture over
MultipeerConnectivity. It is not written into the run (capture-app-ios `README.md:69-90`;
`Infrastructure/Glasses/MultipeerGlassesCameraStream.swift`).

**Augur reads:** `run.json`, `video/**/*.mov`, the `_frames.ndjson` beside each movie,
`pose.jsonl`, depth PNG count, IMU line count, and the mesh and audio files' presence. A
segment's poses are used only when its non-dropped timestamp lines equal its movie's frame
count, so line *k* is decoded frame *k*.

## World model note

The model runs on the CPU only (its Round 676 adapter refuses any other device). It has about
0.5M parameters and needs no quantization. It is loaded on the first `/decide` call, and calls
are serialized.

**Trained artifacts.** These are not in the repo. Until they are copied into `worldmodel/`,
`/decide` returns 503 and lists what is missing:

- `build-round736-factorized-belief-value/training-result.json`
- `build-round741-distributional-tail/training-result.json` and `hybrid-freeze.json`
- `build-round676-evaluation/evaluation-custody.json`
- every checkpoint and normalization file those JSON files point to

**Dependencies.** The server's Python needs `numpy` and CPU `torch`. Its import chain also loads
`gymnasium`, `mani-skill` and `h5py` at import time, so install
`worldmodel/requirements-runtime.txt` with the CPU torch wheel. Nothing else in the server needs
non-stdlib packages.

## Limits

- **One GPU per server.** One job runs at a time. For more GPUs, start one server per GPU with
  its own `CUDA_VISIBLE_DEVICES` and `AUGUR_PORT`.
- **Jobs live in memory.** A restart forgets preparing, queued and running jobs, and stopping the server
  kills its running worker.
- **Files are never deleted.** Everything stays under `$LOCAL_STORAGE_ROOT/local/` and is still
  served by `/files/`. The cloud's one-time object delivery cleanup is not replicated, so prune
  that directory yourself.
- **Plain HTTP on loopback.** If the backend runs on another machine, reach the box through an
  SSH tunnel, WireGuard or a TLS proxy. Do not bind `0.0.0.0` on a shared network.
- **Uploads and downloads.** Job uploads are base64 inside the JSON body and are held in memory;
  capture uploads (`PUT /captures/...`) stream to disk.
  Downloads are whole files; Range requests are not supported.
