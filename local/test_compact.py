"""Self-check for spatial/service/compact.py (contribution pruning and the SPZ export), CPU only: needs
numpy + torch (plyfile for the PLY -> .spz file path, else that part is skipped).
  python -I local/test_compact.py
  CUDA_VISIBLE_DEVICES= /mnt/models/venv/bin/python -I local/test_compact.py
"""
import ast
import gzip
import math
import re
import struct
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SERVICE = HERE.parent / "spatial" / "service"
try:
    import numpy as np
    import torch
except ImportError:
    print("SKIP: numpy/torch are not installed, so compact.py was not checked")
    sys.exit(0)
sys.path.insert(0, str(SERVICE))
import compact  # noqa: E402

torch.manual_seed(0)
rng = np.random.default_rng(0)


def rasterize(means, quats, scales, opacities, colors, viewmats, Ks, width, height, **_):
    """compact.render_cpu behind gsplat rasterization()'s signature (what the refiner passes)."""
    image, alpha = compact.render_cpu(means, quats, scales, opacities, colors, viewmats[0], Ks[0], width, height)
    return image[None], alpha[None, ..., None], {}


def look_at(eye, target=(0.0, 0.0, 0.0)):
    """OpenCV world-to-camera (x right, y down, z forward), world +Y up."""
    eye, target = np.asarray(eye, float), np.asarray(target, float)
    forward = (target - eye) / np.linalg.norm(target - eye)
    right = np.cross(forward, [0.0, 1.0, 0.0])
    right /= np.linalg.norm(right)
    down = np.cross(forward, right)
    R = np.stack([right, down, forward])
    viewmat = np.eye(4)
    viewmat[:3, :3], viewmat[:3, 3] = R, -R @ eye
    return torch.as_tensor(viewmat, dtype=torch.float32)


K = torch.tensor([[60.0, 0, 32], [0, 60.0, 24], [0, 0, 1]])
W, H = 64, 48

# ---- contribution scoring on a synthetic scene ------------------------------------------------------
# 0: a big opaque disc in front; 1: the same size right behind it (hidden); 2: a small one off to the
# side (visible, few pixels); 3: behind the camera (never drawn).
splat = {"means": torch.tensor([[0.0, 0, 0], [0, 0, 0.5], [0.6, 0.3, 0], [0, 0, -5]]),
         "quats": torch.tensor([[1.0, 0, 0, 0]] * 4),
         "scales": torch.tensor([[0.25, 0.25, 0.01], [0.06, 0.06, 0.01], [0.03, 0.03, 0.03], [0.2, 0.2, 0.2]]),
         "opacities": torch.tensor([0.99, 0.99, 0.9, 0.9])}
rgb = torch.tensor([[1.0, 0, 0], [0, 1.0, 0], [0, 0, 1.0], [1.0, 1, 1]])
viewmat = look_at((0.0, 0.0, -2.0))
camera = lambda view: (viewmat, K, W, H)
truth, _ = compact.render_cpu(*splat.values(), rgb, viewmat, K, W, H)
scores, psnr = compact.view_contributions(rasterize, splat, [0, 1], camera, lambda view: rgb,
                                          lambda view: (truth, None))
image, alpha = compact.render_cpu(*splat.values(), torch.ones(4, 1), viewmat, K, W, H)
assert abs(float(scores.sum()) - 2 * float(alpha.sum())) < 1e-3, (scores, alpha.sum())  # sum_i w_i(p) = alpha(p)
assert scores[0] > 50 * scores[1], scores  # occluded: almost no weight
assert scores[2] > 1.0 and scores[3] == 0.0, scores
assert psnr > 60, psnr  # rendered against its own render
_, pruned_psnr = compact.view_contributions(rasterize, splat, [0], camera, lambda view: rgb,
                                            lambda view: (truth, None), drop=torch.tensor([False, False, True, False]),
                                            scores=False)
assert 10 < pruned_psnr < psnr, pruned_psnr  # dropping the visible blue Gaussian costs PSNR
_, hidden_psnr = compact.view_contributions(rasterize, splat, [0], camera, lambda view: rgb,
                                            lambda view: (truth, None), drop=torch.tensor([False, True, False, True]),
                                            scores=False)
