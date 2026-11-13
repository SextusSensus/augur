from __future__ import annotations

import contextlib
import math
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from plyfile import PlyData, PlyElement
from scipy.spatial import cKDTree


SH_C0 = 0.28209479177387814
BEAT_S = 30.0  # seconds between on_progress calls in the fit loop
SEED_FIELDS = ("x", "y", "z", "f_dc_0", "f_dc_1", "f_dc_2", "opacity",
               "scale_0", "scale_1", "scale_2", "rot_0", "rot_1", "rot_2", "rot_3")


def seed_rows(points: np.ndarray, colors: np.ndarray, dtype=None, log_scale: float = float("nan")) -> np.ndarray:
    """Gaussian PLY rows for coloured points (world metres, 0-255 RGB): round, unrotated, opacity
    0.5. A NaN log_scale lets refine_gaussians size each from its neighbours."""
    rows = np.zeros(len(points), dtype=dtype or [(name, "<f4") for name in SEED_FIELDS])
    rows["x"], rows["y"], rows["z"] = np.asarray(points, dtype=np.float32).T
    rows["f_dc_0"], rows["f_dc_1"], rows["f_dc_2"] = ((np.asarray(colors, dtype=np.float32) / 255.0 - 0.5) / SH_C0).T
    rows["scale_0"] = rows["scale_1"] = rows["scale_2"] = log_scale
    rows["rot_0"] = 1.0
    return rows


def orient_discs(rows: np.ndarray, opacity: float = 0.9, thickness: float = 0.1, neighbours: int = 16,
                 max_flatness: float = 0.3, chunk: int = 200_000) -> float:
    """In place: seed_rows (finite log scales) whose `neighbours` nearest seeds lie on a plane become
    flat discs in it, so flatten_reg / normal_reg start from a surface, not a tie between three equal
    axes. PCA of each neighbourhood: the two largest axes span the surface (scale_0, scale_1 kept),
    the smallest is the normal (rot's z axis; scale_2 = thickness x the others). Planar: smallest /
    middle axis standard deviation < max_flatness (edges, corners and clutter stay round). Discs
    start at `opacity`: 0.5 is where binary_reg's p(1 - p) has no gradient, and LiDAR measured a
    solid surface there. Returns the fraction made discs. (refine_gaussians still floors every axis
    at 0.12 x the local spacing, so a disc starts ~12% thick, not 10%.)"""
    points = np.column_stack((rows["x"], rows["y"], rows["z"])).astype(np.float64)
    if len(points) < 4:
        return 0.0
    planar_all = np.zeros(len(points), bool)
    for start, planar, vectors in _plane_axes(points, neighbours, max_flatness, chunk):
        turn = vectors[:, :, ::-1].copy()  # x, y in the surface (largest first), z the normal
        turn[np.linalg.det(turn) < 0, :, 2] *= -1  # a rotation, not a reflection (a disc has no front)
        m = turn[planar]
        w = np.sqrt(np.maximum(0.0, 1 + m[:, 0, 0] + m[:, 1, 1] + m[:, 2, 2])) / 2  # (w, x, y, z), as gsplat reads rot_*
        x = np.copysign(np.sqrt(np.maximum(0.0, 1 + m[:, 0, 0] - m[:, 1, 1] - m[:, 2, 2])) / 2, m[:, 2, 1] - m[:, 1, 2])
        y = np.copysign(np.sqrt(np.maximum(0.0, 1 - m[:, 0, 0] + m[:, 1, 1] - m[:, 2, 2])) / 2, m[:, 0, 2] - m[:, 2, 0])
        z = np.copysign(np.sqrt(np.maximum(0.0, 1 - m[:, 0, 0] - m[:, 1, 1] + m[:, 2, 2])) / 2, m[:, 1, 0] - m[:, 0, 1])
        chosen = start + np.flatnonzero(planar)
        rows["rot_0"][chosen], rows["rot_1"][chosen], rows["rot_2"][chosen], rows["rot_3"][chosen] = w, x, y, z
        planar_all[chosen] = True
    rows["scale_2"][planar_all] = np.minimum(rows["scale_0"], rows["scale_1"])[planar_all] + math.log(thickness)
    p = min(max(float(opacity), 0.01), 0.99)
    rows["opacity"][planar_all] = math.log(p / (1 - p))
    return float(planar_all.mean())


def _plane_axes(points: np.ndarray, neighbours: int, max_flatness: float, chunk: int):
    """Per chunk of `points` (float64, n x 3): (start, planar mask, eigenvectors as columns, smallest
    eigenvalue first) of each point's `neighbours` nearest (PCA). Planar: smallest / middle axis standard
    deviation under max_flatness, so edges, corners and clutter are not."""
    tree = cKDTree(points)
    for start in range(0, len(points), chunk):  # bounded RAM: chunk x neighbours x 3 doubles at a time
        _, index = tree.query(points[start:start + chunk], k=min(neighbours, len(points)), workers=-1)
        near = points[index] - points[index].mean(axis=1, keepdims=True)
        values, vectors = np.linalg.eigh(np.einsum("nki,nkj->nij", near, near))
        yield start, np.sqrt(values[:, 0].clip(0) / np.maximum(values[:, 1], 1e-18)) < max_flatness, vectors


def planar_normals(points: np.ndarray, neighbours: int = 16, max_flatness: float = 0.3, chunk: int = 200_000) -> np.ndarray:
    """Unit normal (n x 3, float32) of each point's local plane, as orient_discs fits it; NaN where not planar."""
    points = np.asarray(points, np.float64)
    normals = np.full((len(points), 3), np.nan, np.float32)
    if len(points) >= 4:
        for start, planar, vectors in _plane_axes(points, neighbours, max_flatness, chunk):
            normals[start:start + len(planar)][planar] = vectors[planar, :, 0]
    return normals


SURFACE_FLOOR = 0.1  # surface_term leaves a disc this thick (of its longest axis): razor-thin ones turn to needles


class SurfaceGrid:
    """Planar seeds (planar_normals) on a voxel hash of `cell` metres, for surface_term. Every voxel within one
    voxel of a planar seed keeps the seed nearest its centre (point and normal), so lookup() finds the surface
    for any Gaussian within ~a voxel of it with one searchsorted per step (the means move; the seeds do not).
    Built on the host; on the GPU it holds keys, points and normals: ~32 B per voxel."""

    BITS = 21  # voxel index bits per axis: 2^21 x 5 cm = 100 km

    def __init__(self, points: np.ndarray, normals: np.ndarray, cell: float, device):
        ok = np.isfinite(normals).all(axis=1)
        p, n = np.asarray(points, np.float64)[ok], np.asarray(normals, np.float32)[ok]
        self.cell, self.origin = cell, (p.min(axis=0) - 2 * cell) if len(p) else np.zeros(3)
        voxel = np.floor((p - self.origin) / cell).astype(np.int64)

        def nearest(keys, dist):  # per key, the index of its smallest dist
            order = np.lexsort((dist, keys))
            first = np.r_[True, keys[order][1:] != keys[order][:-1]]
            return order[first]

        own = nearest(self._key(voxel), np.square(p - self.origin - (voxel + 0.5) * cell).sum(axis=1))
        p, n, voxel = p[own], n[own], voxel[own]  # one seed per occupied voxel
        offsets = np.stack(np.meshgrid(*[np.arange(-1, 2)] * 3, indexing="ij"), -1).reshape(-1, 1, 3)
        around = (voxel[None] + offsets).reshape(-1, 3)
        seed = np.tile(np.arange(len(p)), len(offsets))
        pick = nearest(self._key(around), np.square(p[seed] - self.origin - (around + 0.5) * cell).sum(axis=1))
        keys = self._key(around[pick])
        order = np.argsort(keys)
        self.voxels, self.planar_seeds = len(keys), int(ok.sum())
        self.keys = torch.as_tensor(keys[order], device=device)
        self.points = torch.as_tensor(p[seed[pick]][order], dtype=torch.float32, device=device)
        self.normals = torch.as_tensor(n[seed[pick]][order], dtype=torch.float32, device=device)
        self.origin_t = torch.as_tensor(self.origin, dtype=torch.float32, device=device)

    @classmethod
    def _key(cls, voxel):
        v = voxel if torch.is_tensor(voxel) else np.asarray(voxel, np.int64)
        return (v[..., 0] << (2 * cls.BITS)) | (v[..., 1] << cls.BITS) | v[..., 2]

    def lookup(self, means: torch.Tensor, band: float) -> tuple[torch.Tensor, torch.Tensor]:
        """(normals, near): the surface normal at each mean, and whether the mean is within `band` m of that
        surface's plane. Means off the grid or away from any planar seed are not near."""
        voxel = torch.floor((means - self.origin_t) / self.cell).long()
        inside = ((voxel >= 0) & (voxel < (1 << self.BITS))).all(dim=1)
        key = self._key(voxel.clamp(0, (1 << self.BITS) - 1))
        at = torch.searchsorted(self.keys, key).clamp_max(len(self.keys) - 1)
        found = inside & (self.keys[at] == key)
        normals = self.normals[at]
        return normals, found & (((means - self.points[at]) * normals).sum(dim=-1).abs() < band)


class SeedBand:
    """The voxels (`cell` m) within one voxel of a seed point, for surface_lock_m: near() is True for every mean
    under `cell` from the seed cloud and False for every one over ~3.5 `cell` (the voxel geometry decides in
    between). The fit's coarse per-refine-step test; the export cut measures the exact distance (cKDTree)."""

    def __init__(self, points: np.ndarray, cell: float, device):
        p = np.asarray(points, np.float64)
        self.cell, self.origin = cell, p.min(axis=0) - 2 * cell
        voxel = np.unique(np.floor((p - self.origin) / cell).astype(np.int64), axis=0)
        offsets = np.stack(np.meshgrid(*[np.arange(-1, 2)] * 3, indexing="ij"), -1).reshape(-1, 1, 3)
        keys = np.unique(SurfaceGrid._key((voxel[None] + offsets).reshape(-1, 3)))
        self.voxels = len(keys)
        self.keys = torch.as_tensor(keys, device=device)
        self.origin_t = torch.as_tensor(self.origin, dtype=torch.float32, device=device)

    def near(self, means: torch.Tensor) -> torch.Tensor:
        voxel = torch.floor((means - self.origin_t) / self.cell).long()
        inside = ((voxel >= 0) & (voxel < (1 << SurfaceGrid.BITS))).all(dim=1)
        key = SurfaceGrid._key(voxel.clamp(0, (1 << SurfaceGrid.BITS) - 1))
        at = torch.searchsorted(self.keys, key).clamp_max(len(self.keys) - 1)
        return inside & (self.keys[at] == key)


def surface_term(quats: torch.Tensor, sizes: torch.Tensor, normals: torch.Tensor) -> torch.Tensor:
    """Each Gaussian's extent along the surface normal, sqrt(n^T Sigma n) with Sigma = R diag(s^2) R^T, over its
    longest axis (detached), past SURFACE_FLOOR, averaged: 0 for a disc lying in the surface, ~1 for one standing
    across it. Its gradient turns the Gaussian into the surface or thins it along the normal."""
    w, x, y, z = F.normalize(quats, dim=-1).unbind(-1)
    rot = torch.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y),
                       2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x),
                       2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], dim=-1).reshape(-1, 3, 3)
    along = (rot * normals[:, :, None]).sum(dim=1)  # n . axis i (the rotation's columns)
    extent = (sizes * along).square().sum(dim=-1).clamp_min(1e-20).sqrt()
    return F.relu(extent / sizes.amax(dim=1).detach() - SURFACE_FLOOR).mean()


def _fit_size(height: int, width: int, max_side: int) -> tuple[int, int]:
    scale = min(1.0, max_side / max(height, width))
    return max(32, round(height * scale)), max(32, round(width * scale))


def _shrink(image, height: int, width: int, device="cpu") -> torch.Tensor:
    """An HWC image as a float32 tensor on `device`, area-resized to (height, width): each output pixel
    averages the input pixels by their exact overlap with it, so pixel centres stay where K puts them.
    torch's "area" mode (adaptive pooling) averages whole 2-3 px windows, centred up to 0.45 px off at
    1401 -> 1280 (a third of a pixel at 1280 -> 960); cv2's INTER_AREA puts stray columns 0.8 px off."""
    image = image.to(device, torch.float32) if torch.is_tensor(image) else torch.as_tensor(np.asarray(image, np.float32), device=device)
    if tuple(image.shape[:2]) == (height, width):
        return image

    def overlap(n_in: int, n_out: int) -> torch.Tensor:  # (n_out, n_in) weights, each row summing to 1
        edges = torch.arange(n_out + 1, dtype=torch.float64, device=device) * (n_in / n_out)
        left = torch.arange(n_in, dtype=torch.float64, device=device)
        share = (torch.minimum(edges[1:, None], left + 1) - torch.maximum(edges[:-1, None], left)).clamp_min(0)
        return (share / share.sum(dim=1, keepdim=True)).float()

    rows = (overlap(image.shape[0], height) @ image.reshape(image.shape[0], -1)).reshape(height, image.shape[1], -1)
    return (rows.permute(0, 2, 1) @ overlap(image.shape[1], width).T).permute(0, 2, 1).contiguous()


def _logit(value: torch.Tensor, epsilon: float = 1e-4) -> torch.Tensor:
    return torch.logit(value.clamp(epsilon, 1.0 - epsilon))


def _camera_matrices(extrinsics: np.ndarray, intrinsics: np.ndarray, scale_xy, device: torch.device):
    """gsplat viewmats and Ks, K scaled by (new width / old, new height / old). gsplat puts pixel centres
    at +0.5, where an area resize scales K exactly per axis; _fit_size rounds each side on its own, so
    one factor for both drifted up to half a pixel (1401x724 fitted at 1280: 661 rows, not 661.47)."""
    count = len(extrinsics)
    viewmats = torch.eye(4, device=device).repeat(count, 1, 1)
    viewmats[:, :3, :4] = torch.as_tensor(extrinsics, dtype=torch.float32, device=device)
    Ks = torch.as_tensor(intrinsics, dtype=torch.float32, device=device).clone()
    Ks[:, 0, :] *= scale_xy[0]
    Ks[:, 1, :] *= scale_xy[1]
    return viewmats, Ks


