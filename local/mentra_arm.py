"""Mentra Live first-person hands -> human arm chain (shoulder, elbow, wrist) per hand sample, for
retargeting the wearer's arm motion onto a humanoid. Human-arm ESTIMATES, not robot joint commands:
the per-robot IK is out of scope.

    python local/mentra_arm.py <run dir or zip> [--recon reconstruction.json] [--mentra-poses mentra_poses.json]
                               [--hands3d hands3d.json | --hand-scale 1.0] [--height 1.70] [--out dir]

Writes <out>/arm_chain.jsonl (one row per hand per hand_arm_poses record), <out>/arm_chain.json
(metadata + summary) and 3 overlay_<frameId>.png sanity images. numpy + OpenCV, CPU only.
Self-check: local/test_mentra_arm.py. Notes: local/MENTRA_ARM.md.

Frames (metres, right-handed):
- cam: OpenCV optical frame of the glasses image (+X right, +Y down, +Z forward), as mentra_retarget.
- ros: REP-103 head frame at the camera centre (+X forward, +Y left, +Z up); p_ros = CAM_TO_ROS p_cam.
- torso: REP-103 axes (+X forward, +Y left, +Z up = against gravity), origin at the neck pivot midway
  between the shoulder joint centres. Its yaw is ASSUMED equal to the head's yaw (the camera axis
  projected on the horizontal); the torso is assumed upright.
- world: the posed world when camera poses exist: an Augur SfM job's levelled world (+Y up, DA3-estimated
  metres) given with --recon, the head pose slerp/lerp-interpolated between its posed JPEGs on the frameId
  clock (mentra_retarget.head_at; gravity.head_far flags samples > ~0.5 s from a posed JPEG), or the ARKit
  world of mentra_poses.json (local/mentra_align.py), from a posed JPEG within ~0.5 s.

Method per hand sample:
1. Wrist: mentra_retarget.lift (Apple Vision 2D joints, PnP against the canonical palm) -> metric wrist.
2. Gravity: "up" in the cam frame from the nearest posed JPEG (levelled extrinsic), else the head is
   assumed level (up = -Y cam) and the row says so (gravity.source "assumed_level").
3. Head-on-torso: the camera's pitch and roll relative to gravity are applied at a neck pivot
   (x --neck-share); yaw is zero by the torso-yaw assumption. That places the eye, hence the camera,
   relative to canonical shoulders (proportions below).
4. Elbow: 2-link IK. Shoulder->wrist distance d fixes a circle of elbow positions; the swivel angle
   on it comes from Vision's 2D elbow (hand_arm_poses arms[], matched to this hand by wrist pixel)
   when the circle reprojects onto it, else the "elbow down" prior (swivel 0 = lowest point).
"""
from __future__ import annotations

import argparse
import bisect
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
import mentra_retarget as mr  # noqa: E402  read-only: lift, joints, fov_k, CAM_TO_ROS, find_root, load_world

le = mr.le

# Canonical adult body as fractions of stature H, from the Drillis & Contini (1966) segment model as
# reproduced in Winter, "Biomechanics and Motor Control of Human Movement", 4th ed. (2009), Fig. 4.1:
# eye height 0.936 H, shoulder (joint) height 0.818 H, shoulder width 0.259 H, upper arm 0.186 H,
# forearm 0.146 H. --height is the body-scale knob (default 1.70 m, a sex-pooled adult).
EYE_H, SHOULDER_H, SHOULDER_W, UPPER_ARM, FOREARM = 0.936, 0.818, 0.259, 0.186, 0.146
# ponytail: the model gives no fore-aft offset; 9 cm eye-ahead-of-shoulder (at H 1.70) is an estimate
# from head depth (eye ~2 cm behind the brow, glenohumeral centre under the ear), not a measurement.
EYE_FWD_PER_H = 0.09 / 1.70
DEFAULT_HEIGHT_M = 1.70
ELBOW_MIN_CONF = 0.3
ARM_MATCH_PX = 80.0  # Vision arm wrist must lie this close (or 0.8 x palm px, if larger) to the hand's wrist
SWIVEL_STEP_DEG = 0.5
FOREARM_PRIOR_DEG = 6.0  # solve(forearm_cam): swivel this many degrees from elbow-down costs as much as 1 deg of forearm mismatch
# Ordinal gravity quality by source (not a metric error): how far the "up" vector can be trusted.
GRAVITY_CONF = {"arkit_gravity": 0.9, "floor_plane": 0.8, "camera_roll": 0.6, "camera_mean": 0.35, "assumed_level": 0.2}