assert hidden_psnr > 35, hidden_psnr  # dropping the hidden and the unseen ones costs (almost) nothing
summary = compact.score_summary(scores)
assert summary["count"] == 4 and summary["zero_fraction"] == 0.25 and sum(summary["histogram"]["counts"]) == 4, summary
assert len(summary["histogram"]["edges"]) == len(summary["histogram"]["counts"]) + 1

# compositing matches the closed form for one Gaussian at the image centre: alpha = opacity there
one, one_alpha = compact.render_cpu(torch.zeros(1, 3), torch.tensor([[1.0, 0, 0, 0]]), torch.full((1, 3), 0.1),
                                    torch.tensor([0.5]), torch.ones(1, 1), viewmat, K, W, H)
assert 0.48 < float(one_alpha.max()) <= 0.5  # pixel centres at +0.5: peak 0.5 px off, float(one_alpha.max())
two, two_alpha = compact.render_cpu(torch.tensor([[0.0, 0, 0], [0, 0, 0.1]]), torch.tensor([[1.0, 0, 0, 0]] * 2),
                                    torch.full((2, 3), 0.1), torch.tensor([0.5, 0.5]), torch.tensor([[1.0], [0.0]]),
                                    viewmat, K, W, H)
assert abs(float(two_alpha.max()) - 0.75) < 0.03 and abs(float(two.max()) - 0.5) < 0.02  # front-to-back
# chunked compositing (many tiny chunks) equals one chunk
cloud = {"means": torch.randn(400, 3) * 0.4, "quats": torch.randn(400, 4), "scales": torch.rand(400, 3) * 0.05 + 0.01,
         "opacities": torch.rand(400) * 0.9 + 0.05}
colors = torch.rand(400, 3)
whole, _ = compact.render_cpu(*cloud.values(), colors, viewmat, K, W, H)
pieces, _ = compact.render_cpu(*cloud.values(), colors, viewmat, K, W, H, pairs_per_chunk=500)
assert torch.allclose(whole, pieces, atol=1e-3), float((whole - pieces).abs().max())

# ---- prune keeps the top fraction --------------------------------------------------------------------
values = torch.rand(1000)
drop = compact.prune_mask(values, 0.3)
assert int(drop.sum()) == 300 and values[drop].max() <= values[~drop].min()
among = torch.arange(1000) % 2 == 0
drop = compact.prune_mask(values, 0.5, among)
assert int(drop.sum()) == 250 and not drop[~among].any()
assert values[drop].max() <= values[among & ~drop].min()
assert not compact.prune_mask(values, 0.0).any() and compact.prune_mask(values, 1.0).all()
# the prune lands on an MCMC refine step inside its window (relocation the same step), or nowhere
assert compact.prune_step(14000, 0.6, 1166, 11200, 100) == 8400
assert compact.prune_step(14000, 0.95, 1166, 11200, 100) == 11100
assert compact.prune_step(14000, 0.01, 1166, 11200, 100) == 1200
assert compact.prune_step(600, 0.6, 100, 200, 100) is None  # no refine step strictly inside (100, 200)

# ---- SPZ: quantisation round trip within bounds, layout readable back ---------------------------------
n = 5000
source = {"means": rng.uniform(-30, 30, (n, 3)), "log_scales": rng.uniform(-9, 0, (n, 3)),
          "quats_wxyz": rng.normal(size=(n, 4)), "opacity_logits": rng.uniform(-5, 5, n),
          "f_dc": rng.uniform(-1.7, 1.7, (n, 3)), "f_rest": rng.uniform(-0.5, 0.5, (n, 9))}
