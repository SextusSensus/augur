"""Mentra Live glasses runs (the Sixthsense phone app's mentra-glasses-<stamp>.zip).

Layout: manifest.json (source "mentra-live"), frames.jsonl + frames/V<id>.jpg (the glasses' own
JPEGs over BLE, about one a second), poses.jsonl, detections/tracks/hand_arm_poses.jsonl.

The poses carry no geometry: position is fixed at (0, 1.6, 0) and only yaw moves (a demo
localization domain). So the run becomes a pose-free photo set for the DA3 path, which recovers
cameras and depth from the images themselves.
"""
import json
from datetime import datetime
from pathlib import Path

DEFAULT_FRAMES = 100  # the most this importer allows; with SfM cameras every registered frame is fitted
# Best Mentra-only recipe measured on 2026-11-05 (augur-robotics-out/mentra-quality/experiments/REPORT.md, V7):
# SfM cameras and lens, no pose nudging, keep all depth points, flat colour; 18.9 dB held-out on 163110
# against 11.1 dB for the old DA3 defaults. Per-job options override each one.
RECIPE = {"holdout_every": 8, "pose_source": "sfm", "pose_refine": False, "sfm_min_registered": 0.5,
          "confidence_percentile": 0.0, "sh_degree": 0, "gaussian_max_gaussians": 2_000_000,
          "gaussian_render_max_side": 1280}


def is_run(folder: Path) -> bool:
    try:
        return json.loads((folder / "manifest.json").read_text()).get("source") == "mentra-live"
    except (OSError, ValueError, AttributeError):
        return False


def _frames(root: Path) -> list[dict]:
    """frames.jsonl records whose JPEG exists, in frame-id order (the file is written out of order)."""
    out = []
    path = root / "frames.jsonl"
    if path.is_file():
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                record = json.loads(line)
            except ValueError:
                continue
            file = root / str(record.get("file", ""))
            if isinstance(record.get("frameId"), int) and file.is_file() and file.resolve().is_relative_to(root.resolve()):
                out.append({**record, "path": file})
    if not out:  # no index: fall back to the folder itself
        out = [{"frameId": n, "path": p} for n, p in enumerate(sorted((root / "frames").glob("*.jpg")))]
    return sorted(out, key=lambda record: record["frameId"])


def _epoch(stamp) -> float | None:
    try:
        return datetime.fromisoformat(stamp.replace("Z", "+00:00")).timestamp()
    except (AttributeError, ValueError):
        return None


def _count(path: Path) -> int:
    return sum(1 for line in open(path, "rb") if line.strip()) if path.is_file() else 0


def summarize(root: Path, jpeg_size) -> dict:
    manifest = json.loads((root / "manifest.json").read_text())
    frames = _frames(root)
    size = jpeg_size(frames[0]["path"].read_bytes()) if frames else None
    problems = [] if len(frames) >= 3 else [f"only {len(frames)} frames: a 3D world needs at least 3"]
    problems.append("Mentra poses are rotation-only placeholders; geometry comes from DA3 on the photos")
    return {
        "run_id": manifest.get("session"), "device": manifest.get("device"), "source": "mentra-live",
        "started_at": (start := _epoch(manifest.get("startedAt"))), "ended_at": (end := _epoch(manifest.get("endedAt"))),
        "duration_s": round(end - start, 3) if start and end else None,
        "streams": ["frames"], "video": {"segments": 0, "frames": len(frames), "width": size and size[0],
                                         "height": size and size[1], "rotation": 0},
        "poses": _count(root / "poses.jsonl"), "posed_frames": 0, "has_poses": False, "has_intrinsics": False,
        "has_depth": False, "depth_frames": 0, "imu_samples": 0, "has_mesh": False, "has_audio": False,
        "detections": _count(root / "detections.jsonl"), "hand_arm_frames": _count(root / "hand_arm_poses.jsonl"),
        "problems": problems,
    }


def spatial_inputs(root: Path, capture_id: str, options: dict, error, store=None) -> tuple[dict, dict[str, bytes], dict]:
    count = options.get("frames", DEFAULT_FRAMES)
    if not isinstance(count, int) or not 3 <= count <= 100:
        raise error(400, "frames must be an integer from 3 to 100")
    if options.get("geometry") not in (None, "da3"):
        raise error(409, "Mentra runs have no LiDAR depth or real poses; use geometry da3")
    frames = _frames(root)
    if len(frames) < 3:
        raise error(409, f"the Mentra run has {len(frames)} frames; a 3D world needs at least 3")
    # ponytail: even spacing by frame id (~time). Add a sharpness pick like the iPhone path if
    # blurred head turns show up in results.
    picked = frames if len(frames) <= count else [frames[round(i * (len(frames) - 1) / (count - 1))] for i in range(count)]
    files = {f"mentra-{capture_id[:8]}-{n:03d}.jpg": frame["path"].read_bytes() for n, frame in enumerate(picked)}
    request = {k: v for k, v in options.items() if k not in ("frames", "fit_frames", "use_poses", "seed_all_depth")}
    request["geometry"] = "da3"
    # Few frames (~1 a second): fit each one longer than the server's 3000-step photo default.
    request.setdefault("optimization_steps", max(6000, 100 * len(picked)))
    for key, value in RECIPE.items():
        request.setdefault(key, value)
    report = {"source": "mentra-live", "geometry": "da3", "poses": False,
              "poses_note": "Mentra poses are rotation-only placeholders",
              "frames": [{"frame_id": f["frameId"], "file": f["path"].name, "timestamp": f.get("timestamp")} for f in picked],
              "vetting": {"available": len(frames), "picked": len(picked)}}
    if store is not None:  # NPU person masks (the wearer's arms) and object boxes, when the service runs
        import npu_annotate

        npu = npu_annotate.annotate([frame["path"].read_bytes() for frame in picked],
                                    [frame["path"].stem for frame in picked], store)
        if npu and npu.get("mask_urls"):
            request["mask_urls"] = npu.pop("mask_urls")
            request["mask_boxes"] = npu.pop("mask_boxes")
        report["npu"] = npu
    request["capture_report"] = report
    return request, files, report
