"""Self-check for the LiDAR cleanup votes in spatial/service/worker.py (fog with an absolute tolerance,
hidden-behind-surface votes, DA3 far contradiction) and for spatial/service/wall_fill.py (synthetic wall
fill: an unseen hole is painted, a seen-through doorway stays open).
  python -I local/test_fog_fill.py                              (numpy only: the votes)
  /mnt/models/venv/bin/python -I local/test_fog_fill.py         (with OpenCV and scipy: the wall fill too)
"""
import ast
import math
import os
import sys
from pathlib import Path

import numpy as np

SERVICE = Path(__file__).resolve().parents[1] / "spatial" / "service"
WANTED = {"free_space_votes", "nearest_depth", "lidar_fog", "behind_votes", "far_contradicted"}


def worker_functions():
    """The numpy helpers, read from worker.py without importing it (it needs torch)."""
    nodes = [node for node in ast.parse((SERVICE / "worker.py").read_text(encoding="utf-8")).body
             if (isinstance(node, ast.FunctionDef) and node.name in WANTED)
             or (isinstance(node, ast.Assign) and any(getattr(t, "id", "").startswith("TRANSIENT_") for t in node.targets))]
    scope = {"np": np, "os": os, "math": math}
    exec(compile(ast.Module(ast.parse("from __future__ import annotations").body + nodes, []), "worker.py", "exec"), scope)
    assert WANTED <= set(scope), WANTED - set(scope)
    return scope


def room():
    """Four cameras 0.2 m apart looking along +Z at a wall 3 m away: depth maps, world-to-camera, K."""
    intrinsic = np.array([[50.0, 0, 32], [0, 50.0, 24], [0, 0, 1]])
    extrinsics = [np.hstack([np.eye(3), [[-x], [0.0], [0.0]]]) for x in (0.0, 0.2, 0.4, 0.6)]
    return [np.full((48, 64), 3.0, np.float32) for _ in extrinsics], extrinsics, [intrinsic] * 4


def test_votes():
    w = worker_functions()
    depths, extrinsics, intrinsics = room()
    points = np.array([[0.3, 0, 3.0],   # on the wall
                       [0.3, 0, 1.5],   # mid-air
                       [0.3, 0, 2.8],   # 20 cm in front of the wall: inside a 10% tolerance at 3 m
                       [0.3, 0, 3.5]])  # behind the wall
    relative, _ = w["lidar_fog"](points, depths, extrinsics, intrinsics, 0.1, 3)
    assert relative.tolist() == [False, True, False, False], relative
    absolute, per_view = w["lidar_fog"](points, depths, extrinsics, intrinsics, 0.1, 3, floor=0.03, cap=0.10)
    assert absolute.tolist() == [False, True, True, False], absolute
    assert per_view == [2, 2, 2, 2], per_view

    behind, contra, unmeasured = w["behind_votes"](points, depths, extrinsics, intrinsics, 0.15)
    assert behind.tolist() == [0, 0, 0, 4] and contra.tolist() == [4, 4, 4, 0] and not unmeasured.any()
    holes = [np.zeros_like(d) for d in depths]  # no depth anywhere: no evidence, nothing is "behind"
    behind, contra, unmeasured = w["behind_votes"](points, holes, extrinsics, intrinsics, 0.15)
    assert not behind.any() and not contra.any() and unmeasured.tolist() == [4, 4, 4, 4]
    assert not w["lidar_fog"](points, holes, extrinsics, intrinsics, 0.1, 3, floor=0.03, cap=0.10)[0].any()

    # View 0's far depth put a point at 2 m where the other three views measured the wall at 3 m.
    worlds = [np.array([[0.3, 0, 2.0], [0.3, 0, 3.0]])] + [np.zeros((0, 3))] * 3
    bad = w["far_contradicted"](worlds, depths, extrinsics, intrinsics)
    assert bad[0].tolist() == [True, False] and all(len(b) == 0 for b in bad[1:])


def test_floor_fill():
    sys.path.insert(0, str(SERVICE))
    import wall_fill

    # A 4 x 3 m floor at y = 0 with an unseen 0.6 m hole, a stairwell the LiDAR saw down through, and nothing beyond its edge.
    x, z = np.meshgrid(np.arange(0, 4, 0.02) + 0.01, np.arange(0, 3, 0.02) + 0.01)
    x, z = x.ravel(), z.ravel()
    hole = (x > 1.0) & (x < 1.6) & (z > 1.0) & (z < 1.6)
    stairs = (x > 2.5) & (x < 3.1) & (z > 1.0) & (z < 1.6)
    means = np.column_stack([x, np.zeros_like(x), z])[~hole & ~stairs]
    rgb = np.tile([120.0, 100.0, 80.0], (len(means), 1))
    in_stairs = lambda p: (p[:, 0] > 2.5) & (p[:, 0] < 3.1) & (p[:, 2] > 1.0) & (p[:, 2] < 1.6)
    points, colors, quats, report = wall_fill.fill_floor(means, rgb, 0.0, in_stairs)
    assert report["synthetic"] and 0.2 < report["filled_m2"] < 0.40 and report["skipped_open_m2"] > 0.2, report  # the 0.36 m2 hole
    assert len(points) == len(colors) == len(quats) == report["points"] and np.allclose(points[:, 1], -wall_fill.BEHIND_M)
    assert ((points[:, 0] > 0.95) & (points[:, 0] < 1.65) & (points[:, 2] > 0.95) & (points[:, 2] < 1.65)).all(), "only the hole is filled"
    assert np.abs(colors.astype(float) - [120, 100, 80]).max() <= 6  # the floor's own colour
    assert points[:, 0].min() > 0 and points[:, 0].max() < 4 and points[:, 2].max() < 3  # the scanned outline does not grow
    # confirmed-only: the sensor measured a surface over the left half of the hole only
    sx, sz = [g.ravel() for g in np.meshgrid(np.arange(1.0, 1.26, 0.01), np.arange(1.0, 1.6, 0.01))]
    half, _, _, report = wall_fill.fill_floor(means, rgb, 0.0, in_stairs, surface=np.column_stack([sx, np.zeros_like(sx), sz]))
    assert len(half) and half[:, 0].max() < 1.3 and report["unconfirmed_m2"] > 0.1, report
    # head-on coverage: a disc lying in the plane covers far more of it than the same disc standing on edge
    cov = wall_fill.covariances([[0.05, 0.05, 0.005]] * 2, [[1, 0, 0, 0], [0.5**0.5, 0.5**0.5, 0, 0]])
    flat, edge = wall_fill.footprint(cov, np.array([1.0, 0, 0]), np.array([0, 1.0, 0]))
    assert abs(flat - 0.075) < 1e-6 and flat > 3 * edge, (flat, edge)