data, bits = compact.spz_bytes(**source, antialiased=True)
assert bits == 12
raw = gzip.decompress(data)
magic, version, count, degree, fbits, flags, reserved = struct.unpack_from("<IIIBBBB", raw)
assert (magic, version, count, degree, fbits, flags, reserved) == (0x5053474E, 2, n, 1, 12, 1, 0)
assert len(raw) == 16 + n * (9 + 1 + 3 + 3 + 3 + 9)  # what the viewer's deserializePackedGaussians checks
back = compact.read_spz(data)
assert np.abs(back["means"] - source["means"]).max() <= 0.5 / 4096 + 1e-9
assert np.abs(back["log_scales"] - source["log_scales"]).max() <= 0.5 / 16 + 1e-9
assert np.abs(compact._sigmoid(back["opacity_logits"]) - compact._sigmoid(source["opacity_logits"])).max() <= 0.5 / 255 + 1e-6
assert np.abs(back["f_dc"] - source["f_dc"]).max() <= 0.5 / 255 / 0.15 + 1e-9
assert np.abs(back["f_rest"] - source["f_rest"]).max() <= 0.5 / 128 + 1e-9  # 8-bit SH
error = compact.quantisation_error(source, back)
# v2 stores x, y, z and rebuilds w = sqrt(1 - |xyz|^2): ill-conditioned as w -> 0 (v3's smallest-three
# fixes it, but the vendored viewer reads v1-2 only), so the tail is degrees, the median well under 1
assert error["rotation_deg"]["p50"] < 1.0 and error["rotation_deg"]["max"] < 15.0, error
assert error["position_mm"]["max"] < 0.13 and error["scale_percent"]["max"] < 3.2, error
assert error["dc_colour_8bit"]["max"] < 0.95, error  # one colour step is 1.88 / 255 of RGB (0.15 scale)
coarse = compact.read_spz(compact.spz_bytes(**source, sh_bits=5)[0])
assert np.abs(coarse["f_rest"] - source["f_rest"]).max() <= 4.5 / 128 + 1e-9  # Niantic's 5-bit buckets
dc_only = compact.read_spz(compact.spz_bytes(**{**source, "f_rest": None})[0])
assert dc_only["sh_degree"] == 0 and dc_only["f_rest"].shape == (n, 0)
far = compact.read_spz(compact.spz_bytes(**{**source, "means": source["means"] * 200})[0])  # +-6 km: range over precision
assert far["fractional_bits"] < 12 and np.abs(far["means"] - source["means"] * 200).max() <= 0.5 / (1 << far["fractional_bits"]) + 1e-9
try:
    compact.read_spz(gzip.compress(raw[:-1]))
    raise AssertionError("a truncated SPZ was accepted")
except ValueError:
    pass

# the decoded splat renders like the original (held-out-like view of a random cloud)
torch_of = lambda d: [torch.as_tensor(np.asarray(x), dtype=torch.float32) for x in d]
small = {key: value[:2000] * (0.02 if key == "means" else 1) for key, value in source.items()}
small["log_scales"] = np.log(rng.uniform(0.005, 0.03, (2000, 3)))
decoded = compact.read_spz(compact.spz_bytes(**small)[0])
renders = []
for d in (small, decoded):
    means, quats, log_scales, logits, dc, rest = torch_of((d["means"], d["quats_wxyz"], d["log_scales"], d["opacity_logits"],
                                                           d["f_dc"], d["f_rest"]))
    eye = torch.tensor([0.1, -0.2, -2.0])
    colors = compact.sh_colors(dc, rest, means, eye)
    renders.append(compact.render_cpu(means, quats, log_scales.exp(), torch.sigmoid(logits), colors,
                                      look_at(eye.numpy()), K, W, H)[0].clamp(0, 1))
fidelity = -10 * math.log10(float(torch.mean(torch.square(renders[0] - renders[1]))))
assert fidelity > 40, fidelity

# ---- PLY -> scene.spz file (needs plyfile) -----------------------------------------------------------
try:
    from plyfile import PlyData, PlyElement
except ImportError:
    print("SKIP: plyfile is not installed, so write_spz on a PLY was not run")
