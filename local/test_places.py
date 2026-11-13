"""Self-check for spatial/service/places.py on a synthetic job whose answers are known exactly: a room (floor, a
wall 3 m ahead with a hole in its mesh, a table on legs), two fitted cameras and one held-out camera between them,
and LiDAR depth stored turned like an iPhone's. Checks pixel -> point -> pixel, the held-out camera, the LiDAR
fallback in a mesh hole, places.json, the surface under a point (floor, table top, under the table, inside the
wall), and that the map puts the table where it is (not mirrored).
  CUDA_VISIBLE_DEVICES= /mnt/models/venv/bin/python -I local/test_places.py   (open3d, scipy, PIL, torch)
"""
import json
import math
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spatial" / "service"))
import places  # noqa: E402

FLOOR = -1.2  # ARKit-like: origin at phone height, +Y up
W, H, F = 320, 240, 200.0
K = np.array([[F, 0, (W - 1) / 2], [0, F, (H - 1) / 2], [0, 0, 1.0]])  # pixel centres at integers
S = 0.25  # LiDAR map scale
KD = np.array([[F * S, 0, (K[0, 2] + 0.5) * S - 0.5], [0, F * S, (K[1, 2] + 0.5) * S - 0.5], [0, 0, 1.0]])
HOLE = (-1.0, -0.6, FLOOR + 1.3, FLOOR + 1.7)  # x0, x1, y0, y1 of the hole in the wall's mesh (z = 3)


def plane(a, b, axis, at, step=0.1):
    """Triangles of an axis-aligned rectangle: a, b the ranges of the other two axes (x, y or x, z)."""
    ga, gb = np.arange(a[0], a[1] + 1e-9, step), np.arange(b[0], b[1] + 1e-9, step)
    A, B = np.meshgrid(ga, gb, indexing="ij")
    v = np.zeros((A.size, 3))
    others = [i for i in range(3) if i != axis]
    v[:, others[0]], v[:, others[1]], v[:, axis] = A.ravel(), B.ravel(), at
    n = len(gb)
    idx = np.arange(A.size).reshape(A.shape)
    q = np.stack([idx[:-1, :-1].ravel(), idx[1:, :-1].ravel(), idx[1:, 1:].ravel(), idx[:-1, 1:].ravel()], 1)
    return v, np.concatenate([q[:, [0, 2, 1]], q[:, [0, 3, 2]]])  # the floor faces up, the wall faces the room


def room(hole: bool):
    import open3d as o3d

    mesh = o3d.geometry.TriangleMesh()
    for v, t in (plane((-3, 3), (-1, 3), 1, FLOOR), plane((-3, 3), (FLOOR, FLOOR + 3.5), 2, 3.0)):
        part = o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(v), o3d.utility.Vector3iVector(t))
        if hole and abs(v[0, 2] - 3.0) < 1e-9:
            c = v[t].mean(axis=1)
            part.remove_triangles_by_mask((c[:, 0] > HOLE[0]) & (c[:, 0] < HOLE[1]) & (c[:, 1] > HOLE[2]) & (c[:, 1] < HOLE[3]))
        mesh += part
    top = o3d.geometry.TriangleMesh.create_box(1.0, 0.02, 0.6).translate((-1.5, FLOOR + 0.70, 1.0))  # table top 0.70-0.72 m
    mesh += top
    for x in (-1.5, -0.54):
        for z in (1.0, 1.56):
            mesh += o3d.geometry.TriangleMesh.create_box(0.04, 0.70, 0.04).translate((x, FLOOR, z))
    mesh.compute_triangle_normals()
    return mesh


def w2c_at(centre) -> np.ndarray:
    """OpenCV world-to-camera of a level camera at `centre` looking along +Z (so its right is -X)."""
    r = np.array([[-1.0, 0, 0], [0, -1.0, 0], [0, 0, 1.0]])
    out = np.eye(4)
    out[:3, :3], out[:3, 3] = r, -r @ np.asarray(centre, float)
    return out


