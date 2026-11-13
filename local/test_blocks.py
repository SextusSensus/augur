"""Self-check for spatial/service/blocks.py (block-wise Gaussian fitting) and collision_mesh's chunked
TSDF fusion, CPU only. The partition / camera selection / merge parts need numpy only; the end-to-end
merge through PLY files needs plyfile (+ torch, scipy for gaussian_refiner.exposure_gains) and the
chunked-fusion check needs open3d: both run in the container venv and are skipped elsewhere:
  python -I local/test_blocks.py
  CUDA_VISIBLE_DEVICES= /mnt/models/venv/bin/python -I local/test_blocks.py
"""
import json
import math
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spatial" / "service"))
import blocks as bk  # noqa: E402

rng = np.random.default_rng(0)


def grid(a, b, step):
    return np.arange(a, b + 1e-9, step)


# ---- an L-shaped hallway walk (ARKit-like: +Y up, metres): 40 m along x, then 12 m along z ----------
def hallway(step=0.05):
    """Floor and two walls (2 m wide, 2.5 m high) of the L, as a seed-like cloud."""
    parts = []
    x, y, z = grid(0, 40, step), grid(-1.4, 1.1, step), grid(-1, 1, step)
    parts.append(np.stack(np.meshgrid(x, [-1.4], z), -1).reshape(-1, 3))  # floor of the long leg
    parts += [np.stack(np.meshgrid(x, y, [w]), -1).reshape(-1, 3) for w in (-1.0, 1.0)]
    x2, z2 = grid(38, 40, step), grid(1, 13, step)
    parts.append(np.stack(np.meshgrid(x2, [-1.4], z2), -1).reshape(-1, 3))
    parts += [np.stack(np.meshgrid([w], y, z2), -1).reshape(-1, 3) for w in (38.0, 40.0)]
    cloud = np.concatenate(parts)
    return cloud + rng.normal(0, 0.004, cloud.shape)  # voxel means, not an exact grid (a whole wall on one x ties every cut)


def look(position, forward):
    """OpenCV world-to-camera 3x4 (x right, y down, z forward) at position facing forward, +Y up."""
    f = np.asarray(forward, float) / np.linalg.norm(forward)
    right = np.cross(f, [0.0, 1.0, 0.0])
    right /= np.linalg.norm(right)
    down = np.cross(f, right)
    r = np.stack([right, down, f])
    return np.column_stack([r, -r @ np.asarray(position, float)])


points = hallway()
W, H = 192, 144
K = np.array([[150.0, 0, W / 2], [0, 150.0, H / 2], [0, 0, 1]])
path = [((x, 0.0, 0.0), (1, 0, 0)) for x in np.arange(0.5, 38.5, 0.5)] + \
       [((39.0, 0.0, z), (0, 0, 1)) for z in np.arange(1.5, 12.0, 0.5)]
extrinsics = np.stack([look(p, f) for p, f in path])
intrinsics = np.repeat(K[None], len(path), 0)

# partition: coverage complete, no duplicates, equal shares, overlap as configured
for count in (1, 2, 3, 4, 5):
    parts = bk.partition(points, count, overlap=0.2)
    core = np.stack([bk.in_box(points, p["core"]) for p in parts], 1)
    assert (core.sum(axis=1) == 1).all(), "every seed in exactly one cell"
    shares = core.sum(axis=0) / len(points)
    assert shares.max() - shares.min() < 0.02, shares
    for p in parts:
        own = points[bk.in_box(points, p["core"])]
        extent = np.ptp(own, axis=0)
        for side, sign in ((0, -1), (1, 1)):
            for axis in (0, 2):
                c, r = p["core"][side][axis], p["region"][side][axis]
                assert (np.isinf(c) and r == c) or math.isclose(r - c, sign * 0.2 * extent[axis], abs_tol=1e-9)
        assert np.isinf(p["core"][0][1]) and np.isinf(p["core"][1][1]), "the up axis is never cut"
        assert bk.in_box(points, p["region"]).sum() >= len(own)
