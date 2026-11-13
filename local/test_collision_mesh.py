"""Self-check for spatial/service/collision_mesh.py on a synthetic box room (floor + 4 walls, no
ceiling), meshed through the point-cloud path; then the detail mesh: depth filtering, and TSDF
fusion of rendered depth maps of a known room + sphere + cube against the true surface. Needs open3d + scipy (the container venv):
  /mnt/models/venv/bin/python -I local/test_collision_mesh.py
"""
import json
import math
import sys
import tempfile
from pathlib import Path

import numpy as np
import open3d as o3d

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spatial" / "service"))
from collision_mesh import build, depth_errors, detail_mesh, detail_voxel, floor_plane, lidar_views, mesh_depth, reliable_depth  # noqa: E402

FLOOR, TOP, X, Z = -1.3, 1.2, (-2.0, 2.0), (-1.5, 1.5)  # ARKit-like: origin at phone height, +Y up


def room(spacing=0.02):
    g = lambda a, b: np.arange(a, b + 1e-9, spacing)
    xs, ys, zs = g(*X), g(FLOOR, TOP), g(*Z)
    floor = np.stack(np.meshgrid(xs, [FLOOR], zs), -1).reshape(-1, 3)
    walls = [np.stack(np.meshgrid(xs, ys, [z]), -1).reshape(-1, 3) for z in Z]
    walls += [np.stack(np.meshgrid([x], ys, zs), -1).reshape(-1, 3) for x in X]
    return np.concatenate([floor, *walls])


def camera(yaw_deg, pitch_deg=-25.0):
    """OpenCV w2c of a camera at the origin looking along yaw, tilted down by pitch."""
    yaw, pitch = math.radians(yaw_deg), math.radians(pitch_deg)
    forward = np.array([math.sin(yaw) * math.cos(pitch), math.sin(pitch), math.cos(yaw) * math.cos(pitch)])
    right = np.cross(forward, [0, 1, 0]); right /= np.linalg.norm(right)
    down = np.cross(forward, right)
    w2c = np.zeros((3, 4))
    w2c[:, :3] = np.stack([right, down, forward])
    return w2c


with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    cloud = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(room()))
    o3d.io.write_point_cloud(str(tmp / "scene.ply"), cloud)
    views = [camera(y, p) for y in range(0, 360, 30) for p in (-10, -45)]
    k = [[400.0, 0, 270], [0, 400.0, 480], [0, 0, 1]]
    (tmp / "reconstruction.json").write_text(json.dumps({
        "job_id": "synthetic-box-room", "up": [0, 1, 0], "up_source": "synthetic",
        "level_rotation": np.eye(3).tolist(), "image_shape": [960, 540],
        "extrinsic": [v.tolist() for v in views], "intrinsic": [k] * len(views)}))
    r = build(tmp / "scene.ply", tmp / "out", voxel=0.04, target_tris=20_000, synthetic=True)

    assert (tmp / "out" / "collision.obj").stat().st_size > 0
    assert r["units"] == "metres" and r["up"] == [0.0, 1.0, 0.0] and r["synthetic"]
    assert r["method"].startswith("TSDF fusion of scene.ply"), r["method"]
    assert 0 < r["triangle_count"] <= 20_000 * 1.01, r["triangle_count"]
    lo, hi = np.array(r["bounds_m"]["min"]), np.array(r["bounds_m"]["max"])
    want_lo, want_hi = np.array([X[0], FLOOR, Z[0]]), np.array([X[1], TOP, Z[1]])
    assert (np.abs(lo - want_lo) < 0.1).all() and (np.abs(hi - want_hi) < 0.1).all(), (lo, hi)
    assert abs(r["floor"]["height_m"] - FLOOR) < 0.02, r["floor"]
    assert r["floor"]["angle_to_up_deg"] < 1.0, r["floor"]
    assert r["floor"]["area_m2"] > 0.7 * 4.0 * 3.0, r["floor"]  # the patch under the cameras is never seen
    assert r["boundary_edge_fraction"] < 0.05, r["boundary_edge_fraction"]  # closed-ish: open only along the wall tops
    assert r["agreement_with_pointcloud"]["cloud_within_tol_of_mesh"] > 0.95, r["agreement_with_pointcloud"]
    assert r["agreement_with_pointcloud"]["mesh_within_tol_of_cloud"] > 0.95, r["agreement_with_pointcloud"]
    assert r["views_fused"] == len(r["fused_frames"]) > 0 and r["fused_frames"][0].startswith("camera_"), r["views_fused"]

