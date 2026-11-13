"""Block-wise Gaussian fitting (VastGaussian / CityGS style) for captures too long for one fit's
Gaussian cap: a 6.9-min walk spreads the same ~3M Gaussians an 8 GB card holds over ~3x the surface
of a 2-min corridor. The seed cloud's ground plane is cut into cells of equal seed count (k-d, so a
hallway is cut along its length), each fitted on its own at the full cap with the cameras that see
it, then merged: each block keeps only the Gaussians inside its own cell (the overlap margins only
make the cell's border right), so the merged splat holds up to N x the cap in one world frame.

Numpy only at import (CPU-testable); plyfile and gaussian_refiner load inside fit_blocks.
World: the LiDAR path's ARKit frame, metres, +Y up (worker.lidar_world); boxes are axis-aligned with
the up axis unbounded. Cameras: OpenCV world-to-camera 3x4, K at the images' resolution.
"""
from __future__ import annotations

import math
import os
from pathlib import Path

import numpy as np

UP = 1  # +Y: ARKit / every published world (worker.publish)
SH_C0 = 0.28209479177387814
# Auto block count: Gaussians per m2 of seed surface (surface_area). Corridor b55e9c11's "all on" fit
# had 2.96M on ~900 m2 (job 60e32f5d, 25.4 dB aligned); at 3000 it stays one fit, and a scene 3x its
# surface gets 3+ blocks. ponytail: one measured point, not a curve; A/B it per scene class.
DENSITY = 3000.0
# Blocks share the job's optimization_steps (fit_blocks), so the step count is today's, but a step draws
# ~N x the Gaussians per view; past 4 the merged splat (~9M at 3M each) also slows scoring and viewers.
MAX_BLOCKS = 4
OVERLAP = 0.2  # each cell grows by this share of its own extent per side (VastGaussian: 0.2)
VIEW_SHARE = 0.25  # a view joins a block when this share of what it sees (seed area ~ 1/z^2) is in the block's region
GRID = 64  # visibility z-buffer width in cells (height by the image's aspect)
SAMPLE = 300_000  # seeds used for visibility
MIN_BLOCK_STEPS = 1000


def surface_area(points: np.ndarray, cell: float = 0.05) -> float:
    """m2 of surface a cloud covers: occupied cells x cell2, halved (a slanted or noisy surface fills ~2
    cells per cell of area; corridor job 60e32f5d: 1803 m2 of cells, 810 m2 of fused mesh)."""
    return 0.5 * len(np.unique(np.floor(np.asarray(points) / cell).astype(np.int64), axis=0)) * cell ** 2


def block_options(request: dict) -> dict:
    """Per-job (else env) block knobs. fit_blocks: 0 / "off" (default: one fit, as before), "auto"
    (count from surface_area x block_density / the Gaussian cap, at most block_max), or N."""
    def get(key, env, default):
        value = request.get(key, os.environ.get(env))
        return default if value is None else type(default)(value)

    blocks = str(get("fit_blocks", "SPATIAL_FIT_BLOCKS", "0")).strip().lower()
    if blocks not in ("auto",) and not blocks.isdigit() and blocks not in ("off", "false", "no", ""):
        raise ValueError(f"fit_blocks must be 0, 'auto' or a block count, got {blocks!r}")
    return {"fit_blocks": blocks if blocks == "auto" else int(blocks) if blocks.isdigit() else 0,
            "overlap": get("block_overlap", "SPATIAL_BLOCK_OVERLAP", OVERLAP),
            "density": get("block_density", "SPATIAL_BLOCK_DENSITY", DENSITY),
            "max_blocks": get("block_max", "SPATIAL_BLOCK_MAX", MAX_BLOCKS),
            "view_share": get("block_view_share", "SPATIAL_BLOCK_VIEW_SHARE", VIEW_SHARE)}


def auto_count(points: np.ndarray, cap: int | None, density: float = DENSITY, overlap: float = OVERLAP,
               max_blocks: int = MAX_BLOCKS) -> tuple[int, dict]:
    """Blocks so that each holds `density` Gaussians per m2 of its region within `cap` (1 when the cap
    is unlimited). Overlap margins count: a region is ~(1 + 2 overlap) x its cell."""
    area = surface_area(points)
    need = area * density
    if not cap:
        return 1, {"surface_m2": round(area, 1), "reason": "no Gaussian cap (unlimited card): one fit"}
    count = math.ceil(need / cap)
    if count > 1:
        count = math.ceil(need * (1 + 2 * overlap) / cap)
    chosen = int(min(max(count, 1), max_blocks))
    return chosen, {"surface_m2": round(area, 1), "wanted_gaussians": int(need), "cap": int(cap), "wanted_blocks": count,
                    "reason": "density" if chosen == count else f"capped at block_max {max_blocks}"}


