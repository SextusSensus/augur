"""Self-check for spatial/service/robot_sim.py: Augur <-> MuJoCo frame round trip, the heightfield of a
synthetic room (box obstacle kept, lintel and ceiling above the robot dropped), and, where MuJoCo and
the robot assets exist (the container), the heightfield's orientation in MuJoCo (rays), spawning on
the floor, a short K1 rollout on flat ground that must not fall and the rollout.json schema.
  python -I local/test_robot_sim.py                     (numpy only: the frame and heightfield parts)
  CUDA_VISIBLE_DEVICES= /mnt/models/venv/bin/python -I local/test_robot_sim.py   (everything)
"""
import json
import math
import os
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spatial" / "service"))
import robot_sim as rs  # noqa: E402

FLOOR = -1.2  # ARKit-like: origin at phone height, +Y up


def room(step=0.01):
    """Augur-frame points: a 4 x 3 m floor, a 0.4 x 0.4 x 0.3 m box centred at x=1, z=-0.5, a lintel
    slab 2.0-2.1 m above the floor and a ceiling at 2.6 m."""
    g = lambda a, b: np.arange(a, b + 1e-9, step)
    floor = np.stack(np.meshgrid(g(-2, 2), [FLOOR], g(-1.5, 1.5)), -1).reshape(-1, 3)
    box = np.stack(np.meshgrid(g(0.8, 1.2), [FLOOR + 0.3], g(-0.7, -0.3)), -1).reshape(-1, 3)
    lintel = np.stack(np.meshgrid(g(-1.5, -1.0), g(FLOOR + 2.0, FLOOR + 2.1), g(-1.5, 1.5)), -1).reshape(-1, 3)
    ceiling = np.stack(np.meshgrid(g(-2, 2), [FLOOR + 2.6], g(-1.5, 1.5)), -1).reshape(-1, 3)
    return np.concatenate([floor, box, lintel, ceiling])


def cell_at(heights, x0, y0, augur_x, augur_z):
    mj = rs.to_mj([augur_x, 0.0, augur_z], 0.0)
    return heights[int(round((mj[1] - y0) / rs.CELL_M)), int(round((mj[0] - x0) / rs.CELL_M))]


def test_frames():
    rng = np.random.default_rng(0)
    p = rng.normal(size=(50, 3))
    assert np.allclose(rs.to_augur(rs.to_mj(p, FLOOR), FLOOR), p)
    assert np.allclose(rs.to_mj([0, FLOOR, 0], FLOOR), [0, 0, 0])  # the floor is z = 0
    assert np.allclose(rs.to_mj([0, FLOOR + 1, 0], FLOOR), [0, 0, 1])  # Augur up is MuJoCo up
    # The quaternion of the frame change rotates vectors like to_mj does (minus the floor offset).
    v = rng.normal(size=3)
    q = rs.Q_TO_MJ
    rotated = rs.qmul(rs.qmul(q, np.r_[0, v]), q * [1, -1, -1, -1])[1:]
    assert np.allclose(rotated, rs.to_mj(v, 0.0))
    # A body yawed by a in MuJoCo is yawed by a about Augur +Y: its +X axis goes to (cos a, 0, -sin a).
    a = 0.7
    xyzw = rs.quat_to_augur_xyzw(rs.yaw_quat(a))
    w, x, y, z = xyzw[3], *xyzw[:3]
    assert np.allclose(rs._rot([w, x, y, z]) @ [1, 0, 0], [math.cos(a), 0, -math.sin(a)])
    assert np.isclose(np.linalg.norm(xyzw), 1)


