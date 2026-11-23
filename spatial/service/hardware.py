"""Hardware profile: measure the machine once, derive every size and time limit from it.

One place for the limits that used to be hard-coded for the RTX 5060 laptop. Stdlib only: the
server, the capture importer and the GPU worker all import it, and it never touches CUDA. VRAM
comes from a simulation knob, SPATIAL_VRAM_GB, the size the GPU job read from torch (gpu_slot, after
it holds the GPU lock), or nvidia-smi (a subprocess: no CUDA context in this process). RAM is the
container's MemTotal (or its cgroup limit): under WSL2 that is what %UserProfile%\\.wslconfig gives
the VM, not what the laptop has (local/README.md, "Hardware profile").

Every limit is anchored on today's box, so it gives exactly the old constants there:
RTX 5060 Laptop 8 GB (7.96 GiB), container 11.7 GiB RAM, 16 threads -> Gaussian cap 2.98M
((vram - 2) x 500k), fit side 960, 1000 frames per scan, 2M LiDAR seeds at a 2 cm voxel, 2 GPU
slots, 1 capture import, spatial timeout >= 3600 s. ram_scale is RAM / 12 GiB in quarter steps
(11.7 -> 1.0), so a few MiB of kernel noise never moves a limit.

  VRAM (card) x RAM (container) | Gaussian cap | fit side | frames/scan | LiDAR seeds @ voxel | GPU slots | imports
  8 GB  x 12 GB (today)         |    2,980,000 |      960 |        1000 | 2,000,000 @ 0.0200  | 2 | 1
  8 GB  x 16 GB                 |    2,980,000 |      960 |        1250 | 2,085,999 @ 0.0196  | 2 | 1
  8 GB  x 32 GB                 |    2,980,000 |      960 |        2500 | 2,085,999 @ 0.0196  | 3 | 1
  8 GB  x 64 GB                 |    2,980,000 |      960 |        4000 | 2,085,999 @ 0.0196  | 3 | 2
  12 GB x 12 GB                 |    4,995,000 |      960 |        1000 | 2,000,000 @ 0.0200  | 2 | 1
  12 GB x 16 GB                 |    4,995,000 |      960 |        1250 | 2,500,000 @ 0.0179  | 2 | 1
  12 GB x 32 GB                 |    4,995,000 |      960 |        2500 | 3,496,500 @ 0.0151  | 3 | 1
  12 GB x 64 GB                 |    4,995,000 |      960 |        4000 | 3,496,500 @ 0.0151  | 3 | 2
  16 GB x 12 GB                 |    6,965,000 |      960 |        1000 | 2,000,000 @ 0.0200  | 2 | 1
  16 GB x 16 GB                 |    6,965,000 |      960 |        1250 | 2,500,000 @ 0.0179  | 2 | 1
  16 GB x 32 GB                 |    6,965,000 |     1280 |        1406 | 4,875,500 @ 0.0128  | 3 | 1
  16 GB x 64 GB                 |    6,965,000 |     1280 |        2953 | 4,875,500 @ 0.0128  | 3 | 2
  24 GB x 12 GB                 |   10,995,000 |      960 |        1000 | 2,000,000 @ 0.0200  | 2 | 1
  24 GB x 16 GB                 |   10,995,000 |      960 |        1250 | 2,500,000 @ 0.0179  | 2 | 1
  24 GB x 32 GB                 |   10,995,000 |     1440 |        1111 | 5,000,000 @ 0.0126  | 3 | 1
  24 GB x 64 GB                 |   10,995,000 |     1440 |        2333 | 5,000,000 @ 0.0126  | 3 | 2
  (cards as torch reports them: 7.96 / 11.99 / 15.93 / 23.99 GiB; RAM as MemTotal: 11.7 / 15.6 /
  31.3 / 62.5 GiB; 16 threads. A 6 GiB simulation (sim_vram_gb 6) gives 2,000,000 Gaussians and 1,400,000 seeds at 2.4 cm.
  Cards of 32 GB and more keep the old "unlimited" Gaussian budget.)

Rules (each a function of the profile; per-job request options and the old env knobs still win):
- gaussian_cap: (vram - 2 GiB) x 500k per GiB, i.e. ~2147 B per Gaussian: 2.7x the 790 B the
  refiner estimates for SH 1 + fp32 Adam (gaussian_refiner.fit_bytes_per_gaussian), the safety
  factor today's fits ran at. A measured bytes_per_gaussian (request / SPATIAL_BYTES_PER_GAUSSIAN,
  e.g. reconstruction.json gaussian_refinement.vram.bytes_per_gaussian_observed of a recent job,
  which report() lists as recent_bytes_per_gaussian_observed) replaces it, x1.35 for allocator overhead.
  Recent jobs are only recorded, never applied on their own: an A/B batch must not move its own cap.
- fit_max_side (iPhone LiDAR default; Mentra keeps its 1280 recipe): 960; 1280 from 15 GiB of
  VRAM and 1440 from 23 GiB, but only while RAM still holds 1000 frames at that size (frames sit
  on the host at the fit size, so pixels per frame cost RAM). eval_max_side never scales (960).
- fit_frames_cap: 1000 frames at 960 px per ram_scale (the pixel budget), at the fit side, 100-4000.
- lidar_max_points: 2M x ram_scale, at most 70% of the Gaussian cap (room to grow) and 5M (schema);
  lidar_voxel_m: 2 cm x sqrt(2M / points), at least 1 cm (cell count falls with the voxel squared).
- gpu_slots: 1 + int(ram_scale), at most 3 and threads / 4 (each waiting slot holds a job's frames).
  import_workers: int(ram_scale / 2), at least 1, at most threads / 8 (a 4K decode is RAM heavy).
- spatial_timeout_s: 1.5x the planned work, never under 3600 s (spatial_timeout_s below).
DA3 (photo path) already sizes itself from VRAM (worker.da3_budget; of 60 16:9 views: 280 px x 21 at
6 GiB, 280 px x 53 at 7.96, 392 px x 60 at 12, 476 px x 60 at 16, 504 px x 60 at 24); it reads the
same vram_gb, so a simulated card shrinks it too.
"""
from __future__ import annotations