def kd_cells(points: np.ndarray, count: int, axes=(0, 2)) -> list[tuple[np.ndarray, np.ndarray]]:
    """`count` axis-aligned boxes (lo, hi; +-inf on outer faces and the up axis) tiling all of space,
    each holding ~len(points) / count points: a cell for k is cut along its longer horizontal side at
    the floor(k/2)/k quantile, and both sides recurse. Membership is lo <= x < hi (in_box)."""
    cells = []

    def split(index, lo, hi, k):
        if k == 1 or len(index) < 2:
            cells.append((lo, hi))
            return
        part = points[index]
        axis = max(axes, key=lambda a: np.ptp(part[:, a]))
        left = k // 2
        cut = float(np.quantile(part[:, axis], left / k))
        below = part[:, axis] < cut
        lo_hi, hi_lo = hi.copy(), lo.copy()
        lo_hi[axis], hi_lo[axis] = cut, cut
        split(index[below], lo, lo_hi, left)
        split(index[~below], hi_lo, hi, k - left)

    split(np.arange(len(points)), np.full(3, -np.inf), np.full(3, np.inf), count)
    return cells


def in_box(points: np.ndarray, box) -> np.ndarray:
    lo, hi = box
    return np.all((points >= lo) & (points < hi), axis=1)


def partition(points: np.ndarray, count: int, overlap: float = OVERLAP) -> list[dict]:
    """kd_cells plus each cell's region: the cell grown per horizontal side by overlap x the extent of
    its own points (outer faces stay infinite, so every seed is in some region and some core)."""
    blocks = []
    for lo, hi in kd_cells(points, count):
        own = points[in_box(points, (lo, hi))]
        size = np.ptp(own, axis=0) if len(own) else np.zeros(3)
        size[UP] = 0.0
        blocks.append({"core": (lo, hi), "region": (lo - overlap * size, hi + overlap * size)})
    return blocks