parts4 = bk.partition(points, 4, overlap=0.2)
# the long leg is cut along its length (x), not across it
z_faces = [f for p in parts4 for f in (p["core"][0][2], p["core"][1][2]) if np.isfinite(f)]
assert all(abs(f) > 0.95 for f in z_faces), [p["core"] for p in parts4]  # no cut across the 2 m-wide leg

# auto count: from surface x density against the cap (overlap counted), capped; unlimited card -> 1
area = bk.surface_area(points)
true_area = 2 * 40 * 2.5 + 40 * 2 + 2 * 12 * 2.5 + 12 * 2
assert 0.35 * true_area < area < true_area, area  # halved for noisy real surfaces; clean planes read ~0.4-0.5
assert bk.auto_count(points, None)[0] == 1
assert bk.auto_count(points, int(area * 3000 * 1.1))[0] == 1  # fits one fit: no overlap overhead
n, why = bk.auto_count(points, int(area * 3000 / 2.5))
assert n == math.ceil(2.5 * 1.4) == 4 and why["reason"] == "density", (n, why)
assert bk.auto_count(points, int(area * 3000 / 10), max_blocks=4)[0] == 4
assert bk.auto_count(points, int(area * 3000 / 2.5), density=6000)[0] == 4  # capped at max_blocks
# bigger card, bigger and fewer blocks: 16 GB's cap (7M) against 8 GB's (3M) on the same scene
scene = 9e6 / area  # a scene wanting 9M Gaussians (the 6.9-min walk at the corridor's density, roughly)
assert bk.auto_count(points, 7_000_000, density=scene)[0] == 2 and bk.auto_count(points, 3_000_000, density=scene)[0] == 4

# per-block seeds stay under the cap the blocks were sized for
cap = int(area * 3000 / 2.5)
n, _ = bk.auto_count(points, cap)
for p in bk.partition(points, n):
    assert bk.in_box(points, p["region"]).sum() <= cap

# camera selection by visibility
shares = bk.view_shares(points, parts4, extrinsics, intrinsics, (H, W))
sees = shares["core"].sum(axis=1)
blind = np.flatnonzero(np.isclose(sees, 0))  # the last view faces the open end of the hall: owned by position
assert np.allclose(sees[sees > 0], 1) and list(blind) == [len(path) - 1] and shares["owner"][-1] == 3 and (shares["region"] >= shares["core"] - 1e-12).all()
for v, (p, _) in enumerate(path):
    here = int(np.argmax([bk.in_box(np.array([p]), q["core"])[0] for q in parts4]))
    # a camera looking down the hallway mostly sees the block it stands in or the next one along
    assert shares["owner"][v] in (here, here + 1) or p[2] > 0.5, (v, p, shares["owner"][v], here)
chosen = [bk.select_views(shares, b) for b in range(4)]
assert set(np.concatenate(chosen)) == set(range(len(path))), "every view fitted somewhere"
assert all(np.isin(np.flatnonzero(shares["owner"] == b), c).all() for b, c in enumerate(chosen)), "owners included"
first, last = np.argmin([p["core"][0][0] for p in parts4]), None
far_end = [v for v, (p, _) in enumerate(path) if p[2] > 8]  # cameras deep in the short leg
assert not np.isin(far_end, chosen[first]).any(), "the far end of the L never joins the first block"
assert all(len(c) < len(path) for c in chosen), [len(c) for c in chosen]
# occlusion: a camera facing the -z wall from inside sees nothing behind it
behind = np.concatenate([points, np.stack(np.meshgrid(grid(4, 6, 0.05), grid(-1, 1, 0.05), [-3.0]), -1).reshape(-1, 3)])
split = [{"core": (np.array([-np.inf, -np.inf, -2.0]), np.full(3, np.inf)), "region": (np.array([-np.inf, -np.inf, -2.0]), np.full(3, np.inf))},
         {"core": (np.full(3, -np.inf), np.array([np.inf, np.inf, -2.0])), "region": (np.full(3, -np.inf), np.array([np.inf, np.inf, -2.0]))}]