import glob
import json
import math
import os
import shutil
import subprocess

GIB = 2**30
TODAY = {"vram_gb": 7.96, "ram_gb": 11.68, "cpu_threads": 16}  # the anchor box; also the fallback when unmeasured
# Measured 2026-11-09 (corridor, all fit fixes, job 9b7cbe74): 2.97M Gaussians peaked at 2.26 GB
# allocated / 2.90 GB reserved, ~1.0 KB reserved per Gaussian. 850k per GB keeps ~20% headroom over
# that after the 2 GB reserve (desktop ~1.2 GB, eval and fragmentation): 8 GB card -> ~5.0M (was 2.98M).
RESERVE_GB, GAUSSIANS_PER_GB = 2.0, 975_000  # 5.8M on 8 GB ran at 6.2 GB reserved (job 27f6ef91, 2026-11-09)
FIT_SIDES = ((23.0, 1440), (7.5, 1280), (0.0, 960))  # 1280 on 8 GB: +0.36 dB colour-fit, job 27f6ef91  # VRAM GiB from which a fit side is allowed
EVAL_MAX_SIDE = 960  # held-out scoring size: fixed, or scores stop being comparable across boxes
SIM_KEYS = ("sim_vram_gb", "sim_ram_gb")
# Named profiles: request defaults for a box other than this one, applied only when a job names one
# (request "profile", or AUGUR_PROFILE for every job); the request's own fields still win. Nothing
# here changes a job that names no profile.
# "rental": a rented cloud card (H200 141 GB, 2026-11-20), max quality on the whole card (the first H200 run,
# 310aea16, capped torch at 60 GiB with sim_vram_gb 60 and peaked near 12 GB with 12M Gaussians: the fit draws one
# view per step, so more memory buys nothing until the refiner batches views). Its 12M budget is far over a small
# card's cap, so never name this profile on the laptop. fit_frames_cap lifts the import's RAM-derived frame cap (capture_import).
# da3_model: the largest any-view (pose-conditioned) Depth Anything 3 that is Apache-2.0 on both its model
# card and the DA3 GitHub model table, DA3-BASE. DA3-LARGE(-1.1), DA3-GIANT(-1.1) and the default
# DA3NESTED-GIANT-LARGE are CC BY-NC 4.0 in that table (DA3-LARGE-1.1's card says Apache-2.0: conflicting, so not
# used). Only the LiDAR path's da3_far takes a non-nested model; the photo path refuses one. Fit side stays the
# import's 1280 (1920 measured no gain on blur, 2026-11-17).
PROFILES = {"rental": {"gaussian_budget": 12_000_000, "fit_frames_cap": 4000,
                       "da3_model": "depth-anything/DA3-BASE", "da3_far_views": 96}}