else:
    with tempfile.TemporaryDirectory() as folder:
        rows = np.zeros(n, dtype=[(name, "<f4") for name in ("x", "y", "z", "f_dc_0", "f_dc_1", "f_dc_2", "opacity",
                                                             "scale_0", "scale_1", "scale_2", "rot_0", "rot_1", "rot_2", "rot_3")]
                        + [(f"f_rest_{i}", "<f4") for i in range(9)])
        for i, name in enumerate("xyz"):
            rows[name] = source["means"][:, i]
        for i in range(3):
            rows[f"f_dc_{i}"], rows[f"scale_{i}"] = source["f_dc"][:, i], source["log_scales"][:, i]
        for i in range(4):
            rows[f"rot_{i}"] = source["quats_wxyz"][:, i]
        for i in range(9):  # Inria layout: f_rest_<channel * 3 + k>
            rows[f"f_rest_{i}"] = source["f_rest"][:, i]
        rows["opacity"] = source["opacity_logits"]
        ply, spz = Path(folder) / "scene-splat.ply", Path(folder) / "scene.spz"
        PlyData([PlyElement.describe(rows, "vertex")], text=False).write(ply)
        report = compact.write_spz(ply, spz, antialiased=True)
        assert spz.stat().st_size == report["bytes"] and report["gaussians"] == n and report["sh_degree"] == 1
        assert report["ratio_vs_full_ply"] > 2.5, report  # 92 B/Gaussian fp32 SH1 vs <= 28 B before gzip
        assert compact.read_spz(spz.read_bytes())["antialiased"]
        assert report["quantisation_error"]["position_mm"]["max"] < 0.13
        print(f"write_spz: {n} Gaussians, {report['bytes_per_gaussian']} B/Gaussian, {report['ratio_vs_full_ply']}x smaller")

# ---- refine_gaussians' prune glue on the CPU, behind a fake gsplat (needs plyfile + scipy) -------------
try:
    import plyfile  # noqa: F401
    import scipy  # noqa: F401
except ImportError:
    print("SKIP: plyfile/scipy are not installed, so refine_gaussians' pruning was not run")