wall = bk.view_shares(behind, split, look((5, 0, 0), (0, 0, -1))[None], K[None], (H, W), sample=10**7)
assert wall["core"][0, 1] == 0 and wall["owner"][0] == 0, wall["core"]
# masks: a camera at a cut looking along the hall masks what lies beyond the block's region
v = int(np.argmin([abs(p[0] - (parts4[0]["region"][1][0] - 3)) + 10 * (p[2] != 0) for p, _ in path]))
outside = bk.outside_mask(shares, v, int(shares["owner"][v]))
assert outside.any() and not outside.all() and outside.shape == shares["grid"], outside.mean()
assert bk._with_mask(None, outside) is outside and bk._with_mask(np.zeros((H * 2, W * 2), bool), outside).mean() == outside.mean()

# colour gauge: dividing by s then by 1/s is the identity; DC follows 0.5 + SH_C0 f_dc
rows = np.zeros(5, [(f, "<f4") for f in ("f_dc_0", "f_dc_1", "f_dc_2", *[f"f_rest_{i}" for i in range(9)])])
for name in rows.dtype.names:
    rows[name] = rng.normal(size=5)
before = rows.copy()
bk._scale_colours(rows, [2.0, 0.5, 1.25])
assert np.allclose(0.5 + bk.SH_C0 * rows["f_dc_0"], (0.5 + bk.SH_C0 * before["f_dc_0"]) / 2, atol=1e-6)
assert np.allclose(rows["f_rest_3"], before["f_rest_3"] * 2) and np.allclose(rows["f_rest_6"], before["f_rest_6"] / 1.25)
bk._scale_colours(rows, [0.5, 2.0, 0.8])
assert all(np.allclose(rows[n], before[n], atol=1e-5) for n in rows.dtype.names)

assert bk.block_options({})["fit_blocks"] == 0 and bk.block_options({"fit_blocks": "auto"})["fit_blocks"] == "auto"
assert bk.block_options({"fit_blocks": 3})["fit_blocks"] == 3 and bk.block_options({"fit_blocks": "off"})["fit_blocks"] == 0
assert bk.fitter({}, print, 3, {}) is print, "off: the plain refine call"
print("test_blocks: partition/selection ok", json.dumps({"seeds": len(points), "surface_m2": round(area, 1),
      "views_per_block": [len(c) for c in chosen], "owned": np.bincount(shares["owner"], minlength=4).tolist()}))

# ---- end to end through PLY files with an identity "fit": merged = the seeds, once each -------------
try:
    from plyfile import PlyData, PlyElement
    import gaussian_refiner  # noqa: F401 (exposure_gains)
except ImportError as error:
    print(f"test_blocks: merge skipped ({error}; run in the container venv)")
