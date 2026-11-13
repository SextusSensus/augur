"""World cleaner: a finished spatial job's splat, mesh, point cloud and web GLB, cleaned. CPU only.

Writes new files into <job>/clean/ and never overwrites the fit's own outputs:
  scene-splat-clean.ply / scene-clean.spz
                                   REAL capture, Gaussians removed only: floaters in the air (seen in front
                                   of the mesh surface from several views),
                                   and long streaks across depth edges; plus carve_fog (LiDAR free space,
                                   LiDAR reseed) when the fit did not run it
  scene-detail-clean.ply / .glb    mesh: loose and LiDAR-see-through pieces dropped, spikes flattened,
                                   frayed borders trimmed and smoothed, floor / ceiling / wall vertices
                                   snapped onto their plane (<= SNAP_M), holes up to HOLE_M closed
                                   (interpolated, counted in the report); the GLB keeps GLB_TRIANGLES
  scene-detail-points-clean.ply    denser cloud; every point says where it came from (`source`):
                                   0 = LiDAR measurement, 1 = Gaussian centre on the surface, 2 = mesh sample
  scene-splat-clean-wallfill.ply   SYNTHETIC wall, ceiling and floor-hole fill (from the clean splat), own file
  scene-detail-clean-wallfill.ply  the same SYNTHETIC fill as mesh squares, own file
  clean_report.json                what every pass did, with before / after measurements
Frames: the job's own world (metres, +Y up), unchanged. Held-out PSNR needs a GPU render: not measured here.
  CUDA_VISIBLE_DEVICES= /mnt/models/venv/bin/python -I world_clean.py <job_dir> [--out DIR]
"""
from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import sys
import time
from pathlib import Path

import numpy as np

AIR_M = 0.10  # a Gaussian this far from the mesh can be air; closer ones are the surface itself
MIN_VOTES = 3  # views that must agree before a Gaussian goes
VOTE_STEP = 4  # every 4th fitted view votes (a corridor walk has ~800; neighbours see the same thing)
VOTE_SCALE = 0.125  # mesh depth rendered at 1/8 of the image size for the votes
STREAK_M, STREAK_RATIO = 0.08, 8.0  # a needle: longest axis over 8 cm and 8x its middle axis ...
STREAK_OFF_M = 0.04  # ... whose centre is off the mesh: smeared across a depth edge
SNAP_M = 0.015  # vertices this close to a floor, ceiling or wall plane (and facing like it) go onto it
SNAP_COS = math.cos(math.radians(20))
HOLE_M = 0.25  # holes up to this wide are closed (fill_holes; the fit's GLB closes 0.1 m)
MIN_PIECE_M2 = 0.05  # loose mesh pieces smaller than a sheet of paper go
SEE_THROUGH = 0.5  # a mesh piece under 2 m² goes when this share of it sits in LiDAR-measured free space
GLB_TRIANGLES = 3_000_000  # the fit's GLB has 1.5M (~44 MB); flat surfaces snapped first decimate to less
POINT_SPACING_M = 0.01  # mesh sample spacing for the dense cloud
POINT_VOXEL_M = 0.005  # one point per 5 mm cell, LiDAR first, then Gaussian centres, then mesh samples
UP = np.array([0.0, 1.0, 0.0])
RULES = ("air", "streak", "spot", "inside", "under_floor_kept", "edge_on")  # removed_rule.npy codes 1..6 (5: kept)


# ---- splat ----------------------------------------------------------------------------------------
def surface_votes(means, scene, cameras, ks, size, scale: float = VOTE_SCALE, normals=None):
    """(front, at, behind, none) view counts per world point against the mesh in `scene` (an Open3D
    RaycastingScene). front: the point is nearer than the surface the view sees there, so it floats in
    space the camera saw through. at: on that surface. behind: past it. none: in frame, but the mesh
    has no surface at that pixel (no evidence). The surface depth is the nearest one within one pixel,
    so a point at an object's silhouette is not taken for floating. Tolerance: 5 cm or 3% of the depth.
    With `normals` (N, 3; NaN where unknown) also returns, per point, the best |cos| between a view ray
    and the normal over the views that saw it `at` the surface (1 head-on, 0 edge-on, -1 never seen)."""
    import collision_mesh as cm
    from scipy import ndimage

    means = np.asarray(means, np.float32)
    counts = np.zeros((4, len(means)), np.int16)
    best = None if normals is None else np.full(len(means), -1.0, np.float32)
    height, width = (int(round(s * scale)) for s in size)
    for w2c, k in zip(cameras, ks):
        k = np.array(k, np.float64)
        k[:2] *= scale
        w2c = np.asarray(w2c, np.float64)[:3]
        depth = cm.mesh_depth(scene, k, w2c, height, width)
        near = ndimage.minimum_filter(np.where(np.isfinite(depth), depth, np.inf), 3)
        cam = means @ w2c[:, :3].T.astype(np.float32) + w2c[:, 3].astype(np.float32)
        z = cam[:, 2]
        safe = np.where(z > 0.1, z, 1.0)
        u = np.floor(k[0, 0] * cam[:, 0] / safe + k[0, 2]).astype(np.int64)
        v = np.floor(k[1, 1] * cam[:, 1] / safe + k[1, 2]).astype(np.int64)
        index = np.flatnonzero((z > 0.1) & (u >= 0) & (u < width) & (v >= 0) & (v < height))
        surface, zi = near[v[index], u[index]], z[index]
        hit = np.isfinite(surface)
        tol = np.maximum(0.05, 0.03 * np.where(hit, surface, 0))
        at = hit & (np.abs(zi - surface) <= tol)
        counts[0, index] += hit & (zi < surface - tol)
        counts[1, index] += at
        counts[2, index] += hit & (zi > surface + tol)
        counts[3, index] += ~hit
        if best is not None:
            seen = index[at]
            ray = means[seen] + (w2c[:, :3].T @ w2c[:, 3]).astype(np.float32)  # point - camera centre
            cos = np.abs(np.einsum("ij,ij->i", ray, normals[seen])) / np.maximum(np.linalg.norm(ray, axis=1), 1e-6)
            best[seen] = np.fmax(best[seen], cos)  # NaN normals stay -1
    return counts if best is None else (counts, best)


def splat_rules(off_mesh, counts, scales, opacity, air_m: float = AIR_M, votes: int = MIN_VOTES):
    """Masks of the Gaussians to remove. air: off the mesh, and more views saw through it than saw it at
    or behind a surface. streak: a needle across a depth edge. `scales` (N, 3) in metres, `opacity` in [0, 1].
    No "hidden behind a surface" rule: tried on a1b07998, it judged hiding against the mesh, whose ceiling
    (seen only edge-on) sits off the splat's own ceiling, and it removed 271k real ceiling Gaussians (black
    holes looking up). Hiding has to be judged by the splat's own rendering, which needs a GPU pass."""
    front, at, behind, none = counts.astype(np.int32)
    air = (off_mesh > air_m) & (front >= votes) & (front > at + behind)
    s = np.sort(scales, axis=1)
    streak = ~air & (s[:, 2] > STREAK_M) & (s[:, 2] > STREAK_RATIO * s[:, 1]) & (off_mesh > STREAK_OFF_M) & (opacity > 0.1)
    return {"air": air, "streak": streak}