def test_heightfield():
    heights, x0, y0 = rs.heightfield(room(), FLOOR, top_m=1.2)
    assert abs(cell_at(heights, x0, y0, 1.0, -0.5) - 0.3) < 0.02  # the box
    assert abs(cell_at(heights, x0, y0, -1.25, 0.0)) < 0.02  # under the lintel: open
    assert abs(cell_at(heights, x0, y0, 0.0, 0.0)) < 0.02  # floor; the ceiling is gone
    assert heights.max() < 0.35
    # A lone floater is dropped (fewer than min_hits points in its cell).
    pts = np.concatenate([room(), [[0.0, FLOOR + 0.8, 0.0]]])
    heights, x0, y0 = rs.heightfield(pts, FLOOR, top_m=1.2)
    assert abs(cell_at(heights, x0, y0, 0.0, 0.0)) < 0.02
    # build_grid, a floor 6 cm over the fitted plane: a 30 cm capture hole in it is floor at that height (no drop
    # there); a 1.2 m hole (wider than HOLE_M) is not levelled: it stays a 6 cm drop to floor_h, and unknown.
    pts = room()
    low = pts[:, 1] < FLOOR + 0.01
    pts[low, 1] += 0.06
    small = low & (np.abs(pts[:, 0]) < 0.15) & (np.abs(pts[:, 2]) < 0.15)
    wide = low & (np.abs(pts[:, 0] + 1.0) < 0.6) & (np.abs(pts[:, 2]) < 0.6)
    g = rs.build_grid(pts[~(small | wide)], FLOOR, top_m=1.2)
    at = lambda key, x, z: cell_at(g[key], g["x0"], g["y0"], x, z)
    assert abs(at("heights", 0.0, 0.0) - 0.06) < 0.01 and at("filled", 0.0, 0.0) and at("known", 0.0, 0.0) and not at("seen", 0.0, 0.0)
    assert abs(at("heights", -1.0, 0.0)) < 0.01 and not at("filled", -1.0, 0.0) and not at("known", -1.0, 0.0)
    # A hole whose only captured floor is farther than HOLE_M (in the middle of a 2 x 2 m platform 30 cm high)
    # is known (the closing) but stays unfilled, at floor_h.
    g2 = lambda a, b: np.arange(a, b + 1e-9, 0.01)
    pts = np.concatenate([room(), np.stack(np.meshgrid(g2(-1, 1), [FLOOR + 0.3], g2(-1, 1)), -1).reshape(-1, 3)])
    g = rs.build_grid(pts[~((np.abs(pts[:, 0]) < 0.15) & (np.abs(pts[:, 2]) < 0.15))], FLOOR, top_m=1.2)
    assert at("known", 0.0, 0.0) and not at("filled", 0.0, 0.0) and abs(at("heights", 0.0, 0.0)) < 0.01
    # walked_floor: a 1 m hole (too wide for the closing) on the person's track is floor at the captured floor's
    # height (within HOLE_M of it) and known; off the track it stays at floor_h.
    pts = room()
    low = pts[:, 1] < FLOOR + 0.01
    pts[low, 1] += 0.06
    g = rs.build_grid(pts[~(low & (np.abs(pts[:, 0]) < 0.5) & (np.abs(pts[:, 2]) < 0.5))], FLOOR, top_m=1.2)
    assert not at("filled", 0.0, 0.0) and not at("known", 0.0, 0.0) and abs(at("heights", 0.0, 0.0)) < 0.01
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "walk_path.json").write_text(json.dumps({"position": [[x, FLOOR + 1.4, 0.0] for x in np.arange(-1.5, 1.51, 0.1)]}))
        g = rs.walked_floor(Path(tmp), {**g, "provenance": {}})
    assert abs(at("heights", 0.0, 0.0) - 0.06) < 0.01 and at("filled", 0.0, 0.0) and at("known", 0.0, 0.0)


def test_terrain():
    """Spawn clearing and the terrain lookups the fall and collision rules use."""
    heights, x0, y0 = rs.heightfield(room(), FLOOR, top_m=1.2)
    bx, by, _ = rs.to_mj([1.0, FLOOR, -0.5], FLOOR)  # the box centre
    assert abs(rs.terrain_z(heights, x0, y0, bx, by, radius=0.0) - 0.3) < 0.02
    assert rs.terrain_z(heights, x0, y0, -50.0, -50.0) == 0.0 and rs.relief(heights, x0, y0, -50.0, -50.0) == 0.0
    assert rs.relief(heights, x0, y0, bx + 0.2, by) > rs.STEP_M  # the box edge is a step
    assert rs.relief(heights, x0, y0, 0.0, 0.0) < 0.02  # open floor is not
    assert np.allclose(rs.clear_spawn(heights, x0, y0, 0.0, 0.0), 0.0, atol=1e-9)  # open floor: spawn where asked
    sx, sy = rs.clear_spawn(heights, x0, y0, bx, by)  # on the box: nudged off it
    assert 0.5 < math.hypot(sx - bx, sy - by) <= 0.75 and rs.relief(heights, x0, y0, sx, sy, radius=0.35) <= rs.STEP_M
    # A bigger robot needs more room: 0.6 m from the box is clear for 0.35 m, not for 0.65 m (a B2's length).
    near = (bx + 0.25 + 0.6, by)  # the box is 0.5 m wide: 0.6 m from its edge
    assert np.allclose(rs.clear_spawn(heights, x0, y0, *near), near, atol=1e-9)
    far = rs.clear_spawn(heights, x0, y0, *near, radius=0.65)
    assert far[0] > near[0] + 0.04 and rs.relief(heights, x0, y0, *far, radius=0.65) <= rs.STEP_M
    for bad in ((-50.0, 0.0), (0.0, 50.0)):
        try:
            rs.clear_spawn(heights, x0, y0, *bad)
            raise AssertionError("an off-scene spawn must raise")
        except ValueError:
            pass


