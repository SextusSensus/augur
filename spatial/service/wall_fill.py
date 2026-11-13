"""Synthetic wall fill: guess what the unobserved parts of a wall look like.

The output is SYNTHETIC data. It is written to its own file (scene-splat-wallfill.ply) and is never
mixed into scene-splat.ply, which stays real capture only (README: label generative output, keep it
out of real-capture ground truth). Geometry is honest about what it is: points on a plane fitted to
the observed wall, coloured by inpainting the observed wall texture. A hole the depth sensor saw
through (a door, a window, an opening) is left open.

World frame: the scene's own (metres, +Y up). numpy, scipy and OpenCV only.
  fill(means, rgb, seen_through) -> points, rgb, quaternions (w, x, y, z; disc normal = local z), report
"""
from __future__ import annotations

import cv2
import numpy as np
from scipy.spatial import cKDTree

CELL_M = 0.05  # floor-plan grid that finds the walls
PIXEL_M = 0.02  # wall texture resolution; also the size of a fill disc
# Fill sits this far behind the surface (away from the cameras; under the floor), so it shows through the gaps
# and does not cover real Gaussians: in the plane it cost 0.45 dB held-out on a75bd90b with the overlay on.
BEHIND_M = 0.04
# ponytail: the only backend is OpenCV Telea inpainting, a classical method, not a generative model.
# It continues flat paint and simple texture; it cannot invent a door or a poster. Add a diffusion
# inpainting backend here (same texture + mask in, texture out) when its weights are on the box.
METHODS = {"telea": "opencv-telea (classical inpainting, not a generative model)"}


def wall_segments(means: np.ndarray, floor: float, low: float = 0.3, high: float = 2.2, min_length_m: float = 1.0,
                  bridge_m: float = 1.0) -> tuple[np.ndarray, np.ndarray]:
    """Vertical walls as floor-plan segments: (N, 2, 2) end points (x, z) in metres, longest first,
    near-duplicates dropped; and the (x, z) origin of the grid. A cell is wall when points fill at
    least 8 of the 10 cm height bins between `low` and `high` above the floor."""
    band = means[(means[:, 1] > floor + low) & (means[:, 1] < floor + high)]
    if len(band) < 100:
        return np.zeros((0, 2, 2)), np.zeros(2)
    origin = band[:, [0, 2]].min(axis=0)
    cell = ((band[:, [0, 2]] - origin) / CELL_M).astype(np.int64)
    level = ((band[:, 1] - floor - low) / 0.1).astype(np.int64)
    width, depth = cell.max(axis=0) + 1
    filled = np.unique(np.column_stack([cell, level]), axis=0)
    levels = np.zeros((depth, width), np.int32)
    np.add.at(levels, (filled[:, 1], filled[:, 0]), 1)
    lines = cv2.HoughLinesP((levels >= 8).astype(np.uint8) * 255, 1, np.pi / 180, threshold=int(min_length_m / CELL_M * 0.6),
                            minLineLength=min_length_m / CELL_M, maxLineGap=bridge_m / CELL_M)
    if lines is None:
        return np.zeros((0, 2, 2)), origin
    segments = lines.reshape(-1, 2, 2).astype(np.float64) * CELL_M + origin
    segments = segments[np.argsort(-np.linalg.norm(segments[:, 1] - segments[:, 0], axis=1))]
    kept = []
    for a, b in segments:  # drop a segment that lies along a longer one already kept
        for c, d in kept:
            along = (d - c) / np.linalg.norm(d - c)
            off = lambda p: abs(along[0] * (p - c)[1] - along[1] * (p - c)[0])
            inside = lambda p: -0.2 <= (p - c) @ along <= np.linalg.norm(d - c) + 0.2
            if off(a) < 0.1 and off(b) < 0.1 and inside(a) and inside(b):
                break
        else:
            kept.append((a, b))
    return np.array(kept).reshape(-1, 2, 2), origin


