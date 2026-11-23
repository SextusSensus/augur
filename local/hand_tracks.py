"""Hands from a Mentra run's saved video, on every picture, for worker_twin.py.

    python local/hand_tracks.py <run dir> <hand_landmarker.task> <out.jsonl>     # detect: needs mediapipe
    python -I local/test_hand_tracks.py                                          # self-check: numpy + OpenCV only

Detect: MediaPipe Hand Landmarker (Apache-2.0 code and model; no MANO-based model) in video mode on every picture
of every saved segment. After a header line, one JSON line per picture: frameId and, per hand, 21 2D landmarks
(raw picture pixels), 21 "world" landmarks (metres: the model's own learned hand shape and scale, axes as the
picture's) and the model's left/right label and score. Only this step needs mediapipe, so it may run under
another Python than the rest (cpu_worker: AUGUR_PYTHON_HANDS).

3D (optional, on the GPU; the default where installed): NVIDIA EgoHand v1 (OpenMDW-1.1, no MANO) reconstructs each hand in
metric camera space from a box around it. `boxes` writes those boxes from the tracks (the sides worker_twin will give
them), EgoHand runs on the run's video, and `merge` adds its 21 joints (camera frame, metres; its SOMA hand's 25 less the
four finger metacarpal bases) to the detections as each hand's "cam". Its hand size is its own estimate, not an assumed
adult hand: on run 20261113-230535's first 30 s it put 100 % / 98 % of left / right wrists within the arm's reach,
against 61 % / 88 % for the model shape at an average hand size.

Place (assemble, used by worker_twin.py; cam frame: OpenCV optical, +X right, +Y down, +Z forward, metres):
- EgoHand: where a hand has "cam" for the side it is given, its joints as they are, the palm rotation from them.
- side: where the forearm enters the picture, voted along a track (mentra_retarget.track_sides), never the
  model's label. A hand whose label disagrees has its world shape mirrored in depth, the other reading of the
  same outline, and is marked relabelled.
- size: the world shape is scaled so that its palm is the canonical palm (mentra_retarget.CANON_PALM times the
  wearer's hand scale), as the 2D-only fit assumes. Depth therefore still comes from an assumed hand size.
- pose: PnP of all 21 points onto their own 2D landmarks. They are not flat, so the flat palm's two poses do
  not arise.
- time: within a track, the wrist's range (the noisy part: it comes from the hand's apparent size) is median
  filtered and smoothed most; its direction, the palm rotation and the hand's shape less. Gaps of up to
  MAX_GAP_S inside a track are interpolated and marked. Nothing is carried across a longer gap, and a hand seen
  on fewer than MIN_SEGMENT pictures in a row is dropped.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mentra_retarget as mr  # noqa: E402
from mentra_hands3d import MAX_SHAPE_RMS_M, umeyama  # noqa: E402

le, J = mr.le, mr.J
PALM = [J[n] for n in mr.PALM]
SCHEMA = "augur.hand-detections.v1"
MODEL_URL = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
MIN_SCORE = 0.3  # MediaPipe's detection, presence and tracking thresholds (its default 0.5 misses hands at the picture's edge)
# A 21-point fit lands 7 px (median) from its own landmarks on real runs; past this RMS, or this share of the
# wrist -> middle-knuckle length in pixels if larger, the shape and the outline disagree and the hand is dropped.
MAX_REPROJ_PX, MAX_REPROJ_FRAC = 8.0, 0.2
# Time. Centred Gaussians (seconds), so no lag. Measured on run 20261113-230535: the per-picture range changes by a
# median 1.7 cm between pictures, as much as a working hand moves in one, so the range is smoothed over ~3 pictures
# either side after a 5-picture median; the direction comes from pixels and needs little.
SMOOTH_S = {"range": 0.10, "direction": 0.03, "rotation": 0.06, "shape": 0.05}
MEDIAN_PICTURES = 5
MAX_GAP_S = 0.2  # a track's gap up to this is interpolated; a longer one ends the segment
MAX_SPEED_M_S, JUMP_M = 2.0, 0.15  # a raw wrist farther than JUMP_M + MAX_SPEED_M_S x dt from the last one starts a new segment
MIN_SEGMENT = 3
# Prediction where a hand is hidden or out of view (kind "predicted", always marked, never "tracked"): a gap of up to
# BRIDGE_S between two seen hands of a side is bridged by a cubic (Hermite) path that leaves and arrives with the hand's
# own velocities, so the arm neither vanishes nor jumps; at the start or end of a longer absence the hand coasts on its
# last velocity, which fades with time constant COAST_TAU_S, for at most COAST_S. VELOCITY_S: the stretch of seen hands
# a velocity is measured over. ponytail: a kinematic guess, not a learned motion prior; mask kind "predicted" wherever
# only observed hands should count.
BRIDGE_S, COAST_S, COAST_TAU_S, VELOCITY_S = 1.5, 0.5, 0.15, 0.12
# A bridge's end tangents are capped at the distance between its ends plus this, so a hand that leaves fast and comes
# back near where it left is not swung far past both (uncapped: 0.35 m past for 1 m/s over 1.4 s).
BRIDGE_TANGENT_SLACK_M = 0.05
# MediaPipe hands of a side are rescaled to EgoHand's median hand size only with at least this many EgoHand hands of it.
RESCALE_MIN_EGOHAND = 30
EGOHAND_21 = [0, 1, 2, 3, 4, 6, 7, 8, 9, 11, 12, 13, 14, 16, 17, 18, 19, 21, 22, 23, 24]  # SOMA hand 25 -> HAND_JOINTS 21
# EgoHand's hand against the canonical adult palm: outside this its metric depth is not trusted (adult hands span about
# 0.8-1.2; reprojection cannot see scale, so this is the only check on it).
EGOHAND_SIZE = (0.7, 1.4)
# Reappearance (a side's hand seen again after at least REAPPEAR_GAP_S unseen; 2026-11-20, dishes twin: 28 reappearances
# moved the wrist over 15 cm, the left 45 cm at 7.67 s, the right 90 cm at 10.28 s):
# - side swap: its first wrist lies within SWAP_M of where the other side's hand was last seen (within SWAP_LOOK_S
#   before) and at least SWAP_RATIO x farther from its own side's last: the other hand given this side (track_sides
#   votes by forearm entry, which a hand crossing the body defeats). Its hands up to the next gap, at most SWAP_MAX_S,
#   are dropped (side_swap_dropped); relabelling would need them placed again with the other hand's shape. Not when the
#   other side has a tracked hand on the same picture over SWAP_APART_M from it: two hands (both on one plate).
# - off-picture entry: its first hands are off the picture (off_picture) and its wrist moved more than
#   JUMP_M + REAPPEAR_M_S x the gap from the side's last seen hand: those leading off-picture hands are dropped
#   (reappear_off_picture_dropped) up to its first hand on the picture, so prediction bridges to that one instead.
# Distances are from hands not dropped here (the side's last kept one; the other side's kept ones).
REAPPEAR_GAP_S, SWAP_M, SWAP_RATIO, SWAP_LOOK_S, REAPPEAR_M_S = 0.2, 0.15, 3.0, 1.0, 0.8
SWAP_APART_M, SWAP_MAX_S = 0.05, 1.0
BOX_PAD = 1.3  # a box is this much wider than the hand's 2D landmarks (EgoHand wants padded square boxes)
# Off the picture: a tracked hand whose 2D wrist lies outside the picture (or within OFF_PICTURE_MARGIN_PX of its border,
# where MediaPipe pins landmarks it cannot see) is a truncated hand: the model still scores it ~0.95, but its wrist and
# depth are a guess (run 20261113-230535: 865 of 2653 right tracked hands, whose targets jammed the right arm at its
# joint limits). It stays tracked (its fingers and palm are seen) but is marked off_picture, with palm_out (how many of
# the six palm landmarks are out the same way), and its score is multiplied by OFF_PICTURE_SCORE (score_model keeps the
# model's), so downstream weighs it like a guess (t2_arm_gpu: a soft target; the learned posture prior: not fitted).
OFF_PICTURE_MARGIN_PX, OFF_PICTURE_SCORE = 4.0, 0.5


def off_picture(uv, size) -> tuple[bool, int]:
    """(wrist off the picture, palm landmarks off it) for raw 2D joints uv (21 x 2, picture pixels; NaN: none) in a
    picture of size (w, h): off is beyond the border or within OFF_PICTURE_MARGIN_PX of it."""
    uv = np.asarray(uv, float).reshape(-1, 2)
    m = OFF_PICTURE_MARGIN_PX
    out = ~((uv[:, 0] >= m) & (uv[:, 0] <= size[0] - m) & (uv[:, 1] >= m) & (uv[:, 1] <= size[1] - m))  # NaN counts as out
    return bool(out[J["wrist"]]), int(out[PALM].sum())


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def detect(segments: list[dict], model: Path, out: Path) -> dict:
    """Run the hand model over every picture of `segments` (worker_twin.load_video) and write the detections file.
    Returns its header with the counts."""
    import mediapipe as mp
    from mediapipe.tasks.python import BaseOptions, vision

    head = {"schema": SCHEMA, "tool": "local/hand_tracks.py", "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "detector": {"name": "MediaPipe Hand Landmarker", "package": f"mediapipe=={mp.__version__}", "licence": "Apache-2.0",
                         "model": model.name, "model_sha256": sha256(model), "model_source": MODEL_URL,
                         "mode": "video (tracking), up to 2 hands, CPU", "min_confidence": MIN_SCORE},
            "units": "uv: raw picture pixels; world: metres, the model's own hand shape and scale, origin near the hand's centre",
            "joint_order": le.HAND_JOINTS,
            "video": [{"file": seg["file"], "frame_id": seg["frame_id"]} for seg in segments]}
    pictures = hands = 0
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(head) + "\n")
        for si, seg in enumerate(segments):
            options = vision.HandLandmarkerOptions(
                base_options=BaseOptions(model_asset_path=str(model), delegate=BaseOptions.Delegate.CPU),
                running_mode=vision.RunningMode.VIDEO, num_hands=2, min_hand_detection_confidence=MIN_SCORE,
                min_hand_presence_confidence=MIN_SCORE, min_tracking_confidence=MIN_SCORE)
            with vision.HandLandmarker.create_from_options(options) as landmarker:  # a fresh tracker per segment
                cap, n, stamp = cv2.VideoCapture(str(seg["path"])), 0, -1
                while True:
                    ok, bgr = cap.read()
                    if not ok:
                        break
                    pts = cap.get(cv2.CAP_PROP_POS_MSEC)
                    stamp = max(stamp + 1, int(pts))  # video mode wants strictly increasing times
                    h, w = bgr.shape[:2]
                    image = mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)))
                    found = landmarker.detect_for_video(image, stamp)
                    row = {"frameId": seg["frame_id"] + n, "video": si, "t_s": round(pts / 1000, 4), "size": [w, h], "hands": [
                        {"label": side[0].category_name.lower(), "score": round(side[0].score, 4),
                         "uv": [[round(p.x * w, 2), round(p.y * h, 2)] for p in uv],
                         "world": [[round(p.x, 5), round(p.y, 5), round(p.z, 5)] for p in world]}
                        for uv, world, side in zip(found.hand_landmarks, found.hand_world_landmarks, found.handedness)]}
                    f.write(json.dumps(row, separators=(",", ":")) + "\n")
                    n, pictures, hands = n + 1, pictures + 1, hands + len(row["hands"])
                cap.release()
    return {**head, "pictures": pictures, "hands": hands}


def load(path: Path) -> tuple[dict, list[dict]]:
    """(header, one record per picture in the capture's hand_arm_poses shape) of a detections file, so that
    mentra_retarget's clock, undistort and track_sides read them as they read the phone's records. Each joint
    carries the hand's score as its confidence (the model gives none per joint)."""
    lines = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not lines or lines[0].get("schema") != SCHEMA:
        raise SystemExit(f"{path}: not a {SCHEMA} file")
    records = []
    for row in lines[1:]:
        records.append({"frameId": row["frameId"], "picture": (row["video"], row["t_s"]), "frameWidth": row["size"][0],
                        "frameHeight": row["size"][1], "hands": [
                            {"confidence": h["score"], "chirality": h["label"], "world": h["world"], "cam": h.get("cam"),
                             "cam_side": h.get("cam_side"), "cam_scale": h.get("cam_scale"),
                             "joints": [{"name": n, "x": x, "y": y, "confidence": h["score"]} for n, (x, y) in zip(le.HAND_JOINTS, h["uv"])]}
                            for h in row["hands"]]})
    return lines[0], records


def place(hand: dict, k: np.ndarray, mirror: bool, scale: float = 1.0) -> dict:
    """One detected hand in the cam frame: {valid, t (the wrist), rot (canonical palm -> cam), joints (21 x 3)}.
    The hand's joints must already be pinhole pixels (mentra_retarget.undistort)."""
    uv, _ = mr.joints(hand)
    egohand_rejected = None  # why EgoHand's hand was not used (then placed as MediaPipe's below)
    if hand.get("cam") is not None and hand.get("cam_side") == ("left" if mirror else "right"):  # EgoHand: metric already
        cam = np.array(hand["cam"], float)
        size, r_shape, _, rms = umeyama(mr.canon(mirror), cam[PALM])  # its palm ~ size x R x the canonical palm
        proj = cam[:, :2] / cam[:, 2:] @ k[:2, :2].T + k[:2, 2]
        rms_px = float(np.sqrt(np.nanmean(np.sum((proj - uv) ** 2, axis=1))))  # against the 2D tracker's landmarks
        if not EGOHAND_SIZE[0] <= size <= EGOHAND_SIZE[1] or rms > MAX_SHAPE_RMS_M * size:
            egohand_rejected = "egohand_size_or_shape"
        elif rms_px > 2 * max(MAX_REPROJ_PX, MAX_REPROJ_FRAC * float(np.linalg.norm(uv[J["wrist"]] - uv[J["middleMCP"]]))):
            egohand_rejected = "egohand_reprojection_error"
        elif not mr.DEPTH_RANGE_M[0] <= cam[0, 2] <= mr.DEPTH_RANGE_M[1]:
            egohand_rejected = "egohand_depth_out_of_range"
        else:
            return {"valid": True, "reason": None, "t": cam[0], "rot": r_shape, "joints": cam, "score": round(float(hand.get("confidence", 0)), 4),
                    "relabelled": False, "shape_scale": round(float(size), 3), "source": "egohand", "reproj_px": round(rms_px, 2),
                    "egohand_rejected": None}
    world = np.array(hand["world"], float)
    relabelled = (hand.get("chirality") == "left") != mirror
    if relabelled:
        world = world * [1.0, 1.0, -1.0]
    size, r_shape, _, rms = umeyama(mr.canon(mirror), world[PALM])  # the model's palm ~ size x R x the canonical palm
    extra = {"score": round(float(hand.get("confidence", 0)), 4), "relabelled": relabelled, "shape_scale": round(float(size), 3),
             "egohand_rejected": egohand_rejected}
    if not size > 0.3 or rms > MAX_SHAPE_RMS_M:
        return mr.reject("shape_unlike_a_palm", **extra)
    obj = (world - world[0]) * (scale / size)
    ok, rvec, tvec = cv2.solvePnP(obj, uv, k, None, flags=cv2.SOLVEPNP_SQPNP)
    if not ok:
        return mr.reject("pnp_failed", **extra)
    rvec, tvec = cv2.solvePnPRefineLM(obj, uv, k, None, rvec, tvec)
    r, t = cv2.Rodrigues(rvec)[0], tvec[:, 0]
    rms_px = float(np.sqrt(np.mean(np.sum((cv2.projectPoints(obj, rvec, tvec, k, None)[0][:, 0] - uv) ** 2, axis=1))))
    extra["reproj_px"] = round(rms_px, 2)
    if rms_px > max(MAX_REPROJ_PX, MAX_REPROJ_FRAC * float(np.linalg.norm(uv[J["wrist"]] - uv[J["middleMCP"]]))):
        return mr.reject("reprojection_error", **extra)
    if not mr.DEPTH_RANGE_M[0] <= t[2] <= mr.DEPTH_RANGE_M[1]:
        return mr.reject("depth_out_of_range", **extra)
    return {"valid": True, "reason": None, "t": t, "rot": r @ r_shape, "joints": obj @ r.T + t, "source": "mediapipe", **extra}


def _weights(times: np.ndarray, sigma: float) -> np.ndarray:
    w = np.exp(-0.5 * ((times[:, None] - times[None, :]) / sigma) ** 2)
    return w / w.sum(axis=1, keepdims=True)


def smooth(rows: list[dict], time_of) -> tuple[list[dict], Counter]:
    """Smooth one side's placed hands in time and fill its short gaps. rows: {frame_id, t, track, wrist, rot, joints}
    in time order; time_of(frame_id) is the clock of any picture. Returns the rows to keep, in time order (smoothed
    in place, kind "tracked", plus new ones of kind "interpolated"), and what was dropped."""
    segments, dropped = [], Counter()
    last = {}
    for row in rows:
        prev = last.get(row["track"])
        if prev is not None and row["t"] - prev["t"] <= MAX_GAP_S and \
                np.linalg.norm(row["wrist"] - prev["wrist"]) <= JUMP_M + MAX_SPEED_M_S * (row["t"] - prev["t"]):
            segments[prev["_segment"]].append(row)
            row["_segment"] = prev["_segment"]
        else:
            row["_segment"] = len(segments)
            segments.append([row])
        last[row["track"]] = row
    out = []
    for seg in segments:
        if len(seg) < MIN_SEGMENT:
            dropped["under_3_pictures_in_a_row"] += len(seg)
            continue
        t = np.array([r["t"] for r in seg])
        wrist = np.array([r["wrist"] for r in seg])
        raw_range = np.linalg.norm(wrist, axis=1)
        half = MEDIAN_PICTURES // 2
        log_range = np.log([np.median(raw_range[max(i - half, 0):i + half + 1]) for i in range(len(seg))])
        new_range = np.exp(_weights(t, SMOOTH_S["range"]) @ log_range)
        direction = _weights(t, SMOOTH_S["direction"]) @ (wrist / raw_range[:, None])
        direction /= np.linalg.norm(direction, axis=1, keepdims=True)
        q = np.array([le.quat_xyzw(r["rot"]) for r in seg])
        for i in range(1, len(q)):  # one sign along the segment, so the mean below is of neighbours
            if q[i] @ q[i - 1] < 0:
                q[i] = -q[i]
        q = _weights(t, SMOOTH_S["rotation"]) @ q
        q /= np.linalg.norm(q, axis=1, keepdims=True)
        shape = np.array([(r["joints"] - r["wrist"]) @ r["rot"] for r in seg])  # joints in the palm's own frame
        shape = np.einsum("ij,jkl->ikl", _weights(t, SMOOTH_S["shape"]), shape)
        for i, r in enumerate(seg):
            rot = mr._qmat(q[i])
            r.update(wrist=new_range[i] * direction[i], rot=rot, joints=shape[i] @ rot.T + new_range[i] * direction[i],
                     kind="tracked", range_shift_m=round(float(new_range[i] - raw_range[i]), 4), _q=q[i], _shape=shape[i])
        for a, b in zip(seg, seg[1:]):
            out.append(a)
            for frame_id in range(a["frame_id"] + 1, b["frame_id"]):
                at = time_of(frame_id)  # None: no picture with that id (a hole between two video segments)
                if at is None or not a["t"] < at < b["t"]:
                    continue
                s = (at - a["t"]) / (b["t"] - a["t"])
                w = (1 - s) * a["wrist"] + s * b["wrist"]
                rng = math.exp((1 - s) * math.log(np.linalg.norm(a["wrist"])) + s * math.log(np.linalg.norm(b["wrist"])))
                w = w / np.linalg.norm(w) * rng
                rot = mr._qmat(mr.slerp(a["_q"], b["_q"], s))
                out.append({"frame_id": frame_id, "t": at, "track": a["track"], "wrist": w, "rot": rot,
                            "joints": ((1 - s) * a["_shape"] + s * b["_shape"]) @ rot.T + w, "kind": "interpolated",
                            "between": [a["frame_id"], b["frame_id"]]})
            # never off_picture, even next to off-picture hands: a soft target there let the arm solver leave the right
            # arm's branch where most hands are off the picture (2026-11-21, dishes twin 1.1-4 s, overlay p50 24 -> 140 px)
        out.append(seg[-1])
    return sorted(out, key=lambda r: r["frame_id"]), dropped


def _velocity(seen: list[dict], i: int, forward: bool) -> np.ndarray:
    """The wrist's velocity (m/s, cam frame) over the VELOCITY_S of seen hands ending (forward) or starting at seen[i],
    clamped to MAX_SPEED_M_S."""
    j = i
    if forward:
        while j > 0 and seen[i]["t"] - seen[j - 1]["t"] <= VELOCITY_S:
            j -= 1
        a, b = seen[j], seen[i]
    else:
        while j + 1 < len(seen) and seen[j + 1]["t"] - seen[i]["t"] <= VELOCITY_S:
            j += 1
        a, b = seen[i], seen[j]
    if b["t"] - a["t"] <= 1e-6:
        return np.zeros(3)
    v = (b["wrist"] - a["wrist"]) / (b["t"] - a["t"])
    speed = float(np.linalg.norm(v))
    return v * min(1.0, MAX_SPEED_M_S / speed) if speed > 0 else v


def predict(seen: list[dict], frames: list[tuple[int, float]]) -> list[dict]:
    """Hands of kind "predicted" for one side's pictures without one: bridged between seen hands up to BRIDGE_S apart,
    else coasted out of / into a longer absence for up to COAST_S. seen: that side's hands in frame order (wrist, rot,
    joints in the cam frame); frames: every (frameId, t) of the run in order. predicted_s: time to the nearest seen hand."""
    if not seen:
        return []
    # Only hands on the picture anchor a prediction: an off-picture one (off_picture) is a guess itself, and bridging
    # to it swung the dishes twin's left hand ~44 cm across the body at 7.4-7.7 s toward a hand re-entering at the
    # picture's bottom edge. Its pictures keep their own hand (never predicted over).
    have = {h["frame_id"] for h in seen}
    seen = [h for h in seen if not h.get("off_picture")]
    if not seen:
        return []
    out, k = [], 0
    by_id = {h["frame_id"]: n for n, h in enumerate(seen)}
    shape = lambda h: (h["joints"] - h["wrist"]) @ h["rot"]  # noqa: E731  joints in the palm's own frame
    for fid, t in frames:
        if fid in by_id:
            k = by_id[fid] + 1
            continue
        if fid in have:  # an off-picture hand of the side is there
            continue
        a = seen[k - 1] if k > 0 else None
        b = seen[k] if k < len(seen) else None
        if a is not None and b is not None and b["t"] - a["t"] <= BRIDGE_S:
            d = b["t"] - a["t"]
            s = (t - a["t"]) / d
            h00, h10, h01, h11 = 2 * s ** 3 - 3 * s ** 2 + 1, s ** 3 - 2 * s ** 2 + s, -2 * s ** 3 + 3 * s ** 2, s ** 3 - s ** 2
            cap = float(np.linalg.norm(b["wrist"] - a["wrist"])) + BRIDGE_TANGENT_SLACK_M
            tangent = lambda v: v * min(1.0, cap / max(float(np.linalg.norm(v)), 1e-9))  # noqa: E731
            wrist = (h00 * a["wrist"] + h10 * tangent(d * _velocity(seen, k - 1, True)) + h01 * b["wrist"]
                     + h11 * tangent(d * _velocity(seen, k, False)))
            qa, qb = le.quat_xyzw(a["rot"]), le.quat_xyzw(b["rot"])
            rot = mr._qmat(mr.slerp(qa, qb, s))
            joints = ((1 - s) * shape(a) + s * shape(b)) @ rot.T + wrist
            out.append({"frame_id": fid, "t": t, "track": a.get("track"), "wrist": wrist, "rot": rot, "joints": joints,
                        "kind": "predicted", "how": "bridge", "between": [a["frame_id"], b["frame_id"]],
                        "predicted_s": round(min(t - a["t"], b["t"] - t), 3)})
            continue
        ref, i, forward = (a, k - 1, True) if a is not None and t - a["t"] <= COAST_S else             (b, k, False) if b is not None and b["t"] - t <= COAST_S else (None, None, None)
        if ref is None:
            continue
        tau = abs(t - ref["t"])
        drift = _velocity(seen, i, forward) * COAST_TAU_S * (1 - np.exp(-tau / COAST_TAU_S)) * (1 if forward else -1)
        wrist = ref["wrist"] + drift
        out.append({"frame_id": fid, "t": t, "track": ref.get("track"), "wrist": wrist, "rot": ref["rot"],
                    "joints": ref["joints"] + drift, "kind": "predicted", "how": "coast_out" if forward else "coast_in",
                    "between": [ref["frame_id"], None] if forward else [None, ref["frame_id"]], "predicted_s": round(tau, 3)})
    return out


def assemble(records: list[dict], raw: list, sides: dict, k: np.ndarray, scale: float = 1.0) -> tuple[dict, dict]:
    """Every picture's hands, placed, smoothed and gap-filled: ({(frameId, side): hand}, counts). records: the
    detection records, clocked ("t") and undistorted; raw: their joints before undistortion, [[(uv, conf)]] as
    worker_twin keeps them; sides: mentra_retarget.track_sides(records). A hand: wrist, rot, joints (cam frame),
    kind "tracked" or "interpolated", and for a tracked one its track, score, reproj_px, relabelled, range_shift_m
    (how far the smoothing moved the wrist along its ray) and raw 2D joints."""
    time_of = dict((r["frameId"], r["t"]) for r in records).get
    rows, counts = {"left": [], "right": []}, Counter()
    # A track's side is the one most of its hands were given. track_sides splits two same-side hands of one picture by
    # image order, so single hands of a track can carry the other side: those are dropped, not fitted as the wrong hand.
    votes: dict = {}
    for ns in sides.values():
        votes.setdefault(ns["track"], Counter())[ns["side"]] += 1
    for i, record in enumerate(records):
        named = [sides.get((i, j)) for j in range(len(record["hands"]))]
        twice = Counter(n["side"] for n in named if n)
        for j, (hand, ns) in enumerate(zip(record["hands"], named)):
            counts["detected"] += 1
            if ns is None or twice[ns["side"]] > 1:
                counts["no_side" if ns is None else "duplicate_side"] += 1
                continue
            if votes[ns["track"]].most_common(1)[0][0] != ns["side"]:
                counts["side_conflict"] += 1
                continue
            fit = place(hand, k, ns["side"] == "left", scale)
            if fit.get("egohand_rejected"):
                counts[fit["egohand_rejected"]] += 1  # then placed (or rejected) as MediaPipe's hand
            if not fit["valid"]:
                counts[fit["reason"]] += 1
                continue
            counts["relabelled"] += fit["relabelled"]
            off, palm_out = off_picture(raw[i][j][0], (record["frameWidth"], record["frameHeight"]))
            rows[ns["side"]].append({"frame_id": record["frameId"], "t": record["t"], "track": ns["track"], "wrist": fit["t"],
                                     "rot": fit["rot"], "joints": fit["joints"], "reproj_px": fit["reproj_px"],
                                     "score": round(fit["score"] * (OFF_PICTURE_SCORE if off else 1.0), 4), "score_model": fit["score"],
                                     "off_picture": off, "palm_out": palm_out,
                                     "relabelled": fit["relabelled"], "shape_scale": fit["shape_scale"], "raw": raw[i][j],
                                     "model": fit["source"], "_hand": hand, "_mirror": ns["side"] == "left"})
            counts[f"placed_by_{fit['source']}"] += 1
    # One depth per side: where EgoHand placed this side's hands, the ones it skipped (placed by the 2D tracker's shape at an
    # average palm) are rescaled about the camera to EgoHand's median hand size for that side, so smoothing never blends
    # two hand sizes in one track. ponytail: one size per side, not per track.
    rescale = {}
    for side, rs in rows.items():
        eg = [r["shape_scale"] for r in rs if r["model"] == "egohand"]
        if 0 < len(eg) < RESCALE_MIN_EGOHAND:  # too few EgoHand hands for one size: that side all MediaPipe, one hand size
            keep = []
            for r in rs:
                if r["model"] == "egohand":
                    counts["placed_by_egohand"] -= 1
                    fit = place({**r["_hand"], "cam": None}, k, r["_mirror"], scale)
                    if not fit["valid"]:
                        counts[fit["reason"]] += 1
                        continue
                    counts["placed_by_mediapipe"] += 1
                    counts["egohand_side_under_min"] += 1
                    r.update(wrist=fit["t"], rot=fit["rot"], joints=fit["joints"], reproj_px=fit["reproj_px"], score_model=fit["score"],
                             score=round(fit["score"] * (OFF_PICTURE_SCORE if r["off_picture"] else 1.0), 4),
                             relabelled=fit["relabelled"], shape_scale=fit["shape_scale"], model="mediapipe")
                    counts["relabelled"] += fit["relabelled"]
                keep.append(r)
            rows[side] = keep
            continue
        if not eg:
            continue
        f = round(float(np.median(eg)) / scale, 3)
        rescale[side] = {"factor": f, "egohand_hands": len(eg)}
        for r in rs:
            if r["model"] == "mediapipe":
                r.update(wrist=r["wrist"] * f, joints=r["joints"] * f, model="mediapipe_rescaled", rescaled_by=f)
                counts["rescaled_to_egohand_size"] += 1
    hands = {}
    for side in rows:
        kept, dropped = smooth(rows[side], time_of)
        counts.update(dropped)
        for row in kept:  # two tracks of one side on one picture: a tracked hand beats an interpolated one, then the higher score
            key, old = (row["frame_id"], side), hands.get((row["frame_id"], side))
            rank = lambda h: (h["kind"] == "tracked", h.get("score") or 0)  # noqa: E731
            if old is not None:
                counts["same_side_twice"] += 1
                counts[min(old, row, key=rank)["kind"]] -= 1
                if rank(old) >= rank(row):
                    counts[row["kind"]] += 1
                    continue
            counts[row["kind"]] += 1
            hands[key] = {name: value for name, value in row.items() if not name.startswith("_")}
    for key in reappear_drops(hands):
        gone = hands.pop(key)
        counts[gone["kind"]] -= 1
        counts[gone.pop("_why")] += 1
    frames = sorted((r["frameId"], r["t"]) for r in records)
    for side in ("left", "right"):  # then the pictures where a side's hand is hidden or out of view
        seen = sorted((h for (fid, sd), h in hands.items() if sd == side), key=lambda h: h["frame_id"])
        for h in predict(seen, frames):
            hands[(h["frame_id"], side)] = h
            counts["predicted"] += 1
    off = {side: sum(1 for (_, sd), h in hands.items() if sd == side and h["kind"] == "tracked" and h.get("off_picture")) for side in ("left", "right")}
    # rescale: {side: {factor, egohand_hands}}; off_picture: tracked hands per side marked off_picture. Neither is a count.
    return hands, {**counts, "rescale": rescale, "off_picture": off}


def reappear_drops(hands: dict) -> list:
    """Keys of hands ({(frameId, side): hand} of kind tracked / interpolated) to drop at reappearances (REAPPEAR_*,
    SWAP_*): side swaps and fast off-picture entries. Marks the counts on the hands' dict as "_why" for assemble."""
    seen = {side: sorted((h for (_, sd), h in hands.items() if sd == side), key=lambda h: h["t"]) for side in ("left", "right")}
    # The left pass runs before the right one's drops are known, so passes repeat with the last pass's right drops
    # until the drops settle (a right hand dropped as a swap no longer makes the real left hand look swapped).
    prev: set = set()
    for _ in range(4):
        drop = _reappear_pass(hands, seen, prev)
        keys = {(f, sd) for f, sd, _ in drop}
        if keys == prev:
            break
        prev = keys
    out = []
    for fid, side, why in drop:
        hands[(fid, side)]["_why"] = why
        out.append((fid, side))
    return out


def _reappear_pass(hands: dict, seen: dict, prev: set) -> list:
    """One pass of reappear_drops: [(frameId, side, why)]. prev: the last pass's drops, used for the right side's hands
    while the left side is checked."""
    drop, gone = [], set()
    for side, other in (("left", "right"), ("right", "left")):
        rows = seen[side]
        skip = gone if other == "left" else prev  # the other side's dropped hands: this pass's, or the last pass's
        kept_o = [h for h in seen[other] if (h["frame_id"], other) not in skip]
        o_t = [h["t"] for h in kept_o]
        last = rows[0] if rows else None  # the side's last hand not dropped
        for i in range(1, len(rows)):
            a, b = rows[i - 1], rows[i]
            if (a["frame_id"], side) not in gone:
                last = a
            if b["t"] - a["t"] < REAPPEAR_GAP_S or b["kind"] != "tracked":
                continue
            seg = [b]
            for h in rows[i + 1:]:
                if h["t"] - seg[-1]["t"] >= REAPPEAR_GAP_S:
                    break
                seg.append(h)
            own, gap = float(np.linalg.norm(b["wrist"] - last["wrist"])), b["t"] - last["t"]
            k = int(np.searchsorted(o_t, b["t"])) - 1
            same = hands.get((b["frame_id"], other))
            two = (same is not None and same["kind"] == "tracked" and (b["frame_id"], other) not in skip
                   and float(np.linalg.norm(same["wrist"] - b["wrist"])) > SWAP_APART_M)
            if k >= 0 and b["t"] - o_t[k] <= SWAP_LOOK_S and not two:
                to_other = float(np.linalg.norm(b["wrist"] - kept_o[k]["wrist"]))
                if to_other <= SWAP_M and own >= SWAP_RATIO * to_other:
                    out_ = [(h["frame_id"], side, "side_swap_dropped") for h in seg if h["t"] - b["t"] <= SWAP_MAX_S]
                    drop += out_
                    gone.update((f, sd) for f, sd, _ in out_)
                    continue
            if b.get("off_picture") and own > JUMP_M + REAPPEAR_M_S * gap:
                for h in seg:
                    if h["kind"] == "tracked" and not h.get("off_picture"):
                        break
                    drop.append((h["frame_id"], side, "reappear_off_picture_dropped"))
                    gone.add((h["frame_id"], side))
    return drop


def sided(path: Path) -> tuple[dict, list[dict], dict]:
    """(header, records, {(frameId, hand index): side}) of a detections file, with the sides worker_twin's tracked path
    gives them: mentra_retarget.track_sides on picture time, then a picture's second hand on one side and a hand given the
    other side than most of its track dropped (assemble's rules)."""
    head, records = load(path)
    for r in records:
        r["t"] = r["picture"][1] + 1e4 * r["picture"][0]  # segments far apart: no track crosses one
    records.sort(key=lambda r: r["frameId"])
    w, h = records[0]["frameWidth"], records[0]["frameHeight"]
    sides, _ = mr.track_sides(records, w, h, 0.4)
    votes: dict = {}
    for ns in sides.values():
        votes.setdefault(ns["track"], Counter())[ns["side"]] += 1
    out = {}
    for i, record in enumerate(records):
        named = [sides.get((i, j)) for j in range(len(record["hands"]))]
        twice = Counter(n["side"] for n in named if n)
        for j, ns in enumerate(named):
            if ns and twice[ns["side"]] == 1 and votes[ns["track"]].most_common(1)[0][0] == ns["side"]:
                out[(record["frameId"], j)] = ns["side"]
    return head, records, out


def boxes(detections: Path, out: Path) -> dict:
    """EgoHand's saved boxes: <out>/<stem>/<stem>_<side>_bbox.json per video file, keyed by the picture's index in it,
    [centre x, centre y, side] in raw picture pixels, BOX_PAD x the landmarks' extent. Returns {stem: pictures boxed}."""
    head, records, sides = sided(detections)
    stems = {i: Path(seg["file"]).stem for i, seg in enumerate(head["video"])}
    first = {i: seg["frame_id"] for i, seg in enumerate(head["video"])}
    found: dict = {}
    for record in records:
        seg = record["picture"][0]
        for j, hand in enumerate(record["hands"]):
            side = sides.get((record["frameId"], j))
            if side is None:
                continue
            uv = np.array([[p["x"], p["y"]] for p in hand["joints"]])
            lo, hi = uv.min(axis=0), uv.max(axis=0)
            found.setdefault((seg, side), {})[f"{record['frameId'] - first[seg]:06d}"] = [
                round(float(lo[0] + hi[0]) / 2, 2), round(float(lo[1] + hi[1]) / 2, 2), round(float(BOX_PAD * (hi - lo).max()), 2)]
    for (seg, side), b in found.items():
        (out / stems[seg]).mkdir(parents=True, exist_ok=True)
        (out / stems[seg] / f"{stems[seg]}_{side}_bbox.json").write_text(json.dumps(b))
    # The lens worker_twin uses, for EgoHand's perspective crops (its 14-term model: k1 k2 p1 p2, the rest 0). It was solved
    # at 1280 x 720; another picture size would need it scaled, so it is refused.
    if (records[0]["frameWidth"], records[0]["frameHeight"]) != (1280, 720):
        raise SystemExit(f"pictures are {records[0]['frameWidth']}x{records[0]['frameHeight']}: the lens is for 1280x720")
    (out / "cam.json").write_text(json.dumps({"model": "RATIONAL_POLYNOMIAL", "image_width": int(records[0]["frameWidth"]),
                                              "image_height": int(records[0]["frameHeight"]), "camera_matrix": {"matrix_3x3": mr.lens_k().tolist()},
                                              "distortion_coefficients": list(mr.LENS["dist"]) + [0.0] * 10}))
    return {"boxes": {f"{stems[seg]}_{side}": len(b) for (seg, side), b in found.items()}, "lens": mr.LENS["source"]}


def merge(detections: Path, results: Path, out: Path, note: dict) -> dict:
    """Add EgoHand's hands (results/<stem>/<side>_results.npz) to the detections as each hand's "cam" (21 x 3, camera frame,
    metres), "cam_side" and "cam_scale" (its hand size estimate), written to `out`. A picture's hand gets the result of the
    side it is given (sided)."""
    head, _, sides = sided(detections)
    lines = [json.loads(line) for line in detections.read_text(encoding="utf-8").splitlines() if line.strip()]
    rows = {row["frameId"]: row for row in lines[1:]}
    by_side = {(fid, side): j for (fid, j), side in sides.items()}
    merged = Counter()
    for seg in head["video"]:
        stem = Path(seg["file"]).stem
        for side in ("left", "right"):
            path = results / stem / f"{side}_results.npz"
            if not path.is_file():
                continue
            z = np.load(path)
            if "cam_t" not in z.files:  # EgoHand wrote this side with no hand in it
                continue
            cam = z["cam_t"][:, None, :].astype(float) + z["joints"].astype(float)
            for name, joints, scale in zip(z["frame_names"], cam, z["global_scale"]):
                fid = seg["frame_id"] + int(name)
                j = by_side.get((fid, side))
                if j is None or fid not in rows:
                    merged["no_hand_for_result"] += 1
                    continue
                hand = rows[fid]["hands"][j]
                hand.update(cam=np.round(joints[EGOHAND_21], 5).tolist(), cam_side=side, cam_scale=round(float(scale), 4))
                merged[side] += 1
    lines[0]["egohand"] = {**note, "hands": dict(merged)}
    out.write_text("".join(json.dumps(line, separators=(",", ":")) + "\n" for line in lines), encoding="utf-8")
    return dict(merged)


def main(argv=None):
    if argv is None and len(sys.argv) > 1 and sys.argv[1] in ("boxes", "merge"):
        cmd, rest = sys.argv[1], sys.argv[2:]
        if cmd == "boxes":
            print(json.dumps(boxes(Path(rest[0]), Path(rest[1]))))
        else:
            print(json.dumps(merge(Path(rest[0]), Path(rest[1]), Path(rest[2]), json.loads(rest[3]) if len(rest) > 3 else {})))
        return
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("run", type=Path, help="unpacked Mentra run folder")
    p.add_argument("model", type=Path, help="MediaPipe hand_landmarker.task (Apache-2.0)")
    p.add_argument("out", type=Path, help="detections file to write (.jsonl)")
    a = p.parse_args(argv)
    import worker_twin as wt  # here, not at the top: worker_twin imports this module

    segments = wt.load_video(a.run, mr.mi._frames(a.run))
    if not segments:
        raise SystemExit(f"{a.run}: no saved video to track hands in")
    head = detect(segments, a.model, a.out)
    print(json.dumps({"pictures": head["pictures"], "hands": head["hands"], "detector": head["detector"]["package"]}))


if __name__ == "__main__":
    main()