def test_grid_cache():
    """The scene grid is built once per job and top height, read back after, rebuilt when the geometry changes."""
    calls, real = [], rs.load_points
    rs.load_points = lambda job, out: calls.append(job) or (room(), FLOOR, {"geometry": "scene.ply"})
    try:
        with tempfile.TemporaryDirectory() as tmp:
            job = Path(tmp)
            (job / "scene.ply").write_text("stand-in")
            a = rs.scene_grid(job, job / "out", 1.2)
            b = rs.scene_grid(job, job / "out", 1.2)
            assert len(calls) == 1 and all(np.array_equal(a[k], b[k]) for k in rs.GRID_KEYS)
            assert (a["x0"], a["y0"], a["floor_h"]) == (b["x0"], b["y0"], b["floor_h"])
            assert b["provenance"]["grid_cache"] == "grid7-120cm.npz" and b["provenance"]["geometry"] == "scene.ply"
            rs.scene_grid(job, job / "out", 0.8)  # another robot height: its own grid
            os.utime(job / "scene.ply", ns=(1, 1))  # the geometry changed: rebuilt
            rs.scene_grid(job, job / "out", 1.2)
            assert len(calls) == 3, calls
    finally:
        rs.load_points = real


def desk_room(step=0.01):
    """room() plus a desk: a 1.0 x 0.6 m top 0.70-0.72 m above the floor at x=-0.5, z=0.8, four 4 cm legs."""
    g = lambda a, b: np.arange(a, b + 1e-9, step)
    top = np.stack(np.meshgrid(g(-1.0, 0.0), [FLOOR + 0.70, FLOOR + 0.72], g(0.5, 1.1)), -1).reshape(-1, 3)
    legs = [np.stack(np.meshgrid(g(x, x + 0.04), g(FLOOR + 0.1, FLOOR + 0.7), g(z, z + 0.04)), -1).reshape(-1, 3)
            for x in (-1.0, -0.04) for z in (0.5, 1.06)]
    return np.concatenate([room(), top, *legs])


def test_overhangs():
    """A desk top is an overhang: floor under it in the heightfield, a box from its underside, ceiling 0.7 m.
    The 0.3 m box (nothing under it) stays a solid column; a robot taller than the desk is kept out from
    under it, a shorter one walks under it; unscanned floor beyond a capture hole is not known."""
    grid = rs.build_grid(desk_room(), FLOOR, 1.2)
    h, x0, y0 = grid["heights"], grid["x0"], grid["y0"]
    assert abs(cell_at(h, x0, y0, -0.5, 0.8)) < 0.02  # under the desk: floor
    assert abs(cell_at(grid["ceiling"], x0, y0, -0.5, 0.8) - 0.70) < 0.02
    assert abs(cell_at(h, x0, y0, 1.0, -0.5) - 0.3) < 0.02 and cell_at(grid["ceiling"], x0, y0, 1.0, -0.5) == np.inf  # the box
    assert cell_at(h, x0, y0, -0.98, 0.52) > 0.5  # a leg: column
    boxes = grid["boxes"]
    assert 1 <= len(boxes) <= 40, len(boxes)
    cx, cy, _ = rs.to_mj([-0.5, FLOOR, 0.8], FLOOR)
    over = [b for b in boxes if abs(b[0] - cx) < b[3] and abs(b[1] - cy) < b[4]]
    assert over and abs(over[0][2] - over[0][5] - 0.70) < 0.06 and over[0][2] + over[0][5] >= 0.72 - 1e-6, over
    # Under the desk: blocked for a 1.0 m robot, open for a 0.5 m one (and a spawn there moves out for the tall one).
    start, under = rs.to_mj([-0.5, FLOOR, -0.4], FLOOR)[:2], rs.to_mj([-0.5, FLOOR, 0.8], FLOOR)[:2]
    args = dict(known=grid["known"], ceiling=grid["ceiling"], radius=0.15, snap=0.0)
    assert rs.plan_path(h, x0, y0, start, under, height=1.0, **args) is None
    assert rs.plan_path(h, x0, y0, start, under, height=0.5, **args) is not None
    sx, sy = rs.clear_spawn(h, x0, y0, *under, radius=0.15, known=grid["known"], ceiling=grid["ceiling"], height=1.0)
    assert math.hypot(sx - under[0], sy - under[1]) > 0.3
    assert np.allclose(rs.clear_spawn(h, x0, y0, *under, radius=0.15, known=grid["known"], ceiling=grid["ceiling"], height=0.5), under)
    # Known floor: the scanned room, not the 1 m empty margin round it; a 0.3 m capture hole counts as floor.
    holed = desk_room()
    hx, hz = holed[:, 0], holed[:, 2]
    holed = holed[~((np.abs(hx - 1.5) < 0.15) & (np.abs(hz) < 0.15) & (holed[:, 1] < FLOOR + 0.05))]
    g2 = rs.build_grid(holed, FLOOR, 1.2)
    assert cell_at(g2["known"], g2["x0"], g2["y0"], 1.5, 0.0) and not cell_at(g2["seen"], g2["x0"], g2["y0"], 1.5, 0.0)
    assert not cell_at(g2["known"], g2["x0"], g2["y0"], 2.6, 0.0)  # outside the scan
    far = rs.to_mj([2.6, FLOOR, 0.0], FLOOR)[:2]
    assert rs.plan_path(g2["heights"], g2["x0"], g2["y0"], start, far, known=g2["known"], snap=0.0) is None


