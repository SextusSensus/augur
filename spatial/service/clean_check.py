"""Before / after check of a cleaned splat, CPU only (compact.render_cpu, the reference rasterizer).

Scores the job's splat and a cleaned splat from the same cameras:
- held-out frames (photos the fit never saw): the capture pose, corrected by the pose correction the fit
  found for the training frame just before it; PSNR against the photo. This is the novel-view score.
- training frames (the fitted cameras): PSNR against the photo. Removing floaters the fit used to
  explain these photos can lower it a little; that is the trade to watch.
- novel views for the eye: training cameras turned 40 deg up (ceiling) and 55 deg sideways (walls).
Writes <out>/clean_check.json and <out>/clean_check.png (rows: photo | before | after | 3 x |after - before|).
Renders at `scale` of the fitted size (0.25: 180 x 320 for a 720 x 1280 portrait capture).
  CUDA_VISIBLE_DEVICES= /mnt/models/venv/bin/python -I clean_check.py <job_dir> <job_dir>/clean <out_dir> [scale] [held-out count]
Held-out rows score every rule on its own: the original fit, then the LiDAR carve, then each rule added
(removed_rule.npy from world_clean.py), by zeroing the opacity of what a rule removed.
"""
from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import torch

UP = np.array([0.0, 1.0, 0.0])


def gaussians(path: Path) -> dict:
    import compact

    a = compact.ply_arrays(path)
    t = lambda x: None if x is None else torch.from_numpy(np.ascontiguousarray(x, np.float32))
    return {"means": t(a["means"]), "quats": t(a["quats_wxyz"]), "scales": t(np.exp(a["log_scales"])),
            "opacity": t(1 / (1 + np.exp(-a["opacity_logits"]))), "dc": t(a["f_dc"]), "rest": t(a["f_rest"])}


def render(g: dict, w2c: np.ndarray, k: np.ndarray, width: int, height: int, antialiased: bool) -> np.ndarray:
    import compact

    centre = -w2c[:3, :3].T @ w2c[:3, 3]
    colors = compact.sh_colors(g["dc"], g["rest"], g["means"], torch.from_numpy(centre.astype(np.float32)))
    view = torch.eye(4)
    view[:3] = torch.from_numpy(np.asarray(w2c[:3], np.float32))
    image, _ = compact.render_cpu(g["means"], g["quats"], g["scales"], g["opacity"], colors, view,
                                  torch.from_numpy(k.astype(np.float32)), width, height, antialiased=antialiased)
    return image.clamp(0, 1).numpy()


def scaled_k(k, scale: float) -> np.ndarray:
    """Published K (pixel centres at integers) to the rasterizer's +0.5 convention, at `scale`."""
    k = np.array(k, np.float64)
    k[:2, 2] += 0.5
    k[:2] *= scale
    return k


def turned(w2c: np.ndarray, up_deg: float = 0.0, side_deg: float = 0.0) -> np.ndarray:
    """The same camera centre looking `up_deg` above and `side_deg` beside its level heading (+Y up)."""
    centre = -w2c[:3, :3].T @ w2c[:3, 3]
    f = w2c[2, :3]
    level = f - (f @ UP) * UP
    level /= np.linalg.norm(level)
    a = math.radians(side_deg)
    side = np.cross(UP, level)
    level = math.cos(a) * level + math.sin(a) * side
    e = math.radians(up_deg)
    z = math.cos(e) * level + math.sin(e) * UP
    y = -(UP - (UP @ z) * z)
    y /= np.linalg.norm(y)
    x = np.cross(y, z)
    r = np.stack([x, y, z])
    out = np.eye(4)
    out[:3, :3], out[:3, 3] = r, -r @ centre
    return out


def photo(request: dict, index: int, width: int, height: int) -> np.ndarray:
    from PIL import Image

    url = request["image_urls"][index]
    path = Path("/data") / url.split("://", 1)[1]  # gs://local/... is LOCAL_STORAGE_ROOT/local/...
    with Image.open(path) as image:
        return np.asarray(image.convert("RGB").resize((width, height), Image.BOX), np.float32) / 255


def psnr(a: np.ndarray, b: np.ndarray) -> float:
    return float(10 * math.log10(1 / max(float(np.mean((a - b) ** 2)), 1e-12)))


VARIANTS = (("lidar carve", ()), ("+ air, streaks", (1, 2)), ("+ wall/ceiling spots", (1, 2, 3)),
            ("+ inside walls", (1, 2, 3, 4)), ("+ edge-on blotches (= clean)", (1, 2, 3, 4, 6)),
            ("+ under the floor", (1, 2, 3, 4, 5, 6)))


