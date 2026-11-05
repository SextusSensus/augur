"""3D hand correction for Mentra Live runs at the saved JPEG frames (~1 fps), using MediaPipe Hands
3D landmarks (Apache-2.0 code and hand_landmarker.task model; no MANO, HaMeR, WiLoR or other
non-commercial hand model). CPU only.

    python local/mentra_hands3d.py <run dir or zip> --model hand_landmarker.task [--out dir] [--hfov 90 | --fx px]

Writes <out>/hands3d.json: a per-run hand scale (wearer's palm / canonical palm) for
mentra_arm.py --hands3d and mentra_retarget.py --hand-scale, the MediaPipe palm orientation per
matched JPEG sample, and how both change depth and orientation against the 2D-only canonical fit.
Self-check (geometry, no MediaPipe needed): local/test_mentra_hands3d.py. Notes: local/MENTRA_ARM.md.

Per JPEG: the hand record within MAX_DFRAMES stream frames is taken (Vision ran on the stream frame,
not on the JPEG), MediaPipe runs on the JPEG, and each MediaPipe hand is matched to a Vision hand by
wrist pixel. Then:
- scale: similarity fit (Umeyama) of the canonical palm (mentra_retarget.CANON_PALM, mirrored for a
  left hand) to MediaPipe's six palm world landmarks; the run's hand scale is the median.
- orientation: PnP of all 21 MediaPipe world landmarks (non-planar, so no flat-palm ambiguity) against
  MediaPipe's own 2D landmarks with the same K, times the palm similarity rotation -> palm frame in cam,
  compared with the 2D-only palm PnP (mentra_arm.wrist_fit, scale 1).
- depth: wrist depth of the 2D-only fit at scale 1 vs at the run scale, and MediaPipe's own wrist depth.
MediaPipe's metric scale is itself a learned prior from monocular images, not a measurement: the
per-run scale is a weak correction, reported with its spread.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import tempfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mentra_arm as ma  # noqa: E402

mr = ma.mr
PALM_IDX = [mr.J[n] for n in mr.PALM]  # MediaPipe's 21 landmarks use Apple Vision's HAND_JOINTS order
MAX_DFRAMES = 3  # Vision record within this many stream frames (~0.1 s) of the JPEG
MATCH_PX = 80.0  # MediaPipe wrist within this (or 0.8 x palm px) of the Vision wrist
MAX_SHAPE_RMS_M = 0.012  # palm similarity residual above this: MediaPipe palm unlike a palm, not used for scale
MIN_SCALE_SAMPLES = 10  # fewer usable MediaPipe palms than this: no per-run scale (per-image scale is noisy)


def umeyama(src: np.ndarray, dst: np.ndarray) -> tuple[float, np.ndarray, np.ndarray, float]:
    """(scale, R, t, rms) with dst ~ scale R src + t (proper rotation)."""
    ms, md = src.mean(0), dst.mean(0)
    a, b = src - ms, dst - md
    u, d, vt = np.linalg.svd(b.T @ a)
    s = np.diag([1, 1, np.sign(np.linalg.det(u @ vt))])
    r = u @ s @ vt
    scale = float(np.trace(np.diag(d) @ s) / (a ** 2).sum())
    t = md - scale * r @ ms
    rms = float(np.sqrt(np.mean(np.sum((scale * a @ r.T - b) ** 2, axis=1))))
    return scale, r, t, rms


def mp_hand_pose(world: np.ndarray, uv: np.ndarray, k: np.ndarray, mirror: bool) -> dict:
    """MediaPipe hand (21 world landmarks m, 21 pixels) -> scale vs canonical palm, palm rotation in cam
    (same palm frame as mentra_retarget: canonical palm coords -> cam) and wrist position in cam."""
    scale, r_shape, _, shape_rms = umeyama(mr.canon(mirror), world[PALM_IDX])
    ok, rvec, tvec = cv2.solvePnP(world, uv.astype(np.float64), k, None, flags=cv2.SOLVEPNP_SQPNP)
    rvec, tvec = cv2.solvePnPRefineLM(world, uv.astype(np.float64), k, None, rvec, tvec)
    rms = float(np.sqrt(np.mean(np.sum((cv2.projectPoints(world, rvec, tvec, k, None)[0][:, 0] - uv) ** 2, axis=1))))
    r_cam = cv2.Rodrigues(rvec)[0]
    return {"scale": scale, "shape_rms_m": shape_rms, "rot": r_cam @ r_shape, "wrist": r_cam @ world[0] + tvec[:, 0],
            "pnp_rms_px": rms}


def detect(landmarker, path: Path, size) -> list[dict]:
    import mediapipe as mp

    image = cv2.imread(str(path))
    if image is None:
        return []
    h, w = image.shape[:2]
    if (w, h) != tuple(size):
        image = cv2.resize(image, tuple(size))
    res = landmarker.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(image[:, :, ::-1])))
    return [{"uv": np.array([[p.x * size[0], p.y * size[1]] for p in lm]), "world": np.array([[p.x, p.y, p.z] for p in wl]),
             "mp_handedness": hd[0].category_name, "mp_score": round(float(hd[0].score), 3)}
            for lm, wl, hd in zip(res.hand_landmarks, res.hand_world_landmarks, res.handedness)]


def pct(values, digits=4):
    return {"p25": round(float(np.percentile(values, 25)), digits), "median": round(float(np.median(values)), digits),
            "p75": round(float(np.percentile(values, 75)), digits), "n": len(values)} if len(values) else None


def process(root: Path, out: Path, model: Path, hfov_deg=None, fx=None) -> dict:
    from mediapipe.tasks.python import BaseOptions, vision
    import mediapipe

    manifest = json.loads((root / "manifest.json").read_text()) if (root / "manifest.json").is_file() else {}
    frames, records, size, sides, _ = ma.load_run(root)
    k = mr.fov_k(*size, hfov_deg or mr.DEFAULT_HFOV_DEG)
    if fx:
        k[0, 0] = k[1, 1] = fx
    k_source = f"--fx {fx}" if fx else f"--hfov {hfov_deg} deg" if hfov_deg else f"mentra_retarget default hfov {mr.DEFAULT_HFOV_DEG} deg (unverified)"
    by_frame = sorted(range(len(records)), key=lambda i: records[i]["frameId"])
    rec_ids = [records[i]["frameId"] for i in by_frame]
    samples, counts = [], Counter()
    options = vision.HandLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=str(model), delegate=BaseOptions.Delegate.CPU),
        running_mode=vision.RunningMode.IMAGE, num_hands=2)
    with vision.HandLandmarker.create_from_options(options) as landmarker:
        for frame in frames:
            j = int(np.argmin(np.abs(np.array(rec_ids) - frame["frameId"]))) if rec_ids else None
            if j is None or abs(rec_ids[j] - frame["frameId"]) > MAX_DFRAMES:
                counts["jpeg_without_hand_record"] += 1
                continue
            i = by_frame[j]
            record = records[i]
            vision_hands = [(h, sides.get((i, n))) for n, h in enumerate(record.get("hands") or [])]
            if not vision_hands:
                counts["jpeg_record_without_hands"] += 1
                continue
            counts["jpegs_run"] += 1
            found = detect(landmarker, frame["path"], size)
            counts["mp_hands"] += len(found)
            pairs = []
            for a, mph in enumerate(found):
                for b, (vh, named) in enumerate(vision_hands):
                    uv = mr.joints(vh)[0]
                    if named is None or np.isnan(uv[0]).any():
                        continue
                    gap = float(np.linalg.norm(mph["uv"][0] - uv[0]))
                    limit = max(MATCH_PX, 0.8 * float(np.linalg.norm(uv[mr.J["wrist"]] - uv[mr.J["middleMCP"]])))
                    if gap < limit:
                        pairs.append((gap, a, b))
            used_a, used_b = set(), set()
            for gap, a, b in sorted(pairs):
                if a in used_a or b in used_b:
                    continue
                used_a.add(a)
                used_b.add(b)
                vh, named = vision_hands[b]
                side, mirror = named["side"], named["side"] == "left"
                mp_pose = mp_hand_pose(found[a]["world"], found[a]["uv"], k, mirror)
                fit0 = ma.wrist_fit(vh, k, 1.0, mirror)
                samples.append({"jpeg_frame_id": frame["frameId"], "hand_frame_id": record["frameId"], "t": round(frame["t"], 3),
                                "hand": side, "wrist_gap_px": round(gap, 1), "mp_handedness": found[a]["mp_handedness"],
                                "mp_score": found[a]["mp_score"], "fit0_valid": fit0["valid"], "fit0_reason": fit0["reason"],
                                "_vh": vh, "_mirror": mirror, "_mp": mp_pose, "_fit0": fit0})
            counts["matched"] += len(used_a)
    usable = [s for s in samples if s["_mp"]["shape_rms_m"] <= MAX_SHAPE_RMS_M]
    usable_ids = {id(s) for s in usable}
    scales = [s["_mp"]["scale"] for s in usable]
    run_scale = float(np.median(scales)) if len(scales) >= MIN_SCALE_SAMPLES else None
    rows, dz_scale, dz_mp, angles = [], [], [], []
    for s in samples:
        mp_pose, fit0 = s.pop("_mp"), s.pop("_fit0")
        vh, mirror = s.pop("_vh"), s.pop("_mirror")
        s.update(mp_scale=round(mp_pose["scale"], 4), mp_shape_rms_mm=round(1000 * mp_pose["shape_rms_m"], 1),
                 mp_pnp_rms_px=round(mp_pose["pnp_rms_px"], 1), mp_wrist_cam=ma.r3(mp_pose["wrist"]),
                 palm_quat_cam_mp=ma.r3(mr.le.quat_xyzw(mp_pose["rot"])), used_for_scale=id(s) in usable_ids)
        if fit0["valid"]:
            z0 = float(fit0["t"][2])
            s.update(wrist_z_2d_m=round(z0, 4), palm_quat_cam_2d=ma.r3(mr.le.quat_xyzw(fit0["rot"])),
                     orientation_change_deg=round(mr.rot_deg(fit0["rot"], mp_pose["rot"]), 1),
                     wrist_z_mp_m=round(float(mp_pose["wrist"][2]), 4))
            dz_mp.append(float(mp_pose["wrist"][2]) - z0)
            angles.append(s["orientation_change_deg"])
            if run_scale:
                fit_s = ma.wrist_fit(vh, k, run_scale, mirror)
                if fit_s["valid"]:
                    s["wrist_z_scaled_m"] = round(float(fit_s["t"][2]), 4)
                    dz_scale.append(float(fit_s["t"][2]) - z0)
        rows.append(s)
    summary = {
        "jpegs": len(frames), **counts, "samples": len(rows), "used_for_scale": len(usable),
        "with_valid_2d_fit": sum(r["fit0_valid"] for r in rows),
        "mp_handedness_vs_side": dict(Counter(f"{r['hand']}->{r['mp_handedness']}" for r in rows)),
        "depth_change_scale_m": pct(dz_scale), "depth_change_scale_abs_m": pct(np.abs(dz_scale)),
        "depth_change_mp_m": pct(dz_mp), "depth_change_mp_abs_m": pct(np.abs(dz_mp)),
        "orientation_change_deg": pct(angles, 1),
    }
    meta = {
        "units": "metres, degrees; quaternions [x, y, z, w] of the palm frame (mentra_retarget's) in the cam frame",
        "synthetic": False, "real": True,
        "hand_scale": {"value": round(run_scale, 4) if run_scale else None, "spread": pct(scales),
                       "per_side": {side: pct([r["mp_scale"] for r in rows if r["used_for_scale"] and r["hand"] == side])
                                    for side in ("left", "right")},
                       "meaning": "median similarity scale of MediaPipe's palm world landmarks over the canonical adult palm "
                                  "(1.0 = canonical). MediaPipe's metric size is a learned monocular prior, so this is a weak "
                                  f"correction; the spread shows how noisy it is per image. null when fewer than "
                                  f"{MIN_SCALE_SAMPLES} usable samples (then the canonical 1.0 stays)",
                       "use": "mentra_arm.py --hands3d this file, or mentra_retarget.py --hand-scale value"},
        "frames": {"cam": "OpenCV optical frame of the Mentra image (+X right, +Y down, +Z forward)",
                   "palm": "mentra_retarget palm frame: y distal, z palmar, x = y cross z (canonical palm coords -> cam)"},
        "intrinsics": {"k": np.round(k, 3).tolist(), "image_size": list(size), "source": k_source},
        "method": {"matching": f"Vision record within {MAX_DFRAMES} stream frames of the JPEG; MediaPipe wrist within "
                               f"max({MATCH_PX}, 0.8 x palm px) of the Vision wrist",
                   "scale": f"Umeyama similarity canonical palm -> MediaPipe palm world landmarks, samples with residual "
                            f"<= {MAX_SHAPE_RMS_M * 1000:.0f} mm",
                   "orientation": "PnP of 21 MediaPipe world landmarks on MediaPipe's 2D, times the palm similarity rotation; "
                                  "orientation_change_deg is against the 2D-only palm PnP (scale 1)",
                   "depth": "wrist_z_scaled_m = 2D-only palm PnP at the run scale; wrist_z_mp_m = MediaPipe's own pose",
                   "caveat": "Vision's record and the JPEG can be up to ~0.1 s apart, and the two detectors place joints "
                             "differently; both add to the orientation change"},
        "mediapipe": {"package": f"mediapipe=={mediapipe.__version__}", "license": "Apache-2.0", "model": str(model),
                      "model_sha256": hashlib.sha256(Path(model).read_bytes()).hexdigest(),
                      "model_source": "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task",
                      "delegate": "CPU"},
        "provenance": {"run_id": manifest.get("session") or root.name, "device": manifest.get("device"), "input": str(root),
                       "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "tool": "local/mentra_hands3d.py"},
        "summary": summary, "samples": rows,
    }
    out.mkdir(parents=True, exist_ok=True)
    (out / "hands3d.json").write_text(json.dumps(meta, indent=1))
    return meta


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("run", type=Path, help="unpacked Mentra run folder or its zip")
    p.add_argument("--model", type=Path, required=True, help="MediaPipe hand_landmarker.task (Apache-2.0)")
    p.add_argument("--hfov", type=float, help="horizontal FOV deg (default: mentra_retarget's)")
    p.add_argument("--fx", type=float, help="focal length px (overrides --hfov)")
    p.add_argument("--out", type=Path, help="output folder (default ../augur-robotics-out/mentra-arm/<run>)")
    a = p.parse_args(argv)
    with tempfile.TemporaryDirectory(prefix="mentra-hands3d-") as temp:
        root = mr.find_root(a.run, Path(temp))
        out = a.out or HERE.parent.parent / "augur-robotics-out" / "mentra-arm" / root.name
        meta = process(root, out, a.model, a.hfov, a.fx)
    print(json.dumps({"run": meta["provenance"]["run_id"], "out": str(out), "hand_scale": meta["hand_scale"]["value"],
                      **meta["summary"]}))


if __name__ == "__main__":
    main()
