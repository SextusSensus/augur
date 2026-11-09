"""Collision mesh of a finished spatial job's static scene (floor, walls, counters) for physics in
Isaac Sim / MuJoCo, in the same metric world frame and up axis as scene.ply and scene-splat.ply.

Method: TSDF fusion + marching cubes (Open3D, CPU). With "depth" the job's own LiDAR frames
(request.json seed_depth_*) are fused, which is the measured geometry. With "points" (a PLY and a
reconstruction.json only) the cloud is z-buffered into low-resolution depth maps from the job's
cameras and those are fused instead. Then small disconnected pieces are dropped and the mesh is
decimated to a triangle budget.

Writes collision.obj, collision.glb (when trimesh is importable) and collision.json (units, up,
provenance, method, bounds, floor plane, and how well the mesh agrees with scene.ply).

Runs in the container venv (/mnt/models/venv has open3d 0.20, scipy, PIL, trimesh), CPU only:
  python collision_mesh.py /data/local/spatial-jobs/<job_id> --out /tmp/collision-out
  python collision_mesh.py scene.ply --recon reconstruction.json --out out/

MuJoCo note: MuJoCo collides every mesh geom as its convex hull, so for MuJoCo this mesh needs a
convex decomposition (CoACD / V-HACD) first. Isaac Sim / PhysX can use it directly as a static
triangle-mesh collider.
"""
from __future__ import annotations

import argparse
import json
import math
import resource
import time
from pathlib import Path

import numpy as np
import open3d as o3d

UP = np.array([0.0, 1.0, 0.0])  # every spatial job's world is levelled to +Y up (worker.publish)
LIDAR_MAX_M = 5.0  # same limits as worker.usable_depth; worker.py cannot be imported (torch, DA3, env)
LIDAR_MIN_CONFIDENCE = 2
LIDAR_EDGE_FRAC = 0.08
MAX_RSS_MB = 3000  # host budget while other jobs run; fusion stops with advice instead of swapping


def usable_depth(depth_mm: np.ndarray, confidence: np.ndarray) -> np.ndarray:
    """Metres where the LiDAR pixel is high confidence, in range and not a flying pixel; 0 elsewhere.
    ponytail: mirrors worker.usable_depth; move both into one stdlib module if they ever diverge."""
    depth = depth_mm.astype(np.float32) / 1000.0
    windows = np.lib.stride_tricks.sliding_window_view(np.pad(depth, 1, mode="edge"), (3, 3))
    spread = windows.max(axis=(2, 3)) - windows.min(axis=(2, 3))
    depth[(confidence < LIDAR_MIN_CONFIDENCE) | (depth > LIDAR_MAX_M) | (spread > LIDAR_EDGE_FRAC * depth)] = 0
    return depth


def lidar_views(request: dict, data_root: Path):
    """(depth metres HxW upright, K, OpenCV w2c, frame name) for every vetted LiDAR frame the job was seeded with."""
    from PIL import Image

    turns = int(request.get("depth_turns_cw", 0))
    lists = [request[key] for key in ("seed_depth_urls", "seed_depth_confidence_urls",
                                      "seed_depth_extrinsics", "seed_depth_intrinsics")]
    if len({len(items) for items in lists}) != 1:
        raise ValueError(f"request.json seed_depth_* lists differ in length: {[len(items) for items in lists]}")
    local = lambda url: data_root / url.removeprefix("gs://")  # localgcs: gs://<bucket>/<name> -> root/<bucket>/<name>
    for i, (url, conf_url, w2c, k) in enumerate(zip(*lists)):
        try:
            with Image.open(local(url)) as d, Image.open(local(conf_url)) as c:
                depth = usable_depth(np.asarray(d), np.asarray(c))
        except OSError as error:
            raise OSError(f"seed depth frame {i} ({url}): {error}") from error
        yield np.ascontiguousarray(np.rot90(depth, -turns)), np.asarray(k, float), np.asarray(w2c, float), Path(url).stem


