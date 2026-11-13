"""Compare two fits of the same capture: how much of what the eye sees floats off the LiDAR, and held-out quality.

This is how README.md's floater numbers are measured ("Floaters: the fit's surface lock").

- Off the LiDAR: a fixed random sample of Gaussians per fit (same seed for both). For each, its distance to the
  capture's own LiDAR cloud (scene.ply, the same file for both fits) and its visible weight: opacity times the
  footprint of its two largest axes. Reported: the share of visible weight more than 5, 15 and 50 cm from the
  LiDAR, the >15 cm share by distance to the capture's camera path (walk_path.json), and the largest axis.
  Visible weight has no occlusion test: a Gaussian hidden behind a wall counts as much as one in the room, so it is
  a mass measure, not a render measure. It scores scene-splat.ply, the raw fit, not the cleaned splat; the LiDAR
  reference is thinned to about 1.5 M points, which matters most for the >5 cm share.
- Held-out: the jobs' own evaluation (reconstruction.json "evaluation" -> "per_view"), paired view by view. Mean
  difference (test - baseline) with a 95 % interval (1.96 standard errors), for raw PSNR, SSIM and PSNR after the
  per-view pose and colour fit ("aligned"), on held-out views and on the evaluation's sample of training views.

CPU only. Usage, in the container:
  CUDA_VISIBLE_DEVICES= /mnt/models/venv/bin/python -I spatial/scripts/score_pair.py <baseline job> <test job>
Job ids may be prefixes (8 characters are enough). Example, the corridor rows of the README:
  ... score_pair.py a75bd90b 01c71bab   (weight >15 cm: 0.101 -> 0.063, >50 cm: 0.055 -> 0.033)
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from plyfile import PlyData
from scipy.spatial import cKDTree


def job_dir(root: Path, prefix: str) -> Path:
    found = sorted(root.glob(prefix + "*"))
    if len(found) != 1:
        raise SystemExit(f"job id {prefix!r}: {len(found)} matches in {root}")
    return found[0]


def off_lidar(job: Path, tree: cKDTree, sample: int, seed: int) -> str:
    v = PlyData.read(str(job / "scene-splat.ply"))["vertex"].data
    v = v[np.sort(np.random.default_rng(seed).choice(len(v), min(len(v), sample), replace=False))]
    xyz = np.column_stack([v[k] for k in "xyz"]).astype(np.float64)
    opacity = 1 / (1 + np.exp(-v["opacity"].astype(np.float64)))
    axes = np.sort(np.exp(np.column_stack([v[f"scale_{k}"] for k in range(3)]).astype(np.float64)), axis=1)
    weight = opacity * axes[:, 1] * axes[:, 2]  # opacity x footprint: what the eye sees
    dist = tree.query(xyz, workers=2)[0]
    path = np.array(json.loads((job / "walk_path.json").read_text())["position"], float)
    cam = cKDTree(path).query(xyz)[0]
    share = lambda m: weight[m].sum() / weight.sum()
    off = dist > 0.15
    bands = " ".join(f"{lo}-{hi if hi < 1e9 else 'inf'} m {share(off & (cam >= lo) & (cam < hi)):.3f}"
                     for lo, hi in ((0, 1), (1, 3), (3, 5), (5, 1e9)))
    return (f"weight off the LiDAR >5 cm {share(dist > .05):.3f} >15 cm {share(off):.3f} >50 cm {share(dist > .5):.3f}"
            f" | >15 cm by distance to the camera path: {bands} | largest axis p50/p99/max "
            f"{np.percentile(axes[:, 2], 50):.3f}/{np.percentile(axes[:, 2], 99):.3f}/{axes[:, 2].max():.2f} m")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("baseline")
    parser.add_argument("test")
    parser.add_argument("--jobs", type=Path, default=Path("/data/local/spatial-jobs"))
    parser.add_argument("--sample", type=int, default=300_000, help="Gaussians sampled per fit")
    parser.add_argument("--seed", type=int, default=0)
    a = parser.parse_args()
    jobs = {name: job_dir(a.jobs, name) for name in (a.baseline, a.test)}

    # Same capture: same LiDAR. The count alone is not enough (scene.ply is capped at 2 M points, so two large
    # captures can match), hence every 1000th point's position too.
    lidar = [PlyData.read(str(j / "scene.ply"))["vertex"].data for j in jobs.values()]
    xyz = [np.column_stack([v[k] for k in "xyz"]) for v in lidar]
    if len(xyz[0]) != len(xyz[1]) or not np.array_equal(xyz[0][::1000], xyz[1][::1000]):
        raise SystemExit("the two jobs have different LiDAR (scene.ply): not the same capture")
    ref = xyz[0].astype(np.float64)
    tree = cKDTree(ref[:: max(1, len(ref) // 1_500_000)])  # thinned to about 1.5 M points
    print("reference LiDAR points", tree.n)
    for name, job in jobs.items():
        print(f"{name}: {off_lidar(job, tree, a.sample, a.seed)}")

    ev = {name: json.loads((job / "reconstruction.json").read_text())["evaluation"] for name, job in jobs.items()}
    if [r["view"] for r in ev[a.baseline]["per_view"]] != [r["view"] for r in ev[a.test]["per_view"]]:
        raise SystemExit("the two fits were evaluated on different views: no paired comparison")
    for held_out in (True, False):
        for key in ("psnr", "ssim", "psnr_aligned"):
            x = {name: np.array([r[key] for r in e["per_view"] if r["holdout"] == held_out], float) for name, e in ev.items()}
            d = x[a.test] - x[a.baseline]
            print(f"{'held-out' if held_out else 'train   '} {key:<13} n {len(d):3d}  {a.baseline} {x[a.baseline].mean():.3f}  "
                  f"{a.test} {x[a.test].mean():.3f}  diff {d.mean():+.3f} +- {1.96 * d.std(ddof=1) / np.sqrt(len(d)):.3f} (95 %), "
                  f"{a.test} worse on {(d < 0).sum()}/{len(d)}")
    print("train rows: the evaluation's sample of training views, not all of them")


if __name__ == "__main__":
    main()