def body_model(height: float = DEFAULT_HEIGHT_M) -> dict:
    """Torso-frame (REP-103, origin at the neck pivot) canonical points and link lengths, metres."""
    half = SHOULDER_W * height / 2
    return {"height_m": height, "upper_arm_m": UPPER_ARM * height, "forearm_m": FOREARM * height,
            "eye_upright": np.array([EYE_FWD_PER_H * height, 0.0, (EYE_H - SHOULDER_H) * height]),
            "shoulder": {"right": np.array([0.0, -half, 0.0]), "left": np.array([0.0, half, 0.0])}}


def torso_axes(up_cam: np.ndarray) -> np.ndarray:
    """3x3 whose columns are the torso x (forward), y (left), z (up) in cam coordinates."""
    up = up_cam / np.linalg.norm(up_cam)
    fwd = np.array([0.0, 0.0, 1.0]) - up[2] * up  # camera axis on the horizontal: torso yaw = head yaw
    if np.linalg.norm(fwd) < 0.2:  # looking (almost) straight down: image-up points forward
        fwd = np.array([0.0, -1.0, 0.0]) - (-up[1]) * up
    fwd /= np.linalg.norm(fwd)
    return np.column_stack([fwd, np.cross(up, fwd), up])


def scaled_rotation(r: np.ndarray, share: float) -> np.ndarray:
    rvec = cv2.Rodrigues(r)[0]
    return cv2.Rodrigues(rvec * share)[0]