wall = o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector([[0, 0, 0], [1, 0, 0], [0, 1, 0]]), o3d.utility.Vector3iVector([[0, 1, 2]]))
assert floor_plane(wall) is None  # no up-facing surface: no floor, and no crash
try:
    next(lidar_views({"seed_depth_urls": ["a"], "seed_depth_confidence_urls": [], "seed_depth_extrinsics": ["e"],
                      "seed_depth_intrinsics": ["k"]}, Path("/nonexistent")))
    raise AssertionError("mismatched seed_depth_* lists must raise")
except ValueError:
    pass
print("test_collision_mesh: ok", json.dumps({k: r[k] for k in ("triangle_count", "bounds_m", "floor", "boundary_edge_fraction")}))


# ---- detail mesh: depth filter ----------------------------------------------------------------
d = np.full((40, 40), 2.0, np.float32)
d[:, 20:] = 3.0  # a depth edge at column 20
alpha = np.ones_like(d)
alpha[5, 5] = 0.5  # not opaque
d[30, 5] = 9.0  # beyond max range (and it makes its own 5x5 neighbourhood an "edge")
lidar = np.zeros_like(d)
lidar[10, 10], lidar[12, 12] = 2.2, 2.01  # one disagrees by 20 cm, one agrees
kept = reliable_depth(d, alpha, max_m=5.0, lidar=lidar)
assert kept[5, 5] == 0 and kept[30, 5] == 0 and kept[10, 10] == 0 and kept[12, 12] == 2.0
assert (kept[:, 18:22] == 0).all() and kept[20, 10] == 2.0 and kept[20, 30] == 3.0  # edge band gone, flat parts kept
assert (kept[3:8, 3:8] == 0).all()  # hole border dropped too: the hole reads as depth 0

assert detail_voxel(20.0, 8000) == (0.005, "finest")  # a room fits at 5 mm
voxel, why = detail_voxel(400.0, 3000)
assert 0.005 < voxel < 0.02 and why in ("ram", "triangle cap"), (voxel, why)  # a big corridor gets coarser, not OOM
assert detail_voxel(1e6, 1000)[0] == 0.02  # never coarser than 2 cm

# ---- detail mesh: fuse rendered depth of a known scene, measure against the true surface ---------
truth = o3d.geometry.TriangleMesh.create_box(4.0, TOP - FLOOR, 3.0).translate((X[0], FLOOR, Z[0]))
truth += o3d.geometry.TriangleMesh.create_sphere(0.3, resolution=80).translate((1.0, -0.6, 0.7))
truth += o3d.geometry.TriangleMesh.create_box(0.4, 0.4, 0.4).translate((-1.2, FLOOR, -0.9))
truth_scene = o3d.t.geometry.RaycastingScene()
truth_scene.add_triangles(o3d.t.geometry.TriangleMesh.from_legacy(truth))
W, H = 320, 240
K = np.array([[250.0, 0, W / 2], [0, 250.0, H / 2], [0, 0, 1]])  # gsplat convention, like the worker's renders
rng = np.random.default_rng(1)


def placed(yaw, pitch, position):
    w2c = camera(yaw, pitch)
    w2c[:, 3] = -w2c[:, :3] @ np.asarray(position, float)
    return w2c


def renders():
    for i, (yaw, pitch, pos) in enumerate([(y, p, pos) for pos in ((0, 0, 0), (0.5, 0.2, -0.4), (-0.6, -0.1, 0.5))
                                           for y in range(0, 360, 45) for p in (15, -15, -45)]):
        w2c = placed(yaw, pitch, pos)
        z = mesh_depth(truth_scene, K, w2c, H, W)
        hit = np.isfinite(z)
        z = np.where(hit, z + rng.normal(0, 0.002, z.shape), 0).astype(np.float32)  # 2 mm render noise
        # a splat's expected depth blends both sides of an edge: mimic with a 3x3 mean (flying pixels)
        blurred = np.lib.stride_tricks.sliding_window_view(np.pad(z, 1, mode="edge"), (3, 3)).mean(axis=(2, 3))
        ys, xs = np.mgrid[:H, :W]
        rgb = np.stack([np.full((H, W), 0.2), (ys / H), (xs / W)], -1).astype(np.float32)
        yield blurred, hit.astype(np.float32), rgb, K, w2c, f"view_{i}", None


