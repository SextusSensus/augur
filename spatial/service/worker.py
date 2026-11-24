"""Spatial job worker: DA3 / LiDAR / SfM worlds, Gaussian fit, cinematic fly-through, publish.

walk_path.json (cinematic_mode "walk", next to cinematic.mp4; artifacts.walk_path in reconstruction.json)
is the synthetic walk the cinematic renders, for a web viewer to replay:
  schema "augur.walk_path.v1"; frame: the published world (reconstruction.json extrinsic, scene.splat),
  metres, +Y up (ARKit gravity, or level_rotation for photo worlds); camera: three.js convention
  (looks down -Z, +Y up, +X right).
  fps (sample rate of the arrays, 10), video_fps (30), aspect (video width / height), hfov_deg (base),
  path_length_m, speed_m_s (cruise), duration_s, eye_height_m,
  t[i] (s from the walk's start), position[i] [x, y, z], quaternion[i] [x, y, z, w] (camera-to-world),
  hfov[i] (degrees across the video's width; narrower where the walk zooms in on fitted splat).
  Interpolate positions linearly and quaternions with slerp. The video may start/end a few frames
  later/earlier (flythrough.first_frame, skipped_empty: empty ends cut).
"""
from __future__ import annotations

import functools
import json
import math
import os
# gsplat JIT-builds one shared kernel cache (TORCH_EXTENSIONS_DIR). Every job path must build it with
# the same archs as worker-bootstrap.sh, or LiDAR and photo jobs rebuild it for each other (~11 min).
os.environ.setdefault("TORCH_CUDA_ARCH_LIST", "8.0;8.6;12.0")
# A rebuild runs torch's default of one compile per CPU (16 here): next to an object job that swapped the 12 GB VM
# and stalled Docker on 2026-11-11. Two at a time take ~15 min and leave memory for the rest.
os.environ.setdefault("MAX_JOBS", "2")
if os.environ.get("LOCAL_STORAGE_ROOT"):
    import localgcs as storage  # local GPU box: same Blob API over a directory
else:
    from google.cloud import storage
import struct
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

import numpy as np
import torch
import imageio_ffmpeg
from PIL import Image
from plyfile import PlyData, PlyElement
from depth_anything_3.api import DepthAnything3

import hardware  # stdlib: this machine's limits (hardware.py); never touches CUDA

from gaussian_refiner import (SH_C0, evaluate_views, exposure_gains, interpolate_pose_corrections, isolated, orient_discs,
                              refine_gaussians, render_video, render_views, seed_rows)
import blocks
import compact  # numpy + torch: contribution pruning helpers and the scene.spz export

# gsplat compiles its CUDA extension on first use and discovers Ninja from PATH.
os.environ["PATH"] = f"{Path(sys.executable).parent}{os.pathsep}{os.environ.get('PATH', '')}"


PROJECT_ID = os.environ.get("GOOGLE_CLOUD_PROJECT")
BUCKET = os.environ["GCS_BUCKET"]
JOB_ID = os.environ["JOB_ID"]
PREFIX = f"spatial-jobs/{JOB_ID}"

# LiDAR knobs (local/CAPTURE_DEPTH.md). A depth pixel counts as a measurement only when ARKit rates
# it high confidence, it is within the range iPhone LiDAR actually measures (sparse and
# interpolated beyond ~5 m), and it is not a flying pixel on a depth edge.
LIDAR_MAX_M = float(os.environ.get("SPATIAL_LIDAR_MAX_M", 5.0))
LIDAR_MIN_CONFIDENCE = int(os.environ.get("SPATIAL_LIDAR_MIN_CONFIDENCE", 2))  # ARConfidenceLevel 0 low, 1 medium, 2 high
LIDAR_EDGE_FRAC = float(os.environ.get("SPATIAL_LIDAR_EDGE_FRAC", 0.08))  # 3x3 spread above this fraction of the depth
LIDAR_VOXEL_M = float(os.environ.get("SPATIAL_LIDAR_VOXEL_M", 0))  # 0: the hardware profile's (2 cm on today's box)
DEPTH_LOSS_WEIGHT = float(os.environ.get("SPATIAL_DEPTH_LOSS_WEIGHT", 0.5))  # x L1 of inverse depth (1/m)
MIN_HOLDOUT_PSNR = float(os.environ.get("SPATIAL_MIN_HOLDOUT_PSNR", 18.0))
DRIFT_WINDOWS = int(os.environ.get("SPATIAL_DRIFT_WINDOWS", 6))
DRIFT_WARN_RATIO = float(os.environ.get("SPATIAL_DRIFT_WARN_RATIO", 2.0))
EVAL_TRAIN_VIEWS = int(os.environ.get("SPATIAL_EVAL_TRAIN_VIEWS", 100))  # fitted views scored (evenly spaced)
DRIFT_MIN_M = float(os.environ.get("SPATIAL_DRIFT_MIN_M", 0.05))  # a late residual under this is not drift worth flagging
FLYTHROUGH_FRAMES = int(os.environ.get("SPATIAL_FLYTHROUGH_FRAMES", 450))  # 15 s at 30 fps: the shortest video


def flythrough_frames(cameras: int) -> int:
    """Video length that follows the capture: ~1.5 frames per fitted camera, 15-60 s. A fixed 15 s turned a
    4-min walk into a 16x fast-forward (every head turn a whip-pan)."""
    return max(FLYTHROUGH_FRAMES, min(1800, int(1.5 * cameras)))
FLYTHROUGH_HFOV_DEG = float(os.environ.get("SPATIAL_FLYTHROUGH_HFOV_DEG", 75))
FLYTHROUGH_CLEARANCE_M = float(os.environ.get("SPATIAL_FLYTHROUGH_CLEARANCE_M", 0.3))
FLYTHROUGH_MIN_COVERAGE = float(os.environ.get("SPATIAL_FLYTHROUGH_MIN_COVERAGE", 0.85))
PATH_MAX_OFFSET_M = float(os.environ.get("SPATIAL_FLYTHROUGH_MAX_OFFSET_M", 0.15))  # smoothed path stays this close to the real one
# cinematic_mode "walk" (walk_path): a synthetic Street-View-like walk instead of following the phone.
WALK_SPEED_M_S = float(os.environ.get("SPATIAL_WALK_SPEED_M_S", 1.1))  # cruise; per job: cinematic_speed
WALK_SPACING_M = float(os.environ.get("SPATIAL_WALK_SPACING_M", 0.75))  # spline knots along the real walk
WALK_MAX_OFFSET_M = float(os.environ.get("SPATIAL_WALK_MAX_OFFSET_M", 0.25))  # never further from the real walk
WALK_LOOKAHEAD_M = float(os.environ.get("SPATIAL_WALK_LOOKAHEAD_M", 1.75))  # looks along the path this far ahead
WALK_MAX_YAW_DEG_S = float(os.environ.get("SPATIAL_WALK_MAX_YAW_DEG_S", 35))  # turn-rate limit (slows at corners)
WALK_PITCH_DEG = float(os.environ.get("SPATIAL_WALK_PITCH_DEG", -5))  # slightly down, no roll
WALK_ACCEL_M_S2 = float(os.environ.get("SPATIAL_WALK_ACCEL_M_S2", 0.5))  # ease in/out at the ends (and corners)
WALK_HFOV_DEG = float(os.environ.get("SPATIAL_WALK_HFOV_DEG", 65))  # per job: cinematic_hfov
WALK_MIN_HFOV_DEG = float(os.environ.get("SPATIAL_WALK_MIN_HFOV_DEG", 45))  # zoom floor when the capture HFOV is unknown (photo path)
WALK_MIN_COVERAGE = float(os.environ.get("SPATIAL_WALK_MIN_COVERAGE", 0.9))  # under it: turn toward the capture's view, then zoom
WALK_MIN_S = float(os.environ.get("SPATIAL_WALK_MIN_S", 15))
WALK_MAX_S = float(os.environ.get("SPATIAL_WALK_MAX_S", 180))


def cinematic_options(request: dict) -> dict:
    """Per-job cinematic knobs (video only; the fit and the saved splat are unchanged):
    cinematic_supersample (render N x larger, box-average down), cinematic_clean (drop isolated
    floaters from the video), cinematic_smooth (moving-average window over the capture cameras), cinematic_mode ("follow": the
    phone's smoothed path and view; "walk": walk_path, a synthetic walk at cinematic_speed m/s with a
    cinematic_hfov degree view; SPATIAL_CINEMATIC_MODE sets the default)."""
    # Defaults measured on Mentra 163110 (V7 fit): flicker -14% mean, -29% p90, held-out PSNR unchanged.
    return {"supersample": int(request.get("cinematic_supersample") or 2),
            "clean": bool(request.get("cinematic_clean", True)),
            "window": int(request.get("cinematic_smooth") or 0),  # 0: smooth_window() picks it
            "mode": str(request.get("cinematic_mode") or os.environ.get("SPATIAL_CINEMATIC_MODE") or "walk").strip().lower(),  # walk default since 2026-11-09
            "speed": float(request.get("cinematic_speed") or 0),  # walk: 0 = WALK_SPEED_M_S
            "hfov": float(request.get("cinematic_hfov") or WALK_HFOV_DEG)}  # walk only
# Photo/glasses worlds (DA3): drop what moved during the capture (arms, opened doors, flying pixels).
TRANSIENT_FILTER = os.environ.get("SPATIAL_TRANSIENT_FILTER", "1").strip().lower() not in ("0", "false", "no", "off")
TRANSIENT_TOL = float(os.environ.get("SPATIAL_TRANSIENT_TOL", 0.06))  # depth agreement between views, as a fraction
TRANSIENT_MAX_VIEW_FRACTION = float(os.environ.get("SPATIAL_TRANSIENT_MAX_VIEW_FRACTION", 0.25))  # more flagged = distrust the view's verdict
PERSON_MARGIN = float(os.environ.get("SPATIAL_PERSON_MARGIN", 0.016))  # NPU person masks grown by this share of the width


def option(request: dict, key: str, env: str, default):
    """LiDAR fit option: the request field, else the env knob, else the default, cast to its type."""
    value = request.get(key, os.environ.get(env))
    if value is None:
        return default
    if isinstance(default, bool):
        return value if isinstance(value, bool) else str(value).strip().lower() in ("1", "true", "yes", "on")
    return type(default)(value)


FIT_MEMORY_OPTIONS = ("adam_state_dtype", "selective_adam", "recompute_colors", "vram_budget_margin_mb", "bytes_per_gaussian",
                      "coarse_to_fine", "coarse_to_fine_fraction", "prefetch_views")  # fit memory and speed


def fit_options(request: dict) -> dict:
    """The LiDAR path's ablatable fit options (local/CAPTURE_DEPTH.md, "Fit options")."""
    # Defaults: job 1f54c29e's settings, chosen by the user on how the result looks (2026-11-05).
    # mcmc + appearance give ~3M Gaussians and the best colour-aligned score (25.4 dB) at ~0.6 dB
    # lower raw held-out PSNR and about twice the fit time of "default" without appearance.
    return {"densify": option(request, "densify", "SPATIAL_DENSIFY", "mcmc"),
            "appearance": option(request, "appearance", "SPATIAL_APPEARANCE", True),
            "pose_refine": option(request, "pose_refine", "SPATIAL_POSE_REFINE", True),
            "antialiased": option(request, "antialiased", "SPATIAL_ANTIALIASED", True),
            "sh_degree": min(1, max(0, option(request, "sh_degree", "SPATIAL_SH_DEGREE", 1))),
            "depth_weight": option(request, "depth_loss_weight", "SPATIAL_DEPTH_LOSS_WEIGHT", 2.0),
            "depth_weight_end": option(request, "depth_loss_weight_end", "SPATIAL_DEPTH_LOSS_WEIGHT_END", 0.2),
            "eval_pose_steps": option(request, "eval_pose_steps", "SPATIAL_EVAL_POSE_STEPS", 100),
            # Held-out pose fit stops once 10 steps move it under this (rad / m): faster, changes the aligned
            # scores (align_protocol says so, so the regression gate will not compare across it). 0: off.
            "eval_pose_tol": option(request, "eval_pose_tol", "SPATIAL_EVAL_POSE_TOL", 0.0),
            # Opacity: the MCMC regulariser pulls every Gaussian toward transparent (cloudy splats,
            # median opacity 0.08 on job 22287c60); binary_reg pushes each toward solid or gone.
            "opacity_reg": option(request, "opacity_reg", "SPATIAL_OPACITY_REG", 0.01),
            "binary_reg": option(request, "binary_reg", "SPATIAL_BINARY_REG", 2e-4),
            # Off until measured (gaussian_refiner.refine_gaussians): a smooth per-frame exposure / white
            # balance (training frames per knot), a thin-surfel pull, LiDAR normal agreement, and MCMC's
            # budget steered toward remaining error.
            "exposure_knot_frames": option(request, "exposure_knot_frames", "SPATIAL_EXPOSURE_KNOT_FRAMES", 0),
            "flatten_reg": option(request, "flatten_reg", "SPATIAL_FLATTEN_REG", 0.0),
            "normal_reg": option(request, "normal_reg", "SPATIAL_NORMAL_REG", 0.0),
            "detail_budget": option(request, "detail_budget", "SPATIAL_DETAIL_BUDGET", 0.0),
            # Fit memory (gaussian_refiner.refine_gaussians), off until A/B-measured: Adam moments in bf16
            # (means stay fp32), steps for drawn Gaussians only, colour/SH recomputed in backward, and a
            # Gaussian budget sized from free VRAM at fit start less this margin (0 = fit_budget's), at
            # bytes_per_gaussian each (0 = the estimate; reconstruction.json "vram" records the measured one).
            "adam_state_dtype": option(request, "adam_state_dtype", "SPATIAL_ADAM_STATE_DTYPE", "float32"),
            "selective_adam": option(request, "selective_adam", "SPATIAL_SELECTIVE_ADAM", False),
            "recompute_colors": option(request, "recompute_colors", "SPATIAL_RECOMPUTE_COLORS", False),
            "vram_budget_margin_mb": option(request, "vram_budget_margin_mb", "SPATIAL_VRAM_BUDGET_MARGIN_MB", 0.0),
            "bytes_per_gaussian": option(request, "bytes_per_gaussian", "SPATIAL_BYTES_PER_GAUSSIAN", 0.0),
            # Fit speed (gaussian_refiner.refine_gaussians), off until A/B-measured: the first
            # coarse_to_fine_fraction of the steps at 1/4 then 1/2 size; the next view uploaded during this step.
            "coarse_to_fine": option(request, "coarse_to_fine", "SPATIAL_COARSE_TO_FINE", False),
            "coarse_to_fine_fraction": option(request, "coarse_to_fine_fraction", "SPATIAL_COARSE_TO_FINE_FRACTION", 0.35),
            "prefetch_views": option(request, "prefetch_views", "SPATIAL_PREFETCH_VIEWS", False),
            # LiDAR seeds as flat discs on their PCA surface (gaussian_refiner.orient_discs), starting at
            # seed_disc_opacity instead of 0.5: off until measured; the photo path never reads them.
            "seed_discs": option(request, "seed_discs", "SPATIAL_SEED_DISCS", False),
            "seed_disc_opacity": option(request, "seed_disc_opacity", "SPATIAL_SEED_DISC_OPACITY", 0.9),
            # Compaction (compact.py via refine_gaussians), off until A/B-measured: prune the lowest-contribution
            # prune_fraction at prune_at of the steps (MCMC relocates the slots: same cap), and/or prune_final
            # of the written Gaussians after the last step (a smaller scene-splat.ply).
            "prune_fraction": option(request, "prune_fraction", "SPATIAL_PRUNE_FRACTION", 0.0),
            "prune_at": option(request, "prune_at", "SPATIAL_PRUNE_AT", 0.6),
            "prune_final": option(request, "prune_final", "SPATIAL_PRUNE_FINAL", 0.0),
            # Fit fixes (gaussian_refiner.refine_gaussians; the 2026-11-09 review), off until A/B-measured:
            # gsplat's learning rates, regularisers per drawn Gaussian with a solid push, the pose and
            # appearance gauges, shuffled view order; held-out cameras corrected like their training neighbours.
            "lr_profile": option(request, "lr_profile", "SPATIAL_LR_PROFILE", "default"),
            "reg_per_visible": option(request, "reg_per_visible", "SPATIAL_REG_PER_VISIBLE", False),
            "pose_gauge": option(request, "pose_gauge", "SPATIAL_POSE_GAUGE", False),
            "affine_gauge": option(request, "affine_gauge", "SPATIAL_AFFINE_GAUGE", False),
            "shuffle_views": option(request, "shuffle_views", "SPATIAL_SHUFFLE_VIEWS", False),
            # MCMC's opacity_reg ends with relocation (refine_stop_iter): off until A/B-measured. On
            # 9b7cbe74, 1.15M of 2.97M fitted Gaussians faded under the export cut by the last step.
            "mcmc_reg_stop": option(request, "mcmc_reg_stop", "SPATIAL_MCMC_REG_STOP", False),
            # MCMC relocates Gaussians at or under this opacity (gsplat's 0.005): at or over the export cut
            # (0.015) it stops the 25-30% of the budget that ends between the two from being dropped (ce1899ff).
            "mcmc_dead_opacity": option(request, "mcmc_dead_opacity", "SPATIAL_MCMC_DEAD_OPACITY", 0.005),
            # Metric cap on every Gaussian axis (m); 0 keeps only the scene-relative 2.5% cap (0.49 m on the
            # corridor). Off until the fog A/B: fits before 2026-11-09 stayed under 0.11 m and showed less fog.
            "max_gaussian_m": option(request, "max_gaussian_m", "SPATIAL_MAX_GAUSSIAN_M", 0.0),
            # MCMC + LiDAR: kill Gaussians that sit behind the LiDAR surface at every refine step (relocated onto the
            # live surface). Off until its corridor A/B: deleting those back layers after the fit cost 2-4 dB.
            "behind_prune": option(request, "behind_prune", "SPATIAL_BEHIND_PRUNE", False),
            # Gaussians on the LiDAR surface pulled to lie flat in it (gaussian_refiner.surface_term). Off until its
            # corridor A/B: 2026-11-11 off-path renders showed wall discs standing up to 60 deg off the wall.
            "surface_reg": option(request, "surface_reg", "SPATIAL_SURFACE_REG", 0.0),
            # Floater lock: no Gaussian is written over this many metres from every seed point (gaussian_refiner
            # surface_lock_m; MCMC relocates strays onto the surface during the fit). The seeds are the LiDAR points
            # plus da3_far's depth-estimated far seeds. Default 0.1 m for LiDAR captures since 2026-11-12 (the
            # user's choice): on corridor b55e9c11 (01c71bab against a75bd90b) held-out went 22.603 -> 22.698 dB,
            # visible weight over 15 cm off the LiDAR 10.1 % -> 5.7 % (over 50 cm 5.5 -> 2.9 %), the K1 route
            # still passes; one scan so far. With da3_far off the lock is the LiDAR alone ("Q-lock-lidar",
            # 58002908): 0 % over 15 cm, but -0.5 dB and nothing past LiDAR range. Off without LiDAR (DA3-only
            # fits: their seeds are the depth guesses themselves, untested there).
            "surface_lock_m": option(request, "surface_lock_m", "SPATIAL_SURFACE_LOCK_M", 0.1 if request.get("geometry") == "lidar" else 0.0),
            "flatten_floor": option(request, "flatten_floor", "SPATIAL_FLATTEN_FLOOR", 0.0),
            # D-SSIM weight in the photometric loss, (1 - w) (0.82 L1 + 0.18 edge) + w (1 - SSIM). Off until its blur A/B
            # (2026-11-13): the fit loses detail the photos agree on (1-2 px band 0.58 in the photos, 0.30 rendered).
            "ssim_weight": option(request, "ssim_weight", "SPATIAL_SSIM_WEIGHT", 0.0),
            "holdout_pose_interp": option(request, "holdout_pose_interp", "SPATIAL_HOLDOUT_POSE_INTERP", False),
            # capture K (capture_import) puts pixel centres at integers, gsplat and DA3 at +0.5: add the 0.5 for
            # them (fit, scoring, detail renders; DA3's supplied K), keep integer K for the numpy geometry.
            "k_center_fix": option(request, "k_center_fix", "SPATIAL_K_CENTER_FIX", False)}


FIT_MEMORY_OPTIONS += ("prune_fraction", "prune_at", "prune_final")  # passed to every refine_gaussians call like those
FIT_MEMORY_OPTIONS += ("lr_profile", "reg_per_visible", "pose_gauge", "affine_gauge", "shuffle_views")  # the fit fixes too
FIT_MEMORY_OPTIONS += ("mcmc_reg_stop", "flatten_floor")
FIT_MEMORY_OPTIONS += ("mcmc_dead_opacity", "max_gaussian_m", "behind_prune", "surface_reg", "surface_lock_m", "ssim_weight")

client = storage.Client(project=PROJECT_ID)
bucket = client.bucket(BUCKET)

# The GPU slot (local/server.py runs several spatial workers, one on the GPU): AUGUR_GPU_LOCK is a
# file every spatial worker flocks before its first CUDA call and holds until it exits, so downloads,
# LiDAR seeding and SfM of the next job run while this one fits. Until then the worker never touches
# CUDA (no context, no VRAM). Unset: no lock (cloud, and generative workers that run this script
# inside their own GPU job).
# ponytail: no nice for the CPU stages: the container cannot lower a niceness again (no CAP_SYS_NICE)
# and SfM's 16 threads leave the fit's one Python thread its core; nice them if a fit slows beside them.
GPU_LOCK = os.environ.get("AUGUR_GPU_LOCK")
STARTED = time.monotonic()  # after the imports
gpu_slot_report: dict = {}
# The job's request and this machine (main() fills both before any stage; gpu_slot adds torch's card size),
# and the size limits the job ran with: reconstruction.json "hardware".
job_request: dict = {}
hardware_profile: dict = {}
hardware_used: dict = {}


def gpu_slot(progress: int) -> tuple[str, bool, float]:
    """Take the GPU (once per process; waits while another job holds it), then detect the card:
    (device, low_vram, vram_gb)."""
    if GPU_LOCK and not gpu_slot_report:
        import fcntl

        handle = open(GPU_LOCK, "a")
        waited = time.monotonic()
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:  # gpu_wait: the server stops this job's timeout clock meanwhile
            status("running", progress, "prepared; waiting for the GPU (another job is on it)", gpu_wait=True)
            fcntl.flock(handle, fcntl.LOCK_EX)
        acquired = time.monotonic()
        gpu_slot_report.update(handle=handle, acquired=acquired, prepare_s=round(waited - STARTED, 1),
                               wait_s=round(acquired - waited, 1))
    device = "cuda" if torch.cuda.is_available() else "cpu"
    # Cards below A100-class (40/80 GB) get the low-VRAM profile. SPATIAL_VRAM_GB replaces the
    # detected size (GiB): lower it if a desktop shares the card, or set 80 for the full path.
    # sim_vram_gb (request) / AUGUR_SIM_VRAM_GB: a smaller card, enforced on torch's allocator too.
    card = torch.cuda.get_device_properties(0).total_memory / 2**30 if device == "cuda" else 0
    hardware_profile.update(hardware.profile(job_request, card))
    vram_gb = hardware_profile["vram_gb"]
    if device == "cuda":
        if hardware_profile["vram_source"] == "sim":  # an OOM past it is the simulated card's, as on a real one
            torch.cuda.set_per_process_memory_fraction(min(1.0, vram_gb / card))
        hardware_profile["vram_free_at_slot_gb"] = torch.cuda.mem_get_info()[0] / 2**30  # a desktop's share shows here
    return device, device == "cuda" and vram_gb < 32, vram_gb


def gpu_slot_timings() -> dict | None:
    """reconstruction.json "gpu_slot": seconds from the imports to asking for the GPU, waiting for it, and
    holding it until publish builds reconstruction.json (only its uploads follow, then the process exits)."""
    if not gpu_slot_report:
        return None
    return {"prepare_s": gpu_slot_report["prepare_s"], "wait_s": gpu_slot_report["wait_s"],
            "held_s": round(time.monotonic() - gpu_slot_report["acquired"], 1)}


def upload_json(name: str, value: dict) -> None:
    bucket.blob(f"{PREFIX}/{name}").upload_from_string(
        json.dumps(value, separators=(",", ":")), content_type="application/json"
    )


def status(state: str, progress: int, message: str, **extra) -> None:
    progress_base = int(os.environ.get("PROGRESS_BASE", "0"))
    progress_span = int(os.environ.get("PROGRESS_SPAN", "100"))
    progress = min(100, progress_base + round(progress * progress_span / 100))
    if state == "complete" and progress_base:
        state = "running"
        message = "Gaussian reconstruction complete; finalizing generative world"
    upload_json("status.json", {
        "job_id": JOB_ID, "state": state, "progress": progress,
        "message": message, **extra,
    })