def fill(means: np.ndarray, rgb: np.ndarray, seen_through=None, floor: float | None = None, height_m: float = 2.6,
         thickness_m: float = 0.06, reach_m: float = 0.5, method: str = "telea", sizes=None,
         min_observed: float = 0.3, surface=None, cov=None, eyes=None) -> tuple[np.ndarray, np.ndarray, np.ndarray, dict]:
    """Fill points for the holes in the scene's walls.
    means (N, 3) and rgb (N, 3, 0-255): the opaque Gaussians of the real splat. seen_through(points)
    -> bool per point: True where the depth sensor measured free space (those holes stay open).
    A hole pixel is filled only within `reach_m` of observed wall on the same plane. sizes (N,): each
    Gaussian's largest scale in metres; a pixel within 2 x that of a Gaussian is observed wall, not a
    hole (the rule the coverage metric uses). A plane observed over less than `min_observed` of its
    rectangle is not a wall the capture supports: it is skipped and counted (`skipped_weak_planes`).
    surface (M, 3): the depth sensor's measured points. When given, a hole pixel is filled only where
    those points lie on the plane (`measured`: the sensor saw a wall the splat lacks); the rest is
    counted as `unconfirmed_m2` and left empty. cov (N, 3, 3; `covariances`): when given, a pixel is observed
    wall only inside a Gaussian's footprint on the plane (`footprint`), so the gaps between discs that stand
    on edge to the wall count as holes; `sizes` still decides whether the plane is a wall at all.
    eyes (M, 3): camera centres; when given, the fill is set BEHIND_M behind the wall as the nearest cameras see it."""
    means, rgb = np.asarray(means, np.float64), np.asarray(rgb, np.float64)
    if floor is None:
        floor = float(np.percentile(means[:, 1], 2))
    segments, _ = wall_segments(means, floor)
    points, colors, quats, rows = [], [], [], []
    report = {"synthetic": True, "method": METHODS[method], "floor_y": round(floor, 3), "planes": 0, "filled_m2": 0.0,
              "skipped_open_m2": 0.0, "unconfirmed_m2": 0.0, "skipped_weak_planes": 0, "min_observed": min_observed, "reach_m": reach_m}
    radius = np.full(len(means), 1.5 * PIXEL_M) if sizes is None else 2 * np.asarray(sizes, np.float64)
    taken = np.zeros(0, np.int64)  # thickness-size cells an earlier (longer) plane already filled
    pack = lambda p: np.floor(p / thickness_m).astype(np.int64) @ np.array([1, 1 << 21, 1 << 42])
    up = np.array([0.0, 1.0, 0.0])
    for a, b in segments:
        length = float(np.linalg.norm(b - a))
        along = np.array([(b - a)[0], 0.0, (b - a)[1]]) / length
        normal = np.cross(along, up)
        relative = means - np.array([a[0], floor, a[1]])
        u, v, off = relative @ along, relative[:, 1], relative @ normal
        near = (np.abs(off) < thickness_m) & (u >= 0) & (u < length) & (v >= 0) & (v < height_m)
        if near.sum() < 50:
            continue
        off0 = float(np.median(off[near]))  # the plane sits on the observed wall, not on the Hough line
        size = (int(np.ceil(height_m / PIXEL_M)), int(np.ceil(length / PIXEL_M)))
        row, column = (v[near] / PIXEL_M).astype(np.int64), (u[near] / PIXEL_M).astype(np.int64)
        count = np.zeros(size)
        np.add.at(count, (row, column), 1)
        texture = np.zeros((*size, 3))
        np.add.at(texture, (row, column), rgb[near])
        seen = count > 0
        texture[seen] /= count[seen][:, None]
        # Observed wall = inside a Gaussian's own footprint. Centres alone under-count: one 10 cm disc
        # covers 25 pixels but has one centre.
        rows_a, columns_a = np.indices(size).reshape(2, -1)
        gap, nearest = cKDTree(np.column_stack([u[near], v[near]])).query(
            np.column_stack([(columns_a + 0.5) * PIXEL_M, (rows_a + 0.5) * PIXEL_M]), k=8)
        wall = (gap <= radius[near][nearest]).any(axis=1).reshape(size)
        weak = wall.mean() < min_observed
        if cov is not None:  # head-on coverage; the loose rule above still says whether this is a wall
            wall = (gap <= footprint(cov[near], along, up)[nearest]).any(axis=1).reshape(size)
        if weak:
            report["skipped_weak_planes"] += 1
            continue
        distance = cv2.distanceTransform((~wall).astype(np.uint8), cv2.DIST_L2, 3) * PIXEL_M
        hole = ~wall & (distance <= reach_m)
        if not hole.any():
            continue
        rows_h, columns_h = np.nonzero(hole)
        centre = (np.array([a[0], floor, a[1]]) + np.outer((columns_h + 0.5) * PIXEL_M, along)
                  + np.outer((rows_h + 0.5) * PIXEL_M, up) + off0 * normal)
        is_open = np.zeros(len(centre), bool) if seen_through is None else np.asarray(seen_through(centre), bool)
        if is_open.any():  # an opening is open as a whole: grow it so its rim is not painted over
            opening = np.zeros(size, np.uint8)
            opening[rows_h[is_open], columns_h[is_open]] = 1
            is_open = cv2.dilate(opening, np.ones((7, 7), np.uint8))[rows_h, columns_h] > 0
        painted = cv2.inpaint(texture.clip(0, 255).astype(np.uint8), (~seen).astype(np.uint8), 5, cv2.INPAINT_TELEA)
        sure = np.ones(len(centre), bool)
        if surface is not None:
            s = np.asarray(surface, np.float64) - np.array([a[0], floor, a[1]])
            on = np.abs(s @ normal - off0) < thickness_m
            sure = measured(s[on, 1], s[on] @ along, size)[rows_h, columns_h]
        report["unconfirmed_m2"] = round(report["unconfirmed_m2"] + float((~is_open & ~sure).sum()) * PIXEL_M**2, 2)
        keep = ~is_open & sure & ~np.isin(pack(centre), taken)  # a parallel duplicate plane must not paint twice
        taken = np.concatenate([taken, np.unique(pack(centre[keep]))])
        if eyes is not None and len(eyes):  # the room side: where the cameras within 5 m of the wall's middle stood
            e = np.asarray(eyes, np.float64) - (np.array([a[0], floor, a[1]]) + 0.5 * length * along)
            side = np.sign(np.median((e @ normal)[np.linalg.norm(e, axis=1) < 5.0]) - off0) if (np.linalg.norm(e, axis=1) < 5.0).any() else 0.0
            centre = centre - side * BEHIND_M * normal
        points.append(centre[keep])
        colors.append(painted[rows_h[keep], columns_h[keep]])
        # Disc frame: local x along the wall, local y up, local z the wall normal.
        quats.append(np.tile(quaternion(np.column_stack([along, up, normal])), (int(keep.sum()), 1)))
        area, open_area = float(keep.sum()) * PIXEL_M**2, float(is_open.sum()) * PIXEL_M**2
        report["planes"] += 1
        report["filled_m2"] += area
        report["skipped_open_m2"] += open_area
        rows.append({"from_xz": a.round(2).tolist(), "to_xz": b.round(2).tolist(), "filled_m2": round(area, 2),
                     "skipped_open_m2": round(open_area, 2), "observed_fraction": round(float(wall.mean()), 3)})
    report.update(filled_m2=round(report["filled_m2"], 2), skipped_open_m2=round(report["skipped_open_m2"], 2), per_plane=rows)
    if not points:
        return np.zeros((0, 3), np.float32), np.zeros((0, 3), np.uint8), np.zeros((0, 4), np.float32), {**report, "points": 0}
    points, colors, quats = np.concatenate(points), np.concatenate(colors), np.concatenate(quats)
    # Planes that cross (corners, duplicate segments) fill the same spot twice: one point per pixel-size cell.
    _, first = np.unique(np.floor(points / PIXEL_M).astype(np.int64), axis=0, return_index=True)
    report["points"] = int(len(first))
    return points[first].astype(np.float32), colors[first].astype(np.uint8), quats[first].astype(np.float32), report