# ---- mesh -----------------------------------------------------------------------------------------
def edge_uses(t: np.ndarray, n: int):
    """(sorted edge pairs, how many triangles use each, per-triangle-edge index into them)."""
    edges = np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), axis=1)
    pairs, inverse, uses = np.unique(edges[:, 0].astype(np.int64) * n + edges[:, 1], return_inverse=True, return_counts=True)
    return np.stack([pairs // n, pairs % n], 1), uses, inverse.reshape(3, -1).T


def mesh_stats(mesh, lidar=None) -> dict:
    """Triangles, loose pieces, open border length, non-manifold edges and (with `lidar`, the job's
    scene.ply points) agreement at 1 and 5 cm."""
    import collision_mesh as cm

    t, v = np.asarray(mesh.triangles), np.asarray(mesh.vertices)
    pairs, uses, _ = edge_uses(t, len(v))
    border = pairs[uses == 1]
    _, _, areas = map(np.asarray, mesh.cluster_connected_triangles())
    row = {"triangles": int(len(t)), "pieces": int(len(areas)), "pieces_under_0.05_m2": int((areas < 0.05).sum()),
           "area_m2": round(float(areas.sum()), 1), "open_border_m": round(float(np.linalg.norm(v[border[:, 0]] - v[border[:, 1]], axis=1).sum()), 1),
           "non_manifold_edges": int((uses > 2).sum())}
    if lidar is not None:
        row["agreement_with_lidar"] = {f"tol_{tol}": cm.agreement(mesh, lidar, tol) for tol in (0.01, 0.05)}
    return row


def adjacency(t: np.ndarray, n: int):
    """(sparse vertex adjacency, 0/1, and each vertex's neighbour count)."""
    from scipy import sparse

    e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    adj = sparse.csr_matrix((np.ones(2 * len(e), np.float32), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(n, n))
    adj.data[:] = 1
    return adj, np.asarray(adj.sum(axis=1)).ravel()


def ring_mean(t: np.ndarray, v: np.ndarray) -> np.ndarray:
    """Mean of each vertex's 1-ring neighbours (the vertex itself where it has none)."""
    adj, degree = adjacency(t, len(v))
    mean = adj @ v / np.maximum(degree, 1)[:, None]
    return np.where(degree[:, None] > 0, mean, v)


def surface_normals(mesh, rings: int = 2) -> np.ndarray:
    """Vertex normals averaged over `rings` rings and renormalised: the facing of the surface around a
    vertex, not of its own noisy triangles (a 5 mm bump on a 2 cm grid tilts one vertex ~25 deg)."""
    mesh.compute_vertex_normals()
    t = np.asarray(mesh.triangles)
    n = np.asarray(mesh.vertex_normals, np.float64)
    adj, _ = adjacency(t, len(n))
    for _ in range(rings):
        n = n + adj @ n
    return n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]


def flatten_spikes(mesh, factor: float = 3.0, floor_m: float = 0.02) -> int:
    """Vertices standing off their 1-ring mean by more than `factor` x the mesh's median edge length (and
    over floor_m): a TSDF spike. The median, not the vertex's own edges, which a spike stretches. Each
    moves onto its ring mean. Returns how many moved."""
    import open3d as o3d

    t, v = np.asarray(mesh.triangles), np.asarray(mesh.vertices)
    mean = ring_mean(t, v)
    pairs, _, _ = edge_uses(t, len(v))
    edge = float(np.median(np.linalg.norm(v[pairs[:, 0]] - v[pairs[:, 1]], axis=1)))
    spike = np.linalg.norm(v - mean, axis=1) > max(factor * edge, floor_m)
    v = v.copy()
    v[spike] = mean[spike]
    mesh.vertices = o3d.utility.Vector3dVector(v)
    return int(spike.sum())


def trim_border(mesh, passes: int = 3, iterations: int = 3, max_move: float = 0.01) -> dict:
    """Frayed edges: triangles hanging on by one edge (two or three open edges) are removed, `passes`
    times; then open-border vertices are smoothed along their border (each toward the middle of its two
    border neighbours), never more than max_move in total.
    ponytail: a convex one-cell corner also hangs by two open edges and loses ~1 voxel per pass; add an
    apex-angle test if real corners (table tops, door frames) visibly round off."""
    import open3d as o3d

    removed = 0
    for _ in range(passes):
        t = np.asarray(mesh.triangles)
        _, uses, per = edge_uses(t, len(mesh.vertices))
        ear = (uses[per] == 1).sum(axis=1) >= 2
        if not ear.any():
            break
        mesh.remove_triangles_by_mask(ear)
        removed += int(ear.sum())
    mesh.remove_unreferenced_vertices()
    t, v = np.asarray(mesh.triangles), np.asarray(mesh.vertices)
    pairs, uses, _ = edge_uses(t, len(v))
    border = pairs[uses == 1]
    ends = np.bincount(border.ravel(), minlength=len(v))
    simple = border[(ends[border[:, 0]] == 2) & (ends[border[:, 1]] == 2)]  # skip vertices where loops touch
    start, p = v.copy(), v.copy()
    if len(simple):
        total = np.zeros_like(v)
        np.add.at(total, simple[:, 0], v[simple[:, 1]])
        np.add.at(total, simple[:, 1], v[simple[:, 0]])
        moving = np.bincount(simple.ravel(), minlength=len(v)) == 2
        for _ in range(iterations):
            total[:] = 0
            np.add.at(total, simple[:, 0], p[simple[:, 1]])
            np.add.at(total, simple[:, 1], p[simple[:, 0]])
            p[moving] += 0.5 * (total[moving] / 2 - p[moving])
    move = p - start
    length = np.linalg.norm(move, axis=1)
    p = start + move * np.minimum(1, max_move / np.maximum(length, 1e-12))[:, None]
    mesh.vertices = o3d.utility.Vector3dVector(p)
    return {"loose_triangles_removed": removed, "border_vertices_smoothed": int((length > 1e-6).sum()),
            "border_move_m_p99": round(float(np.percentile(np.minimum(length[length > 1e-6], max_move), 99)), 4) if (length > 1e-6).any() else 0.0}


def horizontal_planes(mesh, facing: int, min_m2: float = 5.0) -> list[float]:
    """Heights of the big horizontal surfaces whose triangles face `facing` (+1 up: floors, table tops;
    -1 down: ceilings): 2 cm height bins with at least min_m2 of area, peaks only, area-weighted mean."""
    v, t = np.asarray(mesh.vertices), np.asarray(mesh.triangles)
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    cross = np.cross(b - a, c - a)
    area = np.linalg.norm(cross, axis=1) / 2
    flat = (cross @ UP) * facing > SNAP_COS * 2 * area
    y = ((a + b + c) / 3)[flat] @ UP
    if not len(y):
        return []
    bins = np.floor(y / 0.02).astype(np.int64)
    lo = bins.min()
    weight = np.bincount(bins - lo, area[flat])
    heights = []
    for i in np.flatnonzero(weight >= min_m2):
        if weight[i] < weight[max(i - 2, 0):i + 3].max():
            continue  # not the peak of its +-4 cm
        near = np.abs(y - (i + lo + 0.5) * 0.02) < 0.04
        heights.append(float(np.average(y[near], weights=area[flat][near])))
    return heights


def snap_planes(mesh, floor_y: float, ceiling_y: float | None = None) -> tuple[dict, list, np.ndarray]:
    """Floors, ceilings and walls made flat: vertices within SNAP_M of a plane whose normal faces like the
    plane (within 20 deg) are projected onto it. Walls are wall_fill.wall_segments found in the mesh's own
    vertices, each plane placed on the median of the vertices along it. Moves are at most SNAP_M.
    Returns (report, planes, owner): each plane as {kind, point, normal, u, w, u_range, w_range} (normal
    toward the room for floors and ceilings; a wall's side is set later from the cameras), and per vertex
    the index of the plane it was snapped to (-1: none)."""
    import open3d as o3d
    import wall_fill

    n = surface_normals(mesh)
    v = np.asarray(mesh.vertices).copy()
    moved = np.zeros(len(v))
    owner = np.full(len(v), -1, np.int32)
    planes, counts = [], {"floors": 0, "ceilings": 0, "walls": 0}
    x_axis, z_axis = np.array([1.0, 0, 0]), np.array([0, 0, 1.0])
    for facing, key, kind in ((1, "floors", "floor"), (-1, "ceilings", "ceiling")):
        for h in horizontal_planes(mesh, facing):
            hit = (np.abs(v[:, 1] - h) < SNAP_M) & (n[:, 1] * facing > SNAP_COS) & (owner < 0)
            if hit.sum() < 100:
                continue
            moved[hit] = np.abs(v[hit, 1] - h)
            v[hit, 1] = h
            owner[hit] = len(planes)
            planes.append({"kind": kind, "point": np.array([0.0, h, 0.0]), "normal": facing * UP, "u": x_axis, "w": z_axis,
                           "u_range": (float(v[hit, 0].min()), float(v[hit, 0].max())),
                           "w_range": (float(v[hit, 2].min()), float(v[hit, 2].max()))})
            counts[key] += 1
    top = ceiling_y if ceiling_y is not None else float(np.percentile(v[:, 1], 99.5))
    sample = v[np.random.default_rng(0).choice(len(v), min(len(v), 3_000_000), replace=False)]
    segments, _ = wall_fill.wall_segments(sample, floor_y)
    for a, b in segments:
        length = float(np.linalg.norm(b - a))
        along = np.array([(b - a)[0], 0.0, (b - a)[1]]) / length
        normal = np.cross(along, UP)
        rel = v - np.array([a[0], floor_y, a[1]])
        u, off = rel @ along, rel @ normal
        band = (u > -0.05) & (u < length + 0.05) & (v[:, 1] > floor_y - 0.05) & (v[:, 1] < top + 0.05)
        near = band & (np.abs(off) < 0.06) & (np.abs(n @ normal) > SNAP_COS)
        if near.sum() < 100:
            continue
        off0 = float(np.median(off[near]))
        hit = near & (np.abs(off - off0) < SNAP_M) & (owner < 0)
        moved[hit] = np.abs(off[hit] - off0)
        v[hit] -= np.outer(off[hit] - off0, normal)
        owner[hit] = len(planes)
        planes.append({"kind": "wall", "point": np.array([a[0], floor_y, a[1]]) + off0 * normal, "normal": normal,
                       "u": along, "w": UP, "u_range": (-0.05, length + 0.05), "w_range": (floor_y - 0.05, top + 0.05)})
        counts["walls"] += 1
    mesh.vertices = o3d.utility.Vector3dVector(v)
    snapped = owner >= 0
    report = {**counts, "vertices_snapped": int(snapped.sum()), "share": round(float(snapped.mean()), 3),
              "move_m_p50_p99": np.round(np.percentile(moved[snapped], [50, 99]), 4).tolist() if snapped.any() else None,
              "max_move_m": SNAP_M}
    return report, planes, owner


PLANE_CELL_M = 0.05  # plane maps: which 5 cm cells of a wall / floor / ceiling the mesh shows flat, or bumped
SPOT_M = (0.02, 0.10)  # in front of a flat surface by this much: a spot
INSIDE_M = (0.02, 0.30)  # behind an observed surface by this much: inside the wall, above the ceiling, under the floor


def plane_maps(vertices, planes, owner, camera_centres, cell: float = PLANE_CELL_M) -> list:
    """Per plane: clear cells (the mesh lies flat on the plane there and nothing stands 1.5 to 30 cm in
    front of it within 5 cm: no sign, light, doorframe or neighbouring wall), solid cells (observed
    surface, eroded one cell so openings and edges keep their rim) and whether it is one-sided. A wall's
    normal is turned toward the side most cameras near it were on; with more than 15% of them on the
    other side it is two-sided (walked past on both sides) and no rule uses it."""
    from scipy import ndimage

    maps = []
    for i, plane in enumerate(planes):
        if plane["kind"] == "wall":
            rel = np.asarray(camera_centres) - plane["point"]
            cu = rel @ plane["u"]
            side = rel[(cu > plane["u_range"][0] - 1) & (cu < plane["u_range"][1] + 1)] @ plane["normal"]
            if len(side) and (side < 0).sum() > (side > 0).sum():
                plane["normal"] = -plane["normal"]
                side = -side
            one_sided = bool(len(side)) and float((side < 0).mean()) <= 0.15
        else:
            one_sided = True  # floors are walked on and ceilings are overhead: seen from one side only
        shape = (max(1, int(np.ceil((plane["u_range"][1] - plane["u_range"][0]) / cell))),
                 max(1, int(np.ceil((plane["w_range"][1] - plane["w_range"][0]) / cell))))

        def cells(points, plane=plane):
            rel = np.asarray(points) - plane["point"]
            return (np.floor((rel @ plane["u"] - plane["u_range"][0]) / cell).astype(np.int64),
                    np.floor((rel @ plane["w"] - plane["w_range"][0]) / cell).astype(np.int64))

        def paint(points, grid=None):
            grid = np.zeros(shape, bool) if grid is None else grid
            a, b = cells(points)
            ok = (a >= 0) & (a < shape[0]) & (b >= 0) & (b < shape[1])
            grid[a[ok], b[ok]] = True
            return grid

        flat = paint(vertices[owner == i])
        s = (vertices - plane["point"]) @ plane["normal"]
        bump = ndimage.binary_dilation(paint(vertices[(s > 0.015) & (s < 0.30)]))
        maps.append({"kind": plane["kind"], "clear": flat & ~bump, "solid": ndimage.binary_erosion(flat),
                     "one_sided": one_sided, "cells": cells, "shape": shape})
    return maps


EDGE_ON_COS = 0.34  # a surface Gaussian no training view saw within 70 deg of head-on ...
EDGE_ON_DARK = 0.7  # ... and darker than 70% of the well-seen surface around it: an edge-on blotch
EDGE_ON_CELL_M = 0.25  # the well-seen surface's brightness, per 25 cm cell of the plane


def plane_normals(means, planes, maps, band: float = 0.05) -> np.ndarray:
    """Per Gaussian, the normal of the one-sided plane it lies on (within `band`), NaN elsewhere."""
    normals = np.full((len(means), 3), np.nan, np.float32)
    for plane, m in zip(planes, maps):
        if not m["one_sided"]:
            continue
        s = (means - plane["point"]) @ plane["normal"]
        index = np.flatnonzero(np.abs(s) < band)
        a, b = m["cells"](means[index])
        ok = (a >= 0) & (a < m["shape"][0]) & (b >= 0) & (b < m["shape"][1])
        normals[index[ok]] = plane["normal"]
    return normals


def edge_on_rule(means, luminance, best_cos, planes, maps, band: float = 0.05):
    """Gaussians on a flat surface that every training view saw edge-on (best |cos| under EDGE_ON_COS)
    and that are darker than EDGE_ON_DARK x the median brightness of the well-seen Gaussians (|cos| >= 0.5)
    in their 25 cm cell (or the 3 x 3 cells round it): what shows as dark blotches when the surface is
    looked at head-on (a ceiling the phone only saw at a grazing angle). Returns the mask."""
    from scipy import ndimage

    out = np.zeros(len(means), bool)
    for plane, m in zip(planes, maps):
        if not m["one_sided"]:
            continue
        s = (means - plane["point"]) @ plane["normal"]
        index = np.flatnonzero(np.abs(s) < band)
        rel = means[index] - plane["point"]
        a = np.floor((rel @ plane["u"] - plane["u_range"][0]) / EDGE_ON_CELL_M).astype(np.int64)
        b = np.floor((rel @ plane["w"] - plane["w_range"][0]) / EDGE_ON_CELL_M).astype(np.int64)
        shape = (int(np.ceil((plane["u_range"][1] - plane["u_range"][0]) / EDGE_ON_CELL_M)) + 1,
                 int(np.ceil((plane["w_range"][1] - plane["w_range"][0]) / EDGE_ON_CELL_M)) + 1)
        ok = (a >= 0) & (a < shape[0]) & (b >= 0) & (b < shape[1])
        index, a, b = index[ok], a[ok], b[ok]
        good = best_cos[index] >= 0.5
        if not good.any():
            continue
        total, count = np.zeros(shape), np.zeros(shape)
        np.add.at(total, (a[good], b[good]), luminance[index[good]])  # ponytail: mean, not median; per-cell median if bright lights skew it
        np.add.at(count, (a[good], b[good]), 1)
        total, count = ndimage.uniform_filter(total, 3) * 9, ndimage.uniform_filter(count, 3) * 9
        level = np.where(count > 4, total / np.maximum(count, 1), np.nan)
        ref = level[a, b]
        out[index[(best_cos[index] < EDGE_ON_COS) & np.isfinite(ref) & (luminance[index] < EDGE_ON_DARK * ref)]] = True
    return out


def plane_rules(means, off_mesh, planes, maps, floor_reflections: bool = True):
    """Masks of the Gaussians to remove against the flat surfaces: `spot` sits SPOT_M in front of a clear
    cell; `inside` sits INSIDE_M behind a solid cell (inside a wall, above a ceiling). Gaussians within 2 cm
    of the mesh are never touched. Under a floor: with floor_reflections they stay (a glossy floor's
    reflection is drawn by Gaussians below it), else they go; counted either way. Returns (masks, under_floor)."""
    spot = np.zeros(len(means), bool)
    inside = np.zeros(len(means), bool)
    under = np.zeros(len(means), bool)
    free = off_mesh > 0.02
    for plane, m in zip(planes, maps):
        if not m["one_sided"]:
            continue
        s = (means - plane["point"]) @ plane["normal"]
        index = np.flatnonzero(free & (s > -INSIDE_M[1]) & (s < SPOT_M[1]))
        a, b = m["cells"](means[index])
        ok = (a >= 0) & (a < m["shape"][0]) & (b >= 0) & (b < m["shape"][1])
        index, a, b, si = index[ok], a[ok], b[ok], s[index][ok]
        spot[index[(si > SPOT_M[0]) & m["clear"][a, b]]] = True
        behind = index[(si < -INSIDE_M[0]) & m["solid"][a, b]]
        if plane["kind"] == "floor":
            under[behind] = True
            if floor_reflections:
                continue
        inside[behind] = True
    return {"spot": spot, "inside": inside & ~spot}, under


ISLAND_M2 = 1.0  # a mesh piece under this ...
ISLAND_GAP_M = 0.15  # ... this far from every big surface (5 m2 or more) ...
ISLAND_LIFT_M = 0.08  # ... and this far above the floor floats: a splat floater the depth fusion meshed


def drop_islands(mesh, floor_y: float, big_m2: float = 5.0) -> dict:
    """Remove the mesh pieces under ISLAND_M2 that float: no vertex within ISLAND_GAP_M of a big piece
    (5 m2 or more: floor, walls, ceiling) and none lower than ISLAND_LIFT_M above the floor. A sign or a
    light touches its wall or ceiling; a box stands on the floor. Returns counts."""
    from scipy.spatial import cKDTree

    labels, _, areas = map(np.asarray, mesh.cluster_connected_triangles())
    t, v = np.asarray(mesh.triangles), np.asarray(mesh.vertices)
    big = areas >= big_m2
    small = np.flatnonzero(~big & (areas < ISLAND_M2))
    if not big.any() or not len(small):
        return {"islands": 0, "island_m2": 0.0}
    anchor = np.unique(t[big[labels]])
    anchor = anchor[np.random.default_rng(0).choice(len(anchor), min(len(anchor), 3_000_000), replace=False)]
    tree = cKDTree(v[anchor])
    tris = np.flatnonzero(np.isin(labels, small))
    corner = t[tris].ravel()
    owner = np.repeat(labels[tris], 3)
    gap = tree.query(v[corner], distance_upper_bound=ISLAND_GAP_M)[0]
    touching = np.zeros(len(areas), bool)
    np.logical_or.at(touching, owner, np.isfinite(gap))
    lowest = np.full(len(areas), np.inf)
    np.minimum.at(lowest, owner, v[corner, 1])
    island = np.zeros(len(areas), bool)
    island[small] = ~touching[small] & (lowest[small] > floor_y + ISLAND_LIFT_M)
    mesh.remove_triangles_by_mask(island[labels])
    mesh.remove_unreferenced_vertices()
    return {"islands": int(island.sum()), "island_m2": round(float(areas[island].sum()), 2),
            "rule": {"under_m2": ISLAND_M2, "gap_m": ISLAND_GAP_M, "lift_m": ISLAND_LIFT_M, "big_m2": big_m2}}


def drop_pieces(mesh, see_through=None, min_m2: float = MIN_PIECE_M2, share: float = SEE_THROUGH, per_piece: int = 50) -> dict:
    """Loose pieces under min_m2, and pieces under 2 m² that the LiDAR saw through (`see_through(points)`
    -> bool per point, on up to `per_piece` vertices per piece, more than `share` of them): splat floaters
    that the depth fusion turned into surface."""
    labels, _, areas = map(np.asarray, mesh.cluster_connected_triangles())
    small = areas < min_m2
    through = np.zeros(len(areas), bool)
    if see_through is not None:
        t = np.asarray(mesh.triangles)
        v = np.asarray(mesh.vertices)
        rng = np.random.default_rng(0)
        check = np.flatnonzero(~small & (areas < 2.0))
        order = np.argsort(labels, kind="stable")
        starts = np.searchsorted(labels[order], check)
        ends = np.searchsorted(labels[order], check, side="right")
        picks, owner = [], []
        for piece, s, e in zip(check, starts, ends):
            tris = order[s:e]
            take = tris if len(tris) <= per_piece else rng.choice(tris, per_piece, replace=False)
            picks.append(v[t[take, 0]])
            owner.append(np.full(len(take), piece))
        if picks:
            hits = np.asarray(see_through(np.concatenate(picks)), bool)
            owner = np.concatenate(owner)
            frac = np.bincount(owner, hits, len(areas)) / np.maximum(np.bincount(owner, minlength=len(areas)), 1)
            through = frac > share
    gone = small | through
    mesh.remove_triangles_by_mask(gone[labels])
    mesh.remove_unreferenced_vertices()
    return {"small_pieces": int(small.sum()), "see_through_pieces": int(through.sum()),
            "see_through_m2": round(float(areas[through].sum()), 2)}


# ---- points and walls -----------------------------------------------------------------------------
def dense_points(sources, voxel: float = POINT_VOXEL_M):
    """One point per `voxel` cell from [(points, rgb uint8, source id), ...], earlier sources first:
    a measurement is never replaced by a derived point. Returns (points, rgb, source)."""
    p = np.concatenate([np.asarray(s[0], np.float32) for s in sources])
    c = np.concatenate([np.asarray(s[1], np.uint8) for s in sources])
    src = np.concatenate([np.full(len(s[0]), s[2], np.uint8) for s in sources])
    cells = np.floor(p / voxel).astype(np.int64) + 2**20
    key = (cells[:, 0] << 42) | (cells[:, 1] << 21) | cells[:, 2]
    _, first = np.unique(key, return_index=True)  # first occurrence = earliest source
    return p[first], c[first], src[first]


CEILING_REACH_M = 1.5  # the overlay reaches this far from ceiling the mesh has
CEILING_OFFSET_M = 0.02  # and sits this far below the ceiling, so it covers the edge-on Gaussians from below
CEILING_COLOUR_M = 0.10  # its colour: per 10 cm cell, the opacity-weighted mean of every Gaussian on the ceiling


def ceiling_overlay(means, rgb, opacity, sizes, best_cos, ceilings, ceiling_vertices, floor_points, seen_through=None, surface=None,
                    pixel: float = 0.02, band_m: float = 0.15) -> tuple:
    """SYNTHETIC ceiling where the capture did not see it well: points on the ceiling planes over the
    captured floor (closed by 30 cm, so furniture and floor holes count as room), each cell on the ceiling
    plane whose mesh is nearest in plan (two ceilings at different heights), within CEILING_REACH_M of it,
    and not within the footprint (2 x size) of a Gaussian a training view saw within 60 deg of head-on
    (best_cos >= 0.5): there the real capture shows. Cells the LiDAR saw up through (`seen_through`: a
    skylight, an open plenum) stay open. The points sit CEILING_OFFSET_M below the plane, facing down; their
    colour is the opacity-weighted mean colour of all Gaussians within `band_m` of the plane per
    CEILING_COLOUR_M cell, holes inpainted (OpenCV Telea: classical, not generative) and smoothed. A phone
    held forward sees a ceiling only edge-on, so this replaces most ceilings, labelled as synthetic.
    means / rgb (0-255) / opacity / sizes / best_cos: the clean splat's Gaussians. ceiling_vertices: per
    ceiling plane, its snapped mesh vertices. Returns (points, rgb uint8, quats w,x,y,z, report)."""
    import cv2
    from scipy import ndimage
    from scipy.spatial import cKDTree

    import wall_fill

    empty = (np.zeros((0, 3), np.float32), np.zeros((0, 3), np.uint8), np.zeros((0, 4), np.float32))
    report = {"planes": [], "filled_m2": 0.0, "open_m2": 0.0, "reliable_m2": 0.0, "room_m2": 0.0, "points": 0}
    floor_points = np.asarray(floor_points, np.float64)
    if not ceilings or not len(floor_points):
        return (*empty, report)
    x0, z0 = floor_points[:, 0].min() - 0.5, floor_points[:, 2].min() - 0.5
    shape = (int(np.ceil((floor_points[:, 0].max() + 0.5 - x0) / pixel)), int(np.ceil((floor_points[:, 2].max() + 0.5 - z0) / pixel)))
    if shape[0] * shape[1] > 60_000_000:
        return (*empty, {**report, "skipped": "room too large for a 2 cm grid"})
    cell = lambda p: (np.clip(((p[:, 0] - x0) / pixel).astype(np.int64), 0, shape[0] - 1), np.clip(((p[:, 2] - z0) / pixel).astype(np.int64), 0, shape[1] - 1))
    room = np.zeros(shape, bool)
    room[cell(floor_points)] = True
    room = ndimage.binary_closing(room, np.ones((15, 15), bool))
    # which ceiling each cell is under: the one whose mesh is nearest in plan
    distance = np.full((len(ceilings), *shape), np.inf, np.float32)
    for i, vertices in enumerate(ceiling_vertices):
        if len(vertices):
            seen = np.zeros(shape, bool)
            seen[cell(np.asarray(vertices))] = True
            distance[i] = ndimage.distance_transform_edt(~seen) * pixel
    owner = distance.argmin(axis=0)
    near = distance.min(axis=0) <= CEILING_REACH_M
    rgb = np.asarray(rgb, np.float64)
    points, colours, quats = [], [], []
    for i, plane in enumerate(ceilings):
        h = float(plane["point"][1])
        on = np.abs(means[:, 1] - h) < band_m
        mine = room & near & (owner == i)
        if not on.any() or not mine.any():
            continue
        # where the real capture is good: footprints of the well-seen Gaussians on this ceiling
        good = on & (best_cos >= 0.5)
        reliable = np.zeros(shape, bool)
        if good.any():
            cells = np.argwhere(mine)
            centres = np.column_stack([x0 + (cells[:, 0] + 0.5) * pixel, z0 + (cells[:, 1] + 0.5) * pixel])
            gap, nearest = cKDTree(means[good][:, [0, 2]]).query(centres, k=4)
            radius = 2 * np.asarray(sizes, np.float64)[good]
            reliable[cells[:, 0], cells[:, 1]] = (gap <= radius[np.minimum(nearest, len(radius) - 1)]).any(axis=1)
        hole = mine & ~reliable
        # colour: opacity-weighted mean per 10 cm cell of everything on this ceiling, inpainted, smoothed
        k = int(round(CEILING_COLOUR_M / pixel))
        coarse = (int(np.ceil(shape[0] / k)), int(np.ceil(shape[1] / k)))
        a, b = cell(means[on])
        a, b = a // k, b // k
        weight = np.asarray(opacity, np.float64)[on]
        total, count = np.zeros((*coarse, 3)), np.zeros(coarse)
        np.add.at(total, (a, b), rgb[on] * weight[:, None])
        np.add.at(count, (a, b), weight)
        known = count > 0.05
        texture = np.where(known[..., None], total / np.maximum(count, 1e-9)[..., None], 0).clip(0, 255).astype(np.uint8)
        texture = cv2.inpaint(texture, (~known).astype(np.uint8), 3, cv2.INPAINT_TELEA)
        texture = cv2.GaussianBlur(texture, (5, 5), 1.0)
        fine = cv2.resize(texture, (shape[1], shape[0]), interpolation=cv2.INTER_LINEAR)  # cv2 sizes are (width, height)
        rows, cols = np.nonzero(hole)
        p = np.column_stack([x0 + (rows + 0.5) * pixel, np.full(len(rows), h - CEILING_OFFSET_M), z0 + (cols + 0.5) * pixel])
        is_open = np.zeros(len(p), bool) if seen_through is None or not len(p) else np.asarray(seen_through(p), bool)
        sure = np.ones(len(p), bool)
        if surface is not None and len(p):  # fill only where the LiDAR measured this ceiling
            on = np.abs(surface[:, 1] - h) < band_m
            sure = wall_fill.measured(surface[on, 0] - x0, surface[on, 2] - z0, shape)[rows, cols]
        keep = ~is_open & sure
        points.append(p[keep])
        colours.append(fine[rows[keep], cols[keep]])
        frame = np.column_stack([np.array([1.0, 0, 0]), np.array([0, 0, 1.0]), -UP])  # x along +X, y along +Z, z (the normal) down
        quats.append(np.tile(wall_fill.quaternion(frame), (int(keep.sum()), 1)))
        area = lambda m: round(float(m) * pixel**2, 2)
        report["planes"].append({"height_m": round(h, 3), "room_m2": area(mine.sum()), "reliable_m2": area((mine & reliable).sum()),
                                 "filled_m2": area(keep.sum()), "open_m2": area(is_open.sum()),
                                 "unconfirmed_m2": area((~is_open & ~sure).sum())})
    for key in ("filled_m2", "open_m2", "unconfirmed_m2", "reliable_m2", "room_m2"):
        report[key] = round(sum(row[key] for row in report["planes"]), 2)
    if not points:
        return (*empty, report)
    points, colours, quats = np.concatenate(points), np.concatenate(colours), np.concatenate(quats)
    report["points"] = int(len(points))
    report["method"] = "ceiling planes over the captured floor, where no Gaussian was seen within 60 deg of head-on; OpenCV Telea inpainting (classical, not generative)"
    return points.astype(np.float32), colours.astype(np.uint8), quats.astype(np.float32), report


WEB_POINTS = 4_000_000  # the dashboard's Points view: ~60 MB PLY (the fit's scene.ply shows 1.5M)


def web_points(points, rgb, source, cap: int = WEB_POINTS) -> tuple:
    """A browser-sized copy of the dense cloud: the voxel grows by 25% until at most `cap` points remain,
    measurements still first. Returns (points, rgb, source, voxel_m)."""
    voxel = POINT_VOXEL_M
    while len(points) > cap:
        voxel *= 1.25
        points, rgb, source = dense_points([(points[source == i], rgb[source == i], i) for i in (0, 1, 2)], voxel)
    return points, rgb, source, voxel


def wall_squares(points, rgb, quats, side: float):
    """SYNTHETIC wall fill points (centres, wall_fill disc frames w,x,y,z) as `side`-metre coloured squares."""
    import open3d as o3d
    from scipy.spatial.transform import Rotation

    w, x, y, z = np.asarray(quats, np.float64).T
    r = Rotation.from_quat(np.column_stack([x, y, z, w])).as_matrix()
    ex, ey = r[:, :, 0] * side / 2, r[:, :, 1] * side / 2
    p = np.asarray(points, np.float64)
    corners = np.stack([p - ex - ey, p + ex - ey, p + ex + ey, p - ex + ey], 1).reshape(-1, 3)
    base = np.arange(len(p))[:, None] * 4
    tris = np.concatenate([base + [0, 1, 2], base + [0, 2, 3]])
    mesh = o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(corners), o3d.utility.Vector3iVector(tris.astype(np.int32)))
    mesh.vertex_colors = o3d.utility.Vector3dVector(np.repeat(np.asarray(rgb, np.float64) / 255, 4, axis=0))
    return mesh


def write_points(path: Path, points, rgb, source) -> None:
    from plyfile import PlyData, PlyElement

    rows = np.empty(len(points), [("x", "f4"), ("y", "f4"), ("z", "f4"), ("red", "u1"), ("green", "u1"), ("blue", "u1"), ("source", "u1")])
    for i, a in enumerate("xyz"):
        rows[a] = points[:, i]
    for i, a in enumerate(("red", "green", "blue")):
        rows[a] = rgb[:, i]
    rows["source"] = source
    PlyData([PlyElement.describe(rows, "vertex")], text=False).write(path)


# ---- the run --------------------------------------------------------------------------------------
def clean(job: Path, out: Path, floor_reflections: bool = True, inside_walls: bool = False, edge_on: bool = False,
          photo_walls: str = "add") -> dict:
    import open3d as o3d
    from plyfile import PlyData, PlyElement

    import collision_mesh as cm
    os.environ.setdefault("GCS_BUCKET", "local")  # what the server gives a worker: local storage, this job
    os.environ.setdefault("JOB_ID", job.name)
    import worker

    started, timings = time.monotonic(), {}

    def lap(name):
        timings[name] = round(time.monotonic() - started - sum(timings.values()), 1)
        print(f"[clean] {name} done, {timings[name]} s", flush=True)

    out.mkdir(parents=True, exist_ok=True)
    state = lambda **fields: (out / "clean_status.json").write_text(json.dumps({"schema": "augur.world-clean-status.v1", **fields}))
    state(state="cleaning", started_at=time.strftime("%Y-%m-%dT%H:%M:%S%z"))  # the dashboard's "cleaning…" badge
    request = json.loads((job / "request.json").read_text())
    recon = json.loads((job / "reconstruction.json").read_text())
    held = set(request.get("holdout_views") or [])
    # The fit records which request views it fitted (LiDAR, DA3 and SfM jobs alike); older jobs: every view not held out.
    train = recon.get("fitted_views") or [i for i in range(len(request.get("depth_urls") or request["image_urls"])) if i not in held]
    cameras = np.asarray(recon["extrinsic"], np.float64)
    ks = np.asarray(recon["intrinsic"], np.float64)
    if len(train) != len(cameras):
        raise ValueError(f"{len(cameras)} fitted cameras for {len(train)} training views")
    centres = np.einsum("nji,nj->ni", cameras[:, :3, :3], -cameras[:, :3, 3])  # -R^T t per camera
    size = (round(2 * ks[0][1][2]), round(2 * ks[0][0][2]))  # (height, width) of the fitted images
    seed = PlyData.read(job / "scene.ply")["vertex"].data
    lidar = np.column_stack([seed[a] for a in "xyz"]).astype(np.float64)
    lidar_rgb = np.column_stack([seed[c] for c in ("red", "green", "blue")]).astype(np.uint8)
    if not (job / "scene-detail.ply").is_file():
        raise FileNotFoundError("this job has no detail mesh (scene-detail.ply); the cleaner needs it. Refit with detail_mesh on.")
    report = {"schema": "augur.world-clean.v1", "job": job.name, "frame": "job world, metres, +Y up (unchanged)",
              "real_capture": ["scene-splat-clean.ply", "scene-clean.spz", "scene-detail-clean.ply", "scene-detail-clean.glb",
                               "scene-detail-points-clean.ply", "scene-points-clean-web.ply"],
              "synthetic": ["scene-splat-clean-wallfill.ply (walls and ceilings)", "scene-clean-fill.spz (the same, for the viewer)",
                            "scene-detail-clean-wallfill.ply"],
              "work_files": ["_carved.ply (LiDAR-carved input, when the fit did not carve)", "removed_rule.npy"],
              "quality_check": "clean_check.py: held-out PSNR before / after on the CPU (not run here)",
              # Point source 0 is the job's scene.ply: measured LiDAR only when the capture had depth frames.
              "point_source_0": "lidar (measured)" if request.get("depth_urls") else f"{recon.get('depth_source') or request.get('depth_source') or 'estimated depth'} (estimated, not measured)"}

    (out / "lidar").mkdir(exist_ok=True)
    depths = worker.read_lidar(request, out / "lidar", len(request.get("depth_urls") or [])) if request.get("depth_urls") else []
    shutil.rmtree(out / "lidar")  # copies of the job's own depth frames, decoded above
    dk = request.get("depth_intrinsics") or []
    lidar_views = [i for i, j in enumerate(train) if j < len(depths) and depths[j] is not None and j < len(dk) and dk[j] is not None]
    seen = ([depths[train[i]] for i in lidar_views], [cameras[i] for i in lidar_views], [dk[train[i]] for i in lidar_views])
    valid = [d > 0 for d in seen[0]]
    # Mesh pieces and ceiling holes: every VOTE_STEP-th LiDAR view (neighbouring frames see the same; 791 views
    # took 15 min single-threaded on a1b07998), still 2 views that saw through.
    sub = [part[::VOTE_STEP] for part in seen]
    see_through = (lambda p: worker.free_space_votes(p, *sub, valid[::VOTE_STEP])[0] >= 2) if lidar_views else None
    lap("load")

    # 1. LiDAR free-space carve, when the fit did not run it
    source = job / "scene-splat.ply"
    carved_path = out / "_carved.ply"
    if (recon.get("fog_carve") or {}).get("removed") is None and lidar_views and carved_path.is_file()             and carved_path.stat().st_mtime > source.stat().st_mtime:  # an earlier run's carve of this same splat
        saved = out / "_carved.json"
        report["carve_fog"] = json.loads(saved.read_text()) if saved.is_file() else "reused _carved.ply from an earlier run"
        source = carved_path
    elif (recon.get("fog_carve") or {}).get("removed") is None and lidar_views:
        fog = worker.fog_options({})
        carved = worker.carve_fog(source, out / "_carved.ply", *seen, fog["tol"], fog["min_views"], floor=fog["floor_m"],
                                  cap=fog["cap_m"], surface=lidar, colors=lidar_rgb, voxel=recon.get("seed_voxel_m"),
                                  off_m=fog["off_surface_m"], reseed=fog["reseed"])
        carved.pop("per_view_seen_through", None)
        (out / "_carved.json").write_text(json.dumps(carved, indent=2))
        report["carve_fog"], source = carved, carved_path
        lap("carve_fog")
    else:
        report["carve_fog"] = "already run by the fit" if lidar_views else "no LiDAR: skipped"

    # 2. mesh: pieces, spikes, frayed borders, planes (their maps feed the splat rules), holes
    mesh = o3d.io.read_triangle_mesh(str(job / "scene-detail.ply"))
    before = mesh_stats(mesh, lidar)
    floor = cm.floor_plane(mesh)
    floor_y = floor["height_m"] if floor else float(np.percentile(np.asarray(mesh.vertices)[:, 1], 2))
    steps = {"pieces": drop_pieces(mesh, see_through)}
    steps["islands"] = drop_islands(mesh, floor_y)
    steps["spikes_flattened"] = flatten_spikes(mesh)
    steps["border"] = trim_border(mesh, passes=1)  # 3 passes cost 2% of the LiDAR coverage on a1b07998
    steps["planes"], planes, owner = snap_planes(mesh, floor_y)
    maps = plane_maps(np.asarray(mesh.vertices), planes, owner, centres)
    floors = [i for i, plane in enumerate(planes) if plane["kind"] == "floor"]
    mesh_vertices_at_floor = np.asarray(mesh.vertices)[np.isin(owner, floors)] if floors else np.zeros((0, 3))
    ceiling_ids = [i for i, (plane, m) in enumerate(zip(planes, maps)) if plane["kind"] == "ceiling" and m["one_sided"]]
    ceiling_vertices = [np.asarray(mesh.vertices)[owner == i] for i in ceiling_ids]
    steps["planes"]["one_sided"] = {kind: sum(1 for m in maps if m["kind"] == kind and m["one_sided"]) for kind in ("floor", "ceiling", "wall")}
    tris = len(mesh.triangles)
    mesh = cm.fill_holes(mesh, HOLE_M, max_edges=400)
    steps["holes"] = {"max_width_m": HOLE_M, "triangles_added": len(mesh.triangles) - tris,
                      "note": "interpolated surface (a fan over the hole), not measured"}
    mesh.remove_degenerate_triangles()
    mesh.remove_unreferenced_vertices()
    mesh.compute_vertex_normals()
    o3d.io.write_triangle_mesh(str(out / "scene-detail-clean.ply"), mesh, write_ascii=False)
    report["mesh"] = {"before": before, "steps": steps, "after": mesh_stats(mesh, lidar), "floor_y": floor_y}
    lap("mesh")

    # 3. splat: air and streaks (against the clean mesh), then spots on and inside the flat surfaces
    vertices = PlyData.read(source)["vertex"].data
    means = np.column_stack([vertices[a] for a in "xyz"]).astype(np.float32)
    opacity = 1 / (1 + np.exp(-vertices["opacity"].astype(np.float64)))
    scales = np.exp(np.column_stack([vertices[f"scale_{i}"] for i in range(3)]).astype(np.float64))
    scene = o3d.t.geometry.RaycastingScene()
    scene.add_triangles(o3d.t.geometry.TriangleMesh.from_legacy(mesh))
    off_mesh = scene.compute_distance(o3d.core.Tensor(means)).numpy()
    lap("distance_to_mesh")
    counts, best_cos = surface_votes(means, scene, cameras[::VOTE_STEP], ks[::VOTE_STEP], size, normals=plane_normals(means, planes, maps))
    lap("surface_votes")
    rules = splat_rules(off_mesh, counts, scales, opacity)
    surface_rules, under = plane_rules(means, off_mesh.astype(np.float64), planes, maps, floor_reflections)
    taken = rules["air"] | rules["streak"]
    rules.update({k: m & ~taken for k, m in surface_rules.items()})
    if not inside_walls:  # off by default: on a1b07998 it took 253k Gaussians and cost 1.0 dB held-out PSNR (2026-11-10)
        rules["inside"] = np.zeros_like(rules["inside"])
    rgb = np.clip(np.column_stack([vertices[f"f_dc_{i}"] for i in range(3)]) * worker.SH_C0 + 0.5, 0, 1)
    # Off by default: the Gaussians it takes sit on the surface (p50 2.5 cm from the LiDAR), so it removes no fog,
    # and it cost 0.16-0.19 dB held-out PSNR on a1b07998, 1e955746 and a75bd90b (2026-11-11).
    blotch = edge_on_rule(means, rgb @ np.array([0.299, 0.587, 0.114]), best_cos, planes, maps) if edge_on else np.zeros(len(means), bool)
    rules["edge_on"] = blotch & ~np.logical_or.reduce(list(rules.values()))
    del rgb
    gone = np.logical_or.reduce(list(rules.values()))
    opaque = opacity > 0.5
    PlyData([PlyElement.describe(vertices[~gone], "vertex")], text=False).write(out / "scene-splat-clean.ply")
    # Which rule took each input Gaussian (0 kept), for scoring the rules one by one (clean_check.py --rules).
    code = np.zeros(len(gone), np.uint8)
    for i, name in enumerate(RULES, 1):
        code[rules[name] if name in rules else (under & ~gone)] = i
    np.save(out / "removed_rule.npy", code)
    report["splat"] = {
        "input": source.name, "gaussians_in": int(len(gone)), "gaussians_out": int((~gone).sum()),
        "removed_rule_file": "removed_rule.npy: per input Gaussian, 0 kept, else 1 + its index in RULES " + str(RULES),
        **{f"removed_{k}": int(m.sum()) for k, m in rules.items()},
        "inside_walls_rule": "on" if inside_walls else "off (default): it removed real wall surface on a1b07998",
        "edge_on_rule": "on" if edge_on else "off (default): it removed on-surface Gaussians only and cost 0.16-0.19 dB held-out",
        "under_floor": {"gaussians": int(under.sum()), "kept": floor_reflections,
                        "why": "a glossy floor's reflection is drawn by Gaussians below it" if floor_reflections else "removed: no geometry under a floor"},
        "removed_opacity_weighted_share": round(float(opacity[gone].sum() / opacity.sum()), 4),
        "voting_views": int(len(cameras[::VOTE_STEP])),
        "surface_gaussians_seen_head_on": {"within_60deg": int((best_cos >= 0.5).sum()), "only_edge_on_70deg": int(((best_cos >= 0) & (best_cos < EDGE_ON_COS)).sum())},
        # what the eye sees as fog and marks: opaque Gaussians off every surface
        "opaque_off_mesh_10cm": {"before": int((opaque & (off_mesh > AIR_M)).sum()), "after": int((opaque & (off_mesh > AIR_M) & ~gone).sum())},
        "opaque_off_mesh_2_10cm": {"before": int((opaque & (off_mesh > 0.02) & (off_mesh <= AIR_M)).sum()),
                                   "after": int((opaque & (off_mesh > 0.02) & (off_mesh <= AIR_M) & ~gone).sum())},
        "on_surface_removed": int((gone & (off_mesh < 0.02)).sum()),  # only edge-on removes on the surface; the rest never do
        "rules": {"air_m": AIR_M, "min_votes": MIN_VOTES, "vote_step": VOTE_STEP, "streak": [STREAK_M, STREAK_RATIO, STREAK_OFF_M],
                  "spot_m": SPOT_M, "inside_m": INSIDE_M, "plane_cell_m": PLANE_CELL_M,
                  "edge_on": {"cos": EDGE_ON_COS, "dark": EDGE_ON_DARK, "cell_m": EDGE_ON_CELL_M}}}
    import compact  # the dashboard draws .spz (SH kept): the clean splat in the same format as the fit's scene.spz
    antialiased = (recon.get("gaussian_refinement") or {}).get("rasterize_mode") == "antialiased"
    report["spz"] = compact.write_spz(out / "scene-splat-clean.ply", out / "scene-clean.spz", antialiased=antialiased)
    # 3b. photo surfaces: wall, floor and ceiling shape from the LiDAR, colour from the photos (wall_fill.photo_walls).
    # "add" is the default (the user, 2026-11-12: "Add, keep fit detail", then "Back to add" after gaps was tried as the
    # default): the fit is kept whole and every measured cell gets a disc in the surface. "gaps" is that with fewer
    # discs: none where a flat Gaussian of the fit already covers the cell, and the discs sit BEHIND_M behind the
    # surface. On 01c71bab held-out: fit only 22.248, gaps 21.452 (1.57M discs), add 21.353 (3.53M), hybrid 20.857,
    # replace 20.360. "add" puts a disc on every measured cell. "replace" also drops the fit's Gaussians next to a disc: flatter from off-path views,
    # 1.4 dB lower on held-out (01c71bab, walls). scene-splat-clean.ply stays the fit minus removals.
    if photo_walls != "off" and lidar_views:
        import cv2

        import wall_fill

        def photo(view):  # the training photo of fitted view `view`, RGB 0-1 at the fit's size
            image = cv2.imread(str(Path("/data") / request["image_urls"][train[view]].split("://", 1)[1]))  # gs://local/... is /data/local/...
            return cv2.cvtColor(cv2.resize(image, (size[1], size[0]), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB).astype(np.float32) / 255

        get = lambda items, j: items[j] if j < len(items) else None
        firm = (~gone) & (opacity > 0.3)
        # The walls' foot as wall_fill.fill takes it (2nd percentile of the Gaussians), not the mesh floor plane: 12 cm
        # higher on 01c71bab, which lost 12 wall planes of 89 and the walls' lowest strip.
        wp, wc, wq, band, walls = wall_fill.photo_walls(means, firm, lidar, float(np.percentile(means[firm][:, 1], 2)), cameras, ks,
                                                        [get(depths, j) for j in train], [get(dk, j) for j in train], photo, size,
                                                        levels=[float(p["point"][1]) for p in planes if p["kind"] in ("floor", "ceiling")],
                                                        cov=wall_fill.covariances(scales, np.column_stack([vertices[f"rot_{i}"] for i in range(4)]))
                                                        if photo_walls in ("hybrid", "gaps") else None,
                                                        behind_m=wall_fill.BEHIND_M if photo_walls == "gaps" else 0.0)
        walls["mode"] = photo_walls
        if len(wp):
            rows = worker.seed_rows(wp, wc, vertices.dtype, math.log(wall_fill.PHOTO_CELL_M * 0.6))
            for i in range(4):
                rows[f"rot_{i}"] = wq[:, i]
            rows["scale_2"] = math.log(0.002)
            rows["opacity"] = math.log(19)  # 0.95
            swap = photo_walls in ("replace", "hybrid")  # hybrid: band holds only the fit's broken Gaussians
            keep = ~gone & ~band if swap else ~gone
            walls["replaced_gaussians"] = int((~gone & band).sum()) if swap else 0
            PlyData([PlyElement.describe(np.concatenate([vertices[keep], rows.astype(vertices.dtype)]), "vertex")],
                    text=False).write(out / "scene-splat-clean-walls.ply")
            walls["file"] = "scene-splat-clean-walls.ply"
            report["spz"] = {**compact.write_spz(out / "scene-splat-clean-walls.ply", out / "scene-clean.spz", antialiased=antialiased),
                             "source": "scene-splat-clean-walls.ply (photo walls)"}
            del rows
        report["photo_walls"] = walls
    lap("splat")

    # 4. dense point cloud: LiDAR, then the clean splat's opaque Gaussians on the surface, then mesh samples
    keep = ~gone & opaque & (off_mesh < 0.03)
    del scene
    g_rgb = np.clip((np.column_stack([vertices[f"f_dc_{i}"][keep] for i in range(3)]) * worker.SH_C0 + 0.5) * 255, 0, 255).astype(np.uint8)
    sample = mesh.sample_points_uniformly(int(float(mesh.get_surface_area()) / POINT_SPACING_M**2))
    s_rgb = (np.asarray(sample.colors) * 255).round().clip(0, 255).astype(np.uint8) if sample.has_colors() \
        else np.full((len(sample.points), 3), 128, np.uint8)
    points, rgb, src = dense_points([(lidar, lidar_rgb, 0), (means[keep], g_rgb, 1), (np.asarray(sample.points), s_rgb, 2)])
    write_points(out / "scene-detail-points-clean.ply", points, rgb, src)
    wp, wr, ws, wv = web_points(points, rgb, src)
    write_points(out / "scene-points-clean-web.ply", wp, wr, ws)
    old = PlyData.read(job / "scene-detail-points.ply")["vertex"].count if (job / "scene-detail-points.ply").is_file() else None
    report["points"] = {"before": old, "after": int(len(points)), "voxel_m": POINT_VOXEL_M, "mesh_spacing_m": POINT_SPACING_M,
                        "by_source": {name: int((src == i).sum()) for i, name in enumerate(("lidar", "gaussian_centre", "mesh_sample"))},
                        "source_field": "0 = LiDAR measurement, 1 = Gaussian centre within 3 cm of the clean mesh, 2 = clean-mesh sample",
                        "web": {"file": "scene-points-clean-web.ply", "points": int(len(wp)), "voxel_m": round(wv, 4)}}
    del sample, points, rgb, src, wp, wr, ws
    lap("points")

    # 5. SYNTHETIC wall and ceiling fill, from the clean splat, in their own files
    if lidar_views:
        import wall_fill
        for old in ("scene-splat-clean-wallfill.ply", "scene-detail-clean-wallfill.ply", "scene-clean-fill.spz"):
            (out / old).unlink(missing_ok=True)  # an earlier run's fill must not survive under this run's
        fill = worker.fill_walls(out / "scene-splat-clean.ply", out / "scene-splat-clean-wallfill.ply", *seen)
        fill.pop("per_plane", None)
        # Fill only where LiDAR points lie on the surface and the splat has none (user, 2026-11-11: confirm, do not guess).
        solid = (~gone) & (opacity > 0.3)
        g_rgb = np.clip((np.column_stack([vertices[f"f_dc_{i}"][solid] for i in range(3)]) * worker.SH_C0 + 0.5) * 255, 0, 255)
        cp, cc, cq, crep = ceiling_overlay(means[solid].astype(np.float64), g_rgb, opacity[solid], scales[solid].max(axis=1), best_cos[solid],
                                           [planes[i] for i in ceiling_ids], ceiling_vertices, mesh_vertices_at_floor, see_through, lidar)
        # floor holes enclosed by observed floor; what the LiDAR saw down through (a stairwell) stays open
        fp, fc, fq, frep = wall_fill.fill_floor(means[solid].astype(np.float64), g_rgb, floor_y, see_through,
                                                scales[solid].max(axis=1), surface=lidar,
                                                cov=wall_fill.covariances(scales[solid], np.column_stack([vertices[f"rot_{i}"][solid] for i in range(4)])))
        for p_, c_, q_ in ((cp, cc, cq), (fp, fc, fq)):
            if not len(p_):
                continue
            rows = worker.seed_rows(p_, c_, vertices.dtype, math.log(wall_fill.PIXEL_M))
            for i in range(4):
                rows[f"rot_{i}"] = q_[:, i]
            rows["scale_2"] = math.log(wall_fill.PIXEL_M * 0.1)
            rows["opacity"] = math.log(9)  # 0.9, like the wall fill
            path = out / "scene-splat-clean-wallfill.ply"
            old_rows = PlyData.read(path)["vertex"].data if path.is_file() else None
            PlyData([PlyElement.describe(rows if old_rows is None else np.concatenate([old_rows, rows.astype(old_rows.dtype)]), "vertex")],
                    text=False).write(path)
            fill["file"] = path.name
        fill["ceiling"] = crep
        fill["ceiling_filled_m2"] = crep["filled_m2"]
        fill["floor"] = frep
        fill["floor_filled_m2"] = frep["filled_m2"]
        del g_rgb
        if fill.get("file"):
            rows = PlyData.read(out / "scene-splat-clean-wallfill.ply")["vertex"].data
            squares = wall_squares(np.column_stack([rows[a] for a in "xyz"]),
                                   np.clip((np.column_stack([rows[f"f_dc_{i}"] for i in range(3)]) * worker.SH_C0 + 0.5) * 255, 0, 255),
                                   np.column_stack([rows[f"rot_{i}"] for i in range(4)]), wall_fill.PIXEL_M)
            o3d.io.write_triangle_mesh(str(out / "scene-detail-clean-wallfill.ply"), squares, write_ascii=False)
            fill["mesh_file"] = "scene-detail-clean-wallfill.ply"
            import compact  # the viewer's overlay: DC colour only, ~16 bytes a point instead of the PLY's ~250
            fill["spz"] = compact.write_spz(out / "scene-splat-clean-wallfill.ply", out / "scene-clean-fill.spz", keep_sh=False)["file"]
        report["wall_fill"] = fill
    else:
        report["wall_fill"] = "no LiDAR: skipped (openings cannot be told from holes)"
    lap("wall_fill")

    # 6. the web GLB (decimation is the slow, RAM-hungry part: last)
    available_mb = worker.hardware.ram_gb({})[1] * 1024
    report["glb"] = cm.write_web_glb(mesh, lidar, out / "scene-detail-clean.glb", max_rss_mb=min(cm.MAX_RSS_MB, 0.6 * available_mb),
                                     target_tris=GLB_TRIANGLES, hole_m=0.0)
    lap("glb")
    report["timings_s"] = timings
    (out / "clean_report.json").write_text(json.dumps(report, indent=2))
    sp = report["splat"]
    state(state="cleaned", finished_at=time.strftime("%Y-%m-%dT%H:%M:%S%z"), report="clean_report.json",
          summary={"gaussians_removed": sp["gaussians_in"] - sp["gaussians_out"], "gaussians_in": sp["gaussians_in"],
                   "synthetic_fill_m2": round((report["wall_fill"] or {}).get("filled_m2", 0) + (report["wall_fill"] or {}).get("ceiling_filled_m2", 0)
                                           + (report["wall_fill"] or {}).get("floor_filled_m2", 0), 1)
                   if isinstance(report["wall_fill"], dict) else 0, "points": report["points"]["after"]})
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("job", type=Path, help="finished spatial job folder")
    parser.add_argument("--out", type=Path, help="output folder (default <job>/clean)")
    parser.add_argument("--remove-floor-reflections", action="store_true",
                        help="also remove the Gaussians under a floor (a glossy floor's reflection)")
    parser.add_argument("--remove-inside-walls", action="store_true",
                        help="also remove Gaussians 2-30 cm behind a flat surface (off: it cut real walls, -1.0 dB)")
    parser.add_argument("--photo-walls", choices=("add", "gaps", "hybrid", "replace", "off"), default="add",
                        help="walls from LiDAR shape and photo colour: add: a disc on every measured cell, the fit kept whole (default); gaps: discs only where the fit's flat Gaussians do not cover; hybrid and replace also drop fit Gaussians; off")
    parser.add_argument("--remove-edge-on", action="store_true",
                        help="also remove dark Gaussians on a surface seen only edge-on (off: on-surface only, -0.16 to -0.19 dB)")
    a = parser.parse_args()
    here = Path(__file__).resolve().parent
    sys.path[:0] = [str(here), str(here.parents[1] / "local")]  # worker.py imports from both
    out = a.out or a.job / "clean"
    try:
        print(json.dumps(clean(a.job, out, floor_reflections=not a.remove_floor_reflections, inside_walls=a.remove_inside_walls,
                               edge_on=a.remove_edge_on, photo_walls=a.photo_walls), indent=2)[:4000])
    except BaseException as error:  # also a kill by Ctrl-C: never leave the dashboard on "cleaning…"
        out.mkdir(parents=True, exist_ok=True)
        (out / "clean_status.json").write_text(json.dumps({"schema": "augur.world-clean-status.v1", "state": "failed",
                                                           "error": f"{type(error).__name__}: {error}"[:500]}))
        raise
