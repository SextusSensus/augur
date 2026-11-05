#!/usr/bin/env python3
"""Synthetic Sixthsense iOS capture runs with known answers, for Augur's end-to-end suite.

Ray casts a procedural scene in numpy (two textured rooms joined by a corridor, plus furniture),
walks a handheld camera through it, and writes a zip in the layout the capture app leaves in
Documents/Runs/<runId>/ (local/README.md "iOS capture bundles"). File names, JSON field names,
PNG formats, depth size and the HEVC track (hvc1, yuvj420p, 1/600 time base, display matrix)
copy the real run b55e9c11a3d5420fae0d29720fb5176c. Beside the zip goes ground_truth.json: the
true poses, intrinsics, scene geometry and a surface point sample.

Frames: the world is ARKit's (metres, right-handed, +Y up against gravity, origin where tracking
started); cameras are ARKit's (x right, y up, looking down -Z) in the sensor-landscape layout the
movie is coded in. The movie's display rotation turns it upright, as on the iPhone. Depth is
z-depth along the optical axis, 16-bit millimetres, covering the same field of view as the image.

    python make_synthetic_capture.py --scenario upright_small --out /tmp/augur-e2e/upright_small
Needs numpy, Pillow and ffmpeg/ffprobe with libx265 on PATH (all in the augur container).
"""
from __future__ import annotations

import argparse
import colorsys
import io
import json
import math
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import wave
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image

FPS = 30
APPLE_EPOCH = 978307200  # run.json dates are seconds since 2001-01-01
FLOOR, CEIL, DOOR_TOP = -1.35, 1.15, 0.75  # world y; the phone starts ~1.35 m above the floor
NEAR, EPS = 0.05, 1e-4
DEPTH_W = 256  # ARKit sceneDepth width; 256x144 for 16:9 video, as in the real run
MIN_DEPTH, MAX_DEPTH = 0.05, 10.0  # DepthCapturePipeline.swift:39-40: outside this the app writes 0
OTHER = ((1, 2), (0, 2), (0, 1))  # in-plane axes of a quad whose normal is x, y or z
# One quarter turn clockwise of the image, as a change of ARKit camera axes: the turned camera's
# +x is the old +y and its +y the old -x (same rule as capture_import.turn_camera, OpenCV there).
STEP = np.array([[0.0, -1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]])

# ---- scenarios --------------------------------------------------------------------------------
# path rows: x, z (world metres), yaw (deg, + turns left from -Z), pitch (deg, + looks up).
# Time along the path follows distance (60 deg of turning counts as 1 m), at rest at both ends.
BASE = dict(size=(640, 360), hfov=74.0, rotation=90, duration=8.0, segment=30.0,
            limited=(), dropped=0, jump=None, blur=0, depth_noise=None, jitter_ms=0.0)
SCENARIOS = {
    # Nominal baseline: landscape (no display rotation), one segment, nothing degraded.
    "upright_small": dict(rotation=0, duration=4.0, path=[
        (-0.6, 0.6, 12, -8), (0.3, 0.1, 0, -10), (1.0, -0.4, -22, -12)]),
    # Portrait (rotation 90) across three segments: skipped boundary ids, per-segment PTS.
    "rotated90_segments": dict(rotation=90, duration=10.0, segment=3.5, path=[
        (0.0, 1.2, 0, -10), (1.2, -0.6, 35, -12), (0.4, -2.6, 75, -8), (-1.1, -1.8, 150, -12),
        (-1.3, 0.4, 230, -10), (0.2, 1.0, 330, -10)]),
    # Bookkeeping: rotation 270, writer-dropped frames, ARKit "initializing" and
    # "excessiveMotion" spans whose poses are wrong (frozen / noisy).
    "dropped_and_limited": dict(rotation=270, duration=8.0, segment=4.0, dropped=6,
                                limited=((0.0, 0.7, "initializing"), (4.6, 0.5, "excessiveMotion")), path=[
        (1.4, 1.2, 25, -10), (0.6, -0.8, 5, -12), (0.0, -2.8, -5, -8), (0.0, -5.2, 0, -6)]),
    # Relocalization: VIO drifts 0.6 m / 6 deg over 3 s while reporting normal tracking, then
    # 0.6 s of limited "relocalizing", then the pose snaps back at the start of segment 2.
    "pose_jump": dict(rotation=90, duration=12.0, segment=4.0,
                      jump=dict(segment=1, ramp=3.0, move=(0.45, 0.0, -0.40), yaw=6.0, relocalizing=0.6), path=[
        (-1.0, 1.2, -25, -10), (1.0, -0.4, 25, -12), (0.0, -2.8, 0, -8), (0.0, -6.0, 5, -6), (0.0, -8.6, -5, -8)]),
    # LiDAR honesty: noise (1 cm + 1%), holes, flying pixels at depth edges, near furniture.
    "depth_noise": dict(rotation=90, duration=8.0, segment=4.0,
                        depth_noise=dict(sigma=0.01, rel=0.01, holes=0.06, flying=True), path=[
        (-1.2, 1.2, 35, -14), (0.3, 0.2, 20, -16), (0.9, -1.3, -40, -14), (-0.6, -1.9, 70, -14)]),
    # Closest to the real run: portrait, 5 segments (4 full + a short tail), 1.3 s initializing,
    # writer drops, shake blur, timestamp jitter, room -> corridor -> room (~20 m walked).
    "corridor_walk": dict(rotation=90, duration=24.0, segment=5.5, dropped=4, blur=4, jitter_ms=0.3,
                          limited=((0.0, 1.3, "initializing"),), path=[
        (0.0, 1.0, 0, -10), (1.1, -0.9, 40, -12), (0.7, -3.2, -15, -10), (0.0, -5.2, 0, -8),
        (0.0, -8.4, 8, -8), (0.2, -10.8, -10, -10), (1.6, -12.6, -45, -12), (0.4, -14.0, 60, -12),
        (-1.6, -12.6, 150, -10), (-0.8, -11.0, 220, -10)]),
}


def knobs_for(name: str, **overrides) -> dict:
    # Each scenario gets its own seed, hence its own run id, so uploads stay apart in the dashboard.
    return {**BASE, "seed": 1 + list(SCENARIOS).index(name), **SCENARIOS[name], **overrides, "name": name}


# ---- scene ------------------------------------------------------------------------------------