PHOTO_CELL_M = 0.015  # photo wall cell: one flat disc per 1.5 cm of measured wall


def photo_walls(means, solid, surface, floor: float, cameras, ks, depths, depth_ks, photo, size, height_m: float = 2.6,
                band_m: float = 0.06, step: int = 3, near_m: float = 0.06, levels=(),
                level_band_m: float = 0.10, cov=None, behind_m: float = 0.0) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, dict]:
    """Walls from measurements only: shape from the depth sensor, colour from the photos. REAL data, no inpainting.
    On every wall plane (wall_segments of the solid Gaussians), each PHOTO_CELL_M cell that `surface` points
    (the LiDAR cloud) lie on becomes a flat disc in the plane. Its colour is the blend of the training photos
    that see it: the depth map agrees at that pixel (nothing in front), weighted by (head-on / distance)^4, so
    the nearest, most frontal photo dominates and exposure steps between photos do not show as seams. A cell
    no photo saw takes the colour of a seen cell within near_m (counted); farther ones are left out.
    cameras (V, 3-4, 4) world-to-camera and ks (V, 3, 3) at `size` (height, width); depths[v] a depth map or
    None with depth_ks[v]; photo(v) -> float RGB 0-1 at `size`. Every `step`-th view is used.
    levels: heights (world y) of floors and ceilings to treat the same way: cells where surface points lie within
    band_m of that height; their Gaussians are the solid ones within level_band_m of it (a fitted floor is thick).
    Something standing on the floor has no surface points at floor height under it, so it keeps its Gaussians.
    cov (N, 3, 3; `covariances` of all `means`): hybrid. The fit is kept where it is sound and patched where it is
    broken. A Gaussian in a surface band is sound when it lies flat in it (extent along the surface normal under
    0.35 of its longest axis); a cell inside a sound Gaussian's footprint gets no disc; the other band Gaussians
    (standing on edge, needles) are the returned in_band, replaceable where a disc sits next to them.
    behind_m: the discs are written this far behind their surface, on the side away from the cameras that stood
    within 5 m (colours are still sampled on the surface), so the fit's own Gaussians draw in front of them.
    Returns (points, rgb uint8, quats w,x,y,z with the disc normal = wall normal, in_band, report): in_band marks
    the Gaussians (all of `means`) within band_m of a measured wall cell, the ones a photo wall can replace.
    On 01c71bab (2026-11-12): 485.8 m2 of wall, 82 % coloured; replacing the 684,338 wall-band Gaussians made
    walls solid from any angle and cost 0.46 dB held-out on the capture path (20.733 -> 20.275 at half size)."""
    from scipy.spatial import cKDTree

    means = np.asarray(means, np.float64)
    surface = np.asarray(surface, np.float64)
    fh, fw = size
    up = np.array([0.0, 1.0, 0.0])
    segments, _ = wall_segments(means[solid], floor)
    pts, nrm, in_band = [], [], np.zeros(len(means), bool)
    band_normal = np.zeros((len(means), 3), np.float32)  # the surface normal of the band a Gaussian is in
    taken = np.zeros(0, np.int64)  # band-size cells an earlier (longer) plane already covers
    pack = lambda p: np.floor(p / band_m).astype(np.int64) @ np.array([1, 1 << 21, 1 << 42])
    eyes = np.array([-np.asarray(e, np.float64)[:3, :3].T @ np.asarray(e, np.float64)[:3, 3] for e in cameras])

    def room_side(point, normal):  # +1 when the cameras within 5 m stood on the normal's side of the surface
        rel_e = eyes - point
        close = np.linalg.norm(rel_e, axis=1) < 5.0
        return float(np.sign(np.median((rel_e @ normal)[close]))) if close.any() else 0.0

    back = []  # per plane: the unit vector from the surface away from the cameras
    for a, b in segments:
        length = float(np.linalg.norm(b - a))
        along = np.array([(b - a)[0], 0.0, (b - a)[1]]) / length
        normal = np.cross(along, up)
        origin = np.array([a[0], floor, a[1]])
        rel = means - origin
        u, v, off = rel @ along, rel[:, 1], rel @ normal
        inside = (u >= 0) & (u < length) & (v >= 0) & (v < height_m)
        near = solid & inside & (np.abs(off) < band_m)
        if near.sum() < 50:
            continue
        off0 = float(np.median(off[near]))
        s = surface - origin
        on = np.abs(s @ normal - off0) < band_m
        grid = (int(np.ceil(height_m / PHOTO_CELL_M)), int(np.ceil(length / PHOTO_CELL_M)))
        row, column = np.floor(s[on, 1] / PHOTO_CELL_M).astype(int), np.floor((s[on] @ along) / PHOTO_CELL_M).astype(int)
        ok = (row >= 0) & (row < grid[0]) & (column >= 0) & (column < grid[1])
        count = np.zeros(grid, np.float32)
        np.add.at(count, (row[ok], column[ok]), 1)
        there = cv2.boxFilter(count, -1, (7, 7), normalize=False, borderType=cv2.BORDER_CONSTANT) >= 3  # ~10 cm, as measured()
        rows_m, columns_m = np.nonzero(there)
        if not len(rows_m):
            continue
        cells = origin + np.outer((columns_m + 0.5) * PHOTO_CELL_M, along) + np.outer((rows_m + 0.5) * PHOTO_CELL_M, up) + off0 * normal
        fresh = ~np.isin(pack(cells), taken)
        taken = np.concatenate([taken, np.unique(pack(cells[fresh]))])
        pts.append(cells[fresh])
        nrm.append(np.tile(normal, (int(fresh.sum()), 1)))
        back.append(np.tile(-room_side(origin + 0.5 * length * along + off0 * normal, normal) * normal, (int(fresh.sum()), 1)))
        index = np.flatnonzero(inside & (np.abs(off - off0) < band_m))
        r = np.clip((v[index] / PHOTO_CELL_M).astype(int), 0, grid[0] - 1)
        c = np.clip((u[index] / PHOTO_CELL_M).astype(int), 0, grid[1] - 1)
        in_band[index[there[r, c]]] = True
        band_normal[index[there[r, c]]] = normal
    wall_cells = sum(len(p) for p in pts)
    if len(levels):  # floors and ceilings: one grid over the scan's footprint per height
        low = surface[:, [0, 2]].min(axis=0) - 0.1
        grid = tuple(np.ceil((surface[:, [0, 2]].max(axis=0) + 0.1 - low) / PHOTO_CELL_M).astype(int))
        g_col, g_row = np.floor((means[:, [0, 2]] - low) / PHOTO_CELL_M).astype(int).T
        g_ok = (g_col >= 0) & (g_col < grid[0]) & (g_row >= 0) & (g_row < grid[1])
    for height in levels:
        on = np.abs(surface[:, 1] - height) < band_m
        column, row = np.floor((surface[on][:, [0, 2]] - low) / PHOTO_CELL_M).astype(int).T
        count = np.zeros(grid, np.float32)
        np.add.at(count, (column, row), 1)
        there = cv2.boxFilter(count, -1, (7, 7), normalize=False, borderType=cv2.BORDER_CONSTANT) >= 3
        columns_m, rows_m = np.nonzero(there)
        if not len(rows_m):
            continue
        pts.append(np.column_stack([low[0] + (columns_m + 0.5) * PHOTO_CELL_M, np.full(len(rows_m), float(height)),
                                    low[1] + (rows_m + 0.5) * PHOTO_CELL_M]))
        nrm.append(np.tile(up, (len(rows_m), 1)))
        back.append(np.tile(-np.sign(np.median(eyes[:, 1]) - float(height)) * up, (len(rows_m), 1)))  # a floor: down; a ceiling: up
        index = np.flatnonzero(solid & g_ok & (np.abs(means[:, 1] - height) < level_band_m))
        in_band[index[there[g_col[index], g_row[index]]]] = True
        band_normal[index[there[g_col[index], g_row[index]]]] = up
    report = {"synthetic": False, "shape": "depth sensor points on wall planes, floors and ceilings",
              "colour": "training photos, blended; no inpainting", "cell_m": PHOTO_CELL_M, "band_m": band_m, "planes": len(pts),
              "levels_y": [round(float(h), 3) for h in levels], "wall_cells": int(wall_cells), "views_used": 0}
    none = np.zeros((0, 3), np.float32), np.zeros((0, 3), np.uint8), np.zeros((0, 4), np.float32), in_band, report
    if not pts:
        return none
    points, normals, back = np.concatenate(pts), np.concatenate(nrm), np.concatenate(back)
    weight, colour = np.zeros(len(points)), np.zeros((len(points), 3))
    for view in range(0, len(cameras), step):
        if depths[view] is None or depth_ks[view] is None:
            continue
        e = np.asarray(cameras[view], np.float64)
        cam = points @ e[:3, :3].T + e[:3, 3]
        z = np.maximum(cam[:, 2], 1e-6)
        ray = points + e[:3, :3].T @ e[:3, 3]  # point - camera centre
        distance = np.linalg.norm(ray, axis=1)
        facing = np.abs((ray * normals).sum(axis=1)) / np.maximum(distance, 1e-9)
        k, kd, depth = np.asarray(ks[view], np.float64), np.asarray(depth_ks[view], np.float64), np.asarray(depths[view], np.float32)
        x, y = k[0, 0] * cam[:, 0] / z + k[0, 2], k[1, 1] * cam[:, 1] / z + k[1, 2]
        xd, yd = kd[0, 0] * cam[:, 0] / z + kd[0, 2], kd[1, 1] * cam[:, 1] / z + kd[1, 2]
        i = np.flatnonzero((cam[:, 2] > 0.3) & (x >= 1) & (x < fw - 2) & (y >= 1) & (y < fh - 2) & (xd >= 0) & (xd < depth.shape[1] - 1)
                           & (yd >= 0) & (yd < depth.shape[0] - 1) & (facing > 0.25))
        if not len(i):
            continue
        seen = depth[np.round(yd[i]).astype(int), np.round(xd[i]).astype(int)]
        i = i[(seen > 0) & (np.abs(seen - z[i]) < 0.06 + 0.02 * z[i])]  # the sensor measured this wall here: nothing in front
        if not len(i):
            continue
        image = photo(view)
        x0, y0 = np.floor(x[i]).astype(int), np.floor(y[i]).astype(int)
        ax, ay = (x[i] - x0)[:, None], (y[i] - y0)[:, None]
        w = (facing[i] / distance[i]) ** 4
        colour[i] += w[:, None] * (image[y0, x0] * (1 - ax) * (1 - ay) + image[y0, x0 + 1] * ax * (1 - ay)
                                   + image[y0 + 1, x0] * (1 - ax) * ay + image[y0 + 1, x0 + 1] * ax * ay)
        weight[i] += w
        report["views_used"] += 1
    have = weight > 0
    if not have.any():
        return none
    colour[have] /= weight[have][:, None]
    seen_share = float(have.mean())
    gap, nearest = cKDTree(points[have]).query(points[~have], k=1, distance_upper_bound=near_m)
    close = np.isfinite(gap)
    borrowed = np.flatnonzero(~have)[close]
    colour[borrowed] = colour[np.flatnonzero(have)[nearest[close]]]
    have[borrowed] = True
    if cov is not None:  # hybrid: no disc where a flat Gaussian of the fit already covers the cell
        band = np.flatnonzero(in_band)
        c, n = np.asarray(cov)[band].astype(np.float64), band_normal[band].astype(np.float64)
        sigma = np.sqrt(np.clip(np.linalg.eigvalsh(c), 0, None))  # ascending
        flat = np.sqrt(np.clip(np.einsum("ni,nij,nj->n", n, c, n), 0, None)) < 0.35 * sigma[:, 2]
        reach = np.r_[1.5 * np.sqrt(sigma[flat, 1] * sigma[flat, 2]), 0.0]  # footprint radius; 0 for 'no neighbour'
        covered = np.zeros(len(points), bool)
        if flat.any():
            gap, nearest = cKDTree(means[band[flat]]).query(points, k=4, distance_upper_bound=0.3)
            covered = (gap <= reach[nearest]).any(axis=1)
        report.update(hybrid=True, sound_gaussians=int(flat.sum()), broken_gaussians=int((~flat).sum()),
                      cells_covered_by_the_fit=int((covered & have).sum()))
        have &= ~covered
        in_band[band[flat]] = False
        if not have.any():
            return none
    # Only a Gaussian with a disc next to it is replaceable: where no photo saw the wall, the fit's own Gaussians stay
    # (dropping them there left black holes and cost 2.2 dB held-out on 01c71bab).
    band = np.flatnonzero(in_band)
    in_band[band[~np.isfinite(cKDTree(points[have]).query(means[band], k=1, distance_upper_bound=band_m)[0])]] = False
    quats = np.zeros((len(points), 4), np.float32)
    for n in np.unique(normals.round(6), axis=0):
        along = np.cross(up, n) if abs(n @ up) < 0.9 else np.array([1.0, 0.0, 0.0])  # a floor or ceiling: world x
        along /= np.linalg.norm(along)
        quats[(np.abs(normals - n) < 1e-5).all(axis=1)] = quaternion(np.column_stack([along, np.cross(n, along), n]))
    report.update(wall_m2=round(wall_cells * PHOTO_CELL_M**2, 1), level_m2=round((len(points) - wall_cells) * PHOTO_CELL_M**2, 1), cells=int(len(points)), seen_by_a_photo_share=round(seen_share, 3),
                  coloured_from_a_neighbour=int(len(borrowed)), left_out_unseen=int((~have).sum()), points=int(have.sum()),
                  gaussians_in_band=int(in_band.sum()))
    report["behind_m"] = behind_m
    return ((points[have] + behind_m * back[have]).astype(np.float32), (colour[have].clip(0, 1) * 255).round().astype(np.uint8),
            quats[have], in_band, report)