def test_floaters():
    """A 20 cm blob of debris in mid-air goes; the floor, the desk on its legs and the big lintel stay."""
    g = lambda a, b: np.arange(a, b + 1e-9, 0.01)
    blob = np.stack(np.meshgrid(g(0.4, 0.6), g(FLOOR + 1.0, FLOOR + 1.2), g(-0.1, 0.1)), -1).reshape(-1, 3)
    pts = np.concatenate([desk_room(), blob])
    kept, report = rs.drop_floaters(pts, FLOOR)
    assert report["floating_blobs_dropped"] >= 1 and report["points_dropped"] >= len(blob), report
    left = kept[(np.abs(kept[:, 0] - 0.5) < 0.15) & (np.abs(kept[:, 2]) < 0.15)]
    assert not ((left[:, 1] > FLOOR + 0.9) & (left[:, 1] < FLOOR + 1.3)).any(), "the blob must be gone"
    assert len(kept) > len(desk_room()) * 0.95  # floor, desk (legs touch the floor), lintel and ceiling stay
    grid = rs.build_grid(kept, FLOOR, 1.2)
    assert abs(cell_at(grid["ceiling"], grid["x0"], grid["y0"], -0.5, 0.8) - 0.70) < 0.02  # the desk is still there


def test_floor_smoothing():
    """Floor scan noise is smoothed away; a 10 cm wide, 5 cm high sill stays."""
    rng = np.random.default_rng(1)
    pts = room()
    floor = pts[:, 1] == FLOOR
    pts[floor, 1] += rng.normal(0, 0.01, floor.sum())
    g = lambda a, b: np.arange(a, b + 1e-9, 0.01)
    sill = np.stack(np.meshgrid(g(-0.05, 0.05), [FLOOR + 0.05], g(-1.5, 1.5)), -1).reshape(-1, 3)
    grid = rs.build_grid(np.concatenate([pts, sill]), FLOOR, 1.2)
    h, x0, y0 = grid["heights"], grid["x0"], grid["y0"]
    raw, _, _ = rs.heightfield(np.concatenate([pts, sill]), FLOOR, 1.2)
    open_floor = (slice(int((-0.5 - y0) / rs.CELL_M), int((0.5 - y0) / rs.CELL_M)), slice(int((-1.5 - x0) / rs.CELL_M), int((-0.5 - x0) / rs.CELL_M)))
    assert h[open_floor].std() < 0.5 * raw[open_floor].std(), (h[open_floor].std(), raw[open_floor].std())
    assert abs(cell_at(h, x0, y0, 0.0, 0.0) - 0.05) < 0.015  # the sill
    # a 5 x 5 cm, 10 cm high scan speck goes; a 20 x 20 cm box of the same height stays
    block = lambda cx, half: np.stack(np.meshgrid(g(cx - half, cx + half), [FLOOR + 0.10], g(-half, half)), -1).reshape(-1, 3)
    grid = rs.build_grid(np.concatenate([pts, block(-1.0, 0.025), block(1.0, 0.10)]), FLOOR, 1.2)
    h, x0, y0 = grid["heights"], grid["x0"], grid["y0"]
    near = lambda x: h[int(-y0 / rs.CELL_M) - 3:int(-y0 / rs.CELL_M) + 4, int((x - x0) / rs.CELL_M) - 3:int((x - x0) / rs.CELL_M) + 4].max()
    assert near(-1.0) < rs.STEP_M <= near(1.0), (near(-1.0), near(1.0))


def test_plan():
    """Go-to: the path goes round the box, a goal inside the box snaps to free floor beside it, a walled-in
    goal has no path, and the steering turns towards the target."""
    heights, x0, y0 = rs.heightfield(room(), FLOOR, top_m=1.2)
    start, goal = rs.to_mj([0.0, FLOOR, -0.5], FLOOR)[:2], rs.to_mj([1.9, FLOOR, -0.5], FLOOR)[:2]
    box = rs.to_mj([1.0, FLOOR, -0.5], FLOOR)[:2]
    path = np.array(rs.plan_path(heights, x0, y0, start, goal))
    assert np.allclose(path[0], start) and np.linalg.norm(path[-1] - goal) < 0.15, path[[0, -1]]
    assert np.abs(path - box).max(axis=1).min() > 0.2 + 0.2, "the path must keep the robot's radius off the box"
    assert np.linalg.norm(np.diff(path, axis=0), axis=1).max() < 0.2  # dense enough for the look-ahead
    edge = rs.to_mj([0.85, FLOOR, -0.5], FLOOR)[:2]  # a click just on the box: stop on free floor beside it
    snapped = rs.plan_path(heights, x0, y0, start, edge)
    assert snapped is not None and 0.2 < np.linalg.norm(snapped[-1] - edge) <= 0.5, snapped
    assert rs.plan_path(heights, x0, y0, start, box) is None  # the middle of it: further than the snap, blocked
    walled = heights.copy()
    c = int(round((goal[0] - 0.6 - x0) / rs.CELL_M))
    walled[:, c:c + 4] = 1.0  # a wall across the whole grid between start and goal
    assert rs.plan_path(walled, x0, y0, start, goal) is None
    assert len(rs.plan_path(None, 0.0, 0.0, start, goal)) == 2  # flat ground: straight there
    vx, wz = rs.steer(np.zeros(2), 0.0, np.array([1.0, 1.0]), 0.5)
    assert vx > 0 and wz > 0  # target ahead-left: forward, turning left (+Z up, yaw 0 = +X)
    assert rs.steer(np.zeros(2), 0.0, np.array([1.0, -1.0]), 0.5)[1] < 0
    assert rs.steer(np.zeros(2), 0.0, np.array([-1.0, 0.1]), 0.5)[0] == 0  # behind: turn on the spot first
    assert abs(rs.root_yaw(rs.yaw_quat(0.7)) - 0.7) < 1e-6


