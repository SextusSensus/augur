"""Self-check for spatial/service/world_clean.py on a synthetic 4 x 2.5 x 4 m room: which Gaussians go
(air, hidden behind a wall, a streak) and which stay (on the wall, near it), plane snapping, spike and
frayed-border cleanup, piece removal, the dense cloud's source order and the wall-fill squares.
Needs Open3D (the container's models venv):
  CUDA_VISIBLE_DEVICES= /mnt/models/venv/bin/python -I local/test_world_clean.py
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spatial" / "service"))
import open3d as o3d  # noqa: E402
import world_clean as wc  # noqa: E402


def grid(origin, du, dv, nu, nv, noise=0.0, axis=None, seed=0):
    """A triangulated (nu+1) x (nv+1) grid; `noise` metres of jitter along `axis` (a unit vector)."""
    i, j = np.meshgrid(np.arange(nu + 1), np.arange(nv + 1), indexing="ij")
    v = np.asarray(origin, float) + i.reshape(-1, 1) * np.asarray(du, float) + j.reshape(-1, 1) * np.asarray(dv, float)
    if noise:
        v += np.random.default_rng(seed).uniform(-noise, noise, (len(v), 1)) * np.asarray(axis, float)
    k = lambda a, b: a * (nv + 1) + b
    t = [(k(a, b), k(a + 1, b), k(a + 1, b + 1)) for a in range(nu) for b in range(nv)]
    t += [(k(a, b), k(a + 1, b + 1), k(a, b + 1)) for a in range(nu) for b in range(nv)]
    return o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(v), o3d.utility.Vector3iVector(np.array(t, np.int32)))


def look(yaw, centre=(0.0, 1.2, 0.0)):
    """OpenCV world-to-camera (3x4) at `centre` looking along (cos yaw, 0, sin yaw), +Y world up."""
    f = np.array([math.cos(yaw), 0.0, math.sin(yaw)])
    down = np.array([0.0, -1.0, 0.0])
    r = np.stack([np.cross(down, f), down, f])
    return np.column_stack([r, -r @ np.asarray(centre)])


def test_splat_rules():
    room = o3d.geometry.TriangleMesh.create_box(4, 2.5, 4).translate((-2, 0, -2))
    scene = o3d.t.geometry.RaycastingScene()
    scene.add_triangles(o3d.t.geometry.TriangleMesh.from_legacy(room))
    k = np.array([[50.0, 0, 80], [0, 50.0, 60], [0, 0, 1]])  # 116 deg wide: three of the eight cameras see each point
    cameras = [look(a) for a in np.radians(np.arange(0, 360, 45))]
    names = ["wall", "air", "hidden", "streak", "near_wall_disc"]
    means = np.array([[1.99, 1.2, 0.0], [1.0, 1.2, 0.0], [3.0, 1.2, 0.0], [1.93, 1.2, 0.0], [1.93, 1.0, 0.0]], np.float32)
    scales = np.array([[0.02, 0.02, 0.003], [0.03, 0.03, 0.03], [0.03, 0.03, 0.03], [0.2, 0.01, 0.005], [0.02, 0.02, 0.005]])
    counts = wc.surface_votes(means, scene, cameras, [k] * len(cameras), (120, 160), scale=1.0)
    off = scene.compute_distance(o3d.core.Tensor(means)).numpy()
    rules = wc.splat_rules(off, counts, scales, np.full(len(means), 0.9))
    got = {name: [n for n, m in zip(names, rules[name]) if m] for name in rules}
    assert got == {"air": ["air"], "streak": ["streak"]}, (got, counts.T.tolist(), off.round(3))  # behind the wall: kept
    # Best viewing angle: the wall point is seen head-on by the camera facing it; a point with no normal is never scored.
    normals = np.full((len(means), 3), np.nan, np.float32)
    normals[0] = [-1, 0, 0]
    _, best = wc.surface_votes(means, scene, cameras, [k] * len(cameras), (120, 160), scale=1.0, normals=normals)
    assert best[0] > 0.99 and (best[1:] == -1).all(), best
    # Only in front of the wall from 1 view (fewer than MIN_VOTES): no evidence, stays.
    one = wc.surface_votes(means[1:2], scene, cameras[:1], [k], (120, 160), scale=1.0)
    assert not wc.splat_rules(off[1:2], one, scales[1:2], np.ones(1))["air"].any()


def test_snap_planes():
    floor = grid((-2, 0, -2), (0, 0, 0.02), (0.02, 0, 0), 200, 200, noise=0.005, axis=(0, 1, 0))  # wound to face up, like a TSDF floor
    wall = grid((2, 0, -2), (0, 0, 0.02), (0, 0.02, 0), 200, 125, noise=0.005, axis=(1, 0, 0), seed=1)
    mesh = floor + wall
    report, planes, owner = wc.snap_planes(mesh, floor_y=0.0)
    assert len(planes) == report["floors"] + report["ceilings"] + report["walls"] and len(owner) == len(mesh.vertices)
    v = np.asarray(mesh.vertices)
    on_floor, on_wall = slice(0, 201 * 201), slice(201 * 201, None)
    assert report["floors"] == 1 and report["walls"] >= 1, report
    assert np.ptp(v[on_floor, 1]) < 1e-6 and abs(v[on_floor, 1].mean()) < 0.002  # flat, where the floor was
    inner = v[on_wall][(v[on_wall, 1] > 0.05) & (np.abs(v[on_wall, 2]) < 1.9)]
    assert np.ptp(inner[:, 0]) < 1e-6 and abs(inner[:, 0].mean() - 2) < 0.002, np.ptp(inner[:, 0])
    assert report["move_m_p50_p99"][1] <= wc.SNAP_M


def test_plane_rules():
    """A wall (x = 2) with a sign standing 5 cm out and a door gap, and a floor. Removed: a spot in front of
    the bare wall, one inside the wall. Kept: one in front of the sign, one behind the door gap, one on the
    wall; the one under the floor only when floor reflections are not kept."""
    floor = grid((-2, 0, -2), (0, 0, 0.02), (0.02, 0, 0), 200, 200)
    wall = grid((2, 0, -2), (0, 0, 0.02), (0, 0.02, 0), 200, 125)
    v = np.asarray(wall.vertices)
    door = (v[:, 2] > -1.5) & (v[:, 2] < -1.0) & (v[:, 1] < 2.0)
    wall.remove_vertices_by_mask(door)
    sign = grid((1.95, 1.0, 0.5), (0, 0, 0.02), (0, 0.02, 0), 25, 25)
    mesh = floor + wall + sign
    _, planes, owner = wc.snap_planes(mesh, floor_y=0.0)
    centres = np.array([[0.0, 1.2, 0.0], [-1.0, 1.2, 1.0], [0.5, 1.2, -1.0]])
    maps = wc.plane_maps(np.asarray(mesh.vertices), planes, owner, centres)
    walls = [p for p in planes if p["kind"] == "wall"]
    assert walls and all(p["normal"][0] < -0.99 for p in walls), [p["normal"] for p in walls]  # turned toward the cameras
    names = ["spot", "before_sign", "inside", "behind_door", "under_floor", "on_wall"]
    means = np.array([[1.95, 2.0, -0.3], [1.92, 1.25, 0.75], [2.1, 2.0, 0.0], [2.1, 1.0, -1.25], [0.0, -0.1, 0.0], [1.995, 1.0, 0.0]])
    scene = o3d.t.geometry.RaycastingScene()
    scene.add_triangles(o3d.t.geometry.TriangleMesh.from_legacy(mesh))
    off = scene.compute_distance(o3d.core.Tensor(means.astype(np.float32))).numpy().astype(np.float64)
    for keep_floor, want_inside in ((True, ["inside"]), (False, ["inside", "under_floor"])):
        rules, under = wc.plane_rules(means, off, planes, maps, floor_reflections=keep_floor)
        got = {k: [n for n, m in zip(names, rules[k]) if m] for k in rules}
        assert got == {"spot": ["spot"], "inside": want_inside}, (keep_floor, got, off.round(3))
        assert [n for n, m in zip(names, under) if m] == ["under_floor"]


def test_edge_on():
    """On a ceiling: a dark Gaussian only ever seen edge-on goes; a bright edge-on one, a dark one seen
    head-on (a real mark) and the well-seen surface stay."""
    ceiling = grid((-2, 2.5, -2), (0.02, 0, 0), (0, 0, 0.02), 200, 200)  # wound to face down
    _, planes, owner = wc.snap_planes(ceiling, floor_y=0.0)
    maps = wc.plane_maps(np.asarray(ceiling.vertices), planes, owner, np.array([[0.0, 1.2, 0.0]]))
    assert [p["kind"] for p in planes] == ["ceiling"], [p["kind"] for p in planes]
    rng = np.random.default_rng(0)
    good = np.column_stack([rng.uniform(-0.3, 0.3, 40), np.full(40, 2.5), rng.uniform(-0.3, 0.3, 40)])
    means = np.vstack([good, [[0.0, 2.5, 0.0], [0.05, 2.5, 0.05], [0.1, 2.5, -0.1]]])
    luminance = np.r_[np.full(40, 0.8), 0.2, 0.8, 0.2]
    best = np.r_[np.full(40, 0.9), 0.2, 0.2, 0.9]
    assert np.isfinite(wc.plane_normals(means, planes, maps)).all()
    out = wc.edge_on_rule(means, luminance, best, planes, maps)
    assert out.tolist() == [False] * 40 + [True, False, False], np.flatnonzero(out)


def test_ceiling_overlay():
    """Two ceilings over a 4 x 4 m room: 2.5 m where z < 1, 3.0 m where z >= 1 (each meshed only there).
    The x < 0 half was seen well (fill stays off), the x >= 0 half only edge-on (filled just under its own
    ceiling), and a strip the LiDAR saw up through stays open."""
    floor = np.array([[x, 0.0, z] for x in np.arange(-2, 2, 0.05) for z in np.arange(-2, 2, 0.05)])
    low = [p for p in floor if p[2] < 1]
    high = [p for p in floor if p[2] >= 1]
    ceilings = [{"kind": "ceiling", "point": np.array([0.0, h, 0.0]), "normal": -wc.UP, "u": np.array([1.0, 0, 0]), "w": np.array([0, 0, 1.0])}
                for h in (2.5, 3.0)]
    vertices = [np.array(low) + [0, 2.5, 0], np.array(high) + [0, 3.0, 0]]
    xs, zs = np.meshgrid(np.arange(-2, 2, 0.02), np.arange(-2, 2, 0.02))
    g = np.column_stack([xs.ravel(), np.where(zs.ravel() < 1, 2.5, 3.0), zs.ravel()])
    best = np.where(g[:, 0] < 0, 0.9, 0.2)
    rgb = np.full((len(g), 3), 180.0)
    strip = lambda p: (p[:, 0] > 1.2) & (p[:, 0] < 1.6)
    p, c, q, report = wc.ceiling_overlay(g, rgb, np.ones(len(g)), np.full(len(g), 0.01), best, ceilings, vertices, floor, strip)
    assert len(p) == report["points"] and p[:, 0].min() > -0.05, report  # nothing over the well-seen half
    assert abs(report["filled_m2"] - (8.0 - 1.6)) < 0.6 and report["open_m2"] > 1.2, report  # the edge-on half, minus the open strip
    assert np.allclose(p[p[:, 2] < 0.9, 1], 2.5 - wc.CEILING_OFFSET_M) and np.allclose(p[p[:, 2] > 1.1, 1], 3.0 - wc.CEILING_OFFSET_M)
    assert np.abs(c.astype(int) - 180).max() <= 3 and len(q) == len(p)


def test_spikes_border_pieces():
    mesh = grid((0, 0, 0), (0.02, 0, 0), (0, 0, 0.02), 50, 50)
    v = np.asarray(mesh.vertices).copy()
    middle = 25 * 51 + 25
    v[middle, 1] = 0.1  # a 10 cm spike on a flat sheet
    mesh.vertices = o3d.utility.Vector3dVector(v)
    assert wc.flatten_spikes(mesh) == 1 and abs(np.asarray(mesh.vertices)[middle, 1]) < 0.01
    # An ear: one triangle hanging off the border by one edge.
    n = len(mesh.vertices)
    mesh.vertices.extend(o3d.utility.Vector3dVector(np.array([[0.01, 0.0, -0.02]])))
    mesh.triangles.extend(o3d.utility.Vector3iVector(np.array([[0, n, 51]], np.int32)))  # on border edge 0-51
    tris = len(mesh.triangles)
    border = wc.trim_border(mesh)
    # The ear goes (its tip vertex is gone); a grid corner also hangs by two open edges and may lose a cell.
    assert 1 <= border["loose_triangles_removed"] <= 6 and len(mesh.triangles) >= tris - 6, border
    assert not np.isclose(np.asarray(mesh.vertices), [0.01, 0.0, -0.02]).all(axis=1).any()
    # A crumb (under 0.05 m²) and a piece the LiDAR saw through both go; the sheet stays.
    crumb = grid((5, 1, 5), (0.02, 0, 0), (0, 0, 0.02), 5, 5)
    ghost = grid((8, 1, 8), (0.02, 0, 0), (0, 0, 0.02), 30, 30)
    mesh = mesh + crumb + ghost
    report = wc.drop_pieces(mesh, see_through=lambda p: p[:, 0] > 7)
    assert report["small_pieces"] == 1 and report["see_through_pieces"] == 1, report
    assert np.asarray(mesh.vertices)[:, 0].max() < 1.1


def test_islands():
    """Off the floor and 15 cm from every big surface: gone. On the floor, or by a wall: kept."""
    floor = grid((-2, 0, -2), (0, 0, 0.02), (0.02, 0, 0), 150, 150)  # 9 m2
    wall = grid((1.0, 0, -2), (0, 0, 0.02), (0, 0.02, 0), 150, 100)  # 6 m2 at x = 1
    floating = grid((-1.0, 1.2, -1.0), (0.02, 0, 0), (0, 0, 0.02), 10, 10)
    box_top = grid((-1.5, 0.0, 0.5), (0.02, 0, 0), (0, 0, 0.02), 10, 10)  # lies on the floor
    sign = grid((0.92, 1.4, 0.0), (0, 0, 0.02), (0, 0.02, 0), 10, 10)  # 8 cm off the wall
    mesh = floor + wall + floating + box_top + sign
    report = wc.drop_islands(mesh, floor_y=0.0)
    v = np.asarray(mesh.vertices)
    assert report["islands"] == 1, report
    assert not ((np.abs(v[:, 1] - 1.2) < 1e-6) & (v[:, 0] < 0)).any()  # the floating piece is gone
    assert ((np.abs(v[:, 0] - 0.92) < 1e-6) & (v[:, 1] > 1.3)).any()  # the sign stays


def test_points_and_squares():
    a = (np.array([[0.0, 0, 0], [1.0, 0, 0]]), np.zeros((2, 3), np.uint8), 0)
    b = (np.array([[0.001, 0, 0], [2.0, 0, 0]]), np.full((2, 3), 9, np.uint8), 2)  # first one shares a cell with LiDAR
    p, c, s = wc.dense_points([a, b])
    assert len(p) == 3 and sorted(s.tolist()) == [0, 0, 2] and np.allclose(p[s == 0][:, 0].min(), 0.0)
    many = np.random.default_rng(0).uniform(0, 1, (5000, 3))
    wp, _, ws, voxel = wc.web_points(many, np.zeros((5000, 3), np.uint8), np.repeat([0, 2], 2500), cap=1000)
    assert len(wp) <= 1000 and voxel > wc.POINT_VOXEL_M and (ws == 0).mean() > 0.5  # measurements keep their cells
    sq = wc.wall_squares(np.zeros((1, 3)), np.full((1, 3), 255), np.array([[1.0, 0, 0, 0]]), 0.02)
    v = np.asarray(sq.vertices)
    assert len(sq.triangles) == 2 and np.allclose(np.abs(v[:, :2]), 0.01) and np.allclose(v[:, 2], 0)


if __name__ == "__main__":
    test_splat_rules()
    test_snap_planes()
    test_plane_rules()
    test_edge_on()
    test_ceiling_overlay()
    test_spikes_border_pieces()
    test_islands()
    test_points_and_squares()
    print("world_clean ok")