def covariances(scales, quats) -> np.ndarray:
    """(N, 3, 3) world covariances of Gaussians: scales (N, 3) in metres, quaternions (N, 4) as w, x, y, z."""
    from scipy.spatial.transform import Rotation

    r = Rotation.from_quat(np.asarray(quats, np.float64)[:, [1, 2, 3, 0]]).as_matrix()
    return np.einsum("nij,nj,nkj->nik", r, np.asarray(scales, np.float64) ** 2, r)


def footprint(cov, a, b) -> np.ndarray:
    """Radius (m) each Gaussian covers on the plane spanned by the unit vectors a and b: 1.5 x the geometric
    mean of its two sigmas in that plane. A disc lying in the plane covers its own size; one standing on
    edge covers a sliver (on a75bd90b a third of the wall discs stand over 60 deg off the wall).
    ponytail: a round stand-in for an ellipse; rasterise the ellipse if thin gaps along long discs matter."""
    plane = np.stack([a, b])
    return 1.5 * np.clip(np.linalg.det(plane @ np.asarray(cov, np.float64) @ plane.T), 0, None) ** 0.25


def measured(v, u, size, hits: int = 3) -> np.ndarray:
    """Texture-grid mask (rows v, columns u) of what the depth sensor measured: cells with at least `hits`
    of its points (v, u in metres on the plane) in the 5 x 5 cells (10 cm) around them.
    ponytail: `hits` assumes a cloud of about one point per 2 cm; scale it if the cloud gets sparser."""
    row, column = np.floor(np.asarray(v) / PIXEL_M).astype(np.int64), np.floor(np.asarray(u) / PIXEL_M).astype(np.int64)
    ok = (row >= 0) & (row < size[0]) & (column >= 0) & (column < size[1])
    count = np.zeros(size, np.float32)
    np.add.at(count, (row[ok], column[ok]), 1)
    return cv2.boxFilter(count, -1, (5, 5), normalize=False, borderType=cv2.BORDER_CONSTANT) >= hits


