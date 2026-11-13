"""Splat compaction, both per-job options off by default (local/CAPTURE_DEPTH.md "Fit options"):

- Contribution pruning (LightGaussian / Taming-3DGS style): each Gaussian's score is its alpha-blending
  weight T_i * alpha_i summed over every pixel of every training view, i.e. how many pixels' worth of
  colour it supplies. contribution_scores() gets that exactly from the renderer's own backward: render
  one extra constant channel of ones, and d(sum of that channel) / d(Gaussian i's one) is its summed
  weight. gaussian_refiner prunes the lowest fraction mid-fit (MCMC relocates the freed slots, so the
  fit ends at the same cap) or at the end (smaller output, no regrow).
- SPZ export (Niantic's gzipped packed format, version 2: what the vendored GaussianSplats3D viewer reads):
  24-bit fixed-point positions, 8-bit log-scales, rotations (xyz, w >= 0 implied), opacity, colour and
  SH rest. Values are written in scene-splat.ply's own world (metres, +Y up, no axis change), so it
  overlays the full PLY exactly; scene-splat.ply stays the geometry source of truth.

numpy + torch only (no gsplat), so everything here runs and is tested on CPU (local/test_compact.py).
"""
from __future__ import annotations

import gzip
import math
import struct
import zlib
from pathlib import Path

import numpy as np
import torch

SH_C0 = 0.28209479177387814
SH_C1 = 0.4886025119029199
SPZ_MAGIC = 0x5053474E  # "NGSP" little-endian
SPZ_VERSION = 2  # the vendored viewer reads versions 1-2 (v3's 4-byte rotations are not supported there)
SPZ_COLOR_SCALE = 0.15  # colour byte = (f_dc * 0.15 + 0.5) * 255, as Niantic's spz and the viewer
SPZ_FLAG_ANTIALIASED = 1
SCORE_BINS = (0.0, 1e-3, 1e-2, 0.1, 1.0, 10.0, 100.0, 1e3, 1e4)  # summed blend weight, in pixels


# ---- contribution pruning ----------------------------------------------------------------------------

def contribution_scores(draw, views, count: int, device="cpu"):
    """Each Gaussian's alpha-blending weight summed over the views' pixels, plus whatever draw returns
    second per view. draw(view, ones) renders with `ones` ((count, 1), requires grad) as an extra colour
    channel and returns (that channel's image, extra); everything else it uses must be detached."""
    total = torch.zeros(count, device=device)
    extras = []
    for view in views:
        ones = torch.ones(count, 1, device=device, requires_grad=True)
        image, extra = draw(view, ones)
        image.sum().backward()
        total += ones.grad[:, 0]
        extras.append(extra)
    return total, extras


def view_contributions(rasterize, splat: dict, views, camera, colors_of, target_of, *, drop=None,
                       scores: bool = True, **raster):
    """Score a splat over training views with gsplat's rasterization (or anything with its signature).
    splat: detached activated means / quats / scales / opacities; camera(view) -> (viewmat 4x4, K 3x3,
    width, height); colors_of(view) -> (N, 3) detached RGB; target_of(view) -> (H, W, 3) target in 0-1,
    ignore mask (H, W) or None. drop (N bool) renders those Gaussians transparent. Returns (scores or
    None, mean per-view PSNR over the pixels not ignored)."""
    count = len(splat["means"])
    opacities = splat["opacities"] if drop is None else splat["opacities"].masked_fill(drop, 0.0)

    def draw(view, ones):
        viewmat, K, width, height = camera(view)
        colors = colors_of(view)
        render, _, _ = rasterize(means=splat["means"], quats=splat["quats"], scales=splat["scales"], opacities=opacities,
                                 colors=torch.cat([colors, ones.to(colors.dtype)], 1), viewmats=viewmat[None], Ks=K[None],
                                 width=width, height=height, **raster)
        target, ignore = target_of(view)
        keep = torch.ones(target.shape[:2], dtype=torch.bool, device=target.device) if ignore is None else ~ignore
        mse = float(torch.mean(torch.square(render[0, ..., :3].detach()[keep] - target[keep])))
        return render[0, ..., 3], -10.0 * math.log10(max(mse, 1e-10))

    device = splat["means"].device
    if scores:
        total, psnrs = contribution_scores(draw, views, count, device)
    else:
        with torch.no_grad():
            total, psnrs = None, [draw(view, torch.ones(count, 1, device=device))[1] for view in views]
    return total, round(float(np.mean(psnrs)), 3) if psnrs else None