def point_views(points: np.ndarray, extrinsics, intrinsics, image_shape, scale: float = 0.125):
    """Depth maps of the cloud z-buffered from each camera at `scale` of the image size. A pixel
    more than 10% behind the nearest depth around it is background seen through a gap: dropped."""
    h, w = int(image_shape[0] * scale), int(image_shape[1] * scale)
    for i, (w2c, k) in enumerate(zip(extrinsics, intrinsics)):
        w2c, k = np.asarray(w2c, float)[:3], np.asarray(k, float).copy()
        k[:2] *= scale
        cam = points @ w2c[:, :3].T + w2c[:, 3]
        z = cam[:, 2]
        front = z > 0.05
        u = np.floor(k[0, 0] * cam[front, 0] / z[front] + k[0, 2]).astype(int)
        v = np.floor(k[1, 1] * cam[front, 1] / z[front] + k[1, 2]).astype(int)
        inside = (u >= 0) & (u < w) & (v >= 0) & (v < h) & (z[front] < LIDAR_MAX_M)
        depth = np.full(h * w, np.inf, np.float32)
        np.minimum.at(depth, v[inside] * w + u[inside], z[front][inside])
        depth = depth.reshape(h, w)
        near = np.lib.stride_tricks.sliding_window_view(np.pad(depth, 1, constant_values=np.inf), (3, 3)).min(axis=(2, 3))
        depth[~np.isfinite(depth) | (depth > near * 1.1)] = 0
        yield depth, k, w2c, f"camera_{i}"


def rss_mb() -> float:
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024  # Linux reports KiB


def rss_now_mb() -> float:
    """Current resident memory (Linux /proc). ru_maxrss is the process's all-time peak: inside a GPU
    worker that is the model load, not fusion."""
    with open("/proc/self/statm") as statm:
        return int(statm.read().split()[1]) * resource.getpagesize() / 2**20


def fuse(views, voxel: float, trunc: float, max_rss_mb: float = MAX_RSS_MB, depth_max: float = LIDAR_MAX_M,
         weight_threshold: float = 1.5) -> tuple[o3d.geometry.TriangleMesh, list]:
    """TSDF of OpenCV depth views (Open3D tensor VoxelBlockGrid on CPU; the hash map grows as needed).
    Open3D 0.20's legacy ScalableTSDFVolume returns an empty mesh here, and its VoxelBlockGrid cannot
    extract a mesh without a colour attribute, so a colour channel is always carried. A view may bring
    a 5th item, an HxWxC float image in [0, 1] (C >= 3) on the depth's pixels: the mesh is then coloured.
    K is gsplat's (pixel centres at +0.5): Open3D integrates and ray-casts on that convention.
    max_rss_mb bounds the growth of resident memory during fusion, not the process total."""
    import open3d.core as o3c

    grid = o3d.t.geometry.VoxelBlockGrid(
        attr_names=("tsdf", "weight", "color"), attr_dtypes=(o3c.float32, o3c.float32, o3c.float32),
        attr_channels=(1, 1, 3), voxel_size=voxel, block_resolution=8, block_count=20_000, device=o3c.Device("CPU:0"))
    used, start = [], rss_now_mb()
    for depth, k, w2c, name, *color in views:
        if not (depth > 0).any():
            continue
        image = o3d.t.geometry.Image(o3c.Tensor(np.ascontiguousarray(depth, np.float32)))
        intrinsic = o3c.Tensor(np.asarray(k, np.float64))
        extrinsic = np.eye(4)
        extrinsic[:3] = np.asarray(w2c)[:3]
        extrinsic = o3c.Tensor(extrinsic)
        multiplier = float(trunc / voxel)
        blocks = grid.compute_unique_block_coordinates(image, intrinsic, extrinsic, 1.0, depth_max,
                                                       trunc_voxel_multiplier=multiplier)
        if color:
            rgb = o3d.t.geometry.Image(o3c.Tensor(np.ascontiguousarray(color[0][..., :3], np.float32)))
            grid.integrate(blocks, image, rgb, intrinsic, intrinsic, extrinsic, 1.0, depth_max,
                           trunc_voxel_multiplier=multiplier)
        else:
            grid.integrate(blocks, image, intrinsic, extrinsic, 1.0, depth_max, trunc_voxel_multiplier=multiplier)
        used.append(name)
        # ponytail: stop instead of chunked fusion; add spatial chunks when scenes routinely hit this
        if rss_now_mb() - start > max_rss_mb:
            raise MemoryError(f"TSDF fusion grew resident memory past {max_rss_mb:.0f} MB after {len(used)} views; "
                              f"use a larger voxel (now {voxel} m) or raise the RAM budget")
    return grid.extract_triangle_mesh(weight_threshold=weight_threshold).to_legacy(), used