def make_job(root: Path) -> dict:
    import open3d as o3d
    from PIL import Image

    job = root / "job"
    (job / "inputs").mkdir(parents=True)
    o3d.io.write_triangle_mesh(str(job / "scene-detail.ply"), room(hole=True))
    full = o3d.t.geometry.RaycastingScene()
    full.add_triangles(o3d.t.geometry.TriangleMesh.from_legacy(room(hole=False)))
    true = [w2c_at([0.0, FLOOR + 1.5, 0.0]), w2c_at([0.25, FLOOR + 1.5, 0.1]), w2c_at([0.5, FLOOR + 1.5, 0.2])]
    a = math.radians(0.5)  # the fit's correction of the ARKit poses: a world move M, raw = true @ M
    move = np.eye(4)
    move[:3, :3] = [[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]]
    move[:3, 3] = [0.02, -0.01, 0.015]
    urls, depth_urls, confidence_urls = [], [], []
    for i, w2c in enumerate(true):
        Image.new("RGB", (W, H), (60 * i, 120, 200)).save(job / "inputs" / f"capture-test-{i:03d}.jpg")
        urls.append(f"gs://local/spatial-jobs/test/inputs/capture-test-{i:03d}.jpg")
        h, w = int(H * S), int(W * S)  # LiDAR of the full room (no hole), stored turned like the phone's
        vv, uu = np.mgrid[0:h, 0:w].astype(float)
        d = (np.linalg.inv(KD) @ np.stack([uu.ravel(), vv.ravel(), np.ones(uu.size)])).T @ w2c[:3, :3]
        o = np.broadcast_to(-w2c[:3, :3].T @ w2c[:3, 3], d.shape)
        z = full.cast_rays(o3d.core.Tensor(np.concatenate([o, d], 1).astype(np.float32)))["t_hit"].numpy().reshape(h, w)
        mm = np.where(np.isfinite(z), np.round(z * 1000), 0).astype(np.uint16)
        conf = np.full((h, w), 0 if i == 1 else 2, np.uint8)  # the held-out frame's LiDAR is all low confidence
        (root / "local").mkdir(exist_ok=True)
        Image.fromarray(np.ascontiguousarray(np.rot90(mm, 1))).save(root / "local" / f"depth-{i}.png")
        Image.fromarray(np.ascontiguousarray(np.rot90(conf, 1))).save(root / "local" / f"confidence-{i}.png")
        depth_urls.append(f"gs://local/depth-{i}.png")
        confidence_urls.append(f"gs://local/confidence-{i}.png")
    request = {"image_urls": urls, "extrinsics": [(w2c @ move).tolist() for w2c in true], "intrinsics": [K.tolist()] * 3,
               "holdout_views": [1], "view_timestamps": [0.0, 1.0, 2.0], "depth_urls": depth_urls,
               "depth_confidence_urls": confidence_urls, "depth_intrinsics": [KD.tolist()] * 3, "depth_turns_cw": 1}
    recon = {"extrinsic": [true[0][:3].tolist(), true[2][:3].tolist()], "intrinsic": [K.tolist()] * 2, "fitted_views": [0, 2],
             "image_shape": [H, W], "up_source": "arkit_gravity",
             "detail_mesh": {"bounds_m": {"min": [-3.0, FLOOR, -1.0], "max": [3.0, FLOOR + 3.5, 3.0]}}}
    (job / "request.json").write_text(json.dumps(request))
    (job / "reconstruction.json").write_text(json.dumps(recon))
    (job / "walk_path.json").write_text(json.dumps({"position": [[0.0, FLOOR + 1.5, 0.0], [0.5, FLOOR + 1.5, 1.0]]}))
    places.DATA_ROOT = root  # gs://local/x is <root>/local/x
    return {"job": job, "true": true}


def test_cameras_and_pixels(setup):
    job, true = setup["job"], setup["true"]
    w2c, k, how = places.camera(job, 0)
    assert how == "fitted" and np.allclose(w2c, true[0][:3]) and np.allclose(k, K)
    w2c, _, how = places.camera(job, 1)  # held out: the ARKit pose with the fit's correction undone
    assert how.startswith("held out") and np.allclose(w2c, true[1][:3], atol=1e-9), (w2c, true[1])
    # The optical axis meets the wall at its centre; a corner pixel along (+0.5, +0.5, 1) in world terms (right is -X).
    hit = places.point_from_pixel(job, 0, (W - 1) / 2, (H - 1) / 2)
    assert np.allclose(hit["position"], [0.0, FLOOR + 1.5, 3.0], atol=1e-4) and hit["surface"] == "mesh", hit
    assert abs(hit["depth_m"] - 3.0) < 1e-4 and abs(hit["lidar_depth_m"] - 3.0) < 2e-3 and hit["lidar_agrees"] is True, hit
    u, v = (W - 1) / 2 - 0.5 * F, (H - 1) / 2 - 0.5 * F
    corner = places.point_from_pixel(job, 0, u, v)
    assert np.allclose(corner["position"], [1.5, FLOOR + 3.0, 3.0], atol=1e-4), corner
    assert np.allclose(places.project(job, 0, corner["position"]), (u, v, 3.0), atol=1e-3)
    # Seen from the other fitted frame and from the held-out one, the same point comes back.
    for j in (2, 1):
        uj, vj, zj = places.project(job, j, corner["position"])
        back = places.point_from_pixel(job, j, uj, vj)
        assert np.allclose(back["position"], corner["position"], atol=1e-3) and abs(back["depth_m"] - zj) < 1e-3, (j, back)
    # A hole in the mesh: the LiDAR places the point on the same ray; without usable LiDAR there is no answer.
    target = np.array([-0.8, FLOOR + 1.5, 3.0])
    u, v, _ = places.project(job, 0, target)
    hole = places.point_from_pixel(job, 0, u, v)
    assert hole["surface"] == "lidar" and np.allclose(hole["position"], target, atol=2e-3), hole
    u, v, _ = places.project(job, 1, target)
    try:
        places.point_from_pixel(job, 1, u, v)
        raise AssertionError("a mesh hole without LiDAR must not give a point")
    except ValueError as why:
        assert "neither" in str(why)
    for bad in ((0, -1.0, 10.0), (0, 10.0, H + 1.0), (3, 10.0, 10.0)):
        try:
            places.point_from_pixel(job, *bad)
            raise AssertionError(f"{bad} must be refused")
        except ValueError:
            pass