def prune_mask(scores: torch.Tensor, fraction: float, among: torch.Tensor | None = None) -> torch.Tensor:
    """True for the lowest-scoring `fraction` of the Gaussians (of those in `among`, default all)."""
    among = torch.ones_like(scores, dtype=torch.bool) if among is None else among
    candidates = torch.where(among)[0]
    drop = torch.zeros_like(among)
    count = int(round(len(candidates) * min(max(fraction, 0.0), 1.0)))
    if count:
        drop[candidates[torch.argsort(scores[candidates], stable=True)[:count]]] = True
    return drop


def prune_step(iterations: int, at: float, start: int, stop: int, every: int) -> int | None:
    """The refine step (start < step < stop, step % every == 0) nearest at * iterations: there MCMC
    relocates the pruned slots the same step, before any gradient can revive them. None: no such step."""
    steps = [step for step in range(every, iterations, every) if start < step < stop]
    return min(steps, key=lambda step: abs(step - at * iterations)) if steps else None


def score_summary(scores) -> dict:
    """Percentiles and a log-spaced histogram of the scores (summed blend weight, pixels)."""
    scores = np.asarray(scores.detach().cpu() if torch.is_tensor(scores) else scores, np.float64)
    edges = np.array([*SCORE_BINS, np.inf])
    counts = np.histogram(scores, bins=edges)[0] if len(scores) else np.zeros(len(edges) - 1, int)
    percentiles = np.percentile(scores, [1, 10, 25, 50, 75, 90, 99]) if len(scores) else [0.0] * 7
    return {"unit": "alpha-blending weight summed over the scoring views' pixels (pixels of colour supplied)",
            "count": int(len(scores)), "zero_fraction": round(float(np.mean(scores <= 0)) if len(scores) else 0.0, 4),
            "percentiles": dict(zip(("p1", "p10", "p25", "p50", "p75", "p90", "p99"), (float(f"{v:.4g}") for v in percentiles))),
            "histogram": {"edges": [float(e) for e in SCORE_BINS] + ["inf"], "counts": [int(c) for c in counts]}}


# ---- SPZ (version 2) ---------------------------------------------------------------------------------

def _sigmoid(x):
    return 1.0 / (1.0 + np.exp(-np.asarray(x, np.float64)))