def solve(wrist_cam, side: str, up_cam, body: dict, k=None, elbow_px=None, neck_share: float = 1.0, forearm_cam=None) -> dict:
    """One arm: torso axes, every joint in torso and cam frames, elbow source and the human angles. forearm_cam: a
    direction the forearm (elbow -> wrist) should follow, in the cam frame (the hand's own wrist -> middle knuckle
    direction: a forearm and a hand that is not bent far at the wrist point alike); used where no 2D elbow decides."""
    a = torso_axes(np.asarray(up_cam, float))  # torso -> cam rotation
    head = a.T @ mr.CAM_TO_ROS.T  # head REP-103 axes in torso coordinates (pitch + roll only)
    eye = scaled_rotation(head, neck_share) @ body["eye_upright"]  # camera centre, torso frame
    to_cam = lambda p: a @ (p - eye)  # noqa: E731
    w = a.T @ np.asarray(wrist_cam, float) + eye
    s = body["shoulder"][side]
    l1, l2 = body["upper_arm_m"], body["forearm_m"]
    d = w - s
    dist = float(np.linalg.norm(d))
    n = d / dist
    reach = "ok" if abs(l1 - l2) + 1e-3 < dist < l1 + l2 else ("beyond_arm_length" if dist >= l1 + l2 else "closer_than_folded_arm")
    dc = float(np.clip(dist, abs(l1 - l2) + 1e-6, l1 + l2 - 1e-6))
    along = (dc * dc + l1 * l1 - l2 * l2) / (2 * dc)
    radius = math.sqrt(max(l1 * l1 - along * along, 0.0))
    centre = s + along * n
    u = np.array([0.0, 0.0, -1.0]) - (-n[2]) * n  # "down" across the circle: swivel 0 = elbow lowest
    u = u / np.linalg.norm(u) if np.linalg.norm(u) > 1e-6 else np.cross(n, [1.0, 0, 0]) / np.linalg.norm(np.cross(n, [1.0, 0, 0]))
    v = np.cross(n, u) * (-1 if side == "right" else 1)  # +swivel swings the elbow outward (lateral)
    phis = np.radians(np.arange(-180, 180, SWIVEL_STEP_DEG))
    elbows = centre + radius * (np.cos(phis)[:, None] * u + np.sin(phis)[:, None] * v)
    phi, source, reproj, solutions = 0.0, "prior", None, 0
    if elbow_px is not None and k is not None and reach == "ok":
        cam = (elbows - eye) @ a.T
        ok = cam[:, 2] > 0.02
        px = (cam[:, :2] / np.where(ok, cam[:, 2], 1)[:, None]) @ k[:2, :2].T + k[:2, 2]
        err = np.where(ok, np.linalg.norm(px - elbow_px, axis=1), np.inf)
        thr = max(25.0, 0.35 * float(np.linalg.norm(np.asarray(elbow_px) - (k @ wrist_cam / wrist_cam[2])[:2])))
        # Two points of one image ray can both lie on the circle: keep each local minimum under
        # the threshold and take the one nearest the elbow-down prior.
        minima = [i for i in range(len(err)) if err[i] < thr and err[i] <= err[i - 1] and err[i] <= err[(i + 1) % len(err)]]
        solutions = len(minima)
        if minima:
            i = min(minima, key=lambda i: abs(phis[i]))
            phi, source, reproj = float(phis[i]), "measured_2d", float(err[i])
        else:
            reproj = float(err.min()) if np.isfinite(err.min()) else None
    if source == "prior" and forearm_cam is not None and reach == "ok" and radius > 0.01:
        # The elbow on its circle whose forearm runs closest to the hand's direction; ties kept near elbow-down by
        # 1 deg of cost per FOREARM_PRIOR_DEG of swivel.
        f = a.T @ (np.asarray(forearm_cam, float) / np.linalg.norm(forearm_cam))
        fore_dirs = w - elbows
        fore_dirs /= np.linalg.norm(fore_dirs, axis=1, keepdims=True)
        cost = np.degrees(np.arccos(np.clip(fore_dirs @ f, -1, 1))) + np.abs(np.degrees(phis)) / FOREARM_PRIOR_DEG
        i = int(np.argmin(cost))
        phi, source = float(phis[i]), "hand_direction"
    e = centre + radius * (math.cos(phi) * u + math.sin(phi) * v)
    upper, fore = e - s, w - e
    elevation = math.acos(float(np.clip(-upper[2] / np.linalg.norm(upper), -1, 1)))
    outward = upper[1] * (-1 if side == "right" else 1)
    azimuth = math.atan2(outward, upper[0])
    flexion = math.acos(float(np.clip(upper @ fore / (np.linalg.norm(upper) * np.linalg.norm(fore)), -1, 1)))
    reach_ok = reach == "ok"
    return {"side": side, "axes": a, "eye": eye, "torso": {"shoulder": s, "elbow": e, "wrist": w},
            "cam": {"shoulder": to_cam(s), "elbow": to_cam(e), "wrist": np.asarray(wrist_cam, float)},
            "reach": reach, "reach_ok": reach_ok, "shoulder_wrist_m": dist, "arm_length_m": l1 + l2,
            "elbow_source": source, "elbow_reproj_px": reproj, "elbow_2d_solutions": solutions,
            "angles": {"shoulder_azimuth": (azimuth, reach_ok and math.sin(elevation) > math.sin(math.radians(10))),
                       "shoulder_elevation": (elevation, reach_ok), "elbow_flexion": (flexion, reach_ok),
                       "swivel": (phi, reach_ok and radius > 0.01)}}


def wrist_fit(hand: dict, k: np.ndarray, scale: float, mirror: bool) -> dict:
    """Palm-only part of mentra_retarget.lift: the arm needs the wrist, not the thumb/index chains, so
    chain rejections (finger depth ambiguity, stretch) do not drop the sample. Same palm gates as lift."""
    uv, conf = mr.joints(hand)
    palm = [mr.J[n] for n in mr.PALM]
    confidence = round(float(hand.get("confidence", 0)) * float(np.mean(conf[palm])), 4)
    if hand.get("confidence", 0) < mr.MIN_HAND_CONF:
        return mr.reject("low_hand_confidence", confidence=confidence)
    if np.isnan(uv[palm]).any() or conf[palm].min() < mr.MIN_JOINT_CONF:
        return mr.reject("palm_joints_low_confidence", confidence=confidence)
    fits = mr.fit_palm(uv[palm], k, mirror, scale)
    if not fits:
        return mr.reject("pnp_failed", confidence=confidence)
    rms, r, t = fits[0]
    alt = next((f[0] for f in fits[1:] if mr.rot_deg(f[1], r) > mr.PNP_ALT_DEG), None)
    palm_px = float(np.linalg.norm(uv[mr.J["wrist"]] - uv[mr.J["middleMCP"]]))
    extra = {"confidence": confidence, "reproj_px": round(rms, 2)}
    if rms > max(mr.MAX_REPROJ_PX, mr.MAX_REPROJ_FRAC * palm_px):
        return mr.reject("reprojection_error", **extra)
    if alt is not None and alt - rms < mr.PNP_TIE_PX:
        return mr.reject("palm_pose_ambiguous", **extra)
    if not mr.DEPTH_RANGE_M[0] <= t[2] <= mr.DEPTH_RANGE_M[1]:
        return mr.reject("depth_out_of_range", **extra)
    return {"valid": True, "reason": None, "rot": r, "t": t, **extra}