def drop_floaters(mesh, min_area: float) -> tuple[o3d.geometry.TriangleMesh, int]:
    """Remove connected pieces with less than `min_area` m² of surface. Returns (mesh, pieces removed)."""
    labels, _, areas = map(np.asarray, mesh.cluster_connected_triangles())
    small = areas < min_area
    mesh.remove_triangles_by_mask(small[labels])
    mesh.remove_unreferenced_vertices()
    return mesh, int(small.sum())


def floor_plane(mesh) -> dict:
    """Least-squares plane through the up-facing triangles at the height with the most up-facing area
    (ponytail: the biggest horizontal surface is the floor; true for rooms/corridors, not a tabletop scan)."""
    v, t = np.asarray(mesh.vertices), np.asarray(mesh.triangles)
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    cross = np.cross(b - a, c - a)
    area = np.linalg.norm(cross, axis=1) / 2
    normal = cross / np.maximum(2 * area, 1e-12)[:, None]
    centre = (a + b + c) / 3
    flat = (normal @ UP > math.cos(math.radians(10))) & (area > 0)
    if not flat.any():
        return None  # no horizontal surface (a wall or object scan)
    heights = centre[flat] @ UP
    bins = np.floor(heights / 0.02).astype(int)
    best = np.bincount(bins - bins.min(), area[flat]).argmax() + bins.min()
    near = np.abs(heights - (best + 0.5) * 0.02) < 0.05
    on, w = centre[flat][near], area[flat][near]  # area weights: decimation leaves uneven triangle sizes
    mean = (on * w[:, None]).sum(axis=0) / w.sum()
    fit = np.linalg.svd((on - mean) * np.sqrt(w)[:, None], full_matrices=False)[2][2]
    fit *= np.sign(fit @ UP)
    return {"height_m": round(float(mean @ UP), 4), "normal": np.round(fit, 5).tolist(),
            "angle_to_up_deg": round(math.degrees(math.acos(min(1.0, float(fit @ UP)))), 3),
            "area_m2": round(float(w.sum()), 2)}


def agreement(mesh, points: np.ndarray, tol: float = 0.05, n: int = 300_000) -> dict:
    """Fraction of cloud points within `tol` of the mesh surface (completeness; exact point-to-triangle
    distance) and of mesh surface samples within `tol` of the nearest cloud point (no invented
    surface; the cloud's own spacing counts against it), both on `n` random points."""
    from scipy.spatial import cKDTree

    rng = np.random.default_rng(0)
    cloud = points[rng.choice(len(points), min(n, len(points)), replace=False)]
    scene = o3d.t.geometry.RaycastingScene()
    scene.add_triangles(o3d.t.geometry.TriangleMesh.from_legacy(mesh))
    to_mesh = scene.compute_distance(o3d.core.Tensor(cloud.astype(np.float32))).numpy()
    to_cloud = cKDTree(points).query(np.asarray(mesh.sample_points_uniformly(n).points))[0]
    return {"tolerance_m": tol,
            "cloud_within_tol_of_mesh": round(float((to_mesh < tol).mean()), 4),
            "mesh_within_tol_of_cloud": round(float((to_cloud < tol).mean()), 4),
            "cloud_to_mesh_m_p50_p90": np.round(np.percentile(to_mesh, [50, 90]), 4).tolist(),
            "mesh_to_cloud_m_p50_p90": np.round(np.percentile(to_cloud, [50, 90]), 4).tolist()}