def spz_bytes(means, log_scales, quats_wxyz, opacity_logits, f_dc, f_rest=None, *, antialiased: bool = False,
              sh_bits: int = 8, level: int = 9, chunk: int = 262_144) -> tuple[bytes, int]:
    """Gzipped SPZ v2 of one splat in PLY units (f_rest in the Inria layout f_rest_<channel * K + k>).
    Positions keep 12 fractional bits (0.24 mm) unless the scene is wider than +-2048 m, when bits are
    given up for range. sh_bits 8 keeps every SH byte; Niantic's writer uses 5 (coarser, gzips smaller).
    Returns (file bytes, fractional bits used). Works through `chunk` rows at a time (a 3M splat needs
    ~28 B/Gaussian of output plus one chunk of float64 scratch), so memory-mapped columns stay cheap."""
    count = len(means)
    coefficients = 0 if f_rest is None else np.shape(f_rest)[1] // 3
    degree = {0: 0, 3: 1, 8: 2, 15: 3}[coefficients]
    reach = max((float(np.abs(np.asarray(means[i:i + chunk])).max()) for i in range(0, count, chunk)), default=0.0)
    bits = 12 if reach < 2047.0 else max(0, min(12, int(math.floor(23 - math.log2(reach + 1)))))
    widths = (9, 1, 3, 3, 3, coefficients * 3)  # bytes per Gaussian of each section, in file order
    sections = [np.empty((count, width), np.uint8) for width in widths]
    bucket = 1 << (8 - sh_bits)
    for start in range(0, count, chunk):
        rows = slice(start, min(start + chunk, count))
        n = rows.stop - rows.start
        fixed = np.clip(np.round(np.asarray(means[rows], np.float64) * (1 << bits)), -(1 << 23), (1 << 23) - 1).astype("<i4")
        sections[0][rows] = fixed.view(np.uint8).reshape(n, 3, 4)[:, :, :3].reshape(n, 9)  # low 3 bytes per axis
        sections[1][rows, 0] = np.clip(np.round(_sigmoid(opacity_logits[rows]) * 255), 0, 255)
        sections[2][rows] = np.clip(np.round((np.asarray(f_dc[rows], np.float64) * SPZ_COLOR_SCALE + 0.5) * 255), 0, 255)
        sections[3][rows] = np.clip(np.round((np.asarray(log_scales[rows], np.float64) + 10.0) * 16.0), 0, 255)
        q = np.asarray(quats_wxyz[rows], np.float64)
        q = q / np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-12)
        q = np.where(q[:, :1] < 0, -q, q)  # w >= 0, so the reader's sqrt(1 - |xyz|^2) gives it back
        sections[4][rows] = np.clip(np.round((q[:, 1:] + 1.0) * 127.5), 0, 255)
        if coefficients:  # per Gaussian, coefficient-major then channel (Inria's f_rest is channel-major)
            sh = np.asarray(f_rest[rows], np.float64).reshape(n, 3, coefficients).transpose(0, 2, 1).reshape(n, -1)
            quantized = np.clip(np.round(sh * 128.0 + 128.0), 0, 255)
            sections[5][rows] = np.clip(np.floor((quantized + bucket / 2) / bucket) * bucket, 0, 255)
    header = struct.pack("<IIIBBBB", SPZ_MAGIC, SPZ_VERSION, count, degree, bits,
                         SPZ_FLAG_ANTIALIASED if antialiased else 0, 0)
    stream = zlib.compressobj(level, zlib.DEFLATED, 31)  # 31: gzip container, as the viewer's DecompressionStream wants
    data = [stream.compress(header)] + [stream.compress(section) for section in sections] + [stream.flush()]
    return b"".join(data), bits


def read_spz(data: bytes) -> dict:
    """Decode SPZ v2 bytes back to PLY units (inverse of spz_bytes, as the viewer decodes it)."""
    raw = gzip.decompress(data)
    magic, version, count, degree, bits, flags, _ = struct.unpack_from("<IIIBBBB", raw)
    if magic != SPZ_MAGIC or version != SPZ_VERSION:
        raise ValueError(f"not an SPZ v{SPZ_VERSION} file (magic {magic:#x}, version {version})")
    coefficients = {0: 0, 1: 3, 2: 8, 3: 15}[degree]
    sizes = (count * 9, count, count * 3, count * 3, count * 3, count * coefficients * 3)
    if len(raw) != 16 + sum(sizes):
        raise ValueError(f"SPZ body is {len(raw) - 16} bytes, expected {sum(sizes)}")
    parts, offset = [], 16
    for size in sizes:
        parts.append(np.frombuffer(raw, np.uint8, size, offset))
        offset += size
    positions, alphas, colors, scales, rotations, sh = parts
    p = positions.reshape(count, 3, 3).astype(np.int32)
    fixed = p[..., 0] | (p[..., 1] << 8) | (p[..., 2] << 16)
    fixed = np.where(fixed & 0x800000, fixed - (1 << 24), fixed)
    xyz = rotations.reshape(count, 3) / 127.5 - 1.0
    w = np.sqrt(np.maximum(0.0, 1.0 - np.square(xyz).sum(axis=1)))
    alpha = np.clip(alphas / 255.0, 1e-6, 1 - 1e-6)
    rest = ((sh.reshape(count, coefficients, 3).astype(np.float64) - 128.0) / 128.0).transpose(0, 2, 1).reshape(count, -1)
    return {"means": fixed / float(1 << bits), "log_scales": scales.reshape(count, 3) / 16.0 - 10.0,
            "quats_wxyz": np.column_stack((w, xyz)), "opacity_logits": np.log(alpha / (1 - alpha)),
            "f_dc": (colors.reshape(count, 3) / 255.0 - 0.5) / SPZ_COLOR_SCALE, "f_rest": rest,
            "sh_degree": degree, "fractional_bits": bits, "antialiased": bool(flags & SPZ_FLAG_ANTIALIASED)}