def test_k1_goto():
    """K1 walks to a point 1.5 m ahead and 1 m to the side on flat ground, and stops there standing."""
    if not (rs.ROBOTS_DIR / "booster_deploy").is_dir():
        return
    goal = [2.0, 0.0, -1.5]
    with tempfile.TemporaryDirectory() as tmp:
        out = rs.simulate("k1", Path(tmp), spawn=[0.5, 0.0, -0.5], yaw=0.0, cmd=(0.5, 0.0), seconds=30.0, goal=goal)
        try:
            rs.simulate("go2", Path(tmp) / "x", spawn=[0, 0, 0], goal=goal)
            raise AssertionError("a stand-only robot must refuse a goal")
        except ValueError:
            pass
    g = out["goal"]
    print("k1 go-to:", {k: g[k] for k in ("reached", "reached_at_s", "distance_left_m")}, out["failure_mode"])
    assert g["reached"] and not out["fell"] and out["failure_mode"] == "none", out
    assert math.hypot(out["end_augur"][0] - goal[0], out["end_augur"][2] - goal[2]) < 0.45, out["end_augur"]
    assert out["ended_at_s"] < 30.0 and math.isfinite(out["end_yaw_rad"])


def have_mujoco():
    try:
        import mujoco  # noqa: F401
    except ImportError:
        return False
    return True


def test_hfield_in_mujoco():
    """Rays down onto the compiled heightfield find the box where the Augur frame put it."""
    import mujoco

    heights, x0, y0 = rs.heightfield(room(), FLOOR, top_m=1.2)
    with tempfile.TemporaryDirectory() as tmp:
        rs.write_hfield(Path(tmp) / "scene.hfield", heights)
        spec = mujoco.MjSpec()
        rs.add_scene(spec, heights, x0, y0, Path(tmp) / "scene.hfield")
        m = spec.compile()
    d = mujoco.MjData(m)
    mujoco.mj_forward(m, d)
    geomid = np.zeros(1, np.int32)
    for (ax, az), want in (((1.0, -0.5), 0.3), ((0.0, 0.0), 0.0), ((-1.0, 0.5), 0.0), ((1.0, 0.5), 0.0)):
        x, y, _ = rs.to_mj([ax, FLOOR, az], FLOOR)
        dist = mujoco.mj_ray(m, d, np.array([x, y, 2.0]), np.array([0, 0, -1.0]), None, 1, -1, geomid)
        assert abs((2.0 - dist) - want) < 0.03, ((ax, az), 2.0 - dist, want)


def test_cover_visuals():
    """A drawn-only mesh gets a massless collision copy that touches the scene and nothing else; a foot's
    visual mesh is left alone (its own collision shape is what the policy stands on)."""
    import mujoco

    def spec():
        s = mujoco.MjSpec()
        s.add_mesh(name="cube", uservert=(np.array([[i, j, k] for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]) * 0.05).ravel().tolist())
        root = s.worldbody.add_body(name="root", pos=[0, 0, 1])
        root.add_freejoint()
        root.add_geom(type=mujoco.mjtGeom.mjGEOM_BOX, size=[0.1, 0.1, 0.1])
        for name, pos in (("hand", [0.3, 0, 0]), ("foot", [0, 0, -0.5])):
            body = root.add_body(name=name, pos=pos)
            body.add_geom(type=mujoco.mjtGeom.mjGEOM_MESH, meshname="cube", contype=0, conaffinity=0, density=0)
            if name == "foot":
                body.add_geom(type=mujoco.mjtGeom.mjGEOM_SPHERE, size=[0.05, 0, 0])
        return s

    before, covered = spec().compile(), spec()
    assert rs.cover_visuals(covered) == 1
    m = covered.compile()
    copies = [g for g in range(m.ngeom) if m.geom_conaffinity[g] == rs.SCENE_BIT and m.geom_contype[g] == 0]
    assert [mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, m.geom_bodyid[g]) for g in copies] == ["hand"]
    assert np.allclose(m.body_mass, before.body_mass) and np.allclose(m.body_inertia, before.body_inertia)


