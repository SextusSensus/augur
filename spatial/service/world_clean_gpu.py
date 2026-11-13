"""GPU second pass after world_clean.py (off by default; run it by hand until its A/B passes).

The CPU cleaner removes Gaussians; the fit had leaned on some of them, so the photos it explained now show
holes and seams. This pass waits for the GPU (worker.gpu_slot, never beside a fit), then:
1. refits clean/scene-splat-clean.ply to the training photos for a few thousand steps with no growth and
   no pruning (refine_gaussians(refit=True)): opacities, colours, sizes and rotations recover, centres move
   at a tenth of the usual rate, and every axis stays under max_gaussian_m (0.10 m by default);
2. scores the original fit, the CPU-clean splat and the refit one on the held-out photos with the worker's
   own evaluate() (full resolution, raw PSNR/SSIM, the same protocol as reconstruction.json "evaluation").
Writes clean/scene-splat-clean-tuned.ply, clean/scene-clean-tuned.spz and clean/clean_gpu_report.json.
Never overwrites the fit's files or the CPU cleaner's. The tuned splat is real (fitted to real photos only).
Use it only where the report shows held-out PSNR no worse than the CPU-clean splat.

  /mnt/models/venv/bin/python -I spatial/service/world_clean_gpu.py /data/local/spatial-jobs/<job id> [--steps 3000]
  /mnt/models/venv/bin/python -I spatial/service/world_clean_gpu.py --selftest
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[2] / "local")]  # worker imports both


def local(url: str) -> Path:
    return Path("/data") / url.split("://", 1)[1]  # gs://local/... is LOCAL_STORAGE_ROOT/local/...


def score_keys(block: dict) -> dict:
    return {k: block.get(k) for k in ("holdout_psnr", "holdout_ssim", "holdout_psnr_ci95", "train_psnr", "holdout_depth_residual_m")}


def lidar_votes(points, depths, extrinsics, intrinsics, tol: float = 0.10):
    """(through, at, nearer) view counts per world point: the LiDAR measured a surface over `tol` m behind it,
    within `tol` of it, or over `tol` m in front of it (the point is hidden behind a measured surface)."""
    through, at, nearer = (np.zeros(len(points), np.int32) for _ in range(3))
    for depth, e, k in zip(depths, extrinsics, intrinsics):
        depth, e, k = np.asarray(depth), np.asarray(e, np.float64), np.asarray(k, np.float64)
        c = points @ e[:3, :3].T + e[:3, 3]
        z = c[:, 2]
        ok = z > 0.05
        safe = np.where(ok, z, 1.0)
        u = np.round(k[0, 0] * c[:, 0] / safe + k[0, 2]).astype(np.int64)
        v = np.round(k[1, 1] * c[:, 1] / safe + k[1, 2]).astype(np.int64)
        ok &= (u >= 0) & (u < depth.shape[1]) & (v >= 0) & (v < depth.shape[0])
        seen = np.zeros(len(points))
        seen[ok] = depth[v[ok], u[ok]]
        ok &= seen > 0
        through += ok & (seen > z + tol)
        at += ok & (np.abs(seen - z) <= tol)
        nearer += ok & (seen < z - tol)
    return through, at, nearer


def behind_surface(job: Path, clean: Path, request: dict, recon: dict, means, off_m: float = 0.15, min_views: int = 3):
    """Gaussians over off_m from the clean mesh that every LiDAR view with depth at them saw a surface in front
    of (at least min_views such views, none agreeing with them or seeing through them): the back layers of a
    thick, half-transparent wall. Measured on a1b07998: 392k of the 531k opaque Gaussians over 15 cm off the mesh,
    a median 15.5 cm behind the LiDAR surface, while on-mesh Gaussians sit 8 mm from it (no depth/pose offset)."""
    import shutil

    import open3d as o3d
    import worker

    mesh = o3d.io.read_triangle_mesh(str(clean / "scene-detail-clean.ply"))
    scene = o3d.t.geometry.RaycastingScene()
    scene.add_triangles(o3d.t.geometry.TriangleMesh.from_legacy(mesh))
    off = scene.compute_distance(o3d.core.Tensor(means.astype(np.float32))).numpy()
    candidates = np.flatnonzero(off > off_m)
    (clean / "_lidar").mkdir(exist_ok=True)
    depths = worker.read_lidar(request, clean / "_lidar", len(request.get("depth_urls") or []))
    shutil.rmtree(clean / "_lidar")
    train, dk = recon["fitted_views"], request.get("depth_intrinsics") or []
    cameras = np.asarray(recon["extrinsic"], np.float64)
    use = [i for i, j in list(enumerate(train))[::4] if j < len(depths) and depths[j] is not None and j < len(dk) and dk[j] is not None]
    through, at, nearer = lidar_votes(means[candidates], [depths[train[i]] for i in use], cameras[use], [dk[train[i]] for i in use])
    drop = np.zeros(len(means), bool)
    drop[candidates[(nearer >= min_views) & (at == 0) & (through == 0)]] = True
    return drop, {"rule": f"over {off_m} m off the clean mesh, behind a LiDAR surface in >= {min_views} of every 4th view, "
                          "never at or in front of one", "candidates": int(len(candidates)), "removed": int(drop.sum()),
                  "views": len(use)}


def run(job: Path, steps: int, max_gaussian_m: float, carve_behind: bool = True) -> dict:
    import os

    # what the server gives a spatial worker: local storage, this job, and the GPU lock every fit takes
    os.environ.setdefault("GCS_BUCKET", "local")
    os.environ.setdefault("JOB_ID", job.name)
    os.environ.setdefault("AUGUR_GPU_LOCK", str(Path(os.environ.get("LOCAL_STORAGE_ROOT", "/data")) / ".gpu.lock"))
    import worker  # its module state (job_request, GPU lock) is what gpu_slot and evaluate read
    from PIL import Image

    import compact
    from gaussian_refiner import refine_gaussians

    clean = job / "clean"
    source = clean / "scene-splat-clean.ply"
    if not source.is_file():
        raise FileNotFoundError(f"{source}: run world_clean.py first")
    request = json.loads((job / "request.json").read_text())
    recon = json.loads((job / "reconstruction.json").read_text())
    worker.job_request.update(request)
    state = lambda **f: (clean / "clean_gpu_status.json").write_text(json.dumps({"schema": "augur.world-clean-gpu-status.v1", **f}))
    state(state="waiting", message="waiting for the GPU")
    worker.gpu_slot(0)
    started = time.monotonic()
    state(state="running", message="refitting the clean splat")
    options = {**worker.fit_options(request), **(recon.get("fit_options") or {})}  # what this fit really used
    views = [str(local(u)) for u in request["image_urls"]]
    train = list(recon.get("fitted_views") or [])
    holdout = list(request.get("holdout_views") or [])
    if not train:
        raise ValueError("reconstruction.json has no fitted_views")
    fitted = np.asarray(recon["extrinsic"], np.float32)[:, :3, :4]
    if len(fitted) != len(train):
        raise ValueError(f"{len(fitted)} fitted cameras for {len(train)} fitted views")
    k_gs = np.asarray(request["intrinsics"], np.float32).copy()
    if options.get("k_center_fix"):
        k_gs[:, :2, 2] += 0.5
    refinement = recon.get("gaussian_refinement") or {}
    limits = (recon.get("hardware") or {}).get("limits") or {}
    max_side = int(limits.get("fit_max_side") or request.get("gaussian_render_max_side", 384))
    eval_side = int(limits.get("eval_max_side") or (recon.get("evaluation") or {}).get("eval_max_side") or max_side)
    carve = None
    if carve_behind:  # CPU work: before the photos are loaded, so RAM peaks stay apart
        from plyfile import PlyData, PlyElement

        state(state="running", message="removing back layers behind LiDAR surfaces")
        rows = PlyData.read(source)["vertex"].data
        drop, carve = behind_surface(job, clean, request, recon, np.column_stack([rows[a] for a in "xyz"]).astype(np.float64))
        source = clean / "_gpu_input.ply"
        PlyData([PlyElement.describe(rows[~drop], "vertex")], text=False).write(source)
        del rows
    images = [np.array(Image.open(views[i]).convert("RGB")) for i in train]
    tuned = clean / "scene-splat-clean-tuned.ply"
    fit = refine_gaussians(
        source, tuned, images, fitted, k_gs[train], iterations=steps, max_side=max_side, max_gaussians=10**9,
        refit=True, max_gaussian_m=max_gaussian_m, antialiased=refinement.get("rasterize_mode") == "antialiased",
        sh_degree=int(refinement.get("sh_degree") or 0), appearance=bool(options.get("appearance")),
        opacity_reg=0.0, binary_reg=0.0, adam_state_dtype=options.get("adam_state_dtype", "float32"),
        selective_adam=bool(options.get("selective_adam")), shuffle_views=True)
    fit.pop("refined_extrinsics", None)
    del images
    state(state="running", message="scoring held-out photos")
    depths = [None] * len(views)
    scores = {}
    for name, path in (("original", job / "scene-splat.ply"), ("clean", clean / "scene-splat-clean.ply"),
                       *((("carved", source),) if carve else ()), ("tuned", tuned)):
        block, _ = worker.evaluate(request, clean, views, depths, train, holdout, path, eval_side,
                                   fitted_extrinsics=fitted, options=options)
        scores[name] = score_keys(block)
    compare = clean / "compare.mp4"
    if compare.is_file():
        compare.rename(clean / "compare-tuned.mp4")  # evaluate() writes the last splat's (tuned) frames
    report = {
        "schema": "augur.world-clean-gpu.v1", "job": job.name, "source": source.name, "output": tuned.name,
        "data": "real: the CPU-clean splat refitted to the training photos; no synthetic fill",
        "refit": {"steps": steps, "max_gaussian_m": max_gaussian_m, "means_lr": "0.1x the fit's", "densify": "none",
                  "fit_max_side": max_side, "gaussians": fit.get("optimized_gaussians"),
                  "source_gaussians": fit.get("source_gaussians")},
        "behind_surface_carve": carve,
        "held_out": scores, "eval_max_side": eval_side,
        "use_tuned": (scores["tuned"]["holdout_psnr"] or 0) >= (scores["clean"]["holdout_psnr"] or 0),
        "gate": "use_tuned: tuned held-out PSNR >= the CPU-clean splat's (raw, same cameras and protocol)",
        "seconds": round(time.monotonic() - started, 1),
    }
    report["spz"] = compact.write_spz(tuned, clean / "scene-clean-tuned.spz", antialiased=refinement.get("rasterize_mode") == "antialiased")
    (clean / "clean_gpu_report.json").write_text(json.dumps(report, indent=2, default=str))
    state(state="complete", message="done", use_tuned=report["use_tuned"])
    return report


def selftest() -> None:
    assert local("gs://local/a/b.jpg") == Path("/data/local/a/b.jpg")
    assert score_keys({"holdout_psnr": 1.0, "x": 2}) == {"holdout_psnr": 1.0, "holdout_ssim": None, "holdout_psnr_ci95": None,
                                                         "train_psnr": None, "holdout_depth_residual_m": None}
    # one camera at the origin looking down +z, a 1 m wall: points at, in front of, behind, and off-image
    k = np.array([[10.0, 0, 5], [0, 10.0, 5], [0, 0, 1]])
    pts = np.array([[0, 0, 1.0], [0, 0, 0.5], [0, 0, 1.5], [9, 0, 1.0]])
    t, a, n = lidar_votes(pts, [np.ones((10, 10))], [np.eye(4)], [k])
    assert (t.tolist(), a.tolist(), n.tolist()) == ([0, 1, 0, 0], [1, 0, 0, 0], [0, 0, 1, 0]), (t, a, n)
    print("selftest ok")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("job", nargs="?")
    parser.add_argument("--steps", type=int, default=3000)
    parser.add_argument("--max-gaussian-m", type=float, default=0.10)
    parser.add_argument("--keep-behind", action="store_true", help="skip the behind-LiDAR-surface carve before the refit")
    parser.add_argument("--selftest", action="store_true")
    a = parser.parse_args()
    if a.selftest:
        selftest()
    else:
        job = Path(a.job)
        try:
            print(json.dumps(run(job, a.steps, a.max_gaussian_m, not a.keep_behind)["held_out"], indent=2))
        except Exception as error:
            (job / "clean" / "clean_gpu_status.json").write_text(json.dumps(
                {"schema": "augur.world-clean-gpu-status.v1", "state": "failed", "error": f"{type(error).__name__}: {error}"}))
            raise