def ply_arrays(path: Path) -> dict:
    """A Gaussian PLY's columns as spz_bytes() arguments."""
    from plyfile import PlyData  # only the file paths need it; the arrays above are plain numpy

    vertices = PlyData.read(path)["vertex"].data
    column = lambda *names: np.column_stack([np.asarray(vertices[name], np.float32) for name in names])  # the PLY's own precision
    rest = sorted((name for name in vertices.dtype.names if name.startswith("f_rest_")), key=lambda name: int(name[7:]))
    return {"means": column("x", "y", "z"), "log_scales": column("scale_0", "scale_1", "scale_2"),
            "quats_wxyz": column("rot_0", "rot_1", "rot_2", "rot_3"), "opacity_logits": np.asarray(vertices["opacity"], np.float32),
            "f_dc": column("f_dc_0", "f_dc_1", "f_dc_2"), "f_rest": column(*rest) if rest else None}


def quantisation_error(source: dict, decoded: dict) -> dict:
    """Round-trip error of every field, in units a reader can judge (mm, %, degrees, 8-bit RGB)."""
    p = np.abs(decoded["means"] - source["means"]).max(axis=1) * 1000
    s = np.abs(np.exp(decoded["log_scales"] - source["log_scales"]) - 1).max(axis=1) * 100
    q = source["quats_wxyz"] / np.maximum(np.linalg.norm(source["quats_wxyz"], axis=1, keepdims=True), 1e-12)
    dot = np.clip(np.abs((q * decoded["quats_wxyz"]).sum(axis=1)) / np.linalg.norm(decoded["quats_wxyz"], axis=1), 0, 1)
    angle = np.degrees(2 * np.arccos(dot))
    a = np.abs(_sigmoid(decoded["opacity_logits"]) - _sigmoid(source["opacity_logits"])) * 255
    c = np.abs(np.clip(0.5 + SH_C0 * decoded["f_dc"], 0, 1) - np.clip(0.5 + SH_C0 * source["f_dc"], 0, 1)).max(axis=1) * 255
    row = lambda x: {"p50": round(float(np.median(x)), 4), "p99": round(float(np.percentile(x, 99)), 4), "max": round(float(x.max()), 4)}
    report = {"position_mm": row(p), "scale_percent": row(s), "rotation_deg": row(angle),
              "opacity_8bit": row(a), "dc_colour_8bit": row(c)}
    if source.get("f_rest") is not None and decoded["f_rest"].size:
        report["sh_rest_abs"] = row(np.abs(decoded["f_rest"] - source["f_rest"]).max(axis=1))
    return report