# ---- detail (visual) mesh: TSDF of the fitted splat's rendered depth -----------------------------
# The worker renders expected depth + colour of the fitted splat from every fitted camera (gsplat,
# GPU) and hands each view here; everything below is CPU. Separate from the collision mesh above.
DETAIL_MIN_ALPHA = 0.9  # accumulated opacity under this: the splat is not a surface there
DETAIL_EDGE_FRAC = 0.04  # 5x5 depth spread over this fraction of the depth: a depth edge (expected depth blends both sides)
DETAIL_LIDAR_TOL_M = 0.05  # splat depth this far (+2% of the depth) from a LiDAR measurement of the pixel is dropped
DETAIL_BYTES_X_VOXEL2 = 2000.0  # resident bytes per m² of surface, times voxel² (TSDF band, marching cubes, cloud); test 1535, corridor job 60e32f5d 1990
DETAIL_MAX_TRIANGLES = 8_000_000  # ~4 x area / voxel² (test: 3.6); caps the voxel so the GLB stays loadable (~200 MB)
DETAIL_VOXEL_RANGE = (0.005, 0.02)


def reliable_depth(depth, alpha, max_m: float = LIDAR_MAX_M, lidar=None, min_alpha: float = DETAIL_MIN_ALPHA,
                   edge_frac: float = DETAIL_EDGE_FRAC, lidar_tol: float = DETAIL_LIDAR_TOL_M) -> np.ndarray:
    """Rendered expected z-depth (metres), 0 where it is not trusted: low accumulated alpha, outside
    0.1 m..max_m, on a depth edge or next to a hole (5x5 spread), or, where `lidar` (same size, 0 =
    none) measured the pixel, off the measurement by more than lidar_tol + 2% of it."""
    d = np.where(np.isfinite(depth) & (alpha >= min_alpha), depth, 0).astype(np.float32)
    windows = np.lib.stride_tricks.sliding_window_view(np.pad(d, 2, mode="edge"), (5, 5))
    spread = windows.max(axis=(2, 3)) - windows.min(axis=(2, 3))
    bad = (d < 0.1) | (d > max_m) | (spread > edge_frac * d)
    if lidar is not None:
        bad |= (lidar > 0) & (np.abs(d - lidar) > lidar_tol + 0.02 * lidar)
    d[bad] = 0
    return d


def surface_area(points: np.ndarray, cell: float = 0.05) -> float:
    """m² of surface the cloud covers: occupied cells x cell², halved (a slanted or noisy surface fills ~2
    cells per cell of area; corridor job 60e32f5d: 1803 m² of cells, 810 m² of fused mesh)."""
    return 0.5 * len(np.unique(np.floor(points / cell).astype(np.int64), axis=0)) * cell ** 2


def detail_voxel(area_m2: float, budget_mb: float) -> tuple[float, str]:
    """The smallest voxel in DETAIL_VOXEL_RANGE that fits the RAM budget and the triangle cap."""
    by_ram = math.sqrt(area_m2 * DETAIL_BYTES_X_VOXEL2 / (budget_mb * 2**20))
    by_tris = math.sqrt(4 * area_m2 / DETAIL_MAX_TRIANGLES)
    lo, hi = DETAIL_VOXEL_RANGE
    voxel = min(hi, max(lo, by_ram, by_tris))
    reason = "finest" if voxel == lo else "ram" if by_ram >= by_tris else "triangle cap"
    return round(voxel, 4), reason + (" (clamped to the range's coarse end)" if voxel == hi else "")


def mesh_depth(scene, k, w2c, height: int, width: int) -> np.ndarray:
    """z-depth (metres, inf = no hit) of a RaycastingScene from an OpenCV camera, K on gsplat's
    convention (Open3D's pinhole rays have unit z, so t_hit is z)."""
    extrinsic = np.eye(4)
    extrinsic[:3] = np.asarray(w2c)[:3]
    rays = scene.create_rays_pinhole(o3d.core.Tensor(np.asarray(k, np.float64)), o3d.core.Tensor(extrinsic), width, height)
    return scene.cast_rays(rays)["t_hit"].numpy()