DA3_LICENSES = {"depth-anything/DA3-BASE": "Apache-2.0", "depth-anything/DA3-SMALL": "Apache-2.0",
                "depth-anything/DA3METRIC-LARGE": "Apache-2.0", "depth-anything/DA3MONO-LARGE": "Apache-2.0"}  # else CC BY-NC 4.0


def apply_profile(request: dict) -> dict:
    """The request on top of its named profile's defaults (unchanged when it names none)."""
    name = request.get("profile") or os.environ.get("AUGUR_PROFILE")
    if not name:
        return request
    if name not in PROFILES:
        raise ValueError(f"unknown profile {name!r}; known: {sorted(PROFILES)}")
    return {**PROFILES[name], **request, "profile": name}


def _sim(options: dict | None, key: str) -> float:
    value = (options or {}).get(key) or os.environ.get("AUGUR_" + key.upper())
    return float(value) if value else 0.0


def ram_gb(options: dict | None = None, meminfo: str = "/proc/meminfo") -> tuple[float, float, str]:
    """(total, available) GiB the container may use, and the source. A simulated total keeps what is
    in use now and shrinks only what is left."""
    try:
        with open(meminfo) as handle:
            fields = {line.split(":")[0]: int(line.split()[1]) * 1024 for line in handle if line.split()[1:2]}
        total, available, source = fields["MemTotal"], fields.get("MemAvailable", fields["MemTotal"]), "meminfo"
    except (OSError, KeyError, ValueError, IndexError):  # no /proc (Windows tests): today's box
        total, available, source = TODAY["ram_gb"] * GIB, TODAY["ram_gb"] / 2 * GIB, "assumed"
    try:
        with open("/sys/fs/cgroup/memory.max") as handle:  # a docker mem_limit is below MemTotal
            limit = handle.read().strip()
        if limit.isdigit() and int(limit) < total:
            available, total, source = max(0, available - (total - int(limit))), int(limit), "cgroup"
    except OSError:
        pass
    total, available = total / GIB, available / GIB
    sim = _sim(options, "sim_ram_gb")
    if sim and sim < total:
        return sim, max(0.0, available - (total - sim)), "sim"
    return total, available, source


def nvidia_smi_gb() -> float:
    """Total memory of the first visible GPU (GiB) without a CUDA context; 0 when there is none."""
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=10, check=True).stdout
        return int(out.split()[0]) / 1024  # MiB
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        return 0.0