def test_places_json(setup):
    job = setup["job"]
    auto = places.load(job)
    assert set(auto) == {"route_start", "route_end"} and np.allclose(auto["route_end"]["position"], [0.5, FLOOR + 1.5, 1.0])
    assert not (job / "places.json").exists()
    hit = places.point_from_pixel(job, 0, (W - 1) / 2, (H - 1) / 2)
    place = places.add(job, "wall", hit["position"], {k: hit[k] for k in ("frame", "pixel", "depth_m")}, "test")
    data = json.loads((job / "places.json").read_text())
    assert data["schema"] == "augur.places.v1" and data["frame"] == "augur world: metres, +Y up" and data["places"]["wall"] == place
    assert np.allclose(places.resolve(job, "wall"), [0.0, FLOOR + 1.5, 3.0], atol=1e-4)
    assert np.allclose(places.resolve(job, [1, 2, 3]), [1, 2, 3]) and np.allclose(places.resolve(job, "1, 2, 3"), [1, 2, 3])
    places.add(job, "route_start", [0.1, FLOOR, 0.1], "corrected by hand", "test")  # a stored place wins over the route's
    assert places.load(job)["route_start"]["labelled_by"] == "test" and len(places.load(job)) == 3
    for bad in (lambda: places.resolve(job, "nowhere"), lambda: places.add(job, "far", [50.0, 0.0, 0.0], "typo", "test"),
                lambda: places.add(job, " ", [0, 0, 0], "x", "test"), lambda: places.add(job, "x", [0, float("nan"), 0], "x", "test")):
        try:
            bad()
            raise AssertionError("must be refused")
        except ValueError:
            pass


def test_surface_and_map(setup):
    from PIL import Image

    job = setup["job"]
    floor = places.surface_height(job, [1.0, FLOOR + 0.5, 0.5])
    assert floor["kind"] == "floor" and abs(floor["y"] - FLOOR) < 0.02 and floor["scanned"], floor
    table = places.surface_height(job, [-1.0, FLOOR + 0.71, 1.3])  # on the table top (0.72 m): robot_sim's box top
    assert table["kind"] == "overhang" and abs(table["above_floor_m"] - 0.72) < 0.021, table
    assert places.surface_height(job, [-1.0, FLOOR + 1.6, 1.3])["kind"] == "overhang"  # from above: the table too
    under = places.surface_height(job, [-1.0, FLOOR + 0.02, 1.3])  # on the floor under it: the floor
    assert under["kind"] == "floor" and abs(under["y"] - FLOOR) < 0.02, under
    try:
        places.surface_height(job, [0.0, FLOOR + 0.5, 3.0])
        raise AssertionError("a point inside the wall has no surface under it")
    except ValueError:
        pass
    out = job.parent / "map.png"
    info = places.top_down(job, out)
    rgb = np.asarray(Image.open(out).convert("RGB")).astype(int)
    assert rgb.shape[1] >= info["size"][0] and rgb.shape[0] > info["size"][1]  # the map, then the legend below it
    at = lambda x, z: rgb[int(round((z - info["z0"]) * info["px_per_m"])), int(round((x - info["x0"]) * info["px_per_m"]))]
    assert tuple(at(-0.85, 1.25)) == (110, 160, 235), at(-0.85, 1.25)  # the table, where it is
    assert tuple(at(1.65, 2.35)) == (255, 255, 255), at(1.65, 2.35)  # open floor
    assert tuple(at(-0.85, -1.25)) != (110, 160, 235)  # z mirrored: no table there
    sheet = job.parent / "sheet.png"
    assert places.contact_sheet(job, sheet, every=1, size=160) == [0, 1, 2] and sheet.is_file()
    landed = places.frame_png(job, 0, job.parent / "frame.png", places=["wall"])
    assert np.allclose([landed[0]["u"], landed[0]["v"]], [(W - 1) / 2, (H - 1) / 2], atol=0.1), landed


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        setup = make_job(Path(tmp))
        test_cameras_and_pixels(setup)
        test_places_json(setup)
        test_surface_and_map(setup)
    print("places ok")