def write_spz(source: Path, destination: Path, *, antialiased: bool = False, keep_sh: bool = True,
              sh_bits: int = 8, error_sample: int = 200_000) -> dict:
    """scene-splat.ply -> scene.spz, and the report reconstruction.json records ("compact_splat"); the
    quantisation error is measured on an evenly strided sample of error_sample Gaussians (bounded memory)."""
    arrays = ply_arrays(source)
    if not keep_sh:
        arrays["f_rest"] = None
    data, bits = spz_bytes(**arrays, antialiased=antialiased, sh_bits=sh_bits)
    destination.write_bytes(data)
    count, size, full = len(arrays["means"]), len(data), Path(source).stat().st_size
    sample = {key: None if value is None else value[::max(1, count // error_sample)] for key, value in arrays.items()}
    decoded = read_spz(spz_bytes(**sample, sh_bits=sh_bits)[0])
    return {"file": destination.name, "format": "spz v2 (Niantic; gzip), read by the dashboard's GaussianSplats3D viewer",
            "frame": "same world and units as scene-splat.ply (metres, +Y up; no axis change)",
            "gaussians": count, "bytes": size, "bytes_per_gaussian": round(size / max(count, 1), 2),
            "full_ply_bytes": full, "ratio_vs_full_ply": round(full / max(size, 1), 2),
            "sh_degree": decoded["sh_degree"], "sh_bits": sh_bits if arrays["f_rest"] is not None else None,
            "position_fractional_bits": bits, "antialiased": antialiased,
            "quantisation_error": {**quantisation_error({key: None if value is None else value.astype(np.float64)
                                                        for key, value in sample.items()}, decoded),
                                   "sampled_gaussians": len(sample["means"])}}


# ---- CPU reference rasterizer (tests and the compressed-file PSNR check; not used in a fit) ----------

def sh_colors(f_dc, f_rest, means, camera_centre) -> torch.Tensor:
    """RGB from DC (+ degree-1 SH, Inria layout), gsplat's convention, clamped at 0 like the fit."""
    rgb = 0.5 + SH_C0 * f_dc
    if f_rest is not None and f_rest.shape[1] >= 9:
        rest = f_rest[:, :9].reshape(-1, 3, 3)  # [Gaussian, channel, k]
        d = _unit(means - camera_centre)
        rgb = rgb + SH_C1 * (-d[:, 1:2] * rest[:, :, 0] + d[:, 2:3] * rest[:, :, 1] - d[:, 0:1] * rest[:, :, 2])
    return rgb.clamp_min(0.0)


def _unit(x: torch.Tensor) -> torch.Tensor:
    return x / x.norm(dim=-1, keepdim=True).clamp_min(1e-12)


def _quat_matrix(q: torch.Tensor) -> torch.Tensor:
    w, x, y, z = _unit(q).unbind(-1)
    return torch.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y),
                        2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x),
                        2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], -1).reshape(-1, 3, 3)