else:
    import types

    events = []

    class FakeStrategy:  # gsplat's schedule attributes; MCMC's relocation of dead slots, no growth
        def __init__(self, refine_start_iter, refine_stop_iter, refine_every, min_opacity=0.005, cap_max=None, **_):
            self.refine_start_iter, self.refine_stop_iter, self.refine_every = refine_start_iter, refine_stop_iter, refine_every
            self.min_opacity, self.cap_max = min_opacity, cap_max

        def initialize_state(self, **_):
            return {}

        def check_sanity(self, *_):
            pass

        def step_pre_backward(self, **_):
            pass

        def step_post_backward(self, params, step, **_):
            if self.cap_max is not None and self.refine_start_iter < step < self.refine_stop_iter and step % self.refine_every == 0:
                dead = torch.sigmoid(params["opacities"].data) <= self.min_opacity
                params["opacities"].data[dead] = 0.0  # "relocated": alive again
                events.append((step, int(dead.sum())))

    def remove(params, optimizers, state, mask):
        for name in list(params.keys()):
            params[name] = torch.nn.Parameter(params[name].data[~mask])
            optimizers[name].param_groups[0]["params"] = [params[name]]
            optimizers[name].state.clear()

    def fake_rasterization(colors, render_mode="RGB", **kwargs):
        render, alpha, info = rasterize(colors=colors, **{k: kwargs[k] for k in (
            "means", "quats", "scales", "opacities", "viewmats", "Ks", "width", "height")})
        return render, alpha, info

    fake = types.ModuleType("gsplat")
    fake.spherical_harmonics = None
    fake.rendering = types.ModuleType("gsplat.rendering")
    fake.rendering.rasterization = fake_rasterization
    fake.strategy = types.ModuleType("gsplat.strategy")
    fake.strategy.DefaultStrategy = FakeStrategy
    fake.strategy.MCMCStrategy = type("MCMCStrategy", (FakeStrategy,), {})  # the refiner subclasses it
    fake.strategy.ops = types.SimpleNamespace(remove=remove, _multinomial_sample=None)
    sys.modules.update({"gsplat": fake, "gsplat.rendering": fake.rendering, "gsplat.strategy": fake.strategy})
    import gaussian_refiner as refiner  # noqa: E402

    class CpuTorch(types.ModuleType):  # the refiner insists on CUDA: hand it the CPU under that name
        def __getattr__(self, name):
            return getattr(torch, name)

    refiner.torch = CpuTorch("torch")
    refiner.torch.device = lambda *_: torch.device("cpu")
    refiner.torch.cuda = types.SimpleNamespace(
        is_available=lambda: True, reset_peak_memory_stats=lambda: None, mem_get_info=lambda: (8 << 30, 8 << 30),
        memory_allocated=lambda: 0, memory_reserved=lambda: 0, max_memory_allocated=lambda: 0, max_memory_reserved=lambda: 0)

    count, w, h = 300, 32, 24
    seed = np.zeros(count, dtype=[(name, "<f4") for name in refiner.SEED_FIELDS])
    points = rng.uniform(-0.5, 0.5, (count, 3))
    for i, name in enumerate("xyz"):
        seed[name] = points[:, i]
    for i in range(3):
        seed[f"f_dc_{i}"] = rng.uniform(-1, 1, count)
        seed[f"scale_{i}"] = np.log(0.04)
    seed["rot_0"], seed["opacity"] = 1.0, rng.uniform(-2, 3, count)
    small_k = np.array([[30.0, 0, 16], [0, 30.0, 12], [0, 0, 1]], np.float32)
    cameras = np.stack([look_at((2 * math.sin(a), 0.3, -2 * math.cos(a))).numpy()[:3] for a in np.linspace(-0.4, 0.4, 4)])
    intrinsics = np.repeat(small_k[None], 4, axis=0)
    truth_splat = [torch.as_tensor(np.asarray(x), dtype=torch.float32) for x in (
        points, np.tile([1.0, 0, 0, 0], (count, 1)), np.full((count, 3), 0.04), np.full(count, 0.8))]
    photos = [(compact.render_cpu(*truth_splat, torch.rand(count, 3), torch.as_tensor(np.vstack([c, [0, 0, 0, 1]]), dtype=torch.float32),
                                  torch.as_tensor(small_k), w, h)[0].clamp(0, 1) * 255).round().to(torch.uint8).numpy() for c in cameras]
    with tempfile.TemporaryDirectory() as folder:
        source = Path(folder) / "seed.ply"
        plyfile.PlyData([plyfile.PlyElement.describe(seed, "vertex")], text=False).write(source)
        fit = lambda densify, **kw: refiner.refine_gaussians(source, Path(folder) / f"{densify}.ply", photos, cameras, intrinsics,
                                                             iterations=300, max_side=32, densify=densify, min_opacity=0.01, **kw)
        beats, refiner.BEAT_S = [], 0  # heartbeat: every step reports (steps done, steps, Gaussians)
        plain = fit("mcmc", on_progress=lambda *beat: beats.append(beat))
        refiner.BEAT_S = 30.0
        assert len(beats) == 300 and beats[0][:2] == (1, 300) and beats[-1] == (300, 300, plain["fitted_population"]), beats[-1]
        assert plain["prune"] is None and plain["prune_final"] is None  # off by default
        # mcmc_reg_stop: the same fit up to refine_stop_iter (240), then no opacity_reg: no more fade under the cut.
        stopped = fit("mcmc", mcmc_reg_stop=True)
        cut, cut_stopped = plain["export_cut"], stopped["export_cut"]
        assert cut["mcmc_reg_stop"] is False and cut_stopped["mcmc_reg_stop"] is True
        assert cut["below_at_refine_stop"] == cut_stopped["below_at_refine_stop"] is not None, (cut, cut_stopped)
        assert cut_stopped["below_at_end"] <= cut["below_at_end"], (cut, cut_stopped)
        assert plain["optimized_gaussians"] == count - cut["below_at_end"]  # the cut is what the PLY leaves out
        # mcmc_dead_opacity: MCMC's relocation floor (gsplat's 0.005 unless set), reported with the cut.
        floors, init = [], fake.strategy.MCMCStrategy.__init__
        fake.strategy.MCMCStrategy.__init__ = lambda self, **kw: floors.append(kw["min_opacity"]) or init(self, **kw)
        floored = fit("mcmc", mcmc_dead_opacity=0.01)
        fake.strategy.MCMCStrategy.__init__ = init
        assert cut["mcmc_dead_opacity"] == 0.005 and floored["export_cut"]["mcmc_dead_opacity"] == floors[0] == 0.01, floors
        events.clear()
        report = fit("mcmc", prune_fraction=0.4, prune_at=0.6, prune_final=0.3)
        prune, final = report["prune"], report["prune_final"]
        assert prune["at_step"] == 200 and prune["pruned"] == 120 and prune["population_before"] == count, prune
        assert any(step == 200 and n >= 120 for step, n in events), events  # relocated the same step
        assert report["fitted_population"] == count  # MCMC keeps the cap: the slots were relocated
        assert prune["train_psnr_after_prune"] <= prune["train_psnr_before"] + 0.05, prune
        assert prune["scores"]["count"] == count and sum(prune["scores"]["histogram"]["counts"]) == count
        assert final["pruned"] == round(0.3 * final["scores"]["count"]), final
        assert report["optimized_gaussians"] == final["scores"]["count"] - final["pruned"], (report["optimized_gaussians"], final)
        written = plyfile.PlyData.read(Path(folder) / "mcmc.ply")["vertex"].count
        assert written == report["optimized_gaussians"]
        default = fit("default", prune_fraction=0.5, prune_at=0.6)
        assert default["prune"]["at_step"] == 200 and default["fitted_population"] == count - default["prune"]["pruned"] == 150
        print(f"refine_gaussians prune: train PSNR {prune['train_psnr_before']} -> {prune['train_psnr_after_prune']} dB "
              f"at 40% pruned; final prune kept {report['optimized_gaussians']} of {final['scores']['count']}")