def depth_errors(mesh_z, splat_z, splat_alpha, lidar=None) -> dict:
    """One held-out view: |mesh - splat| where both see a surface, and |mesh - LiDAR| and |splat - LiDAR|
    on the same pixels (LiDAR measured, mesh hit, splat opaque), median and p90 in metres."""
    hit = np.isfinite(mesh_z)
    opaque = splat_alpha > 0.5
    row = {"mesh_coverage": round(float(hit.mean()), 4), "splat_coverage": round(float(opaque.mean()), 4)}
    both = hit & opaque
    stats = lambda x: np.round(np.percentile(x, [50, 90]), 4).tolist() if len(x) else None
    row["mesh_vs_splat_m_p50_p90"] = stats(np.abs(mesh_z[both] - splat_z[both]))
    if lidar is not None:
        common = both & (lidar > 0)
        row["mesh_vs_lidar_m_p50_p90"] = stats(np.abs(mesh_z[common] - lidar[common]))
        row["splat_vs_lidar_m_p50_p90"] = stats(np.abs(splat_z[common] - lidar[common]))
        row["lidar_pixels_scored"] = int(common.sum())
    return row


def merge_cloud(cloud, points: np.ndarray, colors: np.ndarray, voxel: float):
    """Add points to a coloured cloud and keep one averaged point per voxel."""
    add = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(points.astype(np.float64)))
    add.colors = o3d.utility.Vector3dVector(colors.astype(np.float64))
    return (add if cloud is None else cloud + add).voxel_down_sample(voxel)


def detail_mesh(views, points: np.ndarray, out: Path, voxel: float, max_m: float = LIDAR_MAX_M,
                max_rss_mb: float = MAX_RSS_MB, min_area: float = 0.01, weight_threshold: float = 2.5) -> tuple:
    """Fuse rendered views into a coloured mesh and a dense cloud; write scene-detail.ply/.glb and
    scene-detail-points.ply into `out`. views: (depth, alpha, rgb HxWx3 in [0, 1], K, w2c, name,
    lidar depth or None). `points` (the job's scene.ply) is what agreement is measured against.
    Returns (mesh, report)."""
    trunc = max(4 * voxel, 0.02)
    kept, peak, cloud, buffer, started = [], [rss_now_mb()], None, [], time.time()

    def filtered():
        nonlocal cloud, buffer
        for depth, alpha, rgb, k, w2c, name, lidar in views:
            d = reliable_depth(depth, alpha, max_m, lidar)
            kept.append(float((d > 0).mean()))
            ys, xs = np.nonzero(d)
            z = d[ys, xs]
            cam = np.stack([(xs + 0.5 - k[0][2]) / k[0][0] * z, (ys + 0.5 - k[1][2]) / k[1][1] * z, z], 1)
            w2c = np.asarray(w2c, np.float64)[:3]
            buffer.append(((cam - w2c[:, 3]) @ w2c[:, :3], rgb[ys, xs]))  # camera -> world
            if sum(len(p) for p, _ in buffer) > 5_000_000:
                cloud = merge_cloud(cloud, *map(np.concatenate, zip(*buffer)), voxel)
                buffer = []
            peak.append(rss_now_mb())
            yield d, k, w2c, name, rgb

    mesh, used = fuse(filtered(), voxel, trunc, max_rss_mb, max_m, weight_threshold)
    if buffer:
        cloud = merge_cloud(cloud, *map(np.concatenate, zip(*buffer)), voxel)
    peak.append(rss_now_mb())
    fused_s = time.time() - started
    raw_tris = len(mesh.triangles)
    mesh, floaters = drop_floaters(mesh, min_area)
    if len(mesh.triangles) > DETAIL_MAX_TRIANGLES:
        mesh = mesh.simplify_quadric_decimation(DETAIL_MAX_TRIANGLES)
    mesh.remove_degenerate_triangles()
    mesh.remove_unreferenced_vertices()
    mesh.compute_vertex_normals()
    if len(mesh.triangles) == 0:
        raise ValueError("no surface survived detail fusion")
    scene = o3d.t.geometry.RaycastingScene()
    scene.add_triangles(o3d.t.geometry.TriangleMesh.from_legacy(mesh))
    near = scene.compute_distance(o3d.core.Tensor(np.asarray(cloud.points, np.float32))).numpy() < trunc
    cloud = cloud.select_by_index(np.flatnonzero(near))  # a point no fused surface backs is a one-view outlier
    peak.append(rss_now_mb())
    out.mkdir(parents=True, exist_ok=True)
    o3d.io.write_triangle_mesh(str(out / "scene-detail.ply"), mesh, write_ascii=False)
    o3d.io.write_point_cloud(str(out / "scene-detail-points.ply"), cloud, write_ascii=False)
    glb = None
    try:
        import trimesh

        colors = (np.asarray(mesh.vertex_colors) * 255).round().clip(0, 255).astype(np.uint8)
        trimesh.Trimesh(np.asarray(mesh.vertices), np.asarray(mesh.triangles), vertex_colors=colors,
                        process=False).export(out / "scene-detail.glb")
        glb = "scene-detail.glb"
    except ImportError:
        pass
    vertices = np.asarray(mesh.vertices)
    report = {
        "method": "TSDF fusion (Open3D VoxelBlockGrid, CPU) of the fitted splat's expected depth and colour "
                  "rendered from every fitted camera at fit resolution; held-out cameras never fused",
        "voxel_m": voxel, "sdf_trunc_m": trunc, "max_depth_m": max_m, "weight_threshold": weight_threshold,
        "depth_filter": {"min_alpha": DETAIL_MIN_ALPHA, "edge_frac_5x5": DETAIL_EDGE_FRAC,
                         "lidar_tol_m": f"{DETAIL_LIDAR_TOL_M} + 2% of depth (LiDAR pixels only)",
                         "kept_pixel_fraction_median": round(float(np.median(kept)), 4) if kept else None},
        "views_fused": len(used), "triangles_before_cleanup": raw_tris, "floaters_removed": floaters,
        "min_component_area_m2": min_area, "triangle_count": len(mesh.triangles), "vertex_count": len(vertices),
        "point_count": len(cloud.points),
        "points_method": "every kept rendered pixel back-projected, one averaged point per voxel, "
                         "kept within sdf_trunc of the mesh",
        "bounds_m": {"min": np.round(vertices.min(axis=0), 4).tolist(), "max": np.round(vertices.max(axis=0), 4).tolist()},
        "agreement_with_pointcloud": {f"tol_{tol}": agreement(mesh, points, tol) for tol in (0.01, 0.05)},
        "rss_growth_peak_mb": round(max(peak) - peak[0]),
        "timings_s": {"render_and_fuse": round(fused_s, 1), "cleanup_and_export": round(time.time() - started - fused_s, 1)},
        "files": {"mesh_ply": "scene-detail.ply", "glb": glb, "points": "scene-detail-points.ply"},
    }
    return mesh, report