def _edge_loss(render: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
    render_dx, target_dx = render[:, 1:] - render[:, :-1], target[:, 1:] - target[:, :-1]
    render_dy, target_dy = render[1:, :] - render[:-1, :], target[1:, :] - target[:-1, :]
    return F.l1_loss(render_dx, target_dx) + F.l1_loss(render_dy, target_dy)


def se3_exp(xi: torch.Tensor) -> torch.Tensor:
    """[..., 6] (rotation vector in radians, translation in metres) -> [..., 4, 4] rigid transform,
    the exact exponential of the twist. Zero is the identity; left-multiplying an OpenCV
    world-to-camera matrix by it nudges that camera in its own frame."""
    w, zero = xi[..., :3], torch.zeros_like(xi[..., 0])
    skew = torch.stack([zero, -w[..., 2], w[..., 1], w[..., 2], zero, -w[..., 0], -w[..., 1], w[..., 0], zero],
                       dim=-1).reshape(*xi.shape[:-1], 3, 3)
    twist = torch.cat([torch.cat([skew, xi[..., 3:, None]], dim=-1), torch.zeros_like(xi[..., None, :4])], dim=-2)
    return torch.linalg.matrix_exp(twist)


def rolling_shutter(render: torch.Tensor, alpha: torch.Tensor, K: torch.Tensor, rate: torch.Tensor,
                    readout_s: float, turns: int = 0) -> tuple[torch.Tensor, torch.Tensor]:
    """render [1, H, W, C] (channel 3, when present, the expected z-depth) and alpha [1, H, W, 1],
    drawn at a frame's mid-exposure camera, as its rolling-shutter sensor recorded them: sensor row r
    is read at tau = (r / rows - 0.5) * readout_s, when the camera is se3_exp(rate * tau) @ the mid one
    (rate: [6] twist per second, se3_exp's convention). Each pixel samples the render where its ray
    at its own time meets the scene (first order in rate * tau, depth from the render; pixels with
    no opaque depth move by the rotation only). The sensor's rows run along the upright image's
    columns after `turns` clockwise quarter turns. Per-pixel cost only; differentiable in the render."""
    _, height, width, _ = render.shape
    with torch.no_grad():
        v, u = torch.meshgrid(torch.arange(height, device=render.device, dtype=torch.float32) + 0.5,
                              torch.arange(width, device=render.device, dtype=torch.float32) + 0.5, indexing="ij")
        line = (v / height, 1 - u / width, 1 - v / height, u / width)[turns % 4]  # 0 = first sensor row read
        tau = ((line - 0.5) * readout_s)[..., None]
        ray = torch.stack([(u - K[0, 2]) / K[0, 0], (v - K[1, 2]) / K[1, 1], torch.ones_like(u)], dim=-1)
        inverse = (alpha[0] > 0.5) / render[0, ..., 3:4].clamp_min(1e-3) if render.shape[-1] > 3 else torch.zeros_like(tau)
        mid = ray - torch.cross((rate[:3] * tau).expand_as(ray), ray, dim=-1) - rate[3:] * tau * inverse
        mid = mid[..., :2] / mid[..., 2:].clamp_min(1e-6)
        grid = torch.stack([2 * (K[0, 0] * mid[..., 0] + K[0, 2]) / width - 1,
                            2 * (K[1, 1] * mid[..., 1] + K[1, 2]) / height - 1], dim=-1)[None]
    warp = lambda image: F.grid_sample(image.permute(0, 3, 1, 2), grid, mode="bilinear", padding_mode="border",
                                       align_corners=False).permute(0, 2, 3, 1)  # no copy of the inputs is kept
    return warp(render), warp(alpha)


def apply_affine(rgb: torch.Tensor, affine: torch.Tensor) -> torch.Tensor:
    """rgb [..., 3] through a per-view colour transform stored as its offset from identity:
    affine [3, 4] = (3x3 gain - I | bias), so zeros leave the colours untouched."""
    return rgb @ (torch.eye(3, dtype=rgb.dtype, device=rgb.device) + affine[:, :3]).T + affine[:, 3]


def fit_affine(render: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
    """Least-squares colour transform (as apply_affine takes it) from render [..., 3] to target:
    how evaluation removes exposure / white balance before scoring, with the scene untouched."""
    x = torch.cat([render.reshape(-1, 3), torch.ones_like(render.reshape(-1, 3)[:, :1])], dim=1).double()
    gram = x.T @ x + 1e-6 * len(x) * torch.eye(4, dtype=x.dtype, device=x.device)  # ridge: flat images stay solvable
    solution = torch.linalg.solve(gram, x.T @ target.reshape(-1, 3).double()).T  # [3, 4]
    solution[:, :3] -= torch.eye(3, dtype=x.dtype, device=x.device)
    return solution.to(render.dtype)


def _psnr(render: torch.Tensor, target: torch.Tensor) -> float:
    return round(-10.0 * math.log10(max(float(F.mse_loss(render, target)), 1e-10)), 3)


def _ssim_loss(render: torch.Tensor, target: torch.Tensor, keep: torch.Tensor | None = None) -> torch.Tensor:
    """1 - SSIM (11x11 box window) of [1, C, H, W] images, averaged over the pixels `keep` ((H, W) bool) marks."""
    kernel = 11
    padding = kernel // 2
    mu_x = F.avg_pool2d(render, kernel, stride=1, padding=padding)
    mu_y = F.avg_pool2d(target, kernel, stride=1, padding=padding)
    sigma_x = F.avg_pool2d(render * render, kernel, stride=1, padding=padding) - mu_x.square()
    sigma_y = F.avg_pool2d(target * target, kernel, stride=1, padding=padding) - mu_y.square()
    sigma_xy = F.avg_pool2d(render * target, kernel, stride=1, padding=padding) - mu_x * mu_y
    c1, c2 = 0.01 ** 2, 0.03 ** 2
    ssim = ((2 * mu_x * mu_y + c1) * (2 * sigma_xy + c2)) / (
        (mu_x.square() + mu_y.square() + c1) * (sigma_x + sigma_y + c2)
    )
    return 1.0 - (ssim.mean() if keep is None else ssim.mean(dim=1)[0][keep].mean())


def _hat(knots, times) -> tuple[np.ndarray, np.ndarray]:
    """Piecewise-linear interpolation over sorted, distinct knot times (at least two): for each time,
    the knot j below it and the weight a of knot j + 1 (value = (1 - a) v[j] + a v[j + 1]); times
    outside the knots take the end knot's value."""
    knots = np.asarray(knots, np.float64)
    t = np.clip(np.asarray(times, np.float64), knots[0], knots[-1])
    j = np.clip(np.searchsorted(knots, t, side="right") - 1, 0, len(knots) - 2)
    return j, (t - knots[j]) / (knots[j + 1] - knots[j])


def exposure_gains(model: dict, times) -> np.ndarray:
    """(N, 3) RGB gains of refine_gaussians' exposure model ("exposure" in its report) at capture
    times (its time unit): interpolated in time from the knots the training frames fitted, so a
    held-out frame's correction never sees that frame. Multiply a render by it to match the photo."""
    j, a = _hat(model["knot_times"], times)
    log_gains = np.asarray(model["log_gains"], np.float64)
    return np.exp((1 - a)[:, None] * log_gains[j] + a[:, None] * log_gains[j + 1])


def depth_normals(depth: torch.Tensor, K: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
    """Camera-frame unit normals (H, W, 3, facing the camera) of a z-depth map (H, W, metres, 0 =
    none) through K (pixel centres at +0.5), from central differences, and where they are valid:
    all four neighbours measured and within 10% of the centre's depth (no normal across an edge).
    Differentiable in depth; the border row/column is invalid."""
    h, w = depth.shape
    v, u = torch.meshgrid(torch.arange(h, dtype=depth.dtype, device=depth.device) + 0.5,
                          torch.arange(w, dtype=depth.dtype, device=depth.device) + 0.5, indexing="ij")
    points = torch.stack([(u - K[0, 2]) / K[0, 0] * depth, (v - K[1, 2]) / K[1, 1] * depth, depth], dim=-1)
    normals = F.normalize(torch.cross(points[2:, 1:-1] - points[:-2, 1:-1], points[1:-1, 2:] - points[1:-1, :-2], dim=-1), dim=-1)
    centre = depth[1:-1, 1:-1].detach()
    near = [depth[2:, 1:-1], depth[:-2, 1:-1], depth[1:-1, 2:], depth[1:-1, :-2]]
    valid = (centre > 0) & torch.stack([(n.detach() > 0) & ((n.detach() - centre).abs() < 0.1 * centre) for n in near]).all(dim=0)
    return F.pad(normals.permute(2, 0, 1), (1, 1, 1, 1)).permute(1, 2, 0), F.pad(valid, (1, 1, 1, 1))


def detail_weights(grad_sum: torch.Tensor, count: torch.Tensor, power: float) -> torch.Tensor:
    """Per-Gaussian multiplier on MCMC's opacity-proportional relocation/growth sampling: (mean
    screen-space gradient magnitude since its record began / the mean of that over the Gaussians
    seen) ** power, clamped to [0.1, 10]; 1 for a Gaussian not rendered since (no evidence either way).
    The gradient is the photometric error still pulling on a Gaussian: high at unresolved texture and
    edges, low on walls the fit already matches, so the fixed budget moves toward detail."""
    seen = count > 0
    weights = torch.ones_like(grad_sum)
    if seen.any():
        mean = grad_sum[seen] / count[seen]
        weights[seen] = (mean / mean.mean().clamp_min(1e-12)).pow(power).clamp(0.1, 10.0)
    return weights


# ---- fit fixes, each a per-job option off by default (refine_gaussians: lr_profile, reg_per_visible,
# pose_gauge, affine_gauge, shuffle_views; worker evaluate: holdout_pose_interp) ----

GSPLAT_RATES = {"scales": 5e-3, "quats": 1e-3, "opacities": 5e-2}  # gsplat simple_trainer's; its means: 1.6e-4 x scene scale
BEHIND_TOL_M = 0.10  # behind_prune: farther than this behind the LiDAR surface counts as behind it
PROBE_SCALE = 2.0 ** -60  # the blend-weight probe channel's loss scale: its pull on every other parameter is negligible


def lr_factor(profile: str, group: str, step: int, iterations: int) -> float:
    """Learning-rate multiplier at `step`. "default": every group cosine-decays to 0.1x (the original
    fit). "gsplat": the means decay exponentially to 0.01x (gsplat's simple_trainer); every other group
    keeps its rate, so shapes, rotations and opacities can still move late in the fit."""
    if profile == "gsplat":
        return 0.01 ** (step / max(iterations, 1)) if group == "means" else 1.0
    if profile != "default":
        raise ValueError(f"lr_profile must be 'default' or 'gsplat', got {profile!r}")
    return 0.1 + 0.9 * 0.5 * (1.0 + math.cos(math.pi * step / max(iterations, 1)))


def solid_grad(opacity_logits: torch.Tensor, weights: torch.Tensor, pixels: int, weight: float) -> torch.Tensor:
    """Gradient on the opacity logits of weight * sum_i (w_i / pixels) * (1 - p_i), w_i a Gaussian's
    alpha-blending weight summed over the view's pixels: lifts the opacity of the Gaussians that make the
    picture, in proportion to how much of it they make (occluded or off-view ones have w = 0 and are left
    to MCMC's opacity_reg). Normalised per pixel like the photometric loss, so per Gaussian it is on that
    loss's scale whatever the population (a mean over 3M Gaussians was ~1e-11 per Gaussian)."""
    p = torch.sigmoid(opacity_logits)
    return -weight * weights / pixels * p * (1.0 - p)


def flatten_term(sizes: torch.Tensor, visible: torch.Tensor, floor: float = 0.0) -> torch.Tensor:
    """Shortest / longest axis (the longest detached, so only the shortest is pulled) averaged over the
    Gaussians this view drew: dimensionless, ~1 / len(visible) per Gaussian like the photometric gradient.
    floor > 0: pull the ratio to `floor` instead of to 0 (razor-thin discs turn into bright needles when
    seen edge-on from a new viewpoint)."""
    ratio = (sizes.amin(dim=1) / sizes.amax(dim=1).detach())[visible]
    return (ratio - floor).abs().mean() if floor > 0 else ratio.mean()


def gauge_deltas_(deltas: list, viewmats: torch.Tensor) -> None:
    """Take the shared offset out of the per-view pose nudges, in place. A nudge (viewmat' =
    se3_exp(delta) @ viewmat, a camera-frame twist [w, v]) moves its camera by the world twist
    -Ad(viewmat^-1) delta; their mean (a rigid move of every camera, which the splat can follow: the
    fit's gauge freedom) is removed, to first order. Held-out frames keep their ARKit cameras, so the
    splat must stay in that frame; corrections relative to the mean are unchanged."""
    with torch.no_grad():
        stacked = torch.stack(list(deltas))
        R, t = viewmats[:, :3, :3], viewmats[:, :3, 3]
        w, v = stacked[:, :3], stacked[:, 3:]
        world_w = (R.transpose(1, 2) @ w[..., None])[..., 0]  # Ad(V^-1) [w, v] = [R^T w, R^T (v - t x w)]
        world_v = (R.transpose(1, 2) @ (v - torch.cross(t, w, dim=-1))[..., None])[..., 0]
        shift_w = R @ world_w.mean(dim=0)  # Ad(V) [w, v] = [R w, R v + t x R w] of the mean, per view
        shift_v = R @ world_v.mean(dim=0) + torch.cross(t, shift_w, dim=-1)
        torch._foreach_sub_(list(deltas), list(torch.cat([shift_w, shift_v], dim=1).unbind(0)))


def center_(tensors: list) -> None:
    """Subtract their mean from each, in place: the per-view appearance affines' gauge. Their mean is a
    colour transform the splat's own colours can carry, so leaving it in biases the published colours."""
    with torch.no_grad():
        mean = torch.stack(list(tensors)).mean(dim=0)
        torch._foreach_sub_(list(tensors), [mean] * len(tensors))


def view_order(count: int, iterations: int, shuffle: bool = False, seed: int = 0) -> np.ndarray:
    """The view each step trains: video order (step % count), or with shuffle a fresh seeded permutation
    every epoch (each view once per `count` steps, consecutive frames no longer back to back)."""
    if not shuffle:
        return np.arange(iterations) % count
    rng = np.random.default_rng(seed)
    return np.concatenate([rng.permutation(count) for _ in range(-(-iterations // count))])[:iterations]


def interpolate_pose_corrections(fit_times, raw, refined, query_times, query_raw) -> np.ndarray:
    """Held-out cameras corrected like their training neighbours. World-to-camera matrices ((N, 3|4, 4)):
    each training frame's world-frame correction M = refined^-1 @ raw (the move the fit gave its camera)
    is interpolated linearly in capture time (clamped at the ends; rotation re-orthonormalised) and applied
    as query_raw @ M^-1. Reads only the training cameras: no held-out pixel informs its own camera."""
    def full(m):
        m = np.asarray(m, np.float64)
        out = np.tile(np.eye(4), (len(m), 1, 1))
        out[:, :3, :4] = m[:, :3, :4]
        return out

    order = np.argsort(np.asarray(fit_times, np.float64), kind="stable")
    times = np.asarray(fit_times, np.float64)[order]
    corrections = (np.linalg.inv(full(refined)) @ full(raw))[order]
    query = np.asarray(query_times, np.float64)
    blended = np.stack([np.interp(query, times, corrections[:, r, c]) for r in range(4) for c in range(4)], -1).reshape(-1, 4, 4)
    u, _, vt = np.linalg.svd(blended[:, :3, :3])
    blended[:, :3, :3] = u @ vt  # corrections are small rotations: det stays +1
    return (full(query_raw) @ np.linalg.inv(blended))[:, :3, :4]


def fit_bytes_per_gaussian(sh_degree: int = 0, adam_state_dtype: str = "float32", recompute_colors: bool = False,
                           visible_fraction: float = 0.5) -> int:
    """Estimated peak VRAM per Gaussian while refine_gaussians fits (bytes; ~790 at SH 1, fp32 Adam).
    Parameters + gradients (4 B per float: means 3, log-scales 3, quats 4, opacity 1, colour 3, SH
    rest 9 at degree 1), Adam's two moments (means fp32, the rest in adam_state_dtype), ~160 B of
    whole-population activations and their backward gradients (activated quats/scales/opacity/colour,
    loss terms), ~168 B more for the full-population SH evaluation unless recompute_colors, and ~180 B
    per Gaussian on screen (packed ids, radii, means2d, conics, depths, compensations, tile
    intersections and their gradients). An estimate: reconstruction.json "vram" records the measured
    bytes_per_gaussian_observed of each fit, which a later job can pass instead."""
    floats = 14 + 3 * ((sh_degree + 1) ** 2 - 1)
    moment = {"float32": 4, "bfloat16": 2}[adam_state_dtype]
    tensors = 2 * 4 * floats + 2 * (4 * 3 + moment * (floats - 3))
    activations = 160 + (168 if sh_degree and not recompute_colors else 0)
    return int(tensors + activations + 180 * visible_fraction)


def vram_gaussian_budget(free_bytes: float, margin_mb: float, bytes_per_gaussian: float, overhead: float = 1.3) -> int:
    """Gaussians that fit in free_bytes after keeping margin_mb back (desktop); at least 1, as 0 / None
    means "unlimited" to refine_gaussians (the seeds are then the budget). bytes_per_gaussian is an
    allocated figure (fit_bytes_per_gaussian, or a fit's measured bytes_per_gaussian_observed) but the
    caching allocator reserves more: peak reserved / allocated was 1.22 (9e0301cf) and 1.29 (9b7cbe74)
    on the corridor, hence overhead (without it, a 1.2 GB margin planned ~7.8M Gaussians on 8 GB: OOM)."""
    return max(1, int((free_bytes - margin_mb * 2**20) // (bytes_per_gaussian * overhead)))


def mcmc_opacity_weight(opacity_reg: float, step: int, refine_stop_iter: int, reg_stop: bool) -> float:
    """MCMC's opacity_reg at this step. It is there so unused Gaussians fade to the relocation floor and
    get moved; with reg_stop it ends once relocation has (refine_stop_iter), when fading only shrinks the
    population: on corridor job 9b7cbe74, 1.15M of the 2.97M fitted ended under the export cut."""
    return 0.0 if reg_stop and step >= refine_stop_iter else opacity_reg


class LowPrecisionAdam(torch.optim.Optimizer):
    """torch's bias-corrected Adam update, computed in fp32, with both moments stored in state_dtype:
    bfloat16 halves their 8 bytes per float and keeps fp32's exponent range (fp16 would underflow a
    tiny exp_avg_sq to 0 and take a huge step). step(rows) updates only those rows (gsplat
    SelectiveAdam's idea: Gaussians off screen keep their value and moments instead of coasting on
    stale momentum). gsplat's strategy ops grow the moments with fp32 zeros (torch.cat promotes);
    recast() stores them back in state_dtype."""

    def __init__(self, params, lr: float, betas=(0.9, 0.999), eps: float = 1e-8, state_dtype=torch.float32):
        super().__init__(params, {"lr": lr, "betas": betas, "eps": eps})
        self.state_dtype = state_dtype

    @torch.no_grad()
    def recast(self):
        for state in self.state.values():
            for key in ("exp_avg", "exp_avg_sq"):
                if key in state and state[key].dtype != self.state_dtype:
                    state[key] = state[key].to(self.state_dtype)

    @torch.no_grad()
    def step(self, rows: torch.Tensor | None = None):
        self.recast()
        for group in self.param_groups:
            beta1, beta2 = group["betas"]
            for param in group["params"]:
                if param.grad is None:
                    continue
                state = self.state[param]
                if not state:
                    state["step"] = 0
                    state["exp_avg"] = torch.zeros_like(param, dtype=self.state_dtype)
                    state["exp_avg_sq"] = torch.zeros_like(param, dtype=self.state_dtype)
                state["step"] += 1
                grad = param.grad if rows is None else param.grad[rows]
                # fp32 working copies (the stored moments themselves when they are fp32 and dense)
                m, v = ((s if rows is None else s[rows]).float() for s in (state["exp_avg"], state["exp_avg_sq"]))
                m.lerp_(grad, 1 - beta1)
                v.mul_(beta2).addcmul_(grad, grad, value=1 - beta2)
                denom = (v / (1 - beta2 ** state["step"])).sqrt_().add_(group["eps"])
                update = m.div(denom).mul_(-group["lr"] / (1 - beta1 ** state["step"]))
                del denom
                if rows is None:
                    param.add_(update)
                    for key, value in (("exp_avg", m), ("exp_avg_sq", v)):
                        if value is not state[key]:
                            state[key].copy_(value)
                else:
                    param.index_add_(0, rows, update)
                    state["exp_avg"][rows], state["exp_avg_sq"][rows] = m.to(self.state_dtype), v.to(self.state_dtype)


def coarse_to_fine_divisor(step: int, iterations: int, fraction: float) -> int:
    """Resolution divisor of training step `step` when the first `fraction` of the steps train below
    full size (0 = off): 4 in the first half of that span, 2 in the second, then 1 (splatfacto's
    schedule, compressed into the start of the fit)."""
    if fraction <= 0 or step >= fraction * iterations:
        return 1
    return 4 if step < 0.5 * fraction * iterations else 2


def coarse_view(target: torch.Tensor, ignore: torch.Tensor | None, K: torch.Tensor, divisor: int, device="cpu"):
    """A training view at 1/divisor of its fit size: target [H, W, C] float area-averaged (_shrink,
    pixel centres where K puts them), K's rows scaled by the exact per-axis size ratio (gsplat's
    +0.5 pixel centres, as _camera_matrices), and a coarse pixel ignored if any pixel under it is."""
    height, width = target.shape[:2]
    h, w = max(32, round(height / divisor)), max(32, round(width / divisor))
    K = K.clone()
    K[0] *= w / width
    K[1] *= h / height
    if ignore is not None:
        ignore = _shrink(ignore.float()[..., None], h, w, device)[..., 0] > 0
    return _shrink(target, h, w, device), ignore, K


def available_ram() -> int:
    """Bytes this process can still take: MemAvailable, capped by the cgroup's limit (Docker); 0 if unknown."""
    try:
        meminfo = Path("/proc/meminfo").read_text()
        free = next(int(line.split()[1]) * 1024 for line in meminfo.splitlines() if line.startswith("MemAvailable:"))
    except (OSError, StopIteration, ValueError):
        return 0
    try:
        limit = Path("/sys/fs/cgroup/memory.max").read_text().strip()
        if limit != "max":
            free = min(free, int(limit) - int(Path("/sys/fs/cgroup/memory.current").read_text()))
    except (OSError, ValueError):
        pass
    return max(free, 0)


class ViewPrefetcher:
    """Each view's host tensors (a tuple; None entries pass through) copied to `device` one step
    ahead on a side stream, so the next view's upload overlaps this step's compute instead of
    stalling it. pin_all page-locks the whole stack once (the caller checks RAM); otherwise each
    copy goes through one of `ring` reused page-locked staging buffers, so pinned RAM stays ring x
    one view. On CPU (tests) copies are plain and `stream` may be a fake with record_event()."""

    def __init__(self, views: list, device, pin_all: bool = False, stream=None, ring: int = 2):
        self.cuda = torch.device(device).type == "cuda"
        self.device, self.ring, self.pin_all = device, ring, pin_all and self.cuda
        self.views = [tuple(None if t is None else t.pin_memory() for t in view) for view in views] if self.pin_all else views
        self.stream = torch.cuda.Stream(device) if stream is None and self.cuda else stream
        self.staging, self.slot_events, self.issued, self.pending = {}, [None] * ring, 0, {}

    def _issue(self, index: int):
        if index in self.pending:
            return
        slot = self.issued % self.ring
        self.issued += 1
        if self.slot_events[slot] is not None:
            self.slot_events[slot].synchronize()  # the slot's previous upload has left its staging buffer
        tensors = []
        with torch.cuda.stream(self.stream) if self.cuda else contextlib.nullcontext():
            for position, tensor in enumerate(self.views[index]):
                if tensor is not None and self.cuda and not self.pin_all:
                    buffer = self.staging.get((slot, position))
                    if buffer is None or buffer.shape != tensor.shape or buffer.dtype != tensor.dtype:
                        buffer = self.staging[slot, position] = torch.empty_like(tensor, pin_memory=True)
                    tensor = buffer.copy_(tensor)
                tensors.append(None if tensor is None else tensor.to(self.device, non_blocking=True))
            event = None if self.stream is None else self.stream.record_event()
        self.slot_events[slot] = event
        self.pending[index] = (tuple(tensors), event)

    def get(self, index: int, next_index: int | None = None) -> tuple:
        """View `index` on the device (ready for the current stream), then starts `next_index`'s upload."""
        self._issue(index)
        tensors, event = self.pending.pop(index)
        if event is not None:
            event.wait()  # the compute stream waits for the upload; the host does not
        if self.cuda:
            for tensor in tensors:
                if tensor is not None:
                    tensor.record_stream(torch.cuda.current_stream())  # allocated on the side stream, used here
        if next_index is not None:
            self._issue(next_index)
        return tensors


def refine_gaussians(
    source: Path,
    destination: Path,
    images: np.ndarray | list,
    extrinsics: np.ndarray,
    intrinsics: np.ndarray,
    *,
    iterations: int = 1200,
    max_side: int = 384,
    max_gaussians: int = 500_000,
    max_total_gaussians: int | None = None,
    depths: list | None = None,
    depth_weight: float = 0.0,
    extra_points: np.ndarray | None = None,
    extra_colors: np.ndarray | None = None,
    depth_weight_end: float | None = None,
    densify: str = "default",
    antialiased: bool = False,
    sh_degree: int = 0,
    appearance: bool = False,
    pose_refine: bool = False,
    masks: list | None = None,
    min_opacity: float = 0.015,
    opacity_reg: float = 0.01,
    binary_reg: float = 2e-4,
    exposure_knot_frames: int = 0,
    times: list | None = None,
    flatten_reg: float = 0.0,
    normal_reg: float = 0.0,
    detail_budget: float = 0.0,
    far_depths: list | None = None,
    far_depth_weight: float = 0.0,
    shutter_rates=None,
    shutter_readout_s: float = 0.0,
    shutter_turns: int = 0,
    adam_state_dtype: str = "float32",
    selective_adam: bool = False,
    recompute_colors: bool = False,
    vram_budget_margin_mb: float = 0.0,
    bytes_per_gaussian: float = 0.0,
    coarse_to_fine: bool = False,
    coarse_to_fine_fraction: float = 0.35,
    prefetch_views: bool = False,
    prune_fraction: float = 0.0,
    prune_at: float = 0.6,
    prune_final: float = 0.0,
    lr_profile: str = "default",
    reg_per_visible: bool = False,
    pose_gauge: bool = False,
    affine_gauge: bool = False,
    shuffle_views: bool = False,
    mcmc_reg_stop: bool = False,
    max_gaussian_m: float = 0.0,
    refit: bool = False,
    behind_prune: bool = False,
    flatten_floor: float = 0.0,
    mcmc_dead_opacity: float = 0.005,
    surface_reg: float = 0.0,
    surface_band_m: float = 0.05,
    surface_lock_m: float = 0.0,
    ssim_weight: float = 0.0,
    on_progress=None,
) -> dict:
    """Photometrically refine one Gaussian scene (DA3's, or LiDAR seeds) against its cameras.

    images: equal-size HWC RGB, an array or a list. max_gaussians caps the seed population;
    max_total_gaussians (None = unlimited) stops densification once the population reaches it,
    which bounds VRAM on small cards. depths (optional, one per image, None where absent): LiDAR
    z-depth in metres, 0 where not measured, covering each image's whole field of view at any
    resolution; it adds depth_weight * L1(1 / rendered depth, 1 / LiDAR depth) where the render is
    opaque. extra_points / extra_colors (world metres, 0-255 RGB) join the seed after the cap.

    The defaults reproduce the original fit. Options (local/CAPTURE_DEPTH.md): depth_weight_end
    cosine-decays the depth weight to that value; densify "mcmc" uses gsplat's MCMCStrategy with
    max_total_gaussians as its fixed budget; antialiased rasterizes in gsplat's "antialiased" mode
    (render the result the same way); sh_degree 1 adds view-dependent colour; appearance learns a
    per-view colour transform (apply_affine) used only in training; pose_refine learns a per-view
    se3_exp nudge of each camera. The refined world-to-camera matrices come back under
    "refined_extrinsics" (the caller pops them before writing the dict anywhere). masks (optional,
    one per image, None where absent, any resolution): True marks pixels the fit ignores (content
    that moved during the capture); there the target is the render itself, so no gradient flows.
    min_opacity: Gaussians fainter than this are left out of the written PLY (MCMC's own relocation
    floor is 0.005; under MCMC most of the population sits below the 0.015 default).

    Off by default (0), each measured per job: exposure_knot_frames > 0 multiplies each render by an
    RGB gain (auto-exposure + white balance) that is piecewise-linear in capture time, one knot per
    that many training frames, its median over the training frames held at 1 (the splat, and so the
    cinematic, is the median frame's exposure); times (one per image, any unit, default the image
    order) place the frames, and the report's "exposure" is the model exposure_gains() reads to
    correct a held-out frame from its training neighbours. flatten_reg pulls each Gaussian's
    shortest axis toward zero (thin surfels, 2DGS-style). normal_reg (needs depths): 1 - cos between
    the normals of the rendered depth and of the LiDAR depth (depth_normals), where both are valid and
    the render is opaque. detail_budget (mcmc only): MCMC relocates and grows by opacity x
    detail_weights(..., detail_budget), so the fixed budget goes where error remains.

    Fit memory, off by default: adam_state_dtype "bfloat16" stores Adam's moments of everything but
    the means in bf16 (LowPrecisionAdam); selective_adam steps only the Gaussians the view drew;
    recompute_colors recomputes the colour / SH evaluation in backward instead of keeping its
    activations. vram_budget_margin_mb > 0 replaces max_total_gaussians with what fits in the free
    VRAM at fit start less that margin, at bytes_per_gaussian each (0: fit_bytes_per_gaussian's
    estimate for these settings). The report's "vram" records the fit's peak memory either way.

    Fit speed, off until A/B-measured: coarse_to_fine trains the first coarse_to_fine_fraction of the
    steps at 1/4 then 1/2 of the fit size (coarse_to_fine_divisor; coarse_view scales K, targets,
    masks and depth consistently). prefetch_views uploads the next view's image / mask / depth on a
    side CUDA stream during the current step (ViewPrefetcher), pinning the whole stack when it is
    under a quarter of available_ram(), else through two pinned staging buffers.

    Compaction, off by default (compact.py): prune_fraction > 0 scores every Gaussian by its
    alpha-blending weight summed over the training views (one extra render + backward per view) at
    the refine step nearest prune_at x iterations, and prunes the lowest fraction. Under MCMC the
    pruned slots are made dead, so that same step relocates them onto live Gaussians (by opacity, or
    by remaining error with detail_budget) and the fit ends at the same cap; under "default" they
    are removed and densification may regrow them. prune_final > 0 drops that fraction of the
    exported Gaussians the same way after the last step (a smaller PLY, no regrow). The report's
    "prune" / "prune_final" hold counts, the score summary and training-view PSNR before / after.

    Fit fixes, off until A/B-measured (the review of 2026-11-09): lr_profile "gsplat" uses gsplat's
    rates for scales / quats / opacities (5e-3 / 1e-3 / 5e-2, constant) and means (1.6e-4 x extent,
    exponential decay to 0.01x) instead of slower rates all cosine-decayed to 0.1x (lr_factor).
    reg_per_visible: flatten_reg on the Gaussians this view drew (flatten_term), and binary_reg as a
    push toward solid for the Gaussians that make the view, by their blend weight (solid_grad, via a
    probe colour channel) instead of p(1 - p) over the whole population; MCMC's opacity_reg and the
    sparsity / size terms stay global (they fade Gaussians no view uses, for relocation). pose_gauge
    removes the cameras' shared rigid nudge every step (gauge_deltas_); affine_gauge the appearance
    affines' mean (center_). shuffle_views trains the views in a seeded permutation per epoch
    (view_order) instead of video order.

    mcmc_reg_stop (off until A/B-measured): MCMC's opacity_reg ends at refine_stop_iter
    (mcmc_opacity_weight). The report's "export_cut" counts the Gaussians under min_opacity at that step
    and after the last one, either way, so a run shows how much of the budget faded after relocation.

    surface_reg (off until A/B-measured): the Gaussians a view draws within surface_band_m of the seeds' own
    planes (planar_normals on the seed cloud: the LiDAR surface on an iPhone fit; SurfaceGrid) are pulled to lie
    flat in them (surface_term: extent along the plane's normal). Off-path renders of b55e9c11 showed walls of
    discs standing up to 60 deg off the wall, facing the capture cameras: smears from any other viewpoint.

    surface_lock_m (off until A/B-measured; > 0 asks for no floaters at all): no Gaussian is written whose centre
    is over surface_lock_m from every seed point (the LiDAR cloud on an iPhone fit; exact distance, at export).
    Under MCMC, every refine step also makes dead the Gaussians with no seed within ~that (SeedBand), so the fit
    moves their slots onto the surface instead of losing them at the end. Unlike behind_prune it never removes
    a Gaussian next to a measured surface; what it costs is any real surface the seeds missed (past the LiDAR's
    range, glass, black), which comes out empty instead of guessed.
    ssim_weight (off until A/B-measured): the photometric loss becomes (1 - w) (0.82 L1 + 0.18 edge) + w (1 - SSIM),
    11x11 box window; 3DGS uses 0.2. At 0 the SSIM term is not computed at all.

    mcmc_dead_opacity (gsplat's 0.005 by default): MCMC relocates the Gaussians at or under it. Under the
    export cut (min_opacity) it leaves a band no step empties: a Gaussian no view's photometric loss
    reaches (hidden behind the opaque surfels) is pulled down only by (opacity_reg + 5e-4) / N per
    Gaussian, ~2e-9 at 5M, under Adam's eps (1e-8), so its logit falls ~0.01 p (1 - p) per step: ~7k
    steps from 0.5 to 0.015, ~13k more to 0.005. Corridor jobs ce1899ff / 27f6ef91 had 1.43M of 5.04M /
    1.65M of 5.8M there at refine_stop_iter, all dropped at export. At or over min_opacity (0.02: some
    headroom for the steps after the last relocation) every refine step moves that band to where the
    error is.
    """
    import compact as compaction  # the name `compact` is the optimizer flag below
    from gsplat import spherical_harmonics
    from gsplat.rendering import rasterization
    from gsplat.strategy import DefaultStrategy, MCMCStrategy
    from gsplat.strategy import ops as strategy_ops
    from torch.utils.checkpoint import checkpoint

    class _DetailMCMC(MCMCStrategy):
        """MCMCStrategy sampling relocation and growth by opacity x detail_weights (grad_sum, count
        and power are set after construction; the training loop fills the record)."""

        def _sampled(self, weights, call, *args):
            original = strategy_ops._multinomial_sample  # relocate() / sample_add() look it up per call
            strategy_ops._multinomial_sample = lambda w, n, replacement=True: original(w * weights, n, replacement)
            try:
                return call(*args)
            finally:
                strategy_ops._multinomial_sample = original

        def _relocate_gs(self, params, optimizers, binoms):
            dead = torch.sigmoid(params["opacities"].flatten()) <= self.min_opacity  # MCMCStrategy's own test
            moved = self._sampled(detail_weights(self.grad_sum, self.count, self.power)[~dead],
                                  super()._relocate_gs, params, optimizers, binoms)
            self.grad_sum[dead], self.count[dead] = 0.0, 0.0  # those slots now hold copies: their record restarts
            return moved

        def _add_new_gs(self, params, optimizers, binoms):
            added = self._sampled(detail_weights(self.grad_sum, self.count, self.power), super()._add_new_gs,
                                  params, optimizers, binoms)
            grown = len(params["means"]) - len(self.grad_sum)  # appended copies start with no record
            self.grad_sum, self.count = (F.pad(x, (0, grown)) for x in (self.grad_sum, self.count))
            return added

    if not torch.cuda.is_available():
        raise RuntimeError("Gaussian refinement requires CUDA")
    device = torch.device("cuda")
    state_dtype = {"float32": torch.float32, "bfloat16": torch.bfloat16}[adam_state_dtype]
    torch.cuda.reset_peak_memory_stats()  # the report's peak is this fit's own
    free_bytes, total_bytes = torch.cuda.mem_get_info()
    start_allocated = torch.cuda.memory_allocated()
    free_bytes += torch.cuda.memory_reserved() - start_allocated  # the caching allocator's idle blocks are ours too
    bytes_per_gaussian = bytes_per_gaussian or fit_bytes_per_gaussian(sh_degree, adam_state_dtype, recompute_colors)
    if vram_budget_margin_mb > 0:
        max_total_gaussians = vram_gaussian_budget(free_bytes, vram_budget_margin_mb, bytes_per_gaussian)
    ply = PlyData.read(source)
    vertices = ply["vertex"].data
    required = {
        "x", "y", "z", "scale_0", "scale_1", "scale_2", "opacity",
        "rot_0", "rot_1", "rot_2", "rot_3", "f_dc_0", "f_dc_1", "f_dc_2",
    }
    missing = sorted(required.difference(vertices.dtype.names or ()))
    if missing:
        raise ValueError(f"Gaussian PLY is missing fields: {', '.join(missing)}")

    source_count = len(vertices)
    if source_count > max_gaussians:
        opacity = np.asarray(vertices["opacity"])
        selected = np.argpartition(opacity, -max_gaussians)[-max_gaussians:]
        vertices = vertices[np.sort(selected)].copy()
    else:
        vertices = vertices.copy()
    if extra_points is not None and len(extra_points):
        vertices = np.concatenate([vertices, seed_rows(extra_points, extra_colors, vertices.dtype)])

    means = torch.nn.Parameter(torch.as_tensor(
        np.column_stack((vertices["x"], vertices["y"], vertices["z"])),
        dtype=torch.float32, device=device,
    ))
    center = means.detach().median(dim=0).values
    scene_extent = torch.quantile(torch.linalg.norm(means.detach() - center, dim=1), 0.9).item()
    point_array = means.detach().cpu().numpy()
    neighbor_distances, _ = cKDTree(point_array).query(point_array, k=4, workers=-1)
    local_scale = np.sqrt(np.mean(np.square(neighbor_distances[:, 1:]), axis=1))
    positive = local_scale[np.isfinite(local_scale) & (local_scale > 0)]
    low_scale, high_scale = np.percentile(positive, [1, 97])
    local_scale = np.clip(np.nan_to_num(local_scale, nan=low_scale, posinf=high_scale), low_scale, high_scale)
    local_scale_tensor = torch.as_tensor(local_scale, dtype=torch.float32, device=device).unsqueeze(1).repeat(1, 3)
    surface_grid, surface_losses = None, []
    if surface_reg > 0:  # the seeds' own planes: on an iPhone fit, the LiDAR surface
        seed_normals = planar_normals(point_array)
        if np.isfinite(seed_normals).all(axis=1).any():
            surface_grid = SurfaceGrid(point_array, seed_normals, surface_band_m, device)
        del seed_normals
    seed_band = SeedBand(point_array, surface_lock_m / 2, device) if surface_lock_m > 0 else None
    lock_report = None if seed_band is None else {"m": surface_lock_m, "voxel_m": surface_lock_m / 2, "voxels": seed_band.voxels,
                                                  "made_dead": 0, "refine_steps": 0, "dropped_at_export": 0}
    min_scale_log = torch.log(local_scale_tensor * 0.12)
    max_scale_log = torch.log(local_scale_tensor * 2.25)

    # DA3 already predicts oriented, anisotropic Gaussian footprints. Replacing
    # them with identity rotations and isotropic KNN blobs destroys thin edges
    # and creates the translucent "painted cloud" look. Preserve the learned
    # footprint where it is finite, while bounding pathological sizes against
    # the local point spacing.
    source_scale_log = torch.as_tensor(
        np.column_stack((vertices["scale_0"], vertices["scale_1"], vertices["scale_2"])),
        dtype=torch.float32, device=device,
    )
    source_scale_log = torch.where(torch.isfinite(source_scale_log), source_scale_log, torch.log(local_scale_tensor))
    source_scale_log = torch.maximum(min_scale_log, torch.minimum(source_scale_log, max_scale_log))
    scales = torch.nn.Parameter(source_scale_log.clone())

    source_quats = torch.as_tensor(
        np.column_stack((vertices["rot_0"], vertices["rot_1"], vertices["rot_2"], vertices["rot_3"])),
        dtype=torch.float32, device=device,
    )
    valid_quats = torch.isfinite(source_quats).all(dim=1) & (torch.linalg.norm(source_quats, dim=1) > 1e-5)
    identity_quats = torch.zeros_like(source_quats)
    identity_quats[:, 0] = 1.0
    source_quats = torch.where(valid_quats[:, None], F.normalize(source_quats, dim=-1), identity_quats)
    quats = torch.nn.Parameter(source_quats.clone())

    source_opacity = torch.as_tensor(np.asarray(vertices["opacity"]), dtype=torch.float32, device=device)
    source_opacity = torch.nan_to_num(source_opacity, nan=-2.2, posinf=6.0, neginf=-6.0).clamp(-6.0, 6.0)
    opacity_logits = torch.nn.Parameter(source_opacity.clone())
    initial_rgb = 0.5 + SH_C0 * np.column_stack((vertices["f_dc_0"], vertices["f_dc_1"], vertices["f_dc_2"]))
    color_logits = torch.nn.Parameter(_logit(torch.as_tensor(initial_rgb, dtype=torch.float32, device=device)))

    if not 0.0 <= ssim_weight <= 1.0:
        raise ValueError(f"ssim_weight must be in [0, 1], got {ssim_weight}")
    first = np.asarray(images[0])
    if first.ndim != 3 or first.shape[-1] != 3 or any(np.asarray(image).shape != first.shape for image in images):
        raise ValueError(f"expected equal-size HWC RGB images, got {tuple(first.shape)} first")
    image_height, image_width = first.shape[:2]
    height, width = _fit_size(image_height, image_width, max_side)
    # Convert and downscale one view at a time (_shrink), then keep each target on the host as
    # 8-bit RGB (the photos' own precision) and move one per step: the view count no longer
    # costs VRAM (6 MB per 960 px view as fp32 before), so captures can fit hundreds of frames.
    divisor = 255.0 if any(np.asarray(image).max() > 1.5 for image in images) else 1.0
    ground_truth = []
    for image in images:
        image = np.asarray(image)
        if image.dtype == np.uint8 and divisor == 255.0 and image.shape[:2] == (height, width):
            ground_truth.append(torch.as_tensor(image))  # already the fit size: no copy
            continue
        resized = _shrink(image.astype(np.float32) / divisor, height, width, device)
        ground_truth.append((resized * 255.0).round().clamp(0, 255).to(torch.uint8).cpu())
    use_depth = depth_weight > 0 and depths is not None and any(depth is not None for depth in depths)
    if masks is not None and len(masks) != len(ground_truth):
        raise ValueError(f"{len(masks)} masks for {len(ground_truth)} images")
    ignore = []  # nearest-neighbour resize of each mask to the fit size, kept on the host like the images
    for mask in masks or [None] * len(ground_truth):
        mask = None if mask is None else np.asarray(mask, bool)
        if mask is None or not mask.any():
            ignore.append(None)
            continue
        rows = np.arange(height) * mask.shape[0] // height
        cols = np.arange(width) * mask.shape[1] // width
        ignore.append(torch.as_tensor(mask[np.ix_(rows, cols)]))
    viewmats, Ks = _camera_matrices(extrinsics, intrinsics, (width / image_width, height / image_height), device)

    params = torch.nn.ParameterDict({
        "means": means,
        "scales": scales,
        "quats": quats,
        "opacities": opacity_logits,
        "colors": color_logits,
    })
    learning_rates = {
        "means": max(scene_extent, 1e-3) * 8e-5,
        "scales": 1.5e-3,
        "quats": 1e-4,
        "opacities": 8e-3,
        "colors": 4e-3,
    }
    if sh_degree:  # degree-1 coefficients on top of the DC colour, zero (view-independent) at first
        params["shN"] = torch.nn.Parameter(torch.zeros(len(means), (sh_degree + 1) ** 2 - 1, 3, device=device))
        learning_rates["shN"] = 2e-4  # gsplat's simple_trainer: sh0 lr / 20
    if lr_profile == "gsplat":  # colours keep 4e-3: a logit here, not gsplat's SH DC (about the same step in RGB)
        learning_rates.update(GSPLAT_RATES, means=max(scene_extent, 1e-3) * 1.6e-4)
    compact = adam_state_dtype != "float32" or selective_adam  # LowPrecisionAdam; the means' moments stay fp32
    optimizers = {
        name: LowPrecisionAdam([{"params": [params[name]], "lr": rate}], lr=rate, betas=(0.9, 0.99),
                               state_dtype=torch.float32 if name == "means" else state_dtype) if compact
        else torch.optim.Adam([{"params": [params[name]], "lr": rate}], betas=(0.9, 0.99))
        for name, rate in learning_rates.items()
    }

    def cosine(step: int) -> float:
        return 0.1 + 0.9 * 0.5 * (1.0 + math.cos(math.pi * step / max(iterations, 1)))

    schedulers = {
        name: torch.optim.lr_scheduler.LambdaLR(
            optimizer, lr_lambda=lambda step, name=name: lr_factor(lr_profile, name, step, iterations))
        for name, optimizer in optimizers.items()
    }
    use_mcmc = densify == "mcmc" and not refit
    if refit:  # a short recovery fit of a finished splat: no growth or pruning, the centres barely move
        schedulers["means"].base_lrs = [rate * 0.1 for rate in schedulers["means"].base_lrs]  # LambdaLR resets lr from these
        for group, rate in zip(optimizers["means"].param_groups, schedulers["means"].base_lrs):
            group["lr"] = rate * lr_factor(lr_profile, "means", 0, iterations)
    if use_mcmc:
        # A fixed budget (sized to VRAM by the caller): dead Gaussians are moved onto live ones and
        # the population grows 5% per refine step until it reaches the cap, never past it.
        strategy = (_DetailMCMC if detail_budget > 0 else MCMCStrategy)(
            cap_max=max(int(max_total_gaussians or 2 * len(means)), len(means)),
            refine_start_iter=max(100, iterations // 12),
            refine_stop_iter=max(200, int(iterations * 0.8)),
            refine_every=100,
            min_opacity=mcmc_dead_opacity,
            verbose=False,
        )
        strategy_state = strategy.initialize_state()
        if detail_budget > 0:  # the error record detail_weights reads: 2 floats per Gaussian (24 MB at 3M)
            strategy.power, strategy.grad_sum, strategy.count = detail_budget, torch.zeros(len(means), device=device), torch.zeros(len(means), device=device)
    else:
        strategy = DefaultStrategy(
            prune_opa=0.01,
            grow_grad2d=0.00035,
            grow_scale3d=0.012,
            prune_scale3d=0.08,
            refine_start_iter=max(100, iterations // 8),
            refine_stop_iter=0 if refit else max(200, int(iterations * 0.82)),
            refine_every=max(50, iterations // 24),
            reset_every=max(iterations + 1, 3000),
            absgrad=True,
            revised_opacity=True,
            verbose=False,
        )
        strategy_state = strategy.initialize_state(scene_scale=scene_extent)
    strategy.check_sanity(params, optimizers)
    # Per-view extras, one tensor per view so Adam only steps the view that was rendered (a view
    # comes round once per len(views) steps; one shared tensor would coast on stale momentum).
    view_count = len(ground_truth)
    affines = [torch.nn.Parameter(torch.zeros(3, 4, device=device)) for _ in range(view_count)] if appearance else []
    deltas = [torch.nn.Parameter(torch.zeros(6, device=device)) for _ in range(view_count)] if pose_refine else []
    knots, knot_times = [], None  # exposure: a log RGB gain per knot, one tensor each like the per-view extras
    if exposure_knot_frames > 0:
        frame_times = np.arange(view_count, dtype=np.float64) if times is None else np.asarray(times, np.float64)
        if len(frame_times) != view_count:
            raise ValueError(f"{len(frame_times)} times for {view_count} images")
        knot_times = np.unique(np.quantile(frame_times, np.linspace(0, 1, math.ceil(view_count / exposure_knot_frames) + 1)))
        if len(knot_times) >= 2:
            knot_index, knot_weight = _hat(knot_times, frame_times)
            frame_index = torch.as_tensor(knot_index, device=device)
            frame_weight = torch.as_tensor(knot_weight, dtype=torch.float32, device=device)[:, None]
            knots = [torch.nn.Parameter(torch.zeros(3, device=device)) for _ in knot_times]
    # ponytail: rates and pulls are set so ~20 visits per view can move a camera ~1 cm / 0.5 deg and
    # a colour gain ~10%; untuned beyond the ablation in CAPTURE_DEPTH.md.
    extra_optimizers = [torch.optim.Adam(group, lr=rate) for group, rate in ((affines, 5e-3), (deltas, 5e-4), (knots, 1e-2)) if group]
    extra_schedulers = [torch.optim.lr_scheduler.LambdaLR(optimizer, lr_lambda=cosine) for optimizer in extra_optimizers]
    pose_start = iterations // 10  # let the geometry settle on the ARKit poses first
    sh_start = max(100, iterations // 8)

    use_far = use_depth and far_depths is not None and far_depth_weight > 0
    view_data = [(ground_truth[i], ignore[i], depths[i] if use_depth else None, far_depths[i] if use_far else None)
                 for i in range(view_count)]  # depth stays the caller's array (converted per step) unless prefetched
    prefetcher, prefetch_report = None, None
    if prefetch_views:
        host = lambda depth: None if depth is None else torch.as_tensor(np.asarray(depth, np.float32))
        view_data = [(image, mask, host(depth), host(far)) for image, mask, depth, far in view_data]
        stack_bytes = sum(t.nbytes for view in view_data for t in view if t is not None)
        pin_all = stack_bytes < available_ram() / 4  # page-locked RAM is taken from everything else on the box
        prefetcher = ViewPrefetcher(view_data, device, pin_all=pin_all)
        prefetch_report = {"pinned": "all views" if pin_all else "2 staging views", "stack_mb": round(stack_bytes / 2**20)}

    def score_views(step: int, drop=None, scores: bool = True):
        """compaction.view_contributions over every training view, as the fit draws them at this step
        (its cameras incl. pose nudges, its SH once started; no exposure / appearance transform)."""
        with torch.no_grad():
            splat = {"means": params["means"].detach(), "quats": F.normalize(params["quats"].detach(), dim=-1),
                     "scales": torch.exp(params["scales"].detach()), "opacities": torch.sigmoid(params["opacities"].detach())}
            base = torch.sigmoid(params["colors"].detach())

        def camera(index):
            viewmat = viewmats[index]
            if deltas and step >= pose_start:
                viewmat = se3_exp(deltas[index].detach()) @ viewmat
            return viewmat, Ks[index], width, height

        def colors_of(index):
            if not (sh_degree and step >= sh_start):
                return base
            with torch.no_grad():
                coeffs = torch.cat([((base - 0.5) / SH_C0)[:, None], params["shN"].detach()], dim=1)
                centre = torch.linalg.inv(camera(index)[0])[:3, 3]
                return (spherical_harmonics(sh_degree, splat["means"] - centre, coeffs) + 0.5).clamp_min(0.0)

        def target_of(index):
            mask = ignore[index]
            return ground_truth[index].to(device).float() / 255.0, None if mask is None else mask.to(device)

        return compaction.view_contributions(
            rasterization, splat, range(view_count), camera, colors_of, target_of, drop=drop, scores=scores, packed=True,
            near_plane=max(scene_extent * 1e-4, 1e-4), far_plane=max(scene_extent * 50.0, 100.0),
            rasterize_mode="antialiased" if antialiased else "classic")

    def prune(step: int, fraction: float, among=None) -> tuple[dict, torch.Tensor]:
        """Score, pick the lowest `fraction` (of `among`), and measure the training views without them."""
        scores, before = score_views(step)
        drop = compaction.prune_mask(scores, fraction, among)
        _, after = score_views(step, drop=drop, scores=False)
        return {"fraction": fraction, "at_step": step, "population_before": len(scores), "pruned": int(drop.sum()),
                "scores": compaction.score_summary(scores if among is None else scores[among]), "views": view_count,
                "train_psnr_before": before, "train_psnr_after_prune": after}, drop

    prune_report, prune_at_step = None, None
    if prune_fraction > 0:  # MCMC: a refine step, so the freed slots are relocated before any gradient revives them
        prune_at_step = compaction.prune_step(iterations, prune_at, strategy.refine_start_iter, strategy.refine_stop_iter,
                                              strategy.refine_every)
        if prune_at_step is None:
            prune_report = {"fraction": prune_fraction, "skipped": "no refine step inside the refine window"}
    losses: list[float] = []
    depth_losses: list[float] = []
    normal_losses: list[float] = []
    order = view_order(view_count, iterations, shuffle_views)
    faded_at_stop = None  # Gaussians under min_opacity when MCMC's relocation ends (report "export_cut")
    # behind_prune (MCMC + LiDAR depth): per Gaussian, the views whose LiDAR measured a surface over BEHIND_TOL_M in front
    # of its centre, and the views that measured one at it. At each refine step the ones behind in >= 3 views and at in
    # none are made dead, so MCMC moves their slots onto the live surface: the back layers of a thick, half-transparent
    # wall (a1b07998: 540k, a median 15.5 cm behind the LiDAR) cannot settle, and the front layer has to carry the colour.
    behind_seen = behind_at = None
    behind_report = {"made_dead": 0, "refine_steps": 0} if behind_prune and use_mcmc and use_depth else None
    beat = time.monotonic()
    for step in range(iterations):
        if use_mcmc and step == strategy.refine_stop_iter:
            faded_at_stop = int((torch.sigmoid(params["opacities"].detach()) < min_opacity).sum())
        camera_index = int(order[step])
        if prefetcher is not None:
            target, ignore_view, depth_view, far_view = prefetcher.get(
                camera_index, int(order[step + 1]) if step + 1 < iterations else None)
        else:
            target, ignore_view, depth_view, far_view = view_data[camera_index]
            target = target.to(device, non_blocking=True)
            ignore_view = None if ignore_view is None else ignore_view.to(device, non_blocking=True)
        target = target.float() / 255.0
        K_view, view_height, view_width = Ks[camera_index], height, width
        divisor = coarse_to_fine_divisor(step, iterations, coarse_to_fine_fraction if coarse_to_fine else 0.0)
        if divisor > 1:  # early steps at 1/4 then 1/2 size: cheap coarse structure first (K, mask, depth match)
            target, ignore_view, K_view = coarse_view(target, ignore_view, K_view, divisor, device)
            view_height, view_width = target.shape[:2]
        for optimizer in [*optimizers.values(), *extra_optimizers]:
            optimizer.zero_grad(set_to_none=True)
        viewmat = viewmats[camera_index:camera_index + 1]
        if deltas and step >= pose_start:
            viewmat = se3_exp(deltas[camera_index])[None] @ viewmat
        def shade(color_logits, means, rest, centre):  # recompute_colors: rerun in backward, ~170 B/Gaussian less kept
            colors = torch.sigmoid(color_logits)
            if rest is None:
                return colors
            # gsplat's own SH evaluation (what rasterization does with sh_degree, so the exported
            # f_rest renders the same), from a detached camera centre: inside rasterization the pose
            # gradient runs through every visible Gaussian's SH and made each step 2.5x slower.
            coeffs = torch.cat([((colors - 0.5) / SH_C0)[:, None], rest], dim=1)
            return (spherical_harmonics(sh_degree, means - centre, coeffs) + 0.5).clamp_min(0.0)

        use_sh = sh_degree and step >= sh_start
        shade_args = (params["colors"], params["means"], params["shN"] if use_sh else None,
                      torch.linalg.inv(viewmat[0].detach())[:3, 3] if use_sh else None)
        colors = checkpoint(shade, *shade_args, use_reentrant=False) if recompute_colors else shade(*shade_args)
        # reg_per_visible: a ones colour channel whose gradient is each Gaussian's blend weight (as compact.py's)
        probe = torch.ones(len(colors), 1, device=device, requires_grad=True) if reg_per_visible and binary_reg > 0 else None
        render, alpha, info = rasterization(
            means=params["means"],
            quats=F.normalize(params["quats"], dim=-1),
            scales=torch.exp(params["scales"]),
            opacities=torch.sigmoid(params["opacities"]),
            colors=colors if probe is None else torch.cat([colors, probe], dim=1),
            viewmats=viewmat,
            Ks=K_view[None],
            width=view_width,
            height=view_height,
            packed=True,
            absgrad=not use_mcmc or detail_budget > 0,
            near_plane=max(scene_extent * 1e-4, 1e-4),
            far_plane=max(scene_extent * 50.0, 100.0),
            render_mode="RGB+ED" if use_depth else "RGB",  # ED: expected z-depth, sum(w z) / sum(w)
            rasterize_mode="antialiased" if antialiased else "classic",
        )
        probe_term = 0.0
        if probe is not None:  # zero-valued; its tiny gradient leaves probe.grad = PROBE_SCALE x blend weight
            probe_term = render[0, ..., 3].sum() * PROBE_SCALE
            probe_term = probe_term - probe_term.detach()
            render = torch.cat([render[..., :3], render[..., 4:]], dim=-1)  # channel 3 is the depth again
        strategy.step_pre_backward(
            params=params, optimizers=optimizers, state=strategy_state, step=step, info=info,
        )
        if shutter_readout_s and shutter_rates is not None:  # each sensor row at its own time (< 0: read the other way)
            render, alpha = rolling_shutter(render, alpha, K_view, torch.as_tensor(
                shutter_rates[camera_index], dtype=torch.float32, device=device), shutter_readout_s, shutter_turns)
        predicted = render[0, ..., :3]
        if knots:  # this frame's exposure, between the two knots around its time
            j, a = knot_index[camera_index], knot_weight[camera_index]
            predicted = predicted * torch.exp(sum(w * knots[k] for k, w in ((j, 1 - a), (j + 1, a)) if w > 0))
        if affines:
            predicted = apply_affine(predicted, affines[camera_index])
        if ignore_view is not None:
            target = torch.where(ignore_view[..., None], predicted.detach(), target)
        photometric = 0.82 * F.l1_loss(predicted, target) + 0.18 * _edge_loss(predicted, target)
        if ssim_weight > 0:  # D-SSIM mixed in as 3DGS does (lambda 0.2 there); 0 keeps the loss exactly as it was
            # Masked pixels (ignore_view) score SSIM ~1 against themselves: keep them out; a view masked whole has no
            # pixel left (mean of nothing = NaN), so it scores 0, as its L1 does.
            d_ssim = _ssim_loss(predicted.permute(2, 0, 1)[None], target.permute(2, 0, 1)[None],
                                None if ignore_view is None else ~ignore_view)
            photometric = (1.0 - ssim_weight) * photometric + ssim_weight * torch.nan_to_num(d_ssim)
        opacity = torch.sigmoid(params["opacities"])
        sparsity = opacity.mean() * 5e-4
        # p(1 - p) over everyone: its gradient (1 - 2p) pushes p < 0.5 down, so mostly "gone"; reg_per_visible: solid_grad
        binary_opacity = 0.0 if reg_per_visible else (opacity * (1.0 - opacity)).mean() * binary_reg
        sizes = torch.exp(params["scales"])  # one copy for every size term (was one each)
        oversized = F.relu(sizes - max(scene_extent * 0.012, 1e-4)).mean() * 2e-3
        loss = photometric + sparsity + binary_opacity + oversized + probe_term
        if use_mcmc:  # the MCMC paper's regularisers: relocation needs Gaussians that can fade away
            loss = loss + mcmc_opacity_weight(opacity_reg, step, strategy.refine_stop_iter, mcmc_reg_stop) * opacity.mean() + 0.01 * sizes.mean()
        if flatten_reg > 0 and reg_per_visible:  # per drawn Gaussian, dimensionless (flatten_term)
            loss = loss + flatten_reg * flatten_term(sizes, info["gaussian_ids"], flatten_floor)
        elif flatten_reg > 0:  # shortest axis toward zero: thin surfels on walls and floors, not round fog
            loss = loss + flatten_reg * sizes.amin(dim=1).mean() / max(scene_extent, 1e-6)
        if surface_grid is not None:  # the Gaussians this view drew that sit on the surface lie flat in it
            ids = info["gaussian_ids"]
            surface_normals, near = surface_grid.lookup(params["means"].detach()[ids], surface_band_m)
            if near.any():
                surface_loss = surface_term(params["quats"][ids[near]], sizes[ids[near]], surface_normals[near])
                loss = loss + surface_reg * surface_loss
                surface_losses.append(float(surface_loss.detach()))
        if affines:  # pulled toward identity, so it explains exposure drift, not scene colour
            loss = loss + 0.1 * affines[camera_index].square().sum()
        if deltas and step >= pose_start:
            loss = loss + 0.1 * deltas[camera_index].square().sum()
        lidar = depth_view if use_depth else None
        if lidar is not None:
            # Nearest (by pixel centre: nearest-exact, as the images' area resize keeps K) keeps every target pixel a
        # real measurement (0 = none); legacy "nearest" sampled half a target pixel off. Inverse depth weighs
            # near surfaces most, where LiDAR is most accurate; pixels the render leaves mostly
            # transparent are skipped, as their expected depth means little.
            lidar = F.interpolate(torch.as_tensor(lidar, dtype=torch.float32, device=device)[None, None],
                                  size=(view_height, view_width), mode="nearest-exact")[0, 0]
            usable = (lidar > 0) & (alpha[0, ..., 0].detach() > 0.5)
            if ignore_view is not None:
                usable &= ~ignore_view
            if usable.any():
                depth_loss = F.l1_loss(1.0 / render[0, ..., 3][usable].clamp_min(1e-3), 1.0 / lidar[usable])
                weight = depth_weight if depth_weight_end is None else (
                    depth_weight_end + (depth_weight - depth_weight_end) * 0.5 * (1 + math.cos(math.pi * step / iterations)))
                loss = loss + weight * depth_loss
                depth_losses.append(float(depth_loss.detach()))
                if normal_reg > 0:  # the rendered surface turns like the LiDAR one (normals at the LiDAR's own size)
                    raw = torch.as_tensor(depth_view, dtype=torch.float32, device=device)
                    k_raw = K_view.clone()
                    k_raw[0] *= raw.shape[1] / view_width
                    k_raw[1] *= raw.shape[0] / view_height
                    # nearest by pixel centre, like `lidar` (nearest-exact): floor((i + 0.5) * in / out)
                    rows = (2 * torch.arange(view_height, device=device) + 1) * raw.shape[0] // (2 * view_height)
                    cols = (2 * torch.arange(view_width, device=device) + 1) * raw.shape[1] // (2 * view_width)
                    lidar_normals, lidar_valid = (x[rows][:, cols] for x in depth_normals(raw, k_raw))
                    rendered_normals, rendered_valid = depth_normals(render[0, ..., 3], K_view)
                    both = usable & lidar_valid & rendered_valid
                    if both.any():
                        normal_loss = (1.0 - (rendered_normals[both] * lidar_normals[both]).sum(dim=-1)).mean()
                        loss = loss + normal_reg * normal_loss
                        normal_losses.append(float(normal_loss.detach()))
        far = far_view if use_far else None
        if far is not None:  # DA3 depth past the LiDAR (worker da3_far_depth): the LiDAR loss at a fraction of its weight
            far = F.interpolate(torch.as_tensor(far, dtype=torch.float32, device=device)[None, None],
                                size=(view_height, view_width), mode="nearest-exact")[0, 0]
            usable = (far > 0) & (alpha[0, ..., 0].detach() > 0.5)
            if ignore_view is not None:
                usable &= ~ignore_view
            if usable.any():
                weight = depth_weight if depth_weight_end is None else (
                    depth_weight_end + (depth_weight - depth_weight_end) * 0.5 * (1 + math.cos(math.pi * step / iterations)))
                loss = loss + far_depth_weight * weight * F.l1_loss(
                    1.0 / render[0, ..., 3][usable].clamp_min(1e-3), 1.0 / far[usable])
        loss.backward()
        # After backward, not before: run while the forward's buffers were still held, the per-drawn-Gaussian
        # temporaries (about 1 GB at 5.8M Gaussians) pushed the 8 GB card into shared memory, 3.4 -> 0.7 steps/s.
        if behind_report is not None and lidar is not None:
            with torch.no_grad():
                count = len(params["means"])
                if behind_seen is None or len(behind_seen) != count:  # MCMC appends rows when it grows
                    grow = lambda x: torch.zeros(count, device=device) if x is None else F.pad(x[:count], (0, max(0, count - len(x))))
                    behind_seen, behind_at = grow(behind_seen), grow(behind_at)
                uv = info["means2d"].detach().floor()
                inside = (uv[:, 0] >= 0) & (uv[:, 0] < view_width) & (uv[:, 1] >= 0) & (uv[:, 1] < view_height)
                uv = uv[inside]
                measured = lidar.view(-1)[(uv[:, 1] * view_width + uv[:, 0]).long()]
                del uv
                ids, z = info["gaussian_ids"][inside], info["depths"].detach()[inside]
                del inside
                ok = measured > 0
                back, at = ok & (z > measured + BEHIND_TOL_M), ok & ((z - measured).abs() <= BEHIND_TOL_M)
                del z, measured, ok
                behind_seen.index_add_(0, ids[back], torch.ones(int(back.sum()), device=device))
                behind_at.index_add_(0, ids[at], torch.ones(int(at.sum()), device=device))
                del ids, back, at
        if use_mcmc and detail_budget > 0:  # the error still pulling on each Gaussian it drew (detail_weights)
            strength = info["means2d"].absgrad.norm(dim=-1)
            strategy.grad_sum.index_add_(0, info["gaussian_ids"], strength)
            strategy.count.index_add_(0, info["gaussian_ids"], torch.ones_like(strength))
        if probe is not None and probe.grad is not None and params["opacities"].grad is not None:  # the solid push
            params["opacities"].grad.add_(solid_grad(params["opacities"].detach(), probe.grad[:, 0] / PROBE_SCALE,
                                                     view_height * view_width, binary_reg))
        torch.nn.utils.clip_grad_norm_(params.values(), 1.0)
        for optimizer in optimizers.values():  # selective: only the Gaussians this view drew (packed ids, unique)
            optimizer.step(info["gaussian_ids"]) if selective_adam else optimizer.step()
        for optimizer in extra_optimizers:
            optimizer.step()
        if pose_gauge and deltas and step >= pose_start:  # the cameras' shared rigid nudge out (gauge_deltas_)
            gauge_deltas_(deltas, viewmats)
        if affine_gauge and affines:  # the affines' mean colour transform out (center_)
            center_(affines)
        if knots:  # the gauge: the median training frame keeps gain 1, so the splat is at its exposure
            with torch.no_grad():
                stacked = torch.stack(knots)
                offset = ((1 - frame_weight) * stacked[frame_index] + frame_weight * stacked[frame_index + 1]).median(dim=0).values
                for knot in knots:
                    knot.sub_(offset)
        with torch.no_grad():
            # Bounds apply to the original population. Once the strategy has
            # split/pruned tensors, global scene-relative limits prevent both
            # needle Gaussians and screen-filling fog blobs.
            lower = math.log(max(scene_extent * 1e-6, 1e-8))
            upper = math.log(max(min(scene_extent * 0.025, max_gaussian_m or math.inf), 1e-6))
            params["scales"].clamp_(lower, upper)
        for scheduler in [*schedulers.values(), *extra_schedulers]:
            scheduler.step()
        if step == prune_at_step and use_mcmc:  # dead now (below MCMC's 0.005): relocated in the call below
            prune_report, drop = prune(step, prune_fraction)
            params["opacities"].data[drop] = math.log(1e-3 / (1 - 1e-3))
            prune_report["regrow"] = "MCMC relocation of the pruned slots at this step, then growth to the cap"
        if (behind_report is not None and behind_seen is not None and strategy.refine_start_iter <= step < strategy.refine_stop_iter
                and step % strategy.refine_every == 0):  # dead now, so this step's relocation moves them
            with torch.no_grad():
                dead = (behind_seen >= 3) & (behind_at == 0)
                params["opacities"].data[dead] = math.log(1e-3 / (1 - 1e-3))
                behind_report["made_dead"] += int(dead.sum())
                behind_report["refine_steps"] += 1
                behind_seen.zero_()
                behind_at.zero_()
        if (seed_band is not None and use_mcmc and strategy.refine_start_iter <= step < strategy.refine_stop_iter
                and step % strategy.refine_every == 0):  # off the surface: dead now, relocated onto it in the call below
            with torch.no_grad():
                stray = ~seed_band.near(params["means"])
                params["opacities"].data[stray] = math.log(1e-3 / (1 - 1e-3))
                lock_report["made_dead"] += int(stray.sum())
                lock_report["refine_steps"] += 1
        if use_mcmc:  # its position noise scales with the current means learning rate
            strategy.step_post_backward(params=params, optimizers=optimizers, state=strategy_state, step=step,
                                        info=info, lr=optimizers["means"].param_groups[0]["lr"])
        else:
            strategy.step_post_backward(
                params=params, optimizers=optimizers, state=strategy_state, step=step,
                info=info, packed=True,
            )
        if step == prune_at_step and not use_mcmc:  # after the refine step: its state is indexed by this step's draw
            prune_report, drop = prune(step, prune_fraction)
            strategy_ops.remove(params=params, optimizers=optimizers, state=strategy_state, mask=drop)
            prune_report["regrow"] = "rows removed; DefaultStrategy densifies until refine_stop_iter / the budget"
        if compact:  # a grow/split appended fp32 moments: back to bf16 before the next forward, not after it
            for optimizer in optimizers.values():
                optimizer.recast()
        if not use_mcmc and max_total_gaussians and len(params["means"]) >= max_total_gaussians:
            # ponytail: ends densification (and its opacity pruning) at the budget; the refine step
            # that crossed it can overshoot, at most 2x. Trim lowest-opacity rows with
            # gsplat.strategy.ops.remove if that overshoot ever matters.
            strategy.refine_stop_iter = step
        losses.append(float(loss.detach()))
        # The fit's only sign of life, as on_progress(steps done, steps, Gaussians): a slow fit must not look hung.
        if on_progress and time.monotonic() - beat >= BEAT_S:
            beat = time.monotonic()
            on_progress(step + 1, iterations, len(params["means"]))

    final_report, final_drop = None, None
    if prune_final > 0:  # the lowest-contribution share of what would be written: a smaller PLY, no regrow
        with torch.no_grad():
            exported = torch.isfinite(params["means"]).all(dim=1) & (torch.sigmoid(params["opacities"]) >= min_opacity)
        final_report, final_drop = prune(iterations, prune_final, exported)
        final_report["among"] = "the Gaussians the PLY would hold (finite, opacity >= min_opacity)"
    with torch.no_grad():
        alpha = torch.sigmoid(params["opacities"])
        physical_scales = torch.exp(params["scales"])
        finite = torch.isfinite(params["means"]).all(dim=1) & torch.isfinite(physical_scales).all(dim=1)
        keep = finite & (alpha >= min_opacity)
        faded_at_end = int((finite & (alpha < min_opacity)).sum())
        if keep.sum() < 10_000:
            keep = finite & (alpha >= min(min_opacity, 0.01))
        if final_drop is not None:
            keep &= ~final_drop
        if lock_report is not None:  # the guarantee: exact distance to the nearest seed, whatever the fit did
            distance, _ = cKDTree(point_array).query(params["means"].detach().cpu().numpy(), workers=-1,
                                                     distance_upper_bound=surface_lock_m)
            off = torch.as_tensor(~np.isfinite(distance), device=device)
            lock_report["dropped_at_export"] = int((keep & off).sum())
            keep &= ~off
        indices = torch.where(keep)[0].cpu().numpy()
        # Densification creates new rows, so use a schema-compatible template
        # rather than indexing the original PLY population. SH rests follow the Inria layout:
        # f_rest_<channel * (K - 1) + k>.
        rest = params["shN"][keep].transpose(1, 2).reshape(len(indices), -1).cpu().numpy() if sh_degree else None
        fields = [field for field in vertices.dtype.descr if not field[0].startswith("f_rest_")]
        refined = np.zeros(len(indices), dtype=fields + [(f"f_rest_{i}", "<f4") for i in range(rest.shape[1] if sh_degree else 0)])
        for i in range(rest.shape[1] if sh_degree else 0):
            refined[f"f_rest_{i}"] = rest[:, i]
        refined_extrinsics = np.asarray(extrinsics, dtype=np.float32)[:, :3, :4].copy()
        pose_rows = []
        for index, delta in enumerate(deltas):
            nudge = se3_exp(delta.detach())
            refined_extrinsics[index] = (nudge @ viewmats[index])[:3, :4].cpu().numpy()
            pose_rows.append((float(torch.linalg.norm(nudge[:3, 3])) * 100,
                              math.degrees(float(torch.linalg.norm(delta.detach()[:3])))))
        gains = [float(torch.linalg.norm(affine.detach()[:, :3])) for affine in affines]
        exposure = {"model": "render x exp(log_gains), RGB, piecewise-linear in time between knot_times; the median "
                             "training frame has gain 1 (the splat's own exposure, so the cinematic's)",
                    "knot_frames": exposure_knot_frames, "time_unit": "image order" if times is None else "the caller's times",
                    "knot_times": knot_times.tolist(), "log_gains": torch.stack(knots).detach().cpu().double().tolist()} if knots else None
        if exposure:
            fitted_gains = exposure_gains(exposure, frame_times)
            exposure["train_gain_range"] = [np.round(fitted_gains.min(axis=0), 4).tolist(), np.round(fitted_gains.max(axis=0), 4).tolist()]
        refined_means = params["means"][keep].detach().cpu().numpy()
        refined_scales = params["scales"][keep].detach().cpu().numpy()
        refined_quats = F.normalize(params["quats"][keep], dim=-1).detach().cpu().numpy()
        refined_opacity = params["opacities"][keep].detach().cpu().numpy()
        refined_rgb = torch.sigmoid(params["colors"][keep]).detach().cpu().numpy()

    refined["x"], refined["y"], refined["z"] = refined_means.T
    refined["scale_0"], refined["scale_1"], refined["scale_2"] = refined_scales.T
    refined["rot_0"], refined["rot_1"], refined["rot_2"], refined["rot_3"] = refined_quats.T
    refined["opacity"] = refined_opacity
    refined_dc = (refined_rgb - 0.5) / SH_C0
    refined["f_dc_0"], refined["f_dc_1"], refined["f_dc_2"] = refined_dc.T
    destination.parent.mkdir(parents=True, exist_ok=True)
    PlyData([PlyElement.describe(refined, "vertex")], text=False).write(destination)
    return {
        "iterations": iterations,
        "render_size": [width, height],
        "source_gaussians": source_count,
        "optimized_gaussians": len(refined),
        "densification": "none (refit)" if refit else "gsplat.MCMCStrategy" if use_mcmc else "gsplat.DefaultStrategy",
        "gaussian_budget": strategy.cap_max if use_mcmc else max_total_gaussians,
        "rasterize_mode": "antialiased" if antialiased else "classic",
        "sh_degree": sh_degree,
        "depth_loss_weight_end": depth_weight_end if use_depth else None,
        "appearance": {"views": len(gains), "median_gain_offset": round(float(np.median(gains)), 4),
                       "max_gain_offset": round(max(gains), 4)} if gains else None,
        "pose_refinement": {"views": len(pose_rows), "start_step": pose_start,
                            "median_cm": round(float(np.median([r[0] for r in pose_rows])), 3),
                            "max_cm": round(max(r[0] for r in pose_rows), 3),
                            "median_deg": round(float(np.median([r[1] for r in pose_rows])), 4),
                            "max_deg": round(max(r[1] for r in pose_rows), 4)} if pose_rows else None,
        "refined_extrinsics": refined_extrinsics,
        "scene_extent": scene_extent,
        "initial_scale_percentiles": np.percentile(local_scale, [0, 25, 50, 75, 100]).tolist(),
        "per_gaussian_scale_multiplier_bounds": [0.12, 2.25],
        "initial_loss": losses[0] if losses else None,
        "final_loss": losses[-1] if losses else None,
        "fit_views": len(ground_truth),
        "coarse_to_fine": {"fraction": coarse_to_fine_fraction, "full_size_from_step": math.ceil(coarse_to_fine_fraction * iterations)}
        if coarse_to_fine and coarse_to_fine_fraction > 0 else None,
        "prefetch_views": prefetch_report,
        "prune": prune_report,  # population after regrow: fitted_population
        "prune_final": final_report,
        "export_min_opacity": min_opacity,
        "export_cut": {"mcmc_reg_stop": mcmc_reg_stop, "mcmc_dead_opacity": mcmc_dead_opacity if use_mcmc else None,
                       "below_at_refine_stop": faded_at_stop, "below_at_end": faded_at_end},
        "fitted_population": int(len(params["means"])),
        "extra_seed_gaussians": 0 if extra_points is None else int(len(extra_points)),
        "depth_loss_weight": depth_weight if use_depth else 0.0,
        "depth_views": sum(depth is not None for depth in depths) if use_depth else 0,
        "initial_depth_loss": float(np.mean(depth_losses[:50])) if depth_losses else None,
        "final_depth_loss": float(np.mean(depth_losses[-50:])) if depth_losses else None,
        "exposure": exposure,
        "flatten_reg": flatten_reg,
        "surface_reg": surface_reg,
        "surface_lock": lock_report and {**lock_report, "rule": "no Gaussian centre over m from every seed point (exact, at export); "
                                                                "under MCMC, ones with no seed in the neighbouring voxels are made dead at each refine step"},
        "surface": None if surface_grid is None else {
            "band_m": surface_band_m, "planar_seeds": surface_grid.planar_seeds, "seeds": len(point_array),
            "voxels": surface_grid.voxels, "floor": SURFACE_FLOOR,
            "initial_loss": float(np.mean(surface_losses[:50])) if surface_losses else None,
            "final_loss": float(np.mean(surface_losses[-50:])) if surface_losses else None},
        "max_gaussian_m": max_gaussian_m or None,
        "ssim_weight": ssim_weight or None,
        "behind_prune": behind_report and {**behind_report, "tol_m": BEHIND_TOL_M, "min_views": 3,
                                            "rule": "behind the LiDAR surface in >= 3 views, at it in none, since the last refine step"},
        "fit_fixes": {"lr_profile": lr_profile, "reg_per_visible": reg_per_visible, "pose_gauge": pose_gauge,
                      "affine_gauge": affine_gauge, "shuffle_views": shuffle_views},
        "normal_loss_weight": normal_reg if use_depth else 0.0,
        "initial_normal_loss": float(np.mean(normal_losses[:50])) if normal_losses else None,
        "final_normal_loss": float(np.mean(normal_losses[-50:])) if normal_losses else None,
        "detail_budget": detail_budget if use_mcmc else 0.0,
        # thinness of what was written: shortest / longest axis (1 = round, 0 = flat surfel), and opacity
        "median_axis_ratio": round(float(np.median(np.exp(refined_scales.min(axis=1) - refined_scales.max(axis=1)))), 4) if len(refined) else None,
        "median_opacity": round(float(np.median(1 / (1 + np.exp(-refined_opacity)))), 4) if len(refined) else None,
        # Fit memory (MiB): free = what the fit could use at its start (free + the allocator's idle cache);
        # bytes_per_gaussian_observed = (peak - allocated at start) / final population, for the next
        # job's bytes_per_gaussian. Peaks are torch's (excludes the CUDA context and other processes).
        "vram": {"total_mb": round(total_bytes / 2**20), "free_at_start_mb": round(free_bytes / 2**20),
                 "max_allocated_mb": round(torch.cuda.max_memory_allocated() / 2**20),
                 "max_reserved_mb": round(torch.cuda.max_memory_reserved() / 2**20),
                 "bytes_per_gaussian_assumed": round(bytes_per_gaussian),
                 "bytes_per_gaussian_observed": round((torch.cuda.max_memory_allocated() - start_allocated) / max(len(params["means"]), 1)),
                 "budget_from_vram": vram_budget_margin_mb > 0, "margin_mb": vram_budget_margin_mb,
                 "adam_state_dtype": adam_state_dtype, "selective_adam": selective_adam, "recompute_colors": recompute_colors},
    }


def _load_splat(path: Path, device: torch.device, antialiased: bool = False) -> tuple[dict, float, float]:
    """A Gaussian PLY as activated gsplat rasterization() arguments (SH when it has f_rest_*, in
    the raster mode it was fitted with), plus near and far planes."""
    vertices = PlyData.read(path)["vertex"]
    rest_names = sorted((name for name in vertices.data.dtype.names if name.startswith("f_rest_")),
                        key=lambda name: int(name[7:]))

    def column(*names):
        return torch.as_tensor(np.column_stack([np.asarray(vertices[name], dtype=np.float32) for name in names]),
                               device=device)

    means = column("x", "y", "z")
    extent = torch.quantile(torch.linalg.norm(means - means.median(dim=0).values, dim=1), 0.9).item()
    splat = {
        "means": means,
        "quats": F.normalize(column("rot_0", "rot_1", "rot_2", "rot_3"), dim=-1),
        "scales": torch.exp(column("scale_0", "scale_1", "scale_2")),
        "opacities": torch.sigmoid(column("opacity")[:, 0]),
        "colors": (0.5 + SH_C0 * column("f_dc_0", "f_dc_1", "f_dc_2")).clamp(0.0, 1.0),
        "rasterize_mode": "antialiased" if antialiased else "classic",
    }
    if rest_names:  # Inria layout: f_rest_<channel * (K - 1) + k>
        rest = column(*rest_names).reshape(len(means), 3, -1).transpose(1, 2)
        splat["colors"] = torch.cat([column("f_dc_0", "f_dc_1", "f_dc_2")[:, None], rest], dim=1)
        splat["sh_degree"] = int(round(math.sqrt(rest.shape[1] + 1))) - 1
    return splat, max(extent * 1e-4, 1e-4), max(extent * 50.0, 100.0)  # the fit's planes


def _shaded(splat: dict, viewmat: torch.Tensor) -> dict:
    """splat's rasterization() arguments with its SH (if any) evaluated here when viewmat carries a
    gradient: the same gsplat kernel on the same numbers as rasterization()'s packed path, so the same
    colours bit for bit, and the camera centre's gradient the same sum, as a dense reduction. Inside
    rasterization() that sum is an index_put over every drawn Gaussian into one row (campos[camera_ids]),
    which the GPU accumulate path serialises (the fit keeps its centre out of the graph for the same cost: 2.5x per step)."""
    if splat.get("sh_degree") is None or not viewmat.requires_grad:
        return splat
    from gsplat import spherical_harmonics

    centre = torch.inverse(viewmat)[..., :3, 3]  # (1, 3), as rasterization() takes it
    colors = spherical_harmonics(splat["sh_degree"], splat["means"] - centre, splat["colors"])
    return {**splat, "colors": torch.clamp_min(colors + 0.5, 0.0), "sh_degree": None}


def _align_pose(draw, viewmat: torch.Tensor, target: torch.Tensor, steps: int, keep: torch.Tensor | None = None,
                tol: float = 0.0) -> tuple[torch.Tensor, int]:
    """Test-time camera alignment, the scene frozen: `steps` Adam steps on an se3_exp nudge (and a
    colour transform, so exposure does not pull the pose). draw(viewmat) renders the view at target's
    size, differentiably (evaluate_views passes half resolution); `keep` marks the pixels it covers
    (None: all). tol > 0: stop once 10 steps moved no nudge component more than tol (radians, scene
    units); changes the aligned scores, off until A/B-measured. Returns (viewmat, steps taken)."""
    delta = torch.zeros(6, device=viewmat.device, requires_grad=True)
    affine = torch.zeros(3, 4, device=viewmat.device, requires_grad=True)
    optimizer = torch.optim.Adam([{"params": [delta], "lr": 5e-4}, {"params": [affine], "lr": 1e-2}])
    last = delta.detach().clone()
    for step in range(steps):
        render = apply_affine(draw(se3_exp(delta)[None] @ viewmat), affine)
        loss = F.l1_loss(render, target) if keep is None else F.l1_loss(render[keep], target[keep])
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        optimizer.step()
        if tol > 0 and (step + 1) % 10 == 0:  # one host sync per 10 steps
            if float((delta.detach() - last).abs().max()) < tol:
                return se3_exp(delta.detach())[None] @ viewmat, step + 1
            last = delta.detach().clone()
    return se3_exp(delta.detach())[None] @ viewmat, steps


def _lens_warp(lens, raw_hw: tuple[int, int], out_hw: tuple[int, int], device, density: float = 2.0):
    """How a pinhole render is seen through a lens. lens = ((width, height) of the pinhole image,
    to_pinhole), to_pinhole(u, v) taking a raw photo's pixel coordinates to the pinhole image's
    (numpy, pixel centres at integers, NaN where the lens model has no inverse). For the raw photo
    (raw_hw, native) shown at out_hw: (origin, scale, canvas (h, w), grid, valid). The canvas is the
    part of the pinhole image plane that the photo sees, `density` x the output's pixel density
    (2: grid_sample's bilinear blur stays under half an output pixel), with pinhole pixel edge e at
    canvas edge (e - origin) * scale; grid (1, h, w, 2) samples it at each output pixel's centre
    (grid_sample, align_corners False); valid (h, w) marks output pixels the lens maps into a canvas
    at most 2x the pinhole image."""
    (pin_w, pin_h), to_pinhole = lens
    sx, sy = out_hw[1] / raw_hw[1], out_hw[0] / raw_hw[0]
    u, v = np.meshgrid((np.arange(out_hw[1]) + 0.5) / sx - 0.5, (np.arange(out_hw[0]) + 0.5) / sy - 0.5)
    pu, pv = (np.asarray(value, np.float64) + 0.5 for value in to_pinhole(u, v))  # pinhole edges (centres at +0.5)
    with np.errstate(invalid="ignore"):
        valid = (np.abs(pu - pin_w / 2) < pin_w) & (np.abs(pv - pin_h / 2) < pin_h)  # False at NaN too
    if not valid.any():
        raise ValueError("the lens maps no pixel of the photo into the pinhole image")
    origin = np.floor([pu[valid].min(), pv[valid].min()]) - 1.0
    scale = (density * sx, density * sy)
    canvas = (int(np.ceil((pv[valid].max() + 1 - origin[1]) * scale[1])), int(np.ceil((pu[valid].max() + 1 - origin[0]) * scale[0])))
    grid = np.stack([2 * (pu - origin[0]) * scale[0] / canvas[1] - 1, 2 * (pv - origin[1]) * scale[1] / canvas[0] - 1], axis=-1)
    grid = torch.as_tensor(np.where(valid[..., None], grid, 0.0), dtype=torch.float32, device=device)[None]
    return origin, scale, canvas, grid, torch.as_tensor(valid, device=device)


def _video_writer(path: Path, width: int, height: int, fps: int, crf: int):
    import imageio_ffmpeg

    writer = imageio_ffmpeg.write_frames(str(path), (width, height), fps=fps, codec="libx264", quality=None,
                                         macro_block_size=1, output_params=["-crf", str(crf), "-movflags", "+faststart"])
    writer.send(None)  # start ffmpeg
    return writer


def _heat(error: torch.Tensor) -> torch.Tensor:
    """|error| (H, W, 1, 0-1) as a black-red-yellow-white map; 0.25 mean abs error is white."""
    level = (error * 4.0).clamp(0.0, 1.0) * 3.0
    return torch.cat([level.clamp(0, 1), (level - 1).clamp(0, 1), (level - 2).clamp(0, 1)], dim=-1)


def evaluate_views(
    splat_path: Path,
    images: list,
    extrinsics: np.ndarray,
    intrinsics: np.ndarray,
    depths: list | None,
    *,
    max_side: int,
    compare_path: Path | None = None,
    antialiased: bool = False,
    align_steps: int = 0,
    align_tol: float = 0.0,
    masks: list | None = None,
    lens=None,
    gains=None,
    shutter_rates=None,
    shutter_readout_s: float = 0.0,
    shutter_turns: int = 0,
) -> list[dict]:
    """Render the splat from each camera (one view at a time) and score it against its photo
    (image paths, area-resized to max_side): PSNR, SSIM (11x11 box window) and the median
    |rendered - LiDAR| depth in metres where both exist. With compare_path, also writes
    photo | render | error-heat frames, 960 px wide at 2 fps.

    "psnr"/"ssim" are raw: the given camera, no colour fit. "psnr_color" fits a colour transform
    (fit_affine) to the photo first, with the scene frozen. "psnr_aligned"/"ssim_aligned" also
    align the camera (_align_pose at half resolution, align_steps > 0) before that fit; without
    alignment they equal the colour-only scores. Depth residuals use the given camera. masks (one
    per image, None where absent, any resolution, True = person): "psnr_masked" and
    "psnr_aligned_masked" score the raw and the aligned render without those pixels (the pose and
    colour fits still see them); None for a view without a mask.

    Intrinsics are at each photo's native size, pixel centres at +0.5 (gsplat's). lens (optional,
    see _lens_warp): the photos are raw frames through a lens and the cameras are the pinhole ones
    the splat was fitted with (intrinsics at the pinhole image's size); each view is rendered on the
    pinhole canvas that covers the photo and warped through the lens, so it is scored against the
    frame as captured. Pixels the lens maps nowhere are left out of every score ("scored_fraction").
    Photos are shrunk like the fit's targets (_shrink). gains (optional, (N, 3)): each view's RGB
    exposure gain (exposure_gains, from the training frames only) multiplies its render before every
    score; "psnr_reference_exposure" then keeps the raw score without it. shutter_rates ((N, 6), with
    shutter_readout_s and shutter_turns as refine_gaussians takes them; pinhole views only): every render
    is warped by its view's rolling shutter, as the fit drew it. align_tol: _align_pose's early stop (0:
    every step); "align_steps_run" counts the steps each pose fit took."""
    from gsplat.rendering import rasterization
    from PIL import Image

    if not torch.cuda.is_available():
        raise RuntimeError("rendering the splat requires CUDA")
    device = torch.device("cuda")
    splat, near, far = _load_splat(splat_path, device, antialiased)
    warps = {}

    def warp(raw_hw, size, density):  # one lens for every view: its warp per photo size, output size, density
        if (raw_hw, size, density) not in warps:
            warps[raw_hw, size, density] = _lens_warp(lens, raw_hw, size, device, density)
        return warps[raw_hw, size, density]

    def draw(viewmat, K, raw_hw, size, density=2.0, **kwargs):
        """The splat through (viewmat, K) as the photo (raw_hw) shows it at size (h, w): (render (h, w, C),
        alpha (h, w, 1), valid (h, w) or None for every pixel). density: of the lens canvas (_lens_warp)."""
        if lens is None:
            Ks = K.clone()
            Ks[:, 0, :] *= size[1] / raw_hw[1]
            Ks[:, 1, :] *= size[0] / raw_hw[0]
            render, alpha, _ = rasterization(**_shaded(splat, viewmat), viewmats=viewmat, Ks=Ks, width=size[1], height=size[0],
                                             packed=True, near_plane=near, far_plane=far, **kwargs)
            if rate is not None:  # each sensor row at its own time, like the fit
                render, alpha = rolling_shutter(render, alpha, Ks[0], rate, shutter_readout_s, shutter_turns)
            return render[0], alpha[0], None
        origin, scale, canvas, grid, valid = warp(raw_hw, size, density)
        Ks = K.clone()  # pinhole K -> the canvas's: edges move by -origin, then scale
        Ks[:, :2, 2] -= torch.as_tensor(origin, dtype=Ks.dtype, device=device)
        Ks[:, 0, :] *= scale[0]
        Ks[:, 1, :] *= scale[1]
        render, alpha, _ = rasterization(**_shaded(splat, viewmat), viewmats=viewmat, Ks=Ks, width=canvas[1], height=canvas[0],
                                         packed=True, near_plane=near, far_plane=far, **kwargs)
        seen = F.grid_sample(torch.cat([render[0], alpha[0]], dim=-1).permute(2, 0, 1)[None], grid,
                             mode="bilinear", padding_mode="zeros", align_corners=False)[0].permute(1, 2, 0)
        return seen[..., :-1], seen[..., -1:], valid

    def pick(keep, *tensors):  # the pixels a score counts
        return tensors if keep is None else tuple(tensor[keep] for tensor in tensors)

    def ssim(render, target, keep):
        if keep is not None:  # the windows straddling uncovered pixels see the photo there, not black
            render = torch.where(keep[..., None], render, target)
        return round(1.0 - float(_ssim_loss(render.permute(2, 0, 1)[None], target.permute(2, 0, 1)[None], keep)), 4)

    rows, writer, rate = [], None, None
    try:
        for index, source in enumerate(images):
            if shutter_readout_s and shutter_rates is not None:  # read by draw() for this view
                rate = torch.as_tensor(np.asarray(shutter_rates[index]), dtype=torch.float32, device=device)
            with Image.open(source) as opened:
                photo = np.asarray(opened.convert("RGB"), np.float32) / 255.0
            raw_hw = (int(photo.shape[0]), int(photo.shape[1]))
            height, width = _fit_size(raw_hw[0], raw_hw[1], max_side)
            target = _shrink(photo, height, width, device)
            viewmats, K = _camera_matrices(extrinsics[index:index + 1], intrinsics[index:index + 1], (1.0, 1.0), device)
            with torch.no_grad():
                render, alpha, valid = draw(viewmats, K, raw_hw, (height, width), render_mode="RGB+ED")
            rendered = render[..., :3].clamp(0.0, 1.0)
            reference = None
            if gains is not None:
                reference = _psnr(*pick(valid, rendered, target))
                rendered = (render[..., :3] * torch.as_tensor(gains[index], dtype=render.dtype, device=device)).clamp(0.0, 1.0)
            colored = apply_affine(rendered, fit_affine(*pick(valid, rendered, target))).clamp(0.0, 1.0)
            row = {"psnr": _psnr(*pick(valid, rendered, target)), "ssim": ssim(rendered, target, valid),
                   "psnr_reference_exposure": reference,
                   "psnr_color": _psnr(*pick(valid, colored, target)),
                   "psnr_aligned": None, "ssim_aligned": None, "depth_residual_m": None,
                   "psnr_masked": None, "psnr_aligned_masked": None, "masked_fraction": None, "align_steps_run": None}
            if valid is not None:
                row["scored_fraction"] = round(float(valid.float().mean()), 4)
            mask = None if masks is None or masks[index] is None else np.asarray(masks[index], bool)
            keep = None
            if mask is not None:  # nearest-neighbour to the scored size, like the fit's own masks
                small = torch.as_tensor(mask[np.ix_(np.arange(height) * mask.shape[0] // height,
                                                    np.arange(width) * mask.shape[1] // width)], device=device)
                keep = ~small if valid is None else ~small & valid
                row["masked_fraction"] = round(float(small.float().mean()), 4)
                row["psnr_masked"] = _psnr(rendered[keep], target[keep]) if keep.any() else None
            if align_steps > 0:
                half = (height // 2, width // 2)
                small_target = F.interpolate(target.permute(2, 0, 1)[None], size=half, mode="area")[0].permute(1, 2, 0)
                # ponytail: the pose search samples a canvas at the half size's own density (bilinear blur is
                # symmetric, so the pose optimum holds); 2x would cost ~3 min more per job on 8 GB.
                aligned_view, row["align_steps_run"] = _align_pose(
                    lambda view: draw(view, K, raw_hw, half, density=1.0)[0], viewmats, small_target,
                    align_steps, None if lens is None else warp(raw_hw, half, 1.0)[4], align_tol)
                with torch.no_grad():
                    aligned = draw(aligned_view, K, raw_hw, (height, width))[0].clamp(0.0, 1.0)
                colored = apply_affine(aligned, fit_affine(*pick(valid, aligned, target))).clamp(0.0, 1.0)
            row["psnr_aligned"], row["ssim_aligned"] = _psnr(*pick(valid, colored, target)), ssim(colored, target, valid)
            if keep is not None and keep.any():
                row["psnr_aligned_masked"] = _psnr(colored[keep], target[keep])
            lidar = depths[index] if depths is not None else None
            if lidar is not None:
                lidar = F.interpolate(torch.as_tensor(lidar, dtype=torch.float32, device=device)[None, None],
                                      size=(height, width), mode="nearest-exact")[0, 0]
                usable = (lidar > 0) & (alpha[..., 0] > 0.5)
                if valid is not None:
                    usable &= valid
                if usable.any():
                    row["depth_residual_m"] = round(float((render[..., 3][usable] - lidar[usable]).abs().median()), 4)
            rows.append(row)
            if compare_path is not None:
                shown = rendered if valid is None else rendered * valid[..., None]
                error = (shown - target).abs().mean(dim=-1, keepdim=True)
                panel = torch.cat([target, shown, _heat(error if valid is None else error * valid[..., None])], dim=1)
                out_width = 960
                out_height = max(2, round(panel.shape[0] * out_width / panel.shape[1] / 2) * 2)
                panel = F.interpolate(panel.permute(2, 0, 1)[None], size=(out_height, out_width),
                                      mode="area")[0].permute(1, 2, 0)
                writer = writer or _video_writer(compare_path, out_width, out_height, fps=2, crf=20)
                writer.send((panel * 255.0).round().to(torch.uint8).cpu().numpy().tobytes())
    finally:
        if writer is not None:
            writer.close()
    return rows


def render_views(splat_path: Path, extrinsics, intrinsics, image_hw: tuple[int, int], max_side: int,
                 antialiased: bool = False):
    """Yield (rgb (h, w, 3) in [0, 1], expected z-depth (h, w) metres, accumulated alpha (h, w), K) per
    OpenCV world-to-camera camera, on the CPU, at the fit size (_fit_size of image_hw at max_side).
    intrinsics are at image_hw; K comes back at the render size, pixel centres at +0.5 (gsplat's)."""
    from gsplat.rendering import rasterization

    if not torch.cuda.is_available():
        raise RuntimeError("rendering the splat requires CUDA")
    device = torch.device("cuda")
    splat, near, far = _load_splat(splat_path, device, antialiased)
    height, width = _fit_size(image_hw[0], image_hw[1], max_side)
    scale = (width / image_hw[1], height / image_hw[0])
    for extrinsic, intrinsic in zip(extrinsics, intrinsics):
        viewmats, Ks = _camera_matrices(np.asarray(extrinsic)[None, :3, :4], np.asarray(intrinsic)[None], scale, device)
        with torch.no_grad():
            render, alpha, _ = rasterization(**splat, viewmats=viewmats, Ks=Ks, width=width, height=height, packed=True,
                                             near_plane=near, far_plane=far, render_mode="RGB+ED")
        yield (render[0, ..., :3].clamp(0.0, 1.0).cpu().numpy(), render[0, ..., 3].cpu().numpy(),
               alpha[0, ..., 0].cpu().numpy(), Ks[0].cpu().numpy().astype(np.float64))


def supersample_k(intrinsic, factor: int) -> np.ndarray:
    """K for a render `factor` times larger whose factor x factor pixel blocks average back exactly
    onto the original pixels (pixel centres at integers: c' = (c + 0.5) * factor - 0.5)."""
    k = np.array(intrinsic, np.float64)
    k[0, 0] *= factor
    k[1, 1] *= factor
    k[:2, 2] = (k[:2, 2] + 0.5) * factor - 0.5
    return k


def isolated(means: np.ndarray, neighbours: int = 8, ratio: float = 4.0) -> np.ndarray:
    """Floaters: Gaussians whose mean distance to their `neighbours` nearest is over `ratio` times the
    median of their neighbours' own such distance. Local, so sparse far-field surfaces are kept.
    Used for the video cleanup and, limited to LiDAR-measured space off the surface, by worker.carve_fog."""
    from scipy.spatial import cKDTree

    distances, index = cKDTree(means).query(means, k=neighbours + 1, workers=-1)
    spacing = distances[:, 1:].mean(axis=1)
    return spacing > ratio * np.median(spacing[index[:, 1:]], axis=1)


def render_video(splat_path: Path, destination: Path, viewmats: np.ndarray, intrinsic, width: int, height: int,
                 fps: int = 30, antialiased: bool = False, min_coverage: float = 0.0, near_m: float = 0.0,
                 supersample: int = 1, clean: bool = False, steer=None) -> dict:
    """Render the splat along OpenCV world-to-camera matrices (N, 4, 4) with one 3x3 K into an mp4.
    A frame is left out when over a fifth of it is nearer than `near_m` (the camera is in or against
    a surface), or when its opaque share is under `min_coverage` and under 80% of the path's median
    (mostly unfitted space; a sparse scene is not judged against a dense one). supersample: render
    that many times larger and box-average down (less splat shimmer). clean: leave isolated floaters
    out of the video. steer(coverage) -> (viewmats, zoom): replaces the path before rendering, given
    coverage(viewmats, zoom) -> each view's opaque share at a quarter size (zoom: per-view focal factor,
    1 = `intrinsic`; the walk cinematic turns or narrows views that would show unfitted space). Returns the counts."""
    from gsplat.rendering import rasterization

    if not torch.cuda.is_available():
        raise RuntimeError("rendering the splat requires CUDA")
    device = torch.device("cuda")
    splat, near, far = _load_splat(splat_path, device, antialiased)
    dropped = 0
    if clean:
        keep = torch.as_tensor(~isolated(splat["means"].cpu().numpy()), device=device)
        dropped = int((~keep).sum())
        splat = {key: value[keep] if torch.is_tensor(value) and len(value) == len(keep) else value
                 for key, value in splat.items()}
    supersample = max(1, int(supersample))

    def zoomed(k, factor):  # K with its focal lengths times `factor` (a narrower view, same centre)
        k = np.array(k, np.float64)
        k[0, 0] *= factor
        k[1, 1] *= factor
        return k

    def draw(viewmat, factor=1.0):
        Ks = torch.as_tensor(supersample_k(zoomed(intrinsic, factor), supersample), dtype=torch.float32, device=device)[None]
        with torch.no_grad():
            image, alpha = rasterization(**splat, viewmats=torch.as_tensor(viewmat, dtype=torch.float32, device=device)[None],
                                         Ks=Ks, width=width * supersample, height=height * supersample, packed=True,
                                         near_plane=near, far_plane=far, render_mode="RGB+ED")[:2]
            if supersample > 1:  # (1, H, W, C) -> box average of each supersample x supersample block
                image, alpha = (F.avg_pool2d(x.permute(0, 3, 1, 2), supersample).permute(0, 2, 3, 1) for x in (image, alpha))
            return image, alpha

    def coverage_of(mats, zoom=None):  # a cheap pass at a quarter size: how opaque each view is
        quarter = np.diag([0.25, 0.25, 1.0])
        out = []
        with torch.no_grad():
            for i, viewmat in enumerate(mats):
                k = torch.as_tensor(quarter @ zoomed(intrinsic, 1.0 if zoom is None else float(zoom[i])), dtype=torch.float32, device=device)
                out.append(float(rasterization(**splat, viewmats=torch.as_tensor(viewmat, dtype=torch.float32, device=device)[None],
                                               Ks=k[None], width=width // 4, height=height // 4, packed=True, near_plane=near,
                                               far_plane=far)[1].mean()))
        return out

    zoom = None
    if steer is not None:
        viewmats, zoom = steer(coverage_of)
    if min_coverage > 0:
        coverage = coverage_of(viewmats, zoom)
        min_coverage = min(min_coverage, 0.8 * float(np.median(coverage)))
    writer = _video_writer(destination, width, height, fps=fps, crf=18)
    counts = {"frames": 0, "skipped_empty": 0, "skipped_inside": 0, "min_coverage": round(min_coverage, 3),
              "supersample": supersample, "floaters_dropped": dropped}
    # Only the empty run at the start and end of the path is cut: dropping frames mid-path made the
    # video jump (26-33 skipped frames per corridor flythrough). Thin or close frames inside are kept.
    first, last = 0, len(viewmats) - 1
    if min_coverage > 0:
        good = [i for i, value in enumerate(coverage) if value >= min_coverage]
        first, last = (good[0], good[-1]) if good else (0, -1)
        counts["skipped_empty"] = len(viewmats) - (last - first + 1)
    counts["first_frame"] = first
    try:
        for index in range(first, last + 1):
            frame, alpha = draw(viewmats[index], 1.0 if zoom is None else float(zoom[index]))
            opaque = alpha[0, ..., 0] > 0.5
            if float((opaque & (frame[0, ..., 3] < near_m)).float().mean()) > 0.2:
                counts["skipped_inside"] += 1  # counted, not cut: the path is already kept clear of surfaces
            writer.send((frame[0, ..., :3].clamp(0.0, 1.0) * 255.0).round().to(torch.uint8).cpu().numpy().tobytes())
            counts["frames"] += 1
    finally:
        writer.close()
    if not counts["frames"]:
        raise RuntimeError(f"every fly-through frame was empty or inside a surface: {counts}")
    return counts