def profile(options: dict | None = None, torch_vram_gb: float = 0.0) -> dict:
    """What this machine has. options: a job's request (sim_vram_gb / sim_ram_gb simulate a smaller box
    for that job only; AUGUR_SIM_VRAM_GB / AUGUR_SIM_RAM_GB for every job). torch_vram_gb: the card's
    size as the GPU job read it (nvidia-smi is asked otherwise)."""
    real = torch_vram_gb or nvidia_smi_gb()
    sim, env = _sim(options, "sim_vram_gb"), os.environ.get("SPATIAL_VRAM_GB")
    if sim and (sim < real or not real):
        vram, source = sim, "sim"
    elif env:
        vram, source = float(env), "SPATIAL_VRAM_GB"
    else:
        vram, source = real, ("torch" if torch_vram_gb else "nvidia-smi") if real else "none"
    total, available, ram_source = ram_gb(options)
    try:
        threads = len(os.sched_getaffinity(0))
    except AttributeError:
        threads = os.cpu_count() or TODAY["cpu_threads"]
    try:
        disk = shutil.disk_usage(os.environ.get("LOCAL_STORAGE_ROOT") or os.getcwd()).free / GIB
    except OSError:
        disk = None
    simulated = {key: _sim(options, key) for key in SIM_KEYS if _sim(options, key)}
    return {"vram_gb": vram, "vram_source": source, "gpu_total_gb": real, "ram_gb": total,
            "ram_available_gb": available, "ram_source": ram_source, "cpu_threads": threads,
            "disk_free_gb": disk, "simulated": simulated or None}


def gaussian_cap(vram_gb: float, bytes_per_gaussian: float = 0.0) -> int | None:
    """Gaussians a fit may grow to on this card (None: unlimited, cards of 32 GiB and more).
    bytes_per_gaussian > 0: a measured peak per Gaussian (bytes_per_gaussian_observed is torch's
    *allocated* peak), times 1.35: the caching allocator's reserved / allocated peak (1.22-1.29 on the
    corridor, 9e0301cf / 9b7cbe74) plus 5%. At 1.1, 798 B planned 7.3M Gaussians on 8 GB: ~7.5 GB reserved."""
    if vram_gb >= 32:
        return None
    per_gb = GIB / (1.35 * bytes_per_gaussian) if bytes_per_gaussian > 0 else GAUSSIANS_PER_GB
    return max(1, int((vram_gb - RESERVE_GB) * per_gb))