def quaternion(matrix: np.ndarray) -> np.ndarray:
    """(w, x, y, z) of a rotation matrix (the splat PLY's rot_0..rot_3 order)."""
    from scipy.spatial.transform import Rotation

    x, y, z, w = Rotation.from_matrix(matrix).as_quat()
    return np.array([w, x, y, z])


def fill_floor(means: np.ndarray, rgb: np.ndarray, floor: float, seen_through=None, sizes=None, band_m: float = 0.15,
               reach_m: float = 0.5, method: str = "telea", surface=None, cov=None) -> tuple[np.ndarray, np.ndarray, np.ndarray, dict]:
    """SYNTHETIC floor fill: points for the holes in the scene's floor, guessed from the floor around them.
    means (N, 3) / rgb (N, 3, 0-255): the opaque Gaussians of the real splat; floor: its height (+Y up).
    Floor Gaussians are those within `band_m` of that height: a fitted floor is 10-20 cm thick (on c78e2277
    a 6 cm band missed half of it and the fill painted 76 m2 over real floor), so the band is 15 cm.
    A floor pixel within 2 x a Gaussian's size of one (sizes, as in fill) is observed. A hole pixel is
    filled only when observed floor lies within `reach_m` on every side (it is inside the closing of the
    observed floor by reach_m), so the outline of the scanned floor never grows: a hole up to 2 x reach_m
    wide is closed, the unscanned room next door is not. Holes the depth sensor saw down through
    (seen_through: a stairwell, a pit) stay open; with `surface` (as in fill) only pixels where the sensor
    measured the floor (points within `band_m` of it) are filled. Colour: the floor's own texture, inpainted. Returns
    (points, rgb uint8, quats w,x,y,z with the disc normal up, report), like fill()."""
    means, rgb = np.asarray(means, np.float64), np.asarray(rgb, np.float64)
    report = {"synthetic": True, "method": METHODS[method], "floor_y": round(float(floor), 3), "reach_m": reach_m,
              "filled_m2": 0.0, "skipped_open_m2": 0.0, "points": 0}
    none = np.zeros((0, 3), np.float32), np.zeros((0, 3), np.uint8), np.zeros((0, 4), np.float32), report
    near = np.abs(means[:, 1] - floor) < band_m
    if near.sum() < 50:
        return none
    xz = means[near][:, [0, 2]]
    margin = 2 * reach_m + 4 * PIXEL_M  # wider than the closing's kernel: at the image edge a closing never opens again
    origin = xz.min(axis=0) - margin
    size = tuple(np.ceil((xz.max(axis=0) + margin - origin) / PIXEL_M).astype(int)[::-1])  # (rows along z, columns along x)
    if size[0] * size[1] > 60_000_000:  # ponytail: a 150 m square at 2 cm; tile it if a scan that big arrives
        return (*none[:3], {**report, "skipped": "floor too large for one texture"})
    column, row = ((xz - origin) / PIXEL_M).astype(np.int64).T
    count, texture = np.zeros(size), np.zeros((*size, 3))
    np.add.at(count, (row, column), 1)
    np.add.at(texture, (row, column), rgb[near])
    seen = count > 0
    texture[seen] /= count[seen][:, None]
    radius = np.full(int(near.sum()), 1.5 * PIXEL_M) if sizes is None else 2 * np.asarray(sizes, np.float64)[near]
    if cov is not None:  # head-on coverage of the floor (see fill)
        radius = footprint(np.asarray(cov)[near], np.array([1.0, 0, 0]), np.array([0, 0, 1.0]))
    observed = seen.copy()  # a Gaussian covers its own footprint, not just its centre's pixel
    for r in np.unique(np.clip(np.round(radius / PIXEL_M), 1, 15).astype(int)):
        centres = np.zeros(size, np.uint8)
        pick = np.clip(np.round(radius / PIXEL_M), 1, 15).astype(int) == r
        centres[row[pick], column[pick]] = 1
        observed |= cv2.dilate(centres, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))) > 0
    k = 2 * int(round(reach_m / PIXEL_M)) + 1
    closed = cv2.morphologyEx(observed.astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))) > 0
    hole = closed & ~observed
    if not hole.any():
        return none
    rows_h, columns_h = np.nonzero(hole)
    centre = np.column_stack([origin[0] + (columns_h + 0.5) * PIXEL_M, np.full(len(rows_h), floor), origin[1] + (rows_h + 0.5) * PIXEL_M])
    is_open = np.zeros(len(centre), bool) if seen_through is None else np.asarray(seen_through(centre), bool)
    if is_open.any():  # an opening is open as a whole: grow it so its rim is not painted over
        opening = np.zeros(size, np.uint8)
        opening[rows_h[is_open], columns_h[is_open]] = 1
        is_open = cv2.dilate(opening, np.ones((7, 7), np.uint8))[rows_h, columns_h] > 0
    painted = cv2.inpaint(texture.clip(0, 255).astype(np.uint8), (~seen).astype(np.uint8), 5, cv2.INPAINT_TELEA)
    sure = np.ones(len(centre), bool)
    if surface is not None:
        s = np.asarray(surface, np.float64)
        on = np.abs(s[:, 1] - floor) < band_m
        sure = measured(s[on, 2] - origin[1], s[on, 0] - origin[0], size)[rows_h, columns_h]
    report["unconfirmed_m2"] = round(float((~is_open & ~sure).sum()) * PIXEL_M**2, 2)
    keep = ~is_open & sure
    # Disc frame: local x = world x, local y = world -z, local z (the normal) = world up.
    quat = quaternion(np.column_stack([[1.0, 0.0, 0.0], [0.0, 0.0, -1.0], [0.0, 1.0, 0.0]]))
    report.update(filled_m2=round(float(keep.sum()) * PIXEL_M**2, 2), skipped_open_m2=round(float(is_open.sum()) * PIXEL_M**2, 2),
                  observed_m2=round(float(observed.sum()) * PIXEL_M**2, 2), points=int(keep.sum()))
    centre[:, 1] -= BEHIND_M  # under the floor's surface (see BEHIND_M)
    return (centre[keep].astype(np.float32), painted[rows_h[keep], columns_h[keep]].astype(np.uint8),
            np.tile(quat, (int(keep.sum()), 1)).astype(np.float32), report)