def test_k1_rollout():
    if not (rs.ROBOTS_DIR / "booster_deploy").is_dir():
        print("skip K1 rollout: no robot assets at", rs.ROBOTS_DIR)
        return
    with tempfile.TemporaryDirectory() as tmp:
        out = rs.simulate("k1", Path(tmp), spawn=[0.5, 0.0, -0.5], yaw=0.0, cmd=(0.3, 0.0), seconds=2.0)
        rollout = json.loads((Path(tmp) / "rollout.json").read_text())
        assert (Path(tmp) / "scene.xml").is_file() and (Path(tmp) / "outcome.json").is_file()
    assert not out["fell"], out
    assert out["failure_mode"] == "none" and out["spawn_adjusted_m"] == 0 and out["ended_at_s"] == 2.0, out
    assert 0.2 < out["spawn_clear_radius_m"] < 0.7, out["spawn_clear_radius_m"]  # K1: arms and feet, plus 5 cm
    assert 0.1 < out["path_half_width_m"] <= out["spawn_clear_radius_m"] and 0.8 < out["standing_height_m"] < 1.2, out
    assert abs(out["start_augur"][0] - 0.5) < 0.03 and abs(out["start_augur"][2] + 0.5) < 0.03  # where asked (after the settle)
    assert rollout["schema"] == rs.SCHEMA and rollout["fps"] == 50 and rollout["robot"] == "k1"
    nb = len(rollout["bodies"])
    assert "Trunk" in rollout["bodies"] or "trunk" in rollout["bodies"], rollout["bodies"][:3]
    assert len(rollout["frames"]) == 101 and all(len(f) == 7 * nb for f in rollout["frames"])
    first = np.array(rollout["frames"][0]).reshape(nb, 7)
    assert np.allclose(np.linalg.norm(first[:, 3:], axis=1), 1, atol=1e-3)
    assert first[:, 1].min() > -0.02 and 0.3 < first[0, 1] < 0.8  # Augur +Y up: feet on y = 0, trunk above
    last = np.array(rollout["frames"][-1]).reshape(nb, 7)
    assert last[0, 0] > first[0, 0] + 0.1  # walked along +X (yaw 0)
    # Robot state and action per frame: every joint, and the policy moves the arms too (K1 swings them).
    j = rollout["joints"]
    assert len(j["names"]) == 22 and len(j["policy_commanded"]) == 20 and set(j["policy_commanded"]) < set(j["names"])
    for field in ("q", "dq", "tau", "target"):
        assert np.array(j[field]).shape == (101, 22), field
    q = np.array(j["q"])
    arm = j["names"].index("left_shoulder_roll_joint")
    assert np.ptp(q[:, arm]) > 0.01 and np.ptp(q[:, j["names"].index("left_knee_pitch_joint")]) > 0.1
    assert len(rollout["base_velocity"]) == len(rollout["command"]) == 101 and rollout["command"][-1] == [0.3, 0.0]
    assert np.mean(np.array(rollout["base_velocity"])[50:, 0]) > 0.1  # moving along Augur +X


def test_grippers():
    """Each gripper sits on the body GRIPPERS names (MuJoCo 3.9 put T2's right one on the elbow once), opens
    0-12 cm, and G1's right and T2's left hold the test box through a 20 s walk, let go when opened and drop it
    when left open."""
    if not (rs.ROBOTS_DIR / "unitree_rl_gym").is_dir() or not (rs.ROBOTS_DIR / "booster_deploy").is_dir():
        print("skip grippers: no robot assets at", rs.ROBOTS_DIR)
        return
    import mujoco

    for key, mounts in rs.GRIPPERS.items():
        if key == "tienkung" and not (rs.ROBOTS_DIR / "tienkung_lab").is_dir():
            continue
        spec, _, _ = rs.robot_spec(key)
        m = spec.compile()
        for side, mount in mounts.items():
            body = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, f"{side}_augur_gripper")
            assert mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, m.body_parentid[body]) == mount["parent"], (key, side)
            j = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, f"{side}_augur_finger_a")
            assert np.allclose(m.jnt_range[j], [0, rs.GRIP_OPEN_M / 2]), (key, m.jnt_range[j])
    spec, _, _ = rs.robot_spec("k1")
    assert rs.Gripper(rs.Robot(spec.compile())).sides == {}  # K1 has none
    for key, side in (("g1", "right"), ("t2", "left")):  # T2: the swinging arm (held in the carry pose); left: the other hand
        check = rs.grasp_check(key, side=side)
        assert check["passed"], (key, check)
        assert check["closed"]["max_gap_m_while_closed"] < 0.01 and not check["closed"]["fell"], (key, check)


