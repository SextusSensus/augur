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


def fuse(views, voxel: float, trunc: float, max_rss_mb: float = MAX_RSS_MB) -> tuple[o3d.geometry.TriangleMesh, list]:
    """TSDF of OpenCV depth views (Open3D tensor VoxelBlockGrid on CPU; the hash map grows as needed).
    Open3D 0.20's legacy ScalableTSDFVolume returns an empty mesh here, and its VoxelBlockGrid cannot
    extract a mesh without a colour attribute, so an unused colour channel is carried."""
    import open3d.core as o3c

    grid = o3d.t.geometry.VoxelBlockGrid(
        attr_names=("tsdf", "weight", "color"), attr_dtypes=(o3c.float32, o3c.uint16, o3c.uint16),
        attr_channels=(1, 1, 3), voxel_size=voxel, block_resolution=8, block_count=20_000, device=o3c.Device("CPU:0"))
    used = []
    for depth, k, w2c, name in views:
        if not (depth > 0).any():
            continue
        image = o3d.t.geometry.Image(o3c.Tensor(np.ascontiguousarray(depth, np.float32)))
        intrinsic = o3c.Tensor(np.asarray(k, np.float64))
        extrinsic = np.eye(4)
        extrinsic[:3] = w2c[:3]
        extrinsic = o3c.Tensor(extrinsic)
        blocks = grid.compute_unique_block_coordinates(image, intrinsic, extrinsic, 1.0, LIDAR_MAX_M,
                                                       trunc_voxel_multiplier=trunc / voxel)
        grid.integrate(blocks, image, intrinsic, extrinsic, 1.0, LIDAR_MAX_M, trunc_voxel_multiplier=trunc / voxel)
        used.append(name)
        # ponytail: stop instead of chunked fusion; add spatial chunks when scenes routinely hit this
        if rss_mb() > max_rss_mb:
            raise MemoryError(f"TSDF fusion passed {max_rss_mb:.0f} MB peak RSS after {len(used)} views; "
                              f"use a larger --voxel (now {voxel} m) or raise --max-rss-mb")
    return grid.extract_triangle_mesh(weight_threshold=1.5).to_legacy(), used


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
