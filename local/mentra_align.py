"""Metric head poses for Mentra Live frames: each glasses JPEG is localized in an iPhone LiDAR
capture's ARKit world (metres, right-handed, +Y up = gravity, origin where the iPhone session began).

Method: iPhone keyframes (vetted ARKit pose + LiDAR depth at the same ARFrame time) are decoded
upright; their SIFT keypoints that land on usable LiDAR depth are lifted to 3D world points. A
glasses frame shortlists the keyframes that share the most descriptors, each shortlisted keyframe's
matches give 2D-3D pairs and its own PnP RANSAC (AP3P, then LM), and the pose that explains the
most image points over the whole shortlist wins. Focal length is unknown for the glasses, so a
small field-of-view grid seeds RANSAC, a line search and the inliers refine each frame's focal,
and the run's median focal then fixes every frame in a second pass (one lens; principal point at
the image centre, no distortion model). A frame without enough geometric support gets pose null
and a reason: wrong scene must come out as "no match", never as a guessed pose.

The focal search stands in for a lens calibration nobody has done yet. Once the glasses camera is
calibrated (ChArUco), undistort the JPEGs first (cv2.undistort) and pass the new K as `k`; a given
`k` is never changed. Mentra timestamps are whole-second phone times, so poses come from images
only; `iphone_run_time_s` is a +-1 s hint, never used for matching.

Needs OpenCV (cv2) and numpy. /mnt/models/venv in the container has both (cv2 4.11) plus ffmpeg:
  /mnt/models/venv/bin/python -I local/mentra_align.py <iphone run folder> <mentra run folder> <out dir>
Self-check: local/test_mentra_align.py.
"""
from __future__ import annotations

import json
import math
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import capture_import as ci  # noqa: E402
import mentra_import  # noqa: E402

# Same rule and defaults as worker.py usable_depth (not imported: worker.py pulls in torch and DA3).
LIDAR_MAX_M = float(os.environ.get("SPATIAL_LIDAR_MAX_M", 5.0))
LIDAR_MIN_CONFIDENCE = int(os.environ.get("SPATIAL_LIDAR_MIN_CONFIDENCE", 2))
LIDAR_EDGE_FRAC = float(os.environ.get("SPATIAL_LIDAR_EDGE_FRAC", 0.08))

# Mentra Live's lens is not published in a form we could verify, and its JPEGs carry no focal in
# EXIF (checked on the 2026-11-04 samples). So no single default is trusted: RANSAC is seeded at
# each of these horizontal FOVs and the best is refined. Pass k to fix the lens. hfov_deg alone is
# only a seed that refinement moves; add refine_focal=False to pin it.
FOV_GRID_DEG = (60.0, 75.0, 90.0, 105.0)
KEY_WIDTH = 720  # upright keyframe width in pixels (a 4K portrait frame / 3)
SIFT_FEATURES = 4000
SIFT_CONTRAST = 0.02  # half OpenCV's default: corridor walls are low texture
RATIO = 0.8  # Lowe ratio test
TOP_KEYFRAMES = 20
SHORTLIST_FEATURES = 1000
RANSAC_ITERATIONS = 2000  # per keyframe and FOV seed; 4-point samples at 20% inliers: 96% to hit one clean sample
MIN_INLIERS = 40
FOV_SEARCH_DEG, FOV_STEP_DEG = 15.0, 2.5  # focal line search around the best grid seed
MIN_INLIER_RATIO = 0.15  # of the winning keyframe's own matches
MAX_REPROJ_PX = 6.0  # RANSAC threshold at 1280 px width; scales with the query width
MAX_FROM_KEYFRAME_M = 8.0  # a pose farther than this from every keyframe camera is not trusted


def usable_depth(depth_mm: np.ndarray, confidence: np.ndarray) -> np.ndarray:
    depth = depth_mm.astype(np.float32) / 1000.0
    spread = cv2.dilate(depth, np.ones((3, 3), np.uint8)) - cv2.erode(depth, np.ones((3, 3), np.uint8))
    depth[(confidence < LIDAR_MIN_CONFIDENCE) | (depth > LIDAR_MAX_M) | (spread > LIDAR_EDGE_FRAC * depth)] = 0
    return depth


