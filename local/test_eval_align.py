"""Self-check for evaluate_views' held-out pose fit (spatial/service/gaussian_refiner.py), CPU only, behind a
fake gsplat (the real one is never imported): needs numpy + torch + plyfile + scipy + PIL, else it skips.
  CUDA_VISIBLE_DEVICES= /mnt/models/venv/bin/python -I local/test_eval_align.py
1. _shaded (SH evaluated outside rasterization() while the pose fit needs the camera centre's gradient)
   gives the same render and the same scores as rasterization()'s own SH path: a pure speedup.
2. align_tol (eval_pose_tol) stops the pose fit early, on 10-step boundaries; 0 runs every step.
"""
import math
import sys
import tempfile
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
try:
    import numpy as np
    import plyfile
    import scipy  # noqa: F401  (gaussian_refiner imports it)
    import torch
    from PIL import Image
except ImportError as missing:
    print(f"SKIP: {missing.name} is not installed, so evaluate_views' pose fit was not checked")
    sys.exit(0)

C0, C1 = 0.28209479177387814, 0.4886025119029199


def spherical_harmonics(degree, dirs, coeffs, masks=None):  # gsplat's degree <= 1 basis, its sign convention
    d = dirs / dirs.norm(dim=-1, keepdim=True)
    out = C0 * coeffs[..., 0, :]
    if degree >= 1:
        out = out + C1 * (-d[..., 1:2] * coeffs[..., 1, :] + d[..., 2:3] * coeffs[..., 2, :] - d[..., 0:1] * coeffs[..., 3, :])
    return out if masks is None else out * masks[..., None]


def rasterization(means, quats, scales, opacities, colors, viewmats, Ks, width, height, sh_degree=None,
                  render_mode="RGB", near_plane=0.01, **_):
    """Soft splats, differentiable in the camera; with sh_degree, colours from SH the way gsplat's packed
    path does it: campos indexed per drawn Gaussian (campos[camera_ids]), so its gradient is an index_put."""
    R, t = viewmats[0, :3, :3], viewmats[0, :3, 3]
    cam = means @ R.T + t
    ids = torch.where(cam[:, 2] > near_plane)[0]  # the "packed" Gaussians
    if sh_degree is not None:
        campos = torch.inverse(viewmats)[..., :3, 3]
        dirs = means[ids] - campos[torch.zeros_like(ids)]
        rgb = torch.clamp_min(spherical_harmonics(sh_degree, dirs, colors[ids]) + 0.5, 0.0)
    else:
        rgb = colors[ids]
    cam = cam[ids]
    u = Ks[0, 0, 0] * cam[:, 0] / cam[:, 2] + Ks[0, 0, 2]
    v = Ks[0, 1, 1] * cam[:, 1] / cam[:, 2] + Ks[0, 1, 2]
    sigma = Ks[0, 0, 0] * scales[ids].amax(dim=1) / cam[:, 2]
    py, px = torch.meshgrid(torch.arange(height) + 0.5, torch.arange(width) + 0.5, indexing="ij")
    bumps = torch.exp(-((px[..., None] - u) ** 2 + (py[..., None] - v) ** 2) / (2 * sigma ** 2)) * opacities[ids]
    weight = bumps.sum(-1, keepdim=True)
    render = (bumps @ rgb + 0.2 * (1 - weight.clamp(max=1))) / (1 + weight)
    if render_mode == "RGB+ED":
        render = torch.cat([render, (bumps @ cam[:, 2:3]) / weight.clamp_min(1e-6)], -1)
    return render[None], (weight / (1 + weight))[None], {}


fake = types.ModuleType("gsplat")
fake.spherical_harmonics = spherical_harmonics
fake.rendering = types.ModuleType("gsplat.rendering")
fake.rendering.rasterization = rasterization
sys.modules.update({"gsplat": fake, "gsplat.rendering": fake.rendering})
sys.path.insert(0, str(HERE.parent / "spatial" / "service"))
import gaussian_refiner as refiner  # noqa: E402


class CpuTorch(types.ModuleType):  # the refiner insists on CUDA: hand it the CPU under that name
    def __getattr__(self, name):
        return getattr(torch, name)


refiner.torch = CpuTorch("torch")
refiner.torch.cuda = types.SimpleNamespace(is_available=lambda: True)
refiner.torch.device = lambda *_: torch.device("cpu")
torch.manual_seed(0)
rng = np.random.default_rng(0)

