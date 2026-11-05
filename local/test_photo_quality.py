"""Self-check for the DA3 (photo / Mentra glasses) path's per-job options in worker.py: option
plumbing, the held-out split, DA3's view budget, COLMAP-to-OpenCV cameras, lens undistortion, the
similarities that move SfM cameras into DA3's metric world, and DA3 seed alignment. The helpers are
read straight from worker.py, so only numpy is needed. With the container venv
(CUDA_VISIBLE_DEVICES= /mnt/models/venv/bin/python -I local/test_photo_quality.py) it also checks the
lens model against pycolmap's own and the mask remap against cv2. Run: python -I local/test_photo_quality.py"""
import ast
import math
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
try:
    import numpy as np
except ImportError:
    print("SKIP: numpy is not installed, so the photo-path helpers were not run")
    sys.exit(0)

for name in [key for key in os.environ if key.startswith("SPATIAL_")]:
    del os.environ[name]  # the options' env knobs must not leak into the defaults checked here
source = (HERE.parent / "spatial" / "service" / "worker.py").read_text(encoding="utf-8")
wanted = {"option", "photo_options", "holdout_split", "da3_budget", "opencv_k", "distort", "undistort_points",
          "undistortion", "umeyama", "sim3_between", "move_cameras", "gaussian_sim3", "unproject", "native_intrinsics",
          "resize_mask", "undistort_mask", "rotate_gaussians", "matrix_quaternion", "raw_to_pinhole"}
nodes = [node for node in ast.parse(source).body
         if (isinstance(node, ast.FunctionDef) and node.name in wanted)
         or (isinstance(node, ast.Assign) and any(getattr(target, "id", "") in ("SFM_FOCAL_PRIOR", "SEED_SOURCES")
                                                   for target in node.targets))]
worker = {"np": np, "os": os, "math": math, "Path": Path}
exec(compile(ast.Module(ast.parse("from __future__ import annotations").body + nodes, []), "worker.py", "exec"), worker)
assert wanted <= set(worker), wanted - set(worker)
rng = np.random.default_rng(7)


def turn(axis, degrees):
    axis = np.asarray(axis, float) / np.linalg.norm(axis)
    k = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    a = math.radians(degrees)
    return np.eye(3) + math.sin(a) * k + (1 - math.cos(a)) * k @ k


def random_rotation():
    q, _ = np.linalg.qr(rng.normal(size=(3, 3)))
    return q * np.sign(np.linalg.det(q))


# ---- 1. Option plumbing: absent options keep today's behaviour; bad ones fail loudly ------------
defaults = worker["photo_options"]({})
assert defaults == {"holdout_every": 0, "pose_source": "da3", "seed_source": "da3_gs", "da3_process_res": 0,
                    "da3_max_views": 0, "export_min_opacity": 0.015, "da3_depth_weight": 0.0,
                    "sfm_min_registered": 0.7, "eval_max_side": 960}, defaults
# A request that brings cameras keeps them; its pose_source says where they came from (nerfstudio jobs).
identity = [[[1.0, 0, 0, 0], [0, 1.0, 0, 0], [0, 0, 1.0, 0]]]
for given in ("nerfstudio_colmap", "arkit", "sfm"):
    assert worker["photo_options"]({"extrinsics": identity, "pose_source": given})["pose_source"] == "da3", given
sfm = worker["photo_options"]({"pose_source": "sfm", "holdout_every": "8", "da3_process_res": 500, "da3_max_views": 30,
                               "export_min_opacity": 0.005, "da3_depth_weight": 0.5})
assert sfm["seed_source"] == "depth_points" and sfm["holdout_every"] == 8 and sfm["da3_process_res"] == 490, sfm
assert sfm["da3_max_views"] == 30 and sfm["export_min_opacity"] == 0.005 and sfm["da3_depth_weight"] == 0.5
# DA3's raw Gaussians are in DA3's normalised camera frame: with SfM cameras they are always aligned.
assert worker["photo_options"]({"pose_source": "sfm", "seed_source": "da3_gs"})["seed_source"] == "da3_gs_aligned"
assert worker["photo_options"]({"seed_source": "depth_points"})["pose_source"] == "da3"
assert worker["photo_options"]({"holdout_every": None})["holdout_every"] == 0  # JSON null = absent
for bad in ({"pose_source": "arkit"}, {"holdout_every": 1}, {"seed_source": "lidar"}, {"export_min_opacity": 1.5},
            {"da3_process_res": 2000}, {"sfm_min_registered": 0}, {"da3_max_views": -1}, {"da3_depth_weight": -1},
            {"eval_max_side": 10}):
    try:
        worker["photo_options"](bad)
    except ValueError:
        continue
    raise AssertionError(f"{bad} was accepted")