def test_galbot():
    """Galbot S1 and One Golf (wheeled_base, NATIVE_GRIPPERS): one free joint for the planar base; the arm actuators stay
    the model's position servos; the maker's gripper through its full stroke; the base drives straight at the command
    (distance, no sideways drift or turn) and records its actuation; it holds still on a 5 deg slope; One Golf's right
    gripper holds the test box through the grasp check, its force and width read while it holds, and a cap lowers it."""
    if not all((rs.ROBOTS_DIR / f"{name}_description").is_dir() for name in ("galbot_s1", "galbot_one_golf")):
        print("skip Galbot: no robot assets at", rs.ROBOTS_DIR)
        return
    import mujoco

    for key in ("galbot_s1", "galbot_one"):
        spec, _, _ = rs.robot_spec(key)
        robot = rs.Robot(spec.compile())
        m, d = robot.m, robot.d
        assert list(m.jnt_type).count(mujoco.mjtJoint.mjJNT_FREE) == 1, key
        arm = robot.act_joint["right_arm_joint1"]
        assert m.actuator_biastype[arm] == mujoco.mjtBias.mjBIAS_AFFINE and m.actuator_gainprm[arm, 0] > 1, key  # not made a motor
        grippers = rs.Gripper(robot)
        assert set(grippers.jaws) == {"left", "right"}, key
        widths = []
        for opening in (1.0, 0.0):
            grippers.reset(d, "right", opening)
            mujoco.mj_forward(m, d)
            widths.append(grippers.state(d)["right"][0])
        assert abs(widths[0] - rs.NATIVE_OPENING_M[key]) < 0.005 and widths[1] < 0.005, (key, widths)
        with tempfile.TemporaryDirectory() as tmp:
            out = rs.simulate(key, Path(tmp), cmd=(0.5, 0.0), seconds=4.0)
            rollout = json.loads((Path(tmp) / "rollout.json").read_text())
        # 0.5 m/s after a 0.5 s ramp: 1.875 m in 4 s
        lateral = abs(out["end_augur"][2] - out["start_augur"][2])
        assert not out["fell"] and 1.6 < out["displacement_m"] < 2.0 and lateral < 0.05 and abs(out["end_yaw_rad"]) < 0.05, (key, out)
        assert out["gripper"]["max_opening_m"] == rs.NATIVE_OPENING_M[key] and out["base"]["traction_g"] == rs.BasePolicy.TRACTION, key
        actuation = rollout["base_actuation"]
        assert len(actuation["force_torque"]) == len(rollout["frames"]) == len(actuation["setpoint"]), key
        assert actuation["setpoint"][-1][0] == 0.5 and max(f[0] for f in actuation["force_torque"]) > 0, key
    # On a 5 deg slope (gravity tilted) with no command, the base holds its place within 1 cm (no creep, no spring-back offset).
    spec, _ = rs.scene_spec("galbot_one")
    robot = rs.Robot(spec.compile())
    policy = rs.BasePolicy("galbot_one", robot, (0.0, 0.0))
    m, d = robot.m, robot.d
    lift, _ = rs.standing_offset(robot, policy.names, policy.default)
    d.qpos[robot.q0 + 2] = lift + 0.005
    m.opt.gravity[:] = [9.81 * math.sin(math.radians(5)), 0.0, -9.81 * math.cos(math.radians(5))]
    mujoco.mj_forward(m, d)
    start = d.qpos[robot.q0:robot.q0 + 2].copy()
    for _ in range(int(3.0 / m.opt.timestep)):
        policy.torque()
        mujoco.mj_step(m, d)
    assert np.hypot(*(d.qpos[robot.q0:robot.q0 + 2] - start)) < 0.01, d.qpos[robot.q0:robot.q0 + 2] - start
    check = rs.grasp_check("galbot_one", side="right")
    assert check["passed"], check
    # Holding the test box, standing: the grip force reads on the gripper's links (not 0), the width is the box's (never 0
    # while closed), and a 20 N cap (Gripper.limit_force) brings the force down to about that.
    forces = {}
    for cap in (None, 20.0):
        original = rs.Gripper.__init__

        def capped(self, robot, cap=cap, original=original):
            original(self, robot)
            if cap is not None:
                self.limit_force("right", cap)

        rs.Gripper.__init__ = capped
        try:
            with tempfile.TemporaryDirectory() as tmp:
                out = rs.simulate("galbot_one", Path(tmp), cmd=(0.0, 0.0), seconds=3.0, grip=[(0.0, 0.0)], hold="right")
                rollout = json.loads((Path(tmp) / "rollout.json").read_text())
        finally:
            rs.Gripper.__init__ = original
        i = rollout["gripper"]["sides"].index("right")
        width = np.array(rollout["gripper"]["width_m"])[:, i]
        forces[cap] = float(np.median(np.array(rollout["gripper"]["force_n"])[-50:, i]))
        assert out["held_object"]["held"] and np.all(width[50:] > 0.035), (cap, out["held_object"], width.min())
    assert forces[None] > 40 and 12 < forces[20.0] < 35, forces