def _scene() -> np.ndarray:
    """Axis-aligned rectangles: rows (normal axis, plane coordinate, a0, a1, b0, b1, surface id),
    where (a, b) are the two other axes in increasing order (OTHER)."""
    quads, ids = [], iter(range(1000))

    def rect(axis, c, a, b, surface):
        quads.append((axis, c, *a, *b, surface))

    def room(x0, x1, z0, z1, doors):
        rect(1, FLOOR, (x0, x1), (z0, z1), next(ids))
        rect(1, CEIL, (x0, x1), (z0, z1), next(ids))
        for x in (x0, x1):
            rect(0, x, (FLOOR, CEIL), (z0, z1), next(ids))
        for z in (z0, z1):
            surface = next(ids)
            if z in doors:  # three pieces around a door opening share one texture
                xa, xb = doors[z]
                rect(2, z, (x0, xa), (FLOOR, CEIL), surface)
                rect(2, z, (xb, x1), (FLOOR, CEIL), surface)
                rect(2, z, (xa, xb), (DOOR_TOP, CEIL), surface)
            else:
                rect(2, z, (x0, x1), (FLOOR, CEIL), surface)

    def box(x0, x1, height, z0, z1):  # furniture standing on the floor; five visible faces
        top = FLOOR + height
        rect(1, top, (x0, x1), (z0, z1), next(ids))
        for x in (x0, x1):
            rect(0, x, (FLOOR, top), (z0, z1), next(ids))
        for z in (z0, z1):
            rect(2, z, (x0, x1), (FLOOR, top), next(ids))

    room(-2.5, 2.5, -4.0, 2.0, {-4.0: (-0.7, 0.7)})  # room A (the start)
    rect(1, FLOOR, (-0.7, 0.7), (-10.0, -4.0), next(ids))  # corridor: open at both ends
    rect(1, CEIL, (-0.7, 0.7), (-10.0, -4.0), next(ids))
    for x in (-0.7, 0.7):
        rect(0, x, (FLOOR, CEIL), (-10.0, -4.0), next(ids))
    room(-3.0, 3.0, -15.0, -10.0, {-10.0: (-0.7, 0.7)})  # room B
    box(1.4, 2.4, 0.75, -1.0, 0.6)  # table in A
    box(-2.45, -1.85, 1.8, -3.2, -2.2)  # cabinet in A
    box(-2.9, -1.9, 0.8, -14.5, -12.0)  # sofa in B
    box(1.8, 2.4, 2.0, -11.8, -11.2)  # shelf in B
    return np.array(quads, dtype=np.float64)