def load_run(root: Path, max_gap_s: float = 0.4) -> tuple[list, list, tuple, dict, dict]:
    """(JPEG frames, hand records sorted by t, image size, sides, side evidence), loaded, clocked and
    sided exactly as mentra_retarget.process does (mentra_retarget.clock, mentra_retarget.track_sides)."""
    frames = [f for f in mr.mi._frames(root) if mr.mi._epoch(f.get("timestamp")) is not None]
    records = [r for r in mr.ci._jsonl(root / "hand_arm_poses.jsonl") if isinstance(r.get("frameId"), int)]
    if frames or records:
        mr.clock(frames + records)
    frames.sort(key=lambda f: f["frameId"])
    records.sort(key=lambda r: (r["t"], r["frameId"]))
    size = next(((r["frameWidth"], r["frameHeight"]) for r in records if r.get("frameWidth")), (1280, 720))
    sides, evidence = mr.track_sides(records, *size, max_gap_s)
    return frames, records, size, sides, evidence


def arm_elbow(record: dict, hand: dict) -> tuple[np.ndarray | None, float | None]:
    """Vision's 2D elbow of the arm whose wrist sits on this hand's wrist (bystanders' arms are dropped)."""
    uv = mr.joints(hand)[0]
    if np.isnan(uv[0]).any():
        return None, None
    limit = max(ARM_MATCH_PX, 0.8 * float(np.linalg.norm(uv[mr.J["wrist"]] - uv[mr.J["middleMCP"]])))
    best = None
    for arm in record.get("arms") or []:
        e, w = arm.get("elbow") or {}, arm.get("wrist") or {}
        if e.get("confidence", 0) < ELBOW_MIN_CONF or "x" not in w or "x" not in e:
            continue
        gap = math.hypot(w["x"] - uv[0, 0], w["y"] - uv[0, 1])
        if gap < limit and (best is None or gap < best[0]):
            best = (gap, np.array([e["x"], e["y"]]), float(e["confidence"]))
    return (best[1], best[2]) if best else (None, None)


def load_poses(recon: Path | None, mentra_poses: Path | None, root: Path | None = None) -> tuple[list[int], list[np.ndarray], dict]:
    """Sorted frame ids, OpenCV camera-to-world 4x4s and world metadata (world +Y up in both cases).
    recon: an Augur job's reconstruction.json via mentra_retarget.load_sfm (fitted views only, md5-checked)."""
    if recon:
        ids, c2ws, meta = mr.load_sfm(recon, root)
        return ids, c2ws, {**meta, "posed_frames": len(ids), "interpolated": True}
    if mentra_poses:
        ids, c2w, meta = mr.load_world(mentra_poses)
        return ids, c2w, {"world": meta.get("world") or "ARKit world of mentra_poses.json (+Y up)",
                          "up_source": "arkit_gravity", "posed_frames": len(ids), "median_focal_px": meta.get("median_focal_px")}
    return [], [], {}


def r3(v):
    return None if v is None else [round(float(x), 4) for x in v]