def render_cpu(means, quats_wxyz, scales, opacities, colors, viewmat, K, width: int, height: int, *,
               antialiased: bool = False, near: float = 0.01, max_radius: int = 256, pairs_per_chunk: int = 8_000_000):
    """Front-to-back alpha compositing of 3D Gaussians (EWA, gsplat's 0.3 px blur, alpha <= 0.99,
    skip < 1/255) on the CPU: torch, exact per pixel, differentiable in `colors` only. Gaussians are
    depth-sorted globally (gsplat sorts per tile: same order for non-intersecting ones). Returns
    (H, W, C) colour and (H, W) alpha. A reference for small images, ~seconds per 10^5 Gaussians."""
    with torch.no_grad():
        R, t = viewmat[:3, :3], viewmat[:3, 3]
        cam = means @ R.T + t
        z = cam[:, 2]
        visible = z > near
        rotation = _quat_matrix(quats_wxyz)
        cov = rotation @ torch.diag_embed(scales.square()) @ rotation.transpose(1, 2)
        fx, fy, cx, cy = K[0, 0], K[1, 1], K[0, 2], K[1, 2]
        zc = z.clamp_min(near)
        u = fx * cam[:, 0] / zc + cx
        v = fy * cam[:, 1] / zc + cy
        J = torch.zeros(len(means), 2, 3, dtype=means.dtype)
        J[:, 0, 0], J[:, 0, 2] = fx / zc, -fx * cam[:, 0] / zc.square()
        J[:, 1, 1], J[:, 1, 2] = fy / zc, -fy * cam[:, 1] / zc.square()
        T = J @ R
        cov2 = T @ cov @ T.transpose(1, 2)
        det0 = cov2[:, 0, 0] * cov2[:, 1, 1] - cov2[:, 0, 1].square()
        cov2 = cov2 + 0.3 * torch.eye(2, dtype=means.dtype)
        det = cov2[:, 0, 0] * cov2[:, 1, 1] - cov2[:, 0, 1].square()
        opacity = opacities * (det0.clamp_min(0) / det).sqrt() if antialiased else opacities
        a, b, c = cov2[:, 1, 1] / det, -cov2[:, 0, 1] / det, cov2[:, 0, 0] / det  # conic
        mid = 0.5 * (cov2[:, 0, 0] + cov2[:, 1, 1])
        radius = torch.ceil(3 * (mid + (mid.square() - det).clamp_min(0.1).sqrt()).sqrt()).clamp(max=max_radius)
        x0, x1 = (u - radius).floor().clamp(0, width), (u + radius).ceil().clamp(0, width)
        y0, y1 = (v - radius).floor().clamp(0, height), (v + radius).ceil().clamp(0, height)
        w_box, h_box = (x1 - x0).long(), (y1 - y0).long()
        live = visible & (w_box > 0) & (h_box > 0) & (opacity > 1 / 255)
        order = torch.where(live)[0]
        order = order[torch.argsort(z[order], stable=True)]
        sizes = (w_box * h_box)[order]
        transmittance = torch.ones(height * width, dtype=means.dtype)
    image = torch.zeros(height * width, colors.shape[1], dtype=colors.dtype)
    alpha_total = torch.zeros(height * width, dtype=means.dtype)
    cumulative = torch.cumsum(sizes, 0)
    start = 0
    while start < len(order):
        stop = int(torch.searchsorted(cumulative, cumulative[start] - sizes[start] + pairs_per_chunk, right=True))
        stop = max(stop, start + 1)
        with torch.no_grad():
            ids, n = order[start:stop], sizes[start:stop]
            rank = torch.repeat_interleave(torch.arange(len(ids)), n)
            local = torch.arange(int(n.sum())) - torch.repeat_interleave(torch.cumsum(n, 0) - n, n)
            g = ids[rank]
            px = x0[g].long() + local % w_box[g]
            py = y0[g].long() + local // w_box[g]
            dx, dy = px + 0.5 - u[g], py + 0.5 - v[g]
            power = -0.5 * (a[g] * dx * dx + c[g] * dy * dy) - b[g] * dx * dy
            alpha = (opacity[g] * power.exp()).clamp(max=0.99)
            use = (power <= 0) & (alpha >= 1 / 255)
            g, rank, alpha, pixel = g[use], rank[use], alpha[use], (py * width + px)[use]
            key = pixel * (len(ids) + 1) + rank  # per pixel, front to back
            sort = torch.argsort(key)
            g, alpha, pixel = g[sort], alpha[sort], pixel[sort]
            log_keep = torch.log1p(-alpha)
            running = torch.cumsum(log_keep, 0)
            first = torch.ones_like(pixel, dtype=torch.bool)
            first[1:] = pixel[1:] != pixel[:-1]
            segment = torch.cumsum(first.long(), 0) - 1
            base = (running - log_keep)[first][segment]  # cumulative log before each pixel's first entry
            before = (running - log_keep - base).exp()  # transmittance inside this chunk, exclusive
            weight = transmittance[pixel] * before * alpha
            transmittance = transmittance * torch.zeros_like(transmittance).index_add_(0, pixel, log_keep).exp()
            alpha_total.index_add_(0, pixel, weight)
        image = image.index_add(0, pixel, weight[:, None].to(colors.dtype) * colors[g])
        start = stop
    return image.reshape(height, width, -1), alpha_total.reshape(height, width)
