from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from plyfile import PlyData, PlyElement
from scipy.spatial import cKDTree


SH_C0 = 0.28209479177387814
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
    tree = cKDTree(points)
    planar_all = np.zeros(len(points), bool)
    for start in range(0, len(points), chunk):  # bounded RAM: chunk x neighbours x 3 doubles at a time
        _, index = tree.query(points[start:start + chunk], k=min(neighbours, len(points)), workers=-1)
        near = points[index] - points[index].mean(axis=1, keepdims=True)
        values, vectors = np.linalg.eigh(np.einsum("nki,nkj->nij", near, near))  # ascending; columns are axes
        planar = np.sqrt(values[:, 0].clip(0) / np.maximum(values[:, 1], 1e-18)) < max_flatness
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


def _fit_size(height: int, width: int, max_side: int) -> tuple[int, int]:
    scale = min(1.0, max_side / max(height, width))
    return max(32, round(height * scale)), max(32, round(width * scale))


def _shrink(image, height: int, width: int, device="cpu") -> torch.Tensor:
    """An HWC image as a float32 tensor on `device`, area-resized to (height, width): each output pixel
    averages the input pixels by their exact overlap with it, so pixel centres stay where K puts them.
    torch's "area" mode (adaptive pooling) averages whole 2-3 px windows, centred up to 0.45 px off at
    1401 -> 1280 (a third of a pixel at 1280 -> 960); cv2's INTER_AREA puts stray columns 0.8 px off."""
    image = torch.as_tensor(np.asarray(image, np.float32), device=device)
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