def view_shares(points: np.ndarray, blocks: list[dict], extrinsics, intrinsics, hw, grid: int = GRID,
                sample: int = SAMPLE, seed: int = 0) -> dict:
    """Which blocks each view sees, from the seeds z-buffered on a coarse grid (front seed per cell;
    a seed counts when within 5% + 2 cm of its cell's front, weighted 1/z2 ~ its share of the image):
    core (V, B) and region (V, B) shares of that weight, owner (V,) = the block whose core holds most of
    the view (by camera position when it sees no seed), and front (V, gh, gw): for each grid cell the
    region membership of its front seed as a (B,) bool row, None where no seed (used for masks)."""
    rng = np.random.default_rng(seed)
    pts = points if len(points) <= sample else points[rng.choice(len(points), sample, replace=False)]
    pts = np.asarray(pts, np.float64)
    # Each seed covers ~spacing x spacing of surface: drawn as a square footprint (up to 7x7 cells) so a near
    # wall of sparse seeds still hides what is behind it. 2x the area: surface_area reads clean planes low.
    spacing = math.sqrt(2 * surface_area(points) / max(len(pts), 1))
    core = np.stack([in_box(pts, b["core"]) for b in blocks], axis=1)
    region = np.stack([in_box(pts, b["region"]) for b in blocks], axis=1)
    h, w = hw
    gw, gh = grid, max(1, round(grid * h / w))
    views = len(extrinsics)
    core_share, region_share = np.zeros((views, len(blocks))), np.zeros((views, len(blocks)))
    front = np.zeros((views, gh * gw, len(blocks)), bool)
    seen = np.zeros((views, gh * gw), bool)
    for v, (w2c, k) in enumerate(zip(np.asarray(extrinsics, np.float64), np.asarray(intrinsics, np.float64))):
        cam = pts @ w2c[:3, :3].T + w2c[:3, 3]
        z = cam[:, 2]
        ahead = np.flatnonzero(z > 0.05)
        u = (k[0, 0] * cam[ahead, 0] / z[ahead] + k[0, 2]) * gw / w
        r = (k[1, 1] * cam[ahead, 1] / z[ahead] + k[1, 2]) * gh / h
        around = (u >= -3) & (u < gw + 3) & (r >= -3) & (r < gh + 3)  # just outside still covers border cells
        idx, cu, cr = ahead[around], np.floor(u[around]).astype(int), np.floor(r[around]).astype(int)
        reach = np.minimum(3, np.ceil(0.5 * spacing * k[0, 0] * gw / w / z[idx])).astype(int)  # footprint radius, cells
        inside = (cu >= 0) & (cu < gw) & (cr >= 0) & (cr < gh)
        pairs = [(idx[inside], cr[inside] * gw + cu[inside])]
        wide = np.flatnonzero(reach > 0)  # only near seeds have a footprint past their own cell
        for dy in range(-3, 4):
            for dx in range(-3, 4):
                if dx or dy:
                    j = wide[(reach[wide] >= max(abs(dx), abs(dy))) & (cu[wide] + dx >= 0) & (cu[wide] + dx < gw)
                             & (cr[wide] + dy >= 0) & (cr[wide] + dy < gh)]
                    pairs.append((idx[j], (cr[j] + dy) * gw + cu[j] + dx))
        idx, cu, cr = idx[inside], cu[inside], cr[inside]
        if not len(idx):
            continue
        cand, cell = (np.concatenate(x) for x in zip(*pairs))
        order = np.lexsort((z[cand], cell))  # by cell, nearest first
        cand, cell = cand[order], cell[order]
        first = np.r_[True, cell[1:] != cell[:-1]]
        nearest = np.full(gh * gw, np.inf)
        nearest[cell[first]] = z[cand[first]]
        front[v, cell[first]] = region[cand[first]]
        seen[v, cell[first]] = True
        visible = z[idx] <= nearest[cr * gw + cu] * 1.05 + 0.02
        weight = 1.0 / z[idx[visible]] ** 2
        total = weight.sum()
        core_share[v] = weight @ core[idx[visible]] / total
        region_share[v] = weight @ region[idx[visible]] / total
    centres = np.stack([-w2c[:3, :3].T @ w2c[:3, 3] for w2c in np.asarray(extrinsics, np.float64)])
    by_position = np.argmax(np.stack([in_box(centres, b["core"]) for b in blocks], axis=1), axis=1)
    owner = np.where(core_share.sum(axis=1) > 0, np.argmax(core_share, axis=1), by_position)
    return {"core": core_share, "region": region_share, "owner": owner, "grid": (gh, gw),
            "front": front.reshape(views, gh, gw, len(blocks)), "seen": seen.reshape(views, gh, gw)}


def select_views(shares: dict, block: int, view_share: float = VIEW_SHARE) -> np.ndarray:
    """Views fitted in a block: those with view_share of their view in its region, and every view it owns
    (so each view is fitted at least once); if that is none, every view that sees the region at all."""
    chosen = (shares["region"][:, block] >= view_share) | (shares["owner"] == block)
    if not chosen.any():
        chosen = shares["region"][:, block] > 0
    return np.flatnonzero(chosen)


def outside_mask(shares: dict, view: int, block: int) -> np.ndarray:
    """(gh, gw) True where the view's front seed lies outside the block's region: content the block has no
    Gaussians for, so the fit ignores it (else it paints it onto the margin as floaters)."""
    return shares["seen"][view] & ~shares["front"][view, ..., block]


def _with_mask(person, grid_mask):
    """OR a coarse block mask into a full-size person mask (nearest), or use it alone."""
    if not grid_mask.any():
        return person
    if person is None:
        return grid_mask
    person = np.asarray(person, bool)
    rows = np.arange(person.shape[0]) * grid_mask.shape[0] // person.shape[0]
    cols = np.arange(person.shape[1]) * grid_mask.shape[1] // person.shape[1]
    return person | grid_mask[np.ix_(rows, cols)]


def _scale_colours(rows: np.ndarray, scale) -> None:
    """Divide each Gaussian's RGB by scale (3,), in place: DC through 0.5 + SH_C0 f_dc, SH rest linearly."""
    scale = np.asarray(scale, np.float64)
    rest = sorted((name for name in rows.dtype.names if name.startswith("f_rest_")), key=lambda n: int(n[7:]))
    per = len(rest) // 3
    for ch in range(3):
        rows[f"f_dc_{ch}"] = ((0.5 + SH_C0 * rows[f"f_dc_{ch}"]) / scale[ch] - 0.5) / SH_C0
        for name in rest[ch * per:(ch + 1) * per]:
            rows[name] = rows[name] / scale[ch]