else:
    from gaussian_refiner import SH_C0, exposure_gains, seed_rows

    truth_rgb = rng.integers(40, 220, (len(points), 3))
    gains = {}  # each block's exposure: the photos are truth x g_b in its gauge

    def fake_refine(source, destination, images, ext, intr, *, iterations, max_gaussians, max_total_gaussians,
                    masks=None, times=None, depths=None, **_):
        rows = PlyData.read(source)["vertex"].data.copy()
        assert max_total_gaussians == CAP and len(rows) <= max_gaussians <= CAP  # every block at the full cap
        assert len(images) == len(ext) == len(times) == len(depths) and (masks is None or len(masks) == len(ext))
        b = len(gains)
        g = np.array([1.0 + 0.1 * b, 1.0 - 0.05 * b, 1.0])
        gains[b] = g
        rgb = 0.5 + SH_C0 * np.column_stack([rows[f"f_dc_{c}"] for c in range(3)])
        for c in range(3):  # a fit in this block's gauge: colours such that render x g = photo
            rows[f"f_dc_{c}"] = (rgb[:, c] / g[c] - 0.5) / SH_C0
        PlyData([PlyElement.describe(rows, "vertex")], text=False).write(destination)
        return {"iterations": iterations, "optimized_gaussians": len(rows), "fitted_population": len(rows),
                "densification": "fake", "sh_degree": 0, "rasterize_mode": "classic",
                "refined_extrinsics": np.asarray(ext)[:, :3, :4] + 100.0 * (b + 1),  # tag: which block refined it
                "exposure": {"knot_times": [min(times), max(times)], "log_gains": [np.log(g).tolist()] * 2},
                "vram": {"max_allocated_mb": 100 + b}}

    CAP = 2_000_000
    views = np.arange(len(path))
    holdout = views[5::10]
    train = np.setdiff1d(views, holdout)
    times = (views * 0.5).tolist()
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        seed = tmp / "seed.ply"
        PlyData([PlyElement.describe(seed_rows(points, truth_rgb), "vertex")], text=False).write(seed)
        images = [np.zeros((H, W, 3), np.uint8)] * len(train)
        report = bk.fit_blocks(fake_refine, seed, tmp / "merged.ply", images, extrinsics[train], intrinsics[train],
                               fit_blocks=4, cap=CAP, iterations=12000, max_gaussians=len(points), max_total_gaussians=CAP,
                               depths=[None] * len(train), times=[times[i] for i in train],
                               cameras={"extrinsics": extrinsics, "intrinsics": intrinsics, "times": times, "train": train.tolist()})
        merged = PlyData.read(tmp / "merged.ply")["vertex"].data
        xyz = np.column_stack((merged["x"], merged["y"], merged["z"]))
        assert len(merged) == len(points) == report["optimized_gaussians"], (len(merged), len(points))
        assert len(np.unique(xyz, axis=0)) == len(points), "no duplicates"
        order = np.lexsort(points.T[::-1].astype(np.float32))
        assert np.array_equal(xyz[np.lexsort(xyz.T[::-1])], points.astype(np.float32)[order]), "no holes"
        assert sorted(p.name for p in tmp.iterdir()) == ["merged.ply", "seed.ply"], "block files cleaned up"
        # one gauge: every Gaussian's colour is now truth / g_0, whichever block it came from
        rgb = 0.5 + SH_C0 * np.column_stack([merged[f"f_dc_{c}"] for c in range(3)])
        truth_sorted = (truth_rgb / 255.0)[order]
        assert np.allclose(rgb[np.lexsort(xyz.T[::-1])], truth_sorted / gains[0], atol=1e-5)
        # every view (held-out ones too) takes block 0's gain after the gauge, from its owner block's model
        g = exposure_gains(report["exposure"], times)
        assert np.allclose(g, gains[0], atol=1e-9), g[:3]
        owner = np.asarray(report["exposure"]["block_of_view"])
        # cameras: each fitted view's refined camera comes from the block that owns it
        tag = (report["refined_extrinsics"] - extrinsics[train])[:, 0, 0] / 100.0 - 1
        assert np.array_equal(tag.round().astype(int), owner[train]), (tag[:5], owner[train][:5])
        steps = [b["iterations"] for b in report["blocks"]["per_block"]]
        assert abs(sum(steps) - 12000) <= 4 and report["iterations"] == sum(steps), steps
        assert report["blocks"]["count"] == 4 and report["vram"]["max_allocated_mb"] == 103
        # one block (auto: the cap holds the scene): a plain refine call with the caller's arguments
        gains.clear()
        CAP = int(bk.surface_area(points) * bk.DENSITY) + 1
        one = bk.fit_blocks(fake_refine, seed, tmp / "one.ply", images, extrinsics[train], intrinsics[train], fit_blocks="auto",
                            cap=CAP, iterations=100, max_gaussians=len(points), depths=[None] * len(train), times=[times[i] for i in train])
        assert one["blocks"]["count"] == 1 and len(gains) == 1
    print("test_blocks: merge ok", json.dumps({"blocks": [{k: b[k] for k in ("views", "views_owned", "seeds", "kept_gaussians", "iterations")}
                                              for b in report["blocks"]["per_block"]]}))

# ---- chunked TSDF fusion equals the single pass ---------------------------------------------------
try:
    import open3d as o3d
    import collision_mesh as cm
except ImportError as error:
    print(f"test_blocks: chunked fusion skipped ({error}; run in the container venv)")