# ---- options: default off, plumbed through -------------------------------------------------------------
refiner = ast.parse((SERVICE / "gaussian_refiner.py").read_text(encoding="utf-8"))
refine = next(node for node in refiner.body if isinstance(node, ast.FunctionDef) and node.name == "refine_gaussians")
defaults = {arg.arg: ast.literal_eval(value) for arg, value in zip(refine.args.kwonlyargs, refine.args.kw_defaults)}
assert defaults["prune_fraction"] == 0.0 and defaults["prune_final"] == 0.0 and defaults["prune_at"] == 0.6, defaults
worker = (SERVICE / "worker.py").read_text(encoding="utf-8")
for key, env, default in (("prune_fraction", "SPATIAL_PRUNE_FRACTION", "0.0"), ("prune_at", "SPATIAL_PRUNE_AT", "0.6"),
                          ("prune_final", "SPATIAL_PRUNE_FINAL", "0.0"), ("compact_splat", "SPATIAL_COMPACT_SPLAT", "True")):
    assert re.search(rf'option\(request, "{key}", "{env}", {default}\)', worker), key
assert re.search(r'FIT_MEMORY_OPTIONS \+= \("prune_fraction", "prune_at", "prune_final"\)', worker)
assert '"compact_splat"' in worker and "scene.spz" in worker
# ---- worker's fit heartbeat: rate, time left, and the status bar between its two ends ---------------------
source = ast.get_source_segment(worker, next(node for node in ast.parse(worker).body
                                             if isinstance(node, ast.FunctionDef) and node.name == "fit_progress"))
said, ticks, mib = [], iter([0.0, 30.0, 60.0]), 1 << 20
space = {"time": types.SimpleNamespace(monotonic=lambda: next(ticks)), "status": lambda *args: said.append(args),
         "torch": types.SimpleNamespace(cuda=types.SimpleNamespace(mem_get_info=lambda: (2048 * mib, 8192 * mib),
                                                                   memory_allocated=lambda: 4096 * mib))}
exec(source, space)
report = space["fit_progress"](30, 83)
report(100, 1000, 5000)
report(400, 1000, 6000)
assert said[0][:2] == ("running", 35) and said[1][:2] == ("running", 51), said
assert "step 400/1000, 10.0 steps/s, 6,000 Gaussians, about 1 min left" in said[1][2], said
assert worker.count("on_progress=fit_progress(") == 2  # both fits (LiDAR and photo) report
print("compact OK")