def fitter(request: dict, refine, cap: int | None, cameras: dict):
    """worker hook: refine itself when fit_blocks is off, else fit_blocks bound to this job's options,
    Gaussian cap and cameras (every view's extrinsics, intrinsics, times, and the train indices)."""
    options = block_options(request)
    if not options["fit_blocks"]:
        return refine

    def fit(*args, **kwargs):
        return fit_blocks(refine, *args, cap=cap, cameras=cameras, **options, **kwargs)
    return fit


def fit_blocks(refine, source: Path, destination: Path, images, extrinsics, intrinsics, *, fit_blocks, cap,
               cameras: dict | None = None, overlap: float = OVERLAP, density: float = DENSITY,
               max_blocks: int = MAX_BLOCKS, view_share: float = VIEW_SHARE, **fit) -> dict:
    """refine_gaussians, block-wise: same arguments and report keys the worker reads (optimized_gaussians,
    refined_extrinsics, exposure), plus "blocks". Each block fits its region's seeds (and extra_points)
    with its views (select_views) and their per-view inputs, out-of-region pixels masked, at the full
    `cap`, for its share of `iterations` (by fitted views, so the job's total steps are unchanged), and
    keeps the Gaussians whose means end inside its cell. Per fit: a view's refined camera comes from the
    block that owns it; appearance affines stay training-only, as in one fit; exposure models are put on
    one gauge (each block's colours scaled so its gains match its neighbour's on their shared views) and
    every view of `cameras` (held-out ones too) takes the gain of the block that owns most of its view,
    from that block's training knots only, as one piecewise-linear model on the view times.
    fit_blocks: "auto" or a count; 1 (or auto choosing 1) is a plain refine call."""
    from plyfile import PlyData, PlyElement

    fit["max_total_gaussians"] = fit.get("max_total_gaussians", cap)  # the worker passes it; a block fit always gets `cap`
    seeds = PlyData.read(source)["vertex"].data
    points = np.column_stack((seeds["x"], seeds["y"], seeds["z"])).astype(np.float64)
    count, why = (auto_count(points, cap, density, overlap, max_blocks) if fit_blocks == "auto"
                  else (int(fit_blocks), {"reason": "requested"}))
    if count <= 1:
        report = refine(source, destination, images, extrinsics, intrinsics, **fit)
        report["blocks"] = {"count": 1, **why}
        return report

    blocks = partition(points, count, overlap)
    hw = np.asarray(images[0]).shape[:2]
    if cameras is None:
        cameras = {"extrinsics": extrinsics, "intrinsics": intrinsics, "times": fit.get("times"), "train": list(range(len(images)))}
    train = np.asarray(cameras["train"])
    shares = view_shares(points, blocks, cameras["extrinsics"], cameras["intrinsics"], hw)
    train_shares = {key: value[train] if isinstance(value, np.ndarray) else value for key, value in shares.items()}
    per_view = ("depths", "masks", "times", "far_depths", "shutter_rates")
    iterations = int(fit.pop("iterations", 1200))
    max_seeds = fit.pop("max_gaussians", None)
    fit.pop("max_total_gaussians")
    extra_points, extra_colors = fit.pop("extra_points", None), fit.pop("extra_colors", None)
    chosen = [select_views(train_shares, b, view_share) for b in range(count)]
    fitted_views = sum(len(c) for c in chosen)
    reports, refined, kept_rows = [], np.asarray(extrinsics, np.float32)[:, :3, :4].copy(), []
    for b, (block, views) in enumerate(zip(blocks, chosen)):
        inside = in_box(points, block["region"])
        seed_path = destination.parent / f"block-{b}-seed.ply"
        out_path = destination.parent / f"block-{b}.ply"
        PlyData([PlyElement.describe(seeds[inside], "vertex")], text=False).write(seed_path)
        args = {key: (None if fit.get(key) is None else [fit[key][i] for i in views]) for key in per_view}
        if fit.get("shutter_rates") is not None:
            args["shutter_rates"] = np.asarray(fit["shutter_rates"])[views]
        masks = [_with_mask(None if args["masks"] is None else args["masks"][n], outside_mask(train_shares, i, b))
                 for n, i in enumerate(views)]
        args["masks"] = masks if any(m is not None for m in masks) else None
        if extra_points is not None and len(extra_points):
            near = in_box(np.asarray(extra_points, np.float64), block["region"])
            args["extra_points"], args["extra_colors"] = extra_points[near], extra_colors[near]
        steps = max(MIN_BLOCK_STEPS, round(iterations * len(views) / fitted_views))
        report = refine(seed_path, out_path, [images[i] for i in views], np.asarray(extrinsics)[views],
                        np.asarray(intrinsics)[views], iterations=steps,
                        max_gaussians=int(inside.sum()) if max_seeds is None else min(int(inside.sum()), max_seeds),
                        max_total_gaussians=cap, **{**fit, **args})
        block_cameras = report.pop("refined_extrinsics")
        owned = np.flatnonzero(train_shares["owner"][views] == b)
        refined[views[owned]] = np.asarray(block_cameras)[owned]
        rows = PlyData.read(out_path)["vertex"].data
        keep = in_box(np.column_stack((rows["x"], rows["y"], rows["z"])).astype(np.float64), block["core"])
        kept_rows.append(rows[keep])
        seed_path.unlink()
        out_path.unlink()
        reports.append({"core": [np.round(x, 3).tolist() for x in block["core"]],
                        "region": [np.round(x, 3).tolist() for x in block["region"]],
                        "views": len(views), "views_owned": int(len(owned)), "seeds": int(inside.sum()),
                        "kept_gaussians": int(keep.sum()), "masked_views": int(sum(m is not None for m in masks)),
                        **report})

    exposure, scales = _merged_exposure(reports, chosen, shares, train_shares, cameras, fit)
    for rows, scale in zip(kept_rows, scales):
        if scale is not None:
            _scale_colours(rows, scale)
    merged = np.concatenate(kept_rows)
    PlyData([PlyElement.describe(merged, "vertex")], text=False).write(destination)
    vram = [r["vram"] for r in reports if r.get("vram")]
    return {"blocks": {"count": count, **why, "overlap": overlap, "view_share": view_share, "per_block": reports,
                       "views_fitted_total": fitted_views,
                       "method": "k-d cells of equal seed count on the ground plane; each block fits the seeds in its "
                                 "region with the views that see it (out-of-region pixels masked) and keeps the "
                                 "Gaussians inside its cell; no global polish (the merged population exceeds the cap)"},
            "iterations": sum(r["iterations"] for r in reports), "fit_views": len(images),
            "optimized_gaussians": int(len(merged)), "fitted_population": sum(r["fitted_population"] for r in reports),
            "gaussian_budget": cap, "densification": reports[0]["densification"], "sh_degree": reports[0]["sh_degree"],
            "rasterize_mode": reports[0]["rasterize_mode"], "refined_extrinsics": refined, "exposure": exposure,
            "vram": max(vram, key=lambda v: v["max_allocated_mb"]) if vram else None}