def arkit_c2w(w2c: np.ndarray) -> np.ndarray:
    """OpenCV world-to-camera -> camera-to-world in ARKit's camera convention (x right, y up, looks down -Z)."""
    c2w = np.linalg.inv(w2c)
    return c2w @ np.diag([1.0, -1.0, -1.0, 1.0])


def fov_k(width: int, height: int, hfov_deg: float) -> np.ndarray:
    f = (width / 2) / math.tan(math.radians(hfov_deg) / 2)
    return np.array([[f, 0, (width - 1) / 2], [0, f, (height - 1) / 2], [0, 0, 1]])


def _sift():
    return cv2.SIFT_create(nfeatures=SIFT_FEATURES, contrastThreshold=SIFT_CONTRAST)


def keyframe(gray: np.ndarray, k: np.ndarray, w2c: np.ndarray, depth: np.ndarray, depth_k: np.ndarray, info: dict) -> dict | None:
    """SIFT keypoints of one keyframe that sit on usable depth, with their ARKit-world points.
    `depth` is metres (0 = unusable) in the same upright orientation as `gray`, with its own K."""
    points, desc = _sift().detectAndCompute(gray, None)
    if desc is None:
        return None
    uv = np.array([p.pt for p in points], np.float64)
    rays = np.c_[(uv[:, 0] - k[0, 2]) / k[0, 0], (uv[:, 1] - k[1, 2]) / k[1, 1]]  # same camera, other image size
    du = np.rint(rays[:, 0] * depth_k[0, 0] + depth_k[0, 2]).astype(int)
    dv = np.rint(rays[:, 1] * depth_k[1, 1] + depth_k[1, 2]).astype(int)
    inside = (du >= 0) & (du < depth.shape[1]) & (dv >= 0) & (dv < depth.shape[0])
    z = np.zeros(len(uv))
    z[inside] = depth[dv[inside], du[inside]]
    keep = z > 0
    cam = np.c_[rays[keep] * z[keep, None], z[keep]]
    world = (cam - w2c[:3, 3]) @ w2c[:3, :3]  # R^T (x - t), row-wise
    return {"desc": desc[keep], "xyz": world, "center": np.linalg.inv(w2c)[:3, 3], **info}