else:
    truth = o3d.geometry.TriangleMesh.create_box(8.0, 2.5, 3.0).translate((-4.0, -1.3, -1.5))  # a long room
    truth += o3d.geometry.TriangleMesh.create_sphere(0.4, resolution=60).translate((2.0, -0.6, 0.5))
    truth += o3d.geometry.TriangleMesh.create_box(0.5, 0.5, 0.5).translate((-2.5, -1.3, -1.0))
    truth_scene = o3d.t.geometry.RaycastingScene()
    truth_scene.add_triangles(o3d.t.geometry.TriangleMesh.from_legacy(truth))
    cw, ch = 160, 120
    ck = np.array([[120.0, 0, cw / 2], [0, 120.0, ch / 2], [0, 0, 1]])

    def renders():
        for i, (x, yaw, pitch) in enumerate([(x, yaw, pitch) for x in (-3, -1, 1, 3) for yaw in range(0, 360, 60) for pitch in (20, -30)]):
            f = np.array([math.sin(math.radians(yaw)) * math.cos(math.radians(pitch)), math.sin(math.radians(pitch)),
                          math.cos(math.radians(yaw)) * math.cos(math.radians(pitch))])
            w2c = look((x, 0.0, 0.0), f)
            z = cm.mesh_depth(truth_scene, ck, w2c, ch, cw)
            hit = np.isfinite(z)
            ys, xs = np.mgrid[:ch, :cw]
            rgb = np.stack([np.full((ch, cw), 0.3), ys / ch, xs / cw], -1).astype(np.float32)
            yield np.where(hit, z, 0).astype(np.float32), hit.astype(np.float32), rgb, ck, w2c, f"view_{i}", None

    cloud_truth = np.asarray(truth.sample_points_uniformly(300_000).points)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        single, r1 = cm.detail_mesh(renders(), cloud_truth, tmp / "one", voxel=0.02, chunks=1)
        chunked, r3 = cm.detail_mesh(renders(), cloud_truth, tmp / "three", voxel=0.02, chunks=3)
        auto = cm.detail_mesh(renders(), cloud_truth, tmp / "auto", voxel=0.02, max_rss_mb=200)[1]
    assert r1["chunks"] == 1 and r3["chunks"] == 3 and auto["chunks"] > 1, (auto["chunks"], auto["ram_estimate_mb"])
    assert r3["views_fused"] == r1["views_fused"]
    v1, v3 = np.asarray(single.vertices), np.asarray(chunked.vertices)
    t1, t3 = len(single.triangles), len(chunked.triangles)
    assert t3 == t1, (t1, t3)  # the same cells: inside its region a chunk's TSDF is the single pass's, bit for bit
    s1 = o3d.t.geometry.RaycastingScene()
    s1.add_triangles(o3d.t.geometry.TriangleMesh.from_legacy(single))
    s3 = o3d.t.geometry.RaycastingScene()
    s3.add_triangles(o3d.t.geometry.TriangleMesh.from_legacy(chunked))
    d31 = s1.compute_distance(o3d.core.Tensor(v3.astype(np.float32))).numpy()
    d13 = s3.compute_distance(o3d.core.Tensor(v1.astype(np.float32))).numpy()
    assert d31.max() < 1e-4 and d13.max() < 1e-4, (d31.max(), d13.max())  # the same surface, no holes or extras
    edges = np.sort(np.asarray(chunked.triangles)[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2), axis=1)
    edges1 = np.sort(np.asarray(single.triangles)[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2), axis=1)
    open3, open1 = (int((np.unique(e, axis=0, return_counts=True)[1] == 1).sum()) for e in (edges, edges1))
    assert open3 == open1, (open3, open1)  # seams stitched: no new boundary edges
    c1, c3 = np.asarray(single.vertex_colors), np.asarray(chunked.vertex_colors)
    assert abs(c1.mean() - c3.mean()) < 1e-3
    assert abs(r3["point_count"] - r1["point_count"]) < 0.02 * r1["point_count"], (r1["point_count"], r3["point_count"])
    print("test_blocks: chunked fusion ok", json.dumps({"triangles": [t1, t3], "max_vertex_dist_m": [float(d31.max()), float(d13.max())],
          "open_edges": [open1, open3], "points": [r1["point_count"], r3["point_count"]], "auto_chunks": auto["chunks"]}))
