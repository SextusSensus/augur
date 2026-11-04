from __future__ import annotations

import functools
import json
import math
import os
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

from gaussian_refiner import evaluate_views, refine_gaussians, render_video, seed_rows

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
LIDAR_VOXEL_M = float(os.environ.get("SPATIAL_LIDAR_VOXEL_M", 0.02))
DEPTH_LOSS_WEIGHT = float(os.environ.get("SPATIAL_DEPTH_LOSS_WEIGHT", 0.5))  # x L1 of inverse depth (1/m)
MIN_HOLDOUT_PSNR = float(os.environ.get("SPATIAL_MIN_HOLDOUT_PSNR", 18.0))
DRIFT_WINDOWS = int(os.environ.get("SPATIAL_DRIFT_WINDOWS", 6))
DRIFT_WARN_RATIO = float(os.environ.get("SPATIAL_DRIFT_WARN_RATIO", 2.0))
DRIFT_MIN_M = float(os.environ.get("SPATIAL_DRIFT_MIN_M", 0.05))  # a late residual under this is not drift worth flagging
FLYTHROUGH_FRAMES = int(os.environ.get("SPATIAL_FLYTHROUGH_FRAMES", 450))  # 15 s at 30 fps
FLYTHROUGH_HFOV_DEG = float(os.environ.get("SPATIAL_FLYTHROUGH_HFOV_DEG", 75))
FLYTHROUGH_CLEARANCE_M = float(os.environ.get("SPATIAL_FLYTHROUGH_CLEARANCE_M", 0.3))
FLYTHROUGH_MIN_COVERAGE = float(os.environ.get("SPATIAL_FLYTHROUGH_MIN_COVERAGE", 0.85))


def option(request: dict, key: str, env: str, default):
    """LiDAR fit option: the request field, else the env knob, else the default, cast to its type."""
    value = request.get(key, os.environ.get(env))
    if value is None:
        return default
    if isinstance(default, bool):
        return value if isinstance(value, bool) else str(value).strip().lower() in ("1", "true", "yes", "on")
    return type(default)(value)


def fit_options(request: dict) -> dict:
    """The LiDAR path's ablatable fit options (local/CAPTURE_DEPTH.md, "Fit options")."""
    weight = option(request, "depth_loss_weight", "SPATIAL_DEPTH_LOSS_WEIGHT", DEPTH_LOSS_WEIGHT)
    return {"densify": option(request, "densify", "SPATIAL_DENSIFY", "default"),
            "appearance": option(request, "appearance", "SPATIAL_APPEARANCE", False),
            "pose_refine": option(request, "pose_refine", "SPATIAL_POSE_REFINE", False),
            "antialiased": option(request, "antialiased", "SPATIAL_ANTIALIASED", False),
            "sh_degree": min(1, max(0, option(request, "sh_degree", "SPATIAL_SH_DEGREE", 0))),
            "depth_weight": weight,
            "depth_weight_end": option(request, "depth_loss_weight_end", "SPATIAL_DEPTH_LOSS_WEIGHT_END", weight),
            "eval_pose_steps": option(request, "eval_pose_steps", "SPATIAL_EVAL_POSE_STEPS", 0)}

client = storage.Client(project=PROJECT_ID)
bucket = client.bucket(BUCKET)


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
    voxel, fused, weights, frames, features, used = LIDAR_VOXEL_M, np.zeros((0, 3), np.float32), np.zeros(0), np.zeros(0, int), [], 0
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
    return voxel_downsample(np.concatenate(points), np.concatenate(colors), LIDAR_VOXEL_M, limit)


def depth_scale_ratios(depths, extrinsics, depth_intrinsics, prediction) -> list[float | None]:
    """Per DA3 view: median of LiDAR z / DA3 depth where LiDAR points project into DA3's image."""
    ratios = []
    for depth, extrinsic, intrinsic, da3_depth, da3_extrinsic, da3_k in zip(
            depths, extrinsics, depth_intrinsics, prediction.depth, prediction.extrinsics, prediction.intrinsics):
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