def build_map(root: Path, count: int = 300, exclude_times=(), exclude_gap_s: float = 0.5) -> dict:
    """Keyframes from an iPhone capture run folder. Frames within exclude_gap_s of any time in
    exclude_times (ARKit seconds) are never keyframes: that is how held-out frames stay held out."""
    found = ci.scan(root)
    vetted, _ = ci.vet(found["frames"], found["poses"], ci.gyro_track(root))
    depth, _ = ci.depth_index(root, found["poses"])
    times = [entry["timestamp"] for entry in depth]
    first = next(s for s in found["segments"] if s.get("width"))
    width, height, turns = first["width"], first["height"], round((first.get("rotation") or 0) / 90) % 4
    candidates = []
    for frame in vetted:
        if frame["timestamp"] is None or any(abs(frame["timestamp"] - t) <= exclude_gap_s for t in exclude_times):
            continue
        match, gap = ci._nearest(times, depth, frame["timestamp"]) if times else (None, None)
        if gap is not None and gap <= ci.SYNC_TOLERANCE:
            candidates.append({**frame, "depth": match})
    if len(candidates) < 3:
        raise ValueError(f"only {len(candidates)} vetted frames have LiDAR depth: nothing to align against")
    picked = [candidates[p] for p in ci.spread(candidates, count, by_pose=True, min_sep=ci.MIN_VIEW_SEP)]
    scale = KEY_WIDTH / (height if turns % 2 else width)
    sensor = (round(width * scale), round(height * scale))
    upright = sensor[::-1] if turns % 2 else sensor
    keyframes = []
    with tempfile.TemporaryDirectory(prefix="mentra-align-") as temp:
        for movie in sorted({frame["movie"] for frame in picked}):
            mine = [frame for frame in picked if frame["movie"] == movie]
            paths = ci._decode(movie, [frame["index"] for frame in mine], Path(temp), small=False, size=upright)
            for frame, path in zip(mine, paths):
                pose, entry = frame["pose"], frame["depth"]
                k, w2c = ci.turn_camera(ci.scale_k(ci.intrinsic(pose), sensor[0] / width, sensor[1] / height),
                                        ci.opencv_w2c(pose), sensor, turns)
                dk = ci.turn_camera(ci.scale_k(ci.intrinsic(pose), entry["size"][0] / width, entry["size"][1] / height),
                                    ci.opencv_w2c(pose), entry["size"], turns)[0]
                metres = usable_depth(cv2.imread(str(entry["depth"]), cv2.IMREAD_UNCHANGED),
                                      cv2.imread(str(entry["confidence"]), cv2.IMREAD_UNCHANGED))
                kf = keyframe(cv2.imread(str(path), cv2.IMREAD_GRAYSCALE), np.array(k), np.array(w2c),
                              np.rot90(metres, -turns).copy(), np.array(dk),
                              {"frame_id": frame["frame_id"], "timestamp": frame["timestamp"]})
                path.unlink()
                if kf is not None and len(kf["desc"]) >= 20:
                    keyframes.append(kf)
    started = found["run"].get("startedAt")
    parts = Path(root).resolve().parts  # Augur stores captures at .../captures/<capture_id>/bundle/...
    capture_id = parts[parts.index("captures") + 1] if "captures" in parts[:-1] else None
    return {"keyframes": keyframes, "capture_id": capture_id, "run_id": found["run"].get("id"), "root": str(Path(root).resolve()), "device": ci._device(root),
            "started_at": started + ci.APPLE_EPOCH if isinstance(started, (int, float)) else None,
            "exclude_times": list(exclude_times), "exclude_gap_s": exclude_gap_s}


def _pnp(xyz, uv, k, threshold, subset=None):
    """RANSAC on `subset` of the pairs (all when None), then LM-refined and scored on all of them.
    AP3P samples 4 points, not EPnP's 5: at 15% inliers that is 7x more all-inlier samples."""
    subset = np.arange(len(xyz)) if subset is None else subset
    if len(subset) < 6:
        return None
    ok, rvec, tvec, inliers = cv2.solvePnPRansac(xyz[subset], uv[subset], k, None, iterationsCount=RANSAC_ITERATIONS,
                                                 reprojectionError=threshold, confidence=0.999, flags=cv2.SOLVEPNP_AP3P)
    if not ok or inliers is None or len(inliers) < 6:
        return None
    inliers = subset[inliers[:, 0]]
    rvec, tvec = cv2.solvePnPRefineLM(xyz[inliers], uv[inliers], k, None, rvec, tvec)
    # Re-score against the refined pose so the inlier set and the residuals agree.
    residual = np.linalg.norm(cv2.projectPoints(xyz, rvec, tvec, k, None)[0][:, 0] - uv, axis=1)
    inliers = np.flatnonzero(residual < threshold)
    return {"rvec": rvec, "tvec": tvec, "inliers": inliers, "residual": residual, "k": k}