QUADS = _scene()
QUAD_AXIS, QUAD_SURFACE = QUADS[:, 0].astype(np.int32), QUADS[:, 6].astype(np.int32)
_N_SURF = int(QUADS[:, 6].max()) + 1
BASE_RGB = np.array([colorsys.hsv_to_rgb((i * 0.618034) % 1.0, 0.35 + 0.3 * (i % 3) / 2, 1.0) for i in range(_N_SURF)], np.float32)
CHECKER = np.array([(0.25, 0.4, 0.6)[i % 3] for i in range(_N_SURF)], np.float32)  # metres
CELL = np.array([(0.05, 0.08, 0.12)[(i // 3) % 3] for i in range(_N_SURF)], np.float32)  # value-noise cell, metres


LATTICE = np.random.default_rng(3).random((1024, 1024), dtype=np.float32)  # value-noise lattice


def _noise(x: np.ndarray, y: np.ndarray, seed: np.ndarray) -> np.ndarray:
    """Smooth value noise in [0, 1): lattice values (period 1024 cells), smoothstep-interpolated."""
    fx, fy = np.floor(x), np.floor(y)
    sx, sy = x - fx, y - fy
    sx, sy = sx * sx * (3 - 2 * sx), sy * sy * (3 - 2 * sy)
    ix, iy = (fx.astype(np.int32) + seed * 389) & 1023, (fy.astype(np.int32) + seed * 733) & 1023
    ix1, iy1 = (ix + 1) & 1023, (iy + 1) & 1023
    top = LATTICE[iy, ix] + sx * (LATTICE[iy, ix1] - LATTICE[iy, ix])
    bottom = LATTICE[iy1, ix] + sx * (LATTICE[iy1, ix1] - LATTICE[iy1, ix])
    return top + sy * (bottom - top)


def albedo(points: np.ndarray, quad: np.ndarray) -> np.ndarray:
    """uint8 RGB of world points lying on QUADS[quad]: per-surface hue x checker x two noise octaves.
    Unlit and view-independent, so a correct fit can reproduce it exactly."""
    hit = np.maximum(quad, 0)
    axis, surface = QUAD_AXIS.take(hit), QUAD_SURFACE.take(hit)
    points = np.asarray(points, dtype=np.float32)
    a = np.where(axis == 0, points[:, 1], points[:, 0])
    b = np.where(axis == 2, points[:, 1], points[:, 2])
    size, cell = CHECKER.take(surface), CELL.take(surface)
    checker = (np.floor(a / size) + np.floor(b / size)) % 2
    shade = (0.30 + 0.38 * checker + 0.22 * _noise(a / cell, b / cell, surface)
             + 0.10 * _noise(3 * a / cell, 3 * b / cell, surface + 101))
    rgb = np.clip(BASE_RGB[surface] * shade[:, None] * 255 + 0.5, 0, 255).astype(np.uint8)
    rgb[quad < 0] = 0  # nothing hit (the rooms are closed, so only numerical cracks)
    return rgb


def surface_distance(points: np.ndarray) -> np.ndarray:
    """Exact distance (m) from each world point to the nearest scene rectangle."""
    points = np.asarray(points, dtype=np.float64)
    best = np.full(len(points), np.inf)
    for axis, c, a0, a1, b0, b1, _ in QUADS:
        k = int(axis)
        i, j = OTHER[k]
        da = np.maximum(np.maximum(a0 - points[:, i], points[:, i] - a1), 0)
        db = np.maximum(np.maximum(b0 - points[:, j], points[:, j] - b1), 0)
        best = np.minimum(best, (points[:, k] - c) ** 2 + da * da + db * db)
    return np.sqrt(best)


def _corners(q) -> np.ndarray:
    axis, c, a0, a1, b0, b1 = q[:6]
    i, j = OTHER[int(axis)]
    out = np.zeros((4, 3))
    out[:, int(axis)] = c
    out[:, i] = (a0, a1, a1, a0)
    out[:, j] = (b0, b0, b1, b1)
    return out


CORNERS = np.stack([_corners(q) for q in QUADS])


def pixel_rays(K: np.ndarray, size: tuple[int, int]) -> np.ndarray:
    """H x W x 3 ARKit-camera rays (z = -1) through the pixel centres; pixel (u, v) centre at (u, v)."""
    width, height = size
    u, v = np.meshgrid(np.arange(width, dtype=np.float32), np.arange(height, dtype=np.float32))
    return np.stack([(u - K[0, 2]) / K[0, 0], (K[1, 2] - v) / K[1, 1], -np.ones_like(u)], -1)


def _footprint(corners_cam: np.ndarray, K: np.ndarray, size: tuple[int, int]):
    """Pixel box (u0, u1, v0, v1) covering a rectangle given in camera coordinates, after clipping
    it to the near plane; None when nothing of it is in front of the camera or in the image."""
    clipped = []
    for a, b in zip(corners_cam, np.roll(corners_cam, -1, axis=0)):  # Sutherland-Hodgman, one plane
        if a[2] <= -NEAR:
            clipped.append(a)
        if (a[2] <= -NEAR) != (b[2] <= -NEAR):
            clipped.append(a + (-NEAR - a[2]) / (b[2] - a[2]) * (b - a))
    if not clipped:
        return None
    p = np.array(clipped)
    u = K[0, 0] * p[:, 0] / -p[:, 2] + K[0, 2]
    v = K[1, 2] - K[1, 1] * p[:, 1] / -p[:, 2]
    u0, u1 = max(0, int(math.floor(u.min())) - 1), min(size[0], int(math.ceil(u.max())) + 2)
    v0, v1 = max(0, int(math.floor(v.min())) - 1), min(size[1], int(math.ceil(v.max())) + 2)
    return (u0, u1, v0, v1) if u0 < u1 and v0 < v1 else None


def cast(c2w: np.ndarray, K: np.ndarray, size: tuple[int, int]):
    """Ray cast every pixel: (H x W z-depth in metres, inf where nothing is hit; H x W quad index
    or -1; H x W x 3 world ray directions scaled so the ray parameter is the z-depth)."""
    origin, rotation = c2w[:3, 3], c2w[:3, :3]
    dirs = (pixel_rays(K, size) @ rotation.T).astype(np.float32)
    best = np.full(dirs.shape[:2], np.inf, np.float32)
    index = np.full(dirs.shape[:2], -1, np.int32)
    # ponytail: each rectangle is tested only against the pixels in its projected box; ~40
    # rectangles, so no BVH. Add one if scenes grow to thousands.
    for q, corners in enumerate(CORNERS):
        box = _footprint((corners - origin) @ rotation, K, size)
        if box is None:
            continue
        u0, u1, v0, v1 = box
        axis, c, a0, a1, b0, b1, _ = QUADS[q]
        k = int(axis)
        i, j = OTHER[k]
        d = dirs[v0:v1, u0:u1]
        near = best[v0:v1, u0:u1]
        with np.errstate(divide="ignore", invalid="ignore"):
            t = np.float32(c - origin[k]) / d[..., k]
        hit = (t > NEAR) & (t < near)
        pa = np.float32(origin[i]) + t * d[..., i]
        hit &= (pa >= a0 - EPS) & (pa <= a1 + EPS)
        pb = np.float32(origin[j]) + t * d[..., j]
        hit &= (pb >= b0 - EPS) & (pb <= b1 + EPS)
        near[hit] = t[hit]  # views: these write through to best / index
        index[v0:v1, u0:u1][hit] = q
    return best, index, dirs


def render(c2w: np.ndarray, K: np.ndarray, size: tuple[int, int]):
    """(H x W x 3 uint8 image, H x W z-depth in metres (inf = no hit), N x 3 hit points, N quad ids)."""
    width, height = size
    depth, quad, dirs = cast(c2w, K, size)
    points = c2w[:3, 3] + depth.reshape(-1, 1).astype(np.float64) * dirs.reshape(-1, 3)
    quad = quad.reshape(-1)
    return albedo(points, quad).reshape(height, width, 3), depth, points, quad


# ---- camera math ------------------------------------------------------------------------------

def _rot(axis: int, degrees: float) -> np.ndarray:
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    i, j = [(1, 2), (2, 0), (0, 1)][axis]
    m = np.eye(3)
    m[i, i], m[i, j], m[j, i], m[j, j] = c, -s, s, c
    return m


def _axis_angle(axis: np.ndarray, degrees: float) -> np.ndarray:
    x, y, z = axis
    k = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    a = math.radians(degrees)
    return np.eye(3) + math.sin(a) * k + (1 - math.cos(a)) * (k @ k)


def turn(K: np.ndarray, c2w: np.ndarray, size: tuple[int, int], turns: int):
    """(K, ARKit c2w, size) of the image turned `turns` quarter turns clockwise, which is what
    ffmpeg's autorotate does with display rotation 90 * turns. Pixel (u, v) of a W x H image
    moves to (H-1-v, u); the image itself is np.rot90(image, -turns)."""
    K, c2w = np.array(K, dtype=np.float64), np.array(c2w, dtype=np.float64)
    width, height = size
    for _ in range(turns % 4):
        K = np.array([[K[1, 1], 0.0, height - 1 - K[1, 2]], [0.0, K[0, 0], K[0, 2]], [0.0, 0.0, 1.0]])
        c2w[:3, :3] = c2w[:3, :3] @ STEP
        width, height = height, width
    return K, c2w, (width, height)


def scale_k(K: np.ndarray, sx: float, sy: float) -> np.ndarray:
    """K after resizing the image by (sx, sy), pixel centres at integers: c' = (c + 0.5) s - 0.5.
    The same rule as capture_import.scale_k; the depth map is rendered with it."""
    return np.array([[K[0, 0] * sx, 0.0, (K[0, 2] + 0.5) * sx - 0.5],
                     [0.0, K[1, 1] * sy, (K[1, 2] + 0.5) * sy - 0.5], [0.0, 0.0, 1.0]])


def project(points: np.ndarray, c2w: np.ndarray, K: np.ndarray):
    """Pixel coordinates (u, v) and z-depth of world points in an ARKit camera."""
    cam = (np.asarray(points, dtype=np.float64) - c2w[:3, 3]) @ c2w[:3, :3]
    z = -cam[:, 2]
    with np.errstate(divide="ignore", invalid="ignore"):
        return K[0, 0] * cam[:, 0] / z + K[0, 2], K[1, 2] - K[1, 1] * cam[:, 1] / z, z


def opencv_w2c(c2w: np.ndarray) -> np.ndarray:
    """ARKit camera-to-world -> OpenCV world-to-camera (x right, y down, looking down +z)."""
    return np.linalg.inv(np.asarray(c2w, dtype=np.float64) @ np.diag([1.0, -1.0, -1.0, 1.0]))


def sample(image: np.ndarray, u: np.ndarray, v: np.ndarray) -> np.ndarray:
    """Nearest-pixel colours at (u, v); NaN rows where the point falls outside the image."""
    height, width = image.shape[:2]
    ui, vi = np.round(u), np.round(v)
    inside = (ui >= 0) & (ui < width) & (vi >= 0) & (vi < height)
    out = np.full((len(u), 3), np.nan)
    out[inside] = image[vi[inside].astype(int), ui[inside].astype(int)]
    return out


# ---- trajectory -------------------------------------------------------------------------------

def trajectory(k: dict):
    """True camera-to-world (ARKit, sensor layout) as a function of seconds since frame 0, plus
    the shake bursts [(start, end)] whose frames are motion-blurred."""
    path = np.array(k["path"], dtype=np.float64)
    length = np.maximum(np.hypot(*np.diff(path[:, :2], axis=0).T), np.abs(np.diff(path[:, 2])) / 60.0)
    knots = np.concatenate([[0.0], np.cumsum(length)]) * k["duration"] / length.sum()
    tangents = np.zeros_like(path)  # Catmull-Rom in time; zero velocity at both ends
    tangents[1:-1] = (path[2:] - path[:-2]) / (knots[2:] - knots[:-2])[:, None]
    rng = np.random.default_rng(k["seed"] + 1)
    bursts = sorted(rng.uniform(1.0, max(1.5, k["duration"] - 1.0), k["blur"]))
    shakes = [(start, rng.normal(size=3)) for start in bursts]
    turns = k["rotation"] // 90
    to_sensor = np.linalg.matrix_power(STEP.T, turns)  # upright camera axes -> sensor camera axes

    def pose(t: float) -> np.ndarray:
        t = min(max(t, 0.0), knots[-1])
        i = min(int(np.searchsorted(knots, t, side="right")) - 1, len(knots) - 2)
        h = knots[i + 1] - knots[i]
        u = (t - knots[i]) / h
        x, z, yaw, pitch = ((2 * u**3 - 3 * u**2 + 1) * path[i] + (u**3 - 2 * u**2 + u) * h * tangents[i]
                            + (-2 * u**3 + 3 * u**2) * path[i + 1] + (u**3 - u**2) * h * tangents[i + 1])
        # Handheld: step bob, sway and slow wrist wobble.
        y = 0.012 * math.sin(2 * math.pi * 1.8 * t)
        x += 0.008 * math.sin(2 * math.pi * 0.9 * t + 0.4)
        yaw += 0.8 * math.sin(2 * math.pi * 0.31 * t + 1.0) + 0.3 * math.sin(2 * math.pi * 1.7 * t)
        pitch += 0.6 * math.sin(2 * math.pi * 0.53 * t + 2.0)
        roll = 1.5 * math.sin(2 * math.pi * 0.23 * t) + 0.4 * math.sin(2 * math.pi * 1.3 * t + 0.5)
        rotation = _rot(1, yaw) @ _rot(0, pitch) @ _rot(2, roll)
        for start, axis in shakes:  # 0.3 s, 8 Hz, 2.5 deg wobble: ~125 deg/s peak, smears the frame
            if start <= t < start + 0.3:
                envelope = math.sin(math.pi * (t - start) / 0.3) ** 2
                rotation = rotation @ _axis_angle(axis / np.linalg.norm(axis), 2.5 * envelope * math.sin(2 * math.pi * 8 * (t - start)))
        c2w = np.eye(4)
        c2w[:3, :3], c2w[:3, 3] = rotation @ to_sensor, (x, y, z)
        return c2w

    return pose, [(start, start + 0.3) for start in bursts]


# ---- encoders ---------------------------------------------------------------------------------

def _f32(value) -> float:
    """A Swift Float as its JSONEncoder prints it: the shortest repr of the float32 value."""
    return float(repr(np.float32(value)))


def _json(value) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"))  # Swift .sortedKeys, compact


def _pretty(value) -> str:
    return json.dumps(value, sort_keys=True, indent=2, separators=(",", " : "))  # Swift .prettyPrinted


def _exif(width: int, height: int) -> bytes:
    """The 56-byte eXIf chunk iOS ImageIO puts in every depth/confidence PNG: an Exif IFD with
    PixelXDimension and PixelYDimension only (big-endian TIFF)."""
    ifd0 = struct.pack(">H", 1) + struct.pack(">HHII", 0x8769, 4, 1, 26) + struct.pack(">I", 0)
    exif = struct.pack(">H", 2) + struct.pack(">HHII", 0xA002, 4, 1, width) + struct.pack(">HHII", 0xA003, 4, 1, height)
    return b"Exif\x00\x00" + b"MM\x00\x2a\x00\x00\x00\x08" + ifd0 + exif + struct.pack(">I", 0)


def _png(array: np.ndarray) -> bytes:
    buffer = io.BytesIO()
    Image.fromarray(array).save(buffer, format="PNG", exif=_exif(array.shape[1], array.shape[0]))
    return buffer.getvalue()


def _tool(name: str) -> str:
    path = shutil.which(name)
    if not path:
        sys.exit(f"{name} is not on PATH; run inside the augur container (it has ffmpeg with libx265)")
    return path


def probe_rotation(movie: Path) -> int:
    """Clockwise display rotation the way capture_import reads it (ffmpeg 4.x rotate tag)."""
    out = subprocess.run([_tool("ffprobe"), "-v", "error", "-select_streams", "v:0", "-show_streams", "-of", "json",
                          str(movie)], capture_output=True, text=True, check=True).stdout
    info = json.loads(out)["streams"][0]
    tag = info.get("tags", {}).get("rotate")
    side = next((s["rotation"] for s in info.get("side_data_list", []) if "rotation" in s), 0)
    return int(float(tag) if tag else -float(side)) % 360


class Segment:
    """One HEVC movie, fed raw RGB frames. Frames the writer drops are fed as copies and cut by
    a select filter, so the movie keeps the PTS gap the app's writer leaves (sample PTS is the
    ARFrame time, CaptureRunRecorder.swift:441-445)."""

    def __init__(self, path: Path, size: tuple[int, int], rotation: int, drops: list[int]):
        self.path, self.rotation = path, rotation
        self.coded = path.with_suffix(".coded.mov")
        cut = ["-vf", "select=not(" + "+".join(f"eq(n\\,{n})" for n in drops) + ")", "-vsync", "passthrough"] if drops else []
        # ponytail: pools=2 / frame-threads=1 keeps x265 off most cores; raise for speed on an idle box.
        self.proc = subprocess.Popen(
            [_tool("ffmpeg"), "-v", "error", "-nostdin", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
             "-s", f"{size[0]}x{size[1]}", "-r", str(FPS), "-i", "-", *cut, "-c:v", "libx265", "-preset", "fast",
             "-crf", "16", "-x265-params", "bframes=0:keyint=30:pools=2:frame-threads=1:log-level=error",
             "-tag:v", "hvc1", "-pix_fmt", "yuvj420p", "-color_primaries", "bt709", "-color_trc", "bt709",
             "-colorspace", "smpte170m", "-video_track_timescale", "600", "-f", "mov", str(self.coded)],
            stdin=subprocess.PIPE, stderr=subprocess.PIPE)

    def write(self, rgb: np.ndarray) -> None:
        self.proc.stdin.write(np.ascontiguousarray(rgb).tobytes())

    def close(self) -> None:
        self.proc.stdin.close()
        error = self.proc.stderr.read().decode(errors="replace")
        if self.proc.wait():
            raise RuntimeError(f"ffmpeg failed on {self.path.name}: {error[-600:]}")
        # ffmpeg 4.4 only writes a display matrix on stream copy, and its rotate= sign is inverted
        # against ffprobe's tag; remux, read it back, and flip the sign if this build disagrees.
        for value in ((360 - self.rotation) % 360, self.rotation):
            subprocess.run([_tool("ffmpeg"), "-v", "error", "-nostdin", "-y", "-i", str(self.coded), "-c", "copy",
                            "-metadata:s:v:0", f"rotate={value}", "-video_track_timescale", "600", "-f", "mov",
                            str(self.path)], capture_output=True, check=True)
            if probe_rotation(self.path) == self.rotation:
                self.coded.unlink()
                return
        raise RuntimeError(f"could not give {self.path.name} display rotation {self.rotation}")


# ---- the capture ------------------------------------------------------------------------------

def make_capture(name: str, out_dir: Path, **overrides) -> dict:
    """Write <out_dir>/<RUN_ID>.zip and <out_dir>/ground_truth.json; returns {"zip", "ground_truth"}."""
    k = knobs_for(name, **overrides)
    rng = np.random.default_rng(k["seed"])
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    width, height = k["size"]
    turns = k["rotation"] // 90
    depth_size = (DEPTH_W, round(DEPTH_W * height / width))
    run_id = "%08X-%04X-4%03X-8%03X-%012X" % (rng.integers(16**8), rng.integers(16**4), rng.integers(16**3),
                                              rng.integers(16**3), rng.integers(16**12))
    seg_prefix = run_id.lower()
    pose_at, bursts = trajectory(k)
    fx0 = width / (2 * math.tan(math.radians(k["hfov"]) / 2))

    # Frame bookkeeping. Every camera frame 0..n-1 gets a pose; depth comes with every 2nd frame
    # (15 Hz); video starts at frame 1 and each new segment skips its first frame, as in the real run.
    n = int(round(k["duration"] * FPS)) + 1
    t0 = 1000.0 + 37.0 * k["seed"]  # device uptime clock (s), shared by every stream
    times = t0 + np.arange(n) / FPS + rng.uniform(-1, 1, n) * k["jitter_ms"] / 1000
    rel = times - t0
    segment_of = np.full(n, -1)
    segment_of[1:] = np.floor((times[1:] - times[1]) / k["segment"]).astype(int)
    skipped = np.zeros(n, bool)
    skipped[1:] = segment_of[1:] != segment_of[:-1]
    skipped[1] = False
    in_video = (segment_of >= 0) & ~skipped
    drop_pool = np.flatnonzero(in_video & ~np.r_[False, skipped[:-1]])[3:]  # never a segment's first frame
    dropped = np.zeros(n, bool)
    dropped[rng.choice(drop_pool, min(k["dropped"], len(drop_pool)), replace=False)] = True
    blurred = np.array([any(a <= t < b for a, b in bursts) for t in rel])
    # Smear across the 1/60 s exposure of a shaken frame, in pixels at the image centre.
    blur_px = np.zeros(n)
    for i in np.flatnonzero(blurred):
        turn_ = pose_at(rel[i] - 1 / 120)[:3, :3].T @ pose_at(rel[i] + 1 / 120)[:3, :3]
        blur_px[i] = math.acos(max(-1.0, min(1.0, (np.trace(turn_) - 1) / 2))) * fx0
    last_of = {int(s): int(np.flatnonzero((segment_of == s) & in_video)[-1]) for s in np.unique(segment_of[in_video])}

    # Recorded poses: the truth, except where tracking is degraded.
    tracking = ["normal"] * n
    reasons = [None] * n
    true_c2w = np.stack([pose_at(t) for t in rel])
    recorded = true_c2w.copy()
    for start, length, reason in k["limited"]:
        span = np.flatnonzero((rel >= start) & (rel < start + length))
        wander = rng.normal(size=3)
        wander *= 0.08 / np.linalg.norm(wander)
        for i in span:
            tracking[i], reasons[i] = "limited", reason
            if reason == "initializing":  # VIO not up yet: rotation from the gyro, translation frozen
                recorded[i, :3, 3] = true_c2w[span[0], :3, 3]
            else:  # degraded VIO wanders off by up to 8 cm and back, smoothly (no jump)
                recorded[i, :3, 3] += math.sin(math.pi * (rel[i] - start) / length) * wander
    jump_at = None
    if k["jump"]:
        j = k["jump"]
        jump_at = int(np.flatnonzero(segment_of == j["segment"])[0])  # the skipped boundary frame
        t_jump = rel[jump_at]
        for i in np.flatnonzero((rel >= t_jump - j["ramp"]) & (rel < t_jump)):
            w = (rel[i] - (t_jump - j["ramp"])) / j["ramp"]
            recorded[i, :3, :3] = _rot(1, w * j["yaw"]) @ true_c2w[i, :3, :3]
            recorded[i, :3, 3] = true_c2w[i, :3, 3] + w * np.array(j["move"])
            if rel[i] >= t_jump - j["relocalizing"]:
                tracking[i], reasons[i] = "limited", "relocalizing"
    pose_err = np.linalg.norm(recorded[:, :3, 3] - true_c2w[:, :3, 3], axis=1)
    rot_err = np.degrees(np.arccos(np.clip((np.einsum("nij,nij->n", recorded[:, :3, :3], true_c2w[:, :3, :3]) - 1) / 2, -1, 1)))
    # Focus breathing: ARKit's fx wanders by ~0.5% over a run; the principal point sits off-centre.
    fx = fx0 * (1 + 0.004 * np.sin(2 * np.pi * rel / 7.0))
    Ks = np.zeros((n, 3, 3))
    Ks[:, 0, 0] = Ks[:, 1, 1] = fx
    Ks[:, 0, 2], Ks[:, 1, 2], Ks[:, 2, 2] = width / 2 + 0.0015 * width, height / 2 + 0.002 * height, 1.0

    stage = Path(tempfile.mkdtemp(prefix="augur-synth-"))
    root = stage / run_id
    files = {}  # path in the run folder -> bytes (small files) ; movies and PNGs are written directly

    def put(rel_path: str, data) -> None:
        path = root / rel_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data if isinstance(data, bytes) else data.encode())
        files[rel_path] = path

    arrival = 0.049  # the app stamps records ~49 ms after the ARFrame (synchronizedTimestamp - frame time)
    session_start = t0 - 31.0  # the ARKit session started before recording, as in the real run
    pose_lines, frame_lines, depth_lines, gt_frames, gt_points = [], {}, [], [], []
    segments, cover = {}, None
    per_frame = int(np.clip(30000 // max(1, in_video.sum()), 8, 200))
    previous_rgb, previous_c2w = None, None
    seg_index = {}  # segment -> next decode index
    try:
        for i in range(n):
            t, c2w, K = times[i], true_c2w[i], Ks[i]
            seg = int(segment_of[i])
            index = None
            if in_video[i]:
                if seg not in segments:
                    members = np.flatnonzero((segment_of == seg) & in_video)
                    drops = [m for m, frame in enumerate(members) if dropped[frame]]
                    segments[seg] = Segment(root / "video" / "capture_bundle" / f"{seg_prefix}-{seg + 1:06d}.mov",
                                            (width, height), k["rotation"], drops)
                    seg_index[seg] = 0
                    files[f"video/capture_bundle/{seg_prefix}-{seg + 1:06d}.mov"] = segments[seg].path
                    segments[seg].path.parent.mkdir(parents=True, exist_ok=True)
                if dropped[i]:
                    rgb = previous_rgb  # cut again by the select filter: never in the movie
                else:
                    rgb, _, points, quad = render(c2w, K, (width, height))
                    if blurred[i]:  # 1/60 s exposure through the shake, five sub-frames
                        stack = [render(pose_at(rel[i] + dt), K, (width, height))[0].astype(np.float32)
                                 for dt in np.linspace(-1 / 120, 1 / 120, 5)]
                        rgb = (np.mean(stack, axis=0) + 0.5).astype(np.uint8)
                    pick = rng.choice(len(points), per_frame, replace=False)
                    pick = pick[quad[pick] >= 0]
                    colours = albedo(points[pick], quad[pick])
                    gt_points += [[*np.round(p, 5).tolist(), *c.tolist(), i] for p, c in zip(points[pick], colours)]
                    index = seg_index[seg]
                    seg_index[seg] += 1
                    if cover is None:
                        cover = np.rot90(rgb, -turns)
                segments[seg].write(rgb)
                previous_rgb = rgb
                segment_id = f"{seg_prefix}-{seg + 1:06d}"
                at = t + arrival
                record = {"frameID": i, "segmentID": segment_id, "sourceTimestampSeconds": float(t),
                          "sessionTimestampMonotonic": float(at - (times[1] + arrival - 0.0214))}
                if dropped[i]:
                    record.update(dropped=True, dropReason="writerBackpressure", encodeStartedAtMonotonic=float(at),
                                  encodeEndedAtMonotonic=float(at), writeCompletedAtMonotonic=float(at))
                else:
                    record.update(dropped=False, encodeStartedAtMonotonic=float(at + 0.0004),
                                  encodeEndedAtMonotonic=float(at + 0.0017), writeCompletedAtMonotonic=float(at + 0.0017))
                frame_lines.setdefault(segment_id, []).append(_json(record))
                if i == last_of[seg]:
                    segments[seg].close()
            has_depth = i % 2 == 0
            if has_depth:
                depth_lines.append(_depth_frame(put, i, t, arrival, session_start, true_c2w[i], K, (width, height),
                                                depth_size, k["depth_noise"], rng))
            # The pose record, field for field as PoseCaptureImpl.buildPoseRecord writes it.
            m = recorded[i]
            quat = _quaternion(m[:3, :3])
            warnings = []
            if previous_c2w is not None:
                move = float(np.linalg.norm(m[:3, 3] - previous_c2w[:3, 3]))
                angle = math.degrees(math.acos(min(1.0, abs(float(np.dot(quat, _quaternion(previous_c2w[:3, :3])))))) * 2)
                if move > 0.5:
                    warnings.append(f"Translation jump {_f32(move)}m exceeded threshold.")
                if angle > 25:
                    warnings.append(f"Rotation jump {_f32(angle)}deg exceeded threshold.")
            previous_c2w = m
            limited = tracking[i] == "limited"
            relocalizing = bool(reasons[i] and "relocalizing" in reasons[i])
            pose = {
                "alignmentErrorMilliseconds": 0, "captureTimestamp": float(t), "rgbFrameTimestamp": float(t),
                "sessionTimestamp": float(t), "synchronizedTimestamp": float(t + arrival),
                "driftMilliseconds": float((t + arrival - session_start) * 1000),
                "exposure": {"exposureDurationSeconds": 1 / 60 if blurred[i] else 1 / 240,
                             "exposureOffset": _f32(0.1 * math.sin(t)), "whiteBalanceTemperature": _f32(4766.015)},
                "frameID": i,
                "intrinsics": {"cx": _f32(K[0, 2]), "cy": _f32(K[1, 2]), "fx": _f32(K[0, 0]), "fy": _f32(K[1, 1]),
                               "matrix": [_f32(v) for v in K.reshape(-1)]},
                "optics": {"fieldOfViewDegreesHorizontal": _f32(math.degrees(2 * math.atan(width / (2 * K[0, 0])))),
                           "fieldOfViewDegreesVertical": _f32(math.degrees(2 * math.atan(height / (2 * K[1, 1])))),
                           "focalLengthX": _f32(K[0, 0]), "focalLengthY": _f32(K[1, 1])},
                "references": {"rgbFrameID": i, **({"depthFrameID": i} if has_depth else {})},
                "relocalizationState": "relocalizing" if relocalizing else "stable",
                "trackingConfidence": ("low" if relocalizing else "medium") if limited else "high",
                **({"trackingReason": reasons[i]} if limited else {}),
                "trackingState": tracking[i],
                "transform": {**{f"m{r}{c}": _f32(m[r, c]) for r in range(4) for c in range(4)},
                              "rotationQuaternionW": _f32(quat[3]), "rotationQuaternionX": _f32(quat[0]),
                              "rotationQuaternionY": _f32(quat[1]), "rotationQuaternionZ": _f32(quat[2]),
                              "translationX": _f32(m[0, 3]), "translationY": _f32(m[1, 3]), "translationZ": _f32(m[2, 3])},
                "validationWarnings": warnings,
                "worldMappingStatus": "limited" if rel[i] < 3.0 else "extending",
            }
            pose_lines.append(_json(pose))
            gt_frames.append({
                "frame_id": i, "t": float(t), "c2w": np.round(c2w, 7).tolist(), "K": np.round(K, 5).tolist(),
                "segment": seg if in_video[i] else None, "index": index, "dropped": bool(dropped[i]),
                "skipped": bool(skipped[i]), "tracking": tracking[i], "reason": reasons[i],
                "pose_error_m": round(float(pose_err[i]), 5), "pose_error_deg": round(float(rot_err[i]), 4),
                "blurred": bool(blurred[i]), "blur_px": round(float(blur_px[i]), 2), "depth": has_depth})
            if i % 60 == 0:
                print(f"  {name}: frame {i}/{n}", file=sys.stderr, flush=True)
    finally:
        for movie in segments.values():
            if movie.proc.poll() is None:
                movie.proc.kill()

    imu_samples = _write_side_files(put, k, run_id, times, rel, true_c2w, tracking, reasons, arrival, session_start,
                                    frame_lines, pose_lines, depth_lines, cover, int(dropped.sum()),
                                    int((in_video & ~dropped).sum()))
    zip_path = out_dir / f"{run_id}.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as archive:
        for rel_path in sorted(files):  # the Files app's Compress puts the run folder at the top
            archive.write(files[rel_path], f"{run_id}/{rel_path}")
    shutil.rmtree(stage, ignore_errors=True)
    run = _run_json(run_id, times, k)
    truth = {
        "schema": "augur-e2e-ground-truth/1", "scenario": name, "knobs": {**k, "path": [list(p) for p in k["path"]]},
        "run_id": run_id, "run": run, "zip": zip_path.name,
        "conventions": {
            "world": "ARKit: metres, right-handed, +Y up (gravity), origin where tracking started",
            "c2w": "ARKit camera-to-world, camera x right, y up, looking down -Z, sensor-landscape layout (as pose.jsonl)",
            "K": "pixels of the coded (sensor-landscape) movie frame; pixel (u, v) centre at (u, v)",
            "upright": f"the movie's display rotation is {k['rotation']} deg clockwise; turn(K, c2w, size, rotation // 90)",
            "depth": "z-depth in mm, same field of view as the image: K_depth = scale_k(K, 256 / W, H_depth / H)",
            "points": "x, y, z (world m), r, g, b (albedo), frame_id the point is visible from (sampled at pixel centres)",
        },
        "rotation": k["rotation"], "size": [width, height], "depth_size": list(depth_size), "fps": FPS,
        "segments": len(segments), "video_frames": int((in_video & ~dropped).sum()), "poses": n,
        "depth_frames": len(depth_lines), "imu_samples": imu_samples, "jump_frame_id": jump_at, "floor_y": FLOOR, "ceiling_y": CEIL,
        "quads": QUADS.tolist(), "frames": gt_frames, "points": gt_points,
    }
    truth_path = out_dir / "ground_truth.json"
    truth_path.write_text(json.dumps(truth))
    return {"zip": zip_path, "ground_truth": truth_path}


def _quaternion(r: np.ndarray) -> np.ndarray:
    """(x, y, z, w) of a rotation matrix, w >= 0 (simd_quatf's convention for ARKit transforms)."""
    w = math.sqrt(max(0.0, 1 + r[0, 0] + r[1, 1] + r[2, 2])) / 2
    x = math.copysign(math.sqrt(max(0.0, 1 + r[0, 0] - r[1, 1] - r[2, 2])) / 2, r[2, 1] - r[1, 2])
    y = math.copysign(math.sqrt(max(0.0, 1 - r[0, 0] + r[1, 1] - r[2, 2])) / 2, r[0, 2] - r[2, 0])
    z = math.copysign(math.sqrt(max(0.0, 1 - r[0, 0] - r[1, 1] + r[2, 2])) / 2, r[1, 0] - r[0, 1])
    return np.array([x, y, z, w])


def _depth_frame(put, i, t, arrival, session_start, c2w, K, size, depth_size, noise, rng) -> str:
    """Render, degrade and write one LiDAR frame; returns its depth_metadata_stream line."""
    width, height = size
    K_depth = scale_k(K, depth_size[0] / width, depth_size[1] / height)
    depth = cast(c2w, K_depth, depth_size)[0].astype(np.float64)
    confidence = np.where(depth < 4.0, 2, np.where(depth < 6.5, 1, 0)).astype(np.uint8)  # ARConfidenceLevel
    if noise:
        if noise.get("flying"):  # mixed pixels on the far side of depth edges
            padded = np.pad(depth, 1, mode="edge")
            near = np.minimum.reduce([padded[:-2, 1:-1], padded[2:, 1:-1], padded[1:-1, :-2], padded[1:-1, 2:]])
            edge = (depth - near) > 0.25
            depth[edge] = near[edge] + rng.uniform(0.2, 0.8, int(edge.sum())) * (depth[edge] - near[edge])
            confidence[edge] = 1
        depth = depth + rng.normal(0, 1, depth.shape) * (noise.get("sigma", 0) + noise.get("rel", 0) * depth)
        if noise.get("holes"):  # four blobs per frame: dark, shiny or out-of-range patches
            yy, xx = np.mgrid[0:depth_size[1], 0:depth_size[0]]
            radius = math.sqrt(noise["holes"] * depth_size[0] * depth_size[1] / (4 * math.pi))
            for cx, cy, squash in zip(rng.uniform(0, depth_size[0], 4), rng.uniform(0, depth_size[1], 4), rng.uniform(0.5, 2, 4)):
                hole = ((xx - cx) / (radius * squash)) ** 2 + ((yy - cy) * squash / radius) ** 2 < 1
                depth[hole], confidence[hole] = 0.0, 0
    valid = np.isfinite(depth) & (depth >= MIN_DEPTH) & (depth <= MAX_DEPTH)
    millimetres = np.where(valid, np.round(depth * 1000), 0).astype(np.uint16)
    confidence[~valid] = 0
    name = f"frame_{i:08d}.png"
    png = _png(millimetres)
    put(f"depth/capture_bundle/depth/{name}", png)
    put(f"depth/capture_bundle/confidence/{name}", _png(confidence))
    seen = depth[valid]
    return _json({
        "compressedSize": len(png), "confidenceFilePath": f"depth/capture_bundle/confidence/{name}",
        "confidenceStatistics": {"confidenceAvailable": True, "highCount": int((confidence == 2).sum()),
                                 "lowCount": int((confidence == 0).sum()), "mediumCount": int((confidence == 1).sum())},
        "depthFilePath": f"depth/capture_bundle/depth/{name}",
        "depthStatistics": {"depthRangeMax": _f32(seen.max() if seen.size else MIN_DEPTH),
                            "depthRangeMin": _f32(seen.min() if seen.size else MIN_DEPTH),
                            "invalidPixelCount": int((~valid).sum()), "repairedPixelCount": 0,
                            "validPixelCount": int(valid.sum())},
        "exportDurationMilliseconds": 2.8, "frameID": i, "height": depth_size[1], "metadataFilePath": "",
        "mode": {"both": {}}, "pixelFormat": 1717855600,  # kCVPixelFormatType_DepthFloat32 ('fdep')
        "synchronization": {"alignmentErrorMilliseconds": arrival * 1000, "depthTimestamp": float(t),
                            "driftMilliseconds": float((t + arrival - session_start) * 1000), "frameID": i,
                            "sessionTimestamp": float(t), "synchronizedTimestamp": float(t + arrival),
                            "videoFrameReference": i},
        "width": depth_size[0]})


def _run_json(run_id: str, times: np.ndarray, k: dict) -> dict:
    started = 815504364.094128 + 3600.0 * k["seed"]  # wall clock, Apple epoch (2026-11-04 like the real run)
    # "synthetic" is not in the app's run.json: Augur tags these captures so they are never taken for real data.
    return {"id": run_id, "startedAt": started, "endedAt": started + float(times[-1] - times[0]) + 4.8, "synthetic": True}


def _write_side_files(put, k, run_id, times, rel, true_c2w, tracking, reasons, arrival, session_start,
                      frame_lines, pose_lines, depth_lines, cover, dropped, encoded) -> int:
    """Everything but the movies and depth PNGs, with the real run's names and field names.
    Returns the IMU sample count."""
    run = _run_json(run_id, times, k)
    put("run.json", json.dumps(run, separators=(",", ":")))  # declaration order, like the app
    put("sealed.json", _json({"bundleId": "cm" + run_id.replace("-", "").lower()[:23], "sealedAt": run["endedAt"] + 240.6,
                              "uploadSeconds": 240.21}))
    image = Image.fromarray(np.ascontiguousarray(cover))
    image.thumbnail((640, 640))
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=85)
    put("cover.jpg", buffer.getvalue())
    for segment_id, lines in frame_lines.items():
        put(f"metadata/capture_bundle/video/{segment_id}_frames.ndjson", "\n".join(lines) + "\n")
    put("metadata/capture_bundle/video/hevc_diagnostics.json", _json({
        "activeSegmentID": None, "averageDiskThroughputBytesPerSecond": 104135768.8, "averageEncoderLatencyMs": 1.29,
        "frameJitterMs": max(1.9, k["jitter_ms"]), "p95EncoderLatencyMs": 3.55, "peakDiskThroughputBytesPerSecond": 236024450.1,
        "peakEncoderLatencyMs": 9.62, "totalFramesDropped": dropped, "totalFramesEncoded": encoded,
        "totalFramesReceived": encoded + dropped}))
    put("metadata/capture_bundle/pose.jsonl", "\n".join(pose_lines) + "\n")
    put("metadata/capture_bundle/metadata/depth_metadata_stream.ndjson", "\n".join(depth_lines) + "\n")
    spans, open_span = [], None  # tracking_interruptions.json: absent when tracking never degraded
    for i, state in enumerate(tracking):
        stamp = float(times[i] + arrival)
        if state != "normal" and open_span is None:
            open_span = {"reason": reasons[i], "startedAt": stamp, "type": state}
        elif state == "normal" and open_span is not None:
            spans.append({**open_span, "durationSeconds": stamp - open_span["startedAt"], "endedAt": stamp})
            open_span = None
    if open_span:
        spans.append(open_span)
    if spans:
        put("metadata/capture_bundle/tracking_interruptions.json", _json(spans))
    # IMU at 100 Hz from 0.3 s before the first frame. ponytail: a kinematic stub (gravity, rotation
    # rate and user acceleration from the true trajectory); Augur only counts the lines.
    stamps = np.arange(times[0] - 0.3, times[-1], 0.01)
    device = true_c2w[:, :3, :3] @ STEP  # CoreMotion device axes (x right, y top, portrait) are the sensor's turned once
    nearest = np.clip(np.searchsorted(times, stamps), 0, len(times) - 1)
    position = np.stack([np.interp(stamps, times, true_c2w[:, r, 3]) for r in range(3)], 1)
    acceleration = np.gradient(np.gradient(position, 0.01, axis=0), 0.01, axis=0) / 9.81
    lines = []
    for s, (stamp, f) in enumerate(zip(stamps, nearest), start=1):
        r = device[f]
        nxt = device[min(f + 1, len(device) - 1)]
        w = r.T @ nxt
        rate = np.array([w[2, 1] - w[1, 2], w[0, 2] - w[2, 0], w[1, 0] - w[0, 1]]) / 2 * FPS
        gravity = r.T @ np.array([0.0, -1.0, 0.0])
        accel = r.T @ acceleration[s - 1]
        q = _quaternion(r)
        lines.append(_json({
            "accelerometer": dict(zip("xyz", accel.tolist())), "alignmentErrorMilliseconds": 0,
            "attitudeEuler": {"pitch": math.asin(max(-1.0, min(1.0, -gravity[2]))), "roll": math.atan2(gravity[0], -gravity[1]),
                              "yaw": math.atan2(r[0, 2], r[2, 2])},
            "attitudeQuaternion": {"w": q[3], "x": q[0], "y": q[1], "z": q[2]}, "captureTimestamp": float(stamp),
            "driftMilliseconds": float((stamp - session_start) * 1000), "gravity": dict(zip("xyz", gravity.tolist())),
            "gyroscope": dict(zip("xyz", rate.tolist())), "isInterpolated": False, "references": {},
            "rotationRate": dict(zip("xyz", rate.tolist())), "sampleID": s, "samplingFrequency": 100.0,
            "samplingInterval": 0.01, "sequenceNumber": s, "sessionTimestamp": float(stamp),
            "sourceTimestamp": float(stamp), "synchronizedTimestamp": float(stamp + 0.004), "validationWarnings": []}))
    put("imu/capture_bundle/imu.jsonl", "\n".join(lines) + "\n")
    put("metadata/capture_bundle/imu_sync_diagnostics.json", _json({
        "clockVariance": 0, "driftMilliseconds": float((stamps[-1] - session_start) * 1000), "droppedSampleCount": 0,
        "maxOffsetMilliseconds": 0, "meanOffsetMilliseconds": 0, "medianOffsetMilliseconds": 0,
        "p95OffsetMilliseconds": 0, "sampleCount": min(5000, len(stamps))}))
    audio = io.BytesIO()  # silent 48 kHz mono 16-bit, like the app's audio.wav
    frames = int((times[-1] - times[0] + 0.2) * 48000)
    with wave.open(audio, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(48000)
        out.writeframes(bytes(2 * frames))
    put("audio/capture_bundle/audio.wav", audio.getvalue())
    put("metadata/capture_bundle/audio/timing.json", _pretty({
        "bitDepth": 16, "channels": 1, "firstSampleHostTime": float(times[0] - 0.002), "sampleFrames": frames,
        "sampleRate": 48000}))
    _write_mesh(put, run_id, float(times[-1]))
    return len(stamps)


def _write_mesh(put, run_id: str, stamp: float) -> None:
    """The scene rectangles as the ARKit mesh export: binary PLY (x y z nx ny nz, uchar/int faces),
    OBJ + MTL, and the two reports. ponytail: this mesh is the exact truth; a real ARKit mesh is
    a few centimetres off, so a pipeline that reads mesh.ply gets an easy ride here."""
    vertices, normals, faces = [], [], []
    for q in QUADS:
        normal = np.eye(3)[int(q[0])]
        base = len(vertices)
        vertices += _corners(q).tolist()
        normals += [normal.tolist()] * 4
        faces += [(base, base + 1, base + 2), (base, base + 2, base + 3)]
    header = ("ply\nformat binary_little_endian 1.0\n"
              f"element vertex {len(vertices)}\nproperty float x\nproperty float y\nproperty float z\n"
              "property float nx\nproperty float ny\nproperty float nz\n"
              f"element face {len(faces)}\nproperty list uchar int vertex_indices\nend_header\n").encode()
    body = b"".join(struct.pack("<6f", *v, *nrm) for v, nrm in zip(vertices, normals))
    body += b"".join(struct.pack("<B3i", 3, *f) for f in faces)
    put("mesh/capture_bundle/mesh/mesh.ply", header + body)
    obj = ["# CaptureApp mesh export", "mtllib mesh.mtl", "usemtl capture_mesh"]
    obj += [f"v {x} {y} {z}" for x, y, z in vertices] + [f"vn {x} {y} {z}" for x, y, z in normals]
    obj += [f"f {a + 1}//{a + 1} {b + 1}//{b + 1} {c + 1}//{c + 1}" for a, b, c in faces]
    put("mesh/capture_bundle/mesh/mesh.obj", "\n".join(obj) + "\n")
    put("mesh/capture_bundle/mesh/mesh.mtl", "newmtl capture_mesh\nKa 0.8 0.8 0.8\nKd 0.8 0.8 0.8\nKs 0.2 0.2 0.2\nd 1.0\nillum 2\n")
    lo, hi = np.min(vertices, axis=0), np.max(vertices, axis=0)
    put("metadata/capture_bundle/mesh/mesh_compatibility_report.json", _json({
        "blenderCompatible": True, "coordinateOrientationValid": True, "issues": [], "meshLabCompatible": True,
        "normalsPresent": True, "objFaceCount": len(faces), "objVertexCount": len(vertices),
        "plyFaceCount": len(faces), "plyVertexCount": len(vertices)}))
    counts = {"inputFaceCount": len(faces), "inputVertexCount": len(vertices), "outputFaceCount": len(faces),
              "outputVertexCount": len(vertices)}
    put("metadata/capture_bundle/mesh/reconstruction_metadata.json", _json({
        "algorithm": "arkit_scene_reconstruction_merge", "anchorCount": len(QUADS),
        "boundingBox": {"maxX": float(hi[0]), "maxY": float(hi[1]), "maxZ": float(hi[2]),
                        "minX": float(lo[0]), "minY": float(lo[1]), "minZ": float(lo[2])},
        "captureTimestamp": stamp, "coordinateSystem": "ARKitWorld_YUp_RightHanded", "decimationRatio": 1,
        "decimationReport": {**counts, "facesRemoved": 0, "ratio": 1, "verticesRemoved": 0},
        "faceCount": len(faces),
        "integrityReport": {"degenerateTriangleCount": 0, "disconnectedComponentCount": len(QUADS),
                            "duplicateFaceCount": 0, "invalidFaceCount": 0, "invalidVertexCount": 0,
                            "isExportSafe": True, "issues": [], "nonManifoldEdgeCount": 0},
        "mergeReport": {**counts, "duplicateVerticesRemoved": 0, "inputAnchorCount": len(QUADS),
                        "strategy": "append", "weldedVertices": 0},
        "mergeStrategy": "append", "mtlPath": "mesh/capture_bundle/mesh/mesh.mtl",
        "objPath": "mesh/capture_bundle/mesh/mesh.obj", "pipelineVersion": "1.0.0",
        "plyPath": "mesh/capture_bundle/mesh/mesh.ply", "processingDurationSeconds": 0.01,
        "reconstructionId": run_id, "sessionId": run_id, "sessionTimestamp": stamp, "vertexCount": len(vertices)}))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--scenario", default="upright_small", help=f"one of {', '.join(SCENARIOS)}, or all")
    parser.add_argument("--out", type=Path, default=Path(os.environ.get("TMPDIR", "/tmp")) / "augur-e2e")
    args = parser.parse_args()
    for name in SCENARIOS if args.scenario == "all" else [args.scenario]:
        if name not in SCENARIOS:
            sys.exit(f"unknown scenario {name!r}; pick one of {', '.join(SCENARIOS)}")
        made = make_capture(name, args.out / name if args.scenario == "all" else args.out)
        print(f"{name}: {made['zip']}  {made['ground_truth']}")


if __name__ == "__main__":
    main()