def main(job: Path, clean_dir: Path, out: Path, scale: float = 0.25, held_count: int = 12) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(6)
    request = json.loads((job / "request.json").read_text())
    recon = json.loads((job / "reconstruction.json").read_text())
    antialiased = (recon.get("gaussian_refinement") or {}).get("rasterize_mode") == "antialiased"
    held = list(request.get("holdout_views") or [])
    train = [i for i in range(len(request["image_urls"])) if i not in set(held)]
    fitted = np.asarray(recon["extrinsic"], np.float64)
    fitted = np.concatenate([fitted[:, :3, :4], np.tile([[[0, 0, 0, 1.0]]], (len(fitted), 1, 1))], axis=1)
    capture = np.asarray(request["extrinsics"], np.float64)
    ks = np.asarray(recon["intrinsic"], np.float64)
    position = {frame: p for p, frame in enumerate(train)}
    # capture extrinsics are world-to-camera like the fitted ones when the two agree on training frames
    gap = float(np.median([np.abs(capture[f][:3] - fitted[p][:3]).max() for f, p in list(position.items())[::50]]))
    if gap > 0.5:
        capture = np.linalg.inv(capture)
    height, width = (int(round(s * scale)) for s in (2 * ks[0][1][2], 2 * ks[0][0][2]))
    original = gaussians(job / "scene-splat.ply")
    carved_path = clean_dir / "_carved.ply"
    base = gaussians(carved_path) if carved_path.is_file() else original
    code = torch.from_numpy(np.load(clean_dir / "removed_rule.npy").astype(np.int64))
    if len(code) != len(base["means"]):
        raise ValueError(f"removed_rule.npy has {len(code)} rows for {len(base['means'])} Gaussians")
    masked = lambda codes: {**base, "opacity": base["opacity"] * ~torch.isin(code, torch.tensor(codes or [-1]))}
    variants = [("original", original)] + [(name, masked(list(codes))) for name, codes in VARIANTS]
    final = dict(variants)["+ edge-on blotches (= clean)"]
    report = {"job": job.name, "clean_dir": str(clean_dir), "scale": scale, "size": [width, height],
              "capture_vs_fitted_median_gap": round(gap, 4),
              "removed_by_rule": {name: int((code == i).sum()) for i, name in enumerate(("air", "streak", "spot", "inside", "under_floor_kept", "edge_on"), 1)},
              "held_out": [], "training": [], "novel": []}
    rows = []
    picks = [held[i] for i in np.linspace(0, len(held) - 1, min(held_count, len(held))).round().astype(int)] if held else []
    for n, frame in enumerate(picks):
        previous = max((f for f in position if f < frame), default=None)
        if previous is None:
            continue
        correction = np.linalg.inv(capture[previous]) @ fitted[position[previous]]  # fitted world -> capture world, at the neighbour
        w2c = capture[frame] @ correction
        k = scaled_k(request["intrinsics"][frame], scale)
        truth = photo(request, frame, width, height)
        t0 = time.time()
        images = {name: render(g, w2c, k, width, height, antialiased) for name, g in variants}
        row = {"frame": frame, "s": round(time.time() - t0, 1), **{name: round(psnr(image, truth), 3) for name, image in images.items()}}
        report["held_out"].append(row)
        print(json.dumps(row), flush=True)
        if n % max(1, len(picks) // 4) == 0 and sum(1 for r in rows if r[0] == "held") < 4:
            rows.append(("held", f"held-out {frame}", truth, images["original"], images["+ edge-on blotches (= clean)"]))
    names = [name for name, _ in variants]
    if report["held_out"]:
        table = np.array([[r[name] for name in names] for r in report["held_out"]])
        report["held_out_psnr"] = {name: {"mean": round(float(table[:, i].mean()), 3),
                                          "vs_original": round(float((table[:, i] - table[:, 0]).mean()), 3),
                                          "views_better": int((table[:, i] > table[:, 0] + 0.01).sum()),
                                          "views_worse": int((table[:, i] < table[:, 0] - 0.01).sum())}
                                   for i, name in enumerate(names)}
    for p in sorted({len(train) // 5, (2 * len(train)) // 5, (3 * len(train)) // 5, (4 * len(train)) // 5}):
        k = scaled_k(ks[p], scale)
        a, b = render(original, fitted[p], k, width, height, antialiased), render(final, fitted[p], k, width, height, antialiased)
        truth = photo(request, train[p], width, height)
        report["training"].append({"frame": train[p], "psnr_original": round(psnr(a, truth), 3), "psnr_clean": round(psnr(b, truth), 3)})
        print(json.dumps(report["training"][-1]), flush=True)
        for label, kw in (("ceiling", {"up_deg": 40}), ("wall", {"side_deg": 55})):
            view = turned(fitted[p], **kw)
            a2, b2 = render(original, view, k, width, height, antialiased), render(final, view, k, width, height, antialiased)
            changed = float((np.abs(b2 - a2).max(axis=2) > 0.1).mean())
            report["novel"].append({"frame": train[p], "view": label, "pixels_changed_over_0.1": round(changed, 4)})
            rows.append(("novel", f"{label} from {train[p]}", None, a2, b2))
    if report["training"]:
        report["training_psnr_mean"] = {key: round(float(np.mean([r[key] for r in report["training"]])), 3) for key in ("psnr_original", "psnr_clean")}
    from PIL import Image, ImageDraw

    tiles = []
    for _, label, truth, a, b in rows:
        blank = np.zeros_like(a) if truth is None else truth
        tile = np.concatenate([blank, a, b, np.clip(3 * np.abs(b - a), 0, 1)], axis=1)
        image = Image.fromarray((tile * 255).astype(np.uint8))
        ImageDraw.Draw(image).text((4, 4), f"{label}: photo | original | clean | 3x change", fill=(255, 255, 0))
        tiles.append(np.asarray(image))
    if tiles:
        Image.fromarray(np.concatenate(tiles, axis=0)).save(out / "clean_check.png")
    (out / "clean_check.json").write_text(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    args = sys.argv[1:]
    result = main(Path(args[0]), Path(args[1]), Path(args[2]), float(args[3]) if len(args) > 3 else 0.25,
                  int(args[4]) if len(args) > 4 else 12)
    print(json.dumps({k: result.get(k) for k in ("removed_by_rule", "held_out_psnr", "training_psnr_mean")}, indent=2))