def fit_progress(low: int, high: int):
    """on_progress for refine_gaussians: the fit is the longest phase and used to be silent, so a slow fit
    looked like a hang. Logs rate, population and VRAM, and moves the status bar from low to high.
    ponytail: with fit_blocks the steps (and the bar) start again per block; number the blocks if that confuses."""
    last = [time.monotonic(), 0]

    def report(step: int, steps: int, gaussians: int) -> None:
        now = time.monotonic()
        rate = (step - last[1] if step > last[1] else step) / max(now - last[0], 1e-6)
        last[:] = now, step
        free, total = torch.cuda.mem_get_info()
        message = (f"fitting Gaussians: step {step}/{steps}, {rate:.1f} steps/s, {gaussians:,} Gaussians, "
                   f"about {(steps - step) / rate / 60:.0f} min left")
        print(f"[fit] {message}; VRAM {torch.cuda.memory_allocated() >> 20} MiB held by tensors, "
              f"{free >> 20} of {total >> 20} MiB free", flush=True)
        status("running", low + (high - low) * step // steps, message)
    return report


def download(url: str, destination: Path) -> None:
    parsed = urlparse(url)
    if parsed.scheme == "gs":
        source_bucket = client.bucket(parsed.netloc)
        source_bucket.blob(parsed.path.lstrip("/")).download_to_filename(destination)
    else:
        request = urllib.request.Request(url, headers={"User-Agent": "spatial-atlas/0.1"})
        with urllib.request.urlopen(request, timeout=120) as response:
            if int(response.headers.get("Content-Length", "0")) > 30_000_000:
                raise ValueError("input image exceeds 30 MB")
            destination.write_bytes(response.read(30_000_001))
            if destination.stat().st_size > 30_000_000:
                raise ValueError("input image exceeds 30 MB")
    with Image.open(destination) as image:
        image.verify()


def write_binary_ply(path: Path, points: np.ndarray, colors: np.ndarray) -> None:
    header = (
        "ply\nformat binary_little_endian 1.0\n"
        f"element vertex {len(points)}\n"
        "property float x\nproperty float y\nproperty float z\n"
        "property uchar red\nproperty uchar green\nproperty uchar blue\n"
        "end_header\n"
    ).encode("ascii")
    with path.open("wb") as stream:
        stream.write(header)
        for point, color in zip(points, colors):
            stream.write(struct.pack("<fffBBB", *point, *color))


def write_web_splat(source: Path, destination: Path) -> int:
    vertices = PlyData.read(source)["vertex"]
    count = len(vertices)
    output = np.zeros(count, dtype=np.dtype([
        ("position", "<f4", (3,)), ("scale", "<f4", (3,)),
        ("color", "u1", (4,)), ("rotation", "u1", (4,)),
    ]))
    output["position"] = np.column_stack((vertices["x"], vertices["y"], vertices["z"]))
    output["scale"] = np.exp(np.column_stack((vertices["scale_0"], vertices["scale_1"], vertices["scale_2"])))
    dc = np.column_stack((vertices["f_dc_0"], vertices["f_dc_1"], vertices["f_dc_2"]))
    output["color"][:, :3] = np.clip((0.5 + 0.28209479177387814 * dc) * 255, 0, 255).astype(np.uint8)
    output["color"][:, 3] = np.clip((1 / (1 + np.exp(-vertices["opacity"]))) * 255, 0, 255).astype(np.uint8)
    # The standard 32-byte .splat layout stores quaternions as W, X, Y, Z.
    # Inria/gsplat PLY uses rot_0=W, rot_1=X, rot_2=Y, rot_3=Z.
    rotation = np.column_stack((vertices["rot_0"], vertices["rot_1"], vertices["rot_2"], vertices["rot_3"]))
    rotation /= np.maximum(np.linalg.norm(rotation, axis=1, keepdims=True), 1e-8)
    output["rotation"] = np.clip(rotation * 128 + 128, 0, 255).astype(np.uint8)
    output.tofile(destination)
    return count


def upright(path: Path) -> None:
    """Apply a photo's EXIF orientation in place, so DA3 sees it the way the phone showed it (capture
    frames carry none and are left untouched)."""
    from PIL import ImageOps

    with Image.open(path) as image:
        if image.getexif().get(0x0112, 1) == 1:
            return
        turned = ImageOps.exif_transpose(image)
    turned.save(path, quality=95)


def unproject(depth: np.ndarray, extrinsic: np.ndarray, intrinsic: np.ndarray) -> np.ndarray:
    height, width = depth.shape
    u, v = np.meshgrid(np.arange(width), np.arange(height))
    camera = np.stack([
        (u - intrinsic[0, 2]) * depth / intrinsic[0, 0],
        (v - intrinsic[1, 2]) * depth / intrinsic[1, 1],
        depth,
    ], axis=-1)
    rotation, translation = extrinsic[:, :3], extrinsic[:, 3]
    return (camera.reshape(-1, 3) - translation) @ rotation


def free_space_votes(points, depths, extrinsics, intrinsics, valid, skip: int | None = None,
                     tol: float = TRANSIENT_TOL, floor: float = 0.0,
                     cap: float = float("inf")) -> tuple[np.ndarray, np.ndarray]:
    """(violations, support) per world point (N, 3) over the views. A view supports a point when its
    depth at the point's pixel agrees within `tol`; it violates it when it saw over (1 + tol) times
    farther through that pixel, so the point was not there when that view was taken (a moving arm,
    an opened door, a flying pixel). Seeing something nearer is occlusion: neither. `valid` (views,
    H, W) marks the depths trusted as evidence; view `skip` is not consulted. The tolerance in metres is
    tol times the range, kept within [floor, cap] (10% of 4 m is 0.4 m: wide enough to hide real fog)."""
    points = np.asarray(points, np.float64)
    violations = np.zeros(len(points), np.int32)
    support = np.zeros(len(points), np.int32)
    for view, (depth, extrinsic, intrinsic, ok) in enumerate(zip(depths, extrinsics, intrinsics, valid)):
        if view == skip:
            continue
        extrinsic, intrinsic = np.asarray(extrinsic, np.float64), np.asarray(intrinsic, np.float64)
        camera = points @ extrinsic[:3, :3].T + extrinsic[:3, 3]
        index = np.flatnonzero(camera[:, 2] > 1e-6)
        z = camera[index, 2]
        u = np.round(intrinsic[0, 0] * camera[index, 0] / z + intrinsic[0, 2]).astype(np.int64)
        v = np.round(intrinsic[1, 1] * camera[index, 1] / z + intrinsic[1, 2]).astype(np.int64)
        inside = (u >= 0) & (u < depth.shape[1]) & (v >= 0) & (v < depth.shape[0])
        index, z, u, v = index[inside], z[inside], u[inside], v[inside]
        seen = depth[v, u]
        usable = ok[v, u] & np.isfinite(seen) & (seen > 0)
        index, z, seen = index[usable], z[usable], seen[usable]
        violations[index] += z + np.clip(tol * z, floor, cap) < seen
        support[index] += np.abs(z - seen) <= np.clip(tol * seen, floor, cap)
    return violations, support


def transient(violations: np.ndarray, support: np.ndarray) -> np.ndarray:
    """Moved content: seen through by at least two views and by more views than saw it there."""
    return (violations >= 2) & (violations > support)


def depth_consensus(depths, extrinsics, intrinsics, valid, sample: int = 3000, seed: int = 0):
    """DA3 reads each view's depth with its own small scale error (a few percent), which a fixed
    tolerance would take for motion. Per view pair, the median log(depth seen by j / depth from i)
    over points that roughly agree estimates c_j - c_i; least squares (sum c = 0) gives each view's
    log scale c. Returns (scales, tolerance): depths / scales agree across views, and tolerance is
    TRANSIENT_TOL widened to 3 robust sigma of what is left (capped at 0.15)."""
    depths = np.asarray(depths)
    count = len(depths)
    rng = np.random.default_rng(seed)
    rows, values, leftovers = [], [], []
    samples = []
    for view, (depth, extrinsic, intrinsic) in enumerate(zip(depths, extrinsics, intrinsics)):
        good = np.flatnonzero((valid[view] & np.isfinite(depth) & (depth > 0)).reshape(-1))
        pick = rng.choice(good, min(sample, len(good)), replace=False) if len(good) else good
        samples.append(unproject(depth, extrinsic, intrinsic)[pick])
    for i in range(count):
        for j in range(count):
            if i == j or not len(samples[i]):
                continue
            extrinsic, intrinsic = np.asarray(extrinsics[j], np.float64), np.asarray(intrinsics[j], np.float64)
            camera = samples[i] @ extrinsic[:3, :3].T + extrinsic[:3, 3]
            front = camera[:, 2] > 1e-6
            camera = camera[front]
            u = np.round(intrinsic[0, 0] * camera[:, 0] / camera[:, 2] + intrinsic[0, 2]).astype(np.int64)
            v = np.round(intrinsic[1, 1] * camera[:, 1] / camera[:, 2] + intrinsic[1, 2]).astype(np.int64)
            inside = (u >= 0) & (u < depths.shape[2]) & (v >= 0) & (v < depths.shape[1])
            u, v, z = u[inside], v[inside], camera[inside, 2]
            seen = depths[j][v, u]
            ok = valid[j][v, u] & np.isfinite(seen) & (seen > 0)
            ratio = np.log(seen[ok] / z[ok])
            ratio = ratio[np.abs(ratio) < 0.2]  # same surface, give or take scale: not occlusion or motion
            if len(ratio) >= 50:
                row = np.zeros(count)
                row[j], row[i] = 1.0, -1.0
                rows.append(row)
                values.append(float(np.median(ratio)))
                leftovers.append((i, j, ratio))
    if len(rows) < count:  # too little overlap to say: no correction, the fixed tolerance
        return np.ones(count), TRANSIENT_TOL
    system = np.vstack(rows + [np.ones(count)])
    logs = np.linalg.lstsq(system, np.array(values + [0.0]), rcond=None)[0]
    residual = np.concatenate([ratio - (logs[j] - logs[i]) for i, j, ratio in leftovers])
    sigma = 1.4826 * float(np.median(np.abs(residual - np.median(residual))))
    return np.exp(logs), float(min(0.15, max(TRANSIENT_TOL, 3.0 * sigma)))


def transient_pixels(depths, extrinsics, intrinsics, valid, tol: float = TRANSIENT_TOL) -> np.ndarray:
    """(views, H, W): True where a view's own depth puts its pixel somewhere other views saw through.
    Pass depths already divided by depth_consensus scales.
    ponytail: O(views^2 x pixels) in numpy: ~7 s at 24 x 224x406, minutes at 100 views; subsample
    the evidence views or move it to the GPU when that matters."""
    depths = np.asarray(depths)
    masks = np.zeros(depths.shape, bool)
    for view, (depth, extrinsic, intrinsic) in enumerate(zip(depths, extrinsics, intrinsics)):
        votes = free_space_votes(unproject(depth, extrinsic, intrinsic), depths, extrinsics, intrinsics,
                                 valid, skip=view, tol=tol)
        masks[view] = transient(*votes).reshape(depth.shape) & np.isfinite(depth) & (depth > 0)
    return masks


def moving_content(depths, extrinsics, intrinsics, valid) -> tuple[np.ndarray, np.ndarray, dict]:
    """The transient filter end to end: (masks, depths on the consensus scale, report). A view with
    more than TRANSIENT_MAX_VIEW_FRACTION flagged is left untouched: that much 'motion' in one view is
    more likely its own depth error than a moving arm."""
    scales, tol = depth_consensus(depths, extrinsics, intrinsics, valid)
    agreed = np.asarray(depths) / scales[:, None, None]
    masks = transient_pixels(agreed, extrinsics, intrinsics, valid, tol=tol)
    fractions = masks.reshape(len(masks), -1).mean(axis=1)
    skipped = [int(view) for view in np.flatnonzero(fractions > TRANSIENT_MAX_VIEW_FRACTION)]
    masks[skipped] = False
    report = {"tolerance": round(tol, 4), "view_scale": {"min": round(float(scales.min()), 4),
              "max": round(float(scales.max()), 4)}, "views_skipped": skipped,
              "per_view_fraction": [round(float(f), 4) for f in masks.reshape(len(masks), -1).mean(axis=1)]}
    return masks, agreed, report


def read_masks(request: dict, root: Path, count: int) -> list[np.ndarray | None]:
    """Per view: the NPU person mask (True = person, incl. the wearer's arms) or None. A mask that
    fails to download or decode is skipped: the masks only ever improve a job."""
    masks = []
    boxes_per_view = request.get("mask_boxes") or []
    for index, url in enumerate((request.get("mask_urls") or [])[:count]):
        mask = None
        if url:
            try:
                path = root / f"mask-{index:04d}.png"
                download(url, path)
                with Image.open(path) as image:
                    mask = np.asarray(image.convert("L")) > 127
            except Exception as error:  # noqa: BLE001
                print(f"mask {index} unusable: {type(error).__name__}: {error}", flush=True)
        boxes = boxes_per_view[index] if index < len(boxes_per_view) else None
        if mask is not None and boxes:
            mask = add_boxes(mask, boxes)
        masks.append(mask)
    return masks + [None] * (count - len(masks))


def add_boxes(mask: np.ndarray, boxes) -> np.ndarray:
    """The mask with normalised [x, y, width, height] boxes filled in."""
    mask = mask.copy()
    height, width = mask.shape
    for x, y, w, h in boxes:
        left, top = max(0, int(x * width)), max(0, int(y * height))
        mask[top:min(height, int(np.ceil((y + h) * height))), left:min(width, int(np.ceil((x + w) * width)))] = True
    return mask


def widen(mask: np.ndarray, fraction: float = PERSON_MARGIN) -> np.ndarray:
    """Grow a person mask by `fraction` of its width: the segmenter works at 1/16 resolution and
    comes up short at fingers and sleeve edges."""
    for _ in range(max(1, round(fraction * mask.shape[1]))):
        mask = dilate(mask)
    return mask


def resize_mask(mask: np.ndarray, shape) -> np.ndarray:
    """Nearest-neighbour resize of a boolean mask to (height, width)."""
    rows = np.arange(shape[0]) * mask.shape[0] // shape[0]
    cols = np.arange(shape[1]) * mask.shape[1] // shape[1]
    return mask[np.ix_(rows, cols)]


def on_masked_surface(points, depths, extrinsics, intrinsics, masks, tol: float = TRANSIENT_TOL) -> np.ndarray:
    """Per world point: True when some view sees it as the visible surface (depth agrees within tol)
    at a masked pixel, i.e. the point is part of a masked person in that view."""
    points = np.asarray(points, np.float64)
    hit = np.zeros(len(points), bool)
    for depth, extrinsic, intrinsic, mask in zip(depths, extrinsics, intrinsics, masks):
        if mask is None or not mask.any():
            continue
        extrinsic, intrinsic = np.asarray(extrinsic, np.float64), np.asarray(intrinsic, np.float64)
        camera = points @ extrinsic[:3, :3].T + extrinsic[:3, 3]
        index = np.flatnonzero(camera[:, 2] > 1e-6)
        z = camera[index, 2]
        u = np.round(intrinsic[0, 0] * camera[index, 0] / z + intrinsic[0, 2]).astype(np.int64)
        v = np.round(intrinsic[1, 1] * camera[index, 1] / z + intrinsic[1, 2]).astype(np.int64)
        inside = (u >= 0) & (u < depth.shape[1]) & (v >= 0) & (v < depth.shape[0])
        index, z, u, v = index[inside], z[inside], u[inside], v[inside]
        seen = depth[v, u]
        agree = mask[v, u] & np.isfinite(seen) & (np.abs(z - seen) <= tol * np.maximum(seen, 1e-6))
        hit[index[agree]] = True
    return hit


def dilate(mask: np.ndarray) -> np.ndarray:
    """One-pixel 4-neighbour dilation of a 2-D boolean mask (covers DA3's soft object edges)."""
    out = mask.copy()
    out[1:] |= mask[:-1]
    out[:-1] |= mask[1:]
    out[:, 1:] |= mask[:, :-1]
    out[:, :-1] |= mask[:, 1:]
    return out


def drop_transient_gaussians(source: Path, destination: Path, depths, extrinsics, intrinsics, valid,
                             tol: float = TRANSIENT_TOL, people=None) -> int:
    """Write `source` (3DGS PLY) to `destination` without the Gaussians other views saw through.
    Each Gaussian came from one view's pixel, which agrees with it by construction: that one support
    vote is discounted so seeds are judged like the cloud's pixels (which skip their own view).
    Returns how many were dropped."""
    vertices = PlyData.read(source)["vertex"].data
    means = np.column_stack([vertices["x"], vertices["y"], vertices["z"]])
    violations, support = free_space_votes(means, depths, extrinsics, intrinsics, valid, tol=tol)
    moved = transient(violations, np.maximum(support - 1, 0))
    if people is not None:  # NPU person masks: seeds that are a masked person's surface in some view
        moved |= on_masked_surface(means, depths, extrinsics, intrinsics, people, tol=tol)
    PlyData([PlyElement.describe(vertices[~moved], "vertex")], text=False).write(destination)
    return int(moved.sum())


def level_flythrough(splat_path: Path, destination: Path, extrinsics, points, antialiased: bool,
                     level: np.ndarray, cine: dict | None = None) -> dict:
    """The fly-through for a world that is not gravity-level yet (DA3): planned in the levelled frame
    publish() will use (`level`, the same rotation), following the wearer's view (pitch kept, roll
    removed), rendered from the fitted splat in its own frame."""
    from scipy.spatial import cKDTree

    to_level = np.eye(4)
    to_level[:3, :3] = level
    world_to_camera = np.tile(np.eye(4), (len(extrinsics), 1, 1))
    world_to_camera[:, :3, :4] = np.asarray(extrinsics, np.float64)[:, :3, :4]
    levelled = np.asarray(points, np.float64) @ level.T
    tree = cKDTree(levelled)

    def nearest(query):
        distance, index = tree.query(query, workers=-1)
        return distance, levelled[index]

    # x_level = L x, so a world-to-camera V becomes V L^T there, and a planned V' comes back as V' L.
    cine = cine or cinematic_options({})
    width, height = 1512, 840
    if cine["mode"] == "walk":  # None: no walk to take (stood still), the follow path below
        flight = walk_video(splat_path, destination, (world_to_camera @ to_level.T)[:, :3, :4], nearest, cine, width,
                            height, antialiased, WALK_MIN_HFOV_DEG, to_render=to_level)
        if flight is not None:
            return flight
    path, moved = flythrough((world_to_camera @ to_level.T)[:, :3, :4], flythrough_frames(len(extrinsics)), window=cine["window"],
                             nearest=nearest, clearance=FLYTHROUGH_CLEARANCE_M, follow_view=True)
    focal = (width / 2) / math.tan(math.radians(FLYTHROUGH_HFOV_DEG) / 2)
    flight = render_video(splat_path, destination, (np.asarray(path, np.float64) @ to_level).astype(np.float32),
                          [[focal, 0.0, (width - 1) / 2], [0.0, focal, (height - 1) / 2], [0.0, 0.0, 1.0]],
                          width, height, antialiased=antialiased, min_coverage=FLYTHROUGH_MIN_COVERAGE,
                          near_m=FLYTHROUGH_CLEARANCE_M, supersample=cine["supersample"], clean=cine["clean"])
    flight.update(mode="follow", nudged=moved, hfov_deg=FLYTHROUGH_HFOV_DEG, clearance_m=FLYTHROUGH_CLEARANCE_M,
                  follows_view=True, smooth_window=cine["window"])
    return flight


def viewer_camera(extrinsics: np.ndarray, intrinsics: np.ndarray, image_shape: tuple[int, int]) -> dict:
    """Start the web viewer at an observed camera, never inside the scene."""
    index = len(extrinsics) // 2
    rotation = np.asarray(extrinsics[index, :3, :3], dtype=np.float64)
    translation = np.asarray(extrinsics[index, :3, 3], dtype=np.float64)
    position = -(rotation.T @ translation)
    forward = rotation.T @ np.array([0.0, 0.0, 1.0])
    up = rotation.T @ np.array([0.0, -1.0, 0.0])
    height = float(image_shape[0])
    fy = float(intrinsics[index, 1, 1])
    return {
        "view_index": index,
        "position": position.tolist(),
        "look_at": (position + forward * 5.0).tolist(),
        "up": up.tolist(),
        "fov": float(np.degrees(2.0 * np.arctan(height / (2.0 * fy)))),
    }


# ---- Photo / glasses jobs (DA3 path): held-out frames, SfM cameras, seeds ---------------------
# Per-job options so each part the Mentra diagnosis blamed (augur-robotics-out/mentra-quality) can be
# measured and replaced without a server restart. Frames: OpenCV cameras (x right, y down, z forward),
# world-to-camera 3x4. Pixel centres: this file's numpy geometry (unproject, the transient filter, the
# undistortion maps) puts them at integers; COLMAP, DA3 (rays through (i + 0.5) / W) and gsplat put
# them at +0.5. Every K handed to DA3 or gsplat, or read back from DA3, is in that convention.

SFM_FOCAL_PRIOR = 0.6  # focal guess x long side: ~80 deg across (Mentra Live is ~90); COLMAP's 1.2 is ~45 deg
# Mentra Live (D995) lens, OPENCV fx fy cx cy k1 k2 p1 p2 in native 1280x720 pixels: SfM of run 163110,
# 142/142 frames at 0.96 px (augur-robotics-out/mentra-quality/sfm/report.md). Only SfM's starting
# camera for 1280x720 images; bundle adjustment refines focal and distortion per job.
MENTRA_LENS_SIZE = (1280, 720)
MENTRA_LENS_OPENCV = (703.894, 704.016, 641.471, 358.557, -0.00278, -0.085614, 0.0, 0.0)
SFM_EXHAUSTIVE_MAX = 150  # frames: exhaustive matching up to here (~1 min at 100), sequential past it
# A stage's model is refused when its refined focal leaves the prior by more than this (relative; the
# focal guess gets 1.0, i.e. 0.5-2x): one 164142 run converged to fx 3330 at 1.2 px. And a later stage
# must agree with the largest earlier model: p90 over shared frame pairs of the relative-rotation error.
# Good models agree to 0.5-1.1 deg there; GLOMAP runs that went wrong on 164142/164325 showed 4-53 deg.
SFM_CALIBRATED_FOCAL_TOLERANCE = 0.2
SFM_STAGE_AGREE_DEG = 2.0
SEED_SOURCES = ("da3_gs", "da3_gs_aligned", "depth_points")


def photo_options(request: dict) -> dict:
    """The DA3 path's per-job options (request field, else env knob, else default). Absent, each keeps
    today's behaviour: nothing held out, DA3 cameras, DA3's own Gaussians as seeds, DA3's VRAM-derived
    resolution and view count, export cut at opacity 0.015, no depth prior. eval_max_side is the size
    held-out frames are scored at (960: the iPhone corridor reference, job 1f54c29e, was scored there)."""
    # A request that brings its cameras (ARKit, prepare_nerfstudio_job.py's "nerfstudio_colmap") uses
    # them, and its pose_source says where they came from: only a pose-free photo job picks DA3 or SfM.
    pose = "da3" if request.get("extrinsics") else option(request, "pose_source", "SPATIAL_POSE_SOURCE", "da3")
    chosen = {
        "holdout_every": option(request, "holdout_every", "SPATIAL_HOLDOUT_EVERY", 0),
        "pose_source": pose,
        "seed_source": option(request, "seed_source", "SPATIAL_SEED_SOURCE", "depth_points" if pose == "sfm" else "da3_gs"),
        "da3_process_res": option(request, "da3_process_res", "SPATIAL_DA3_PROCESS_RES", 0) // 14 * 14,
        "da3_max_views": option(request, "da3_max_views", "SPATIAL_DA3_MAX_VIEWS", 0),
        "export_min_opacity": option(request, "export_min_opacity", "SPATIAL_EXPORT_MIN_OPACITY", 0.015),
        "da3_depth_weight": option(request, "da3_depth_weight", "SPATIAL_DA3_DEPTH_WEIGHT", 0.0),
        "sfm_min_registered": option(request, "sfm_min_registered", "SPATIAL_SFM_MIN_REGISTERED", 0.7),
        "eval_max_side": option(request, "eval_max_side", "SPATIAL_EVAL_MAX_SIDE", 960),
    }
    if pose == "sfm" and chosen["seed_source"] == "da3_gs":
        chosen["seed_source"] = "da3_gs_aligned"  # DA3's raw Gaussians are not in the SfM cameras' frame
    problems = [message for bad, message in (
        (pose not in ("da3", "sfm"), 'pose_source must be "da3" or "sfm"'),
        (chosen["seed_source"] not in SEED_SOURCES, f"seed_source must be one of {', '.join(SEED_SOURCES)}"),
        (chosen["holdout_every"] < 0 or chosen["holdout_every"] == 1, "holdout_every must be 0 (off) or at least 2"),
        (chosen["da3_process_res"] and not 140 <= chosen["da3_process_res"] <= 1008, "da3_process_res must be 140-1008"),
        (chosen["da3_max_views"] < 0, "da3_max_views must be 0 (automatic) or more"),
        (not 0 <= chosen["export_min_opacity"] < 1, "export_min_opacity must be in [0, 1)"),
        (chosen["da3_depth_weight"] < 0, "da3_depth_weight must be 0 or more"),
        (not 0 < chosen["sfm_min_registered"] <= 1, "sfm_min_registered must be in (0, 1]"),
        (not 64 <= chosen["eval_max_side"] <= 4096, "eval_max_side must be 64-4096")) if bad]
    if problems:
        raise ValueError("; ".join(problems))
    return chosen


def holdout_split(count: int, every: int) -> list[int]:
    """Views held out of the fit to score it: every `every`-th, half a step in (capture_import's rule).
    Never all of them; 0 = none."""
    held = [n for n in range(count) if every > 1 and n % every == every // 2]
    return held if len(held) < count else []


def da3_budget(count: int, aspect: float, low_vram: bool, vram_gb: float, res: int = 0,
               max_views: int = 0) -> tuple[int, int]:
    """(DA3 process_res, views it takes) for `count` views of short/long side ratio `aspect`. On a small
    card the peak is ~4.7 GiB fixed (weights, CUDA context, one-frame head chunk) plus ~0.3 GiB per
    square 504 px view (backbone features + GS head and adapter), scaling with pixels: process_res
    shrinks to fit every view, and below 280 px fewer views are kept. `res` fixes the resolution and
    `max_views` caps the views (0 = automatic for either)."""
    wanted = min(count, max_views) if max_views else count
    if not low_vram:
        return res or 504, wanted
    fit = max(1.0, 0.85 * (vram_gb - 4.7) / (0.3 * aspect))
    process_res = res or max(280, min(504, int(504 * (fit / wanted) ** 0.5) // 14 * 14))
    return process_res, min(wanted, max(1, int(fit * (504 / process_res) ** 2)))


def opencv_k(fx: float, fy: float, cx: float, cy: float) -> np.ndarray:
    """3x3 K with pixel centres at integers (this file's convention) from COLMAP's (centres at +0.5)."""
    return np.array([[fx, 0.0, cx - 0.5], [0.0, fy, cy - 0.5], [0.0, 0.0, 1.0]])


def distort(x, y, k1: float, k2: float, p1: float, p2: float):
    """COLMAP/OpenCV "OPENCV" lens model on normalised camera coordinates (z = 1): radial k1, k2 and
    tangential p1, p2. Pixel = (fx x' + cx, fy y' + cy)."""
    r2 = x * x + y * y
    radial = 1 + k1 * r2 + k2 * r2 * r2
    return x * radial + 2 * p1 * x * y + p2 * (r2 + 2 * x * x), y * radial + p1 * (r2 + 2 * y * y) + 2 * p2 * x * y


def undistort_points(xd, yd, k1: float, k2: float, p1: float, p2: float, rounds: int = 100):
    """distort()'s inverse by fixed-point iteration; NaN where it does not converge, i.e. past the
    polynomial's fold, which a fit can put inside the image corners (163110's does)."""
    xd, yd = np.asarray(xd, np.float64), np.asarray(yd, np.float64)
    x, y = xd.copy(), yd.copy()
    with np.errstate(over="ignore", invalid="ignore"):  # past the fold it runs off to infinity: that is the answer
        for _ in range(rounds):
            dx, dy = distort(x, y, k1, k2, p1, p2)
            x, y = x + (xd - dx), y + (yd - dy)
        dx, dy = distort(x, y, k1, k2, p1, p2)
        lost = ~(np.hypot(dx - xd, dy - yd) < 1e-9)
    return np.where(lost, np.nan, x), np.where(lost, np.nan, y)


def undistortion(k, dist, width: int, height: int) -> tuple[np.ndarray, tuple[int, int], np.ndarray, np.ndarray]:
    """(K, (width, height), map_x, map_y) of the pinhole image that undistorts a `width` x `height` image
    taken through `k` (pixel centres at integers) and OPENCV `dist` (k1, k2, p1, p2). Same focal
    lengths, and as large as fits without a blank pixel, like COLMAP's undistorter: barrel distortion
    bows the input's edges outward, so the rectangle is bounded where each edge comes in most.
    map_x/map_y say where each output pixel samples the input (cv2.remap)."""
    fx, fy, cx, cy = float(k[0][0]), float(k[1][1]), float(k[0][2]), float(k[1][2])
    u, v = np.linspace(0, width - 1, 4 * width), np.linspace(0, height - 1, 4 * height)

    def inward(us, vs):  # the input's outermost pixel centres, undistorted (normalised)
        return undistort_points((us - cx) / fx, (vs - cy) / fy, *dist)

    left, right = np.nanmax(inward(np.zeros_like(v), v)[0]), np.nanmin(inward(np.full_like(v, width - 1), v)[0])
    top, bottom = np.nanmax(inward(u, np.zeros_like(u))[1]), np.nanmin(inward(u, np.full_like(u, height - 1))[1])
    size = [int((right - left) * fx + 1e-6) + 1, int((bottom - top) * fy + 1e-6) + 1]  # 719.9999 is 720 pixels
    centre = [-left * fx, -top * fy]
    for _ in range(64):  # whatever the lens, every output pixel must sample inside the input: trim until so
        grid = np.meshgrid((np.arange(size[0]) - centre[0]) / fx, (np.arange(size[1]) - centre[1]) / fy)
        dx, dy = distort(*grid, *dist)
        map_x, map_y = (fx * dx + cx).astype(np.float32), (fy * dy + cy).astype(np.float32)
        if map_x.min() >= -1e-3 and map_x.max() <= width - 1 + 1e-3 and map_y.min() >= -1e-3 and map_y.max() <= height - 1 + 1e-3:
            break
        size, centre = [size[0] - 2, size[1] - 2], [centre[0] - 1, centre[1] - 1]
    else:
        raise ValueError(f"no undistorted rectangle fits inside the image for distortion {list(dist)}")
    return np.array([[fx, 0.0, centre[0]], [0.0, fy, centre[1]], [0.0, 0.0, 1.0]]), (size[0], size[1]), map_x, map_y


def raw_to_pinhole(u, v, camera, k):
    """Raw image pixel coordinates (centres at integers) in the undistorted pinhole image of K `k`
    (centres at integers, as undistortion() returns it) through COLMAP's OPENCV `camera` (fx, fy, cx,
    cy with centres at +0.5, k1, k2, p1, p2): the inverse of undistortion()'s maps, NaN past the
    lens model's fold. Scoring warps pinhole renders back into the raw frames with it."""
    fx, fy, cx, cy, *dist = camera
    x, y = undistort_points((np.asarray(u, np.float64) - (cx - 0.5)) / fx, (np.asarray(v, np.float64) - (cy - 0.5)) / fy, *dist)
    return k[0][0] * x + k[0][2], k[1][1] * y + k[1][2]


def undistort_mask(mask: np.ndarray, maps, size: tuple[int, int]) -> np.ndarray:
    """A person mask (any resolution, covering the raw image) through the same undistortion (nearest)."""
    import cv2

    raw = resize_mask(np.asarray(mask, bool), (size[1], size[0])).astype(np.uint8)
    return cv2.remap(raw, maps[0], maps[1], cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE) > 0


def umeyama(source: np.ndarray, target: np.ndarray) -> tuple[float, np.ndarray, np.ndarray]:
    """Least-squares similarity (scale, R, t) with target ~ scale R source + t (Umeyama 1991)."""
    source, target = np.asarray(source, np.float64), np.asarray(target, np.float64)
    a, b = source - source.mean(axis=0), target - target.mean(axis=0)
    u, d, vt = np.linalg.svd(b.T @ a / len(a))
    sign = np.diag([1.0, 1.0, 1.0 if np.linalg.det(u @ vt) >= 0 else -1.0])
    turn = u @ sign @ vt
    scale = float(np.trace(np.diag(d) @ sign) / max((a * a).sum() / len(a), 1e-18))
    return scale, turn, target.mean(axis=0) - scale * turn @ source.mean(axis=0)


def sim3_between(w2c_from, w2c_to) -> tuple[float, np.ndarray, np.ndarray]:
    """(scale, R, t) with X_to = scale R X_from + t, for the same cameras given in two worlds that
    differ by a similarity (DA3 moves supplied cameras into its own metric world that way when
    align_to_input_ext_scale is off). R averages R_to^T R_from over the cameras; scale and t fit the
    camera centres."""
    a, b = np.asarray(w2c_from, np.float64)[:, :3, :4], np.asarray(w2c_to, np.float64)[:, :3, :4]
    u, _, vt = np.linalg.svd(np.einsum("nji,njk->ik", b[:, :, :3], a[:, :, :3]))
    turn = u @ np.diag([1.0, 1.0, np.sign(np.linalg.det(u @ vt)) or 1.0]) @ vt
    p = -np.einsum("nji,nj->ni", a[:, :, :3], a[:, :, 3]) @ turn.T
    q = -np.einsum("nji,nj->ni", b[:, :, :3], b[:, :, 3])
    p0, q0 = p - p.mean(axis=0), q - q.mean(axis=0)
    scale = float((p0 * q0).sum() / max((p0 * p0).sum(), 1e-18))
    return scale, turn, q.mean(axis=0) - scale * p.mean(axis=0)


def move_cameras(w2c, scale: float, turn, shift) -> np.ndarray:
    """World-to-camera 3x4s re-expressed in the world X' = scale R X + t: same view directions,
    centres moved, camera-frame distances scaled (every world point keeps its pixel)."""
    m = np.asarray(w2c, np.float64)[:, :3, :4]
    rotation = m[:, :, :3] @ np.asarray(turn, np.float64).T
    centre = scale * -np.einsum("nji,nj->ni", m[:, :, :3], m[:, :, 3]) @ np.asarray(turn, np.float64).T + shift
    return np.concatenate([rotation, -np.einsum("nij,nj->ni", rotation, centre)[..., None]], axis=2)


def gaussian_sim3(means, depths, extrinsics, intrinsics, sample: int = 50_000, seed: int = 0):
    """(scale, R, t, median residual): the similarity taking DA3's Gaussians (means (views, H, W, 3), one
    per pixel, in the frame DA3's Gaussian head built them in) onto the same pixels' depth back-projected
    through the published cameras. DA3's nested metric model scales depth and cameras after that head
    ran (~0.78 on the Mentra jobs), and with supplied cameras the head works in a normalised
    first-camera frame: unaligned, those seeds miss the cameras they are fitted to."""
    means = np.asarray(means, np.float64).reshape(-1, 3)
    targets = np.concatenate([unproject(d, np.asarray(e, np.float64)[:3, :4], np.asarray(k, np.float64))
                              for d, e, k in zip(depths, extrinsics, intrinsics)])
    good = np.flatnonzero(np.isfinite(means).all(axis=1) & np.isfinite(targets).all(axis=1)
                          & (np.asarray(depths).reshape(-1) > 0))
    pick = np.random.default_rng(seed).choice(good, min(sample, len(good)), replace=False)
    source, target = means[pick], targets[pick]
    fit = umeyama(source, target)
    miss = np.linalg.norm(fit[0] * source @ fit[1].T + fit[2] - target, axis=1)
    fit = umeyama(source[miss <= np.percentile(miss, 80)], target[miss <= np.percentile(miss, 80)])  # less sky and edges
    miss = np.linalg.norm(fit[0] * source @ fit[1].T + fit[2] - target, axis=1)
    return fit[0], fit[1], fit[2], float(np.median(miss))


def align_gaussian_ply(source: Path, destination: Path, scale: float, turn, shift) -> None:
    """Write `source` (3DGS PLY) moved by x -> scale R x + t: means and log-scales here, then
    level_gaussian_ply turns means, rotations and SH about the origin (shifted by R^T t first)."""
    vertices = PlyData.read(source)["vertex"].data.copy()
    before = np.asarray(turn, np.float64).T @ np.asarray(shift, np.float64)
    for i, axis in enumerate("xyz"):
        vertices[axis] = scale * vertices[axis] + before[i]
    for i in range(3):
        vertices[f"scale_{i}"] += math.log(scale)
    PlyData([PlyElement.describe(vertices, "vertex")], text=False).write(destination)
    level_gaussian_ply(destination, np.asarray(turn, np.float64))


def keep_views(prediction, index: list[int]) -> None:
    """Keep only views `index` of a DA3 Prediction, in place: held-out frames get DA3's cameras but
    never seed or fit the splat. Its Gaussians are (1, views * H * W, ...) blocks in view order."""
    import dataclasses

    count = len(prediction.depth)
    for name in ("depth", "sky", "conf", "extrinsics", "intrinsics", "processed_images"):
        if getattr(prediction, name, None) is not None:
            setattr(prediction, name, getattr(prediction, name)[index])
    if prediction.gaussians is not None:
        def pick(tensor):
            return tensor.reshape(tensor.shape[0], count, -1, *tensor.shape[2:])[:, index].reshape(
                tensor.shape[0], -1, *tensor.shape[2:])

        prediction.gaussians = type(prediction.gaussians)(**{
            field.name: pick(getattr(prediction.gaussians, field.name)) for field in dataclasses.fields(prediction.gaussians)})


def native_intrinsics(intrinsics, processed_hw, native_hw) -> np.ndarray:
    """DA3's K at its processed size, scaled to the input image's (DA3 resizes each axis, no crop)."""
    k = np.asarray(intrinsics, np.float32).copy()
    k[:, 0, :] *= native_hw[1] / processed_hw[1]
    k[:, 1, :] *= native_hw[0] / processed_hw[0]
    return k


def sfm_lens_prior(width: int, height: int) -> tuple[list[float], str, float]:
    """SfM's starting OPENCV camera (fx fy cx cy k1 k2 p1 p2) for one image size, where it came from, and
    how far (relative) the refined focal may leave it: the Mentra Live calibration for 1280x720 frames,
    else a focal guess with no distortion."""
    if (width, height) == MENTRA_LENS_SIZE:
        # ponytail: any 1280x720 camera starts from the Mentra lens; BA refines it and the report names the source
        return ([float(value) for value in MENTRA_LENS_OPENCV], "Mentra Live calibration (run 163110)",
                SFM_CALIBRATED_FOCAL_TOLERANCE)
    focal = SFM_FOCAL_PRIOR * max(width, height)
    return [focal, focal, width / 2, height / 2, 0.0, 0.0, 0.0, 0.0], f"focal {SFM_FOCAL_PRIOR} x long side, no distortion", 1.0


def sfm_lens_ok(camera: list[float], prior: list[float], tolerance: float) -> bool:
    """Whether a refined camera's fx and fy stay within `tolerance` (relative, either way) of the prior's."""
    return all(1 / (1 + tolerance) <= value / start <= 1 + tolerance for value, start in zip(camera[:2], prior[:2]))


def sfm_rotation_disagreement(first: dict, second: dict) -> tuple[int, float | None]:
    """(shared frames, p90 degrees) of the relative-rotation error between two models over every pair of
    frames both posed: angle of (R_i R_j^T)_first against (R_i R_j^T)_second, from {name: 3x3 cam_from_world}.
    Needs no alignment between the models' worlds. None under 3 shared frames."""
    shared = sorted(set(first) & set(second))
    if len(shared) < 3:
        return len(shared), None
    turn = np.stack([np.asarray(second[name]).T @ np.asarray(first[name]) for name in shared])
    trace = np.einsum("iab,jab->ij", turn, turn)[np.triu_indices(len(shared), 1)]  # trace(E_ij) for i < j
    return len(shared), float(np.percentile(np.degrees(np.arccos(np.clip((trace - 1) / 2, -1, 1))), 90))


def sfm_stages(frames: int) -> list[dict]:
    """The SfM fallback chain, run in order until one stage registers enough frames:
    1. incremental mapping with COLMAP's default absolute-pose thresholds;
    2. incremental with relaxed thresholds and broader matching, since a frame after a fast head turn at
       ~1 fps shares few points with the model (run 164325: 16-18/24 at defaults, 24/24 relaxed);
    3. the global mapper (GLOMAP) on stage 2's matches: no registration order to get stuck in.
    Exhaustive matching up to SFM_EXHAUSTIVE_MAX frames, sequential (overlap 20) past it; the later stages
    match exhaustively up to 2x that, sequential with overlap 50 past it. Under SFM_EXHAUSTIVE_MAX every
    stage shares stage 1's matches. Guided matching was tried: +1 frame on 164142, but 17 min more on 100
    frames, and 2 of 5 GLOMAP runs on its matches put frames 5-50 deg off (unguided: 0 of 4)."""
    def pairs(limit, overlap):
        exhaustive = frames <= limit
        return {"pairs": "exhaustive" if exhaustive else "sequential", "overlap": None if exhaustive else overlap, "guided": False}

    # ponytail: no loop detection on the sequential path (it needs a vocab-tree file), overlap only.
    base, broad = pairs(SFM_EXHAUSTIVE_MAX, 20), pairs(2 * SFM_EXHAUSTIVE_MAX, 50)
    return [{"name": "incremental", "mapper": "incremental", "matching": base,
             "abs_pose_min_num_inliers": 30, "abs_pose_min_inlier_ratio": 0.25, "init_min_num_inliers": 100},
            {"name": "incremental_relaxed", "mapper": "incremental", "matching": broad,
             "abs_pose_min_num_inliers": 15, "abs_pose_min_inlier_ratio": 0.15, "init_min_num_inliers": 50},
            {"name": "global", "mapper": "global", "matching": broad}]


def sfm_enough(registered: int, frames: int, min_registered: float) -> bool:
    """Whether a model with `registered` of `frames` images meets sfm_min_registered."""
    return registered >= min_registered * frames


def solve_sfm(paths: list[str], work: Path, min_registered: float = 1.0, stages: list[dict] | None = None) -> dict:
    """pycolmap structure-from-motion on the CPU over the job's own images: SIFT and one shared OPENCV
    camera (principal point held at its prior) started from sfm_lens_prior(), then the sfm_stages() chain
    until a stage's largest model registers `min_registered` of the images. A stage's model is refused
    (row "rejected") when its focal leaves the prior's tolerance, or when it disagrees with the largest
    model accepted so far by over SFM_STAGE_AGREE_DEG. Returns the passing model, or the largest accepted
    one when none passes, with every stage's counts, error and timings in "stages"."""
    import shutil

    import pycolmap

    folder, names = Path(paths[0]).parent, [Path(path).name for path in paths]
    assert all(Path(path).parent == folder for path in paths), "SfM reads the images from one folder"
    with Image.open(paths[0]) as first:
        width, height = first.size
    prior, prior_source, tolerance = sfm_lens_prior(width, height)
    threads = os.cpu_count() or 4
    work.mkdir(parents=True, exist_ok=True)
    features, clock = work / "features.db", time.monotonic()
    reader = pycolmap.ImageReaderOptions()
    reader.camera_model, reader.camera_params = "OPENCV", ",".join(f"{value:g}" for value in prior)
    extraction = pycolmap.FeatureExtractionOptions()
    extraction.num_threads, extraction.use_gpu = threads, False
    pycolmap.extract_features(features, folder, image_names=names, camera_mode=pycolmap.CameraMode.SINGLE,
                              reader_options=reader, extraction_options=extraction, device=pycolmap.Device.cpu)
    extract_s, databases, report, best = round(time.monotonic() - clock, 1), {}, [], None
    for stage in stages or sfm_stages(len(paths)):
        clock, match = time.monotonic(), stage["matching"]
        key = (match["pairs"], match["overlap"], match["guided"])
        if key not in databases:  # each matching setting matches its own copy of the features
            databases[key] = work / f"matches-{len(databases)}.db"
            shutil.copy(features, databases[key])
            matching = pycolmap.FeatureMatchingOptions()
            matching.num_threads, matching.use_gpu, matching.guided_matching = threads, False, match["guided"]
            if match["pairs"] == "exhaustive":
                pycolmap.match_exhaustive(databases[key], matching_options=matching, device=pycolmap.Device.cpu)
            else:
                pairing = pycolmap.SequentialPairingOptions()
                pairing.overlap, pairing.quadratic_overlap = match["overlap"], True
                pycolmap.match_sequential(databases[key], matching_options=matching, pairing_options=pairing,
                                          device=pycolmap.Device.cpu)
        matched, out = time.monotonic(), work / stage["name"]
        out.mkdir(exist_ok=True)
        try:
            if stage["mapper"] == "incremental":
                mapper = pycolmap.IncrementalPipelineOptions()
                mapper.num_threads = mapper.mapper.num_threads = threads
                mapper.random_seed = mapper.mapper.random_seed = 1
                mapper.mapper.abs_pose_min_num_inliers = stage["abs_pose_min_num_inliers"]
                mapper.mapper.abs_pose_min_inlier_ratio = stage["abs_pose_min_inlier_ratio"]
                mapper.mapper.init_min_num_inliers = stage["init_min_num_inliers"]
                assert mapper.mapper.init_min_num_inliers == stage["init_min_num_inliers"], "nested options are copies"
                models = pycolmap.incremental_mapping(databases[key], folder, out, options=mapper)
            else:
                world = pycolmap.GlobalPipelineOptions()
                world.num_threads = world.mapper.num_threads = threads
                world.random_seed = world.mapper.random_seed = 1
                world.mapper.global_positioning.use_gpu = world.mapper.bundle_adjustment.ceres.use_gpu = False
                assert not world.mapper.global_positioning.use_gpu, "nested options are copies"
                shutil.copy(databases[key], out / "database.db")  # GLOMAP may rewrite the two-view geometry
                models = pycolmap.global_mapping(out / "database.db", folder, out, options=world)
            error = None
        except Exception as failure:  # a stage that crashes counts as registering nothing; the next one runs
            models, error = {}, f"{type(failure).__name__}: {failure}"
        model = max(models.values(), key=lambda candidate: candidate.num_reg_images(), default=None)
        row = {"stage": stage["name"], "registered": model.num_reg_images() if model else 0,
               "model_sizes": sorted((m.num_reg_images() for m in models.values()), reverse=True),
               "mean_reprojection_error_px": round(float(model.compute_mean_reprojection_error()), 4) if model else None,
               "points3D": int(model.num_points3D()) if model else 0,
               "timings_s": {"match": round(matched - clock, 1), "map": round(time.monotonic() - matched, 1)},
               **({"error": error} if error else {})}
        report.append(row)
        if model is None:
            continue
        camera = [float(value) for value in next(iter(model.cameras.values())).params]
        turns = {model.images[i].name: np.asarray(model.images[i].cam_from_world().rotation.matrix()) for i in model.reg_image_ids()}
        row["fx_fy"] = [round(value, 2) for value in camera[:2]]
        if not sfm_lens_ok(camera, prior, tolerance):
            row["rejected"] = f"focal {camera[0]:.0f}/{camera[1]:.0f} px is outside {tolerance:g} of the prior's {prior[0]:.0f}"
            continue
        if best is not None:
            shared, p90 = sfm_rotation_disagreement(turns, best[2])
            row["vs_" + best[1]["stage"]] = {"shared": shared, "relative_rotation_p90_deg": None if p90 is None else round(p90, 3)}
            if p90 is not None and p90 > SFM_STAGE_AGREE_DEG:
                row["rejected"] = f"disagrees with {best[1]['stage']}: relative rotations p90 {p90:.1f} deg over {shared} frames"
                continue
        if best is None or row["registered"] > best[1]["registered"]:
            best = (model, row, turns)
        if sfm_enough(row["registered"], len(paths), min_registered):
            break
    if best is None:
        error = RuntimeError("structure-from-motion found no usable model in any stage: " + ", ".join(
            f"{r['stage']} {r['registered']}{' (' + r['rejected'] + ')' if 'rejected' in r else ''}" for r in report))
        error.sfm_stages = report
        raise error
    model, row, _ = best
    camera = next(iter(model.cameras.values()))
    view = {name: n for n, name in enumerate(names)}
    return {"w2c": {view[model.images[i].name]: np.asarray(model.images[i].cam_from_world().matrix(), np.float64)
                    for i in model.reg_image_ids()},
            "camera": [float(value) for value in camera.params], "camera_model": str(camera.model_name),
            "width": width, "height": height, "pycolmap": pycolmap.__version__,
            "stage": row["stage"], "stages": report, "lens_prior": {"source": prior_source, "opencv": prior, "focal_tolerance": tolerance},
            "mean_reprojection_error_px": row["mean_reprojection_error_px"], "points3D": row["points3D"],
            "model_sizes": row["model_sizes"], "timings_s": {"extract": extract_s, **{
                f"{r['stage']}_{part}": seconds for r in report for part, seconds in r["timings_s"].items()}}}


def sfm_cameras(paths: list[str], root: Path, min_registered: float) -> dict:
    """SfM cameras for the job's images, undistorted to one pinhole camera: {"views": undistorted PNG per
    image (None if unregistered), "w2c": (images, 3, 4) SfM-world cameras (NaN if unregistered), "K"
    (pixel centres at +0.5, for DA3 and gsplat), "size" (width, height), "maps" (for masks), "lens"
    (for scoring against the raw frames, gaussian_refiner._lens_warp), "report"}. Raises when under
    `min_registered` of them register in every stage of sfm_stages(); the error's `sfm_stages` lists them."""
    import cv2

    solved = solve_sfm(paths, root / "sfm", min_registered)
    registered = sorted(solved["w2c"])
    if not sfm_enough(len(registered), len(paths), min_registered):
        counts = ", ".join(f"{row['stage']} {row['registered']}" for row in solved["stages"])
        error = RuntimeError(f"structure-from-motion registered at most {len(registered)} of {len(paths)} frames "
                             f"({counts}), under sfm_min_registered {min_registered:g}")
        error.sfm_stages = solved["stages"]
        raise error
    assert solved["camera_model"] == "OPENCV", solved["camera_model"]
    fx, fy, cx, cy, *dist = solved["camera"]
    clock = time.monotonic()
    k, size, map_x, map_y = undistortion(opencv_k(fx, fy, cx, cy), dist, solved["width"], solved["height"])
    views = [None] * len(paths)
    for i in registered:
        views[i] = str(root / f"undistorted-{i:04d}.png")
        raw = cv2.imread(paths[i], cv2.IMREAD_COLOR)
        assert raw is not None and raw.shape[:2] == (solved["height"], solved["width"]), f"image {i} is not {solved['width']}x{solved['height']}"
        cv2.imwrite(views[i], cv2.remap(raw, map_x, map_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE),
                    [cv2.IMWRITE_PNG_COMPRESSION, 1])
    w2c = np.full((len(paths), 3, 4), np.nan)
    for i in registered:
        w2c[i] = solved["w2c"][i]
    edge = k.copy()  # DA3 and gsplat put pixel centres at +0.5; the maps above put them at integers
    edge[:2, 2] += 0.5
    report = {key: solved[key] for key in ("pycolmap", "stage", "stages", "lens_prior", "mean_reprojection_error_px",
                                           "points3D", "model_sizes")}
    report.update(
        frames=len(paths), registered=len(registered), unregistered_views=[i for i in range(len(paths)) if i not in solved["w2c"]],
        settings="SIFT, one OPENCV camera started from lens_prior (principal point held there, focal and distortion "
                 "refined), fallback chain incremental (abs-pose 30 / 0.25, init 100) -> incremental relaxed "
                 "(15 / 0.15, init 50) -> global (GLOMAP); exhaustive matching up to "
                 f"{SFM_EXHAUSTIVE_MAX} frames ({2 * SFM_EXHAUSTIVE_MAX} for the later stages), sequential past it; a "
                 "stage's model is refused if its focal leaves lens_prior's focal_tolerance or its relative "
                 f"rotations disagree with the largest earlier model by over {SFM_STAGE_AGREE_DEG} deg (p90)",
        camera_opencv=dict(zip(("fx", "fy", "cx", "cy", "k1", "k2", "p1", "p2"), [round(v, 6) for v in solved["camera"]])),
        camera_convention="COLMAP pixels (centres at +0.5), raw images",
        undistorted={"width": size[0], "height": size[1], "fx": round(float(edge[0, 0]), 4), "fy": round(float(edge[1, 1]), 4),
                     "cx": round(float(edge[0, 2]), 4), "cy": round(float(edge[1, 2]), 4), "convention": "COLMAP pixels (centres at +0.5)"},
        timings_s={**solved["timings_s"], "undistort": round(time.monotonic() - clock, 1)})
    return {"views": views, "w2c": w2c, "K": edge.astype(np.float32), "size": size, "maps": (map_x, map_y),
            "lens": (size, functools.partial(raw_to_pinhole, camera=solved["camera"], k=k)),
            "raw_size": (solved["width"], solved["height"]), "registered": registered, "report": report}


# ---- LiDAR (iOS captures, local/CAPTURE_DEPTH.md) ----------------------------------------------
# Frames: depth maps are z-depth in metres along the OpenCV camera's +Z (x right, y down), upright
# like the images. Extrinsics are OpenCV world-to-camera into the ARKit world (right-handed, +Y up,
# metres, origin where the session started). unproject() inverts them, so points land in ARKit world.

def usable_depth(depth_mm: np.ndarray, confidence: np.ndarray) -> np.ndarray:
    """Metres where the LiDAR pixel is a measurement, 0 elsewhere: high confidence only, within
    LIDAR_MAX_M, and not a flying pixel (3x3 neighbourhood spread over LIDAR_EDGE_FRAC of the depth;
    an invalid neighbour counts as 0 m, so hole borders go too)."""
    depth = depth_mm.astype(np.float32) / 1000.0  # 16-bit PNG in millimetres, 0 = invalid (DepthCaptureImpl.swift:34-96)
    windows = np.lib.stride_tricks.sliding_window_view(np.pad(depth, 1, mode="edge"), (3, 3))
    spread = windows.max(axis=(2, 3)) - windows.min(axis=(2, 3))
    depth[(confidence < LIDAR_MIN_CONFIDENCE) | (depth > LIDAR_MAX_M) | (spread > LIDAR_EDGE_FRAC * depth)] = 0
    return depth


def read_lidar(request: dict, root: Path, count: int) -> list[np.ndarray | None]:
    """Per view: usable LiDAR depth (see usable_depth), turned upright like the images, or None.
    A depth frame without its confidence map is not trusted."""
    urls = request.get("depth_urls") or [None] * count
    confidence_urls = request.get("depth_confidence_urls") or [None] * count
    turns = int(request.get("depth_turns_cw", 0))
    depths = []
    for index, (url, confidence_url) in enumerate(zip(urls, confidence_urls)):
        if not url or not confidence_url:
            depths.append(None)
            continue
        depth_path, confidence_path = root / f"depth-{index:04d}.png", root / f"confidence-{index:04d}.png"
        download(url, depth_path)
        download(confidence_url, confidence_path)
        with Image.open(depth_path) as image, Image.open(confidence_path) as confidence:
            depth_mm, levels = np.asarray(image), np.asarray(confidence)
        if depth_mm.ndim != 2 or levels.shape != depth_mm.shape or depth_mm.dtype.itemsize < 2:
            raise ValueError(f"view {index}: expected a 16-bit depth PNG and a confidence PNG of the same size")
        depths.append(np.ascontiguousarray(np.rot90(usable_depth(depth_mm, levels), -turns)))  # rot90(-1) = clockwise
    return depths


def lidar_points(depth: np.ndarray, extrinsic, intrinsic) -> tuple[np.ndarray, np.ndarray]:
    """ARKit-world points (metres) of a view's usable LiDAR pixels, and their flat pixel indices."""
    usable = np.flatnonzero(depth > 0)
    world = unproject(depth, np.asarray(extrinsic, dtype=np.float64)[:3, :4], np.asarray(intrinsic, dtype=np.float64))
    return world[usable].astype(np.float32), usable


def fog_options(request: dict) -> dict:
    """Export-time LiDAR cleanup of the fitted splat (carve_fog). fog_carve: on/off. A Gaussian is fog when
    at least fog_min_views views measured a surface farther along its ray by more than fog_tol times the
    range, kept within [fog_floor_m, fog_cap_m] metres. fog_off_surface_m: Gaussians farther than this
    from every LiDAR seed point are also checked for being hidden behind measured surfaces or isolated.
    reseed_gaps: put LiDAR seed points back where the splat has no Gaussian on the measured surface.
    History: off until run a1b07998. On job 22287c60 the relative-only rule removed 1.1% and held-out
    PSNR fell 0.08 dB. On a1b07998 half the fog sat 15 cm or more off the LiDAR surface and a 10% tolerance
    at 3 m (0.3 m) could not see the rest. Held-out score with the new rules: A/B pending."""
    return {"carve": option(request, "fog_carve", "SPATIAL_FOG_CARVE", True),
            "tol": option(request, "fog_tol", "SPATIAL_FOG_TOL", 0.1),
            "min_views": option(request, "fog_min_views", "SPATIAL_FOG_MIN_VIEWS", 3),
            "floor_m": option(request, "fog_floor_m", "SPATIAL_FOG_FLOOR_M", 0.03),
            "cap_m": option(request, "fog_cap_m", "SPATIAL_FOG_CAP_M", 0.10),
            "off_surface_m": option(request, "fog_off_surface_m", "SPATIAL_FOG_OFF_SURFACE_M", 0.15),
            "reseed": option(request, "reseed_gaps", "SPATIAL_RESEED_GAPS", True)}


def nearest_depth(depth: np.ndarray, reach: int) -> np.ndarray:
    """Per pixel, the nearest valid depth within `reach` pixels (0 where there is none)."""
    far = np.where(np.asarray(depth) > 0, depth, np.inf)
    windows = np.lib.stride_tricks.sliding_window_view(np.pad(far, reach, constant_values=np.inf), (2 * reach + 1,) * 2)
    near = windows.min(axis=(2, 3))
    return np.where(np.isfinite(near), near, 0).astype(np.float32)


def lidar_fog(means, depths, extrinsics, intrinsics, tol: float = 0.1, min_views: int = 3,
              reach: int = 2, floor: float = 0.0, cap: float = float("inf")) -> tuple[np.ndarray, list]:
    """Fog: Gaussians whose centre the LiDAR saw clearly through (a surface over (1 + tol) times
    farther along the ray) from at least `min_views` views, and from more views than measured a
    surface at it. Where the LiDAR has no measurement (holes, past LIDAR_MAX_M, depth edges) it is
    no evidence either way, so nothing there goes. `depths`: usable_depth maps (0 = none) with their
    own depth intrinsics. Each map is first replaced by its nearest depth within `reach` pixels, so a
    ray grazing a wall or passing an object's edge (where one pixel off lands on the far surface) is
    not taken for seeing through. Returns the mask and, per view, how many fog Gaussians that view saw through."""
    valid = [np.asarray(depth) > 0 for depth in depths]
    depths = [nearest_depth(depth, reach) for depth in depths]
    violations, support = free_space_votes(means, depths, extrinsics, intrinsics, valid, tol=tol, floor=floor, cap=cap)
    fog = (violations >= min_views) & (violations > support)
    chosen = np.asarray(means, np.float64)[fog]
    per_view = [int(free_space_votes(chosen, [d], [e], [k], [ok], tol=tol, floor=floor, cap=cap)[0].sum())
                for d, e, k, ok in zip(depths, extrinsics, intrinsics, valid)]
    return fog, per_view


def behind_votes(points, depths, extrinsics, intrinsics, margin: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(behind, contra, unmeasured) view counts per world point. behind: the view measured a surface over
    `margin` metres nearer than the point, so the point sits inside or behind what the LiDAR saw. contra:
    the view measured the point's own depth or farther. unmeasured: the point is in frame but that pixel
    has no depth (out of LiDAR range, low confidence)."""
    valid = [np.asarray(depth) > 0 for depth in depths]
    front, at = free_space_votes(points, depths, extrinsics, intrinsics, valid, tol=1.0, floor=margin, cap=margin)
    measured = free_space_votes(points, depths, extrinsics, intrinsics, valid, tol=float("inf"))[1]
    in_frame = free_space_votes(points, [np.ones(ok.shape, np.float32) for ok in valid], extrinsics, intrinsics,
                                [np.ones(ok.shape, bool) for ok in valid], tol=float("inf"))[1]
    return measured - front - at, front + at, in_frame - measured


def carve_fog(source: Path, destination: Path, depths, extrinsics, intrinsics, tol: float, min_views: int,
              names=None, floor: float = 0.0, cap: float = float("inf"), surface=None, colors=None,
              voxel: float | None = None, off_m: float = 0.15, reseed: bool = True) -> dict:
    """Write `source` (3DGS PLY) to `destination` cleaned against the LiDAR; report what went and came.
    Removed: lidar_fog's Gaussians (in measured free space); and, among the Gaussians farther than `off_m`
    from every `surface` point (the LiDAR seed cloud, (N, 3)), the `hidden` ones (at least `min_views` views
    measured a surface over `off_m` in front of them, none saw them, and most views that frame them have
    depth there, which keeps content beyond LiDAR range) and the `lone` ones (isolated() floaters in
    LiDAR-measured space). Added (`reseed`, needs `colors` and the seed `voxel`): `surface` points with no
    remaining Gaussian within 3 voxels come back as discs. They are real LiDAR measurements with their
    camera colour, but not photometrically optimised. Views without depth or depth intrinsics are left
    out of the vote. `names`: each view's capture index for the per-view report (default 0..n-1)."""
    from scipy.spatial import cKDTree

    started = time.monotonic()
    views = [i for i, (d, k) in enumerate(zip(depths, intrinsics)) if d is not None and k is not None]
    names = list(range(len(depths))) if names is None else list(names)
    seen = [depths[i] for i in views], [extrinsics[i] for i in views], [intrinsics[i] for i in views]
    vertices = PlyData.read(source)["vertex"].data
    means = np.column_stack([vertices["x"], vertices["y"], vertices["z"]])
    fog, per_view = lidar_fog(means, *seen, tol, min_views, floor=floor, cap=cap)
    hidden, lone = np.zeros(len(means), bool), np.zeros(len(means), bool)
    if surface is not None and len(surface):
        off = np.flatnonzero(~fog & np.isinf(cKDTree(surface).query(means, distance_upper_bound=off_m, workers=-1)[0]))
        behind, contra, unmeasured = behind_votes(means[off], *seen, off_m)
        hide = (behind >= min_views) & (contra == 0) & (behind > unmeasured)
        alone = ~hide & isolated(means)[off] & (behind + contra > unmeasured)
        hidden[off[hide]], lone[off[alone]] = True, True
    gone = fog | hidden | lone
    opacity = 1 / (1 + np.exp(-vertices["opacity"].astype(np.float64)))
    kept, added, flat = vertices[~gone], 0, None
    if reseed and voxel and surface is not None and len(surface):
        bare = np.isinf(cKDTree(means[~gone]).query(surface, distance_upper_bound=3 * voxel, workers=-1)[0])
        rows = seed_rows(np.asarray(surface)[bare], np.asarray(colors)[bare], vertices.dtype, math.log(voxel))
        flat = round(orient_discs(rows), 4)
        kept, added = np.concatenate([kept, rows]), int(bare.sum())
    PlyData([PlyElement.describe(kept, "vertex")], text=False).write(destination)
    return {"removed": int(gone.sum()), "of": int(len(gone)), "tol": tol, "min_views": min_views,
            "floor_m": floor, "cap_m": cap if math.isfinite(cap) else None, "off_surface_m": off_m,
            "removed_fog": int(fog.sum()), "removed_hidden": int(hidden.sum()), "removed_lone": int(lone.sum()),
            "reseeded": added, "reseeded_disc_fraction": flat,
            "reseeded_note": "measured LiDAR points with camera colour, not photometrically optimised" if added else None,
            "opacity_weighted_share": round(float(opacity[gone].sum() / max(opacity.sum(), 1e-12)), 4),
            "removed_opacity_q10_50_90": np.percentile(opacity[gone], [10, 50, 90]).round(3).tolist() if gone.any() else None,
            "views": len(views), "per_view_seen_through": {str(names[i]): n for i, n in zip(views, per_view)},
            "seconds": round(time.monotonic() - started, 1)}


def fill_walls(source: Path, destination: Path, depths, extrinsics, intrinsics) -> dict:
    """SYNTHETIC wall fill: write guessed Gaussians for the unseen parts of `source`'s walls to
    `destination`, a separate file. Never merged into the real-capture splat (README: label generative
    output, keep it out of real-capture ground truth). A hole stays open where 2 or more LiDAR views
    measured free space through it (door, window)."""
    import wall_fill

    started = time.monotonic()
    views = [i for i, (d, k) in enumerate(zip(depths, intrinsics)) if d is not None and k is not None]
    seen = [depths[i] for i in views], [extrinsics[i] for i in views], [intrinsics[i] for i in views]
    valid = [np.asarray(depth) > 0 for depth in seen[0]]
    vertices = PlyData.read(source)["vertex"].data
    solid = vertices["opacity"] > -0.85  # opacity over 0.3: fog must not draw walls
    means = np.column_stack([vertices[axis][solid] for axis in "xyz"])
    rgb = np.clip((np.column_stack([vertices[f"f_dc_{i}"][solid] for i in range(3)]) * SH_C0 + 0.5) * 255, 0, 255)
    # ponytail: only the LiDAR decides what is an opening, so an opening onto space beyond its 5 m range
    # can be painted over. Add the DA3 far depth to this vote if that shows up in a scan.
    sizes = np.exp(np.column_stack([vertices[f"scale_{i}"][solid] for i in range(3)]).max(axis=1))
    # Fill only where the LiDAR measured wall that the splat lacks (user, 2026-11-11: confirm, do not guess).
    surface = voxel_fuse(np.concatenate([lidar_points(d, e, k)[0] for d, e, k in zip(*seen)]).astype(np.float64), 0.02)[0]
    points, colors, quats, report = wall_fill.fill(means, rgb, lambda p: free_space_votes(p, *seen, valid)[0] >= 2, sizes=sizes,
                                                   surface=surface, eyes=[-np.asarray(e, np.float64)[:3, :3].T @ np.asarray(e, np.float64)[:3, 3] for e in seen[1]],
                                                   cov=wall_fill.covariances(np.exp(np.column_stack([vertices[f"scale_{i}"][solid] for i in range(3)])),
                                                                             np.column_stack([vertices[f"rot_{i}"][solid] for i in range(4)])))
    if len(points):
        rows = seed_rows(points, colors, vertices.dtype, math.log(wall_fill.PIXEL_M))
        for i in range(4):
            rows[f"rot_{i}"] = quats[:, i]
        rows["scale_2"] = math.log(wall_fill.PIXEL_M * 0.1)
        rows["opacity"] = math.log(9)  # 0.9
        PlyData([PlyElement.describe(rows, "vertex")], text=False).write(destination)
    return {**report, "file": destination.name if len(points) else None, "views": len(views),
            "seconds": round(time.monotonic() - started, 1)}


def voxel_downsample(points: np.ndarray, colors: np.ndarray, voxel: float, limit: int) -> tuple[np.ndarray, np.ndarray]:
    """One point per `voxel`-metre cell (the first one seen), then at most `limit` at random."""
    # ponytail: cells pack into one int64 (21 bits per axis, +-21 km at 2 cm); a random cut past
    # `limit` thins evenly but not by coverage. Grow the voxel instead if scenes get bigger.
    cells = np.clip(np.floor(points / voxel).astype(np.int64) + 2**20, 0, 2**21 - 1)
    _, first = np.unique((cells[:, 0] << 42) | (cells[:, 1] << 21) | cells[:, 2], return_index=True)
    first.sort()
    if len(first) > limit:
        first = np.sort(np.random.default_rng(0).choice(first, limit, replace=False))
    return points[first], colors[first]


def voxel_fuse(points: np.ndarray, voxel: float, weights: np.ndarray | None = None):
    """Weighted mean point per `voxel`-metre cell (weight 1 each by default). Returns the means,
    each cell's total weight and the index of its first point (input order)."""
    cells = np.clip(np.floor(points / voxel).astype(np.int64) + 2**20, 0, 2**21 - 1)  # +-21 km at 2 cm
    _, first, inverse = np.unique((cells[:, 0] << 42) | (cells[:, 1] << 21) | cells[:, 2],
                                  return_index=True, return_inverse=True)
    inverse = inverse.reshape(-1)
    weights = np.ones(len(points)) if weights is None else np.asarray(weights, np.float64)
    total = np.bincount(inverse, weights)
    means = np.stack([np.bincount(inverse, weights * points[:, axis]) for axis in range(3)], axis=1) / total[:, None]
    return means.astype(np.float32), total, first


def camera_feature(w2c) -> np.ndarray:
    """Camera centre and view direction (OpenCV +Z) in world, the 6-D pose the frame picker uses."""
    rotation, translation = np.asarray(w2c, np.float64)[:3, :3], np.asarray(w2c, np.float64)[:3, 3]
    return np.concatenate([-rotation.T @ translation, rotation[2]])


def seed_cloud(request: dict, root: Path, images: list, extrinsics, intrinsics, depths: list, depth_intrinsics: list,
               limit: int) -> tuple[np.ndarray, np.ndarray, dict]:
    """LiDAR seed for the fit: every vetted depth frame the importer listed (seed_depth_*, all of
    the capture's, not only the fitted frames), else the fitted frames' own depth. Each map passes
    usable_depth, is back-projected into the ARKit world and fused into voxel means; past `limit`
    the voxel grows until the cloud fits, so coverage stays even. A voxel takes the median colour
    of the up-to-3 fitted frames nearest (in pose) to the depth frame that saw it first, where it
    projects inside that frame and is not hidden behind its LiDAR depth; 128 grey otherwise."""
    turns = int(request.get("depth_turns_cw", 0))
    urls = request.get("seed_depth_urls") or []
    if urls:
        seeds = zip(urls, request["seed_depth_confidence_urls"], request["seed_depth_extrinsics"],
                    request["seed_depth_intrinsics"], [None] * len(urls))
    else:
        seeds = ((None, None, w2c, k, depth) for w2c, k, depth in zip(extrinsics, depth_intrinsics, depths) if depth is not None)
    voxel, fused, weights, frames, features, used = LIDAR_VOXEL_M or hardware.limits(hardware_profile)["lidar_voxel_m"], np.zeros((0, 3), np.float32), np.zeros(0), np.zeros(0, int), [], 0
    pending, pending_frames = [], []
    for frame, (url, confidence_url, w2c, k, depth) in enumerate(seeds):
        if depth is None:
            depth_path, confidence_path = root / "seed-depth.png", root / "seed-confidence.png"
            download(url, depth_path)
            download(confidence_url, confidence_path)
            with Image.open(depth_path) as image, Image.open(confidence_path) as confidence:
                depth_mm, levels = np.asarray(image), np.asarray(confidence)
            if depth_mm.ndim != 2 or levels.shape != depth_mm.shape or depth_mm.dtype.itemsize < 2:
                raise ValueError(f"seed depth {frame}: expected a 16-bit depth PNG and a confidence PNG of the same size")
            depth = np.ascontiguousarray(np.rot90(usable_depth(depth_mm, levels), -turns))
        world, _ = lidar_points(depth, w2c, k)
        features.append(camera_feature(w2c))
        used += int(len(world) > 0)
        pending.append(world)
        pending_frames.append(np.full(len(world), frame))
        if sum(map(len, pending)) > 4_000_000 or frame % 128 == 127:  # fuse as we go: bounded RAM
            fused, weights, first = voxel_fuse(np.concatenate([fused, *pending]), voxel,
                                               np.concatenate([weights, np.ones(sum(map(len, pending)))]))
            frames, pending, pending_frames = np.concatenate([frames, *pending_frames])[first], [], []
    if pending:
        fused, weights, first = voxel_fuse(np.concatenate([fused, *pending]), voxel,
                                           np.concatenate([weights, np.ones(sum(map(len, pending)))]))
        frames = np.concatenate([frames, *pending_frames])[first]
    while len(fused) > limit:  # surfaces: the cell count falls with the square of the voxel
        voxel *= max(1.05, math.sqrt(len(fused) / limit))
        fused, weights, first = voxel_fuse(fused, voxel, weights)
        frames = frames[first]
    # Colour from the fitted frames (never the held-out ones: they are not in `images`).
    fitted = np.stack([camera_feature(w2c) for w2c in extrinsics])
    nearest = np.argsort(((np.stack(features)[:, None] - fitted[None]) ** 2).sum(-1), axis=1)[:, :3] if features else np.zeros((0, 3), int)
    candidates = nearest[frames] if len(frames) else np.zeros((0, 3), int)
    samples = np.full((len(fused), candidates.shape[1], 3), np.nan, np.float32)
    for view, (image, w2c, k, depth) in enumerate(zip(images, extrinsics, intrinsics, depths)):
        w2c, k, height, width = np.asarray(w2c, np.float64), np.asarray(k, np.float64), *image.shape[:2]
        for slot in range(candidates.shape[1]):
            chosen = np.flatnonzero(candidates[:, slot] == view)
            camera = fused[chosen] @ w2c[:3, :3].T + w2c[:3, 3]
            z = np.maximum(camera[:, 2], 1e-6)
            u, v = np.round(k[0, 0] * camera[:, 0] / z + k[0, 2]), np.round(k[1, 1] * camera[:, 1] / z + k[1, 2])
            ok = (camera[:, 2] > 0.05) & (u >= 0) & (u < width) & (v >= 0) & (v < height)
            u, v = u.astype(int).clip(0, width - 1), v.astype(int).clip(0, height - 1)
            if depth is not None:  # hidden behind what this frame's LiDAR measured: not its colour
                measured = depth[(v * depth.shape[0]) // height, (u * depth.shape[1]) // width]
                ok &= (measured == 0) | (camera[:, 2] < measured * 1.05 + 0.05)
            samples[chosen[ok], slot] = image[v[ok], u[ok]]
    seen = ~np.isnan(samples[..., 0]).all(axis=1)
    colors = np.full((len(fused), 3), 128, np.uint8)
    colors[seen] = np.round(np.nanmedian(samples[seen], axis=1)).astype(np.uint8)
    return fused, colors, {"seed_depth_frames": used, "seed_voxel_m": round(voxel, 4),
                           "seed_colored_fraction": round(float(seen.mean()), 4) if len(seen) else 0.0}


def lidar_cloud(depths, extrinsics, depth_intrinsics, image_paths, limit: int) -> tuple[np.ndarray, np.ndarray]:
    """Voxel-downsampled ARKit-world points with RGB from every view's usable LiDAR pixels."""
    points, colors = [], []
    for depth, extrinsic, intrinsic, path in zip(depths, extrinsics, depth_intrinsics, image_paths):
        if depth is None:
            continue
        world, usable = lidar_points(depth, extrinsic, intrinsic)
        with Image.open(path) as image:
            image.draft("RGB", depth.shape[::-1])  # JPEG decodes at a reduced scale when it can
            # The depth map covers the image's whole field of view, so a box filter to its size
            # gives each depth pixel the colour of the image block it measured.
            rgb = np.asarray(image.convert("RGB").resize(depth.shape[::-1], Image.BOX)).reshape(-1, 3)[usable]
        points.append(world)
        colors.append(rgb)
    if not points:
        return np.zeros((0, 3), np.float32), np.zeros((0, 3), np.uint8)
    return voxel_downsample(np.concatenate(points), np.concatenate(colors),
                            LIDAR_VOXEL_M or hardware.limits(hardware_profile)["lidar_voxel_m"], limit)


def depth_scale_ratios(depths, extrinsics, depth_intrinsics, prediction, da3_intrinsics) -> list[float | None]:
    """Per DA3 view: median of LiDAR z / DA3 depth where LiDAR points project into DA3's image
    (da3_intrinsics: DA3's K with pixel centres at integers, main()'s k_int)."""
    ratios = []
    for depth, extrinsic, intrinsic, da3_depth, da3_extrinsic, da3_k in zip(
            depths, extrinsics, depth_intrinsics, prediction.depth, prediction.extrinsics, da3_intrinsics):
        if depth is None:
            ratios.append(None)
            continue
        world, _ = lidar_points(depth, extrinsic, intrinsic)
        camera = world @ np.asarray(da3_extrinsic[:3, :3]).T + np.asarray(da3_extrinsic[:3, 3])
        camera = camera[camera[:, 2] > 1e-3]
        u = np.round(da3_k[0, 0] * camera[:, 0] / camera[:, 2] + da3_k[0, 2]).astype(int)
        v = np.round(da3_k[1, 1] * camera[:, 1] / camera[:, 2] + da3_k[1, 2]).astype(int)
        inside = (u >= 0) & (u < da3_depth.shape[1]) & (v >= 0) & (v < da3_depth.shape[0])
        predicted = da3_depth[v[inside], u[inside]]
        good = np.isfinite(predicted) & (predicted > 0)
        ratios.append(float(np.median(camera[inside][good, 2] / predicted[good])) if good.any() else None)
    return ratios


def clear_path(centres: np.ndarray, nearest, clearance: float, rounds: int = 8) -> tuple[np.ndarray, int]:
    """Push camera centres out to `clearance` metres from the nearest measured surface point.
    nearest(points) -> (distances, nearest points). Returns the centres and how many moved."""
    centres, moved = np.array(centres, np.float64), np.zeros(len(centres), bool)
    for _ in range(rounds):
        distance, point = nearest(centres)
        close = (distance < clearance - 1e-6) & (distance > 1e-9)
        if not close.any():
            break
        away = centres[close] - point[close]
        centres[close] = point[close] + away / np.linalg.norm(away, axis=1, keepdims=True) * clearance
        moved |= close
    return centres, int(moved.sum())


def capture_hfov(intrinsics: np.ndarray, image_width: int) -> float:
    """Median horizontal field of view (degrees) of the capture's cameras."""
    return float(np.degrees(2 * np.arctan(image_width / 2 / np.median(np.asarray(intrinsics)[:, 0, 0]))))


def smooth_window(cameras: int) -> int:
    """Default cinematic smoothing (box width, applied twice) for a capture with this many fitted
    cameras: wide for long, dense scans, at least 21 for short 1 fps glasses runs."""
    return max(21, min(45, cameras // 12))


def flythrough(extrinsics: np.ndarray, count: int, window: int = 9, nearest=None, clearance: float = 0.0,
               follow_view: bool = False):
    """`count` OpenCV world-to-camera matrices along the moving average of the capture trajectory
    (free space: the phone was there), looking level along the smoothed direction of travel
    (the cameras' own smoothed view where the walker stood still), pushed `clearance` metres
    clear of measured surfaces when `nearest` is given (see clear_path). Returns (path, moved)."""
    rotation, translation = np.asarray(extrinsics, np.float64)[:, :3, :3], np.asarray(extrinsics, np.float64)[:, :3, 3]
    centres = -np.einsum("nji,nj->ni", rotation, translation)  # -R^T t
    window = max(1, min(window if window > 0 else smooth_window(len(rotation)), len(rotation)))
    kernel = np.convolve(np.ones(window), np.ones(window))  # box twice = triangle: no jerks where it starts/stops turning
    kernel /= kernel.sum()
    window = len(kernel)
    samples = np.linspace(0, len(rotation) - 1, count)

    def average(values):  # moving average along the capture
        padded = np.pad(values, ((window // 2, (window - 1) // 2), (0, 0)), mode="edge")
        return np.stack([np.convolve(padded[:, axis], kernel, mode="valid") for axis in range(3)], axis=1)

    def resample(values):  # to `count` frames
        return np.stack([np.interp(samples, np.arange(len(values)), values[:, axis]) for axis in range(3)], axis=1)

    # ARKit world is gravity-aligned with +Y up; dropping Y keeps the horizon level.
    level = np.array([1.0, 0.0, 1.0])
    raw_centres = centres
    centres = average(centres)
    travel = average(np.gradient(centres, axis=0) if len(centres) > 1 else np.zeros_like(centres)) * level
    look = average(rotation[:, 2]) * level  # rows of R are the camera axes in world: +Z looks forward
    still = np.linalg.norm(travel, axis=1) < 1e-3  # under 1 mm per fitted frame: standing, maybe turning
    travel[still] = look[still] / np.maximum(np.linalg.norm(look[still], axis=1, keepdims=True), 1e-9) * 1e-3
    z = resample(average(rotation[:, 2]) if follow_view else travel)  # follow_view: where the wearer looked
    z /= np.maximum(np.linalg.norm(z, axis=1, keepdims=True), 1e-12)
    y = np.tile([0.0, -1.0, 0.0], (count, 1))  # OpenCV +Y points down
    if follow_view:  # keep the pitch, drop the roll: down made perpendicular to each look direction
        y -= np.sum(y * z, axis=1, keepdims=True) * z
        flat = np.linalg.norm(y, axis=1) < 1e-3  # looking straight up or down: no horizon to keep
        y[flat] = np.cross(z[flat], [1.0, 0.0, 0.0])
        y /= np.maximum(np.linalg.norm(y, axis=1, keepdims=True), 1e-12)
    # The smoothed path may not leave the real one by more than PATH_MAX_OFFSET_M: the phone was
    # there, so that is free space; a long window otherwise cuts corners through walls.
    offset = centres - raw_centres
    length = np.linalg.norm(offset, axis=1, keepdims=True)
    centres = raw_centres + offset * np.minimum(1.0, PATH_MAX_OFFSET_M / np.maximum(length, 1e-9))
    centres, moved = clear_path(resample(centres), nearest, clearance) if nearest is not None else (resample(centres), 0)
    path = np.tile(np.eye(4), (count, 1, 1))
    path[:, :3, :3] = np.stack([np.cross(y, z), y, z], axis=1)
    path[:, :3, 3] = -np.einsum("nij,nj->ni", path[:, :3, :3], centres)
    return path.astype(np.float32), moved


def catmull_rom(points: np.ndarray, samples: int = 8) -> np.ndarray:
    """Centripetal Catmull-Rom curve through every one of `points` (n, d), `samples` per span: no loops
    or overshoot where the knots are unevenly spaced."""
    p = np.concatenate([2 * points[:1] - points[1:2], points, 2 * points[-1:] - points[-2:-1]])
    spans = []
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1:i + 3]
        t1 = np.linalg.norm(p1 - p0) ** 0.5 + 1e-6
        t2 = t1 + np.linalg.norm(p2 - p1) ** 0.5 + 1e-6
        t3 = t2 + np.linalg.norm(p3 - p2) ** 0.5 + 1e-6
        t = np.linspace(t1, t2, samples, endpoint=False)[:, None]
        a1 = (t1 - t) / t1 * p0 + t / t1 * p1
        a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
        a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
        b1 = (t2 - t) / t2 * a1 + t / t2 * a2
        b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3
        spans.append((t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2)
    return np.concatenate(spans + [points[-1:]])


def by_length(points: np.ndarray, step: float) -> np.ndarray:
    """The polyline `points` (n, d) resampled every `step` metres along its length (ends kept)."""
    s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))])
    grid = np.linspace(0.0, s[-1], max(2, int(round(s[-1] / step)) + 1))
    return np.stack([np.interp(grid, s, points[:, axis]) for axis in range(points.shape[1])], axis=1)


def gauss(values: np.ndarray, sigma: float) -> np.ndarray:
    """Gaussian smoothing along axis 0 (sigma in samples), ends held."""
    if sigma <= 0 or len(values) < 2:
        return np.asarray(values, np.float64)
    reach = int(3 * sigma) + 1
    kernel = np.exp(-0.5 * (np.arange(-reach, reach + 1) / sigma) ** 2)
    kernel /= kernel.sum()
    flat = np.asarray(values, np.float64).reshape(len(values), -1)
    padded = np.pad(flat, ((reach, reach), (0, 0)), mode="edge")
    return np.stack([np.convolve(padded[:, axis], kernel, mode="valid") for axis in range(flat.shape[1])],
                    axis=1).reshape(np.shape(values))


def rate_limit(angle: np.ndarray, step: float) -> np.ndarray:
    """`angle` (radians, unwrapped) changing at most `step` per sample: the mean of a forward and a backward
    limited pass, so a turn is neither late nor early (each pass obeys the limit, so their mean does)."""
    forward, backward = np.array(angle, np.float64), np.array(angle, np.float64)
    for i in range(1, len(angle)):
        forward[i] = forward[i - 1] + np.clip(angle[i] - forward[i - 1], -step, step)
        j = len(angle) - 1 - i
        backward[j] = backward[j + 1] + np.clip(angle[j] - backward[j + 1], -step, step)
    return (forward + backward) / 2


def nearest_on(points: np.ndarray, track: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """For each of `points` (m, 2): the index of the nearest `track` point (k, 2) and its distance."""
    index = np.empty(len(points), int)
    for start in range(0, len(points), 256):  # ponytail: brute force in blocks; a KD-tree if walks reach km
        index[start:start + 256] = ((points[start:start + 256, None] - track[None]) ** 2).sum(-1).argmin(1)
    return index, np.linalg.norm(points - track[index], axis=1)


def walk_path(extrinsics: np.ndarray, nearest=None, clearance: float = 0.0, speed: float = 0.0, fps: int = 30):
    """A synthetic, Street-View-like walk along the capture (cinematic_mode "walk"), in the cameras' world
    (gravity-level, +Y up, metres): a centripetal Catmull-Rom curve through the camera centres taken every
    WALK_SPACING_M, kept within WALK_MAX_OFFSET_M of the real walk (the phone went there: free space; the
    curve never cuts through a wall at a corner) and `clearance` from measured surfaces (`nearest`, see
    clear_path), at the walker's eye height (camera height smoothed over metres: constant on a flat floor).
    Walked at `speed` (0: WALK_SPEED_M_S; scaled so the video lasts WALK_MIN_S-WALK_MAX_S), from rest to
    rest at WALK_ACCEL_M_S2, slowing only where the view must turn faster than WALK_MAX_YAW_DEG_S. Looks
    along the path WALK_LOOKAHEAD_M ahead, level (WALK_PITCH_DEG), no roll, yaw rate limited.
    Returns None for a walk under 2 m (stood still: use follow mode), else {"position" (n, 3), "yaw" (n,)
    (radians, unwrapped; forward = (cos, 0, sin)), "pitch" (radians), "assist_yaw" (n,) (where the capture
    camera nearest each frame looked, smoothed), "fps", "zoom" (n,) ones, "stats"}."""
    rotation = np.asarray(extrinsics, np.float64)[:, :3, :3]
    centres = -np.einsum("nji,nj->ni", rotation, np.asarray(extrinsics, np.float64)[:, :3, 3])
    flat = centres[:, [0, 2]]
    # The real walk as a 5 cm polyline with each point's (fractional) capture index.
    steps = np.maximum(1, np.ceil(np.linalg.norm(np.diff(flat, axis=0), axis=1) / 0.05)).astype(int)
    frac = np.concatenate([i + np.arange(k) / k for i, k in enumerate(steps)] + [[len(flat) - 1.0]])
    track = np.stack([np.interp(frac, np.arange(len(flat)), flat[:, axis]) for axis in range(2)], axis=1)
    knots = [flat[0]]
    for point in flat[1:]:  # distance-gated: standing still and fidgeting add no knots
        if np.linalg.norm(point - knots[-1]) >= WALK_SPACING_M:
            knots.append(point)
    if np.linalg.norm(flat[-1] - knots[-1]) > WALK_SPACING_M / 2:
        knots.append(flat[-1])
    if len(knots) < 3:
        return None
    step = 0.05
    q, moved = by_length(catmull_rom(np.array(knots)), step), 0

    def onto(q, reach=WALK_MAX_OFFSET_M):  # onto the real walk: nearest point, clamp, eye height there
        index, distance = nearest_on(q, track)
        q = track[index] + (q - track[index]) * np.minimum(1.0, reach / np.maximum(distance, 1e-9))[:, None]
        return q, index, gauss(np.interp(frac[index], np.arange(len(centres)), centres[:, 1]), 2.0 / step)

    for _ in range(3):
        q, index, eye = onto(q, 0.8 * WALK_MAX_OFFSET_M)
        if nearest is not None and clearance > 0:
            pushed, moved = clear_path(np.column_stack([q[:, 0], eye, q[:, 1]]), nearest, clearance)
            q = pushed[:, [0, 2]]
        q = by_length(gauss(q, 0.25 / step), step)
    # Clamped to 80% of the limit above, so the smoothing's corners rarely touch the limit here: a clamp
    # leaves a kink (a jolt in the video) where the nearest point of the real walk jumps.
    q, index, eye = onto(q)  # the offset limit is a guarantee, clearance best effort
    s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    if s[-1] < 2.0:
        return None
    tangent = np.gradient(q, axis=0)
    angle = np.unwrap(np.arctan2(tangent[:, 1], tangent[:, 0]))
    # Aim along the path ahead: the mean direction over the next WALK_LOOKAHEAD_M (about the bearing of the
    # point that far ahead; an angle mean, so a U-turn turns smoothly instead of flipping), corners rounded.
    ahead = max(1, int(round(WALK_LOOKAHEAD_M / step)))
    padded = np.concatenate([angle, np.full(ahead, angle[-1])])
    window = np.cumsum(np.concatenate([[0.0], padded]))
    heading = gauss((window[ahead + 1:] - window[:-ahead - 1])[:len(angle)] / (ahead + 1), 0.3 / step)
    # Speed: cruise, slower only where the heading would turn faster than the limit (with 15% headroom) or
    # the path bends tighter than 1 m/s^2 sideways allows (a U-turn becomes a slow pivot, not a bounce),
    # from rest to rest at a walker's acceleration.
    ds = np.maximum(np.diff(s), 1e-9)
    turn = np.abs(np.gradient(heading, s))
    bend = np.abs(np.gradient(angle, s))  # the path's own curvature (1/m)
    limit = np.minimum(0.85 * math.radians(WALK_MAX_YAW_DEG_S) / np.maximum(turn, 1e-9), np.sqrt(1.0 / np.maximum(bend, 1e-9)))

    def timing(cruise):
        v = np.minimum(cruise, np.maximum(limit, 0.02))
        v[0] = v[-1] = 0.0
        for i in range(1, len(v)):
            v[i] = min(v[i], math.sqrt(v[i - 1] ** 2 + 2 * WALK_ACCEL_M_S2 * ds[i - 1]))
        for i in range(len(v) - 2, -1, -1):
            v[i] = min(v[i], math.sqrt(v[i + 1] ** 2 + 2 * WALK_ACCEL_M_S2 * ds[i]))
        return v, np.concatenate([[0.0], np.cumsum(2 * ds / np.maximum(v[:-1] + v[1:], 1e-9))])

    cruise = speed or WALK_SPEED_M_S
    for _ in range(6):  # the video lasts WALK_MIN_S..WALK_MAX_S: walk faster (or slower) to fit
        v, t = timing(cruise)
        if WALK_MIN_S - 0.5 <= t[-1] <= WALK_MAX_S + 0.5:
            break
        cruise *= t[-1] / (WALK_MAX_S if t[-1] > WALK_MAX_S else WALK_MIN_S)
    frames = np.linspace(0.0, t[-1], int(round(t[-1] * fps)) + 1)
    span = np.clip(np.searchsorted(t, frames, side="right") - 1, 0, len(ds) - 1)  # constant acceleration within each 5 cm
    tau, accel = frames - t[span], (v[span + 1] ** 2 - v[span] ** 2) / (2 * ds[span])
    at = np.minimum(s[span] + v[span] * tau + accel * tau ** 2 / 2, s[span + 1])
    position = np.column_stack([np.interp(at, s, q[:, 0]), np.interp(at, s, eye), np.interp(at, s, q[:, 1])])
    limit_step = math.radians(WALK_MAX_YAW_DEG_S) / fps
    yaw = gauss(rate_limit(np.interp(at, s, heading), limit_step), 0.25 * fps)  # a mean of limited steps: still limited
    look = rotation[:, 2] * [1.0, 0.0, 1.0]  # where each capture camera looked, level, smoothed over a few cameras
    look = gauss(look / np.maximum(np.linalg.norm(look, axis=1, keepdims=True), 1e-9), 3.0)
    seen = np.interp(at, s, np.arange(len(s)))  # each frame's place on the curve -> the capture camera nearest it
    camera = np.rint(frac[index[np.rint(seen).astype(int)]]).astype(int)
    assist_yaw = np.arctan2(look[camera, 2], look[camera, 0])
    rate = np.degrees(np.abs(np.diff(yaw))) * fps
    pace = np.linalg.norm(np.diff(position[:, [0, 2]], axis=0), axis=1) * fps
    stats = {"mode": "walk", "path_length_m": round(float(s[-1]), 2), "speed_m_s": round(float(cruise), 3),
             "duration_s": round(float(t[-1]), 2), "frames_planned": len(frames),
             "yaw_rate_max_deg_s": round(float(rate.max()), 2), "yaw_rate_p95_deg_s": round(float(np.percentile(rate, 95)), 2),
             "speed_p10_p50": np.percentile(pace, [10, 50]).round(3).tolist(),
             "eye_height_m": round(float(np.median(eye)), 3), "max_offset_m": round(float(np.linalg.norm(q - track[index], axis=1).max()), 3),
             "pitch_deg": WALK_PITCH_DEG, "lookahead_m": WALK_LOOKAHEAD_M, "nudged": int(moved)}
    return {"position": position, "yaw": yaw, "pitch": math.radians(WALK_PITCH_DEG), "assist_yaw": assist_yaw,
            "fps": fps, "zoom": np.ones(len(frames)), "stats": stats}


def look_matrices(position: np.ndarray, yaw: np.ndarray, pitch: float) -> np.ndarray:
    """OpenCV world-to-camera matrices (n, 4, 4) at `position` (+Y up world) looking along `yaw` (forward
    (cos, 0, sin)), pitched `pitch` radians (negative: down), no roll."""
    z = np.column_stack([math.cos(pitch) * np.cos(yaw), np.full(len(yaw), math.sin(pitch)), math.cos(pitch) * np.sin(yaw)])
    y = np.array([0.0, -1.0, 0.0]) + z[:, 1:2] * z  # world down, made perpendicular to the view
    y /= np.linalg.norm(y, axis=1, keepdims=True)
    matrices = np.tile(np.eye(4), (len(yaw), 1, 1))
    matrices[:, :3, :3] = np.stack([np.cross(y, z), y, z], axis=1)
    matrices[:, :3, 3] = -np.einsum("nij,nj->ni", matrices[:, :3, :3], position)
    return matrices


def spread(need: np.ndarray, width: int) -> np.ndarray:
    """0..1 per frame -> a weight that holds the need `width` frames either side, then eases in and out."""
    padded = np.pad(need, width, mode="edge")
    held = np.lib.stride_tricks.sliding_window_view(padded, 2 * width + 1).max(axis=1)
    return np.convolve(np.pad(held, width, mode="edge"), np.ones(2 * width + 1) / (2 * width + 1), mode="valid")


def steer_walk(walk: dict, coverage, target: float, max_zoom: float, to_render=None, stride: int = 5) -> dict:
    """Where too little of a walk frame is fitted splat (quarter-res `coverage(viewmats, zoom)` -> opaque
    share per frame, under `target`): first turn the view toward where the capture camera looked there
    (assist_yaw; only if that sees more), then narrow the field of view (zoom, up to `max_zoom`). Both ease
    in and out over ~1.5 s and the yaw stays rate limited. Updates walk["yaw"] / walk["zoom"]; returns stats.
    to_render: V_render = V_plan @ to_render (the DA3 path renders in the unlevelled fit frame)."""
    count, fps = len(walk["yaw"]), walk["fps"]
    picked = np.unique(np.concatenate([np.arange(0, count, stride), [count - 1]]))
    fix = np.eye(4) if to_render is None else np.asarray(to_render, np.float64)

    def score(yaw, zoom):  # coverage every `stride` frames, interpolated between
        mats = look_matrices(walk["position"][picked], yaw[picked], walk["pitch"]) @ fix
        return np.interp(np.arange(count), picked, np.asarray(coverage(mats.astype(np.float32), zoom[picked]), np.float64))

    ones, width = np.ones(count), int(1.5 * fps)
    before = score(walk["yaw"], ones)
    turn = np.angle(np.exp(1j * (walk["assist_yaw"] - walk["yaw"])))
    assist = score(walk["yaw"] + turn, ones)
    pull = spread(np.clip((target - before) / 0.1, 0, 1) * (assist > before + 0.02), width)
    yaw = walk["yaw"] + pull * turn
    if pull.any():
        yaw = gauss(rate_limit(yaw, math.radians(WALK_MAX_YAW_DEG_S) / fps), 0.25 * fps)
    turned = score(yaw, ones) if pull.any() else before
    zoom = 1 + (max(max_zoom, 1.0) - 1) * spread(np.clip((target - turned) / 0.1, 0, 1), width)
    after = score(yaw, zoom) if (zoom > 1).any() else turned
    walk["yaw"], walk["zoom"] = yaw, zoom
    rate = np.degrees(np.abs(np.diff(yaw))) * fps
    walk["stats"].update(yaw_rate_max_deg_s=round(float(rate.max()), 2), yaw_rate_p95_deg_s=round(float(np.percentile(rate, 95)), 2))
    return {"target": target, "pulled_frames": int((pull > 0.05).sum()), "zoomed_frames": int((zoom > 1.01).sum()),
            "max_zoom": round(float(zoom.max()), 3), "coverage_p10_before": round(float(np.percentile(before, 10)), 3),
            "coverage_p10_after": round(float(np.percentile(after, 10)), 3)}


def walk_json(walk: dict, hfov_deg: float, aspect: float, rate: int = 10) -> dict:
    """walk_path.json (schema augur.walk_path.v1, documented in the module docstring)."""
    count, fps = len(walk["yaw"]), walk["fps"]
    keep = np.unique(np.concatenate([np.arange(0, count, max(1, fps // rate)), [count - 1]]))
    rotation = look_matrices(walk["position"][keep], walk["yaw"][keep], walk["pitch"])[:, :3, :3]
    quaternions = []
    for r in rotation:  # camera-to-world with three.js axes (x right, y up, looking down -z)
        w, x, y, z = matrix_quaternion(np.stack([r[0], -r[1], -r[2]], axis=1))
        quaternions.append([round(float(x), 5), round(float(y), 5), round(float(z), 5), round(float(w), 5)])
    tan = math.tan(math.radians(hfov_deg) / 2)
    return {"schema": "augur.walk_path.v1", "frame": "reconstruction.json world (scene.splat): metres, +Y up",
            "camera": "three.js: looks down -Z, +Y up; quaternion [x, y, z, w] camera-to-world",
            "fps": fps / max(1, fps // rate), "video_fps": fps, "aspect": round(aspect, 4), "hfov_deg": round(hfov_deg, 2),
            **{key: walk["stats"][key] for key in ("path_length_m", "speed_m_s", "duration_s", "eye_height_m")},
            "t": np.round(keep / fps, 3).tolist(), "position": np.round(walk["position"][keep], 4).tolist(),
            "quaternion": quaternions,
            "hfov": np.round(np.degrees(2 * np.arctan(tan / walk["zoom"][keep])), 2).tolist()}


def walk_video(splat_path: Path, destination: Path, extrinsics, nearest, cine: dict, width: int, height: int,
               antialiased: bool, min_hfov: float, to_render=None) -> dict | None:
    """cinematic_mode "walk": plan walk_path in the cameras' (level) world, steer it by quarter-res coverage
    (steer_walk: toward the capture's view, then a narrower view down to `min_hfov`), render it (render_video,
    same supersample / floater clean) and write walk_path.json next to the video. to_render: the splat's frame
    (V_render = V_plan @ to_render). None when there is no walk to take (stood still)."""
    walk = walk_path(extrinsics, nearest=nearest, clearance=FLYTHROUGH_CLEARANCE_M, speed=cine["speed"])
    if walk is None:
        return None
    hfov = cine["hfov"]
    focal = (width / 2) / math.tan(math.radians(hfov) / 2)
    fix = np.eye(4) if to_render is None else np.asarray(to_render, np.float64)
    max_zoom = math.tan(math.radians(hfov) / 2) / math.tan(math.radians(min(min_hfov, hfov)) / 2)
    steered = {}

    def steer(coverage):  # render_video's quarter-res coverage -> the walk's final views and zoom
        steered.update(steer_walk(walk, coverage, WALK_MIN_COVERAGE, max_zoom, fix))
        return (look_matrices(walk["position"], walk["yaw"], walk["pitch"]) @ fix).astype(np.float32), walk["zoom"]

    try:
        flight = render_video(splat_path, destination, (look_matrices(walk["position"], walk["yaw"], walk["pitch"]) @ fix).astype(np.float32),
                              [[focal, 0.0, (width - 1) / 2], [0.0, focal, (height - 1) / 2], [0.0, 0.0, 1.0]],
                              width, height, antialiased=antialiased, min_coverage=FLYTHROUGH_MIN_COVERAGE,
                              near_m=FLYTHROUGH_CLEARANCE_M, supersample=cine["supersample"], clean=cine["clean"], steer=steer)
    finally:  # the viewer can replay the walk even when the render failed
        (destination.parent / "walk_path.json").write_text(json.dumps(walk_json(walk, hfov, width / height), separators=(",", ":")))
    flight.update(walk["stats"], hfov_deg=round(hfov, 1), clearance_m=FLYTHROUGH_CLEARANCE_M, steer=steered or None,
                  walk_path="walk_path.json")
    return flight


def fit_budget(request: dict, low_vram: bool, vram_gb: float) -> tuple[int, int | None]:
    """Fit resolution and Gaussian budget (None = unlimited) for this card: hardware.gaussian_cap, from a
    measured bytes_per_gaussian (request / SPATIAL_BYTES_PER_GAUSSIAN) when one is given."""
    max_side = int(request.get("gaussian_render_max_side", 384))
    if not low_vram:  # a requested gaussian_budget still caps a big card's fit (unlimited without one)
        cap = int(request["gaussian_budget"]) if request.get("gaussian_budget") else None
        hardware_used.update(fit_max_side=max_side, gaussian_cap=cap)
        return max_side, cap
    # Fit-time calibration knobs: densification stops at the Gaussian budget
    # (~0.7 KB of VRAM each while fitting); the fit resolution can be capped too.
    max_side = min(max_side, int(os.environ.get("SPATIAL_REFINE_MAX_SIDE") or max_side))
    # Per-job "gaussian_budget" overrides the card estimate (an out-of-memory fit fails that job only).
    cap = int(request.get("gaussian_budget") or os.environ.get("SPATIAL_REFINE_MAX_GAUSSIANS") or hardware.gaussian_cap(
        vram_gb, option(request, "bytes_per_gaussian", "SPATIAL_BYTES_PER_GAUSSIAN", 0.0)))
    hardware_used.update(fit_max_side=max_side, gaussian_cap=cap)
    return max_side, cap


def capture_options(request: dict) -> dict:
    """LiDAR-path input options, all off until A/B-measured.
    rolling_shutter_s: sensor readout time (s, first to last sensor row; not recorded by the app, ~0.015
    assumed for ARKit's 60 Hz formats; negative = rows read the other way); the fit renders each frame
    at its mid-exposure pose and warps it by the row's motion (0 = global shutter, the old fit).
    person_boxes: bystander person boxes (NPU detector, confidence >= person_box_min_conf) join
    the person masks, where the segmenter returned nothing. seed_people: LiDAR seeds on a person
    (segmented, or boxed and seen through by other views' LiDAR) leave the seed cloud.
    da3_far: DA3 depth on da3_far_views frames, scale-fitted to each frame's LiDAR in 0.5-5 m, seeds
    and supervises (x da3_far_weight of the LiDAR depth weight) only where LiDAR has no pixel."""
    return {"rolling_shutter_s": option(request, "rolling_shutter_s", "SPATIAL_ROLLING_SHUTTER_S", 0.0),
            "person_boxes": option(request, "person_boxes", "SPATIAL_PERSON_BOXES", True),  # default on 2026-11-09: no PSNR cost, removes ghosts
            "person_box_min_conf": option(request, "person_box_min_conf", "SPATIAL_PERSON_BOX_MIN_CONF", 0.4),
            "seed_people": option(request, "seed_people", "SPATIAL_SEED_PEOPLE", True),
            "da3_far": option(request, "da3_far", "SPATIAL_DA3_FAR", True),  # default since 2026-11-09 (max quality)
            "da3_far_views": option(request, "da3_far_views", "SPATIAL_DA3_FAR_VIEWS", 48),
            "da3_far_res": option(request, "da3_far_res", "SPATIAL_DA3_FAR_RES", 504) // 14 * 14,
            "da3_far_weight": option(request, "da3_far_weight", "SPATIAL_DA3_FAR_WEIGHT", 0.3),
            "da3_far_max_m": option(request, "da3_far_max_m", "SPATIAL_DA3_FAR_MAX_M", 25.0),
            "da3_far_seeds": option(request, "da3_far_seeds", "SPATIAL_DA3_FAR_SEEDS", 300_000),
            "da3_far_agree": option(request, "da3_far_agree", "SPATIAL_DA3_FAR_AGREE", True)}


def rotation_vector(rotation: np.ndarray) -> np.ndarray:
    """[..., 3, 3] rotation -> [..., 3] axis * angle (radians); accurate away from 180 degrees."""
    rotation = np.asarray(rotation, np.float64)
    skew = np.stack([rotation[..., 2, 1] - rotation[..., 1, 2], rotation[..., 0, 2] - rotation[..., 2, 0],
                     rotation[..., 1, 0] - rotation[..., 0, 1]], axis=-1) / 2
    sine = np.linalg.norm(skew, axis=-1, keepdims=True)
    angle = np.arctan2(sine, (np.trace(rotation, axis1=-2, axis2=-1)[..., None] - 1) / 2)
    return skew * np.where(sine > 1e-12, angle / np.maximum(sine, 1e-12), 1.0)


def pose_rates(before, after, dt) -> np.ndarray:
    """Camera-frame twist rates [N, 6] (rad/s about OpenCV x, y, z; m/s) taking world-to-camera
    `before` to `after` in dt seconds: after ~ se3_exp(rate * dt) @ before (gaussian_refiner's nudge
    convention). First order in the translation (V ~ I), which is exact to 0.1% under 3 deg."""
    before, after = np.asarray(before, np.float64), np.asarray(after, np.float64)
    full = lambda m: np.concatenate([m[..., :3, :4], np.broadcast_to([0, 0, 0, 1.0], (*m.shape[:-2], 1, 4))], axis=-2)
    step = full(after) @ np.linalg.inv(full(before))
    rates = np.concatenate([rotation_vector(step[..., :3, :3]), step[..., :3, 3]], axis=-1)
    return rates / np.asarray(dt, np.float64).reshape(-1, 1)


def view_pose_rates(request: dict, views: list[int], max_gap: float = 0.6) -> tuple[np.ndarray, str]:
    """Per view (indices into the request's views): its camera's twist rate (pose_rates). From the
    ARKit poses either side of the frame (request "view_pose_neighbours", ~33 ms apart at 60 Hz)
    when the importer sent them, else from the neighbouring picked frames' cameras and
    view_timestamps (central difference, only when both are within max_gap s). Zero where neither
    exists or the rate is a tracking snap (over 6 rad/s or 3 m/s)."""
    rates = np.zeros((len(views), 6))
    neighbours = request.get("view_pose_neighbours")
    if neighbours:
        source = "arkit_neighbours"
        for n, view in enumerate(views):
            entry = neighbours[view] if view < len(neighbours) else None
            if entry and entry[2] > 0:
                rates[n] = pose_rates(np.asarray(entry[0])[None], np.asarray(entry[1])[None], entry[2])[0]
    else:
        source = "picked_frames"
        times, extrinsics = request.get("view_timestamps"), np.asarray(request["extrinsics"], np.float64)[:, :3, :4]
        for n, view in enumerate(views):
            if times is None or not 0 < view < len(times) - 1:
                continue
            dt = times[view + 1] - times[view - 1]
            if 0 < dt <= 2 * max_gap and max(times[view + 1] - times[view], times[view] - times[view - 1]) <= max_gap:
                rates[n] = pose_rates(extrinsics[view - 1][None], extrinsics[view + 1][None], dt)[0]
    snap = (np.linalg.norm(rates[:, :3], axis=1) > 6) | (np.linalg.norm(rates[:, 3:], axis=1) > 3)
    rates[snap] = 0
    return rates, source


def person_boxes(request: dict, root: Path, masks: list, min_conf: float) -> tuple[list, int]:
    """`masks` with every NPU person box (confidence >= min_conf) filled in, wherever the segmenter
    missed a bystander (on 22287c60 it returned nothing on 10 of the 16 frames the detector saw a
    person in). Boxes come from the capture's detections.json, matched to a view by its mask's
    file name. Returns the masks and how many boxes were added."""
    url = ((request.get("capture_report") or {}).get("npu") or {}).get("detections_url")
    if not url:
        return masks, 0
    path = root / "detections.json"
    parsed = urlparse(url)  # download() is for images; this is JSON
    if parsed.scheme == "gs":
        client.bucket(parsed.netloc).blob(parsed.path.lstrip("/")).download_to_filename(path)
    else:
        with urllib.request.urlopen(url, timeout=120) as response:
            path.write_bytes(response.read(50_000_000))
    frames = {frame["frame"]: frame for frame in json.loads(path.read_text()).get("frames", [])}
    out, added = list(masks), 0
    for index, mask_url in enumerate((request.get("mask_urls") or [])[:len(out)]):
        frame = frames.get(Path(urlparse(mask_url).path).name.removesuffix(".mask.png")) if mask_url else None
        width, height = (frame or {}).get("frameWidth"), (frame or {}).get("frameHeight")
        boxes = [[b["x"] / width, b["y"] / height, b["width"] / width, b["height"] / height]
                 for b in (frame or {}).get("detections") or []
                 if b.get("className") == "person" and b.get("confidence", 0) >= min_conf] if width and height else []
        if boxes:
            base = out[index] if out[index] is not None else np.zeros((round(height), round(width)), bool)
            out[index], added = add_boxes(base, boxes), added + len(boxes)
    return out, added


def seed_people(points, depths, extrinsics, depth_intrinsics, segmented, boxed) -> tuple[np.ndarray, dict]:
    """Seed points that are people: the visible LiDAR surface at a segmented person pixel of some
    fitted view, or at a boxed one (person box, widened mask) that other views' LiDAR saw through
    (lidar_fog: a bystander who moved on). A wall behind a box is never seen through, so it stays.
    Masks are resized to each view's depth map. Returns the drop mask and a report."""
    views = [i for i, (d, k) in enumerate(zip(depths, depth_intrinsics)) if d is not None and k is not None]
    sized = lambda masks: [None if masks[i] is None else resize_mask(masks[i], depths[i].shape) for i in views]
    args = ([depths[i] for i in views], [extrinsics[i] for i in views], [depth_intrinsics[i] for i in views])
    on_person = on_masked_surface(points, *args, sized(segmented))
    candidates = np.flatnonzero(on_masked_surface(points, *args, sized(boxed)) & ~on_person)
    seen_through = np.zeros(len(points), bool)
    if len(candidates):
        seen_through[candidates] = lidar_fog(np.asarray(points)[candidates], *args, min_views=2)[0]
    drop = on_person | seen_through
    return drop, {"segmented": int(on_person.sum()), "boxed_seen_through": int(seen_through.sum()),
                  "boxed_candidates": int(len(candidates)), "of": int(len(points))}


def resample_depth(depth: np.ndarray, k_from, k_to, shape) -> np.ndarray:
    """Nearest-neighbour `depth` (pinhole K k_from, pixel centres at integers) on the pixel grid of
    the same camera with K k_to and `shape` (height, width); 0 where it falls outside."""
    k_from, k_to = np.asarray(k_from, np.float64), np.asarray(k_to, np.float64)
    v, u = np.mgrid[:shape[0], :shape[1]].astype(np.float64)
    us = np.round((u - k_to[0, 2]) / k_to[0, 0] * k_from[0, 0] + k_from[0, 2]).astype(int)
    vs = np.round((v - k_to[1, 2]) / k_to[1, 1] * k_from[1, 1] + k_from[1, 2]).astype(int)
    inside = (us >= 0) & (us < depth.shape[1]) & (vs >= 0) & (vs < depth.shape[0])
    out = np.zeros(shape, np.float32)
    out[inside] = depth[vs[inside], us[inside]]
    return out


def lidar_scale(da3: np.ndarray, lidar: np.ndarray, near: float = 0.5, far: float = LIDAR_MAX_M,
                min_pixels: int = 200) -> tuple[float | None, float | None, int]:
    """Robust scale s with s * da3 ~ lidar on pixels where LiDAR measured near..far m: the median
    log ratio, then again over the pixels within 0.1 of it (drops DA3's edge bleed and LiDAR
    outliers). Returns (s, spread: median |log residual| of the kept pixels, pixels used); s None
    when fewer than min_pixels pairs exist."""
    both = (lidar >= near) & (lidar <= far) & np.isfinite(da3) & (da3 > 0)
    if both.sum() < min_pixels:
        return None, None, int(both.sum())
    ratio = np.log(lidar[both]) - np.log(da3[both])
    centre = np.median(ratio)
    inlier = np.abs(ratio - centre) <= 0.1
    if inlier.sum() >= min_pixels:
        centre = np.median(ratio[inlier])
    return float(np.exp(centre)), float(np.median(np.abs(ratio[inlier] - centre))), int(inlier.sum())


def far_region(scaled: np.ndarray, lidar: np.ndarray, person, max_m: float) -> np.ndarray:
    """Pixels where DA3 (scaled) may stand in for LiDAR: no LiDAR within 2 pixels, 0.5..max_m m,
    not a DA3 depth edge (3x3 spread over LIDAR_EDGE_FRAC of the depth) and not a person."""
    windows = np.lib.stride_tricks.sliding_window_view(np.pad(scaled, 1, mode="edge"), (3, 3))
    spread = windows.max(axis=(2, 3)) - windows.min(axis=(2, 3))
    keep = (nearest_depth(lidar, 2) == 0) & (scaled >= 0.5) & (scaled <= max_m) & (spread <= LIDAR_EDGE_FRAC * scaled)
    return keep & ~person if person is not None else keep


DA3_MODEL = "depth-anything/DA3NESTED-GIANT-LARGE"  # CC BY-NC 4.0: non-commercial weights


def da3_model(request: dict) -> str:
    """DA3 checkpoint: request "da3_model", else SPATIAL_DA3_MODEL, else DA3_MODEL. Only the nested
    Giant+metric model has the da3 / da3_metric branches the small-card slimming edits."""
    return str(request.get("da3_model") or os.environ.get("SPATIAL_DA3_MODEL") or DA3_MODEL)


def load_da3(device: str, low_vram: bool, model_id: str = DA3_MODEL):
    """DA3 (model_id, default DA3NESTED-GIANT-LARGE) on `device`, slimmed for small cards (see the photo path)."""
    model = DepthAnything3.from_pretrained(model_id)
    if low_vram and hasattr(model.model, "da3_metric"):
        half = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
        for branch in (model.model.da3, model.model.da3_metric):
            for module in branch.backbone.modules():
                if isinstance(module, (torch.nn.Linear, torch.nn.Conv2d)):
                    module.to(half)
        for head in (model.model.da3.head, model.model.da3.gs_head, model.model.da3_metric.head):
            head.forward = functools.partial(head.forward, chunk_size=1)
    return model.to(device=torch.device(device)).eval()


def homogeneous(extrinsics: np.ndarray) -> np.ndarray:
    """(N, 3, 4) or (N, 4, 4) world-to-camera matrices as (N, 4, 4): DA3's inference wants 4x4."""
    if extrinsics.shape[-2] == 4:
        return extrinsics
    out = np.tile(np.eye(4, dtype=extrinsics.dtype), (len(extrinsics), 1, 1))
    out[:, :3, :4] = extrinsics
    return out


def da3_far_depth(views: list[str], train: list[int], images: list, extrinsics, intrinsics, depths: list,
                  depth_intrinsics: list, people: list, device: str, low_vram: bool, vram_gb: float,
                  options: dict) -> tuple[list, np.ndarray, np.ndarray, dict]:
    """DA3 depth beyond LiDAR (capture_options da3_far). On da3_far_views evenly spaced fitted
    frames, in chunks the card takes (da3_budget, at most 8), DA3 predicts depth in the ARKit cameras;
    each map is scale-fitted to that frame's own LiDAR (lidar_scale) and kept only in far_region.
    Its own GPU phase: the model is deleted and the cache emptied before the fit starts.
    Returns (per fitted view: far depth on a quarter-size grid of the image, 0 elsewhere, or None;
    seed points; seed colours; report). Arguments are per fitted view (train order)."""
    started = time.monotonic()
    height, width = images[0].shape[:2]
    grid = (max(1, height // 4), max(1, width // 4))
    k_grid = lambda k: np.array([[k[0][0] * grid[1] / width, 0, (k[0][2] + 0.5) * grid[1] / width - 0.5],
                                 [0, k[1][1] * grid[0] / height, (k[1][2] + 0.5) * grid[0] / height - 0.5], [0, 0, 1.0]])
    chosen = sorted({int(i) for i in np.linspace(0, len(train) - 1, min(len(train), options["da3_far_views"])).round()})
    process_res, chunk = da3_budget(len(chosen), min(height, width) / max(height, width), low_vram, vram_gb,
                                    options["da3_far_res"])
    chunk = max(1, min(8, chunk))
    model = load_da3(device, low_vram, options.get("da3_model") or DA3_MODEL)
    loaded = time.monotonic()
    far, report_views, seeds, colors, peak = [None] * len(train), [], [], [], None
    checks = []  # per accepted view: (view, seed pixel indices, LiDAR-else-far depth map, its K, report row)
    try:
        for batch in np.array_split(chosen, math.ceil(len(chosen) / chunk)):  # even chunks: DA3 aligns each to its cameras
            batch = [int(n) for n in batch]
            with torch.no_grad():
                prediction = model.inference([views[train[n]] for n in batch], extrinsics=homogeneous(np.asarray(extrinsics)[batch]),
                                             intrinsics=np.asarray(intrinsics)[batch], align_to_input_ext_scale=True,
                                             infer_gs=False, process_res=process_res, export_dir=None)
            k_da3 = np.asarray(prediction.intrinsics, np.float64).copy()
            k_da3[:, :2, 2] -= 0.5  # DA3 puts pixel centres at +0.5; this file's geometry at integers
            for slot, n in enumerate(batch):
                k = k_grid(intrinsics[n])
                da3 = resample_depth(np.asarray(prediction.depth[slot], np.float32), k_da3[slot], k, grid)
                lidar = (resample_depth(depths[n], depth_intrinsics[n], k, grid)
                         if depths[n] is not None and depth_intrinsics[n] is not None else np.zeros(grid, np.float32))
                scale, spread, used = lidar_scale(da3, lidar)
                row = {"view": train[n], "scale": None if scale is None else round(scale, 4),
                       "log_spread": None if spread is None else round(spread, 4), "lidar_pixels": used}
                if scale is not None and spread <= 0.1:
                    person = None if people[n] is None else resize_mask(people[n], grid)
                    keep = far_region(da3 * scale, lidar, person, options["da3_far_max_m"])
                    far[n] = np.where(keep, da3 * scale, 0).astype(np.float32)
                    row["far_fraction"] = round(float(keep.mean()), 4)
                    world, usable = lidar_points(far[n], extrinsics[n], k)
                    rgb = images[n][((usable // grid[1] + 0.5) * height / grid[0]).astype(int).clip(0, height - 1),
                                    ((usable % grid[1] + 0.5) * width / grid[1]).astype(int).clip(0, width - 1)]
                    seeds.append(world)
                    colors.append(rgb)
                    checks.append((n, usable, np.where(lidar > 0, lidar, far[n]), k, row))
                report_views.append(row)
            del prediction
    finally:
        del model
        if torch.cuda.is_available():
            torch.cuda.synchronize()
            peak = round(torch.cuda.max_memory_allocated() / 2**20)
            torch.cuda.empty_cache()  # the fit gets the whole card back
            torch.cuda.reset_peak_memory_stats()  # a later peak reading is the fit's own
    if options.get("da3_far_agree", True) and len(checks) > 1:  # monocular far depth other views saw through
        wrong = far_contradicted(seeds, [c[2] for c in checks], [extrinsics[c[0]] for c in checks], [c[3] for c in checks])
        for slot, ((n, usable, _, _, row), bad) in enumerate(zip(checks, wrong)):
            far[n].flat[usable[bad]] = 0
            seeds[slot], colors[slot] = seeds[slot][~bad], colors[slot][~bad]
            row["contradicted_fraction"] = round(float(bad.mean()), 4) if len(bad) else 0.0
    del checks
    points = np.concatenate(seeds) if seeds else np.zeros((0, 3), np.float32)
    rgb = np.concatenate(colors) if colors else np.zeros((0, 3), np.uint8)
    if len(points):
        points, rgb = voxel_downsample(points, rgb, 0.05, int(options["da3_far_seeds"]))
    scales = [row["scale"] for row in report_views if row["scale"] is not None]
    return far, points, rgb, {
        "options": {k: v for k, v in options.items() if k.startswith("da3_far")}, "process_res": process_res,
        "model": options.get("da3_model") or DA3_MODEL,
        "license": hardware.DA3_LICENSES.get(options.get("da3_model") or DA3_MODEL, "CC BY-NC 4.0"),
        "chunk": chunk, "views": len(chosen), "views_used": sum(map(lambda f: f is not None, far)),
        "scale_q10_50_90": np.percentile(scales, [10, 50, 90]).round(4).tolist() if scales else None,
        "seed_points": int(len(points)), "load_s": round(loaded - started, 1),
        "inference_s": round(time.monotonic() - loaded, 1),
        "peak_vram_mb": peak,
        "per_view": report_views}


def far_contradicted(worlds, maps, extrinsics, intrinsics, tol: float = 0.15, min_views: int = 2) -> list:
    """Per view, which of its far seed points (`worlds[i]`, (N, 3)) the other views contradict: at least
    `min_views` of them measured over (1 + tol) times farther through the point, and more of them than
    measured the point itself. `maps`: each view's depth evidence (LiDAR where it has it, else its own
    scaled far depth) with matching `intrinsics`."""
    valid = [np.asarray(depth) > 0 for depth in maps]
    out = []
    for slot, world in enumerate(worlds):
        violations, support = free_space_votes(world, maps, extrinsics, intrinsics, valid, skip=slot, tol=tol)
        out.append((violations >= min_views) & (violations > support))
    return out


def lidar_limit(request: dict) -> int:
    """LiDAR seed points: SPATIAL_LIDAR_MAX_POINTS (default 2M), capped by the request's max_points."""
    limit = hardware.limits(hardware_profile)["lidar_max_points"]  # 2M on today's box
    hardware_used["lidar_max_points"] = min(int(request.get("max_points", limit)), int(os.environ.get("SPATIAL_LIDAR_MAX_POINTS") or limit))
    return hardware_used["lidar_max_points"]


def lidar_world(request: dict, root: Path, views: list[str], depths: list, train: list[int]) -> dict:
    """Geometry "lidar": ARKit poses + LiDAR depth, no DA3. Seed Gaussians from the measured depth
    of the training frames, fit them (photometric + depth), and fly along the smoothed path."""
    if not request.get("extrinsics") or not request.get("intrinsics") or not any(depths[i] is not None for i in train):
        raise ValueError("geometry lidar needs extrinsics, intrinsics and depth_urls with confidence maps")
    extrinsics = np.asarray(request["extrinsics"], dtype=np.float32)[:, :3, :4]
    capture = capture_options(request)
    segmented = read_masks(request, root, len(views))  # NPU person masks
    boxed, boxes_added = (person_boxes(request, root, segmented, capture["person_box_min_conf"])
                          if capture["person_boxes"] else (segmented, 0))
    people = [None if mask is None else widen(mask) for mask in boxed]
    intrinsics = np.asarray(request["intrinsics"], dtype=np.float32)
    depth_intrinsics = request.get("depth_intrinsics") or [None] * len(views)
    # Off (2026-11-09 review): its +1.12 dB came from applying the predicted gain at scoring time;
    # the splat itself was unchanged (colour-fit +0.08, aligned +0.09 dB). Opt in per job.
    # LiDAR defaults since 2026-11-09 (corridor A/B 9e0301cf vs 9b7cbe74, same import and frames):
    # held-out +1.44 dB at the capture cameras, +1.62 dB aligned, SSIM +0.058, depth residual
    # 2.38 -> 1.78 cm, opaque thin surfaces (median opacity 0.11 -> 1.0), fit 23 -> 19 min.
    lidar_defaults = {"exposure_knot_frames": int(os.environ.get("SPATIAL_LIDAR_EXPOSURE_KNOT_FRAMES", 0)),
                      "lr_profile": "gsplat", "reg_per_visible": True, "binary_reg": 0.1, "flatten_reg": 0.1,
                      "pose_gauge": True, "holdout_pose_interp": True, "affine_gauge": True,
                      "shuffle_views": True, "k_center_fix": True,
                      # Max quality on 8 GB (job 27f6ef91: colour-fit 27.06 vs 25.66 dB, SSIM 0.817 vs 0.778,
                      # with 1280 px fit, 5.8M cap and 2x steps from hardware.py / capture_import.py):
                      "mcmc_reg_stop": True, "detail_budget": 1.0,
                      # Run a1b07998: wall discs tilted 52 deg (median) off their wall, floor discs 71 deg off the
                      # floor. Start the seeds as flat discs and hold them to the LiDAR normals. Fit A/B pending:
                      # these three are on from that geometry evidence, not from a held-out score.
                      "seed_discs": True, "normal_reg": 0.05, "flatten_floor": 0.1}
    if os.environ.get("SPATIAL_LIDAR_FIT_FIXES", "1").strip().lower() in ("0", "false", "no", "off"):
        lidar_defaults = {"exposure_knot_frames": lidar_defaults["exposure_knot_frames"]}
    options = fit_options({**lidar_defaults, **request})
    images = [np.array(Image.open(views[i]).convert("RGB")) for i in train]
    status("running", 15, "back-projecting LiDAR depth into the ARKit world")
    clock = [time.monotonic()]
    points, colors, seeding = seed_cloud(request, root, images, extrinsics[train], intrinsics[train],
                                         [depths[i] for i in train], [depth_intrinsics[i] for i in train],
                                         lidar_limit(request))
    seed_drop = None
    if capture["seed_people"]:  # people (incl. bystanders the segmenter missed) out of the LiDAR seeds
        drop, seed_drop = seed_people(points, [depths[i] for i in train], extrinsics[train],
                                      [depth_intrinsics[i] for i in train], [segmented[i] for i in train],
                                      [people[i] for i in train])
        points, colors = points[~drop], colors[~drop]
    if len(points) < 1000:
        raise RuntimeError(f"only {len(points)} LiDAR points passed the confidence, range and edge checks; "
                           "try geometry da3")
    seed_path = root / "scene-splat-seed.ply"
    rows = seed_rows(points, colors, log_scale=math.log(seeding["seed_voxel_m"]))
    if options["seed_discs"]:  # recorded with the seeding: which fraction started flat (and how opaque)
        seeding["seed_disc_fraction"] = round(orient_discs(rows, opacity=options["seed_disc_opacity"]), 4)
    PlyData([PlyElement.describe(rows, "vertex")], text=False).write(seed_path)
    device, low_vram, vram_gb = gpu_slot(30)  # everything above ran on the CPU, outside the GPU slot
    max_side, max_total_gaussians = fit_budget(request, low_vram, vram_gb)
    far, far_points, far_colors, far_report = None, None, None, None
    if capture["da3_far"]:  # its own GPU phase: DA3 is off the card before the fit starts
        status("running", 30, "DA3 depth beyond the LiDAR's range")
        room = capture["da3_far_seeds"] if not max_total_gaussians else max(0, min(capture["da3_far_seeds"],
                                                                                  max_total_gaussians - len(points)))
        try:  # far seeds come out of the fit's Gaussian budget, never on top of it
            far, far_points, far_colors, far_report = da3_far_depth(
                views, train, images, extrinsics[train], intrinsics[train], [depths[i] for i in train],
                [depth_intrinsics[i] for i in train], [people[i] for i in train], device, low_vram, vram_gb,
                {**capture, "da3_far_seeds": room, "da3_model": da3_model(request)})
        except Exception as error:  # the LiDAR-only fit still runs
            far, far_points, far_colors, far_report = None, None, None, {"error": f"{type(error).__name__}: {error}",
                                                                         "model": da3_model(request)}
    shutter_rates, rate_source = view_pose_rates(request, train) if capture["rolling_shutter_s"] else (None, None)
    k_gs = intrinsics.copy()  # gsplat's K: pixel centres at +0.5 (k_center_fix); `intrinsics` stays the capture's integer-centre K
    if options["k_center_fix"]:
        k_gs[:, :2, 2] += 0.5
    splat_path, refinement, refinement_error = seed_path, None, None
    image_height, image_width = images[0].shape[:2]
    fitted_extrinsics = extrinsics[train]
    clock.append(time.monotonic())
    status("running", 30, f"fitting Gaussians to {len(train)} frames and their LiDAR depth")
    try:
        optimized_path = root / "scene-splat-optimized.ply"
        # fit_blocks (blocks.py, off by default): the same fit per spatial block at the full cap, merged
        fit = blocks.fitter(request, refine_gaussians, max_total_gaussians, {
            "extrinsics": extrinsics, "intrinsics": intrinsics, "times": view_times(request, len(views)), "train": train})
        refinement = fit(
            seed_path, optimized_path, images, extrinsics[train], k_gs[train],
            iterations=int(request.get("optimization_steps", 600)), max_side=max_side,
            max_gaussians=len(points), max_total_gaussians=max_total_gaussians,
            depths=[depths[i] for i in train], depth_weight=options["depth_weight"],
            depth_weight_end=options["depth_weight_end"], densify=options["densify"],
            antialiased=options["antialiased"], sh_degree=options["sh_degree"],
            appearance=options["appearance"], pose_refine=options["pose_refine"],
            masks=[people[i] for i in train] if any(people[i] is not None for i in train) else None,
            opacity_reg=options["opacity_reg"], binary_reg=options["binary_reg"],
            exposure_knot_frames=options["exposure_knot_frames"], times=[view_times(request, len(views))[i] for i in train],
            flatten_reg=options["flatten_reg"], normal_reg=options["normal_reg"], detail_budget=options["detail_budget"],
            **{key: options[key] for key in FIT_MEMORY_OPTIONS},
            extra_points=far_points, extra_colors=far_colors, far_depths=far, far_depth_weight=capture["da3_far_weight"],
            shutter_rates=shutter_rates, shutter_readout_s=capture["rolling_shutter_s"],
            shutter_turns=int(request.get("depth_turns_cw", 0)), on_progress=fit_progress(30, 83),
        )
        fitted_extrinsics = refinement.pop("refined_extrinsics")  # the cameras the splat agrees with
        splat_path = optimized_path
    except Exception as error:
        refinement_error = f"{type(error).__name__}: {error}"
    del images
    fog = fog_options(request)
    fog_report = {"options": fog, "skipped": "fog_carve off" if not fog["carve"] else "the fit failed (seed splat)"}
    if fog["carve"] and refinement is not None:  # fog the LiDAR saw through goes from the splat and the cinematic
        status("running", 83, "LiDAR cleanup: removing fog and floaters, re-seeding bare surface")
        try:
            carved_path = root / "scene-splat-carved.ply"
            fog_report = {"options": fog, **carve_fog(splat_path, carved_path, [depths[i] for i in train], fitted_extrinsics,
                                                      [depth_intrinsics[i] for i in train], fog["tol"], fog["min_views"],
                                                      names=train, floor=fog["floor_m"], cap=fog["cap_m"],
                                                      surface=points, colors=colors, voxel=seeding["seed_voxel_m"],
                                                      off_m=fog["off_surface_m"], reseed=fog["reseed"])}
            splat_path = carved_path
        except Exception as error:  # the uncarved fit is still a result
            fog_report = {"options": fog, "error": f"{type(error).__name__}: {error}"}
    fill_report = {"skipped": "wall_fill off" if refinement is not None else "the fit failed (seed splat)"}
    if option(request, "wall_fill", "SPATIAL_WALL_FILL", True) and refinement is not None:
        status("running", 84, "guessing unseen wall areas (synthetic, separate file)")
        try:
            fill_report = fill_walls(splat_path, root / "scene-splat-wallfill.ply", [depths[i] for i in train],
                                     fitted_extrinsics, [depth_intrinsics[i] for i in train])
        except Exception as error:  # the real splat does not depend on it
            fill_report = {"error": f"{type(error).__name__}: {error}"}
    clock.append(time.monotonic())
    status("running", 85, "rendering the fly-through")
    cinematic_path, cinematic_error, flight = root / "cinematic-hd.mp4", None, None
    try:
        from scipy.spatial import cKDTree

        tree = cKDTree(points)

        def nearest(query):
            distance, index = tree.query(query, workers=-1)
            return distance, points[index].astype(np.float64)

        # 1512x840 like the DA3 path's HD cinematic. Never wider than the capture saw: a portrait phone
        # sees ~50 deg across, and a 75 deg landscape render filled its sides with unfitted blur.
        width, height = 1512, 840
        hfov = min(FLYTHROUGH_HFOV_DEG, capture_hfov(intrinsics[train], image_width))
        focal = (width / 2) / math.tan(math.radians(hfov) / 2)
        cine = cinematic_options(request)
        if cine["mode"] == "walk":  # a synthetic walk; it zooms toward the capture's HFOV where the sides were never seen
            flight = walk_video(splat_path, cinematic_path, fitted_extrinsics, nearest, cine, width, height,
                                options["antialiased"], hfov)
        if flight is None:
            # follow_view: look where the phone looked (along the walk the camera faced walls at every turn).
            path, moved = flythrough(fitted_extrinsics, flythrough_frames(len(fitted_extrinsics)), window=cine["window"], nearest=nearest,
                                     clearance=FLYTHROUGH_CLEARANCE_M, follow_view=True)
            flight = render_video(splat_path, cinematic_path, path,
                                  [[focal, 0.0, (width - 1) / 2], [0.0, focal, (height - 1) / 2], [0.0, 0.0, 1.0]],
                                  width, height, antialiased=options["antialiased"],
                                  min_coverage=FLYTHROUGH_MIN_COVERAGE, near_m=FLYTHROUGH_CLEARANCE_M,
                                  supersample=cine["supersample"], clean=cine["clean"])
            flight.update(mode="follow", nudged=moved, hfov_deg=round(hfov, 1), clearance_m=FLYTHROUGH_CLEARANCE_M,
                          smooth_window=cine["window"], follows_view=True)
    except Exception as error:
        cinematic_path, cinematic_error = None, f"{type(error).__name__}: {error}"
    return {
        "model_id": "arkit-lidar+gsplat", "input_count": len(train), "points": points, "colors": colors,
        "splat_path": splat_path, "raw_splat_path": seed_path, "cinematic_path": cinematic_path, "glb_path": None,
        "extrinsics": fitted_extrinsics, "intrinsics": intrinsics[train], "image_shape": (image_height, image_width),
        "refinement": refinement, "refinement_error": refinement_error, "max_side": max_side, "options": options,
        "people": people,  # judge() scores held-out frames without person pixels too
        "extra": {"depth_views_used": sum(int(np.count_nonzero(depths[i]) > 0) for i in train if depths[i] is not None),
                  "lidar_points_added": int(len(points)), "depth_scale_ratio": None, **seeding,
                  "fitted_views": list(train),  # provenance: which request views were fitted (the rest are held out)
                  "intrinsics_convention": "published K: pixel centres at integers (capture_import); gsplat got "
                                           + ("K + 0.5 px (k_center_fix)" if options["k_center_fix"] else "the same K (0.5 px off)"),
                  "depth_loss_weight": options["depth_weight"] if refinement else 0.0, "fit_options": options,
                  "flythrough": flight, "cinematic_error": cinematic_error, "fog_carve": fog_report, "wall_fill": fill_report,
                  "npu_masked_views": int(sum(people[i] is not None for i in train)),
                  "npu_person_views": int(sum(people[i] is not None and bool(people[i].any()) for i in train)),
                  "capture_options": capture, "person_boxes_added": boxes_added, "seed_people": seed_drop,
                  "da3_far": far_report, "rolling_shutter": None if shutter_rates is None else {
                      "readout_s": capture["rolling_shutter_s"], "rate_source": rate_source,
                      "views_moving": int((np.abs(shutter_rates).sum(axis=1) > 0).sum()),
                      "turn_deg_s_q50_90": np.percentile(np.degrees(np.linalg.norm(shutter_rates[:, :3], axis=1)), [50, 90]).round(2).tolist(),
                      "speed_m_s_q50_90": np.percentile(np.linalg.norm(shutter_rates[:, 3:], axis=1), [50, 90]).round(3).tolist()},
                  "timings_s": dict(zip(("seed", "fit", "flythrough"), (round(b - a, 1) for a, b in zip(clock, clock[1:] + [time.monotonic()]))))},
    }


def held_out_cameras(extrinsics, times, train: list[int], holdout: list[int], fitted_extrinsics, interpolate) -> tuple[np.ndarray, bool]:
    """Held-out world-to-camera matrices ((len(holdout), 3, 4)) from every view's `extrinsics` as captured: as
    they are, or (interpolate, with the fit's cameras for `train`) each moved as the fit moved its training
    neighbours in capture time (gaussian_refiner.interpolate_pose_corrections; training cameras only).
    Returns (cameras, whether they were moved)."""
    raw = np.asarray(extrinsics, np.float64)[:, :3, :4]
    if fitted_extrinsics is None or not holdout or not train or not interpolate:
        return raw[holdout].astype(np.float32), False
    return interpolate_pose_corrections([times[i] for i in train], raw[train], fitted_extrinsics,
                                        [times[i] for i in holdout], raw[holdout]).astype(np.float32), True


def view_times(request: dict, count: int) -> list[float]:
    """Each view's capture time: view_timestamps (seconds), else its index."""
    return request.get("view_timestamps") or [float(i) for i in range(count)]


def evaluate(request: dict, root: Path, views: list[str], depths: list, train: list[int], holdout: list[int],
             splat_path: Path, max_side: int, fitted_extrinsics=None, options: dict | None = None,
             cameras=None, masks: list | None = None, lens=None, exposure: dict | None = None) -> tuple[dict, Path | None]:
    """Render the splat from the capture's own cameras, one view at a time: held-out frames (never
    fitted) and the fitted ones for comparison, every frame area-resized to max_side. Writes
    compare.mp4 for the held-out frames.
    Fitted frames use the cameras the fit refined (fitted_extrinsics); held-out frames keep their
    ARKit cameras (or `cameras`, (extrinsics, intrinsics) for every view, when a photo job estimated
    them), and with eval_pose_steps their aligned scores add a test-time pose fit. `masks` (person
    masks per view, None where absent) add scores without the masked pixels: hands move. `lens`:
    `views` are raw frames and the cameras pinhole ones (SfM), see evaluate_views. `exposure`: the fit's
    exposure model; every view's render takes its gain at its capture time, interpolated between knots
    the training frames fitted (a held-out frame never informs its own)."""
    extrinsics_in, intrinsics = cameras if cameras is not None else (request["extrinsics"], request["intrinsics"])
    extrinsics = np.asarray(extrinsics_in, dtype=np.float32)[:, :3, :4].copy()
    if fitted_extrinsics is not None:
        extrinsics[train] = fitted_extrinsics
    intrinsics = np.asarray(intrinsics, dtype=np.float32)
    options = options or fit_options(request)
    if cameras is None and options.get("k_center_fix"):  # capture K has pixel centres at integers; gsplat at +0.5
        intrinsics = intrinsics.copy()
        intrinsics[:, :2, 2] += 0.5
    captured = np.asarray(extrinsics_in, dtype=np.float32)[:, :3, :4]  # the held-out cameras as captured (ARKit, or `cameras`)
    extrinsics[holdout], interpolated = held_out_cameras(extrinsics_in, view_times(request, len(views)), train, holdout,
                                                         fitted_extrinsics, options.get("holdout_pose_interp"))
    readout = capture_options(request)["rolling_shutter_s"]  # render as the fit drew: each row at its own time
    compare_path = root / "compare.mp4" if holdout else None
    rows, seconds = [], {}
    # Fitted views only show how well the fit memorised them: an even sample is enough (and 1000 of
    # them took minutes). Held-out views are always all scored.
    scored_train = [train[i] for i in sorted({round(i) for i in np.linspace(0, len(train) - 1, min(len(train), EVAL_TRAIN_VIEWS))})] if train else []
    passes = [(holdout, compare_path, options["eval_pose_steps"], extrinsics, "holdout"), (scored_train, None, 0, extrinsics, "train")]
    if interpolated:  # the held-out frames again on their cameras as captured (the earlier definition), raw scores only
        passes.append((holdout, None, 0, captured, "holdout_capture_camera"))
    capture_rows = []
    for indices, path, steps, cams, kind in passes:
        clock = time.monotonic()
        scored = evaluate_views(splat_path, [views[i] for i in indices], cams[indices], intrinsics[indices],
                                [depths[i] for i in indices], max_side=max_side, compare_path=path,
                                antialiased=options["antialiased"], align_steps=steps,
                                align_tol=options.get("eval_pose_tol", 0.0),
                                masks=[masks[i] for i in indices] if masks else None, lens=lens,
                                shutter_rates=view_pose_rates(request, indices)[0] if readout and indices else None,
                                shutter_readout_s=readout, shutter_turns=int(request.get("depth_turns_cw", 0)),
                                gains=exposure_gains(exposure, [view_times(request, len(views))[i] for i in indices])
                                if exposure else None) if indices else []
        if kind == "holdout_capture_camera":
            capture_rows = scored
        else:
            rows += [{"view": i, "holdout": kind == "holdout", **row} for i, row in zip(indices, scored)]
        seconds[kind] = round(time.monotonic() - clock, 1)
    rows.sort(key=lambda row: row["view"])
    times = request.get("view_timestamps")

    def mean(part, key, reduce=np.mean, digits=3):
        values = [row[key] for row in part if row[key] is not None]
        return round(float(reduce(values)), digits) if values else None

    median = functools.partial(mean, reduce=np.median, digits=4)

    def ci95(part, key):  # Student-t interval of the mean: 12 views leave it ~+-2 dB wide at the corridor's per-view spread
        values = np.array([row[key] for row in part if row[key] is not None], np.float64)
        if len(values) < 3:
            return None
        z, df = 1.959964, len(values) - 1  # t quantile by Cornish-Fisher: within 0.01 from 5 views
        half = (z + (z ** 3 + z) / (4 * df) + (5 * z ** 5 + 16 * z ** 3 + 3 * z) / (96 * df ** 2)) * values.std(ddof=1) / math.sqrt(len(values))
        return [round(float(values.mean() - half), 3), round(float(values.mean() + half), 3)]

    windows = []
    for chunk in np.array_split(np.arange(len(rows)), max(1, min(DRIFT_WINDOWS, len(rows)))):
        part = [rows[i] for i in chunk]
        windows.append({"views": [part[0]["view"], part[-1]["view"]],
                        "t_s": [times[part[0]["view"]], times[part[-1]["view"]]] if times else None,
                        "psnr": mean(part, "psnr"), "depth_residual_m": median(part, "depth_residual_m")})
    warnings = []
    residuals = [(window, window["depth_residual_m"]) for window in windows if window["depth_residual_m"]]
    if len(residuals) > 1:
        worst = max(residuals[1:], key=lambda pair: pair[1])
        # Drift needs both: the residual grows by the ratio AND ends large in absolute terms.
        if worst[1] > DRIFT_WARN_RATIO * residuals[0][1] and worst[1] > DRIFT_MIN_M:
            warnings.append(f"depth-vs-render residual grows from {residuals[0][1]:.3f} m (views {residuals[0][0]['views']}) "
                            f"to {worst[1]:.3f} m (views {worst[0]['views']}): tracking drift or a failed fit late in the capture")
    held = [row for row in rows if row["holdout"]]
    fitted = [row for row in rows if not row["holdout"]]
    masked = [row for row in held if row.get("psnr_masked") is not None]
    block = {"holdout_views": holdout, "holdout_psnr": mean(held, "psnr"), "holdout_ssim": mean(held, "ssim"),
             "holdout_psnr_color": mean(held, "psnr_color"), "holdout_psnr_aligned": mean(held, "psnr_aligned"),
             "holdout_ssim_aligned": mean(held, "ssim_aligned"), "eval_pose_steps": options["eval_pose_steps"],
             "eval_pose_tol": options.get("eval_pose_tol", 0.0), "holdout_align_steps_run": mean(held, "align_steps_run", digits=1),
             "holdout_pose_interp": interpolated, "eval_rolling_shutter_s": readout,
             "holdout_psnr_capture_camera": mean(capture_rows, "psnr") if interpolated else None,
             "holdout_ssim_capture_camera": mean(capture_rows, "ssim") if interpolated else None,
             "eval_k_center_fix": bool(cameras is None and options.get("k_center_fix")),
             "holdout_psnr_ci95": ci95(held, "psnr"), "holdout_psnr_aligned_ci95": ci95(held, "psnr_aligned"),
             # holdout_pose_interp CHANGES this definition: compare its holdout_psnr only with runs that also had it
             # (holdout_psnr_capture_camera keeps the as-captured camera score for comparison with everything else).
             "gate_metric": f"holdout_psnr (raw: {'ARKit' if cameras is None else 'estimated'} camera"
                            + (" + the fit's pose corrections interpolated from the training neighbours by capture time"
                               if interpolated else "") + ", no colour fit"
                            + (", exposure gain interpolated from the training frames" if exposure else "") + ")",
             "holdout_psnr_reference_exposure": mean(held, "psnr_reference_exposure"),  # None without an exposure model
             # What every score here is measured against: change either and scores stop being comparable.
             "eval_max_side": max_side, "eval_target": "the frame as captured, area-resized (exact pixel overlap) to eval_max_side" + (
                 "; the pinhole (undistorted) render is warped through the SfM lens into it, uncovered pixels left out"
                 if lens else ""),
             "align_protocol": "eval_pose_steps of pose + colour fit at half resolution, K scaled per axis (pixel centres "
                               "at +0.5); aligned scores of earlier jobs (e.g. 1f54c29e) had a half-res K 0.5 px off"
                               + (f"; stopped once 10 steps moved the pose under {options['eval_pose_tol']}"
                                  if options.get("eval_pose_tol", 0.0) > 0 else ""),
             "masked_metric": "holdout_psnr_masked / holdout_psnr_aligned_masked leave out person pixels (NPU masks, widened) "
                              "and average only the holdout_masked_views views that had a mask; holdout_psnr_on_masked_views "
                              "is the unmasked score of those same views. The pose and colour fits still see every pixel.",
             "holdout_masked_views": len(masked), "holdout_psnr_on_masked_views": mean(masked, "psnr"),
             "holdout_psnr_masked": mean(held, "psnr_masked"), "holdout_psnr_aligned_masked": mean(held, "psnr_aligned_masked"),
             "train_psnr": mean(fitted, "psnr"), "train_ssim": mean(fitted, "ssim"),
             "train_psnr_aligned": mean(fitted, "psnr_aligned"),
             "holdout_depth_residual_m": median(held, "depth_residual_m"),
             "train_depth_residual_m": median(fitted, "depth_residual_m"), "windows": windows, "warnings": warnings,
             "per_view": rows, "ssim_window": "11x11 box", "min_holdout_psnr": MIN_HOLDOUT_PSNR,
             "timings_s": seconds}  # holdout: with eval_pose_steps of pose fit per view; train: render and score only
    return block, compare_path if compare_path and compare_path.exists() else None


def judge(request: dict, root: Path, views: list[str], depths: list, train: list[int], holdout: list[int],
          splat_path: Path, max_side: int, refinement_error: str | None, fitted_extrinsics=None,
          options: dict | None = None, cameras=None, masks: list | None = None, lens=None,
          exposure: dict | None = None) -> tuple[dict, Path | None]:
    """Jobs that came with cameras (captures), and photo jobs given `cameras` (holdout_every or SfM),
    are scored against their held-out frames; that score sets reconstruction.json "quality". Other
    jobs are left exactly as before. A drift warning is listed in quality_reasons but alone does not
    make the quality "poor"."""
    if cameras is None and (not request.get("extrinsics") or not (holdout or request.get("geometry") == "lidar")):
        return {}, None
    status("running", 92, "scoring the splat against held-out frames")
    started = time.monotonic()
    evaluation, compare_path, reasons = None, None, []
    try:
        evaluation, compare_path = evaluate(request, root, views, depths, train, holdout, splat_path, max_side,
                                            fitted_extrinsics, options, cameras, masks, lens, exposure)
    except Exception as error:
        reasons.append(f"evaluation failed: {type(error).__name__}: {error}")
    if evaluation and evaluation["holdout_psnr"] is None:
        reasons.append("no held-out frames to score (set AUGUR_CAPTURE_HOLDOUT_EVERY, or holdout_every for photo jobs)")
    elif evaluation and evaluation["holdout_psnr"] < MIN_HOLDOUT_PSNR:
        reasons.append(f"held-out PSNR {evaluation['holdout_psnr']:.1f} dB is below SPATIAL_MIN_HOLDOUT_PSNR "
                       f"({MIN_HOLDOUT_PSNR:g} dB)")
    if refinement_error:
        reasons.append(f"the Gaussian fit failed, so the splat is the unfitted seed: {refinement_error}")
    verified = evaluation is not None and evaluation["holdout_psnr"] is not None
    quality = ("poor" if reasons else "good") if verified else "unverified"
    if evaluation:
        evaluation["eval_s"] = round(time.monotonic() - started, 1)
    return {"evaluation": evaluation, "quality": quality,
            "quality_reasons": reasons + (evaluation["warnings"] if evaluation else [])}, compare_path


# ---- levelling: every export has +Y up --------------------------------------------------------
# ARKit worlds are gravity-aligned (+Y up) and pass through untouched. A photo upload's DA3 world is
# its first camera's frame, tilted however that photo was held, so it is turned until up is +Y.

def rotation_to_y(up: np.ndarray) -> np.ndarray:
    """The smallest rotation taking unit vector `up` to +Y."""
    up = np.asarray(up, np.float64) / np.linalg.norm(up)
    axis, cos = np.cross(up, [0.0, 1.0, 0.0]), up[1]
    if np.linalg.norm(axis) < 1e-9:
        return np.eye(3) if cos > 0 else np.diag([1.0, -1.0, -1.0])  # already up, or upside down
    skew = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    return np.eye(3) + skew + skew @ skew * (1 - cos) / np.dot(axis, axis)


def level_rotation(extrinsics, points: np.ndarray | None = None, seed: int = 0) -> tuple[np.ndarray, str]:
    """(rotation making the world's up +Y, "camera_roll", "camera_mean" or "floor_plane").

    Up starts from the cameras. People rarely roll a camera, but they pitch it a lot (a Mentra
    wearer looks ~50° down at a counter), so up is the direction perpendicular to every camera's x
    axis ("camera_roll") when the cameras face enough different ways; else the mean of their up
    axes ("camera_mean", which assumes no pitch). That up is replaced by the normal of a RANSAC floor
    plane when one dominates the lowest quarter of the points, lies within 30° of it, and sits below
    the median camera."""
    rotation = np.asarray(extrinsics, np.float64)[:, :3, :3]
    up = -rotation[:, 1].mean(axis=0)
    up /= np.linalg.norm(up)
    prior = "camera_mean"
    right = rotation[:, 0]  # each camera's x axis in world
    values, vectors = np.linalg.eigh(right.T @ right)
    # ponytail: zero roll is trusted when the x axes span a plane (yaw spread), the leftover (roll
    # noise) is small next to it, and almost no frame is rolled 90°; one viewing direction or a
    # portrait/landscape mix falls back to the camera mean (inputs are EXIF-turned upright first).
    # A camera whose x axis is far from horizontal under the zero-roll answer is a 90°-rolled
    # (portrait) frame, not roll noise: more than a tenth of those and the answer is not trusted.
    rolled = np.abs(right @ vectors[:, 0]) > math.sin(math.radians(30))
    if (len(right) >= 3 and values[1] >= 0.03 * len(right) and values[0] <= 0.25 * values[1]
            and rolled.mean() <= 0.1):
        up = vectors[:, 0] * (np.sign(vectors[:, 0] @ up) or 1.0)
        prior = "camera_roll"
    centres = -np.einsum("nji,nj->ni", rotation, np.asarray(extrinsics, np.float64)[:, :3, 3])
    points = np.asarray(points if points is not None else np.zeros((0, 3)), np.float64)
    points = points[np.isfinite(points).all(axis=1)]
    if len(points) < 100:
        return rotation_to_y(up), prior
    rng = np.random.default_rng(seed)
    height = points @ up
    low = points[height <= np.percentile(height, 25)]
    low = low[rng.choice(len(low), min(len(low), 100_000), replace=False)]
    tolerance = 0.01 * float(np.percentile(np.linalg.norm(points - np.median(points, axis=0), axis=1), 90))
    best, best_count = None, 0.2 * len(low)  # a floor must hold a fifth of the low points
    for _ in range(300):
        a, b, c = low[rng.choice(len(low), 3, replace=False)]
        normal = np.cross(b - a, c - a)
        if np.linalg.norm(normal) < 1e-12:
            continue
        normal /= np.linalg.norm(normal)
        normal *= np.sign(normal @ up) or 1.0
        if normal @ up < math.cos(math.radians(30)):
            continue
        count = int((np.abs((low - a) @ normal) < tolerance).sum())
        if count > best_count:
            best, best_count = (a, normal), count
    if best is None:
        return rotation_to_y(up), prior
    inliers = low[np.abs((low - best[0]) @ best[1]) < tolerance]
    normal = np.linalg.svd(inliers - inliers.mean(axis=0), full_matrices=False)[2][2]  # least-squares plane
    normal *= np.sign(normal @ up) or 1.0
    if np.median(centres @ normal) <= inliers.mean(axis=0) @ normal:  # cameras below it: a ceiling, not a floor
        return rotation_to_y(up), prior
    return rotation_to_y(normal), "floor_plane"


def matrix_quaternion(rotation: np.ndarray) -> np.ndarray:
    """(w, x, y, z) of a rotation matrix."""
    m = np.asarray(rotation, np.float64)
    w = math.sqrt(max(0.0, 1 + m[0, 0] + m[1, 1] + m[2, 2])) / 2
    x = math.copysign(math.sqrt(max(0.0, 1 + m[0, 0] - m[1, 1] - m[2, 2])) / 2, m[2, 1] - m[1, 2])
    y = math.copysign(math.sqrt(max(0.0, 1 - m[0, 0] + m[1, 1] - m[2, 2])) / 2, m[0, 2] - m[2, 0])
    z = math.copysign(math.sqrt(max(0.0, 1 - m[0, 0] - m[1, 1] + m[2, 2])) / 2, m[1, 0] - m[0, 1])
    return np.array([w, x, y, z])


def rotate_gaussians(means: np.ndarray, quats: np.ndarray, rotation: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Gaussians (world means, (w, x, y, z) quaternions) turned by `rotation` about the origin.
    Scales are per-axis in each Gaussian's own frame, so they do not change."""
    w0, x0, y0, z0 = matrix_quaternion(rotation)
    w, x, y, z = np.asarray(quats, np.float64).T
    turned = np.stack([w0 * w - x0 * x - y0 * y - z0 * z, w0 * x + x0 * w + y0 * z - z0 * y,
                       w0 * y - x0 * z + y0 * w + z0 * x, w0 * z + x0 * y - y0 * x + z0 * w], axis=1)
    return np.asarray(means, np.float64) @ np.asarray(rotation).T, turned


def rotate_sh1(rest: np.ndarray, rotation: np.ndarray) -> np.ndarray:
    """Degree-1 SH rests (N, 9), Inria layout f_rest_<channel * 3 + k>, turned with the world.
    3DGS and gsplat evaluate degree 1 as c . (-y, z, -x) of the view direction, i.e. c . P d with
    P below; directions turn as d' = R d, so keeping every colour needs c' = P R P^T c."""
    p = np.array([[0.0, -1.0, 0.0], [0.0, 0.0, 1.0], [-1.0, 0.0, 0.0]])
    turn = p @ np.asarray(rotation, np.float64) @ p.T
    return (np.asarray(rest, np.float64).reshape(len(rest), 3, 3) @ turn.T).reshape(len(rest), 9)


def level_gaussian_ply(path: Path, rotation: np.ndarray) -> None:
    """Rewrite a Gaussian PLY turned by `rotation`: means, rotations and degree-1 view-dependent
    colour (SH rests). Higher SH degrees are refused rather than written wrong."""
    ply = PlyData.read(path)
    vertices = ply["vertex"].data.copy()
    rests = sorted((name for name in vertices.dtype.names if name.startswith("f_rest_")), key=lambda name: int(name[7:]))
    if rests and len(rests) != 9:
        raise ValueError(f"levelling SH with {len(rests)} rests (degree above 1) is not supported")
    if rests:
        turned = rotate_sh1(np.column_stack([vertices[name] for name in rests]), rotation)
        for i, name in enumerate(rests):
            vertices[name] = turned[:, i]
    means, quats = rotate_gaussians(np.column_stack([vertices[a] for a in "xyz"]),
                                    np.column_stack([vertices[f"rot_{i}"] for i in range(4)]), rotation)
    for i, axis in enumerate("xyz"):
        vertices[axis] = means[:, i]
    for i in range(4):
        vertices[f"rot_{i}"] = quats[:, i]
    if {"nx", "ny", "nz"} <= set(vertices.dtype.names):
        normals = np.column_stack([vertices[a] for a in ("nx", "ny", "nz")]) @ np.asarray(rotation).T
        for i, axis in enumerate(("nx", "ny", "nz")):
            vertices[axis] = normals[:, i]
    PlyData([PlyElement.describe(vertices, "vertex")], text=False).write(path)


def level_outputs(points, extrinsics, paths: list, glb_path: Path | None, rotation: np.ndarray):
    """Bake `rotation` into the point cloud, the Gaussian PLYs, the GLB and the cameras."""
    for path in dict.fromkeys(paths):  # the raw and optimised splat may be one file
        level_gaussian_ply(path, rotation)
    if glb_path:
        import trimesh

        transform = np.eye(4)
        transform[:3, :3] = rotation
        scene = trimesh.load(glb_path)
        scene.apply_transform(transform)
        scene.export(glb_path)
    turned = np.array(extrinsics, np.float64)
    turned[:, :3, :3] = turned[:, :3, :3] @ rotation.T  # world' = R world, so w2c' = w2c R^T
    return (np.asarray(points, np.float64) @ rotation.T).astype(np.float32), turned.astype(np.float32)


def detail_options(request: dict) -> dict:
    """Per-job detail (visual) mesh: detail_mesh (off by default), detail_voxel_m (0: chosen from the
    scene's surface area and free RAM, 0.5-2 cm), detail_lidar_check (drop rendered depth that a LiDAR
    measurement of the pixel contradicts). The collision mesh (collision_mesh.build) is separate."""
    return {"enabled": option(request, "detail_mesh", "SPATIAL_DETAIL_MESH", request.get("geometry") == "lidar"),  # on for iPhone since 2026-11-09
            "voxel_m": option(request, "detail_voxel_m", "SPATIAL_DETAIL_VOXEL_M", 0.0),
            "lidar_check": option(request, "detail_lidar_check", "SPATIAL_DETAIL_LIDAR_CHECK", True)}


def nearest_resize(depth: np.ndarray, shape) -> np.ndarray:
    """A LiDAR map onto a render's pixels (nearest by pixel centre, floor((i + 0.5) * in / out), like evaluate_views'
    nearest-exact): the two share the image's field of view."""
    return depth[np.ix_((2 * np.arange(shape[0]) + 1) * depth.shape[0] // (2 * shape[0]),
                        (2 * np.arange(shape[1]) + 1) * depth.shape[1] // (2 * shape[1]))]


def render_size(image_shape, max_side: int) -> tuple[int, int]:
    scale = min(1.0, max_side / max(image_shape))
    return max(32, round(image_shape[0] * scale)), max(32, round(image_shape[1] * scale))  # gaussian_refiner._fit_size


def build_detail(root: Path, splat_path: Path, extrinsics, intrinsics, image_shape, points, level, options: dict, *,
                 max_side: int, antialiased: bool, train_depths=None, holdout=None, k_offset: float = 0.0) -> dict:
    """Detail mesh + dense cloud of the fitted splat (collision_mesh.detail_mesh) into root/detail, in the
    published world: `extrinsics` (the fitted cameras, in reconstruction.json order), `points` and the
    splat are already levelled. Every fitted camera is rendered at the fit size; holdout = (extrinsics
    before levelling, intrinsics, image (h, w), LiDAR depths or None) of the held-out frames, which are
    only scored: rendered mesh depth vs the splat's expected depth and vs LiDAR."""
    import collision_mesh as cm
    import open3d as o3d

    started = time.monotonic()
    available_mb = hardware.ram_gb(job_request)[1] * 1024  # free RAM now (a simulated box: what it would have left)
    area = cm.surface_area(np.asarray(points, np.float64))
    voxel, reason = (options["voxel_m"], "requested") if options["voxel_m"] > 0 else cm.detail_voxel(area, 0.5 * available_mb)
    depths = train_depths if options["lidar_check"] and train_depths and any(d is not None for d in train_depths) else None
    if k_offset:  # integer-centre K to gsplat's +0.5 (k_center_fix), for these renders only
        intrinsics = np.asarray(intrinsics, np.float64).copy()
        intrinsics[:, :2, 2] += k_offset
        if holdout is not None:
            held_k = np.asarray(holdout[1], np.float64).copy()
            held_k[:, :2, 2] += k_offset
            holdout = (holdout[0], held_k, *holdout[2:])

    def views(cameras, ks, hw, lidar_maps, prefix):
        for i, (rgb, depth, alpha, k) in enumerate(render_views(splat_path, cameras, ks, hw, max_side, antialiased)):
            lidar = None if lidar_maps is None or lidar_maps[i] is None else nearest_resize(lidar_maps[i], depth.shape)
            yield depth, alpha, rgb, k, cameras[i], f"{prefix}{i}", lidar

    retried = None
    for attempt in range(2):  # one retry, coarser, if fusion outgrows the RAM guard
        try:
            mesh, report = cm.detail_mesh(views(extrinsics, intrinsics, tuple(image_shape), depths, "fitted_camera_"),
                                          np.asarray(points, np.float64), root / "detail", voxel,
                                          max_m=LIDAR_MAX_M, max_rss_mb=0.8 * available_mb)
            break
        except MemoryError as error:
            if attempt:
                raise
            retried, voxel, reason = f"{error}", round(voxel * 1.5, 4), "retry after the RAM guard"
    held = None
    if holdout is not None and len(holdout[0]):
        cameras = np.array(holdout[0], np.float64)[:, :3, :4]
        cameras[:, :, :3] = cameras[:, :, :3] @ np.asarray(level, np.float64).T  # into the levelled world
        scene = o3d.t.geometry.RaycastingScene()
        scene.add_triangles(o3d.t.geometry.TriangleMesh.from_legacy(mesh))
        rows = [cm.depth_errors(cm.mesh_depth(scene, k, w2c, *depth.shape), depth, alpha, lidar)
                for depth, alpha, _, k, w2c, _, lidar in views(cameras, holdout[1], tuple(holdout[2]), holdout[3], "")]

        def across(key, j=None):  # median over the held-out views of each view's value (p50 or p90)
            values = [row[key] if j is None else row[key][j] for row in rows if row.get(key) is not None]
            return round(float(np.median(values)), 4) if values else None

        held = {"views": len(rows), "mesh_coverage": across("mesh_coverage"), "splat_coverage": across("splat_coverage"),
                **{f"{key}_m_p50_p90": [across(f"{key}_m_p50_p90", 0), across(f"{key}_m_p50_p90", 1)]
                   for key in ("mesh_vs_splat", "mesh_vs_lidar", "splat_vs_lidar")},
                "about": "per held-out view: |rendered mesh z - splat expected z| where both see a surface; "
                         "mesh and splat vs LiDAR on the same pixels (LiDAR measured, mesh hit, splat opaque); "
                         "each value is the median over views of the view's p50 / p90, metres",
                "per_view": rows}
    return {**report, "units": "metres", "up": [0.0, 1.0, 0.0],
            "frame": "same world as scene.ply and scene-splat.ply (levelled; no further transform)",
            "voxel_reason": reason, "surface_area_estimate_m2": round(area, 1), "mem_available_mb": round(available_mb),
            "ram_guard_retry": retried, "lidar_check": depths is not None, "fit_max_side": max_side,
            "render_size": list(render_size(image_shape, max_side)), "holdout": held,
            "total_s": round(time.monotonic() - started, 1)}


def publish(request: dict, root: Path, *, model_id: str, input_count: int, points, colors, splat_path: Path,
            raw_splat_path: Path, cinematic_path: Path | None, glb_path: Path | None, extrinsics, intrinsics,
            image_shape, refinement, refinement_error, extra: dict, compare_path: Path | None = None,
            arkit_world: bool | None = None, detail_inputs: dict | None = None, **_) -> None:
    """Write reconstruction.json and upload every artifact (shared by the DA3 and LiDAR paths).
    Worlds in ARKit cameras' frame are already gravity-level and metric; every other world (DA3's,
    or SfM cameras moved into it) is levelled first. arkit_world None: the job's request cameras
    are ARKit's when it has any."""
    arkit = bool(request.get("extrinsics")) if arkit_world is None else arkit_world
    if arkit:
        level, up_source = np.eye(3), "arkit_gravity"
    else:
        level, up_source = level_rotation(extrinsics, points)
        points, extrinsics = level_outputs(points, extrinsics, [splat_path, raw_splat_path], glb_path, level)
    if extra.get("holdout_extrinsic"):  # held-out SfM cameras: levelled into the published world like the fitted ones
        held = np.array(extra["holdout_extrinsic"], np.float64)
        held[:, :3, :3] = held[:, :3, :3] @ level.T
        extra = {**extra, "holdout_extrinsic": held.astype(np.float32).tolist()}
    # DA3 worlds are in DA3's own metric estimate (Mentra: ~30% short against counter and eye height).
    extra = {**extra, "up": [0.0, 1.0, 0.0], "up_source": up_source,
             "scale_source": "arkit" if arkit else "da3_estimate",
             "level_rotation": np.round(level, 6).tolist()}
    ply_path = root / "scene.ply"
    write_binary_ply(ply_path, points, colors)
    web_splat_path = root / "scene.splat"
    write_web_splat(splat_path, web_splat_path)
    compact_report = None
    if option(request, "compact_splat", "SPATIAL_COMPACT_SPLAT", True):  # on since 2026-11-09: 6x smaller, 57 dB match  # scene.spz next to the full PLY (compact.py)
        try:  # never fails the job: the error is recorded instead
            compact_report = compact.write_spz(splat_path, root / "scene.spz", keep_sh=option(request, "compact_splat_sh", "SPATIAL_COMPACT_SPLAT_SH", True),
                                               antialiased=bool(refinement and refinement.get("rasterize_mode") == "antialiased"))
        except Exception as error:
            compact_report = {"error": f"{type(error).__name__}: {error}"}
    spz = compact_report is not None and "error" not in compact_report
    extrinsics, intrinsics = np.asarray(extrinsics), np.asarray(intrinsics)
    image_shape = tuple(int(value) for value in image_shape)
    initial_viewer_camera = viewer_camera(extrinsics, intrinsics, image_shape)
    detail_files = {}
    if detail_inputs is not None and detail_options(request)["enabled"]:
        status("running", 95, "fusing a detail mesh from the fitted splat's depth (CPU)")
        try:  # a failed detail mesh never fails the job: the error is recorded instead
            extra = {**extra, "detail_mesh": build_detail(root, splat_path, extrinsics, intrinsics, image_shape, points,
                                                          level, detail_options(request), **detail_inputs)}
            files = extra["detail_mesh"]["files"]
            detail_files = {key: files[name] for key, name in (("detail_mesh", "mesh_ply"), ("detail_glb", "glb"),
                                                               ("detail_points", "points")) if files.get(name)}
        except Exception as error:
            extra = {**extra, "detail_mesh": {"error": f"{type(error).__name__}: {error}"}}
    metadata = {
        "schema": "spatial-atlas.reconstruction.v1",
        "job_id": JOB_ID,
        "model": model_id,
        "input_count": input_count,
        "point_count": int(len(points)),
        "splat_count": int(refinement["optimized_gaussians"]) if refinement else None,
        "confidence_percentile": float(request.get("confidence_percentile", 50.0)),
        "gaussian_refinement": refinement,
        "gaussian_refinement_error": refinement_error,
        **({"compact_splat": compact_report} if compact_report is not None else {}),
        "artifacts": {
            "splat": "scene.splat",
            "splat_ply": "scene-splat.ply",
            **({"spz": "scene.spz"} if spz else {}),
            "pointcloud": "scene.ply",
            "cinematic": "cinematic.mp4" if cinematic_path else None,
            "glb": "scene.glb" if glb_path else None,
            **({"compare": "compare.mp4"} if compare_path else {}),
            **({"walk_path": "walk_path.json"} if (root / "walk_path.json").exists() else {}),
            **({"wallfill_synthetic": "scene-splat-wallfill.ply"} if (root / "scene-splat-wallfill.ply").exists() else {}),
            **detail_files,
        },
        "image_shape": list(image_shape),
        "extrinsic": extrinsics.tolist(),
        "intrinsic": intrinsics.tolist(),
        "viewer_camera": initial_viewer_camera,
        **extra,
    }
    if gpu_slot_report:
        metadata["gpu_slot"] = gpu_slot_timings()
    metadata["hardware"] = hardware.report(hardware_profile, request, hardware_used)
    bucket.blob(f"{PREFIX}/scene.ply").upload_from_filename(
        ply_path, content_type="application/octet-stream"
    )
    bucket.blob(f"{PREFIX}/scene-splat.ply").upload_from_filename(
        splat_path, content_type="application/octet-stream"
    )
    if splat_path != raw_splat_path:
        bucket.blob(f"{PREFIX}/scene-splat-raw.ply").upload_from_filename(
            raw_splat_path, content_type="application/octet-stream"
        )
    bucket.blob(f"{PREFIX}/scene.splat").upload_from_filename(
        web_splat_path, content_type="application/octet-stream"
    )
    if spz:
        bucket.blob(f"{PREFIX}/scene.spz").upload_from_filename(root / "scene.spz", content_type="application/octet-stream")
    if cinematic_path:
        bucket.blob(f"{PREFIX}/cinematic.mp4").upload_from_filename(
            cinematic_path, content_type="video/mp4"
        )
    if glb_path:
        bucket.blob(f"{PREFIX}/scene.glb").upload_from_filename(
            glb_path, content_type="model/gltf-binary"
        )
    if compare_path:
        bucket.blob(f"{PREFIX}/compare.mp4").upload_from_filename(compare_path, content_type="video/mp4")
    if "wallfill_synthetic" in metadata["artifacts"]:  # synthetic: its own file, never part of scene-splat.ply
        bucket.blob(f"{PREFIX}/scene-splat-wallfill.ply").upload_from_filename(root / "scene-splat-wallfill.ply",
                                                                             content_type="application/octet-stream")
    if "walk_path" in metadata["artifacts"]:
        bucket.blob(f"{PREFIX}/walk_path.json").upload_from_filename(root / "walk_path.json", content_type="application/json")
    for name in detail_files.values():
        bucket.blob(f"{PREFIX}/{name}").upload_from_filename(
            root / "detail" / name, content_type="model/gltf-binary" if name.endswith(".glb") else "application/octet-stream")
    upload_json("reconstruction.json", metadata)
    message = "Gaussian world and cinematic render complete"
    verdict = {key: extra[key] for key in ("quality", "quality_reasons") if key in extra}
    if verdict and (verdict["quality"] != "good" or verdict["quality_reasons"]):  # never report a capture's success silently
        message += f"; quality {verdict['quality']}: " + "; ".join(verdict["quality_reasons"])
    status(
        "complete", 100, message,
        point_count=len(points), splat_count=metadata["splat_count"], output_format="splat",
        artifacts=metadata["artifacts"], viewer_camera=initial_viewer_camera, **verdict,
    )


def main() -> None:
    request = hardware.apply_profile(json.loads(bucket.blob(f"{PREFIX}/request.json").download_as_text()))  # "profile": its defaults
    job_request.update(request)
    hardware_profile.update(hardware.profile(request))  # nvidia-smi until gpu_slot reads the card itself
    status("running", 5, "downloading input images")
    with tempfile.TemporaryDirectory(prefix="spatial-atlas-") as temp:
        root = Path(temp)
        image_paths = []
        for index, url in enumerate(request["image_urls"]):
            path = root / f"input-{index:04d}.jpg"
            download(url, path)
            upright(path)
            image_paths.append(str(path))
        # Capture jobs (local/capture_import.py) bring cameras, LiDAR depth and frames held out of
        # the fit to score it; photo uploads have none of these and run exactly as before.
        views = image_paths
        depths = read_lidar(request, root, len(views))
        holdout = sorted({i for i in request.get("holdout_views") or () if isinstance(i, int) and 0 <= i < len(views)}
                         if request.get("extrinsics") else ())
        holdout = holdout if len(holdout) < len(views) else []
        train = [index for index in range(len(views)) if index not in holdout]
        if request.get("geometry") == "lidar":
            world = lidar_world(request, root, views, depths, train)
            verdict, compare_path = judge(request, root, views, depths, train, holdout, world["splat_path"],
                                          int(request.get("eval_max_side") or world["max_side"]),  # fixed: comparable scores
                                          world["refinement_error"], world["extrinsics"],
                                          world["options"], exposure=(world["refinement"] or {}).get("exposure"),
                                          masks=world["people"] if any(mask is not None for mask in world["people"]) else None)
            world["extra"].update(geometry="lidar", depth_source=request.get("depth_source"),
                                  capture=request.get("capture_report"), **verdict)
            world["detail_inputs"] = {  # ARKit world: held-out cameras as judge() scored them, LiDAR for every view
                "k_offset": 0.5 if world["options"]["k_center_fix"] else 0.0,
                "max_side": world["max_side"], "antialiased": world["options"]["antialiased"] and world["refinement"] is not None,
                "train_depths": [depths[i] for i in train],
                "holdout": (held_out_cameras(request["extrinsics"], view_times(request, len(views)), train, holdout, world["extrinsics"],
                                             world["options"]["holdout_pose_interp"])[0], np.asarray(request["intrinsics"], np.float32)[holdout],
                            world["image_shape"], [depths[i] for i in holdout]) if holdout else None}
            return publish(request, root, compare_path=compare_path, **world)

        photo = photo_options(request)  # the DA3 path's options: a LiDAR request never reads them
        if photo["holdout_every"] and not request.get("extrinsics"):
            # Photo jobs: every k-th image only scores the result. It still gets a camera (DA3's or
            # SfM's) but never seeds or fits the splat.
            holdout = holdout_split(len(views), photo["holdout_every"])
            train = [index for index in range(len(views)) if index not in holdout]
        arkit = bool(request.get("extrinsics"))  # ARKit cameras: their world is gravity-level and metric
        npu_masks = read_masks(request, root, len(views))
        raw_views, raw_masks = views, npu_masks  # held-out frames are scored as captured, even after undistortion
        sfm, sfm_report = None, None
        if photo["pose_source"] == "sfm" and not arkit:
            status("running", 10, "solving cameras and the lens from the images (structure-from-motion, CPU)")
            try:
                sfm = sfm_cameras(views, root, photo["sfm_min_registered"])
            except Exception as error:  # DA3 estimates the cameras instead: every option as if pose_source were da3
                sfm_report = {"fallback": f"DA3 cameras used: {type(error).__name__}: {error}", "stage": "da3",
                              **({"stages": error.sfm_stages} if hasattr(error, "sfm_stages") else {})}
                photo = photo_options({**request, "pose_source": "da3"})
        if sfm:
            posed = set(sfm["registered"])
            sfm_report = {**sfm["report"], "unposed_train_views": [i for i in train if i not in posed],
                          "unposed_holdout_views": [i for i in holdout if i not in posed]}
            train, holdout = [i for i in train if i in posed], [i for i in holdout if i in posed]
            views = sfm["views"]  # undistorted pinhole images from here on, masks with them
            npu_masks = [None if mask is None else undistort_mask(mask, sfm["maps"], sfm["raw_size"]) for mask in npu_masks]

        device, low_vram, vram_gb = gpu_slot(20)  # downloads, masks and SfM ran on the CPU, outside the GPU slot
        status("running", 20, "loading the Gaussian world model")
        model_id = da3_model(request)
        model = DepthAnything3.from_pretrained(model_id)
        if not hasattr(model.model, "da3_metric"):  # Gaussian head and metric branch: the photo path needs both
            raise ValueError(f"da3_model {model_id} has no metric / Gaussian branch; the photo path needs the nested model")
        if low_vram:
            # DA3 runs its ViT backbones under autocast, which already rounds every Linear/Conv
            # weight to this dtype for each matmul (api.py forward). Storing them in it gives the
            # same numbers, halves 5.8 GB of fp32 weights and drops autocast's cached copies.
            # Norms, layer scales, the camera encoder and all heads run in fp32 and stay fp32.
            half = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
            for branch in (model.model.da3, model.model.da3_metric):
                for module in branch.backbone.modules():
                    if isinstance(module, (torch.nn.Linear, torch.nn.Conv2d)):
                        module.to(half)
            # ponytail: DA3's heads decode 8 frames per chunk (~3 GB of fp32 maps at 504 px); one
            # frame gives the same per-frame convs, slower. Re-check the kwarg when DA3's pin moves.
            for head in (model.model.da3.head, model.model.da3.gs_head, model.model.da3_metric.head):
                head.forward = functools.partial(head.forward, chunk_size=1)
            # gsplat JIT-builds its kernels with these archs; matching worker-bootstrap.sh reuses its build.
            os.environ.setdefault("TORCH_CUDA_ARCH_LIST", "8.0;8.6;12.0")
        model = model.to(device=torch.device(device)).eval()

        status("running", 38, "estimating cameras, depth, and Gaussian appearance")
        export_dir = root / "exports"
        export_dir.mkdir()
        # DA3's views: held-out frames need its cameras unless SfM posed them (they never seed or fit),
        # then as many fitted frames as the card takes, evenly spaced (da3_budget). With SfM cameras
        # every registered frame is fitted all the same; DA3 only seeds.
        must = holdout if not arkit and sfm is None else []
        pool = list(train)
        with Image.open(views[(pool or must)[0]]) as first:
            aspect = min(first.size) / max(first.size)
        process_res, keep = da3_budget(len(must) + len(pool), aspect, low_vram, vram_gb,
                                       photo["da3_process_res"], photo["da3_max_views"])
        if len(must) + len(pool) > keep:
            pool = [pool[i] for i in np.linspace(0, len(pool) - 1, max(1, keep - len(must))).round().astype(int)]
        da3_views = sorted(must + pool)
        image_paths = [views[i] for i in da3_views]
        supplied_extrinsics = np.asarray(request["extrinsics"], dtype=np.float32)[da3_views] if arkit else None
        supplied_intrinsics = np.asarray(request["intrinsics"], dtype=np.float32)[da3_views] if request.get("intrinsics") else None
        if supplied_intrinsics is not None and option(request, "k_center_fix", "SPATIAL_K_CENTER_FIX", False):
            supplied_intrinsics[:, :2, 2] += 0.5  # capture K (centres at integers) to DA3's +0.5
        da3_extrinsics, da3_intrinsics = supplied_extrinsics, supplied_intrinsics
        if sfm:
            da3_extrinsics = np.tile(np.eye(4, dtype=np.float32), (len(da3_views), 1, 1))
            da3_extrinsics[:, :3, :4] = sfm["w2c"][da3_views]
            da3_intrinsics = np.repeat(sfm["K"][None], len(da3_views), axis=0)
        gs_seeds = photo["seed_source"] != "depth_points"
        own = {}  # DA3's own predicted cameras (its depth's frame), which it swaps for the supplied ones (api.py)
        if sfm:
            align = model._align_to_input_extrinsics_intrinsics

            def keep_own(extrinsics, intrinsics, prediction, *args, **kwargs):
                own["w2c"] = np.asarray(prediction.extrinsics, np.float64)[:, :3, :4].copy()
                return align(extrinsics, intrinsics, prediction, *args, **kwargs)

            model._align_to_input_extrinsics_intrinsics = keep_own
        prediction = model.inference(
            image_paths,
            extrinsics=da3_extrinsics,
            intrinsics=da3_intrinsics,
            # SfM cameras carry no scale: DA3 keeps its metric depth and moves them into its world instead.
            align_to_input_ext_scale=sfm is None,
            infer_gs=gs_seeds,
            ref_view_strategy="saddle_balanced",
            process_res=process_res,
            export_dir=None,
        )
        cameras, held_cameras = None, None
        if sfm:  # every frame's SfM camera, moved into DA3's metric world the way DA3 moved its own views
            prediction.extrinsics = np.asarray(prediction.extrinsics, np.float32)[:, :3, :4]
            scale, turn, shift = sim3_between(da3_extrinsics, prediction.extrinsics)
            cameras = move_cameras(sfm["w2c"], scale, turn, shift).astype(np.float32)
            miss = float(np.abs(cameras[da3_views] - prediction.extrinsics).max())
            # True by DA3's construction (one Umeyama Sim3 of the supplied cameras): this guards that contract.
            assert miss <= 1e-3 * max(1.0, float(np.abs(prediction.extrinsics).max())), \
                f"DA3 did not move the SfM cameras by one similarity (off by {miss})"
            sfm_report["sim3_to_da3_metric"] = {"scale": round(scale, 6), "rotation": np.round(turn, 6).tolist(),
                                                "translation": np.round(shift, 6).tolist(), "max_camera_residual": miss}
            if own:  # DA3's depth sits in its own cameras; seeds and votes back-project it through the SfM ones
                rotation = np.einsum("nij,nkj->nik", own["w2c"][:, :, :3], prediction.extrinsics[:, :, :3])
                degrees = np.degrees(np.arccos(np.clip((np.trace(rotation, axis1=1, axis2=2) - 1) / 2, -1.0, 1.0)))
                gap = np.linalg.norm(-np.einsum("nji,nj->ni", own["w2c"][:, :, :3], own["w2c"][:, :, 3])
                                     + np.einsum("nji,nj->ni", prediction.extrinsics[:, :, :3], prediction.extrinsics[:, :, 3]), axis=1)
                sfm_report["da3_pose_agreement"] = {
                    "about": "per DA3 view: DA3's own camera vs the SfM camera after DA3's Sim3 (degrees, DA3-metric metres)",
                    "rotation_deg": {"median": round(float(np.median(degrees)), 4), "max": round(float(degrees.max()), 4)},
                    "centre_m": {"median": round(float(np.median(gap)), 4), "max": round(float(gap.max()), 4)},
                    "per_view": [[view, round(float(d), 3), round(float(g), 4)] for view, d, g in zip(da3_views, degrees, gap)]}
        if must:  # DA3 posed the held-out frames: keep their cameras, drop their pixels and Gaussians
            position = {view: n for n, view in enumerate(da3_views)}
            with Image.open(views[must[0]]) as first:
                native_hw = first.size[::-1]
            held = [position[i] for i in must]
            held_cameras = (np.asarray(prediction.extrinsics, np.float32)[held][:, :3, :4],
                            native_intrinsics(np.asarray(prediction.intrinsics)[held], prediction.depth.shape[1:], native_hw))
            keep_views(prediction, [position[i] for i in pool])
            image_paths = [views[i] for i in pool]
        if sfm is None:
            train = pool  # DA3's cameras: only the views DA3 saw can be fitted
        # DA3's K (supplied and rescaled by it, or its own: cx = W / 2) puts pixel centres at +0.5; the
        # numpy geometry below puts them at integers. Read as-is, every back-projected pixel sat half a
        # DA3 pixel off (~2.3 native px at 280 px), in each view's own direction. gsplat keeps DA3's K.
        k_int = np.asarray(prediction.intrinsics, np.float64).copy()
        k_int[:, :2, 2] -= 0.5
        # DA3's inference() appends its own gs_video export whenever Gaussians are exported (api.py),
        # rendering hundreds of views with the model still on the card: on 8 GB that thrashes for
        # minutes or dies in cuDNN. Export only the GLB and the Gaussian PLY; the cinematic renders the
        # fitted splat later (level_flythrough).
        from depth_anything_3.utils.export import export as da3_export

        da3_export(prediction, "glb-gs_ply" if gs_seeds else "glb", str(export_dir),
                   glb={"conf_thresh_percentile": float(request.get("confidence_percentile", 50.0)),
                        "num_max_points": int(request["max_points"]), "show_cameras": False},
                   gs_ply={"gs_views_interval": 1})
        seed_sim3 = None
        if photo["seed_source"] == "da3_gs_aligned":  # before the GPU Gaussians are let go
            means = prediction.gaussians.means[0].float().reshape(*prediction.depth.shape, 3).cpu().numpy()
            seed_sim3 = gaussian_sim3(means, prediction.depth, prediction.extrinsics, k_int)
            del means
        if low_vram:
            # The refiner needs the card; nothing below uses the network or DA3's GPU Gaussians.
            del model
            prediction.gaussians = None
            torch.cuda.empty_cache()
        status("running", 72, "cleaning geometry and packaging the world")
        points = np.concatenate([
            unproject(depth, extrinsic, intrinsic)
            for depth, extrinsic, intrinsic in zip(prediction.depth, prediction.extrinsics, k_int)
        ], axis=0).astype(np.float32)
        confidence = prediction.conf.reshape(-1)
        colors = prediction.processed_images.reshape(-1, 3).astype(np.uint8)
        finite_confidence = confidence[np.isfinite(confidence)]
        threshold = np.percentile(
            finite_confidence, float(request.get("confidence_percentile", 50.0))
        )
        # Moving arms, opened doors and the bottle in hand are baked into a still world otherwise:
        # every pixel whose point other views saw straight through leaves the cloud, the seed
        # Gaussians and the fit's loss.
        trusted = np.isfinite(prediction.conf) & (prediction.conf >= threshold)
        people = np.stack([widen(resize_mask(npu_masks[i], prediction.depth.shape[1:])) if npu_masks[i] is not None
                           else np.zeros(prediction.depth.shape[1:], bool) for i in pool])
        trusted &= ~people  # a person is not evidence about the room
        moved, agreed_depth, transient_detail = np.zeros(np.shape(prediction.depth), bool), prediction.depth, {}
        if TRANSIENT_FILTER and len(prediction.depth) >= 3:
            status("running", 74, "filtering out content that moved during the capture")
            moved, agreed_depth, transient_detail = moving_content(prediction.depth, prediction.extrinsics, k_int, trusted)
        geometric = moved.copy()
        moved |= people
        valid = (np.isfinite(points).all(axis=1) & np.isfinite(confidence) & (confidence >= threshold)
                 & ~moved.reshape(-1))
        seed_xyz = seed_rgb = None
        if photo["seed_source"] == "depth_points":  # the cloud's pixels, on DA3's per-view consensus scale
            seed_xyz = np.concatenate([unproject(depth, extrinsic, intrinsic) for depth, extrinsic, intrinsic
                                       in zip(agreed_depth, prediction.extrinsics, k_int)]).astype(np.float32)
            usable = valid & np.isfinite(seed_xyz).all(axis=1)
            seed_xyz, seed_rgb = seed_xyz[usable], colors[usable]
        points, colors = points[valid], colors[valid]
        # LiDAR on the DA3 path (a capture sent with geometry "da3"): DA3 was aligned to the supplied
        # ARKit cameras (align_to_input_ext_scale keeps them and rescales its depth), so its world is
        # ARKit's metric world and measured points drop straight in.
        lidar_depths = [depths[i] for i in pool]
        lidar_k = [(request.get("depth_intrinsics") or [None] * len(views))[i] for i in pool]
        lidar_xyz, lidar_rgb, ratios = np.zeros((0, 3), np.float32), np.zeros((0, 3), np.uint8), None
        if supplied_extrinsics is not None and any(depth is not None for depth in lidar_depths):
            lidar_xyz, lidar_rgb = lidar_cloud(lidar_depths, supplied_extrinsics, lidar_k, image_paths, lidar_limit(request))
            ratios = depth_scale_ratios(lidar_depths, supplied_extrinsics, lidar_k, prediction, k_int)
        max_points = int(request["max_points"]) - len(lidar_xyz)
        if len(points) > max_points:
            rng = np.random.default_rng(0)
            selected = rng.choice(len(points), max_points, replace=False)
            points, colors = points[selected], colors[selected]
        points, colors = np.concatenate([points, lidar_xyz]), np.concatenate([colors, lidar_rgb])
        if not len(points):
            raise RuntimeError("no points passed the confidence threshold")

        status("running", 84, "uploading splat and cinematic outputs")
        exported = [path for path in export_dir.rglob("*") if path.is_file()]
        glb_candidates = [path for path in exported if path.suffix.lower() in {".glb", ".gltf"}]
        seeding = {"source": photo["seed_source"]}
        if seed_xyz is not None:  # like the LiDAR path's seeds: round, opacity 0.5, sized from neighbours
            limit = int(request.get("gaussian_max_gaussians", 500_000))
            if len(seed_xyz) > limit:  # ponytail: an even random cut; voxel-fuse like seed_cloud() if coverage gets patchy
                pick = np.sort(np.random.default_rng(0).choice(len(seed_xyz), limit, replace=False))
                seed_xyz, seed_rgb = seed_xyz[pick], seed_rgb[pick]
            if not len(seed_xyz):
                raise RuntimeError("no depth pixel passed the confidence threshold to seed the fit")
            raw_splat_path = root / "scene-splat-seed.ply"
            PlyData([PlyElement.describe(seed_rows(seed_xyz, seed_rgb), "vertex")], text=False).write(raw_splat_path)
            seeding["seeds"] = int(len(seed_xyz))
        else:
            splat_candidates = [
                path for path in exported
                if path.suffix.lower() == ".ply" and ("gs" in path.name.lower() or "splat" in path.name.lower())
            ]
            if not splat_candidates:
                splat_candidates = [path for path in exported if path.suffix.lower() == ".ply"]
            if not splat_candidates:
                raise RuntimeError("Gaussian export completed without a splat artifact")
            raw_splat_path = max(splat_candidates, key=lambda path: path.stat().st_size)
            if seed_sim3 is not None:
                aligned_path = root / "scene-splat-aligned.ply"
                align_gaussian_ply(raw_splat_path, aligned_path, *seed_sim3[:3])
                raw_splat_path = aligned_path
                seeding["sim3_to_cameras"] = {
                    "scale": round(seed_sim3[0], 6),
                    "rotation_deg": round(math.degrees(math.acos(max(-1.0, min(1.0, (np.trace(seed_sim3[1]) - 1) / 2)))), 4),
                    "translation": np.round(seed_sim3[2], 6).tolist(), "median_residual": round(seed_sim3[3], 6)}
        splat_path = raw_splat_path
        refinement = None
        refinement_error = None
        max_side, max_total_gaussians = fit_budget(request, low_vram, vram_gb)
        options = fit_options(request)
        published_extrinsics = cameras[train] if sfm else prediction.extrinsics
        transient_report = {"filter": TRANSIENT_FILTER, "pixels": int(moved.sum()),
                            "pixel_fraction": round(float(moved.mean()), 4) if moved.size else 0.0, **transient_detail,
                            "geometric_fraction": round(float(geometric.mean()), 4) if geometric.size else 0.0,
                            "npu_person_fraction": round(float(people.mean()), 4) if people.size else 0.0,
                            "npu_masked_views": int(sum(mask is not None for mask in npu_masks))}
        if moved.any() and seed_xyz is None:  # depth-point seeds already leave moved pixels out
            static_path = root / "scene-splat-static.ply"
            transient_report["seed_gaussians_dropped"] = drop_transient_gaussians(
                raw_splat_path, static_path, agreed_depth, prediction.extrinsics, k_int, trusted,
                tol=transient_detail.get("tolerance", TRANSIENT_TOL), people=people if people.any() else None)
            splat_path = static_path
        if request.get("optimize_gaussians", False):
            status("running", 78, "optimizing one coherent Gaussian scene")
            optimized_path = root / "scene-splat-optimized.ply"
            try:
                refinement_images = prediction.processed_images
                refinement_intrinsics = prediction.intrinsics
                refinement_extrinsics = prediction.extrinsics
                fit_masks = [dilate(mask) for mask in moved] if moved.any() else None
                fit_depths, fit_depth_weight, fit_depth_end = (lidar_depths if ratios is not None else None), DEPTH_LOSS_WEIGHT, None
                position = {view: n for n, view in enumerate(pool)}  # fitted view -> its DA3 view, if it had one
                if photo["da3_depth_weight"] > 0 and ratios is None:  # DA3's depth as a soft prior, decaying to a tenth
                    fit_depths = [np.where(trusted[position[i]] & ~moved[position[i]], agreed_depth[position[i]], 0.0)
                                  if i in position else None for i in train]
                    fit_depth_weight, fit_depth_end = photo["da3_depth_weight"], 0.1 * photo["da3_depth_weight"]
                if sfm:  # every registered frame, undistorted, at its SfM camera; masks follow each view
                    refinement_images = [np.asarray(Image.open(views[i]).convert("RGB")) for i in train]
                    refinement_intrinsics = np.repeat(sfm["K"][None], len(train), axis=0)
                    refinement_extrinsics = cameras[train]
                    fit_masks = [dilate(moved[position[i]]) if i in position
                                 else None if npu_masks[i] is None else widen(npu_masks[i]) for i in train]
                    fit_masks = fit_masks if any(mask is not None and mask.any() for mask in fit_masks) else None
                elif request.get("gaussian_use_original_images", False):
                    native_images = [np.asarray(Image.open(path).convert("RGB")) for path in image_paths]
                    native_shapes = {(image.shape[0], image.shape[1]) for image in native_images}
                    if len(native_shapes) != 1:
                        raise ValueError("original-image refinement requires equal input dimensions")
                    refinement_images = np.stack(native_images)
                    native_height, native_width = refinement_images.shape[1:3]
                    processed_height, processed_width = prediction.processed_images.shape[1:3]
                    refinement_intrinsics = np.asarray(prediction.intrinsics, dtype=np.float32).copy()
                    refinement_intrinsics[:, 0, :] *= native_width / processed_width
                    refinement_intrinsics[:, 1, :] *= native_height / processed_height
                refinement = refine_gaussians(
                    splat_path,
                    optimized_path,
                    refinement_images,
                    refinement_extrinsics,
                    refinement_intrinsics,
                    iterations=int(request.get("optimization_steps", 600)),
                    max_side=max_side,
                    max_gaussians=int(request.get("gaussian_max_gaussians", 500_000)),
                    max_total_gaussians=max_total_gaussians,
                    # Depth maps cover each image's whole field of view, which DA3's resize keeps.
                    depths=fit_depths,
                    depth_weight=fit_depth_weight,
                    depth_weight_end=fit_depth_end,
                    extra_points=lidar_xyz,
                    extra_colors=lidar_rgb,
                    densify=options["densify"], antialiased=options["antialiased"],
                    sh_degree=options["sh_degree"], appearance=options["appearance"],
                    pose_refine=options["pose_refine"],
                    masks=fit_masks,
                    min_opacity=photo["export_min_opacity"],
                    opacity_reg=options["opacity_reg"], binary_reg=options["binary_reg"],
                    **{key: options[key] for key in FIT_MEMORY_OPTIONS},
                    # Per-frame auto-exposure / white balance (Mentra glasses: ~1 fps, auto-exposure), on
                    # capture time (view_timestamps, else request order); train is the images' order here.
                    exposure_knot_frames=options["exposure_knot_frames"], times=[view_times(request, len(views))[i] for i in train],
                    on_progress=fit_progress(78, 84),
                )
                fitted = refinement.pop("refined_extrinsics")  # the fit's cameras, nudged to agree with the splat
                if options["pose_refine"]:
                    published_extrinsics = np.asarray(fitted, np.float32)[:, :3, :4]
                splat_path = optimized_path
            except Exception as error:
                refinement_error = f"{type(error).__name__}: {error}"
        glb_path = max(glb_candidates, key=lambda path: path.stat().st_size) if glb_candidates else None
        cinematic_path, cinematic_error, flight = root / "cinematic-hd.mp4", None, None
        try:
            # The level publish() will use: ARKit cameras are already gravity-level.
            level = np.eye(3) if arkit else level_rotation(published_extrinsics, points)[0]
            flight = level_flythrough(splat_path, cinematic_path, published_extrinsics, points,
                                      options["antialiased"] and refinement is not None, level,
                                      cinematic_options(request))
        except Exception as error:
            cinematic_path, cinematic_error = None, f"{type(error).__name__}: {error}"
        applied = ("densify", "appearance", "antialiased", "sh_degree", "pose_refine", "opacity_reg", "binary_reg",
                   "exposure_knot_frames")
        extra = {"transient": transient_report, "flythrough": flight, "cinematic_error": cinematic_error,
                 "fit_options": {key: options[key] for key in applied} if refinement else None,
                 # Provenance: which images (request order) the published cameras are, and how they were made.
                 "photo_options": photo,
                 "pose_source": (request.get("pose_source") or "arkit") if arkit else "sfm" if sfm else "da3",
                 "fitted_views": train, "da3_views": da3_views, "da3_process_res": process_res, "seeding": seeding,
                 **({"sfm": sfm_report} if sfm_report else {})}
        if sfm and holdout:  # SfM posed the held-out frames too: publish their cameras (Mentra head poses), in
            # holdout_extrinsic_views order (request image indices); intrinsic = the one SfM K. Not pose-refined.
            extra |= {"holdout_extrinsic": cameras[holdout].tolist(), "holdout_extrinsic_views": list(holdout)}
        if ratios is not None:
            measured = [ratio for ratio in ratios if ratio is not None]
            extra |= {"depth_views_used": len(measured), "lidar_points_added": int(len(lidar_xyz)),
                     "depth_scale_ratio": {"per_view": ratios, **({"median": float(np.median(measured)),
                                           "min": min(measured), "max": max(measured)} if measured else {})},
                     "depth_loss_weight": DEPTH_LOSS_WEIGHT if refinement else 0.0}
        elif photo["da3_depth_weight"] > 0:  # start and end of its cosine decay
            extra["da3_depth_loss_weight"] = [photo["da3_depth_weight"], 0.1 * photo["da3_depth_weight"]] if refinement else 0.0
        unscored = (sfm_report or {}).get("unposed_holdout_views")  # SfM could not pose them: no camera to score
        if (holdout or unscored) and not arkit:  # what a held-out frame did and did not touch, for reading its score
            extra["holdout_protocol"] = (
                f"one image in {photo['holdout_every']} held out; " + (
                    "posed by SfM together with every other image (standard every-k-th protocol), never seen by DA3"
                    if sfm else
                    "posed by DA3 in one batch with the fitted images: it shaped their DA3 cameras, depth and depth "
                    "confidence (which pixels seed and count as transient evidence), the GS-head Gaussians they seed "
                    "from and the batch's one metric scale, before its own pixels and Gaussians were dropped")
                + "; never seeded, fitted or used for the transient filter; scored on the frame as captured at "
                f"eval_max_side {photo['eval_max_side']}"
                + (f"; held-out views {unscored} were not registered by SfM and are not scored" if unscored else ""))
        # Photo jobs are scored like captures once they have cameras for their held-out frames.
        eval_cameras = None
        if sfm:
            eval_cameras = (cameras, np.repeat(sfm["K"][None], len(views), axis=0))
        elif held_cameras is not None:
            with Image.open(views[train[0]]) as first:
                native_hw = first.size[::-1]
            eval_extrinsics = np.zeros((len(views), 3, 4), np.float32)
            eval_intrinsics = np.tile(np.eye(3, dtype=np.float32), (len(views), 1, 1))
            eval_extrinsics[train] = np.asarray(prediction.extrinsics, np.float32)[:, :3, :4]
            eval_intrinsics[train] = native_intrinsics(prediction.intrinsics, prediction.depth.shape[1:], native_hw)
            eval_extrinsics[holdout], eval_intrinsics[holdout] = held_cameras
            eval_cameras = (eval_extrinsics, eval_intrinsics)
        # Every variant is scored the same way: against the frame as captured (an SfM render is warped
        # back through the lens), at eval_max_side, whatever size and images the fit used.
        eval_masks = [None if mask is None else widen(mask) for mask in raw_masks] if any(m is not None for m in raw_masks) else None
        verdict, compare_path = judge(request, root, raw_views, depths, train, holdout, splat_path, photo["eval_max_side"],
                                      refinement_error, published_extrinsics if refinement and options["pose_refine"] else None,
                                      cameras=eval_cameras, masks=eval_masks, lens=sfm["lens"] if sfm else None,
                                      exposure=(refinement or {}).get("exposure"))  # held-out gains from training knots only
        notes = [f"pose_source sfm fell back: {sfm_report['fallback']}"] if (sfm_report or {}).get("fallback") else []
        if unscored:
            notes.append(f"held-out views {unscored} were not registered by SfM and are not scored: compare this "
                         "score only with runs that scored the same views")
        if verdict and notes:  # listed, like a drift warning; the score itself sets the quality
            verdict["quality_reasons"] = verdict["quality_reasons"] + notes
        if verdict or ratios is not None:
            extra.update(geometry="da3", depth_source=request.get("depth_source"),
                         capture=request.get("capture_report"), **verdict)
        publish(
            request, root, model_id=model_id, input_count=len(train), points=points, colors=colors,
            splat_path=splat_path, raw_splat_path=raw_splat_path, cinematic_path=cinematic_path, glb_path=glb_path,
            extrinsics=published_extrinsics,
            intrinsics=np.repeat(sfm["K"][None], len(train), axis=0) if sfm else prediction.intrinsics,
            image_shape=(sfm["size"][1], sfm["size"][0]) if sfm else prediction.depth.shape[-2:],
            refinement=refinement, refinement_error=refinement_error,
            extra=extra, compare_path=compare_path, arkit_world=arkit,
            detail_inputs={"max_side": max_side, "antialiased": options["antialiased"] and refinement is not None,
                           "train_depths": [depths[i] for i in train],
                           # held-out frames only score the detail mesh: their cameras (DA3's world, levelled in publish)
                           "holdout": (eval_cameras[0][holdout], eval_cameras[1][holdout],
                                       (sfm["size"][1], sfm["size"][0]) if sfm else native_hw, [depths[i] for i in holdout])
                           if eval_cameras is not None and holdout else None},
        )


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        status("error", 100, f"{type(error).__name__}: {error}")
        raise
