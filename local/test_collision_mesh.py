"""Self-check for spatial/service/collision_mesh.py on a synthetic box room (floor + 4 walls, no
ceiling), meshed through the point-cloud path. Needs open3d + scipy (the container venv):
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
from collision_mesh import build, floor_plane, lidar_views  # noqa: E402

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