# A toy scene: 80 SH-1 Gaussians a few metres in front of the camera, strongly view-dependent.
n, width, height = 80, 64, 48
K = np.array([[60.0, 0, 32], [0, 60.0, 24], [0, 0, 1]], np.float32)
fields = ["x", "y", "z", "opacity", "scale_0", "scale_1", "scale_2", "rot_0", "rot_1", "rot_2", "rot_3",
          "f_dc_0", "f_dc_1", "f_dc_2"] + [f"f_rest_{i}" for i in range(9)]
rows = np.zeros(n, dtype=[(name, "<f4") for name in fields])
points = np.column_stack([rng.uniform(-1.2, 1.2, n), rng.uniform(-0.9, 0.9, n), rng.uniform(2.5, 4.0, n)])
for i, axis in enumerate("xyz"):
    rows[axis] = points[:, i]
rows["opacity"], rows["rot_0"] = 2.0, 1.0
for i in range(3):
    rows[f"scale_{i}"] = math.log(0.12)
    rows[f"f_dc_{i}"] = rng.uniform(-1.5, 1.5, n)
for i in range(9):
    rows[f"f_rest_{i}"] = rng.uniform(-1.0, 1.0, n)
truth = np.eye(4, dtype=np.float32)[:3]
nudged = refiner.se3_exp(torch.tensor([0.01, -0.008, 0.005, 0.03, -0.02, 0.01])).numpy()[:3] @ np.eye(4, dtype=np.float32)

with tempfile.TemporaryDirectory() as folder:
    folder = Path(folder)
    plyfile.PlyData([plyfile.PlyElement.describe(rows, "vertex")], text=False).write(folder / "scene.ply")
    splat, near, far = refiner._load_splat(folder / "scene.ply", torch.device("cpu"))
    assert splat["sh_degree"] == 1
    with torch.no_grad():  # the photo: the scene from the true camera (the scored camera is nudged off it)
        photo = rasterization(**{k: v for k, v in splat.items() if k != "rasterize_mode"}, viewmats=torch.eye(4)[None],
                              Ks=torch.as_tensor(K)[None], width=width, height=height)[0][0].clamp(0, 1)
    Image.fromarray((photo.numpy() * 255).round().astype(np.uint8)).save(folder / "photo.png")

    # 1a. One differentiable render: same pixels bit for bit, the same pose gradient (another summation order).
    def render_and_grad(shade):
        delta = torch.zeros(6, requires_grad=True)
        view = refiner.se3_exp(delta)[None] @ torch.as_tensor(np.vstack([nudged, [0, 0, 0, 1]]).astype(np.float32))[None]
        image = rasterization(**{k: v for k, v in shade(splat, view).items() if k != "rasterize_mode"}, viewmats=view,
                              Ks=torch.as_tensor(K)[None], width=width, height=height)[0]
        (image - photo).abs().mean().backward()
        return image.detach(), delta.grad

    new_image, new_grad = render_and_grad(refiner._shaded)
    old_image, old_grad = render_and_grad(lambda s, v: s)
    assert torch.equal(new_image, old_image)
    assert torch.allclose(new_grad, old_grad, rtol=1e-5, atol=1e-9), (new_grad, old_grad)
    assert refiner._shaded(splat, torch.eye(4)[None]) is splat  # no gradient wanted: rasterization() shades
    flat = {k: v for k, v in splat.items() if k != "sh_degree"}
    assert refiner._shaded(flat, torch.eye(4, requires_grad=True)[None]) is flat  # no SH: nothing to do

    # 1b. evaluate_views end to end: every score the same with and without _shaded.
    def score(shade, **kw):
        refiner._shaded = shade
        return refiner.evaluate_views(folder / "scene.ply", [str(folder / "photo.png")], nudged[None], K[None], None,
                                      max_side=64, align_steps=40, **kw)[0]

    shaded = refiner._shaded
    new, old = score(shaded), score(lambda s, v: s)
    refiner._shaded = shaded
    assert new == old, {k: (new[k], old[k]) for k in new if new[k] != old[k]}
    assert new["align_steps_run"] == 40 and new["psnr_aligned"] > new["psnr_color"], new  # the fit did align

    # 2. Early stop: a loose tolerance ends on a 10-step boundary, before the budget; 0 runs every step.
    early = score(shaded, align_tol=1.0)
    assert early["align_steps_run"] == 10 and early["psnr_aligned"] is not None, early
    assert score(shaded, align_tol=0.0) == new
    print(f"eval align OK: _shaded scores identical (aligned {new['psnr_aligned']} dB vs raw {new['psnr']} dB), "
          f"max pose-gradient difference {float((new_grad - old_grad).abs().max()):.2e}; early stop at "
          f"{early['align_steps_run']} steps")
