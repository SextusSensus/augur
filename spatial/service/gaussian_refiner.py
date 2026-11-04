from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from plyfile import PlyData, PlyElement
from scipy.spatial import cKDTree


SH_C0 = 0.28209479177387814


def _logit(value: torch.Tensor, epsilon: float = 1e-4) -> torch.Tensor:
    return torch.logit(value.clamp(epsilon, 1.0 - epsilon))


def _camera_matrices(extrinsics: np.ndarray, intrinsics: np.ndarray, scale: float, device: torch.device):
    count = len(extrinsics)
    viewmats = torch.eye(4, device=device).repeat(count, 1, 1)
    viewmats[:, :3, :4] = torch.as_tensor(extrinsics, dtype=torch.float32, device=device)
    Ks = torch.as_tensor(intrinsics, dtype=torch.float32, device=device).clone()
    Ks[:, :2, :] *= scale
    return viewmats, Ks


def _edge_loss(render: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
    render_dx, target_dx = render[:, 1:] - render[:, :-1], target[:, 1:] - target[:, :-1]
    render_dy, target_dy = render[1:, :] - render[:-1, :], target[1:, :] - target[:-1, :]
    return F.l1_loss(render_dx, target_dx) + F.l1_loss(render_dy, target_dy)


def _ssim_loss(render: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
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
    return 1.0 - ssim.mean()


def refine_gaussians(
    source: Path,
    destination: Path,
    images: np.ndarray,
    extrinsics: np.ndarray,
    intrinsics: np.ndarray,
    *,
    iterations: int = 1200,
    max_side: int = 384,
    max_gaussians: int = 500_000,
    max_total_gaussians: int | None = None,
) -> dict:
    """Photometrically refine one DA3 Gaussian scene against its recovered cameras.

    max_gaussians caps the DA3 seed population; max_total_gaussians (None = unlimited) stops
    densification once the population reaches it, which bounds VRAM on small cards.
    """
    from gsplat.rendering import rasterization
    from gsplat.strategy import DefaultStrategy

    if not torch.cuda.is_available():
        raise RuntimeError("Gaussian refinement requires CUDA")
    device = torch.device("cuda")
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

    images = np.asarray(images)
    if images.ndim != 4 or images.shape[-1] != 3:
        raise ValueError(f"expected NHWC RGB images, got {tuple(images.shape)}")
    image_height, image_width = images.shape[1:3]
    render_scale = min(1.0, max_side / max(image_height, image_width))
    width = max(32, round(image_width * render_scale))
    height = max(32, round(image_height * render_scale))
    # Convert and downscale one view at a time. The whole native-resolution stack as fp32
    # (146 MB per 12 MP photo, on the host and again on the GPU) was the refiner's largest
    # allocation; the per-image area filter produces the same targets.
    divisor = 255.0 if images.max() > 1.5 else 1.0
    ground_truth = torch.cat([
        F.interpolate(
            torch.as_tensor(image[None], dtype=torch.float32, device=device).permute(0, 3, 1, 2) / divisor,
            size=(height, width), mode="area",
        )
        for image in images
    ]).permute(0, 2, 3, 1).contiguous()
    viewmats, Ks = _camera_matrices(extrinsics, intrinsics, render_scale, device)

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
    optimizers = {
        name: torch.optim.Adam([{"params": [params[name]], "lr": rate}], betas=(0.9, 0.99))
        for name, rate in learning_rates.items()
    }
    schedulers = {
        name: torch.optim.lr_scheduler.LambdaLR(
            optimizer,
            lr_lambda=lambda step: 0.1 + 0.9 * 0.5 * (1.0 + math.cos(math.pi * step / max(iterations, 1))),
        )
        for name, optimizer in optimizers.items()
    }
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
    strategy.check_sanity(params, optimizers)
    strategy_state = strategy.initialize_state(scene_scale=scene_extent)

    losses: list[float] = []
    for step in range(iterations):
        camera_index = step % len(ground_truth)
        for optimizer in optimizers.values():
            optimizer.zero_grad(set_to_none=True)
        render, alpha, info = rasterization(
            means=params["means"],
            quats=F.normalize(params["quats"], dim=-1),
            scales=torch.exp(params["scales"]),
            opacities=torch.sigmoid(params["opacities"]),
            colors=torch.sigmoid(params["colors"]),
            viewmats=viewmats[camera_index:camera_index + 1],
            Ks=Ks[camera_index:camera_index + 1],
            width=width,
            height=height,
            packed=True,
            absgrad=True,
            near_plane=max(scene_extent * 1e-4, 1e-4),
            far_plane=max(scene_extent * 50.0, 100.0),
            render_mode="RGB",
        )
        strategy.step_pre_backward(
            params=params, optimizers=optimizers, state=strategy_state, step=step, info=info,
        )
        predicted = render[0, ..., :3]
        target = ground_truth[camera_index]
        photometric = 0.82 * F.l1_loss(predicted, target) + 0.18 * _edge_loss(predicted, target)
        opacity = torch.sigmoid(params["opacities"])
        sparsity = opacity.mean() * 5e-4
        binary_opacity = (opacity * (1.0 - opacity)).mean() * 2e-4
        oversized = F.relu(torch.exp(params["scales"]) - max(scene_extent * 0.012, 1e-4)).mean() * 2e-3
        loss = photometric + sparsity + binary_opacity + oversized
        loss.backward()
        torch.nn.utils.clip_grad_norm_(params.values(), 1.0)
        for optimizer in optimizers.values():
            optimizer.step()
        with torch.no_grad():
            # Bounds apply to the original population. Once the strategy has
            # split/pruned tensors, global scene-relative limits prevent both
            # needle Gaussians and screen-filling fog blobs.
            lower = math.log(max(scene_extent * 1e-6, 1e-8))
            upper = math.log(max(scene_extent * 0.025, 1e-6))
            params["scales"].clamp_(lower, upper)
        for scheduler in schedulers.values():
            scheduler.step()
        strategy.step_post_backward(
            params=params, optimizers=optimizers, state=strategy_state, step=step,
            info=info, packed=True,
        )
        if max_total_gaussians and len(params["means"]) >= max_total_gaussians:
            # ponytail: ends densification (and its opacity pruning) at the budget; the refine step
            # that crossed it can overshoot, at most 2x. Trim lowest-opacity rows with
            # gsplat.strategy.ops.remove if that overshoot ever matters.
            strategy.refine_stop_iter = step
        losses.append(float(loss.detach()))

    with torch.no_grad():
        alpha = torch.sigmoid(params["opacities"])
        physical_scales = torch.exp(params["scales"])
        finite = torch.isfinite(params["means"]).all(dim=1) & torch.isfinite(physical_scales).all(dim=1)
        keep = finite & (alpha >= 0.015)
        if keep.sum() < 10_000:
            keep = finite & (alpha >= 0.01)
        indices = torch.where(keep)[0].cpu().numpy()
        # Densification creates new rows, so use a schema-compatible template
        # rather than indexing the original PLY population.
        refined = np.zeros(len(indices), dtype=vertices.dtype)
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
        "densification": "gsplat.DefaultStrategy",
        "scene_extent": scene_extent,
        "initial_scale_percentiles": np.percentile(local_scale, [0, 25, 50, 75, 100]).tolist(),
        "per_gaussian_scale_multiplier_bounds": [0.12, 2.25],
        "initial_loss": losses[0] if losses else None,
        "final_loss": losses[-1] if losses else None,
    }