def limits(p: dict | None = None) -> dict:
    """Every derived default for profile p (missing fields: today's box)."""
    p = p or {}
    vram = p.get("vram_gb") or TODAY["vram_gb"]  # no GPU seen (tests, a CPU-only server): today's card
    ram = p.get("ram_gb") or TODAY["ram_gb"]
    threads = p.get("cpu_threads") or TODAY["cpu_threads"]
    ram_scale = max(0.25, round(ram / 12 * 4) / 4)
    pixels = 1000 * 1280**2 * ram_scale  # fitted pixels the host holds: 1000 frames at 1280 px on 12 GiB (16:9 uint8 ~2.8 GB)
    side = next(s for floor, s in FIT_SIDES if vram >= floor and pixels / s**2 >= 1000 or s == 960)
    cap = gaussian_cap(vram)
    points = min(5_000_000, int(2_000_000 * ram_scale), int(0.7 * cap) if cap else 5_000_000)
    return {"ram_scale": ram_scale, "low_vram": vram < 32, "gaussian_cap": cap, "fit_max_side": side,
            "eval_max_side": EVAL_MAX_SIDE, "fit_frames_cap": max(100, min(4000, int(pixels / side**2))),
            "lidar_max_points": points, "lidar_voxel_m": round(max(0.01, 0.02 * math.sqrt(2_000_000 / points)), 4),
            "gpu_slots": max(1, min(3, 1 + int(ram_scale), threads // 4)),
            "import_workers": max(1, min(threads // 8, int(ram_scale // 2))),
            "detail_ram_mb": round(0.5 * (p.get("ram_available_gb") or ram / 2) * 1024)}  # collision_mesh.detail_voxel's budget


def spatial_timeout_s(request: dict, lim: dict | None = None) -> int:
    """Seconds a spatial job may run: 1.5x its planned work, never under the old 3600. Calibrated on
    22287c60 (600 frames, 12000 steps, 960 px, ~3M Gaussians: ~0.105 s per step, ~10 s per held-out
    frame's scoring, 34 min in all); a step costs more with more pixels or Gaussians."""
    lim = lim or limits()
    frames = len(request.get("image_urls") or ())
    every = int(request.get("holdout_every") or 0)
    held = len(request.get("holdout_views") or ()) or (frames // every if every > 1 else 0)
    side = int(request.get("gaussian_render_max_side") or lim["fit_max_side"])
    cap = float(request.get("gaussian_budget") or lim["gaussian_cap"] or 3e6)
    per_step = 0.105 * max(1.0, side / 960) ** 2 * max(1.0, cap / 3e6)
    planned = 300 + int(request.get("optimization_steps") or 600) * per_step + 10 * held + 0.5 * frames
    return max(3600, int(1.5 * planned))


def recent_bytes_per_gaussian(storage_root: str | None = None, jobs: int = 10) -> int | None:
    """Largest bytes_per_gaussian_observed among the last `jobs` fits that recorded one (gaussian_refiner
    "vram"): the measured figure to pass as bytes_per_gaussian. None until a fit has recorded it."""
    root = storage_root or os.environ.get("LOCAL_STORAGE_ROOT")
    if not root:
        return None
    seen = []
    for path in sorted(glob.glob(os.path.join(root, "local", "spatial-jobs", "*", "reconstruction.json")),
                       key=os.path.getmtime)[-jobs:]:
        try:
            with open(path) as handle:
                value = ((json.load(handle).get("gaussian_refinement") or {}).get("vram") or {}).get("bytes_per_gaussian_observed")
        except (OSError, ValueError, AttributeError):
            continue
        if value:
            seen.append(int(value))
    return max(seen) if seen else None


# Request fields and env knobs that override a profile default (report() lists the ones a job used).
OVERRIDES = ("profile", "da3_model", "gaussian_budget", "gaussian_render_max_side", "eval_max_side", "max_points", "bytes_per_gaussian",
             "da3_process_res", "da3_max_views", "detail_voxel_m", "vram_budget_margin_mb", *SIM_KEYS)
ENV_OVERRIDES = ("SPATIAL_VRAM_GB", "SPATIAL_REFINE_MAX_GAUSSIANS", "SPATIAL_REFINE_MAX_SIDE", "SPATIAL_LIDAR_MAX_POINTS",
                 "SPATIAL_LIDAR_VOXEL_M", "SPATIAL_BYTES_PER_GAUSSIAN", "AUGUR_SIM_VRAM_GB", "AUGUR_SIM_RAM_GB",
                 "AUGUR_TIME_FIT_CAP", "AUGUR_GPU_SLOTS", "AUGUR_IMPORT_WORKERS", "AUGUR_TIMEOUT_SPATIAL",
                 "AUGUR_PROFILE", "SPATIAL_DA3_MODEL")


def report(p: dict, request: dict, used: dict | None = None) -> dict:
    """reconstruction.json "hardware": the profile, every derived default, what this job overrode, the
    values it actually ran with (`used`), its planned timeout, and the measured bytes per Gaussian."""
    lim = limits(p)
    measured = recent_bytes_per_gaussian()
    return {"profile": {k: round(v, 3) if isinstance(v, float) else v for k, v in p.items()}, "limits": lim,
            "used": used or {}, "planned_timeout_s": spatial_timeout_s(request, lim),
            "profile_defaults": PROFILES.get(request.get("profile") or ""),
            "overrides": {**{k: request[k] for k in OVERRIDES if k in request},
                          **{k: os.environ[k] for k in ENV_OVERRIDES if os.environ.get(k)}},
            "recent_bytes_per_gaussian_observed": measured,
            "gaussian_cap_at_recent": gaussian_cap(p.get("vram_gb") or TODAY["vram_gb"], measured) if measured else None}