with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    truth_points = np.asarray(truth.sample_points_uniformly(2_000_000).points)
    mesh, r = detail_mesh(renders(), truth_points, tmp, voxel=0.01)
    for name in ("scene-detail.ply", "scene-detail.glb", "scene-detail-points.ply"):
        assert (tmp / name).stat().st_size > 0, name
    assert r["glb_web_error"] is None and 0 < r["glb_web"]["triangles"] <= r["triangle_count"], (r["glb_web_error"], r["glb_web"])
    err = truth_scene.compute_distance(o3d.core.Tensor(np.asarray(mesh.vertices, np.float32))).numpy()
    assert np.percentile(err, 50) < 0.003 and np.percentile(err, 99) < 0.012, np.percentile(err, [50, 99])  # no flying surface
    cloud = o3d.io.read_point_cloud(str(tmp / "scene-detail-points.ply"))
    cerr = truth_scene.compute_distance(o3d.core.Tensor(np.asarray(cloud.points, np.float32))).numpy()
    assert len(cloud.points) == r["point_count"] > 100_000 and np.percentile(cerr, 50) < 0.003, (len(cloud.points), np.percentile(cerr, 50))
    assert cloud.has_colors() and mesh.has_vertex_colors() and abs(np.asarray(mesh.vertex_colors)[:, 0].mean() - 0.2) < 0.02
    on_sphere = np.linalg.norm(np.asarray(mesh.vertices) - (1.0, -0.6, 0.7), axis=1) < 0.31
    assert on_sphere.sum() > 2000, on_sphere.sum()  # the sphere is resolved, not a blob
    a = r["agreement_with_pointcloud"]["tol_0.01"]
    assert a["mesh_within_tol_of_cloud"] > 0.95 and a["cloud_within_tol_of_mesh"] > 0.8, a  # unseen: most of the ceiling, under the sphere/cube
    assert r["views_fused"] == 72 and r["voxel_m"] == 0.01 and 0.9 < r["depth_filter"]["kept_pixel_fraction_median"] <= 1, (r["views_fused"], r["depth_filter"])
    # held-out style check: the fused mesh vs the true depth from a camera that was not fused
    scene = o3d.t.geometry.RaycastingScene()
    scene.add_triangles(o3d.t.geometry.TriangleMesh.from_legacy(mesh))
    probe = placed(20, -30, (0.2, 0.0, 0.1))
    true_z = mesh_depth(truth_scene, K, probe, H, W)
    row = depth_errors(mesh_depth(scene, K, probe, H, W), true_z, np.isfinite(true_z).astype(float), np.where(np.isfinite(true_z), true_z, 0))
    assert row["mesh_vs_lidar_m_p50_p90"][0] < 0.003 and row["splat_vs_lidar_m_p50_p90"][0] == 0.0 and row["mesh_coverage"] > 0.95, row
    area = 2 * (4 * 2.5 + 3 * 2.5 + 4 * 3) + 4 * math.pi * 0.09
    print("test_collision_mesh: detail ok", json.dumps({"voxel": r["voxel_m"], "triangles": r["triangle_count"],
          "points": r["point_count"], "mesh_err_p50_p99_m": np.round(np.percentile(err, [50, 99]), 4).tolist(),
          "rss_growth_mb": r["rss_growth_peak_mb"], "bytes_x_voxel2_per_m2": round(r["rss_growth_peak_mb"] * 2**20 * 0.01**2 / area),
          "timings_s": r["timings_s"]}))


# ---- web GLB: floaters, holes, flat-only smoothing, decimation (chunked too), colours ------------
from collision_mesh import MAX_RSS_MB, web_mesh, write_web_glb  # noqa: E402