def _merged_exposure(reports, chosen, shares, train_shares, cameras, fit):
    """(merged exposure model for every view of `cameras`, per-block colour scale) or (None, [None...])."""
    models = [r.get("exposure") for r in reports]
    if not any(models):
        return None, [None] * len(reports)
    from gaussian_refiner import exposure_gains

    times = np.asarray(cameras["times"] if cameras.get("times") is not None else np.arange(len(shares["owner"])), np.float64)
    gains = [np.ones((len(times), 3)) if m is None else exposure_gains(m, times) for m in models]
    # One gauge: walk blocks from 0 through shared training views; s scales a block's gains up and its colours down.
    train = np.asarray(cameras["train"])
    scale = [None] * len(reports)
    scale[0], todo = np.ones(3), [0]
    while todo:
        parent = todo.pop()
        for b in range(len(reports)):
            shared = np.intersect1d(chosen[parent], chosen[b])
            if scale[b] is None and len(shared) and models[b] and models[parent]:
                t = train[shared]
                scale[b] = np.median(gains[parent][t] * scale[parent] / gains[b][t], axis=0)
                todo.append(b)
    scale = [np.ones(3) if s is None else s for s in scale]
    owner = shares["owner"]
    per_view = np.stack([gains[owner[v]][v] * scale[owner[v]] for v in range(len(times))])
    knot_times, first = np.unique(times, return_index=True)
    model = {"model": "render x exp(log_gains), RGB, piecewise-linear in time; one knot per view at its capture time "
                      "holding the gain of the block that owns most of the view (that block's training knots only), "
                      "every block's colours on block 0's gauge",
             "knot_frames": fit.get("exposure_knot_frames"), "time_unit": "the caller's times",
             "knot_times": knot_times.tolist(), "log_gains": np.log(per_view[first]).tolist(),
             "block_of_view": owner.tolist(), "block_gauge_scale": [np.round(s, 4).tolist() for s in scale]}
    return model, [None if np.allclose(s, 1) else s for s in scale]