def build(source: Path, out: Path, recon: Path | None = None, method: str = "auto", voxel: float = 0.03,
          trunc: float | None = None, target_tris: int = 300_000, min_area: float = 0.1,
          data_root: Path = Path("/data"), synthetic: bool = False, max_rss_mb: float = MAX_RSS_MB) -> dict:
    """Write collision.obj/.glb/.json for a job dir (or a scene.ply + reconstruction.json) into `out`."""
    started = time.time()
    ply = source / "scene.ply" if source.is_dir() else source
    recon = recon or ply.parent / "reconstruction.json"
    meta = json.loads(recon.read_text())
    request_path = ply.parent / "request.json"
    request = json.loads(request_path.read_text()) if request_path.exists() else {}
    if method == "auto":
        method = "depth" if request.get("seed_depth_urls") else "points"
    points = np.asarray(o3d.io.read_point_cloud(str(ply)).points)
    trunc = trunc or 3.5 * voxel
    if method == "depth":
        views = lidar_views(request, data_root)
    else:
        views = point_views(points, meta["extrinsic"], meta["intrinsic"], meta["image_shape"])
    mesh, used = fuse(views, voxel, trunc, max_rss_mb)
    if method == "depth":  # the seed frames are in the pre-levelling world; scene.ply and the splat are levelled
        mesh.rotate(np.asarray(meta.get("level_rotation", np.eye(3)), float), center=(0, 0, 0))
    raw_tris = len(mesh.triangles)
    mesh, floaters = drop_floaters(mesh, min_area)
    if len(mesh.triangles) > target_tris:
        mesh = mesh.simplify_quadric_decimation(target_tris)
    mesh.remove_degenerate_triangles()
    mesh.remove_duplicated_vertices()
    mesh.remove_unreferenced_vertices()
    mesh.compute_vertex_normals()
    if len(mesh.triangles) == 0:
        raise ValueError("no surface survived fusion; check the depth frames or the voxel size")

    out.mkdir(parents=True, exist_ok=True)
    o3d.io.write_triangle_mesh(str(out / "collision.obj"), mesh, write_vertex_colors=False, write_triangle_uvs=False)
    glb = None
    try:
        import trimesh

        trimesh.Trimesh(np.asarray(mesh.vertices), np.asarray(mesh.triangles), process=False).export(out / "collision.glb")
        glb = "collision.glb"  # glTF is +Y up and metres by spec, the same as this world
    except ImportError:
        pass
    edges = np.sort(np.asarray(mesh.triangles)[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2), axis=1)
    _, edge_use = np.unique(edges, axis=0, return_counts=True)
    vertices = np.asarray(mesh.vertices)
    capture_id = next((u.split("/captures/")[1].split("/")[0] for u in request.get("seed_depth_urls", [])[:1]), None)
    capture_json = data_root / "local" / "captures" / str(capture_id) / "capture.json"
    summary = json.loads(capture_json.read_text()).get("summary", {}) if capture_id and capture_json.is_file() else {}
    report = {
        "schema": "augur.collision-mesh.v1",
        "synthetic": synthetic,
        "source_job_id": meta.get("job_id"),
        "capture_id": capture_id,
        "run_id": summary.get("run_id"),
        "device": summary.get("device"),  # None when the capture app did not write deviceModel
        "source_app": summary.get("source", "iphone-capture") if summary else None,  # capture_import: non-Mentra runs are the iPhone app
        "source_files": {"pointcloud": ply.name, "reconstruction": recon.name},
        "units": "metres",
        "up": UP.tolist(),
        "up_source": meta.get("up_source"),
        "level_rotation": meta.get("level_rotation"),
        "frame": "same world as scene.ply and scene-splat.ply (no transform applied beyond level_rotation)",
        "method": {"depth": "TSDF fusion of the job's LiDAR seed depth frames + marching cubes (Open3D)",
                   "points": "TSDF fusion of scene.ply z-buffered from the job cameras + marching cubes (Open3D)"}[method]
                  + ", floaters removed, quadric decimation",
        "views_fused": len(used),
        "fused_frames": used,  # seed depth frame names (depth path) or camera indices (points path)
        "voxel_m": voxel,
        "sdf_trunc_m": trunc,
        "min_component_area_m2": min_area,
        "floaters_removed": floaters,
        "triangles_before_decimation": raw_tris,
        "triangle_count": len(mesh.triangles),
        "vertex_count": len(vertices),
        "bounds_m": {"min": np.round(vertices.min(axis=0), 4).tolist(), "max": np.round(vertices.max(axis=0), 4).tolist()},
        "boundary_edge_fraction": round(float((edge_use == 1).mean()), 4),
        "floor": floor_plane(mesh),
        "agreement_with_pointcloud": agreement(mesh, points),
        "files": {"obj": "collision.obj", "glb": glb},
        "runtime_s": round(time.time() - started, 1),
        "peak_rss_mb": round(rss_mb()),
        "notes": "MuJoCo collides meshes as convex hulls: run a convex decomposition before using it there.",
    }
    (out / "collision.json").write_text(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("source", type=Path, help="spatial job dir, or a scene.ply")
    parser.add_argument("--recon", type=Path, help="reconstruction.json (default: next to the PLY)")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--method", choices=["auto", "depth", "points"], default="auto")
    parser.add_argument("--voxel", type=float, default=0.03, help="TSDF voxel, metres")
    parser.add_argument("--target-tris", type=int, default=300_000)
    parser.add_argument("--min-area", type=float, default=0.1, help="drop pieces under this many m²")
    parser.add_argument("--max-rss-mb", type=float, default=MAX_RSS_MB, help="stop fusion above this peak RSS")
    parser.add_argument("--data-root", type=Path, default=Path("/data"), help="LOCAL_STORAGE_ROOT for gs:// URLs")
    a = parser.parse_args()
    print(json.dumps(build(a.source, a.out, a.recon, a.method, a.voxel, None, a.target_tris, a.min_area, a.data_root,
                           max_rss_mb=a.max_rss_mb), indent=2))