box = o3d.geometry.TriangleMesh.create_box(2.0, 1.0, 1.5).translate((-1.0, -0.5, -0.75))  # corners at +-1, +-0.5, +-0.75
for _ in range(6):
    box = box.subdivide_midpoint(1)  # 49k triangles, ~3 cm edges
box.remove_duplicated_vertices()
v = np.asarray(box.vertices)
on_face = (np.abs(np.abs(v) - [1.0, 0.5, 0.75]) < 1e-6).sum(axis=1) == 1  # face interiors; edges and corners stay exact
noisy = v.copy()
noisy[on_face] += rng.normal(0, 0.004, (on_face.sum(), 3)) * (np.abs(np.abs(v[on_face]) - [1.0, 0.5, 0.75]) < 1e-6)  # bumps along the normal
centre = np.asarray(box.vertices)[np.asarray(box.triangles)].mean(axis=1)
hole = (np.abs(centre[:, 1] + 0.5) < 1e-3) & (np.hypot(centre[:, 0], centre[:, 2]) < 0.04)  # a glossy-floor dropout
box.vertices = o3d.utility.Vector3dVector(noisy)
box.remove_triangles_by_mask(hole)
box.remove_unreferenced_vertices()
box.vertex_colors = o3d.utility.Vector3dVector(np.tile([0.2, 0.5, 0.8], (len(box.vertices), 1)))
floater = o3d.geometry.TriangleMesh.create_box(0.05, 0.05, 0.05).translate((0.0, 0.0, 0.0))  # 0.015 m², inside the room
floater.vertex_colors = o3d.utility.Vector3dVector(np.ones((8, 3)))
dirty = box + floater
def plane_err(m):  # floor flatness, away from the walls
    w = np.asarray(m.vertices)
    return np.abs(w[(np.abs(w[:, 1] + 0.5) < 0.02) & (np.abs(w[:, 0]) < 0.9) & (np.abs(w[:, 2]) < 0.65)][:, 1] + 0.5)

for budget in (MAX_RSS_MB, 5):  # 5 MB: forces the chunked decimation path
    web, info = web_mesh(dirty, target_tris=12_000, hole_m=0.2, max_rss_mb=budget)
    assert info["floaters_removed"] == 1 and info["hole_triangles_added"] > 0, info
    assert 0 < info["triangles"] <= 12_000 * 1.02 and (info["decimation_chunks"] > 1) == (budget == 5), info
    assert info["smoothing"]["moved_m_p50_p99"][1] <= 0.01 + 1e-6, info["smoothing"]
    w = np.asarray(web.vertices)
    assert np.abs(w.max(axis=0) - [1.0, 0.5, 0.75]).max() < 0.015 and np.abs(w.min(axis=0) + [1.0, 0.5, 0.75]).max() < 0.015, (w.min(0), w.max(0))
    assert plane_err(web).mean() < 0.6 * plane_err(box).mean(), (plane_err(web).mean(), plane_err(box).mean())  # bumps flattened
    corner = np.linalg.norm(w - [1.0, 0.5, 0.75], axis=1).min()
    assert corner < 0.015, corner  # the corner was kept, not rounded off
    assert web.has_vertex_colors() and np.allclose(np.asarray(web.vertex_colors).mean(axis=0), [0.2, 0.5, 0.8], atol=0.01)

with tempfile.TemporaryDirectory() as tmp:
    truth_box = np.asarray(box.sample_points_uniformly(200_000).points)
    report = write_web_glb(dirty, truth_box, Path(tmp) / "web.glb", target_tris=12_000, hole_m=0.2)
    assert report["bytes"] == (Path(tmp) / "web.glb").stat().st_size > 0 and report["triangles_in"] == len(dirty.triangles)
    assert report["agreement_with_pointcloud"]["tol_0.01"]["mesh_within_tol_of_cloud"] > 0.98, report["agreement_with_pointcloud"]
    import trimesh
    glb = trimesh.load(Path(tmp) / "web.glb", force="mesh")
    assert len(glb.faces) == report["triangles"] and glb.visual.vertex_colors[:, :3].mean(axis=0)[2] > 190, glb.visual.vertex_colors[:3]
print("test_collision_mesh: web glb ok", json.dumps({k: info[k] for k in ("triangles_in", "triangles", "hole_triangles_added", "decimation_chunks")}))