def test_wall_fill():
    sys.path.insert(0, str(SERVICE))
    import wall_fill

    # A 4 x 2.6 m wall at z = 2 with an unseen 0.6 m hole and a doorway the LiDAR saw through.
    x, y = np.meshgrid(np.arange(0, 4, 0.02) + 0.01, np.arange(0, 2.6, 0.02) + 0.01)
    x, y = x.ravel(), y.ravel()
    hole = (x > 1.0) & (x < 1.6) & (y > 1.0) & (y < 1.6)
    door = (x > 3.0) & (x < 3.5) & (y < 2.0)
    means = np.column_stack([x, y, np.full_like(x, 2.0)])[~hole & ~door]
    rgb = np.tile([200.0, 180.0, 160.0], (len(means), 1))
    in_door = lambda p: (p[:, 0] > 3.0) & (p[:, 0] < 3.5) & (p[:, 1] < 2.0)
    points, colors, quats, report = wall_fill.fill(means, rgb, in_door, floor=0.0)
    assert report["synthetic"] is True and "not a generative model" in report["method"] and report["planes"] >= 1, report
    in_hole = (points[:, 0] > 1.0) & (points[:, 0] < 1.6) & (points[:, 1] > 1.0) & (points[:, 1] < 1.6)
    assert 0.8 * 900 < in_hole.sum() <= 1.1 * 900, in_hole.sum()  # 0.36 m2 of 2 cm pixels
    assert not in_door(points).any() and report["skipped_open_m2"] > 0.9, report
    assert np.abs(points[:, 2] - 2.0).max() < 0.03  # on the observed wall plane
    assert np.abs(colors[in_hole].astype(float) - [200, 180, 160]).max() < 12  # the wall's own paint
    # Photo walls: shape from the LiDAR cloud, colour from the photo that sees each cell. One camera 2 m in front
    # of the wall; its photo is red on the image's right half and green on the left.
    surface = np.column_stack([x, y, np.full_like(x, 2.0)])[~door]  # the sensor measured the hole's wall, not the doorway
    cam = np.array([[-1.0, 0, 0, 2.0], [0, -1.0, 0, 1.3], [0, 0, 1.0, 0.0]])  # x right, y down, z forward (+Z world)
    k = np.array([[150.0, 0, 320], [0, 150.0, 240], [0, 0, 1]])
    picture = np.zeros((480, 640, 3), np.float32)
    picture[:, 320:], picture[:, :320] = [1, 0, 0], [0, 1, 0]
    wp, wc, wq, band, rep = wall_fill.photo_walls(means, np.ones(len(means), bool), surface, 0.0, [cam], [k], [np.full((480, 640), 2.0, np.float32)],
                                                 [k], lambda view: picture, (480, 640), step=1)
    assert rep["synthetic"] is False and rep["planes"] >= 1 and rep["views_used"] == 1 and band.mean() > 0.95, rep
    inner = (wp[:, 0] > 3.07) & (wp[:, 0] < 3.43) & (wp[:, 1] < 1.93)  # a cell reaches ~5 cm past the last measured point
    assert np.abs(wp[:, 2] - 2.0).max() < 0.03 and not inner.any(), "on the wall plane, none in the doorway"
    assert ((wp[:, 0] > 1.05) & (wp[:, 0] < 1.55) & (wp[:, 1] > 1.05) & (wp[:, 1] < 1.55)).sum() > 800, "the measured hole is covered"
    left, right = wc[wp[:, 0] < 1.8].astype(int), wc[wp[:, 0] > 2.2].astype(int)  # world x < 2 is the image's right half
    assert (left[:, 0] > 240).mean() > 0.99 and (right[:, 1] > 240).mean() > 0.99, "each cell takes the colour of its own pixel"
    # Disc normal (local z) is the wall normal; the frame is a proper rotation.
    from scipy.spatial.transform import Rotation

    w_, x_, y_, z_ = quats[0]
    frame = Rotation.from_quat([x_, y_, z_, w_]).as_matrix()
    assert abs(abs(frame[:, 2] @ [0, 0, 1]) - 1) < 1e-5 and abs(np.linalg.det(frame) - 1) < 1e-5, frame
    # No seen-through evidence: the doorway is within reach of the wall, so it is painted (and reported).
    closed = wall_fill.fill(means, rgb, None, floor=0.0)[3]
    assert closed["skipped_open_m2"] == 0 and closed["filled_m2"] > report["filled_m2"]


if __name__ == "__main__":
    test_votes()
    try:
        import cv2  # noqa: F401
        import scipy  # noqa: F401
    except ImportError:
        print("skip wall fill: OpenCV or scipy not installed (run in the container's models venv)")
    else:
        test_wall_fill()
        test_floor_fill()
    print("fog and wall fill ok")