def vram_gaussian_budget(free_bytes: float, margin_mb: float, bytes_per_gaussian: float) -> int:
    """Gaussians that fit in free_bytes after keeping margin_mb back (desktop, fragmentation); at
    least 1, as 0 / None means "unlimited" to refine_gaussians (the seeds are then the budget)."""
    return max(1, int((free_bytes - margin_mb * 2**20) // bytes_per_gaussian))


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
    """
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
        name: torch.optim.lr_scheduler.LambdaLR(optimizer, lr_lambda=cosine)
        for name, optimizer in optimizers.items()
    }
    use_mcmc = densify == "mcmc"
    if use_mcmc:
        # A fixed budget (sized to VRAM by the caller): dead Gaussians are moved onto live ones and
        # the population grows 5% per refine step until it reaches the cap, never past it.
        strategy = (_DetailMCMC if detail_budget > 0 else MCMCStrategy)(
            cap_max=max(int(max_total_gaussians or 2 * len(means)), len(means)),
            refine_start_iter=max(100, iterations // 12),
            refine_stop_iter=max(200, int(iterations * 0.8)),
            refine_every=100,
            min_opacity=0.005,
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
            refine_stop_iter=max(200, int(iterations * 0.82)),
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

    losses: list[float] = []
    depth_losses: list[float] = []
    normal_losses: list[float] = []
    for step in range(iterations):
        camera_index = step % len(ground_truth)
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
        render, alpha, info = rasterization(
            means=params["means"],
            quats=F.normalize(params["quats"], dim=-1),
            scales=torch.exp(params["scales"]),
            opacities=torch.sigmoid(params["opacities"]),
            colors=colors,
            viewmats=viewmat,
            Ks=Ks[camera_index:camera_index + 1],
            width=width,
            height=height,
            packed=True,
            absgrad=not use_mcmc or detail_budget > 0,
            near_plane=max(scene_extent * 1e-4, 1e-4),
            far_plane=max(scene_extent * 50.0, 100.0),
            render_mode="RGB+ED" if use_depth else "RGB",  # ED: expected z-depth, sum(w z) / sum(w)
            rasterize_mode="antialiased" if antialiased else "classic",
        )
        strategy.step_pre_backward(
            params=params, optimizers=optimizers, state=strategy_state, step=step, info=info,
        )
        if shutter_readout_s and shutter_rates is not None:  # each sensor row at its own time (< 0: read the other way)
            render, alpha = rolling_shutter(render, alpha, Ks[camera_index], torch.as_tensor(
                shutter_rates[camera_index], dtype=torch.float32, device=device), shutter_readout_s, shutter_turns)
        predicted = render[0, ..., :3]
        if knots:  # this frame's exposure, between the two knots around its time
            j, a = knot_index[camera_index], knot_weight[camera_index]
            predicted = predicted * torch.exp(sum(w * knots[k] for k, w in ((j, 1 - a), (j + 1, a)) if w > 0))
        if affines:
            predicted = apply_affine(predicted, affines[camera_index])
        target = ground_truth[camera_index].to(device, non_blocking=True).float() / 255.0
        if ignore[camera_index] is not None:
            target = torch.where(ignore[camera_index].to(device, non_blocking=True)[..., None], predicted.detach(), target)
        photometric = 0.82 * F.l1_loss(predicted, target) + 0.18 * _edge_loss(predicted, target)
        opacity = torch.sigmoid(params["opacities"])
        sparsity = opacity.mean() * 5e-4
        binary_opacity = (opacity * (1.0 - opacity)).mean() * binary_reg  # pushes each Gaussian to solid or gone
        sizes = torch.exp(params["scales"])  # one copy for every size term (was one each)
        oversized = F.relu(sizes - max(scene_extent * 0.012, 1e-4)).mean() * 2e-3
        loss = photometric + sparsity + binary_opacity + oversized
        if use_mcmc:  # the MCMC paper's regularisers: relocation needs Gaussians that can fade away
            loss = loss + opacity_reg * opacity.mean() + 0.01 * sizes.mean()
        if flatten_reg > 0:  # shortest axis toward zero: thin surfels on walls and floors, not round fog
            loss = loss + flatten_reg * sizes.amin(dim=1).mean() / max(scene_extent, 1e-6)
        if affines:  # pulled toward identity, so it explains exposure drift, not scene colour
            loss = loss + 0.1 * affines[camera_index].square().sum()
        if deltas and step >= pose_start:
            loss = loss + 0.1 * deltas[camera_index].square().sum()
        lidar = depths[camera_index] if use_depth else None
        if lidar is not None:
            # Nearest keeps every target pixel a real measurement (0 = none). Inverse depth weighs
            # near surfaces most, where LiDAR is most accurate; pixels the render leaves mostly
            # transparent are skipped, as their expected depth means little.
            lidar = F.interpolate(torch.as_tensor(lidar, dtype=torch.float32, device=device)[None, None],
                                  size=(height, width), mode="nearest")[0, 0]
            usable = (lidar > 0) & (alpha[0, ..., 0].detach() > 0.5)
            if ignore[camera_index] is not None:
                usable &= ~ignore[camera_index].to(device)
            if usable.any():
                depth_loss = F.l1_loss(1.0 / render[0, ..., 3][usable].clamp_min(1e-3), 1.0 / lidar[usable])
                weight = depth_weight if depth_weight_end is None else (
                    depth_weight_end + (depth_weight - depth_weight_end) * 0.5 * (1 + math.cos(math.pi * step / iterations)))
                loss = loss + weight * depth_loss
                depth_losses.append(float(depth_loss.detach()))
                if normal_reg > 0:  # the rendered surface turns like the LiDAR one (normals at the LiDAR's own size)
                    raw = torch.as_tensor(depths[camera_index], dtype=torch.float32, device=device)
                    k_raw = Ks[camera_index].clone()
                    k_raw[0] *= raw.shape[1] / width
                    k_raw[1] *= raw.shape[0] / height
                    rows = torch.arange(height, device=device) * raw.shape[0] // height  # nearest, like `lidar`
                    cols = torch.arange(width, device=device) * raw.shape[1] // width
                    lidar_normals, lidar_valid = (x[rows][:, cols] for x in depth_normals(raw, k_raw))
                    rendered_normals, rendered_valid = depth_normals(render[0, ..., 3], Ks[camera_index])
                    both = usable & lidar_valid & rendered_valid
                    if both.any():
                        normal_loss = (1.0 - (rendered_normals[both] * lidar_normals[both]).sum(dim=-1)).mean()
                        loss = loss + normal_reg * normal_loss
                        normal_losses.append(float(normal_loss.detach()))
        far = far_depths[camera_index] if use_depth and far_depths is not None and far_depth_weight > 0 else None
        if far is not None:  # DA3 depth past the LiDAR (worker da3_far_depth): the LiDAR loss at a fraction of its weight
            far = F.interpolate(torch.as_tensor(far, dtype=torch.float32, device=device)[None, None],
                                size=(height, width), mode="nearest")[0, 0]
            usable = (far > 0) & (alpha[0, ..., 0].detach() > 0.5)
            if ignore[camera_index] is not None:
                usable &= ~ignore[camera_index].to(device)
            if usable.any():
                weight = depth_weight if depth_weight_end is None else (
                    depth_weight_end + (depth_weight - depth_weight_end) * 0.5 * (1 + math.cos(math.pi * step / iterations)))
                loss = loss + far_depth_weight * weight * F.l1_loss(
                    1.0 / render[0, ..., 3][usable].clamp_min(1e-3), 1.0 / far[usable])
        loss.backward()
        if use_mcmc and detail_budget > 0:  # the error still pulling on each Gaussian it drew (detail_weights)
            strength = info["means2d"].absgrad.norm(dim=-1)
            strategy.grad_sum.index_add_(0, info["gaussian_ids"], strength)
            strategy.count.index_add_(0, info["gaussian_ids"], torch.ones_like(strength))
        torch.nn.utils.clip_grad_norm_(params.values(), 1.0)
        for optimizer in optimizers.values():  # selective: only the Gaussians this view drew (packed ids, unique)
            optimizer.step(info["gaussian_ids"]) if selective_adam else optimizer.step()
        for optimizer in extra_optimizers:
            optimizer.step()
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
            upper = math.log(max(scene_extent * 0.025, 1e-6))
            params["scales"].clamp_(lower, upper)
        for scheduler in [*schedulers.values(), *extra_schedulers]:
            scheduler.step()
        if use_mcmc:  # its position noise scales with the current means learning rate
            strategy.step_post_backward(params=params, optimizers=optimizers, state=strategy_state, step=step,
                                        info=info, lr=optimizers["means"].param_groups[0]["lr"])
        else:
            strategy.step_post_backward(
                params=params, optimizers=optimizers, state=strategy_state, step=step,
                info=info, packed=True,
            )
        if compact:  # a grow/split appended fp32 moments: back to bf16 before the next forward, not after it
            for optimizer in optimizers.values():
                optimizer.recast()
        if not use_mcmc and max_total_gaussians and len(params["means"]) >= max_total_gaussians:
            # ponytail: ends densification (and its opacity pruning) at the budget; the refine step
            # that crossed it can overshoot, at most 2x. Trim lowest-opacity rows with
            # gsplat.strategy.ops.remove if that overshoot ever matters.
            strategy.refine_stop_iter = step
        losses.append(float(loss.detach()))

    with torch.no_grad():
        alpha = torch.sigmoid(params["opacities"])
        physical_scales = torch.exp(params["scales"])
        finite = torch.isfinite(params["means"]).all(dim=1) & torch.isfinite(physical_scales).all(dim=1)
        keep = finite & (alpha >= min_opacity)
        if keep.sum() < 10_000:
            keep = finite & (alpha >= min(min_opacity, 0.01))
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
        "densification": "gsplat.MCMCStrategy" if use_mcmc else "gsplat.DefaultStrategy",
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
        "export_min_opacity": min_opacity,
        "fitted_population": int(len(params["means"])),
        "extra_seed_gaussians": 0 if extra_points is None else int(len(extra_points)),
        "depth_loss_weight": depth_weight if use_depth else 0.0,
        "depth_views": sum(depth is not None for depth in depths) if use_depth else 0,
        "initial_depth_loss": float(np.mean(depth_losses[:50])) if depth_losses else None,
        "final_depth_loss": float(np.mean(depth_losses[-50:])) if depth_losses else None,
        "exposure": exposure,
        "flatten_reg": flatten_reg,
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


def _align_pose(draw, viewmat: torch.Tensor, target: torch.Tensor, steps: int, keep: torch.Tensor | None = None) -> torch.Tensor:
    """Test-time camera alignment, the scene frozen: `steps` Adam steps on an se3_exp nudge (and a
    colour transform, so exposure does not pull the pose). draw(viewmat) renders the view at target's
    size, differentiably (evaluate_views passes half resolution); `keep` marks the pixels it covers
    (None: all). Returns the viewmat."""
    delta = torch.zeros(6, device=viewmat.device, requires_grad=True)
    affine = torch.zeros(3, 4, device=viewmat.device, requires_grad=True)
    optimizer = torch.optim.Adam([{"params": [delta], "lr": 5e-4}, {"params": [affine], "lr": 1e-2}])
    for _ in range(steps):
        render = apply_affine(draw(se3_exp(delta)[None] @ viewmat), affine)
        loss = F.l1_loss(render, target) if keep is None else F.l1_loss(render[keep], target[keep])
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        optimizer.step()
    return se3_exp(delta.detach())[None] @ viewmat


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
    masks: list | None = None,
    lens=None,
    gains=None,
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
    score; "psnr_reference_exposure" then keeps the raw score without it."""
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
            render, alpha, _ = rasterization(**splat, viewmats=viewmat, Ks=Ks, width=size[1], height=size[0],
                                             packed=True, near_plane=near, far_plane=far, **kwargs)
            return render[0], alpha[0], None
        origin, scale, canvas, grid, valid = warp(raw_hw, size, density)
        Ks = K.clone()  # pinhole K -> the canvas's: edges move by -origin, then scale
        Ks[:, :2, 2] -= torch.as_tensor(origin, dtype=Ks.dtype, device=device)
        Ks[:, 0, :] *= scale[0]
        Ks[:, 1, :] *= scale[1]
        render, alpha, _ = rasterization(**splat, viewmats=viewmat, Ks=Ks, width=canvas[1], height=canvas[0],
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

    rows, writer = [], None
    try:
        for index, source in enumerate(images):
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
                   "psnr_masked": None, "psnr_aligned_masked": None, "masked_fraction": None}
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
                aligned_view = _align_pose(lambda view: draw(view, K, raw_hw, half, density=1.0)[0], viewmats, small_target,
                                           align_steps, None if lens is None else warp(raw_hw, half, 1.0)[4])
                with torch.no_grad():
                    aligned = draw(aligned_view, K, raw_hw, (height, width))[0].clamp(0.0, 1.0)
                colored = apply_affine(aligned, fit_affine(*pick(valid, aligned, target))).clamp(0.0, 1.0)
            row["psnr_aligned"], row["ssim_aligned"] = _psnr(*pick(valid, colored, target)), ssim(colored, target, valid)
            if keep is not None and keep.any():
                row["psnr_aligned_masked"] = _psnr(colored[keep], target[keep])
            lidar = depths[index] if depths is not None else None
            if lidar is not None:
                lidar = F.interpolate(torch.as_tensor(lidar, dtype=torch.float32, device=device)[None, None],
                                      size=(height, width), mode="nearest")[0, 0]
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
    Video-only cleanup; the saved splat keeps them."""
    from scipy.spatial import cKDTree

    distances, index = cKDTree(means).query(means, k=neighbours + 1, workers=-1)
    spacing = distances[:, 1:].mean(axis=1)
    return spacing > ratio * np.median(spacing[index[:, 1:]], axis=1)


def render_video(splat_path: Path, destination: Path, viewmats: np.ndarray, intrinsic, width: int, height: int,
                 fps: int = 30, antialiased: bool = False, min_coverage: float = 0.0, near_m: float = 0.0,
                 supersample: int = 1, clean: bool = False) -> dict:
    """Render the splat along OpenCV world-to-camera matrices (N, 4, 4) with one 3x3 K into an mp4.
    A frame is left out when over a fifth of it is nearer than `near_m` (the camera is in or against
    a surface), or when its opaque share is under `min_coverage` and under 80% of the path's median
    (mostly unfitted space; a sparse scene is not judged against a dense one). supersample: render
    that many times larger and box-average down (less splat shimmer). clean: leave isolated floaters
    out of the video. Returns the counts."""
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
    Ks = torch.as_tensor(supersample_k(intrinsic, supersample), dtype=torch.float32, device=device)[None]

    def draw(viewmat):
        with torch.no_grad():
            image, alpha = rasterization(**splat, viewmats=torch.as_tensor(viewmat, dtype=torch.float32, device=device)[None],
                                         Ks=Ks, width=width * supersample, height=height * supersample, packed=True,
                                         near_plane=near, far_plane=far, render_mode="RGB+ED")[:2]
            if supersample > 1:  # (1, H, W, C) -> box average of each supersample x supersample block
                image, alpha = (F.avg_pool2d(x.permute(0, 3, 1, 2), supersample).permute(0, 2, 3, 1) for x in (image, alpha))
            return image, alpha

    if min_coverage > 0:  # a cheap first pass at a quarter size: how opaque this path's frames are
        small = width // 4, height // 4
        quarter = torch.as_tensor(intrinsic, dtype=torch.float32, device=device).clone()
        quarter[:2] *= 0.25
        coverage = [float(rasterization(**splat, viewmats=torch.as_tensor(viewmat, dtype=torch.float32, device=device)[None],
                                        Ks=quarter[None], width=small[0], height=small[1], packed=True, near_plane=near,
                                        far_plane=far)[1].mean()) for viewmat in viewmats]
        min_coverage = min(min_coverage, 0.8 * float(np.median(coverage)))
    writer = _video_writer(destination, width, height, fps=fps, crf=18)
    counts = {"frames": 0, "skipped_empty": 0, "skipped_inside": 0, "min_coverage": round(min_coverage, 3),
              "supersample": supersample, "floaters_dropped": dropped}
    try:
        for viewmat in viewmats:
            frame, alpha = draw(viewmat)
            opaque = alpha[0, ..., 0] > 0.5
            if float(alpha.mean()) < min_coverage:
                counts["skipped_empty"] += 1
                continue
            if float((opaque & (frame[0, ..., 3] < near_m)).float().mean()) > 0.2:
                counts["skipped_inside"] += 1
                continue
            writer.send((frame[0, ..., :3].clamp(0.0, 1.0) * 255.0).round().to(torch.uint8).cpu().numpy().tobytes())
            counts["frames"] += 1
    finally:
        writer.close()
    if not counts["frames"]:
        raise RuntimeError(f"every fly-through frame was empty or inside a surface: {counts}")
    return counts