def localize(gray: np.ndarray, world: dict, k: np.ndarray | None = None, hfov_deg: float | None = None,
             refine_focal: bool = True) -> dict:
    """Pose of one image against a map from build_map (or any dict with "keyframes"). Returns
    {status, c2w, inliers, reprojection_px, matched_iphone_frame, focal_px, ...}; c2w is None on failure."""
    h, w = gray.shape
    fail = lambda reason, **extra: {"status": "no match", "reason": reason, "c2w": None, **extra}
    points, desc = _sift().detectAndCompute(gray, None)
    if desc is None or len(desc) < MIN_INLIERS:
        return fail(f"only {0 if desc is None else len(desc)} features in the image")
    keyframes = world["keyframes"]
    # Keyframes are shortlisted by ratio-test matches of the query's strongest SHORTLIST_FEATURES
    # keypoints, then the shortlist is matched in full.
    # ponytail: brute force over every keyframe; a single global descriptor index voted for "hub"
    # keyframes 20 m away on the corridor walk. Use a vocabulary tree past a few thousand keyframes.
    matcher = cv2.BFMatcher(cv2.NORM_L2)
    ratio = lambda d, kd: [p[0] for p in matcher.knnMatch(d, kd, k=2) if len(p) == 2 and p[0].distance < RATIO * p[1].distance]
    strong = np.argsort([-p.response for p in points])[:SHORTLIST_FEATURES]
    counts = [len(ratio(desc[strong], kf["desc"])) for kf in keyframes]
    # Repeated texture (the corridor's striped carpet tiles) gives hundreds of ratio-test matches to
    # keyframes 20 m away, so match count only shortlists; PnP inliers decide. Each shortlisted
    # keyframe seeds its own RANSAC; the fit is then scored on the pairs of all of them.
    pairs = [(m.queryIdx, i, m.trainIdx) for i in np.argsort(counts)[::-1][:TOP_KEYFRAMES]
             for m in ratio(desc, keyframes[i]["desc"])]
    if len({q for q, _, _ in pairs}) < MIN_INLIERS:
        return fail(f"{len({q for q, _, _ in pairs})} feature matches to the iPhone keyframes (need {MIN_INLIERS})")
    query = np.array([q for q, _, _ in pairs])
    source = np.array([i for _, i, _ in pairs])
    uv = np.array([points[q].pt for q in query], np.float64)
    xyz = np.array([keyframes[i]["xyz"][t] for _, i, t in pairs], np.float64)
    threshold = MAX_REPROJ_PX * w / 1280
    seeds = [k] if k is not None else [fov_k(w, h, hfov_deg)] if hfov_deg else [fov_k(w, h, f) for f in FOV_GRID_DEG]
    unique = lambda fit: len(set(query[fit["inliers"]]))  # one image point seen in 3 keyframes counts once
    fits = []
    for i in np.unique(source):
        sub = np.flatnonzero(source == i)
        fits += [fit | {"subset": sub} for s in seeds if (fit := _pnp(xyz, uv, np.asarray(s, np.float64), threshold, sub))]
    if not fits:
        return fail("PnP RANSAC found no consistent pose", matches=len(set(query)))
    fit = max(fits, key=unique)
    focal = "given" if k is not None else "hfov_deg" if hfov_deg else "fov_grid"
    if refine_focal and k is None:
        # A wrong focal still fits a few nearby points, so the grid alone can lock onto a pose
        # tens of cm off (seeded at 90 deg on a 74 deg camera: 74 cm median). Search FOV finely
        # around the winner on its own keyframe's pairs, then let the inliers set the focal.
        fov = math.degrees(2 * math.atan(w / 2 / fit["k"][0, 0]))
        for step in np.arange(-FOV_SEARCH_DEG, FOV_SEARCH_DEG + 0.1, FOV_STEP_DEG):
            refit = _pnp(xyz, uv, fov_k(w, h, fov + step), threshold, fit["subset"]) if 20 <= fov + step <= 150 else None
            if refit and unique(refit) > unique(fit):
                fit, focal = refit | {"subset": fit["subset"]}, "fov_search"
    if refine_focal and k is None and unique(fit) >= MIN_INLIERS:  # a given k is a calibration: keep it
        flags = (cv2.CALIB_USE_INTRINSIC_GUESS | cv2.CALIB_FIX_PRINCIPAL_POINT | cv2.CALIB_FIX_ASPECT_RATIO
                 | cv2.CALIB_ZERO_TANGENT_DIST | cv2.CALIB_FIX_K1 | cv2.CALIB_FIX_K2 | cv2.CALIB_FIX_K3)
        inl = fit["inliers"]
        _, k2, _, _, _ = cv2.calibrateCamera([xyz[inl].astype(np.float32)], [uv[inl].astype(np.float32)], (w, h),
                                             fit["k"].copy(), np.zeros(5), flags=flags)
        hfov = math.degrees(2 * math.atan(w / 2 / k2[0, 0]))
        refit = _pnp(xyz, uv, k2, threshold, fit["subset"]) if 30 <= hfov <= 150 else None
        if refit and unique(refit) >= unique(fit):
            fit, focal = refit | {"subset": fit["subset"]}, "refined"
    inl = fit["inliers"]
    own = np.intersect1d(inl, fit["subset"])  # how well the pose explains its seeding keyframe's matches
    extra = {"matches": len(set(query)), "inliers": unique(fit)}
    if unique(fit) < MIN_INLIERS or len(own) < MIN_INLIER_RATIO * len(fit["subset"]):
        return fail(f"{unique(fit)} image points agree on one pose; {len(own)} of the best keyframe's "
                    f"{len(fit['subset'])} matches (need {MIN_INLIERS} and {MIN_INLIER_RATIO:.0%})", **extra)
    r = cv2.Rodrigues(fit["rvec"])[0]
    w2c = np.eye(4)
    w2c[:3, :3], w2c[:3, 3] = r, fit["tvec"][:, 0]
    c2w = arkit_c2w(w2c)
    near = min(np.linalg.norm(kf["center"] - c2w[:3, 3]) for kf in keyframes)
    if near > MAX_FROM_KEYFRAME_M:
        return fail(f"pose is {near:.1f} m from every iPhone camera", **extra)
    voted = np.bincount(source[inl], minlength=len(keyframes))
    kf = keyframes[int(np.argmax(voted))]
    return {"status": "ok", "reason": None, "c2w": c2w, **extra,
            "reprojection_px": round(float(np.median(fit["residual"][inl])), 3),
            "matched_iphone_frame": {"frame_id": kf["frame_id"], "timestamp": kf["timestamp"]},
            "focal_px": round(float(fit["k"][0, 0]), 2), "focal_source": focal,
            "hfov_deg": round(math.degrees(2 * math.atan(w / 2 / fit["k"][0, 0])), 2),
            "nearest_keyframe_m": round(float(near), 3)}


