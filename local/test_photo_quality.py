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
          "resize_mask", "undistort_mask", "rotate_gaussians", "matrix_quaternion", "raw_to_pinhole",
          "sfm_lens_prior", "sfm_lens_ok", "sfm_rotation_disagreement", "sfm_stages", "sfm_enough", "solve_sfm"}
nodes = [node for node in ast.parse(source).body
         if (isinstance(node, ast.FunctionDef) and node.name in wanted)
         or (isinstance(node, ast.Assign) and any(getattr(target, "id", "") in ("SFM_FOCAL_PRIOR", "SEED_SOURCES", "MENTRA_LENS_SIZE",
                                                                                 "MENTRA_LENS_OPENCV", "SFM_EXHAUSTIVE_MAX",
                                                                                 "SFM_CALIBRATED_FOCAL_TOLERANCE", "SFM_STAGE_AGREE_DEG")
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
# ---- SfM fallback chain: lens prior, stage order and thresholds, stage selection -----------------
prior, source, tolerance = worker["sfm_lens_prior"](1280, 720)  # Mentra Live frames start from run 163110's lens
assert prior == [703.894, 704.016, 641.471, 358.557, -0.00278, -0.085614, 0.0, 0.0] and "Mentra" in source, (prior, source)
guess, source, loose = worker["sfm_lens_prior"](1920, 1080)
assert guess == [0.6 * 1920, 0.6 * 1920, 960, 540, 0, 0, 0, 0] and "Mentra" not in source and (tolerance, loose) == (0.2, 1.0), guess
lens_ok = worker["sfm_lens_ok"]
for fx, fy in ((696.5, 721.0), (717.0, 737.6), (711.4, 730.1)):  # what the 164142/164325 stages refined to
    assert lens_ok([fx, fy], prior, tolerance), (fx, fy)
assert not lens_ok([3330.0, 3104.1], prior, tolerance) and not lens_ok([560.0, 700.0], prior, tolerance)  # 164142's degenerate run
assert lens_ok([711.0, 719.0], [768.0, 768.0], loose) and lens_ok([1500.0, 1500.0], [768.0, 768.0], loose)  # guess: 0.5-2x
assert not lens_ok([1600.0, 1600.0], [768.0, 768.0], loose) and not lens_ok([380.0, 380.0], [768.0, 768.0], loose)
# Relative-rotation agreement: blind to each model's own world frame, sharp on a single wrong pose.
turns = {f"f{n}": random_rotation() for n in range(12)}
world = random_rotation()
same = {name: r @ world for name, r in turns.items()}  # the same cameras in a rotated world
assert worker["sfm_rotation_disagreement"](turns, same)[0] == 12 and worker["sfm_rotation_disagreement"](turns, same)[1] < 1e-4
assert worker["sfm_rotation_disagreement"](turns, {"f0": turns["f0"], "f1": turns["f1"]}) == (2, None)
bad = {**same, "f3": turn((0, 1, 0), 30) @ same["f3"], "f7": turn((1, 0, 0), 20) @ same["f7"]}  # 2 of 12 frames wrong
assert worker["sfm_rotation_disagreement"](turns, bad)[1] > worker["SFM_STAGE_AGREE_DEG"], worker["sfm_rotation_disagreement"](turns, bad)
noisy = {name: turn((0, 0, 1), 0.3 * (n % 3 - 1)) @ r for n, (name, r) in enumerate(same.items())}  # +-0.3 deg jitter
assert worker["sfm_rotation_disagreement"](turns, noisy)[1] < worker["SFM_STAGE_AGREE_DEG"]
assert worker["sfm_lens_prior"](720, 1280)[0][0] == 0.6 * 1280  # portrait 720p is not the Mentra lens
chain = worker["sfm_stages"](41)
assert [(s["name"], s["mapper"]) for s in chain] == [("incremental", "incremental"), ("incremental_relaxed", "incremental"),
                                                     ("global", "global")], chain
default, relaxed = chain[0], chain[1]
assert (default["abs_pose_min_num_inliers"], default["abs_pose_min_inlier_ratio"], default["init_min_num_inliers"]) == (30, 0.25, 100)
assert (relaxed["abs_pose_min_num_inliers"], relaxed["abs_pose_min_inlier_ratio"], relaxed["init_min_num_inliers"]) == (15, 0.15, 50)
assert all(relaxed[key] < default[key] for key in ("abs_pose_min_num_inliers", "abs_pose_min_inlier_ratio", "init_min_num_inliers"))
assert all(s["matching"] == {"pairs": "exhaustive", "overlap": None, "guided": False} for s in chain)  # one matching for all three
assert worker["sfm_stages"](150)[0]["matching"]["pairs"] == "exhaustive" and worker["sfm_stages"](151)[0]["matching"]["pairs"] == "sequential"
assert [s["matching"]["pairs"] for s in worker["sfm_stages"](200)] == ["sequential", "exhaustive", "exhaustive"]
assert worker["sfm_stages"](200)[1]["matching"] == worker["sfm_stages"](200)[2]["matching"]  # global reuses stage 2's matches
assert [(s["matching"]["pairs"], s["matching"]["overlap"]) for s in worker["sfm_stages"](400)] == [("sequential", 20), ("sequential", 50), ("sequential", 50)]
enough = worker["sfm_enough"]
assert not enough(19, 41, 0.5) and not enough(20, 41, 0.5) and enough(21, 41, 0.5) and enough(23, 41, 0.5)  # job fd4593d6's 19/41
assert enough(70, 100, 0.7) and not enough(69, 100, 0.7) and enough(24, 24, 1.0) and not enough(23, 24, 1.0)

# solve_sfm's loop against a stand-in pycolmap: each stage's registration count is scripted by name.
import functools
import shutil as _shutil
import tempfile
import time
import types


class Bag:  # an options object: any attribute can be set, nested ones are given
    def __init__(self, **nested):
        self.__dict__.update(nested)


def fake_colmap(counts, calls, focal=None, skew=None):
    names = [f"f{i:03d}.jpg" for i in range(41)]
    spin = [turn((0, 1, 0), 9.0 * n) for n in range(41)]  # one head turn: 9 deg per frame

    class Model:
        def __init__(self, size, stage):
            wrong = (skew or {}).get(stage, ())  # frames this stage gets 25 deg wrong

            def pose(n):
                rotation = turn((1, 0, 0), 25) @ spin[n] if n in wrong else spin[n]
                return types.SimpleNamespace(matrix=lambda: np.eye(4)[:3], rotation=types.SimpleNamespace(matrix=lambda: rotation))
            self.images = {n + 1: types.SimpleNamespace(name=names[n], cam_from_world=functools.partial(pose, n)) for n in range(size)}
            fx = (focal or {}).get(stage, MENTRA[0])
            self.cameras = {1: types.SimpleNamespace(params=[fx, fx, *MENTRA[2:]], model_name="OPENCV")}
        reg_image_ids = lambda self: list(self.images)
        num_reg_images = lambda self: len(self.images)
        compute_mean_reprojection_error = lambda self: 0.8
        num_points3D = lambda self: 10 * len(self.images)

    def mapped(stage):
        calls.append(("map", stage))
        if counts[stage] is None:
            raise RuntimeError(f"{stage} crashed")
        return {n: Model(size, stage) for n, size in enumerate(counts[stage]) if size}

    def match(database, matching_options, **_):
        calls.append(("match", Path(database).name, matching_options.guided_matching))

    def incremental(database, folder, out, options):
        return mapped("incremental" if options.mapper.abs_pose_min_num_inliers == 30 else "incremental_relaxed")

    return types.SimpleNamespace(
        __version__="stand-in", CameraMode=Bag(SINGLE=1), Device=Bag(cpu=0), ImageReaderOptions=Bag,
        FeatureExtractionOptions=Bag, FeatureMatchingOptions=Bag, SequentialPairingOptions=Bag,
        IncrementalPipelineOptions=lambda: Bag(mapper=Bag()),
        GlobalPipelineOptions=lambda: Bag(mapper=Bag(global_positioning=Bag(), bundle_adjustment=Bag(ceres=Bag()))),
        extract_features=lambda database, *a, **k: (calls.append(("extract",)), Path(database).write_bytes(b"db")),
        match_exhaustive=match, match_sequential=match, incremental_mapping=incremental,
        global_mapping=lambda database, folder, out, options: mapped("global"))


class FakeImage:
    def __enter__(self):
        return types.SimpleNamespace(size=(1280, 720))
    __exit__ = lambda self, *a: None


MENTRA = worker["MENTRA_LENS_OPENCV"]
worker.update(time=time, Image=types.SimpleNamespace(open=lambda path: FakeImage()))
real_colmap = sys.modules.get("pycolmap")
frames = [f"/frames/f{i:03d}.jpg" for i in range(41)]
try:
    with tempfile.TemporaryDirectory() as scratch:
        def solve(counts, min_registered=0.5, **faults):
            calls = []
            sys.modules["pycolmap"] = fake_colmap(counts, calls, **faults)
            _shutil.rmtree(Path(scratch) / "sfm", ignore_errors=True)
            return worker["solve_sfm"](frames, Path(scratch) / "sfm", min_registered), calls
        # Job fd4593d6 (164142): 19 then 20 of 41 incrementally, the global mapper 23 -> SfM, not DA3.
        got, calls = solve({"incremental": [19], "incremental_relaxed": [20, 14], "global": [23, 14, 4]})
        assert got["stage"] == "global" and len(got["w2c"]) == 23 and got["model_sizes"] == [23, 14, 4], got["stage"]
        assert [(r["stage"], r["registered"]) for r in got["stages"]] == [("incremental", 19), ("incremental_relaxed", 20), ("global", 23)]
        assert calls == [("extract",), ("match", "matches-0.db", False), ("map", "incremental"),
                         ("map", "incremental_relaxed"), ("map", "global")], calls  # 41 frames: matched once
        assert got["lens_prior"]["opencv"] == list(MENTRA) and "Mentra" in got["lens_prior"]["source"]
        assert set(got["timings_s"]) == {"extract", "incremental_match", "incremental_map", "incremental_relaxed_match",
                                         "incremental_relaxed_map", "global_match", "global_map"}, got["timings_s"]
        # A run the default mapper solves never pays for the fallbacks.
        got, calls = solve({"incremental": [41], "incremental_relaxed": None, "global": None})
        assert got["stage"] == "incremental" and len(got["stages"]) == 1 and ("map", "incremental_relaxed") not in calls
        # Stage 2 crashing is recorded and stage 3 still runs; when none reaches the bar, the largest model
        # comes back with every stage, for sfm_cameras to refuse (and the job to fall back to DA3).
        got, _ = solve({"incremental": [15], "incremental_relaxed": None, "global": [10]})
        assert got["stage"] == "incremental" and len(got["w2c"]) == 15, got["stage"]
        assert got["stages"][1]["registered"] == 0 and "crashed" in got["stages"][1]["error"] and got["stages"][2]["registered"] == 10
        assert not enough(len(got["w2c"]), len(frames), 0.5)
        got, _ = solve({"incremental": [12], "incremental_relaxed": [30], "global": [41]}, min_registered=0.7)
        assert got["stage"] == "incremental_relaxed" and len(got["stages"]) == 2  # first passing stage wins, not the largest
        assert got["stages"][1]["vs_incremental"]["shared"] == 12 and got["stages"][1]["vs_incremental"]["relative_rotation_p90_deg"] < 1e-3
        # A degenerate focal (164142, one run: fx 3330) is refused, and then is not what later stages must agree with.
        got, _ = solve({"incremental": [41], "incremental_relaxed": [30], "global": [23]}, focal={"incremental": 3330.0})
        assert "rejected" in got["stages"][0] and "focal" in got["stages"][0]["rejected"] and got["stage"] == "incremental_relaxed"
        assert "vs_incremental" not in got["stages"][1]
        # A global model that turns several shared frames 25 deg is refused: the job gets DA3, not wrong poses.
        got, _ = solve({"incremental": [19], "incremental_relaxed": [20], "global": [23]}, skew={"global": (2, 5, 9, 12, 15)})
        assert "disagrees with incremental_relaxed" in got["stages"][2]["rejected"] and got["stage"] == "incremental_relaxed"
        assert not enough(len(got["w2c"]), len(frames), 0.5)
        try:
            solve({"incremental": [], "incremental_relaxed": [], "global": None})
            raise AssertionError("no model in any stage must raise")
        except RuntimeError as error:
            assert "no usable model in any stage" in str(error) and len(error.sfm_stages) == 3, error  # main() records them
finally:
    if real_colmap is None:
        sys.modules.pop("pycolmap", None)
    else:
        sys.modules["pycolmap"] = real_colmap
# ---- Photo path exposure model (Mentra glasses: ~1 fps, auto-exposure) -----------------------------
# main()'s photo fit passes exposure_knot_frames and the training frames' capture times, records the
# option, and its judge() scores held-out frames with gains interpolated from the training knots.
main_fn = next(node for node in ast.parse((HERE.parent / "spatial" / "service" / "worker.py").read_text(encoding="utf-8")).body if isinstance(node, ast.FunctionDef) and node.name == "main")
calls = sorted((node for node in ast.walk(main_fn) if isinstance(node, ast.Call) and getattr(node.func, "id", "") in ("refine_gaussians", "judge")),
               key=lambda node: node.lineno)  # source order: the LiDAR branch, then the photo one
photo_fit = [call for call in calls if call.func.id == "refine_gaussians"]
assert len(photo_fit) == 1, len(photo_fit)
fit_kw = {kw.arg: ast.unparse(kw.value) for kw in photo_fit[0].keywords}
assert fit_kw.get("exposure_knot_frames") == "options['exposure_knot_frames']", fit_kw.get("exposure_knot_frames")
assert fit_kw.get("times") == "[view_times(request, len(views))[i] for i in train]", fit_kw.get("times")
judged = [{kw.arg: ast.unparse(kw.value) for kw in call.keywords} for call in calls if call.func.id == "judge"]
assert len(judged) == 2 and all("exposure" in kw for kw in judged), judged  # the LiDAR branch and the photo one
assert "(refinement or {}).get('exposure')" in judged[1]["exposure"], judged[1]
assert "'exposure_knot_frames'" in ast.unparse(main_fn).split("applied = ", 1)[1].split("\n", 1)[0]  # in fit_options of reconstruction.json
rsource = (HERE.parent / "spatial" / "service" / "gaussian_refiner.py").read_text(encoding="utf-8")
enodes = [node for node in ast.parse(rsource).body if isinstance(node, ast.FunctionDef) and node.name in ("_hat", "exposure_gains")]
expo = {"np": np}
exec(compile(ast.Module(ast.parse("from __future__ import annotations").body + enodes, []), "gaussian_refiner.py", "exec"), expo)
# A 100-frame Mentra-like run in request order (no view_timestamps), every 8th held out (RECIPE): the
# knots sit at training-frame quantiles, so a held-out frame's gain is its training neighbours' blend.
frames = 100
held = worker["holdout_split"](frames, 8)
fit = [i for i in range(frames) if i not in held]
knot_times = np.unique(np.quantile(np.asarray(fit, float), np.linspace(0, 1, math.ceil(len(fit) / 4) + 1)))
log_gains = np.random.default_rng(5).normal(0, 0.2, (len(knot_times), 3))
model = {"knot_times": knot_times.tolist(), "log_gains": log_gains.tolist()}
gains = np.log(expo["exposure_gains"](model, held))
for view, gain in zip(held, gains):
    j = np.clip(np.searchsorted(knot_times, view, side="right") - 1, 0, len(knot_times) - 2)
    a = (view - knot_times[j]) / (knot_times[j + 1] - knot_times[j])
    assert np.allclose(gain, (1 - a) * log_gains[j] + a * log_gains[j + 1]), view
assert knot_times[0] == min(fit) and knot_times[-1] == max(fit) and not set(held) & set(fit)
# ---- Fit memory (gaussian_refiner): bytes per Gaussian, the VRAM budget, bf16 Adam moments, plumbing ----
rtree = ast.parse(rsource)
mem = {}
exec(compile(ast.Module(ast.parse("from __future__ import annotations").body + [
    node for node in rtree.body if isinstance(node, ast.FunctionDef) and node.name in ("fit_bytes_per_gaussian", "vram_gaussian_budget")],
    []), "gaussian_refiner.py", "exec"), mem)
bpg = mem["fit_bytes_per_gaussian"]
# SH 1: 23 floats; param + grad 2*4*23 = 184; moments 2*(4*3 + 4*20) = 184 fp32 (2*(12 + 2*20) = 104 bf16);
# activations 160 + SH 168; on screen 180 * 0.5 = 90.
assert bpg(1) == 184 + 184 + 160 + 168 + 90 == 786, bpg(1)
assert bpg(1, "bfloat16") == 184 + 104 + 160 + 168 + 90 == 706
assert bpg(1, "bfloat16", True) == 184 + 104 + 160 + 90 == 538
assert bpg(0) == 2 * 4 * 14 + 2 * (12 + 4 * 11) + 160 + 90 == 474 and bpg(0, recompute_colors=True) == bpg(0)
try:
    bpg(1, "float16")  # fp16 moments underflow (huge steps): refused, not silently fp32
    raise AssertionError("float16 must be refused")
except KeyError:
    pass
budget = mem["vram_gaussian_budget"]
free = 6.5 * 2**30  # an 8 GB laptop card with the desktop on it
assert budget(free, 600, 786) == int((free - 600 * 2**20) // (786 * 1.3)) == 6_214_695  # x1.3: reserved / allocated
assert budget(free, 600, 538) == 9_079_462 and budget(free, 600, 538) / budget(free, 600, 786) > 1.45
# 9b7cbe74's measured 798 B (allocated) with its 1.29 reserved / allocated: the planned peak fits what was free.
assert budget(7033 * 2**20, 600, 798) * 798 * 1.29 < 7033 * 2**20 < budget(7033 * 2**20, 600, 798, 1.0) * 798 * 1.29
assert budget(500 * 2**20, 600, 786) == 1  # nothing free: the seeds are the budget (0 would mean unlimited)
# Plumbing: the five memory options are off by default, cast from strings, and reach both fits.
wtree = ast.parse((HERE.parent / "spatial" / "service" / "worker.py").read_text(encoding="utf-8"))
mnodes = [node for node in wtree.body if (isinstance(node, ast.FunctionDef) and node.name in ("option", "fit_options"))
          or (isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "FIT_MEMORY_OPTIONS")]
knobs = {"os": os}
exec(compile(ast.Module(mnodes, []), "worker.py", "exec"), knobs)
memory_keys = knobs["FIT_MEMORY_OPTIONS"]
assert {key: knobs["fit_options"]({})[key] for key in memory_keys} == {
    "adam_state_dtype": "float32", "selective_adam": False, "recompute_colors": False, "vram_budget_margin_mb": 0.0,
    "bytes_per_gaussian": 0.0, "coarse_to_fine": False, "coarse_to_fine_fraction": 0.35, "prefetch_views": False}
on = knobs["fit_options"]({"adam_state_dtype": "bfloat16", "selective_adam": "true", "recompute_colors": 1,
                           "vram_budget_margin_mb": "600", "bytes_per_gaussian": "700", "coarse_to_fine": "true",
                           "coarse_to_fine_fraction": "0.4", "prefetch_views": True})
assert [on[key] for key in memory_keys] == ["bfloat16", True, True, 600.0, 700.0, True, 0.4, True], on
refine_fn = next(node for node in rtree.body if isinstance(node, ast.FunctionDef) and node.name == "refine_gaussians")
refine_defaults = dict(zip([arg.arg for arg in refine_fn.args.kwonlyargs], refine_fn.args.kw_defaults))
assert all(ast.literal_eval(refine_defaults[key]) == knobs["fit_options"]({})[key] for key in memory_keys)  # same "off" on both sides
unpack = "{key: options[key] for key in FIT_MEMORY_OPTIONS}"
# The LiDAR fit calls `fit` = blocks.fitter(request, refine_gaussians, ...): refine_gaussians itself unless fit_blocks is on.
fits = [node for node in ast.walk(wtree) if isinstance(node, ast.Call) and getattr(node.func, "id", "") in ("refine_gaussians", "fit")]
fitters = [node for node in ast.walk(wtree) if isinstance(node, ast.Call) and ast.unparse(node.func) == "blocks.fitter"]
assert len(fitters) == 1 and ast.unparse(fitters[0].args[1]) == "refine_gaussians"
assert len(fits) == 2 and all(any(kw.arg is None and ast.unparse(kw.value) == unpack for kw in call.keywords) for call in fits)
try:
    import torch
except ImportError:
    torch = None
    print("SKIP: torch is not installed, so LowPrecisionAdam was not run")
if torch is not None:
    mem["torch"] = torch
    exec(compile(ast.Module(ast.parse("from __future__ import annotations").body + [
        node for node in rtree.body if isinstance(node, ast.ClassDef) and node.name == "LowPrecisionAdam"], []),
        "gaussian_refiner.py", "exec"), mem)
    Adam16 = mem["LowPrecisionAdam"]
    torch.manual_seed(0)
    target = torch.randn(64, 3)

    def fit(make, steps=200, rows=None):
        param = torch.nn.Parameter(torch.zeros(64, 3))
        optimizer = make([{"params": [param], "lr": 0.05}])
        scheduler = torch.optim.lr_scheduler.LambdaLR(optimizer, lambda step: 1.0 - step / (2 * steps))  # as the fit does
        for _ in range(steps):
            optimizer.zero_grad(set_to_none=True)
            ((param - target) ** 2).sum().backward()
            optimizer.step() if rows is None else optimizer.step(rows)
            scheduler.step()
        return param.detach(), optimizer

    reference, _ = fit(lambda groups: torch.optim.Adam(groups, betas=(0.9, 0.99)))
    same, _ = fit(lambda groups: Adam16(groups, lr=0.05, betas=(0.9, 0.99)))
    assert torch.allclose(same, reference, atol=1e-6), (same - reference).abs().max()  # fp32 state: torch's Adam
    low, optimizer = fit(lambda groups: Adam16(groups, lr=0.05, betas=(0.9, 0.99), state_dtype=torch.bfloat16))
    state = next(iter(optimizer.state.values()))
    assert state["exp_avg"].dtype == state["exp_avg_sq"].dtype == torch.bfloat16 and low.dtype == torch.float32
    assert (low - target).abs().max() < 0.02 and (low - reference).abs().max() < 0.02, (low - target).abs().max()
    # gsplat's sample_add grows each moment with fp32 zeros (torch.cat promotes); recast() stores bf16 again.
    for key in ("exp_avg", "exp_avg_sq"):
        state[key] = torch.cat([state[key], torch.zeros(8, 3)])
    assert state["exp_avg"].dtype == torch.float32
    kept = state["exp_avg"][:64].clone()
    optimizer.recast()
    assert state["exp_avg"].dtype == torch.bfloat16 and torch.equal(state["exp_avg"][:64].float(), kept)
    # Selective: only the listed rows move, and the others keep value and moments bit for bit.
    rows = torch.tensor([3, 10, 40])
    _, optimizer = fit(lambda groups: Adam16(groups, lr=0.05, betas=(0.9, 0.99), state_dtype=torch.bfloat16), steps=1)
    param = optimizer.param_groups[0]["params"][0]
    before, moments = param.detach().clone(), {k: v.clone() for k, v in optimizer.state[param].items() if k != "step"}
    param.grad = torch.ones_like(param)
    optimizer.step(rows)
    moved = (param.detach() != before).any(dim=1)
    assert moved.nonzero().flatten().tolist() == rows.tolist()
    still = torch.ones(64, dtype=torch.bool)
    still[rows] = False
    assert all(torch.equal(optimizer.state[param][k][still], v[still]) for k, v in moments.items())
    selective, _ = fit(lambda groups: Adam16(groups, lr=0.05, betas=(0.9, 0.99)), rows=torch.arange(32))
    assert torch.equal(selective[32:], torch.zeros(32, 3)) and (selective[:32] - target[:32]).abs().max() < 0.02
    # ---- Fit speed: the coarse_to_fine schedule, exact K at the coarse sizes, the view prefetcher ----
    import contextlib
    speed = {"torch": torch, "np": np, "F": torch.nn.functional, "contextlib": contextlib, "Path": Path, "math": math}
    exec(compile(ast.Module(ast.parse("from __future__ import annotations").body + [
        node for node in rtree.body if getattr(node, "name", "") in (
            "_shrink", "coarse_to_fine_divisor", "coarse_view", "available_ram", "ViewPrefetcher")], []),
        "gaussian_refiner.py", "exec"), speed)
    divisor = speed["coarse_to_fine_divisor"]
    assert [divisor(s, 1000, 0.35) for s in (0, 174, 175, 349, 350, 999)] == [4, 4, 2, 2, 1, 1]
    assert {divisor(s, 1000, 0.0) for s in range(1000)} == {1} and divisor(0, 1, 0.35) == 4 and divisor(1, 1, 0.35) == 1
    # A ramp holding each pixel centre's x / y (+0.5 convention): area-averaged, a coarse pixel holds
    # its own centre in full-size pixels, so the coarse image agrees with K scaled per axis exactly.
    H, W = 287, 383  # odd: each side rounds on its own (72 x 96 at 1/4, 144 x 192 at 1/2)
    v, u = torch.meshgrid(torch.arange(H) + 0.5, torch.arange(W) + 0.5, indexing="ij")
    ramp = torch.stack([u, v, torch.zeros_like(u)], dim=-1)
    K = torch.tensor([[300.0, 0, 190.3], [0, 310.0, 140.7], [0, 0, 1]])
    point = torch.tensor([0.21, -0.13, 1.7])
    for d, size in ((4, (72, 96)), (2, (144, 192))):
        coarse, none, K_coarse = speed["coarse_view"](ramp, None, K, d)
        h, w = coarse.shape[:2]
        assert (h, w) == size and none is None and torch.equal(K, torch.tensor([[300.0, 0, 190.3], [0, 310.0, 140.7], [0, 0, 1]]))
        cv, cu = torch.meshgrid(torch.arange(h) + 0.5, torch.arange(w) + 0.5, indexing="ij")
        assert torch.allclose(coarse[..., 0], cu * W / w, atol=2e-3) and torch.allclose(coarse[..., 1], cv * H / h, atol=2e-3)
        full_px, coarse_px = (K @ point)[:2] / point[2], (K_coarse @ point)[:2] / point[2]
        assert torch.allclose(coarse_px, full_px * torch.tensor([w / W, h / H]), atol=1e-4), (coarse_px, full_px)
        assert torch.equal(K_coarse[2], K[2]) and K_coarse[0, 1] == 0
    # A coarse pixel is ignored when any full pixel under it is: one inside, one across a coarse edge.
    mask = torch.zeros(H, W, dtype=torch.bool)
    mask[100, 200] = True
    assert speed["coarse_view"](ramp, mask, K, 4)[1].nonzero().tolist() == [[25, 50]]
    mask[100, 199] = True  # spans coarse columns 49 and 50 (edge at 199.48)
    assert speed["coarse_view"](ramp, mask, K, 4)[1].nonzero().tolist() == [[25, 49], [25, 50]]
    # Prefetch ordering with a fake stream: view s arrives at step s, the next view's upload is
    # recorded before this step returns, the compute waits on exactly that upload, and a staging
    # slot is reused only after its previous upload finished (two slots: the pinned RAM bound).
    log = []

    class FakeEvent:
        def __init__(self, n):
            self.n = n

        def wait(self):
            log.append(("wait", self.n))

        def synchronize(self):
            log.append(("sync", self.n))

    class FakeStream:
        recorded = 0

        def record_event(self):
            FakeStream.recorded += 1
            log.append(("upload", FakeStream.recorded))
            return FakeEvent(FakeStream.recorded)

    views = [(torch.full((2, 2, 3), i, dtype=torch.uint8), None, torch.full((3,), i / 2), None) for i in range(3)]
    prefetcher = speed["ViewPrefetcher"](views, "cpu", stream=FakeStream())
    seen = []
    for step in range(7):
        got = prefetcher.get(step % 3, (step + 1) % 3 if step + 1 < 7 else None)
        seen.append((int(got[0][0, 0, 0]), float(got[2][0]), got[1], got[3]))
        assert len(prefetcher.pending) == (1 if step + 1 < 7 else 0)  # only the next view is in flight
    assert seen == [(s % 3, (s % 3) / 2, None, None) for s in range(7)], seen
    assert log[:6] == [("upload", 1), ("wait", 1), ("upload", 2), ("wait", 2), ("sync", 1), ("upload", 3)], log
    assert [entry for entry in log if entry[0] == "wait"] == [("wait", n) for n in range(1, 8)]
    for n in range(3, 8):  # upload n reuses upload n - 2's slot only after syncing it
        assert log.index(("sync", n - 2)) < log.index(("upload", n))
    assert isinstance(speed["available_ram"](), int)
# ---- Fit fixes (gaussian_refiner, the 2026-11-09 review): LR profile, per-visible regularisers, gauges, order ----
# Plumbing: every fix is off by default on both sides, reaches both fits, and evaluate() uses the rest.
fix_keys = ("lr_profile", "reg_per_visible", "pose_gauge", "affine_gauge", "shuffle_views")
wsource = (HERE.parent / "spatial" / "service" / "worker.py").read_text(encoding="utf-8")
assert 'FIT_MEMORY_OPTIONS += ("lr_profile", "reg_per_visible", "pose_gauge", "affine_gauge", "shuffle_views")' in wsource
assert {key: knobs["fit_options"]({})[key] for key in (*fix_keys, "holdout_pose_interp")} == {
    "lr_profile": "default", "reg_per_visible": False, "pose_gauge": False, "affine_gauge": False, "shuffle_views": False,
    "holdout_pose_interp": False}
assert all(ast.literal_eval(refine_defaults[key]) == knobs["fit_options"]({})[key] for key in fix_keys)
assert knobs["fit_options"]({"lr_profile": "gsplat", "pose_gauge": "true"})["pose_gauge"] is True
evaluate_fn = next(node for node in wtree.body if isinstance(node, ast.FunctionDef) and node.name == "evaluate")
scored = next(node for node in ast.walk(evaluate_fn) if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "evaluate_views")
assert {"shutter_rates", "shutter_readout_s", "shutter_turns"} <= {kw.arg for kw in scored.keywords}
assert "held_out_cameras(" in ast.unparse(evaluate_fn) and "holdout_capture_camera" in ast.unparse(evaluate_fn)
views_fn = next(node for node in rtree.body if isinstance(node, ast.FunctionDef) and node.name == "evaluate_views")
assert "rolling_shutter(render, alpha, Ks[0], rate" in ast.unparse(views_fn)  # pinhole renders warp like the fit's
refine_text = ast.unparse(refine_fn)
# mcmc_reg_stop: off on both sides, reaches both fits, and only zeroes MCMC's opacity_reg from refine_stop_iter on.
assert 'FIT_MEMORY_OPTIONS += ("mcmc_reg_stop", "flatten_floor")' in wsource and knobs["fit_options"]({})["mcmc_reg_stop"] is False
assert knobs["fit_options"]({})["flatten_floor"] == 0.0 and knobs["fit_options"]({"flatten_floor": 0.08})["flatten_floor"] == 0.08
assert ast.literal_eval(refine_defaults["mcmc_reg_stop"]) is False and knobs["fit_options"]({"mcmc_reg_stop": "1"})["mcmc_reg_stop"] is True
assert "mcmc_opacity_weight(opacity_reg, step, strategy.refine_stop_iter, mcmc_reg_stop)" in refine_text and '"export_cut"' in refine_text
reg = {}
exec(compile(ast.Module([node for node in rtree.body if isinstance(node, ast.FunctionDef) and node.name == "mcmc_opacity_weight"], []),
             "gaussian_refiner.py", "exec"), reg)
weight = reg["mcmc_opacity_weight"]
assert [weight(0.01, s, 7184, False) for s in (0, 7183, 7184, 8979)] == [0.01] * 4  # off: the fit as before
assert [weight(0.01, s, 7184, True) for s in (0, 7183, 7184, 8979)] == [0.01, 0.01, 0.0, 0.0]
assert "lr_factor(lr_profile, name, step, iterations)" in refine_text and "view_order(view_count, iterations, shuffle_views)" in refine_text
if torch is not None:
    fix = {"np": np, "math": math, "torch": torch}
    wanted_fix = {"lr_factor", "solid_grad", "flatten_term", "gauge_deltas_", "center_", "view_order",
                  "interpolate_pose_corrections", "se3_exp"}
    exec(compile(ast.Module(ast.parse("from __future__ import annotations").body + [
        node for node in rtree.body if (isinstance(node, ast.FunctionDef) and node.name in wanted_fix)
        or (isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") in ("GSPLAT_RATES", "PROBE_SCALE"))], []),
        "gaussian_refiner.py", "exec"), fix)
    # 1. LR schedule per group, through LambdaLR exactly as refine_gaussians builds it.
    assert fix["GSPLAT_RATES"] == {"scales": 5e-3, "quats": 1e-3, "opacities": 5e-2}
    steps = 1000
    for profile in ("default", "gsplat"):
        seen = {}
        for name in ("means", "scales", "quats", "opacities", "colors"):
            optimizer = torch.optim.Adam([torch.nn.Parameter(torch.zeros(1))], lr=1.0)
            scheduler = torch.optim.lr_scheduler.LambdaLR(
                optimizer, lr_lambda=lambda step, name=name: fix["lr_factor"](profile, name, step, steps))
            trace = []
            for _ in range(steps):
                trace.append(optimizer.param_groups[0]["lr"])
                optimizer.step()
                scheduler.step()
            seen[name] = np.array(trace)
        for name, trace in seen.items():
            if profile == "default":  # the original fit: every group cosine to 0.1x
                assert abs(trace[0] - 1) < 1e-9 and abs(trace[500] - 0.55) < 1e-9 and abs(trace[-1] - 0.1) < 1e-4, (name, trace[-1])
            elif name == "means":  # gsplat: exponential to 0.01x over the fit
                assert abs(trace[500] - 0.1) < 1e-9 and abs(trace[-1] - 0.01 ** (999 / 1000)) < 1e-9 and np.all(np.diff(trace) < 0)
            else:  # shapes, rotations, opacities, colours keep their rate to the end
                assert np.all(trace == 1.0), name
    try:
        fix["lr_factor"]("adam", "means", 0, 10)
        raise AssertionError("an unknown lr_profile must fail")
    except ValueError:
        pass
    # 2. Regulariser gradients on a toy population: 3M Gaussians, 200k drawn by a 384x288 view, each with
    # ~2 px of blend weight (depth complexity ~4). The photometric loss is a pixel mean, so its gradient on a
    # drawn Gaussian is ~(w / pixels) x O(0.1-1): the scale a regulariser must reach to count under Adam.
    torch.manual_seed(3)
    population, drawn, pixels = 3_000_000, 200_000, 384 * 288
    visible = torch.randperm(population)[:drawn]
    weights = torch.zeros(population)
    weights[visible] = torch.rand(drawn) * 8 + 0.5  # 0.5-8.5 px each
    weights[visible[: drawn // 4]] = 0.0  # drawn but occluded: no blend weight
    logits = torch.nn.Parameter(torch.logit(torch.rand(population) * 0.45 + 0.03))  # all below 0.5, like 99.3% of the fit
    photometric_scale = weights / pixels
    # Old: p(1 - p) mean over everyone at 2e-4. Its gradient is tiny and pushes every p < 0.5 DOWN.
    ((torch.sigmoid(logits) * (1 - torch.sigmoid(logits))).mean() * 2e-4).backward()
    old = logits.grad.clone()
    contributing = weights > 0
    assert torch.all(old > 0)  # descent lowers every opacity below 0.5: "gone", never "solid"
    assert float((old[contributing] / photometric_scale[contributing]).abs().max()) < 1e-4
    # New: solid_grad lifts every contributing Gaussian (descent raises its logit), leaves the rest alone, and
    # at binary_reg 0.1 is 0.3-2.5% of the photometric scale per Gaussian (p(1 - p) 0.03-0.25): heard, not dominant.
    new = fix["solid_grad"](logits.detach(), weights, pixels, 0.1)
    assert torch.all(new[contributing] < 0) and torch.all(new[~contributing] == 0)
    ratio = (new[contributing] / photometric_scale[contributing]).abs()
    assert 2e-3 < float(ratio.min()) and float(ratio.max()) < 0.03, (float(ratio.min()), float(ratio.max()))
    assert float(ratio.median()) > 1e3 * float((old[contributing] / photometric_scale[contributing]).abs().median())
    # The probe channel recovers w exactly: sum over pixels of a rendered ones channel = sum of blend weights.
    blend = torch.rand(50, 7) * 0.2  # 50 Gaussians x 7 pixels
    ones = torch.ones(50, 1, requires_grad=True)
    ((blend * ones).sum() * fix["PROBE_SCALE"]).backward()
    assert torch.allclose(ones.grad[:, 0] / fix["PROBE_SCALE"], blend.sum(dim=1))
    # flatten_term: only drawn Gaussians, only their shortest axis, ratio / drawn each; the old term was ~mm / extent / 3M.
    log_scales = torch.nn.Parameter(torch.log(torch.rand(population, 3) * 0.01 + 0.002))
    sizes = torch.exp(log_scales)
    fix["flatten_term"](sizes, visible).backward()
    grad = log_scales.grad
    shortest = sizes.detach().argmin(dim=1)
    rows = torch.arange(population)
    on = torch.zeros(population, dtype=torch.bool)
    on[visible] = True
    assert torch.all(grad[~on] == 0) and torch.all(grad[rows[on], shortest[on]] > 0)
    others = grad[on].clone()
    others[torch.arange(drawn), shortest[on]] = 0
    assert torch.all(others == 0)
    per_visible = grad[rows[on], shortest[on]] * drawn  # = shortest / longest
    assert torch.allclose(per_visible, (sizes.detach().amin(1) / sizes.detach().amax(1))[on], rtol=1e-3)
    log_scales.grad = None
    (torch.exp(log_scales).amin(dim=1).mean() / 5.0).backward()  # the old flatten_reg term, extent 5 m
    assert float(log_scales.grad.abs().max()) * drawn < 1e-3 * float(per_visible.min())
    # 3. Pose gauge: a shared rigid move of every camera comes out, relative corrections stay.
    torch.manual_seed(5)
    n = 40
    viewmats = fix["se3_exp"](torch.cat([torch.randn(n, 3) * 0.8, torch.randn(n, 3) * 6.0], dim=1).double())  # metres from the origin
    R, t = viewmats[:, :3, :3], viewmats[:, :3, 3]

    def from_world(xi):  # camera-frame nudges moving each camera by world twist xi (per view or shared): -Ad(V) xi
        w, v = xi[..., :3].expand(n, 3), xi[..., 3:].expand(n, 3)
        rw = (R @ w[..., None])[..., 0]
        return -torch.cat([rw, (R @ v[..., None])[..., 0] + torch.cross(t, rw, dim=-1)], dim=1)

    shared = torch.tensor([0.004, -0.002, 0.003, 0.006, -0.004, 0.002], dtype=torch.float64)  # ~0.3 deg, ~8 mm
    relative_world = torch.randn(n, 6, dtype=torch.float64) * 1e-3
    relative_world -= relative_world.mean(dim=0)
    relative = from_world(relative_world)
    deltas = [torch.nn.Parameter(d.clone()) for d in from_world(shared) + relative]
    fix["gauge_deltas_"](deltas, viewmats)
    assert torch.allclose(torch.stack([d.detach() for d in deltas]), relative, atol=1e-9)
    # Exact: cameras moved rigidly (C' = G C, so se3_exp(delta) = V G^-1 V^-1) are gauged back to ~zero.
    G = fix["se3_exp"](shared)
    exact = [torch.nn.Parameter(torch.zeros(6, dtype=torch.float64)) for _ in range(n)]
    first = from_world(shared)
    for i in range(n):  # a few fixed-point refinements of the first-order log
        target_m = viewmats[i] @ torch.linalg.inv(G) @ torch.linalg.inv(viewmats[i])
        xi = first[i].clone()
        for _ in range(4):
            residual = torch.linalg.inv(fix["se3_exp"](xi)) @ target_m
            xi = xi + torch.cat([torch.stack([residual[2, 1], residual[0, 2], residual[1, 0]]), residual[:3, 3]])
        assert torch.allclose(fix["se3_exp"](xi), target_m, atol=1e-10)
        exact[i].data.copy_(xi)
    before = torch.stack([d.detach() for d in exact])
    fix["gauge_deltas_"](exact, viewmats)
    left = torch.stack([d.detach() for d in exact])
    assert float(before[:, 3:].norm(dim=1).median()) > 5e-3  # ~cm before, as the corridor's shared offset
    assert float(left[:, 3:].norm(dim=1).max()) < 5e-4 and float(left[:, :3].norm(dim=1).max()) < 1e-5, left.abs().max()
    # Appearance gauge: the shared colour offset comes out, the per-view differences stay.
    spread = torch.full((8, 3, 4), 0.05) + torch.randn(8, 3, 4) * 0.01
    affines = [torch.nn.Parameter(a.clone()) for a in spread]
    fix["center_"](affines)
    centred = torch.stack([a.detach() for a in affines])
    assert float(centred.mean(dim=0).abs().max()) < 1e-7 and torch.allclose(centred, spread - spread.mean(dim=0), atol=1e-7)
    # 4. Held-out interpolation: training cameras' world corrections only, by capture time.
    rng_i = np.random.default_rng(11)
    count_i = 30
    raw = fix["se3_exp"](torch.cat([torch.randn(count_i, 3) * 0.5, torch.randn(count_i, 3) * 4], 1).double()).numpy()
    times_i = np.sort(rng_i.uniform(0, 30, count_i))
    held_i = np.arange(2, count_i - 1, 5)  # inside the training span (the ends clamp)
    fit_i = np.array([i for i in range(count_i) if i not in held_i])
    turn_m = fix["se3_exp"](torch.tensor([0.0, 0.003, 0.0, 0, 0, 0], dtype=torch.float64)).numpy()

    def correction(time):  # world-frame: a fixed small turn plus a drift growing linearly in time
        m = turn_m.copy()
        m[:3, 3] = [0.0004 * time, -0.0002 * time, 0.0001 * time]
        return m

    refined = np.stack([raw[i] @ np.linalg.inv(correction(times_i[i])) for i in fit_i])
    corrected = fix["interpolate_pose_corrections"](times_i[fit_i], raw[fit_i], refined, times_i[held_i], raw[held_i])
    truth = np.stack([raw[i] @ np.linalg.inv(correction(times_i[i])) for i in held_i])[:, :3, :4]
    assert np.abs(corrected - truth).max() < 1e-9, np.abs(corrected - truth).max()
    # A held-out camera's correction never depends on that camera (its pose, so neither its pixels): training ones only.
    moved = raw[held_i] @ fix["se3_exp"](torch.tensor([0.1, 0, 0, 0.2, 0, 0], dtype=torch.float64)).numpy()
    again = fix["interpolate_pose_corrections"](times_i[fit_i], raw[fit_i], refined, times_i[held_i], moved)
    full_c = lambda m: np.concatenate([m, np.tile([[[0, 0, 0, 1.0]]], (len(m), 1, 1))], axis=1)
    assert np.allclose(np.linalg.inv(raw[held_i]) @ full_c(corrected), np.linalg.inv(moved) @ full_c(again), atol=1e-9)
    assert np.allclose(fix["interpolate_pose_corrections"](times_i[fit_i], raw[fit_i], raw[fit_i], times_i[held_i], raw[held_i]),
                       raw[held_i][:, :3, :4], atol=1e-12)  # no fit correction: the ARKit cameras as they were
# 5. View order: unshuffled is video order; shuffled visits every view once per epoch, seeded and fresh per epoch.
order_ns = {"np": np}
exec(compile(ast.Module(ast.parse("from __future__ import annotations").body + [
    node for node in rtree.body if isinstance(node, ast.FunctionDef) and node.name == "view_order"], []), "gaussian_refiner.py", "exec"), order_ns)
view_order = order_ns["view_order"]
assert np.array_equal(view_order(7, 30), np.arange(30) % 7)
shuffled = view_order(7, 30, True)
assert len(shuffled) == 30 and np.array_equal(shuffled, view_order(7, 30, True))  # seeded: reproducible
epochs = [shuffled[i:i + 7] for i in range(0, 28, 7)]
assert all(sorted(epoch) == list(range(7)) for epoch in epochs) and len(set(shuffled[28:].tolist())) == 2
assert any(not np.array_equal(epochs[0], epoch) for epoch in epochs[1:]) and not np.array_equal(epochs[0], np.arange(7))
# ---- Geometry review (2026-11-09): held-out cameras, capture K pixel centres, depth resampling ----
assert knobs["fit_options"]({})["k_center_fix"] is False and knobs["fit_options"]({"k_center_fix": "1"})["k_center_fix"] is True
lidar_fn = next(node for node in wtree.body if isinstance(node, ast.FunctionDef) and node.name == "lidar_world")
lidar_fit = next(node for node in ast.walk(lidar_fn) if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "fit")
assert ast.unparse(lidar_fit.args[4]) == "k_gs[train]"  # gsplat gets the +0.5 K; seeding keeps the integer one
assert '"fitted_views": list(train)' in ast.unparse(lidar_fn).replace("'", '"')
assert 'mode="nearest")' not in rsource.replace("'", '"')  # legacy nearest (floor(i * in / out)) is half a pixel off
gnodes = [node for node in wtree.body if isinstance(node, ast.FunctionDef) and node.name in ("held_out_cameras", "nearest_resize")]
geo = {"np": np}
exec(compile(ast.Module(ast.parse("from __future__ import annotations").body + gnodes, []), "worker.py", "exec"), geo)
# nearest_resize samples each output pixel's centre: a 4x upsample repeats, a 2x downsample takes the second of each pair
src = np.arange(12, dtype=np.float32).reshape(3, 4)
assert np.array_equal(geo["nearest_resize"](src, (6, 8)), np.repeat(np.repeat(src, 2, 0), 2, 1))
assert np.array_equal(geo["nearest_resize"](np.arange(8.0)[None], (1, 4)), np.array([[1.0, 3.0, 5.0, 7.0]]))
if torch is not None:
    import torch.nn.functional as F
    for shape_in, shape_out in (((192, 256), (288, 384)), ((256, 192), (72, 96)), ((37, 53), (100, 70))):
        depth = np.random.default_rng(1).random(shape_in).astype(np.float32)
        exact = F.interpolate(torch.as_tensor(depth)[None, None], size=shape_out, mode="nearest-exact")[0, 0].numpy()
        assert np.array_equal(geo["nearest_resize"](depth, shape_out), exact), (shape_in, shape_out)
    geo["interpolate_pose_corrections"] = fix["interpolate_pose_corrections"]
    cams = np.concatenate([raw, raw[:2]])[:, :3, :4]  # 32 views
    times_h = list(np.linspace(0, 31, 32))
    held_h, train_h = [3, 10, 20], [i for i in range(32) if i not in (3, 10, 20)]
    shift = np.eye(4)
    shift[:3, 3] = [0.004, 0.0, -0.003]  # the fit moved every camera 5 mm (world frame)
    fitted_h = np.stack([np.vstack([cams[i], [0, 0, 0, 1]]) @ np.linalg.inv(shift) for i in train_h])[:, :3, :4]
    moved, used = geo["held_out_cameras"](cams, times_h, train_h, held_h, fitted_h, True)
    expected = np.stack([np.vstack([cams[i], [0, 0, 0, 1]]) @ np.linalg.inv(shift) for i in held_h])[:, :3, :4]
    assert used and np.abs(moved - expected).max() < 1e-5
    same, used = geo["held_out_cameras"](cams, times_h, train_h, held_h, fitted_h, False)
    assert not used and np.array_equal(same, cams[held_h].astype(np.float32))
print("photo quality self-check passed")