def flythrough(extrinsics: np.ndarray, count: int, window: int = 9, nearest=None, clearance: float = 0.0):
    """`count` OpenCV world-to-camera matrices along the moving average of the capture trajectory
    (free space: the phone was there), looking level along the smoothed direction of travel
    (the cameras' own smoothed view where the walker stood still), pushed `clearance` metres
    clear of measured surfaces when `nearest` is given (see clear_path). Returns (path, moved)."""
    rotation, translation = np.asarray(extrinsics, np.float64)[:, :3, :3], np.asarray(extrinsics, np.float64)[:, :3, 3]
    centres = -np.einsum("nji,nj->ni", rotation, translation)  # -R^T t
    window = max(1, min(window, len(rotation)))
    kernel = np.ones(window) / window
    samples = np.linspace(0, len(rotation) - 1, count)

    def average(values):  # moving average along the capture
        padded = np.pad(values, ((window // 2, (window - 1) // 2), (0, 0)), mode="edge")
        return np.stack([np.convolve(padded[:, axis], kernel, mode="valid") for axis in range(3)], axis=1)

    def resample(values):  # to `count` frames
        return np.stack([np.interp(samples, np.arange(len(values)), values[:, axis]) for axis in range(3)], axis=1)

    # ARKit world is gravity-aligned with +Y up; dropping Y keeps the horizon level.
    level = np.array([1.0, 0.0, 1.0])
    centres = average(centres)
    travel = average(np.gradient(centres, axis=0) if len(centres) > 1 else np.zeros_like(centres)) * level
    look = average(rotation[:, 2]) * level  # rows of R are the camera axes in world: +Z looks forward
    still = np.linalg.norm(travel, axis=1) < 1e-3  # under 1 mm per fitted frame: standing, maybe turning
    travel[still] = look[still] / np.maximum(np.linalg.norm(look[still], axis=1, keepdims=True), 1e-9) * 1e-3
    z = resample(travel)
    z /= np.maximum(np.linalg.norm(z, axis=1, keepdims=True), 1e-12)
    y = np.tile([0.0, -1.0, 0.0], (count, 1))  # OpenCV +Y points down
    centres, moved = clear_path(resample(centres), nearest, clearance) if nearest is not None else (resample(centres), 0)
    path = np.tile(np.eye(4), (count, 1, 1))
    path[:, :3, :3] = np.stack([np.cross(y, z), y, z], axis=1)
    path[:, :3, 3] = -np.einsum("nij,nj->ni", path[:, :3, :3], centres)
    return path.astype(np.float32), moved


def fit_budget(request: dict, low_vram: bool, vram_gb: float) -> tuple[int, int | None]:
    """Fit resolution and Gaussian budget (None = unlimited) for this card."""
    max_side = int(request.get("gaussian_render_max_side", 384))
    if not low_vram:
        return max_side, None
    # Fit-time calibration knobs: densification stops at the Gaussian budget
    # (~0.7 KB of VRAM each while fitting); the fit resolution can be capped too.
    max_side = min(max_side, int(os.environ.get("SPATIAL_REFINE_MAX_SIDE") or max_side))
    return max_side, int(os.environ.get("SPATIAL_REFINE_MAX_GAUSSIANS") or (vram_gb - 2) * 500_000)


def lidar_limit(request: dict) -> int:
    return min(int(request.get("max_points", 1_000_000)),
               int(os.environ.get("SPATIAL_LIDAR_MAX_POINTS") or request.get("gaussian_max_gaussians", 500_000)))


def lidar_world(request: dict, root: Path, views: list[str], depths: list, train: list[int],
                low_vram: bool, vram_gb: float) -> dict:
    """Geometry "lidar": ARKit poses + LiDAR depth, no DA3. Seed Gaussians from the measured depth
    of the training frames, fit them (photometric + depth), and fly along the smoothed path."""
    if not request.get("extrinsics") or not request.get("intrinsics") or not any(depths[i] is not None for i in train):
        raise ValueError("geometry lidar needs extrinsics, intrinsics and depth_urls with confidence maps")
    extrinsics = np.asarray(request["extrinsics"], dtype=np.float32)[:, :3, :4]
    intrinsics = np.asarray(request["intrinsics"], dtype=np.float32)
    depth_intrinsics = request.get("depth_intrinsics") or [None] * len(views)
    options = fit_options(request)
    images = [np.array(Image.open(views[i]).convert("RGB")) for i in train]
    status("running", 15, "back-projecting LiDAR depth into the ARKit world")
    clock = [time.monotonic()]
    points, colors, seeding = seed_cloud(request, root, images, extrinsics[train], intrinsics[train],
                                         [depths[i] for i in train], [depth_intrinsics[i] for i in train],
                                         lidar_limit(request))
    if len(points) < 1000:
        raise RuntimeError(f"only {len(points)} LiDAR points passed the confidence, range and edge checks; "
                           "try geometry da3")
    seed_path = root / "scene-splat-seed.ply"
    PlyData([PlyElement.describe(seed_rows(points, colors, log_scale=math.log(seeding["seed_voxel_m"])), "vertex")],
            text=False).write(seed_path)
    max_side, max_total_gaussians = fit_budget(request, low_vram, vram_gb)
    splat_path, refinement, refinement_error = seed_path, None, None
    image_height, image_width = images[0].shape[:2]
    fitted_extrinsics = extrinsics[train]
    clock.append(time.monotonic())
    status("running", 30, f"fitting Gaussians to {len(train)} frames and their LiDAR depth")
    try:
        optimized_path = root / "scene-splat-optimized.ply"
        refinement = refine_gaussians(
            seed_path, optimized_path, images, extrinsics[train], intrinsics[train],
            iterations=int(request.get("optimization_steps", 600)), max_side=max_side,
            max_gaussians=len(points), max_total_gaussians=max_total_gaussians,
            depths=[depths[i] for i in train], depth_weight=options["depth_weight"],
            depth_weight_end=options["depth_weight_end"], densify=options["densify"],
            antialiased=options["antialiased"], sh_degree=options["sh_degree"],
            appearance=options["appearance"], pose_refine=options["pose_refine"],
        )
        fitted_extrinsics = refinement.pop("refined_extrinsics")  # the cameras the splat agrees with
        splat_path = optimized_path
    except Exception as error:
        refinement_error = f"{type(error).__name__}: {error}"
    del images
    clock.append(time.monotonic())
    status("running", 85, "rendering the fly-through")
    cinematic_path, cinematic_error, flight = root / "cinematic-hd.mp4", None, None
    try:
        from scipy.spatial import cKDTree

        tree = cKDTree(points)

        def nearest(query):
            distance, index = tree.query(query, workers=-1)
            return distance, points[index].astype(np.float64)

        # 1512x840 like the DA3 path's HD cinematic, at SPATIAL_FLYTHROUGH_HFOV_DEG across.
        width, height = 1512, 840
        focal = (width / 2) / math.tan(math.radians(FLYTHROUGH_HFOV_DEG) / 2)
        path, moved = flythrough(fitted_extrinsics, FLYTHROUGH_FRAMES, nearest=nearest, clearance=FLYTHROUGH_CLEARANCE_M)
        flight = render_video(splat_path, cinematic_path, path,
                              [[focal, 0.0, (width - 1) / 2], [0.0, focal, (height - 1) / 2], [0.0, 0.0, 1.0]],
                              width, height, antialiased=options["antialiased"],
                              min_coverage=FLYTHROUGH_MIN_COVERAGE, near_m=FLYTHROUGH_CLEARANCE_M)
        flight.update(nudged=moved, hfov_deg=FLYTHROUGH_HFOV_DEG, clearance_m=FLYTHROUGH_CLEARANCE_M)
    except Exception as error:
        cinematic_path, cinematic_error = None, f"{type(error).__name__}: {error}"
    return {
        "model_id": "arkit-lidar+gsplat", "input_count": len(train), "points": points, "colors": colors,
        "splat_path": splat_path, "raw_splat_path": seed_path, "cinematic_path": cinematic_path, "glb_path": None,
        "extrinsics": fitted_extrinsics, "intrinsics": intrinsics[train], "image_shape": (image_height, image_width),
        "refinement": refinement, "refinement_error": refinement_error, "max_side": max_side, "options": options,
        "extra": {"depth_views_used": sum(int(np.count_nonzero(depths[i]) > 0) for i in train if depths[i] is not None),
                  "lidar_points_added": int(len(points)), "depth_scale_ratio": None, **seeding,
                  "depth_loss_weight": options["depth_weight"] if refinement else 0.0, "fit_options": options,
                  "flythrough": flight, "cinematic_error": cinematic_error,
                  "timings_s": dict(zip(("seed", "fit", "flythrough"), (round(b - a, 1) for a, b in zip(clock, clock[1:] + [time.monotonic()]))))},
    }


def evaluate(request: dict, root: Path, views: list[str], depths: list, train: list[int], holdout: list[int],
             splat_path: Path, max_side: int, fitted_extrinsics=None, options: dict | None = None) -> tuple[dict, Path | None]:
    """Render the splat from the capture's own cameras, one view at a time: held-out frames (never
    fitted) and the fitted ones for comparison. Writes compare.mp4 for the held-out frames.
    Fitted frames use the cameras the fit refined (fitted_extrinsics); held-out frames keep their
    ARKit cameras, and with eval_pose_steps their aligned scores add a test-time pose fit."""
    extrinsics = np.asarray(request["extrinsics"], dtype=np.float32)[:, :3, :4].copy()
    if fitted_extrinsics is not None:
        extrinsics[train] = fitted_extrinsics
    intrinsics = np.asarray(request["intrinsics"], dtype=np.float32)
    options = options or fit_options(request)
    compare_path = root / "compare.mp4" if holdout else None
    rows = []
    for indices, path, steps in ((holdout, compare_path, options["eval_pose_steps"]), (train, None, 0)):
        scored = evaluate_views(splat_path, [views[i] for i in indices], extrinsics[indices], intrinsics[indices],
                                [depths[i] for i in indices], max_side=max_side, compare_path=path,
                                antialiased=options["antialiased"], align_steps=steps) if indices else []
        rows += [{"view": i, "holdout": path is not None, **row} for i, row in zip(indices, scored)]
    rows.sort(key=lambda row: row["view"])
    times = request.get("view_timestamps")

    def mean(part, key, reduce=np.mean, digits=3):
        values = [row[key] for row in part if row[key] is not None]
        return round(float(reduce(values)), digits) if values else None

    median = functools.partial(mean, reduce=np.median, digits=4)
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
    block = {"holdout_views": holdout, "holdout_psnr": mean(held, "psnr"), "holdout_ssim": mean(held, "ssim"),
             "holdout_psnr_color": mean(held, "psnr_color"), "holdout_psnr_aligned": mean(held, "psnr_aligned"),
             "holdout_ssim_aligned": mean(held, "ssim_aligned"), "eval_pose_steps": options["eval_pose_steps"],
             "gate_metric": "holdout_psnr (raw: ARKit camera, no colour fit)",
             "train_psnr": mean(fitted, "psnr"), "train_ssim": mean(fitted, "ssim"),
             "train_psnr_aligned": mean(fitted, "psnr_aligned"),
             "holdout_depth_residual_m": median(held, "depth_residual_m"),
             "train_depth_residual_m": median(fitted, "depth_residual_m"), "windows": windows, "warnings": warnings,
             "per_view": rows, "ssim_window": "11x11 box", "min_holdout_psnr": MIN_HOLDOUT_PSNR}
    return block, compare_path if compare_path and compare_path.exists() else None


def judge(request: dict, root: Path, views: list[str], depths: list, train: list[int], holdout: list[int],
          splat_path: Path, max_side: int, refinement_error: str | None, fitted_extrinsics=None,
          options: dict | None = None) -> tuple[dict, Path | None]:
    """Jobs that came with cameras (captures) are scored against their held-out frames; that
    score sets reconstruction.json "quality". Other jobs are left exactly as before. A drift
    warning is listed in quality_reasons but alone does not make the quality "poor"."""
    if not request.get("extrinsics") or not (holdout or request.get("geometry") == "lidar"):
        return {}, None
    status("running", 92, "scoring the splat against held-out frames")
    started = time.monotonic()
    evaluation, compare_path, reasons = None, None, []
    try:
        evaluation, compare_path = evaluate(request, root, views, depths, train, holdout, splat_path, max_side,
                                            fitted_extrinsics, options)
    except Exception as error:
        reasons.append(f"evaluation failed: {type(error).__name__}: {error}")
    if evaluation and evaluation["holdout_psnr"] is None:
        reasons.append("no held-out frames to score (set AUGUR_CAPTURE_HOLDOUT_EVERY)")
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


def publish(request: dict, root: Path, *, model_id: str, input_count: int, points, colors, splat_path: Path,
            raw_splat_path: Path, cinematic_path: Path | None, glb_path: Path | None, extrinsics, intrinsics,
            image_shape, refinement, refinement_error, extra: dict, compare_path: Path | None = None, **_) -> None:
    """Write reconstruction.json and upload every artifact (shared by the DA3 and LiDAR paths)."""
    ply_path = root / "scene.ply"
    write_binary_ply(ply_path, points, colors)
    web_splat_path = root / "scene.splat"
    write_web_splat(splat_path, web_splat_path)
    extrinsics, intrinsics = np.asarray(extrinsics), np.asarray(intrinsics)
    image_shape = tuple(int(value) for value in image_shape)
    initial_viewer_camera = viewer_camera(extrinsics, intrinsics, image_shape)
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
        "artifacts": {
            "splat": "scene.splat",
            "splat_ply": "scene-splat.ply",
            "pointcloud": "scene.ply",
            "cinematic": "cinematic.mp4" if cinematic_path else None,
            "glb": "scene.glb" if glb_path else None,
            **({"compare": "compare.mp4"} if compare_path else {}),
        },
        "image_shape": list(image_shape),
        "extrinsic": extrinsics.tolist(),
        "intrinsic": intrinsics.tolist(),
        "viewer_camera": initial_viewer_camera,
        **extra,
    }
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
    request = json.loads(bucket.blob(f"{PREFIX}/request.json").download_as_text())
    status("running", 5, "downloading input images")
    with tempfile.TemporaryDirectory(prefix="spatial-atlas-") as temp:
        root = Path(temp)
        image_paths = []
        for index, url in enumerate(request["image_urls"]):
            path = root / f"input-{index:04d}.jpg"
            download(url, path)
            image_paths.append(str(path))
        # Capture jobs (local/capture_import.py) bring cameras, LiDAR depth and frames held out of
        # the fit to score it; photo uploads have none of these and run exactly as before.
        views = image_paths
        depths = read_lidar(request, root, len(views))
        holdout = sorted({i for i in request.get("holdout_views") or () if isinstance(i, int) and 0 <= i < len(views)}
                         if request.get("extrinsics") else ())
        holdout = holdout if len(holdout) < len(views) else []
        train = [index for index in range(len(views)) if index not in holdout]
        device = "cuda" if torch.cuda.is_available() else "cpu"
        # Cards below A100-class (40/80 GB) get the low-VRAM profile. SPATIAL_VRAM_GB replaces the
        # detected size (GiB): lower it if a desktop shares the card, or set 80 for the full path.
        vram_gb = float(os.environ.get("SPATIAL_VRAM_GB") or (
            torch.cuda.get_device_properties(0).total_memory / 2**30 if device == "cuda" else 0))
        low_vram = device == "cuda" and vram_gb < 32
        if request.get("geometry") == "lidar":
            world = lidar_world(request, root, views, depths, train, low_vram, vram_gb)
            verdict, compare_path = judge(request, root, views, depths, train, holdout, world["splat_path"],
                                          world["max_side"], world["refinement_error"], world["extrinsics"],
                                          world["options"])
            world["extra"].update(geometry="lidar", depth_source=request.get("depth_source"),
                                  capture=request.get("capture_report"), **verdict)
            return publish(request, root, compare_path=compare_path, **world)

        status("running", 20, "loading the Gaussian world model")
        model_id = "depth-anything/DA3NESTED-GIANT-LARGE"
        model = DepthAnything3.from_pretrained(model_id)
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
        image_paths = [views[i] for i in train]
        supplied_extrinsics = np.asarray(request["extrinsics"], dtype=np.float32)[train] if request.get("extrinsics") else None
        supplied_intrinsics = np.asarray(request["intrinsics"], dtype=np.float32)[train] if request.get("intrinsics") else None
        process_res = 504
        if low_vram:
            # Peak is ~4.7 GiB fixed (weights, CUDA context, one-frame head chunk) plus ~0.3 GiB per
            # square 504 px view (backbone features + GS head and adapter), scaling with pixels.
            # Shrink process_res to fit all views; below 280 px keep evenly spaced views instead.
            with Image.open(image_paths[0]) as first:
                aspect = min(first.size) / max(first.size)
            fit = max(1.0, 0.85 * (vram_gb - 4.7) / (0.3 * aspect))
            process_res = max(280, min(504, int(504 * (fit / len(image_paths)) ** 0.5) // 14 * 14))
            keep = max(1, int(fit * (504 / process_res) ** 2))
            if len(image_paths) > keep:
                index = np.linspace(0, len(image_paths) - 1, keep).round().astype(int)
                image_paths = [image_paths[i] for i in index]
                train = [train[i] for i in index]
                supplied_extrinsics = None if supplied_extrinsics is None else supplied_extrinsics[index]
                supplied_intrinsics = None if supplied_intrinsics is None else supplied_intrinsics[index]
        prediction = model.inference(
            image_paths,
            extrinsics=supplied_extrinsics,
            intrinsics=supplied_intrinsics,
            align_to_input_ext_scale=True,
            infer_gs=True,
            ref_view_strategy="saddle_balanced",
            process_res=process_res,
            export_dir=str(export_dir),
            export_format="glb-gs_ply-gs_video",
            conf_thresh_percentile=float(request.get("confidence_percentile", 50.0)),
            num_max_points=int(request["max_points"]),
            show_cameras=False,
            export_kwargs={
                "gs_ply": {"gs_views_interval": 1},
                "gs_video": {
                    "trj_mode": "interpolate_smooth",
                    "chunk_size": 1,
                    "vis_depth": None,
                    "output_name": "cinematic.mp4",
                    "video_quality": "high",
                },
            },
        )
        if low_vram:
            # The refiner needs the card; nothing below uses the network or DA3's GPU Gaussians.
            del model
            prediction.gaussians = None
            torch.cuda.empty_cache()
        status("running", 72, "cleaning geometry and packaging the world")
        points = np.concatenate([
            unproject(depth, extrinsic, intrinsic)
            for depth, extrinsic, intrinsic in zip(
                prediction.depth, prediction.extrinsics, prediction.intrinsics
            )
        ], axis=0).astype(np.float32)
        confidence = prediction.conf.reshape(-1)
        colors = prediction.processed_images.reshape(-1, 3).astype(np.uint8)
        finite_confidence = confidence[np.isfinite(confidence)]
        threshold = np.percentile(
            finite_confidence, float(request.get("confidence_percentile", 50.0))
        )
        valid = np.isfinite(points).all(axis=1) & np.isfinite(confidence) & (confidence >= threshold)
        points, colors = points[valid], colors[valid]
        # LiDAR on the DA3 path (a capture sent with geometry "da3"): DA3 was aligned to the supplied
        # ARKit cameras (align_to_input_ext_scale keeps them and rescales its depth), so its world is
        # ARKit's metric world and measured points drop straight in.
        lidar_depths = [depths[i] for i in train]
        lidar_k = [(request.get("depth_intrinsics") or [None] * len(views))[i] for i in train]
        lidar_xyz, lidar_rgb, ratios = np.zeros((0, 3), np.float32), np.zeros((0, 3), np.uint8), None
        if supplied_extrinsics is not None and any(depth is not None for depth in lidar_depths):
            lidar_xyz, lidar_rgb = lidar_cloud(lidar_depths, supplied_extrinsics, lidar_k, image_paths, lidar_limit(request))
            ratios = depth_scale_ratios(lidar_depths, supplied_extrinsics, lidar_k, prediction)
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
        splat_candidates = [
            path for path in exported
            if path.suffix.lower() == ".ply" and ("gs" in path.name.lower() or "splat" in path.name.lower())
        ]
        if not splat_candidates:
            splat_candidates = [path for path in exported if path.suffix.lower() == ".ply"]
        video_candidates = [path for path in exported if path.suffix.lower() in {".mp4", ".webm"}]
        glb_candidates = [path for path in exported if path.suffix.lower() in {".glb", ".gltf"}]
        if not splat_candidates:
            raise RuntimeError("Gaussian export completed without a splat artifact")
        raw_splat_path = max(splat_candidates, key=lambda path: path.stat().st_size)
        splat_path = raw_splat_path
        refinement = None
        refinement_error = None
        max_side, max_total_gaussians = fit_budget(request, low_vram, vram_gb)
        if request.get("optimize_gaussians", False):
            status("running", 78, "optimizing one coherent Gaussian scene")
            optimized_path = root / "scene-splat-optimized.ply"
            try:
                refinement_images = prediction.processed_images
                refinement_intrinsics = prediction.intrinsics
                if request.get("gaussian_use_original_images", False):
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
                    raw_splat_path,
                    optimized_path,
                    refinement_images,
                    prediction.extrinsics,
                    refinement_intrinsics,
                    iterations=int(request.get("optimization_steps", 600)),
                    max_side=max_side,
                    max_gaussians=int(request.get("gaussian_max_gaussians", 500_000)),
                    max_total_gaussians=max_total_gaussians,
                    # Depth maps cover each image's whole field of view, which DA3's resize keeps.
                    depths=lidar_depths if ratios is not None else None,
                    depth_weight=DEPTH_LOSS_WEIGHT,
                    extra_points=lidar_xyz,
                    extra_colors=lidar_rgb,
                )
                refinement.pop("refined_extrinsics")  # no pose refinement on this path: unchanged
                splat_path = optimized_path
            except Exception as error:
                refinement_error = f"{type(error).__name__}: {error}"
        cinematic_path = max(video_candidates, key=lambda path: path.stat().st_size) if video_candidates else None
        glb_path = max(glb_candidates, key=lambda path: path.stat().st_size) if glb_candidates else None
        if cinematic_path:
            hd_cinematic = root / "cinematic-hd.mp4"
            subprocess.run([
                imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-i", str(cinematic_path),
                "-vf", "scale=1512:840:flags=lanczos,unsharp=5:5:0.65:3:3:0.25",
                "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
                "-movflags", "+faststart", str(hd_cinematic),
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            cinematic_path = hd_cinematic
        extra = {}
        if ratios is not None:
            measured = [ratio for ratio in ratios if ratio is not None]
            extra = {"depth_views_used": len(measured), "lidar_points_added": int(len(lidar_xyz)),
                     "depth_scale_ratio": {"per_view": ratios, **({"median": float(np.median(measured)),
                                           "min": min(measured), "max": max(measured)} if measured else {})},
                     "depth_loss_weight": DEPTH_LOSS_WEIGHT if refinement else 0.0}
        verdict, compare_path = judge(request, root, views, depths, train, holdout, splat_path, max_side, refinement_error)
        if verdict or ratios is not None:
            extra.update(geometry="da3", depth_source=request.get("depth_source"),
                         capture=request.get("capture_report"), **verdict)
        publish(
            request, root, model_id=model_id, input_count=len(image_paths), points=points, colors=colors,
            splat_path=splat_path, raw_splat_path=raw_splat_path, cinematic_path=cinematic_path, glb_path=glb_path,
            extrinsics=prediction.extrinsics, intrinsics=prediction.intrinsics,
            image_shape=prediction.depth.shape[-2:], refinement=refinement, refinement_error=refinement_error,
            extra=extra, compare_path=compare_path,
        )


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        status("error", 100, f"{type(error).__name__}: {error}")
        raise