def test_tienkung():
    """Tien Kung 2 Lite's walking policy (TienKung-Lab walk.pt) walks forward on a flat floor without falling, at its
    measured pace: faster than the 0.5 m/s it is given (0.61 m/s in TienKung-Lab's own sim2sim.py, 0.65 with Augur's
    grippers; TienKungPolicy), within a band that catches a broken port either way."""
    if not (rs.ROBOTS_DIR / "tienkung_lab").is_dir():
        print("skip Tien Kung: no robot assets at", rs.ROBOTS_DIR)
        return
    with tempfile.TemporaryDirectory() as tmp:
        out = rs.simulate("tienkung", Path(tmp), cmd=(0.5, 0.0), seconds=4.0)
    assert not out["fell"] and 0.45 < out["mean_speed_mps"] < 0.75, out


def test_unitree_arms():
    """G1 and H1-2 (add_arm_joints): the walking policy commands only its legs (num_actions of them, no arm joint); the
    arm joints follow, held at the walking pose on PD; an arm target moved mid-walk is reached while the robot keeps
    walking. G1's model (g1_23dof_rev_1_0, waist welded) is g1_12dof's: the same total mass and the same leg joints."""
    if not (rs.ROBOTS_DIR / "unitree_rl_gym").is_dir():
        print("skip Unitree arms: no robot assets at", rs.ROBOTS_DIR)
        return
    import mujoco

    walking = mujoco.MjModel.from_xml_path(str(rs.ROBOTS_DIR / rs.UNITREE_ARMS["g1"]["dynamics_from"]))
    spec, _, _ = rs.robot_spec("g1")
    g1 = spec.compile()
    robot_mass = sum(g1.body_mass[b] for b in range(g1.nbody)
                     if not (mujoco.mj_id2name(g1, mujoco.mjtObj.mjOBJ_BODY, b) or "").startswith(("left_augur", "right_augur")))
    assert abs(robot_mass - walking.body_subtreemass[0]) < 1e-3, (robot_mass, walking.body_subtreemass[0])  # the files round masses differently
    for j in range(1, walking.njnt):
        name = mujoco.mj_id2name(walking, mujoco.mjtObj.mjOBJ_JOINT, j)
        k = mujoco.mj_name2id(g1, mujoco.mjtObj.mjOBJ_JOINT, name)
        for field in ("dof_armature", "dof_damping", "dof_frictionloss"):
            assert np.isclose(getattr(g1, field)[g1.jnt_dofadr[k]], getattr(walking, field)[walking.jnt_dofadr[j]]), (name, field)
        assert np.allclose(g1.jnt_range[k], walking.jnt_range[j]) and np.allclose(g1.jnt_actfrcrange[k], walking.jnt_actfrcrange[j]), name
    for key, joint, goal in (("g1", "right_elbow_joint", 0.6), ("h1_2", "right_elbow_pitch_joint", 0.6)):
        spec, _ = rs.scene_spec(key)  # flat floor
        robot = rs.Robot(spec.compile())
        policy = rs.UnitreePolicy(key, robot, (0.3, 0.0))
        arm = rs.ARMS[key]["right"]["joints"]
        assert len(policy.commanded) == policy.c["num_actions"] and not set(arm) & set(policy.commanded), key
        assert set(arm) <= set(policy.names) and policy.kp[policy.names.index(arm[0])] > 0, key
        m, d = robot.m, robot.d
        m.opt.timestep = policy.physics_dt
        lift, _ = rs.standing_offset(robot, policy.names, policy.default)
        d.qpos[robot.q0 + 2] = lift + 0.01
        mujoco.mj_forward(m, d)
        start = d.qpos[robot.q0:robot.q0 + 2].copy()
        i = policy.names.index(joint)
        for tick in range(150):  # 3 s at 50 Hz; the elbow target moves at 1 s
            if tick == 50:
                policy.targets[i] = goal  # robot_task sets its IK targets the same way; step() keeps them
            policy.step()
            for _ in range(policy.decimation):
                policy.torque()
                mujoco.mj_step(m, d)
        q = d.qpos[robot.qadr([joint])][0]
        upright = 1 - 2 * (d.qpos[robot.q0 + 4] ** 2 + d.qpos[robot.q0 + 5] ** 2)
        walked = d.qpos[robot.q0] - start[0]
        assert abs(q - goal) < 0.1 and upright > 0.9 and d.qpos[robot.q0 + 2] > 0.5 * lift and walked > 0.4, (key, q, upright, walked)


if __name__ == "__main__":
    test_frames()
    test_heightfield()
    test_terrain()
    test_grid_cache()
    test_overhangs()
    test_floaters()
    test_floor_smoothing()
    test_plan()
    if have_mujoco():
        test_hfield_in_mujoco()
        test_cover_visuals()
        test_k1_rollout()
        test_k1_goto()
        test_grippers()
        test_galbot()
        test_tienkung()
        test_unitree_arms()
    else:
        print("skip MuJoCo parts: mujoco not installed (run in the container's models venv)")
    print("robot_sim ok")