def process(root: Path, out: Path, recon: Path | None = None, mentra_poses: Path | None = None, hfov_deg=None, fx=None,
            hand_scale: float = 1.0, hand_scale_source: str = "default 1.0 (canonical adult hand)",
            height: float = DEFAULT_HEIGHT_M, neck_share: float = 1.0, lens: bool = False) -> dict:
    """recon implies lens: joints undistorted with mentra_retarget.LENS and its K used."""
    manifest = json.loads((root / "manifest.json").read_text()) if (root / "manifest.json").is_file() else {}
    frames, records, size, sides, side_evidence = load_run(root)
    ids, c2ws, world = load_poses(recon, mentra_poses, root)
    k = mr.fov_k(*size, hfov_deg or mr.DEFAULT_HFOV_DEG)
    if lens or recon:
        mr.undistort(records)
        k, hfov_deg, fx = mr.lens_k(), None, None
    k_source = f"--fx {fx}" if fx else f"--hfov {hfov_deg} deg" if hfov_deg else None
    if fx or (not hfov_deg and not (lens or recon) and world.get("median_focal_px")):
        k[0, 0] = k[1, 1] = fx or world["median_focal_px"]
        k_source = k_source or "median focal_px of mentra_poses.json"
    k_source = k_source or (mr.LENS["source"] + "; joints undistorted onto this K" if lens or recon else
                            f"mentra_retarget default hfov {mr.DEFAULT_HFOV_DEG} deg (unverified)")
    body = body_model(height)
    g_conf = GRAVITY_CONF.get(world.get("up_source"), 0.3)

    rows, keep, counts = [], [], Counter()
    for i, record in enumerate(records):
        hands = record.get("hands") or []
        named = [sides.get((i, j)) for j in range(len(hands))]
        dup = Counter(x["side"] for x in named if x)
        for hand, named_side in zip(hands, named):
            side = named_side and named_side["side"]
            row = {"t": round(record["t"], 3), "frame_id": record["frameId"], "timestamp": record.get("timestamp"),
                   "hand": side, "track": named_side and named_side["track"], "vision_label": hand.get("chirality"),
                   "valid": False, "reason": None}
            rows.append(row)
            if side is None or dup[side] > 1:
                row["reason"] = "no_joints" if side is None else "duplicate_side"
                continue
            fit = wrist_fit(hand, k, hand_scale, side == "left")
            row["claw_valid"] = mr.lift(hand, k, hand_scale, mirror=side == "left")["valid"]  # same sample in claw_actions
            if not fit["valid"]:
                row["reason"] = fit["reason"]
                continue
            if recon:  # interpolated between posed JPEGs (frameId clock), flagged when far from one
                h = mr.head_at(ids, c2ws, record["frameId"]) if ids else None
                posed, m, pose_fid = h is not None, h and h["c2w"], h and h["pose_frame_id"]
            else:
                j = min(range(len(ids)), key=lambda j: abs(ids[j] - record["frameId"]), default=None) if ids else None
                h, posed = None, j is not None and abs(ids[j] - record["frameId"]) <= mr.WORLD_MAX_FRAMES
                m, pose_fid = (c2ws[j], ids[j]) if posed else (None, None)
            up = m[:3, :3].T @ [0.0, 1.0, 0.0] if posed else np.array([0.0, -1.0, 0.0])
            elbow_px, elbow_conf = arm_elbow(record, hand)
            sol = solve(fit["t"], side, up, body, k, elbow_px, neck_share)
            counts["arm_2d_matched"] += elbow_px is not None
            gravity = {"source": ("interpolated_pose" if h and h["interpolated"] else "posed_jpeg") if posed else "assumed_level",
                       "up_source": world.get("up_source") if posed else None, "pose_frame_id": pose_fid, "up_cam": r3(up),
                       "head_near_frames": h and h["near"], "head_far": h and h["far"],
                       "confidence": g_conf if posed else GRAVITY_CONF["assumed_level"]}
            g = gravity["confidence"]
            wc = fit["confidence"]
            ec = round(wc * g * (elbow_conf if sol["elbow_source"] == "measured_2d" else 0.5), 4)
            kinds = {"wrist": "measured_2d_lifted", "shoulder": "inferred_canonical",
                     "elbow": "measured_2d" if sol["elbow_source"] == "measured_2d" else "inferred_prior"}
            confs = {"wrist": wc, "shoulder": round(0.7 * g, 4), "elbow": ec}
            joint_rows = {}
            for name in ("shoulder", "elbow", "wrist"):
                p = sol["cam"][name]
                joint_rows[name] = {"cam": r3(p), "ros": r3(mr.CAM_TO_ROS @ p), "torso": r3(sol["torso"][name]),
                                    "world": r3(m[:3, :3] @ p + m[:3, 3]) if posed else None,
                                    "valid": name != "elbow" or sol["reach_ok"], "confidence": confs[name], "kind": kinds[name]}
            joint_rows["elbow"].update(reproj_px=sol["elbow_reproj_px"] and round(sol["elbow_reproj_px"], 1),
                                       measured_px=r3(elbow_px), solutions_2d=sol["elbow_2d_solutions"])
            row.update(valid=True, reason=None if sol["reach_ok"] else sol["reach"], joints=joint_rows,
                       wrist_palm_quat_cam=r3(le.quat_xyzw(fit["rot"])), elbow_source=sol["elbow_source"],
                       reach_ok=sol["reach_ok"], shoulder_wrist_m=round(sol["shoulder_wrist_m"], 4),
                       arm_length_m=round(sol["arm_length_m"], 4), eye_torso=r3(sol["eye"]), gravity=gravity,
                       angles={**{key: {"rad": round(v, 4), "deg": round(math.degrees(v), 1), "valid": bool(ok)}
                                  for key, (v, ok) in sol["angles"].items()},
                               "kind": "estimate (human arm, torso frame)", "confidence": ec},
                       hand_reproj_px=fit["reproj_px"])
            keep.append((record, hand, sol))

    valid = [r for r in rows if r["valid"]]
    out.mkdir(parents=True, exist_ok=True)
    (out / "arm_chain.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    summary = {
        "hand_samples": len(rows), "arm_rows": len(valid), "valid_fraction": round(len(valid) / len(rows), 3) if rows else None,
        "rejections": dict(Counter(r["reason"] for r in rows if not r["valid"]).most_common()),
        "elbow_source": dict(Counter(r["elbow_source"] for r in valid)), "arm_2d_matched": counts["arm_2d_matched"],
        "elbow_2d_ambiguous": sum(r["joints"]["elbow"]["solutions_2d"] > 1 for r in valid),
        "reach_failures": dict(Counter(r["reason"] for r in valid if not r["reach_ok"])),
        "gravity_source": dict(Counter(r["gravity"]["source"] for r in valid)), "side_evidence": side_evidence,
        "median_shoulder_wrist_m": round(float(np.median([r["shoulder_wrist_m"] for r in valid])), 3) if valid else None,
        "median_angles_deg": {key: round(float(np.median([r["angles"][key]["deg"] for r in valid if r["angles"][key]["valid"]])), 1)
                              for key in ("shoulder_azimuth", "shoulder_elevation", "elbow_flexion", "swivel")
                              if any(r["angles"][key]["valid"] for r in valid)},
    }
    summary["overlays"] = overlays(frames, keep, k, out)
    meta = {
        "units": "metres, radians (angles also in degrees); t in Unix epoch seconds",
        "synthetic": False, "real": True,
        "what": "per hand sample, an estimated HUMAN arm chain (shoulder, elbow, wrist) and human arm angles. "
                "Not robot joint commands: map onto a given robot with that robot's own IK.",
        "frames": {
            "cam": "OpenCV optical frame of the Mentra image (+X right, +Y down, +Z forward), origin at the camera centre",
            "ros": "REP-103 head frame at the camera centre (+X forward, +Y left, +Z up); p_ros = cam_to_ros_R @ p_cam",
            "cam_to_ros_R": mr.CAM_TO_ROS.tolist(),
            "torso": "REP-103 axes (+X forward, +Y left, +Z up against gravity), origin at the neck pivot midway between "
                     "the shoulder joint centres; torso yaw ASSUMED = head yaw, torso assumed upright",
            "world": world.get("world") or "not available: no --recon or --mentra-poses given",
        },
        "fields": {
            "joints.<name>": "cam / ros / torso / world positions, valid, confidence, kind (measured_2d_lifted = Vision 2D + "
                             "canonical-palm PnP depth; measured_2d = swivel set by Vision's 2D elbow; inferred_* = model)",
            "angles": "shoulder_azimuth: upper arm's horizontal direction, 0 = forward, + = outward; shoulder_elevation: "
                      "0 = hanging, pi/2 = horizontal; elbow_flexion: 0 = straight; swivel: elbow on its IK circle, "
                      "0 = lowest point, + = outward. All in the torso frame.",
            "reach_ok": "false when shoulder->wrist is longer than the canonical arm (or shorter than the folded arm): "
                        "the elbow is then on the straight line and marked invalid",
            "gravity": "posed_jpeg = 'up' from the posed JPEG's levelled extrinsic; interpolated_pose = from the head pose "
                       "interpolated between posed JPEGs (head_near_frames to the nearest one); assumed_level = no pose, head "
                       "taken as level (up = -Y cam), which is wrong whenever the wearer looks down",
            "confidence": "ordinal 0-1 score (detector x gravity-source quality x elbow evidence), not a metric error",
        },
        "intrinsics": {"k": np.round(k, 3).tolist(), "image_size": list(size), "source": k_source},
        "body_model": {"source": "Drillis & Contini 1966 segment proportions (Winter 2009, Fig. 4.1); eye 9 cm ahead of "
                                 "the shoulders is an estimate", "height_m": height,
                       "upper_arm_m": round(body["upper_arm_m"], 4), "forearm_m": round(body["forearm_m"], 4),
                       "eye_upright_torso_m": r3(body["eye_upright"]), "shoulder_torso_m": {s: r3(p) for s, p in body["shoulder"].items()},
                       "neck_share": neck_share,
                       "note": "camera centre taken as the eye midpoint; camera pitch/roll times neck_share rotate the head about "
                               "the neck pivot; no camera mount tilt is modelled"},
        "hand": {"source": "palm-only part of mentra_retarget.lift (canonical adult palm, PnP; same palm gates); "
                          "claw_valid says whether the full lift (thumb/index) also passed", "hand_scale": hand_scale,
                 "hand_scale_source": hand_scale_source},
        "elbow_rules": {"min_2d_confidence": ELBOW_MIN_CONF, "arm_match_px": f"max({ARM_MATCH_PX}, 0.8 x wrist->middleMCP px)",
                        "consistency_px": "max(25, 0.35 x |elbow_px - wrist_px|)", "swivel_step_deg": SWIVEL_STEP_DEG,
                        "two_ray_solutions": "the one nearest the elbow-down prior is kept (elbow.solutions_2d counts them)"},
        "sides": "mentra_retarget.track_sides (forearm entry side voted over a hand track); Vision's label kept as vision_label",
        "timing": {"method": "mentra_retarget.clock (whole-second stamps + frameId at the measured frame rate), as claw_actions",
                   "accuracy": "absolute within the record's whole second; relative ~0.1-0.3 s"},
        "provenance": {"run_id": manifest.get("session") or root.name, "device": manifest.get("device"),
                       "source": manifest.get("source", "mentra-live"), "input": str(root),
                       "recon": str(recon) if recon else None, "mentra_poses": str(mentra_poses) if mentra_poses else None,
                       "world_poses": {key: v for key, v in world.items() if key != "world"} or None,
                       "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "tool": "local/mentra_arm.py"},
        "summary": summary, "rows_file": "arm_chain.jsonl",
    }
    (out / "arm_chain.json").write_text(json.dumps(meta, indent=1))
    return meta


def _segment(k, a, b, size, zmin=0.05):
    """Image segment of the 3D cam segment a-b, clipped to z > zmin and to the image, or None."""
    if a[2] < zmin and b[2] < zmin:
        return None
    if a[2] < zmin:
        a = a + (b - a) * (zmin - a[2]) / (b[2] - a[2])
    if b[2] < zmin:
        b = b + (a - b) * (zmin - b[2]) / (a[2] - b[2])
    pa, pb = ((k @ p / p[2])[:2] for p in (a, b))
    big = 1e5  # keep cv2's int conversion sane before clipping
    ok, p, q = cv2.clipLine((0, 0, *size), tuple(int(np.clip(v, -big, big)) for v in pa), tuple(int(np.clip(v, -big, big)) for v in pb))
    return (p, q) if ok else None


def overlays(frames: list[dict], keep: list, k: np.ndarray, out: Path, count: int = 3) -> list[dict]:
    """Projected chain (wrist green, elbow yellow = measured / orange = prior, shoulder red) on the nearest JPEG."""
    if not keep or not frames:
        return []
    by_id = {f["frameId"]: f for f in frames}
    ids = sorted(by_id)
    near = lambda fid: ids[min(range(len(ids)), key=lambda i: abs(ids[i] - fid))]  # noqa: E731
    # Prefer hand samples close to a JPEG, with a measured elbow, within reach, wrist well inside the image.
    inside = lambda hand: (lambda w: 0.2 * k[0, 2] < w[0] < 1.8 * k[0, 2] and w[1] < 1.6 * k[1, 2])(mr.joints(hand)[0][0])  # noqa: E731
    ranked = sorted(keep, key=lambda x: (abs(near(x[0]["frameId"]) - x[0]["frameId"]) > 3, x[2]["elbow_source"] != "measured_2d",
                                         not x[2]["reach_ok"], not inside(x[1])))
    picked = []
    for record, _, _ in ranked:
        if record["frameId"] not in picked and all(abs(record["frameId"] - p) > 30 for p in picked):
            picked.append(record["frameId"])
        if len(picked) == count:
            break
    done = []
    for fid in picked:
        jpeg = by_id[near(fid)]
        image = cv2.imread(str(jpeg["path"]))
        if image is None:
            continue
        size = (image.shape[1], image.shape[0])
        for record, hand, sol in keep:
            if record["frameId"] != fid:
                continue
            c = sol["cam"]
            colour = (0, 255, 255) if sol["elbow_source"] == "measured_2d" else (0, 140, 255)
            for a, b, col in ((c["shoulder"], c["elbow"], (0, 0, 255)), (c["elbow"], c["wrist"], colour)):
                seg = _segment(k, a, b, size)
                if seg:
                    cv2.line(image, seg[0], seg[1], col, 4)
            for name, col in (("wrist", (0, 255, 0)), ("elbow", colour), ("shoulder", (0, 0, 255))):
                p = c[name]
                if p[2] > 0.05:
                    cv2.circle(image, tuple(int(np.clip(v, -1e5, 1e5)) for v in (k @ p / p[2])[:2]), 9, col, -1)
            elbow_px, _ = arm_elbow(record, hand)
            if elbow_px is not None:
                cv2.drawMarker(image, tuple(int(v) for v in elbow_px), (255, 255, 0), cv2.MARKER_CROSS, 24, 3)
            w = mr.joints(hand)[0][0]
            label = (f"{sol['side']}: elbow {sol['elbow_source']} reach {'ok' if sol['reach_ok'] else sol['reach']} "
                     f"elev {math.degrees(sol['angles']['shoulder_elevation'][0]):.0f} flex {math.degrees(sol['angles']['elbow_flexion'][0]):.0f}")
            cv2.putText(image, label, (int(np.clip(w[0] - 200, 5, size[0] - 600)), int(np.clip(w[1] + 40, 60, size[1] - 10))),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        cv2.putText(image, f"hands frameId {fid} on JPEG {jpeg['frameId']}; red = shoulder (canonical), off-image if not drawn",
                    (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        name = f"overlay_{fid}.png"
        cv2.imwrite(str(out / name), image)
        done.append({"file": name, "hand_frame_id": fid, "jpeg_frame_id": jpeg["frameId"]})
    return done


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("run", type=Path, help="unpacked Mentra run folder or its zip")
    p.add_argument("--recon", type=Path, help="Augur SfM job reconstruction.json (request.json + inputs/ beside it) for gravity + world")
    p.add_argument("--mentra-poses", type=Path, help="mentra_poses.json from local/mentra_align.py (ARKit world)")
    p.add_argument("--hands3d", type=Path, help="hands3d.json from local/mentra_hands3d.py: use its per-run hand scale")
    p.add_argument("--hand-scale", type=float, help="wearer's hand / canonical adult hand (overrides --hands3d)")
    p.add_argument("--height", type=float, default=DEFAULT_HEIGHT_M, help="wearer's stature m (body-scale knob)")
    p.add_argument("--neck-share", type=float, default=1.0, help="share of camera pitch/roll applied at the neck pivot")
    p.add_argument("--hfov", type=float, help="horizontal FOV deg (default: mentra_retarget's)")
    p.add_argument("--lens", action="store_true", help="undistort with the solved Mentra lens and use its K (implied by --recon)")
    p.add_argument("--fx", type=float, help="focal length px (overrides --hfov)")
    p.add_argument("--out", type=Path, help="output folder (default ../augur-robotics-out/mentra-arm/<run>)")
    a = p.parse_args(argv)
    scale, scale_source = 1.0, "default 1.0 (canonical adult hand)"
    if a.hand_scale:
        scale, scale_source = a.hand_scale, "--hand-scale"
    elif a.hands3d:
        h3 = json.loads(a.hands3d.read_text())
        if h3.get("hand_scale", {}).get("value"):
            scale, scale_source = h3["hand_scale"]["value"], f"MediaPipe per-run scale from {a.hands3d}"
    with tempfile.TemporaryDirectory(prefix="mentra-arm-") as temp:
        root = mr.find_root(a.run, Path(temp))
        out = a.out or HERE.parent.parent / "augur-robotics-out" / "mentra-arm" / root.name
        meta = process(root, out, a.recon, a.mentra_poses, a.hfov, a.fx, scale, scale_source, a.height, a.neck_share, a.lens)
    print(json.dumps({"run": meta["provenance"]["run_id"], "out": str(out), **meta["summary"]}))


if __name__ == "__main__":
    main()