def align(iphone_capture_root, mentra_run_root, out_dir=None, *, world: dict | None = None, k=None,
          hfov_deg: float | None = None, refine_focal: bool = True, keyframes: int = 300,
          exclude_times=(), exclude_gap_s: float = 0.5, max_frames: int | None = None) -> list[dict]:
    """Localize every frame of a Mentra run (or `max_frames` evenly spaced ones, for a quick check);
    writes <out_dir>/mentra_poses.json when out_dir is given. Pass `world` (from build_map) to reuse
    keyframes across runs."""
    mentra = Path(mentra_run_root)
    world = world or build_map(Path(iphone_capture_root), keyframes, exclude_times, exclude_gap_s)
    manifest = json.loads((mentra / "manifest.json").read_text())
    frames = mentra_import._frames(mentra)
    total = len(frames)
    if max_frames and total > max_frames:
        frames = [frames[round(i * (total - 1) / max(1, max_frames - 1))] for i in range(max_frames)]

    def run(kk, hfov, refine):
        poses = []
        for frame in frames:  # read on every pass: an hour of frames would not fit in RAM
            gray = cv2.imread(str(frame["path"]), cv2.IMREAD_GRAYSCALE)
            poses.append(localize(gray, world, kk, hfov, refine) if gray is not None else
                         {"status": "unreadable", "reason": "JPEG did not decode", "c2w": None})
        return poses

    found = run(None if k is None else np.asarray(k, np.float64), hfov_deg, refine_focal)
    focal = {"source": "given k" if k is not None else "per-frame estimate", "hfov_deg": hfov_deg}
    fovs = [f["hfov_deg"] for f in found if f["status"] == "ok"]
    if k is None and refine_focal and len(fovs) >= 3:
        # One lens, one focal: a single frame trades focal against distance along a corridor
        # (90 deg seed, 1.8 m off with 258 inliers), the median over the run does not.
        hfov = float(np.median(fovs))
        found = run(None, hfov, False)
        focal = {"source": f"median of {len(fovs)} per-frame estimates, then fixed", "hfov_deg": round(hfov, 2)}
    results = []
    for frame, found in zip(frames, found):
        epoch = mentra_import._epoch(frame.get("timestamp"))
        results.append({
            "frame_id": frame["frameId"], "file": frame["path"].relative_to(mentra).as_posix(),
            "timestamp": frame.get("timestamp"), "image_size": ci.jpeg_size(frame["path"].read_bytes()),
            # Optional time sync: Mentra stamps are whole seconds, so this is +-1 s at best and is
            # never used for matching. It assumes both clocks are on UTC.
            "iphone_run_time_s": None if epoch is None or world["started_at"] is None else round(epoch - world["started_at"], 3),
            **{key: value for key, value in found.items() if key != "c2w"},
            "c2w": None if found["c2w"] is None else np.round(found["c2w"], 6).tolist(),
        })
    if out_dir is not None:
        out = Path(out_dir)
        out.mkdir(parents=True, exist_ok=True)
        (out / "mentra_poses.json").write_text(json.dumps({
            "units": "metres", "up": [0, 1, 0], "up_source": "arkit_gravity",
            "world": f"ARKit world of iPhone run {world['run_id']}: right-handed, +Y up, origin where that session started",
            "c2w_convention": "camera-to-world, camera x right / y up / looking down -Z (ARKit), for the Mentra image "
                              "as stored (origin top left)",
            # REP-103/105 for ROS replay: T_map_optical = map_from_arkit_world @ c2w @ arkit_camera_from_optical.
            "ros": {"map_from_arkit_world": [[0, 0, -1, 0], [-1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]],
                    "arkit_camera_from_optical": [[1, 0, 0, 0], [0, -1, 0, 0], [0, 0, -1, 0], [0, 0, 0, 1]],
                    "frames": "map (z up) -> mentra_camera_optical (z forward, x right, y down)"},
            "time_sync": {"pose_from": "image matching against the iPhone keyframes; no clock is used",
                          "iphone_run_time_s": "Mentra stamp minus iPhone run.json startedAt, both read as UTC",
                          "matched_iphone_frame.timestamp": "ARKit captureTimestamp (device uptime seconds), a "
                                                            "different time base: do not subtract iphone_run_time_s from it",
                          "error_budget_s": "at least +-1 (whole-second phone stamps, not sensor time) plus "
                                            "unmeasured BLE delay and clock offset; too coarse for tf interpolation"},
            "real": not manifest.get("synthetic", False), "synthetic": manifest.get("synthetic", False),
            "provenance": {
                "method": "SIFT keyframe shortlist -> LiDAR back-projection -> per-keyframe AP3P RANSAC + LM (OpenCV "
                          f"{cv2.__version__}); FOV grid {FOV_GRID_DEG} deg unless k/hfov_deg given",
                "focal": focal,
                "iphone": {"capture_id": world.get("capture_id"), "run_id": world["run_id"], "root": world.get("root"), "device": world["device"],
                           "source": "capture-app-ios", "keyframes": [kf["frame_id"] for kf in world["keyframes"]],
                           "excluded_times": world["exclude_times"], "exclude_gap_s": world["exclude_gap_s"]},
                "mentra": {"session": manifest.get("session"), "root": str(mentra.resolve()),
                           "device": manifest.get("device"), "source": manifest.get("source")},
                "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            },
            "summary": {"frames": len(results), "frames_in_run": total, "ok": sum(r["status"] == "ok" for r in results)},
            "frames": results,
        }, indent=1))
    return results


if __name__ == "__main__":
    found = align(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
    print(json.dumps({"frames": len(found), "ok": sum(r["status"] == "ok" for r in found)}))