os.environ["SPATIAL_HOLDOUT_EVERY"] = "10"  # the env knob gives the default; the request still wins
assert worker["photo_options"]({})["holdout_every"] == 10 and worker["photo_options"]({"holdout_every": 0})["holdout_every"] == 0
del os.environ["SPATIAL_HOLDOUT_EVERY"]

# ---- 2. Held-out split: every k-th frame, half a step in, never everything -----------------------
held = worker["holdout_split"](100, 8)
assert held == list(range(4, 100, 8)) and len(held) == 12, held
assert worker["holdout_split"](60, 8) == [4, 12, 20, 28, 36, 44, 52]
assert worker["holdout_split"](60, 0) == [] and worker["holdout_split"](1, 2) == [] and worker["holdout_split"](3, 2) == [1]
assert worker["holdout_split"](10, 10) == [5]  # capture_import.py's rule: n % k == k // 2

# ---- 3. DA3's view budget: the defaults reproduce the old inline formula exactly ------------------
def old_budget(count, aspect, vram_gb):  # worker.py main() before the options (job 8008c041's code)
    fit = max(1.0, 0.85 * (vram_gb - 4.7) / (0.3 * aspect))
    process_res = max(280, min(504, int(504 * (fit / count) ** 0.5) // 14 * 14))
    return process_res, min(count, max(1, int(fit * (504 / process_res) ** 2)))


for count in range(1, 101):
    for aspect, vram in ((720 / 1280, 7.93), (723 / 1399, 7.93), (0.75, 11.6)):
        assert worker["da3_budget"](count, aspect, True, vram) == old_budget(count, aspect, vram), (count, aspect)
assert worker["da3_budget"](60, 720 / 1280, True, 7.93) == (280, 52)  # what 8008c041 ran: 52 of 60 at 280 px
assert worker["da3_budget"](24, 720 / 1280, True, 7.93) == (406, 24)  # f84f5a4c: 24 views at 406x224
assert worker["da3_budget"](60, 720 / 1280, True, 7.93, res=504) == (504, 16)  # finer depth, fewer views
assert worker["da3_budget"](60, 720 / 1280, True, 7.93, max_views=16) == (504, 16)
res, views = worker["da3_budget"](60, 720 / 1280, True, 7.93, max_views=30)
assert views == 30 and res % 14 == 0 and old_budget(30, 720 / 1280, 7.93) == (res, 30)
assert worker["da3_budget"](60, 0.56, False, 80.0) == (504, 60) and worker["da3_budget"](60, 0.56, False, 80.0, 700, 20) == (700, 20)

# ---- 4. COLMAP camera -> OpenCV K and the lens model ----------------------------------------------
# Run 163110's SfM camera (augur-robotics-out/mentra-quality/sfm), COLMAP pixels (centres at +0.5).
FX, FY, CX, CY, K1, K2, P1, P2 = 703.894, 704.016, 641.471, 358.557, -0.00278, -0.085614, -0.000176, -0.000001
DIST = (K1, K2, P1, P2)
k = worker["opencv_k"](FX, FY, CX, CY)
assert np.allclose(k, [[FX, 0, CX - 0.5], [0, FY, CY - 0.5], [0, 0, 1]])
x, y = rng.uniform(-0.9, 0.9, 500), rng.uniform(-0.5, 0.5, 500)
xd, yd = worker["distort"](x, y, *DIST)
assert np.allclose(worker["distort"](x, y, 0, 0, 0, 0), (x, y))  # no distortion is the pinhole
r, far = np.hypot(x, y), np.hypot(x, y) > 0.3  # near the centre the tiny tangential terms win
assert np.all(np.hypot(xd, yd)[far] < r[far]) and np.all(np.hypot(xd, yd) > 0.8 * r)  # barrel: pulled in, a little
ux, uy = worker["undistort_points"](xd, yd, *DIST)
assert np.allclose(ux, x, atol=1e-9) and np.allclose(uy, y, atol=1e-9)  # the inverse, where the lens is defined
# The image corner (1.04 normalised) lies past this fit's fold (it peaks at ~0.99): no inverse there.
corner = worker["undistort_points"](np.array([(0 - (CX - 0.5)) / FX]), np.array([(0 - (CY - 0.5)) / FY]), *DIST)
assert np.isnan(corner[0]).all() and np.isnan(corner[1]).all(), corner

# ---- 5. Undistortion: the pinhole image, its K and the remap ---------------------------------------
flat_k, flat_size, flat_x, flat_y = worker["undistortion"](k, (0, 0, 0, 0), 1280, 720)
assert flat_size == (1280, 720) and np.allclose(flat_k, k), (flat_size, flat_k)
assert np.allclose(flat_x, np.arange(1280)[None]) and np.allclose(flat_y, np.arange(720)[:, None])  # identity
new_k, size, map_x, map_y = worker["undistortion"](k, DIST, 1280, 720)
# COLMAP's undistorter made 1399x723 from this camera (blank_pixels 0, same focal): the edges came out ~60 px.
assert abs(size[0] - 1399) <= 2 and abs(size[1] - 723) <= 2, size
assert new_k[0, 0] == FX and new_k[1, 1] == FY and map_x.shape == (size[1], size[0]) == map_y.shape
assert map_x.min() >= -1e-3 and map_x.max() <= 1279 + 1e-3 and map_y.min() >= -1e-3 and map_y.max() <= 719 + 1e-3
assert map_x[:, 0].max() > 0.5 and map_x[:, -1].min() < 1278.5  # ...and it is not trimmed more than needed:
assert abs(map_x[round(new_k[1, 2]), 0]) < 2 and abs(map_x[round(new_k[1, 2]), -1] - 1279) < 2  # edge middles reach the edge
assert np.all(np.diff(map_x, axis=1) > 0) and np.all(np.diff(map_y, axis=0) > 0)  # no fold anywhere
# The optical axis stays put, and any 3D point lands at a pinhole pixel whose map entry is its raw pixel.
centre = np.array([new_k[0, 2], new_k[1, 2]])
for _ in range(200):
    u, v = rng.integers(0, size[0]), rng.integers(0, size[1])
    ray = np.array([(u - new_k[0, 2]) / FX, (v - new_k[1, 2]) / FY, 1.0]) * rng.uniform(0.3, 5)  # a point on that ray
    raw_x, raw_y = worker["distort"](ray[0] / ray[2], ray[1] / ray[2], *DIST)
    assert abs(map_x[v, u] - (FX * raw_x + CX - 0.5)) < 1e-3 and abs(map_y[v, u] - (FY * raw_y + CY - 0.5)) < 1e-3
u0, v0 = int(round(centre[0])), int(round(centre[1]))
assert abs(map_x[v0, u0] - (CX - 0.5) - (u0 - centre[0])) < 0.05 and abs(map_y[v0, u0] - (CY - 0.5) - (v0 - centre[1])) < 0.05
# raw_to_pinhole (scoring's way back into the raw frame) inverts the maps; past the fold it has no answer.
CAMERA = (FX, FY, CX, CY, K1, K2, P1, P2)
us, vs = rng.integers(0, size[0], 400), rng.integers(0, size[1], 400)
back_u, back_v = worker["raw_to_pinhole"](map_x[vs, us], map_y[vs, us], CAMERA, new_k)
assert np.abs(back_u - us).max() < 1e-3 and np.abs(back_v - vs).max() < 1e-3, (np.abs(back_u - us).max(), np.abs(back_v - vs).max())
assert np.isnan(worker["raw_to_pinhole"](np.zeros(1), np.zeros(1), CAMERA, new_k)[0]).all()
# Pixel centres: COLMAP, DA3 and gsplat put them at +0.5, the worker's numpy geometry at integers.
# sfm_cameras hands DA3 the +0.5 K; DA3 scales it per axis to its processed size (input_processor
# _resize_ixt, exact for +0.5 centres); main() shifts the result by -0.5 for unproject. A processed
# pixel then back-projects along the native ray through its own centre: no half-pixel slip.
edge_k = new_k.copy()
edge_k[:2, 2] += 0.5
for w_p, h_p in ((280, 140), (504, 252)):  # DA3's automatic 280 px, and 504 px
    k_p = edge_k.copy()
    k_p[0] *= w_p / size[0]
    k_p[1] *= h_p / size[1]
    k_int = k_p.copy()
    k_int[:2, 2] -= 0.5
    cloud = worker["unproject"](np.full((h_p, w_p), 2.0), np.hstack([np.eye(3), np.zeros((3, 1))]), k_int).reshape(h_p, w_p, 3)
    for i, j in ((0, 0), (h_p - 1, w_p - 1), (37, 101)):
        ray = cloud[i, j] / cloud[i, j, 2]
        assert np.allclose([FX * ray[0] + edge_k[0, 2], FY * ray[1] + edge_k[1, 2]],
                           [(j + 0.5) * size[0] / w_p, (i + 0.5) * size[1] / h_p], atol=1e-9), (w_p, i, j)
# Native K from DA3's processed size: each axis scales on its own (DA3 resizes, no crop).
processed = np.array([[[200.0, 0, 139.5], [0, 110.0, 76.5], [0, 0, 1]]])
native = worker["native_intrinsics"](processed, (154, 280), (720, 1280))
assert np.allclose(native[0], [[200 * 1280 / 280, 0, 139.5 * 1280 / 280], [0, 110 * 720 / 154, 76.5 * 720 / 154], [0, 0, 1]])

# ---- 6. Similarities: SfM cameras into DA3's metric world, and DA3's seeds onto the cameras -------
cams = []
for _ in range(15):
    rotation, centre_w = random_rotation(), rng.normal(size=3) * 3
    cams.append(np.hstack([rotation, (-rotation @ centre_w)[:, None]]))
cams = np.stack(cams)
scale, rotation, shift = 0.0935, random_rotation(), np.array([0.4, -1.2, 2.0])  # ~10.7 SfM units per DA3 metre
moved = worker["move_cameras"](cams, scale, rotation, shift)
assert np.allclose(moved[:, :, :3] @ moved[:, :, :3].transpose(0, 2, 1), np.eye(3), atol=1e-12)
got = worker["sim3_between"](cams, moved)
assert abs(got[0] - scale) < 1e-12 and np.allclose(got[1], rotation, atol=1e-12) and np.allclose(got[2], shift, atol=1e-12), got
for point in rng.normal(size=(20, 3)) * 2:  # every world point keeps its pixel; camera depth scales
    before = cams[:, :, :3] @ point + cams[:, :, 3]
    after = moved[:, :, :3] @ (scale * rotation @ point + shift) + moved[:, :, 3]
    assert np.allclose(after, scale * before, atol=1e-12)
again = worker["move_cameras"](moved, *worker["sim3_between"](moved, cams))
assert np.allclose(again, cams, atol=1e-9)  # and back
# Umeyama: noisy points, recovered; never a reflection.
points = rng.normal(size=(2000, 3))
target = 1.28 * points @ rotation.T + shift + rng.normal(scale=1e-3, size=points.shape)
fit_scale, fit_rotation, fit_shift = worker["umeyama"](points, target)
assert abs(fit_scale - 1.28) < 1e-3 and np.allclose(fit_rotation, rotation, atol=1e-3) and np.allclose(fit_shift, shift, atol=1e-2)
assert abs(np.linalg.det(worker["umeyama"](points, points * [1, 1, -1])[1]) - 1) < 1e-9
# DA3-like seeds: per-pixel Gaussians built in another frame (pre-metric scale 1 / 0.78, turned,
# shifted), 15% of them garbage (sky, depth edges). gaussian_sim3 recovers the map onto the cameras.
height, width = 30, 40
k_small = np.array([[35.0, 0, 19.5], [0, 35.0, 14.5], [0, 0, 1]])
views = [np.hstack([turn([0, 1, 0], 12 * i), [[0.1 * i], [0.0], [0.05 * i]]]) for i in range(4)]
depth = np.stack([1.0 + 0.5 * rng.random((height, width)) for _ in views])
world = np.stack([worker["unproject"](d, w, k_small).reshape(height, width, 3) for d, w in zip(depth, views)])
inner_scale, inner_rotation, inner_shift = 1 / 0.78, turn([0.2, 1, 0.1], 31), np.array([0.3, 0.1, -0.7])
gaussians = inner_scale * world @ inner_rotation.T + inner_shift  # the frame DA3's head used
gaussians += rng.normal(scale=2e-4, size=gaussians.shape)  # the head's sub-pixel xy offsets
garbage = rng.random((len(views), height, width)) < 0.15
gaussians[garbage] += rng.normal(scale=0.5, size=(int(garbage.sum()), 3))
s, r_, t, residual = worker["gaussian_sim3"](gaussians, depth, views, [k_small] * len(views), sample=4000)
# The inverse of the inner similarity: world = (1/inner_scale) R^T (g - shift).
assert abs(s - 1 / inner_scale) < 2e-3 and np.allclose(r_, inner_rotation.T, atol=2e-3), (s, r_)
assert np.allclose(t, -(1 / inner_scale) * inner_rotation.T @ inner_shift, atol=2e-3) and residual < 2e-3, (t, residual)
# align_gaussian_ply's maths: shift by R^T t, then rotate_gaussians about the origin = scale R x + t.
quats = rng.normal(size=(10, 4))
quats /= np.linalg.norm(quats, axis=1, keepdims=True)
means = rng.normal(size=(10, 3))
turned, turned_quats = worker["rotate_gaussians"](s * means + r_.T @ t, quats, r_)
assert np.allclose(turned, s * means @ r_.T + t, atol=1e-12)
assert np.allclose(np.abs(turned_quats[:, 0]) ** 2 + (turned_quats[:, 1:] ** 2).sum(1), 1, atol=1e-12)

# ---- 7. Container only: the lens model is pycolmap's own; cv2 remaps masks the same way ----------
try:
    import pycolmap
except ImportError:
    pycolmap = None
if pycolmap is None:
    print("SKIP: pycolmap is not installed, so the lens model was not checked against COLMAP's "
          "(run this file with /mnt/models/venv/bin/python in the container)")
else:
    camera = pycolmap.Camera(model="OPENCV", width=1280, height=720, params=[FX, FY, CX, CY, K1, K2, P1, P2])
    rays = np.column_stack([rng.uniform(-0.9, 0.9, 300), rng.uniform(-0.5, 0.5, 300), np.ones(300)])
    colmap_px = camera.img_from_cam(rays)
    mine = worker["distort"](rays[:, 0], rays[:, 1], *DIST)
    assert np.allclose(np.column_stack([FX * mine[0] + CX, FY * mine[1] + CY]), colmap_px, atol=1e-6)  # COLMAP pixels
    assert np.allclose(np.column_stack([FX * mine[0] + k[0, 2], FY * mine[1] + k[1, 2]]) + 0.5, colmap_px, atol=1e-6)
    back = camera.cam_from_img(colmap_px)
    assert np.allclose(back[:, :2], rays[:, :2], atol=1e-6)  # and COLMAP's inverse agrees with undistort_points
try:
    import cv2
except ImportError:
    cv2 = None
if cv2 is not None:
    mask = np.zeros((90, 160), bool)  # a person mask at the segmenter's coarse size, raw image frame
    mask[40:50, 70:90] = True
    out = worker["undistort_mask"](mask, (map_x, map_y), (1280, 720))
    assert out.shape == (size[1], size[0]) and out.dtype == bool
    raw = worker["resize_mask"](mask, (720, 1280))
    ys, xs = np.nonzero(out)
    sampled = raw[np.round(map_y[ys, xs]).astype(int), np.round(map_x[ys, xs]).astype(int)]
    assert sampled.all() and abs(out.sum() - raw.sum()) < 0.05 * raw.sum(), (out.sum(), raw.sum())
else:
    print("SKIP: cv2 is not installed, so the mask remap was not run")
try:
    import torch
    from plyfile import PlyData, PlyElement
except ImportError:
    torch = None
if torch is None:
    print("SKIP: torch/plyfile are not installed, so keep_views and align_gaussian_ply were not run")
else:
    import dataclasses
    import tempfile

    extra = {"keep_views", "align_gaussian_ply", "level_gaussian_ply", "rotate_sh1"}
    more = [node for node in ast.parse(source).body if isinstance(node, ast.FunctionDef) and node.name in extra]
    worker.update(PlyData=PlyData, PlyElement=PlyElement)
    exec(compile(ast.Module(ast.parse("from __future__ import annotations").body + more, []), "worker.py", "exec"), worker)

    @dataclasses.dataclass
    class Gaussians:  # depth_anything_3.specs.Gaussians: (batch, views * H * W, ...) in view order
        means: torch.Tensor
        scales: torch.Tensor
        rotations: torch.Tensor
        harmonics: torch.Tensor
        opacities: torch.Tensor

    @dataclasses.dataclass
    class Prediction:  # the fields of depth_anything_3.specs.Prediction that keep_views touches
        depth: np.ndarray
        conf: np.ndarray
        extrinsics: np.ndarray
        intrinsics: np.ndarray
        processed_images: np.ndarray
        gaussians: Gaussians
        sky: np.ndarray | None = None

    v, h, w = 5, 3, 4
    tag = torch.arange(v).repeat_interleave(h * w).float()  # each Gaussian carries its view number
    prediction = Prediction(np.arange(v)[:, None, None] * np.ones((v, h, w)), np.ones((v, h, w)),
                            np.arange(v)[:, None, None] * np.ones((v, 3, 4)), np.ones((v, 3, 3)), np.zeros((v, h, w, 3), np.uint8),
                            Gaussians(tag[None, :, None].repeat(1, 1, 3), tag[None, :, None].repeat(1, 1, 3),
                                      tag[None, :, None].repeat(1, 1, 4), tag[None, :, None, None].repeat(1, 1, 3, 1), tag[None]))
    worker["keep_views"](prediction, [0, 2, 3])
    assert prediction.depth.shape == (3, h, w) and list(prediction.depth[:, 0, 0]) == [0, 2, 3]
    assert list(prediction.extrinsics[:, 0, 0]) == [0, 2, 3] and prediction.processed_images.shape[0] == 3
    for field in dataclasses.fields(prediction.gaussians):
        kept = getattr(prediction.gaussians, field.name)
        assert kept.shape[1] == 3 * h * w, (field.name, kept.shape)
        assert torch.equal(kept.reshape(1, 3 * h * w, -1)[0, :, 0], torch.tensor([0.0, 2.0, 3.0]).repeat_interleave(h * w))
    # align_gaussian_ply: a written PLY comes back moved by x -> s R x + t, its sizes scaled by s.
    folder = Path(tempfile.mkdtemp(prefix="augur-photo-test-"))
    names = ("x", "y", "z", "f_dc_0", "f_dc_1", "f_dc_2", "opacity", "scale_0", "scale_1", "scale_2", "rot_0", "rot_1", "rot_2", "rot_3")
    rows = np.zeros(10, dtype=[(name, "<f4") for name in names])
    for i, axis in enumerate("xyz"):
        rows[axis] = means[:, i]
    for i in range(4):
        rows[f"rot_{i}"] = quats[:, i]
    rows["scale_0"] = -4.0
    PlyData([PlyElement.describe(rows, "vertex")], text=False).write(folder / "in.ply")
    worker["align_gaussian_ply"](folder / "in.ply", folder / "out.ply", s, r_, t)
    back = PlyData.read(folder / "out.ply")["vertex"]
    assert np.allclose(np.column_stack([back[a] for a in "xyz"]), s * means @ r_.T + t, atol=1e-5)
    assert np.allclose(back["scale_0"], -4.0 + math.log(s), atol=1e-6)
    assert np.allclose(np.abs(np.column_stack([back[f"rot_{i}"] for i in range(4)])), np.abs(turned_quats), atol=1e-6)

    # ---- 8. Container only: evaluate_views scores against the frame as captured ------------------
    # A fake gsplat (the real one is never imported) renders a sky whose colour is a function of each
    # pixel's world ray, sampling pixels at +0.5 the way gsplat does. Frames made from that sky through
    # the 163110 lens, and through a plain pinhole, must score near-perfect, and a half-pixel slip in K
    # must cost over 6 dB on these ~30 px stripes. (With torch's "area" resize, 1280 -> 960 alone capped
    # the lens case at 36 dB; cv2's exact area resize gives 49 dB here.)
    import functools
    import types

    from PIL import Image

    calls = []

    def sky(direction):  # (..., 3) unit world rays -> RGB in [0.15, 0.85]
        theta, phi = torch.atan2(direction[..., 0], direction[..., 2]), torch.asin(direction[..., 1].clamp(-1, 1))
        return torch.stack([0.5 + 0.35 * torch.sin(100 * theta + c) * torch.cos(75 * phi + 2 * c) for c in (0.0, 1.0, 2.0)], -1)

    def rasterization(viewmats, Ks, width, height, render_mode="RGB", **_):
        calls.append((Ks[0].detach().clone(), width, height))
        j, i = torch.meshgrid(torch.arange(width) + 0.5, torch.arange(height) + 0.5, indexing="xy")
        rays = torch.stack([(j - Ks[0, 0, 2]) / Ks[0, 0, 0], (i - Ks[0, 1, 2]) / Ks[0, 1, 1], torch.ones_like(j)], -1)
        world = rays @ viewmats[0, :3, :3]  # camera to world: R^T d
        render = sky(world / world.norm(dim=-1, keepdim=True))[None]
        if render_mode == "RGB+ED":
            render = torch.cat([render, torch.full_like(render[..., :1], 2.0)], -1)
        return render, torch.ones_like(render[..., :1]), {}

    fake = types.ModuleType("gsplat")
    fake.rendering = types.ModuleType("gsplat.rendering")
    fake.rendering.rasterization = rasterization
    sys.modules.update({"gsplat": fake, "gsplat.rendering": fake.rendering})
    sys.path.insert(0, str(HERE.parent / "spatial" / "service"))
    import gaussian_refiner as refiner  # noqa: E402  (imports gsplat only inside its functions)

    class CpuTorch(types.ModuleType):  # the refiner insists on CUDA: hand it the CPU under that name
        def __getattr__(self, name):
            return getattr(torch, name)

    refiner.torch = CpuTorch("torch")
    refiner.torch.cuda = types.SimpleNamespace(is_available=lambda: True)
    refiner.torch.device = lambda *_: torch.device("cpu")
    # _shrink (fit targets and scored photos) keeps pixel positions: a shrunk ramp reads each output
    # pixel's own centre, give or take the pixels' own width. torch's "area" mode (adaptive pooling) was
    # up to 0.45 px off at 1401 -> 1280; cv2's INTER_AREA 0.8 px at one column there.
    for n_in, n_out in ((1280, 960), (1401, 1280), (1280, 640), (725, 362)):
        ramp = np.repeat(np.tile(np.arange(n_in, dtype=np.float32) + 0.5, (8, 1))[..., None], 3, axis=-1)
        centres = refiner._shrink(ramp, 4, n_out)[0, :, 0].numpy()
        assert np.abs(centres - (np.arange(n_out) + 0.5) * n_in / n_out).max() < 0.1, (n_in, n_out)
    assert np.array_equal(refiner._shrink(ramp, 8, 725).numpy(), ramp)  # the fit size already: untouched
    look = turn([0.2, 1.0, 0.1], 20)
    w2c = np.hstack([look, np.zeros((3, 1))]).astype(np.float32)[None]

    def photo(rays, path):  # camera-frame rays (H, W, 3) -> the sky this camera sees, as an 8-bit PNG
        world = torch.as_tensor(rays, dtype=torch.float32) @ torch.as_tensor(look, dtype=torch.float32)
        rgb = sky(world / world.norm(dim=-1, keepdim=True)).nan_to_num(0.0).numpy()
        Image.fromarray((rgb * 255).round().clip(0, 255).astype(np.uint8)).save(path)
        return str(path)

    raw_u, raw_v = np.meshgrid(np.arange(1280.0), np.arange(720.0))  # the raw frame: every pixel's ray through the lens
    ray_x, ray_y = worker["undistort_points"]((raw_u - (CX - 0.5)) / FX, (raw_v - (CY - 0.5)) / FY, *DIST)
    raw = photo(np.stack([ray_x, ray_y, np.ones_like(ray_x)], -1), folder / "raw.png")
    lens = (size, functools.partial(worker["raw_to_pinhole"], camera=CAMERA, k=new_k))
    pin_k = edge_k.astype(np.float32)[None]  # sfm_cameras' "K"
    person = np.zeros((90, 160), bool)
    person[60:, 100:] = True
    row = refiner.evaluate_views(folder / "in.ply", [raw], w2c, pin_k, None, max_side=960, lens=lens, masks=[person],
                                 compare_path=folder / "compare.mp4", align_steps=3)[0]
    assert row["psnr"] > 42 and row["psnr_color"] > 42 and row["ssim"] > 0.99 and row["psnr_masked"] > 42, row
    assert 0.97 < row["scored_fraction"] < 1.0 and row["masked_fraction"] == 0.125, row  # only the corners past the fold
    assert math.isfinite(row["psnr_aligned"]) and (folder / "compare.mp4").stat().st_size > 0
    slipped = edge_k.copy()
    slipped[0, 2] -= 0.5  # the convention bug the review found: the integer-centre K handed to gsplat
    slip = refiner.evaluate_views(folder / "in.ply", [raw], w2c, slipped.astype(np.float32)[None], None, max_side=960, lens=lens)[0]
    assert slip["psnr"] < row["psnr"] - 6, (slip["psnr"], row["psnr"])
    # No lens: a 1402x725 pinhole frame scored at 701 is 701x362 (725 / 2 rounds down), so K scales per
    # axis; the half-size pose fit gets the same K scaled to 350x181 (the old code put its principal
    # point half a full-size pixel off, and one factor for both axes drifted 0.5 px by the bottom row).
    flat_k = np.array([[FX, 0, 701.0], [0, FY, 362.5], [0, 0, 1]], np.float32)
    pin_u, pin_v = np.meshgrid(np.arange(1402) + 0.5, np.arange(725) + 0.5)
    pinhole = photo(np.stack([(pin_u - 701.0) / FX, (pin_v - 362.5) / FY, np.ones_like(pin_u)], -1), folder / "pinhole.png")
    calls.clear()
    flat = refiner.evaluate_views(folder / "in.ply", [pinhole], w2c, flat_k[None], None, max_side=701, align_steps=2)[0]
    assert flat["psnr"] > 42, flat
    for (k_seen, width, height), (w_want, h_want) in zip(calls[:2], ((701, 362), (350, 181))):
        want = torch.as_tensor(flat_k).clone()
        want[0] *= w_want / 1402
        want[1] *= h_want / 725
        assert (width, height) == (w_want, h_want) and torch.allclose(k_seen, want, atol=1e-4), (k_seen, want)
    one_factor = refiner.evaluate_views(folder / "in.ply", [pinhole], w2c, (flat_k * [[1], [725 * 0.5 / 362], [1]]).astype(np.float32)[None],
                                        None, max_side=701)[0]  # what a single 0.5 for both axes amounted to
    assert one_factor["psnr"] < flat["psnr"] - 3, (one_factor["psnr"], flat["psnr"])
# Cinematic: supersample K lands each block's centre on the original pixel; floaters are found.
if "refiner" in dir():
    k_big = refiner.supersample_k([[700.0, 0, 639.5], [0, 700.0, 359.5], [0, 0, 1]], 2)
    assert np.allclose(k_big, [[1400, 0, 1279.5], [0, 1400, 719.5], [0, 0, 1]]), k_big
    assert np.allclose(refiner.supersample_k(k_big, 1), k_big)
    cloud = np.random.default_rng(1).normal(size=(5000, 3)) * 0.1
    sparse = np.random.default_rng(2).normal(size=(300, 3)) * 1.0 + 20.0  # a far, sparsely seen surface: kept
    flags = refiner.isolated(np.vstack([cloud, sparse, [[5.0, 5.0, 5.0], [-4.0, 3.0, 2.0]]]))
    assert flags[-2:].all() and flags[:5000].mean() < 0.01 and flags[5000:5300].mean() < 0.05, (flags[:5000].mean(), flags[5000:5300].mean())
print("photo quality self-check passed")
