"""Mentra Live first-person hands -> claw (2-finger parallel gripper) targets for a humanoid whose
head camera stands in for the glasses camera.

    python local/mentra_retarget.py <mentra run dir or zip> [--mentra-poses mentra_poses.json] [--out dir]

Writes <out>/claw_actions.json (metadata, frames, summary) and <out>/claw_actions.jsonl (one row per
hand per hand_arm_poses record), plus overlay_<frameId>.png sanity images. Needs numpy and OpenCV.
Self-check: local/test_mentra_retarget.py. Notes: local/MENTRA_CLAW.md.

Frames (all metres, right-handed):
- cam: OpenCV camera optical frame of the glasses image as stored: +X right, +Y down, +Z forward.
- ros: REP-103 body frame at the same origin (a humanoid "head_link" whose origin is the camera's
  optical centre): +X forward, +Y left, +Z up. p_ros = CAM_TO_ROS @ p_cam. Only the axes change; the
  camera's mounting offset on a given robot head is the robot's own extrinsic and is not applied.
- world: the ARKit world of mentra_poses.json (local/mentra_align.py): +Y up (gravity), metres,
  origin where that iPhone session began. Only filled when a pose for a nearby JPEG exists.
- palm (internal): y distal (wrist -> middle knuckle), z palmar (out of the palm), x = y cross z,
  which points toward the thumb on a right hand and away from it on a left one (a left hand uses the
  right canonical palm mirrored in x). Flexion is a positive turn about x on both hands.
- gripper (the target pose): origin midway between thumb tip and index tip; +Y closing axis (thumb
  tip -> index tip); +Z approach (the palm's distal direction, made orthogonal to Y); +X = Y x Z.
  quat_* is that gripper frame's orientation in cam / ros / world, [x, y, z, w].

Sides: Apple Vision's chirality label is not used (on the sample runs it named the wrong hand on about
a third of single-hand records). A hand's side is where its forearm enters the image, voted over a
track that links the hand from record to record; smoothing never crosses tracks.

Method: PnP of the six near-rigid palm joints (wrist, thumbCMC, four MCPs) against a canonical adult
palm gives the palm pose and, through the canonical bone lengths, the metric depth. A near-flat palm
has a second pose that projects almost alike; when one rotated > 30 deg fits within 1 px RMS, the
sample is rejected. The thumb and index chains are lifted joint by joint: each joint lies on its image
ray at its bone length from the joint before, which gives two roots per joint (or, when the ray
misses, the ray's closest point and a stretched bone). Every root combination gets a cost in degrees:
past the joint limits, plus grasp priors (extension past straight, index bones out of the palm's
flexion plane, index DIP off 2/3 of PIP). When the best costs too much, or another within 10 of it
puts the tip more than 1 cm away, the sample is rejected rather than guessed. Depth error follows hand size (adult spread ~10-15%) and
focal length (depth is proportional to fx, which is not known for Mentra Live: see --hfov).
"""
from __future__ import annotations

import argparse
import bisect
import json
import math
import sys
import tempfile
import zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import capture_import as ci  # noqa: E402  _jsonl
import lerobot_export as le  # noqa: E402  HAND_JOINTS, quat_xyzw, qmul
import mentra_import as mi  # noqa: E402

J = {name: i for i, name in enumerate(le.HAND_JOINTS)}

# Canonical adult right hand in the palm frame, metres. Approximate sex-pooled means: hand length
# ~18.5 cm and hand breadth ~8.5 cm (ANSUR II 2012 anthropometric survey, Gordon et al., US Army
# NSRDEC TR-15/007); phalanx and metacarpal lengths from the segment proportions in Buryanov &
# Kotiuk 2010, "Proportions of hand segments", Int. J. Morphol. 28(3). Joint centres, not skin.
# ponytail: one fixed hand; --hand-scale is the per-person calibration knob (measure wrist ->
# middle-knuckle and divide by 0.097).
PALM = ["wrist", "thumbCMC", "indexMCP", "middleMCP", "ringMCP", "littleMCP"]
CANON_PALM = np.array([[0.0, 0.0, 0.0], [0.022, 0.030, 0.012], [0.024, 0.093, 0.0],
                       [0.003, 0.097, 0.0], [-0.016, 0.091, 0.003], [-0.032, 0.080, 0.008]])
CHAINS = {"thumb": (["thumbCMC", "thumbMP", "thumbIP", "thumbTip"], [0.046, 0.031, 0.025]),
          "index": (["indexMCP", "indexPIP", "indexDIP", "indexTip"], [0.040, 0.023, 0.020])}

# Joint limits: signed bend in degrees, flexion positive, per joint of each chain. Index MCP, PIP, DIP
# and thumb MP, IP: normal active ranges of clinical goniometry (AAOS 1965, as compared by Hume et al.
# 1990, "Functional range of motion of the joints of the hand", J Hand Surg 15A:240), widened ~10 deg
# for passive motion. The thumb's first entry is our own +-60 deg cone around THUMB_REST for the
# metacarpal, whose saddle joint has no single flexion axis.
LIMITS = {"index": [(-30, 100), (-10, 115), (-15, 90)], "thumb": [(-60, 60), (-15, 70), (-25, 90)]}
FINGER_MAX_COST_DEG = 45  # best chain costs more than this (limits broken + index out of plane): implausible
# An index bone may leave the fitted palm's flexion plane by this much for free: MCP abduction (~20 deg)
# plus the palm-rotation error of a ~10 px palm fit. Beyond it, each degree costs one.
PLANE_FREE_DEG = 15
COUPLING_COST = 0.5  # per degree of index DIP flexion off 2/3 of PIP flexion
HYPER_COST = 1.0  # cost per degree of hinge hyperextension (functional ranges are flexion: Hume et al. 1990)
FINGER_TIE_DEG = 10  # chains within this much of the best are equally plausible: if their tips differ, ambiguous
GRASP_OFFSET_M = 0.04  # the thumb flexes toward a point this far palmar of the palm centre (our choice)
THUMB_FLEX = np.array([-1.0, 0.0, 1.0]) / math.sqrt(2)  # thumb MP/IP flexion direction: ulnar + palmar (our choice)
THUMB_REST = np.array([0.5, 0.7, 0.5]) / np.linalg.norm([0.5, 0.7, 0.5])  # metacarpal: radial, distal, palmar
TIP_GAP_M = 0.01  # two plausible chains with tips farther apart than this: depth ambiguous, rejected
STRETCH_MAX = 1.35  # largest bone stretch (ray misses its bone-length sphere) put down to joint noise
CAM_TO_ROS = np.array([[0.0, 0.0, 1.0], [-1.0, 0.0, 0.0], [0.0, -1.0, 0.0]])
DEFAULT_HFOV_DEG = 90.0  # mentra_align.py has no single default (it searches 60-105 deg); see MENTRA_CLAW.md
MIN_HAND_CONF = 0.3
MIN_JOINT_CONF = 0.2
MAX_REPROJ_PX = 4.0  # palm RMS reprojection floor ...
MAX_REPROJ_FRAC = 0.12  # ... or this fraction of the wrist -> middle-knuckle length in pixels, if larger
PNP_TIE_PX, PNP_ALT_DEG = 1.0, 30.0  # a palm pose rotated > PNP_ALT_DEG away within PNP_TIE_PX RMS: ambiguous
DEPTH_RANGE_M = (0.15, 1.2)
# Camera to wrist: shoulder to wrist ~0.55-0.6 m (ANSUR II) plus eye to shoulder joint ~0.35 m. A wrist
# farther away is someone else's hand (a screen, a passer-by) or a fit with the wrong scale.
ARM_REACH_M = 1.0
TRACK_GATE_PX = 250  # a hand joins the nearest live track whose last centroid is this close (p99 motion 260 px)
WORLD_MAX_FRAMES = 15  # a world pose is used only from a JPEG within this many stream frames (~0.5 s)
STREAM_FPS = 29.4  # glasses camera stream rate: frameId counts its frames (JPEGs: frameId deltas ~31 per second)
HEAD_MAX_SPAN_FRAMES = 120  # interpolate a head pose only between posed JPEGs this close (~4 s); farther: no pose
# Solved lens of Mentra_Live_D995 (pycolmap OPENCV, 142/142 frames of run 163110, 0.96 px; repeat run fx within
# 0.09%; augur-robotics-out/mentra-quality/sfm/report.md). COLMAP's cx/cy (pixel centres at +0.5) minus 0.5.
# ponytail: one device's lens; re-solve it (sfm_lens.py) for another pair of glasses.
LENS = {"fx": 703.894, "fy": 704.016, "cx": 640.971, "cy": 358.057,
        "dist": [-0.002780, -0.085614, -0.000176, -0.000001], "source": "SfM lens of Mentra_Live_D995 (run 163110)"}
QUALITY =("valid", "reason", "confidence", "reproj_px", "palm_px", "pose_margin_px", "stretch")


def fov_k(width: int, height: int, hfov_deg: float) -> np.ndarray:
    f = (width / 2) / math.tan(math.radians(hfov_deg) / 2)
    return np.array([[f, 0, (width - 1) / 2], [0, f, (height - 1) / 2], [0, 0, 1]])


def joints(hand: dict) -> tuple[np.ndarray, np.ndarray]:
    """(21 x 2 pixels, 21 confidences) in HAND_JOINTS order; NaN / 0 for a missing joint."""
    uv, conf = np.full((21, 2), np.nan), np.zeros(21)
    for j in hand.get("joints") or []:
        if j.get("name") in J:
            uv[J[j["name"]]], conf[J[j["name"]]] = [j["x"], j["y"]], j.get("confidence", 0)
    return uv, conf


def canon(mirror: bool, scale: float = 1.0) -> np.ndarray:
    return CANON_PALM * [-1 if mirror else 1, 1, 1] * scale


def rot_deg(a: np.ndarray, b: np.ndarray) -> float:
    return math.degrees(math.acos(np.clip((np.trace(a.T @ b) - 1) / 2, -1.0, 1.0)))


def fit_palm(uv6: np.ndarray, k: np.ndarray, mirror: bool, scale: float = 1.0) -> list:
    """[(rms px, R, t)] of the canonical palm seen at uv6, best first: LM refined from SQPnP and from
    both planar (IPPE) solutions, since a near-flat palm has two poses that project almost alike."""
    obj, uv = canon(mirror, scale), uv6.astype(np.float64)
    ok, rvec, tvec = cv2.solvePnP(obj, uv, k, None, flags=cv2.SOLVEPNP_SQPNP)
    seeds = [(rvec, tvec)] if ok else []
    seeds += list(zip(*cv2.solvePnPGeneric(obj * [1, 1, 0], uv, k, None, flags=cv2.SOLVEPNP_IPPE)[1:3]))
    fits = []
    for rvec, tvec in seeds:
        rvec, tvec = cv2.solvePnPRefineLM(obj, uv, k, None, rvec.copy(), tvec.copy())
        if tvec[2, 0] > 0:
            rms = np.sqrt(np.mean(np.sum((cv2.projectPoints(obj, rvec, tvec, k, None)[0][:, 0] - uv) ** 2, axis=1)))
            fits.append((float(rms), cv2.Rodrigues(rvec)[0], tvec[:, 0]))
    return sorted(fits, key=lambda f: f[0])


def chain_options(uvs, k, base, lengths) -> list:
    """Every placement of a joint chain as [(points, largest bone stretch)]: each joint on its image ray
    at bone length from the joint before (two roots), or, when the ray misses that sphere, at the
    ray's point closest to the parent, which stretches the bone."""
    options = [([base], 1.0)]
    for uv, length in zip(uvs, lengths):
        d = np.linalg.solve(k, [uv[0], uv[1], 1.0])
        d /= np.linalg.norm(d)
        grown = []
        for points, stretch in options:
            parent = points[-1]
            b = d @ parent
            disc = b * b - parent @ parent + length * length
            if disc > 0:
                grown += [(points + [s * d], stretch) for s in (b - math.sqrt(disc), b + math.sqrt(disc)) if s > 0]
            elif b > 0:
                grown.append((points + [b * d], max(stretch, float(np.linalg.norm(b * d - parent)) / length)))
        options = grown
    return [(points[1:], stretch) for points, stretch in options]


def bend(u, v, axis, planar: bool) -> float:
    """Signed angle (deg) from unit bone direction u to v, flexion (a turn about +axis) positive. The
    index is measured in the palm's flexion plane (planar); the thumb, whose flexion plane turns with
    opposition, by its full angle, signed by which way it turns about axis."""
    if planar:
        u, v = u - (u @ axis) * axis, v - (v @ axis) * axis
    c = np.cross(u, v)
    angle = math.degrees(math.atan2(np.linalg.norm(c), u @ v))
    return angle if c @ axis >= 0 else -angle


def violation(base, points, first, limits, axis, planar: bool) -> float:
    """Cost in degrees: how far a chain breaks its joint limits, plus (planar) how far its bones leave
    the flexion plane. Real index abduction costs a little; a mirrored root usually costs far more."""
    pts = [base] + list(points)
    dirs = [first] + [(b - a) / np.linalg.norm(b - a) for a, b in zip(pts, pts[1:])]
    thetas = [bend(dirs[i], dirs[i + 1], axis, planar) for i in range(len(limits))]
    total = sum(max(0.0, lo - theta, theta - hi) for (lo, hi), theta in zip(limits, thetas))
    # Every joint costs HYPER_COST per degree of extension past straight (for the thumb metacarpal: per
    # degree it leans dorsal of THUMB_REST). In range, but rare while grasping, and it is the mirror
    # answer to a flexed joint, which one view cannot otherwise tell apart. ponytail: a grasp prior; it
    # biases a thumb held flat in the palm plane, the case a second view or depth would settle.
    total += HYPER_COST * sum(max(0.0, -theta) for theta in thetas)
    if planar:
        # Index DIP flexion follows PIP flexion at about 2/3 through the shared tendons (Rijpkema &
        # Girard 1991, "Computer animation of knowledge-based human grasping", SIGGRAPH); half a cost
        # point per degree off that ratio, so the bend spreads over the joints as a real finger's does.
        total += COUPLING_COST * abs(thetas[2] - 2 / 3 * thetas[1])
        total += sum(max(0.0, math.degrees(math.asin(min(1.0, abs(d @ axis)))) - PLANE_FREE_DEG) for d in dirs[1:])
    return total


def reject(reason, **extra):
    return {"valid": False, "reason": reason, **extra}


def lift(hand: dict, k: np.ndarray, scale: float = 1.0, mirror: bool = False) -> dict:
    """One Apple Vision hand -> palm pose and metric thumb/index joints in the cam frame, or a rejection."""
    uv, conf = joints(hand)
    palm = [J[n] for n in PALM]
    pinch = [J[n] for c in CHAINS.values() for n in c[0]]
    confidence = round(float(hand.get("confidence", 0)) * float(np.mean(conf[sorted(set(palm + pinch))])), 4)
    if hand.get("confidence", 0) < MIN_HAND_CONF:
        return reject("low_hand_confidence", confidence=confidence)
    if np.isnan(uv[palm]).any() or conf[palm].min() < MIN_JOINT_CONF:
        return reject("palm_joints_low_confidence", confidence=confidence)
    if np.isnan(uv[pinch]).any() or conf[pinch].min() < MIN_JOINT_CONF:
        return reject("pinch_joints_low_confidence", confidence=confidence)
    fits = fit_palm(uv[palm], k, mirror, scale)
    if not fits:
        return reject("pnp_failed", confidence=confidence)
    rms, r, t = fits[0]
    alt = next((f[0] for f in fits[1:] if rot_deg(f[1], r) > PNP_ALT_DEG), None)
    palm_px = float(np.linalg.norm(uv[J["wrist"]] - uv[J["middleMCP"]]))
    extra = {"confidence": confidence, "reproj_px": round(rms, 2), "palm_px": round(palm_px, 1),
             "pose_margin_px": None if alt is None else round(alt - rms, 2)}
    if rms > max(MAX_REPROJ_PX, MAX_REPROJ_FRAC * palm_px):
        return reject("reprojection_error", **extra)
    if alt is not None and alt - rms < PNP_TIE_PX:
        return reject("palm_pose_ambiguous", **extra)
    if not DEPTH_RANGE_M[0] <= t[2] <= DEPTH_RANGE_M[1]:
        return reject("depth_out_of_range", **extra)
    if np.linalg.norm(t) > ARM_REACH_M:
        return reject("beyond_arm_reach", **extra)
    p3 = {n: r @ c + t for n, c in zip(PALM, canon(mirror, scale))}
    stretch, sign = 1.0, np.array([-1.0 if mirror else 1.0, 1.0, 1.0])
    for name, first in (("index", r @ (CANON_PALM[2] * sign / np.linalg.norm(CANON_PALM[2]))),
                        ("thumb", r @ (THUMB_REST * sign))):
        # Flexion axis, on either hand: the index flexes in the palm's y-z plane (about palm x); the
        # thumb flexes across the palm, toward THUMB_FLEX (ulnar and palmar), about first x THUMB_FLEX.
        axis = r[:, 0] if name == "index" else np.cross(first, r @ (THUMB_FLEX * sign))
        axis /= np.linalg.norm(axis)
        names, lengths = CHAINS[name]
        scored = sorted(((violation(p3[names[0]], points, first, LIMITS[name], axis, name == "index"), points, s)
                         for points, s in chain_options([uv[J[n]] for n in names[1:]], k, p3[names[0]],
                                                        [x * scale for x in lengths])), key=lambda o: o[0])
        if not scored or scored[0][0] > FINGER_MAX_COST_DEG:
            return reject(f"{name}_implausible", **extra)
        tips = np.array([o[1][-1] for o in scored if o[0] <= scored[0][0] + FINGER_TIE_DEG])
        if np.linalg.norm(tips - tips[0], axis=1).max() > TIP_GAP_M:
            return reject(f"{name}_depth_ambiguous", **extra)
        p3.update(zip(names[1:], scored[0][1]))
        stretch = max(stretch, scored[0][2])
    extra["stretch"] = round(stretch, 3)
    if stretch > STRETCH_MAX:
        return reject("bone_stretch", **extra)
    return {"valid": True, "reason": None, "rot": r, "t": t, "joints": p3, "mirror": mirror, **extra}


def gripper(p3: dict, palm_rot: np.ndarray) -> tuple[np.ndarray, np.ndarray, float]:
    """(position, 3x3 gripper axes in the same frame, aperture m) from thumb and index tips."""
    thumb, index = p3["thumbTip"], p3["indexTip"]
    aperture = float(np.linalg.norm(index - thumb))
    # Tips (almost) touching give no direction: fall back to "palmar -> dorsal", where a pinching
    # thumb pad sits relative to the index pad.
    y = (index - thumb) / aperture if aperture > 0.01 else -palm_rot[:, 2]
    z = palm_rot[:, 1] - (palm_rot[:, 1] @ y) * y
    z /= np.linalg.norm(z)
    return (thumb + index) / 2, np.column_stack([np.cross(y, z), y, z]), aperture


def slerp(a: np.ndarray, b: np.ndarray, s: float) -> np.ndarray:
    if a @ b < 0:
        b = -b
    d = min(float(a @ b), 1.0)
    if d > 0.9995:
        q = a + s * (b - a)
    else:
        th = math.acos(d)
        q = (math.sin((1 - s) * th) * a + math.sin(s * th) * b) / math.sin(th)
    return q / np.linalg.norm(q)


Q_CAM_TO_ROS = le.quat_xyzw(CAM_TO_ROS)


def centroid(uv: np.ndarray):
    ok = ~np.isnan(uv[:, 0])
    return uv[ok].mean(axis=0) if ok.any() else None


def arm_side(uv: np.ndarray, width: int, height: int) -> str | None:
    """Which arm a hand is on, from where its forearm enters an egocentric image: the line from the
    middle knuckle through the wrist, extended to the bottom edge, lands right or left of centre.
    None without a wrist and middle knuckle, or when the forearm points up."""
    wrist, f = uv[J["wrist"]], uv[J["wrist"]] - uv[J["middleMCP"]]
    if np.isnan(f).any() or f[1] <= 0:
        return None
    return "right" if wrist[0] + f[0] * (height - wrist[1]) / f[1] > width / 2 else "left"


def track_sides(records: list[dict], width: int, height: int, max_gap_s: float) -> tuple[dict, dict]:
    """({(record index, hand index): {side, track, votes}}, evidence counts), records sorted by t.

    Each hand joins the nearest live track (joint centroid within TRACK_GATE_PX of the track's last
    one, seen within max_gap_s) or starts one. A track takes the side most of its hands' arm cues give
    (image order stands in for a missing cue in two-hand records); two hands of one record that land
    on one side are split by image order."""
    tracks, members = [], []
    evidence = Counter()
    for record in records:
        uvs = [joints(h)[0] for h in record.get("hands") or []]
        pts = {j: c for j, c in ((j, centroid(uv)) for j, uv in enumerate(uvs)) if c is not None}
        order = sorted(pts, key=lambda j: pts[j][0])
        cues = {j: arm_side(uvs[j], width, height) for j in pts}
        if len(pts) == 2 and all(cues.values()):
            evidence["two-hand arm cues"] += 2
            evidence["two-hand arm cues matching image order"] += sum(cues[j] == ("left", "right")[order.index(j)] for j in pts)
        live = {n for n, tr in enumerate(tracks) if record["t"] - tr["t"] <= max_gap_s}
        free, linked = set(pts), {}
        for dist, n, j in sorted((float(np.linalg.norm(tracks[n]["c"] - p)), n, j) for n in live for j, p in pts.items()):
            if dist <= TRACK_GATE_PX and n in live and j in free:
                live.discard(n)
                free.discard(j)
                linked[j] = n
        for j in sorted(free):
            linked[j] = len(tracks)
            tracks.append({"votes": Counter()})
        for j, p in pts.items():
            tracks[linked[j]].update(c=p, t=record["t"])
            cue = cues[j] or (("left", "right")[order.index(j)] if len(pts) == 2 else None)
            if cue:
                tracks[linked[j]]["votes"][cue] += 1
        members.append([(j, linked[j], pts[j][0]) for j in pts])
        evidence["hands"] += len(uvs)
        evidence["hands with an arm cue"] += sum(c is not None for c in cues.values())
    for tr in tracks:
        v = tr["votes"]
        tr["side"] = ("right" if v["right"] > v["left"] else "left" if v["left"] > v["right"] else
                      "right" if tr["c"][0] > width / 2 else "left")  # ponytail: no cue at all, image half
    sides = {}
    for i, found in enumerate(members):
        named = {j: tracks[n]["side"] for j, n, _ in found}
        if len(found) == 2 and len(set(named.values())) == 1:
            named = {j: side for (j, _, _), side in zip(sorted(found, key=lambda m: m[2]), ("left", "right"))}
            evidence["records split by image order"] += 1
        for j, n, _ in found:
            v = tracks[n]["votes"]
            sides[(i, j)] = {"side": named[j], "track": n, "votes": [v[named[j]], sum(v.values())]}
    evidence["tracks"] = len(tracks)
    return sides, dict(evidence)


def clock(records: list[dict]) -> None:
    """Set an epoch time `t` on every record from its frameId and whole-second stamp (taken as
    truncated). The smallest frameId seen in a second marks that second's start; a record lies after
    its mark at the frame rate up to the next second's mark (the run's median rate when the next second
    has no records, as before a stream stall), clamped into its own second. lerobot_export.clock
    interpolates toward the next mark instead, which piles the frames before a stall onto one instant."""
    stamped = [(r["frameId"], mi._epoch(r.get("timestamp"))) for r in records]
    first: dict[float, int] = {}
    for frame_id, stamp in stamped:
        if stamp is not None and frame_id < first.get(stamp, math.inf):
            first[stamp] = frame_id
    if not first:
        raise SystemExit("no timestamped Mentra records")
    rate = {s: first[s + 1] - first[s] for s in first if first.get(s + 1, -1) > first[s]}
    median = float(np.median(list(rate.values()))) if rate else 30.0
    knots = sorted((f, s) for s, f in first.items())
    for record, (frame_id, stamp) in zip(records, stamped):
        if stamp is None:
            record["t"] = float(np.interp(frame_id, [f for f, _ in knots], [s for _, s in knots]))
        else:
            record["t"] = stamp + min(max(frame_id - first[stamp], 0) / rate.get(stamp, median), 0.999)


def smooth(rows: list[dict], sigma_s: float, max_gap_s: float, max_jump_m: float = 0.15) -> None:
    """Centred (zero-lag) Gaussian smoothing, sigma_s seconds, of position, aperture and rotation (sign-aligned
    weighted quaternion mean) within one segment of one hand track, in place. Offline labels need no lag:
    the causal EMA used before put every label ~1 row late. A row starts a new
    segment, unblended, when it is the first valid row of its track on its side, comes more than
    max_gap_s after the last one, or its raw position is more than max_jump_m from the last raw one
    (a hand moves ~1 m/s at most while working, ~0.13 m between ~8 Hz samples), so two physical
    hands, or a fit that flipped, are never blended."""
    last, segments = {}, 0
    for row in rows:
        if not row["valid"]:
            continue
        key = (row["hand"], row["track"])
        prev = last.get(key)
        row["_raw"] = row["pos_cam"]
        if prev is None or row["t"] - prev["t"] > max_gap_s or np.linalg.norm(row["_raw"] - prev["_raw"]) > max_jump_m:
            row["segment"], segments = segments, segments + 1
        else:
            row["segment"] = prev["segment"]
        last[key] = row
    by_seg = {}
    for row in rows:
        if row["valid"]:
            by_seg.setdefault(row["segment"], []).append(row)
    for seg in by_seg.values():
        raw = [(r["t"], r["pos_cam"], r["quat_cam"], r["aperture_m"]) for r in seg]
        for r in seg:
            w = np.array([math.exp(-0.5 * ((t - r["t"]) / sigma_s) ** 2) for t, *_ in raw])
            q = np.array([qq if qq @ r["quat_cam"] >= 0 else -qq for _, _, qq, _ in raw])
            r["pos_cam"] = w @ np.array([p for _, p, _, _ in raw]) / w.sum()
            r["aperture_m"] = float(w @ [a for *_, a in raw] / w.sum())
            r["quat_cam"] = w @ q / np.linalg.norm(w @ q)


def grasp(rows: list[dict], close_below: float, open_above: float) -> tuple[int, int]:
    """Grasp flag with hysteresis on gripper_open_0_1 within each segment. Returns (grasp onsets, i.e.
    open -> closed changes seen inside a segment, segments that start closed). A segment's first row
    is judged against the middle of the band and is never counted as an onset."""
    state, onsets, closed_starts = {}, 0, 0
    for row in rows:
        if not row["valid"]:
            continue
        g, prev = row["gripper_open_0_1"], state.get(row["segment"])
        if prev is None:
            now = g < (close_below + open_above) / 2
            closed_starts += now
        else:
            now = prev and g <= open_above or not prev and g < close_below
            onsets += now and not prev
        row["grasp"] = state[row["segment"]] = bool(now)
    return onsets, closed_starts


def quat_deg(a: np.ndarray, b: np.ndarray) -> float:
    return math.degrees(2 * math.acos(min(1.0, abs(float(a @ b)))))


def pct(values, qs=(50, 90), digits=2):
    return [round(float(v), digits) for v in np.percentile(values, qs)] if len(values) else None


def jitter(rows: list[dict]) -> dict:
    """Frame-to-frame change of the raw (unsmoothed) target between rows of one track <= 0.15 s apart
    whose wrist and middle knuckle moved <= 20 px in the image: a measured floor on per-row noise
    (independent errors give sqrt(2) x the per-row error)."""
    last, d = {}, []
    for row in rows:
        if not row["valid"]:
            continue
        key = (row["hand"], row["track"])
        prev = last.get(key)
        if prev and row["t"] - prev["t"] <= 0.15 and np.linalg.norm(row["_uv"] - prev["_uv"], axis=1).max() <= 20:
            d.append([np.linalg.norm(row["pos_cam"] - prev["pos_cam"]) * 100, quat_deg(row["quat_cam"], prev["quat_cam"]),
                      abs(row["aperture_m"] - prev["aperture_m"]) * 1000])
        last[key] = row
    d = np.array(d).reshape(-1, 3)
    return {"pairs": len(d), "pos_cm_p50_p90": pct(d[:, 0]), "rot_deg_p50_p90": pct(d[:, 1], digits=1),
            "aperture_mm_p50_p90": pct(d[:, 2], digits=1)}


def load_world(path: Path | None) -> tuple[list[int], list[np.ndarray], dict]:
    """Sorted frame ids and OpenCV-convention camera-to-world matrices of the ok frames."""
    if path is None:
        return [], [], {}
    data = json.loads(Path(path).read_text())
    ok = sorted((f["frame_id"], np.array(f["c2w"]) @ np.diag([1.0, -1.0, -1.0, 1.0]))
                for f in data["frames"] if f.get("c2w") is not None)
    focal = [f["focal_px"] for f in data["frames"] if f.get("c2w") is not None and f.get("focal_px")]
    meta = {"world": data.get("world"), "up": data.get("up"), "ok_frames": len(ok),
            "median_focal_px": float(np.median(focal)) if focal else None, "provenance": data.get("provenance")}
    return [i for i, _ in ok], [m for _, m in ok], meta


def lens_k() -> np.ndarray:
    return np.array([[LENS["fx"], 0, LENS["cx"]], [0, LENS["fy"], LENS["cy"]], [0, 0, 1.0]])


def undistort(records: list[dict]) -> None:
    """Move every hand and arm joint pixel of the raw (distorted) image onto the pinhole lens_k() image,
    in place, so lift / PnP / IK can use K alone. Edge pixels move ~60 px; the centre hardly at all."""
    k, dist = lens_k(), np.array(LENS["dist"])
    points = [p for r in records for p in [j for h in r.get("hands") or [] for j in h.get("joints") or []]
              + [v for a in r.get("arms") or [] for v in a.values() if isinstance(v, dict)] if "x" in p and "y" in p]
    if points:
        uv = cv2.undistortPointsIter(np.array([[p["x"], p["y"]] for p in points], np.float64)[:, None], k, dist, None, k,
                                     (cv2.TERM_CRITERIA_COUNT | cv2.TERM_CRITERIA_EPS, 50, 1e-10))[:, 0]
        for p, (x, y) in zip(points, uv):
            p["x"], p["y"] = float(x), float(y)


def _md5(path: Path) -> str:
    import hashlib
    return hashlib.md5(Path(path).read_bytes()).hexdigest()


def load_sfm(recon: Path, root: Path) -> tuple[list[int], list[np.ndarray], dict]:
    """Head poses of an Augur SfM job: (sorted JPEG frameIds, OpenCV camera-to-world 4x4s, meta).

    reconstruction.json's `extrinsic` are OpenCV world-to-camera 3x4s of the FITTED views only, in the
    order of `fitted_views` (indices into request.json's image_urls / capture_report.frames); held-out
    views have no published camera. The mapping to capture frames is checked by md5 (inputs/ beside
    the json against <root>/frames). A job whose SfM fell back to DA3 cameras gives no poses."""
    data = json.loads(Path(recon).read_text())
    request = json.loads(Path(recon).with_name("request.json").read_text())
    frames = request["capture_report"]["frames"]
    fitted = data.get("fitted_views") or []
    hold = (data.get("evaluation") or {}).get("holdout_views") or []
    sfm = data.get("sfm") or {}
    view_ids = lambda views: [frames[i]["frame_id"] for i in views]  # noqa: E731
    meta = {"job_id": data.get("job_id"), "pose_source": data.get("pose_source"), "up_source": data.get("up_source"),
            "scale_source": data.get("scale_source"), "up": data.get("up"), "level_rotation": data.get("level_rotation"),
            "sfm_fallback": sfm.get("fallback"),
            "holdout_psnr": (data.get("evaluation") or {}).get("holdout_psnr"), "quality": data.get("quality"),
            "views": len(frames), "fitted_frame_ids": view_ids(fitted), "holdout_frame_ids": view_ids(hold),
            "unposed_frame_ids": view_ids(sorted(set(sfm.get("unposed_train_views") or []) | set(sfm.get("unposed_holdout_views") or []))),
            "sfm_camera": sfm.get("camera_opencv"), "sfm_reprojection_px": sfm.get("mean_reprojection_error_px")}
    if len(fitted) != len(data["extrinsic"]) or len(frames) != len(request["image_urls"]):
        raise SystemExit(f"{recon}: {len(data['extrinsic'])} cameras, {len(fitted)} fitted views, "
                         f"{len(frames)} capture frames, {len(request['image_urls'])} images")
    inputs = Path(recon).with_name("inputs")
    checked = 0
    if inputs.is_dir():  # job input i must be the capture JPEG capture_report says it is
        for url, f in zip(request["image_urls"], frames):
            mine = root / "frames" / Path(f["file"]).name
            if _md5(inputs / url.rsplit("/", 1)[-1]) != _md5(mine):
                raise SystemExit(f"{recon}: job input {url} is not {mine}")
            checked += 1
    meta["frame_mapping"] = f"md5 of {checked} job inputs equal to the capture JPEGs" if checked else "not verified: no inputs/"
    if data.get("pose_source") != "sfm":
        meta["no_poses"] = f"pose_source {data.get('pose_source')}: SfM fell back ({meta['sfm_fallback']}); head pose not used"
        return [], [], meta
    pairs = []
    for i, w2c in zip(fitted, data["extrinsic"]):
        m = np.eye(4)
        m[:3, :4] = np.asarray(w2c)[:3, :4]
        pairs.append((frames[i]["frame_id"], np.linalg.inv(m)))
    pairs.sort(key=lambda p: p[0])
    ups = np.array([m[:3, :3].T @ [0.0, 1.0, 0.0] for _, m in pairs])  # world up in each camera
    if np.median(ups[:, 1]) >= 0:  # an upright OpenCV camera sees world up along -Y
        raise SystemExit(f"{recon}: cameras look upside down in the levelled world: not OpenCV world-to-camera")
    meta["world"] = (f"Augur SfM job {data.get('job_id')} levelled world: right-handed, +Y up from '{data.get('up_source')}', "
                     f"metres from DA3's metric estimate ({data.get('scale_source')}), OpenCV cameras")
    ids, c2ws = [p[0] for p in pairs], [p[1] for p in pairs]
    meta["interpolation_check"] = interpolation_check(ids, c2ws)
    return ids, c2ws, meta


def head_at(ids: list[int], c2ws: list[np.ndarray], frame_id: float) -> dict | None:
    """Head (camera-to-world) pose at a stream frame: slerp + lerp between the posed JPEGs around it, frameId
    as the clock. None outside the posed range or across a gap over HEAD_MAX_SPAN_FRAMES. `near` is the
    distance in stream frames to the nearest posed JPEG; `far` flags near > WORLD_MAX_FRAMES (~0.5 s)."""
    i = bisect.bisect_left(ids, frame_id)
    if i < len(ids) and ids[i] == frame_id:
        a = b = i
    elif 0 < i < len(ids) and ids[i] - ids[i - 1] <= HEAD_MAX_SPAN_FRAMES:
        a, b = i - 1, i
    else:
        return None
    s = 0.0 if a == b else (frame_id - ids[a]) / (ids[b] - ids[a])
    qa, qb = le.quat_xyzw(c2ws[a][:3, :3]), le.quat_xyzw(c2ws[b][:3, :3])
    m = np.eye(4)
    m[:3, :3] = _qmat(slerp(qa, qb, s))
    m[:3, 3] = (1 - s) * c2ws[a][:3, 3] + s * c2ws[b][:3, 3]
    near = float(min(frame_id - ids[a], ids[b] - frame_id))
    return {"c2w": m, "near": near, "span": ids[b] - ids[a], "interpolated": a != b, "far": near > WORLD_MAX_FRAMES,
            "pose_frame_id": ids[a] if frame_id - ids[a] <= ids[b] - frame_id else ids[b], "between": (ids[a], ids[b])}


def _qmat(q: np.ndarray) -> np.ndarray:
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def interpolation_check(ids: list[int], c2ws: list[np.ndarray]) -> dict | None:
    """Leave-one-out: each posed JPEG with posed neighbours on both sides, interpolated from those
    neighbours, against its own SfM pose. The gap is twice the usual one, so this bounds the error of
    an interpolated head pose from above (rotation deg, centre m in the world's DA3-estimated metres)."""
    err = []
    for i in range(1, len(ids) - 1):
        h = head_at(ids[:i] + ids[i + 1:], c2ws[:i] + c2ws[i + 1:], ids[i])
        if h:
            err.append([rot_deg(h["c2w"][:3, :3], c2ws[i][:3, :3]), float(np.linalg.norm(h["c2w"][:3, 3] - c2ws[i][:3, 3]))])
    if not err:
        return None
    e = np.array(err)
    return {"views": len(e), "rot_deg_p50_p90_max": [round(float(v), 2) for v in (*np.percentile(e[:, 0], [50, 90]), e[:, 0].max())],
            "centre_m_p50_p90_max": [round(float(v), 3) for v in (*np.percentile(e[:, 1], [50, 90]), e[:, 1].max())]}


def find_root(path: Path, temp: Path) -> Path:
    if path.is_file() and zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as z:
            z.extractall(temp)  # zipfile strips absolute and ".." members
        path = temp
    hits = sorted(path.rglob("hand_arm_poses.jsonl"), key=lambda p: len(p.parts))
    if not hits:
        raise SystemExit(f"{path}: no hand_arm_poses.jsonl")
    return hits[0].parent


def process(root: Path, out: Path, poses: Path | None = None, hfov_deg: float | None = None, fx: float | None = None,
            hand_scale: float = 1.0, max_human_aperture_m: float = 0.10, max_claw_width_m: float = 0.08,
            sigma_s: float = 0.12, max_gap_s: float = 0.4, close_below: float = 0.3, open_above: float = 0.45,
            recon: Path | None = None, lens: bool = False) -> dict:
    """recon: an Augur SfM job's reconstruction.json (request.json, inputs/ beside it): world targets from head
    poses interpolated between its posed JPEGs (load_sfm, head_at). lens (implied by recon): undistort the
    joints with the solved LENS and use its K."""
    manifest = json.loads((root / "manifest.json").read_text()) if (root / "manifest.json").is_file() else None
    frames = [f for f in mi._frames(root) if mi._epoch(f.get("timestamp")) is not None]
    records = [r for r in ci._jsonl(root / "hand_arm_poses.jsonl") if isinstance(r.get("frameId"), int)]
    if frames or records:
        clock(frames + records)  # JPEG stamps add marks; a run whose JPEGs never arrived still has its own
    frames.sort(key=lambda f: f["frameId"])
    records.sort(key=lambda r: (r["t"], r["frameId"]))
    world_ids, world_c2w, world_meta = load_sfm(recon, root) if recon else load_world(poses)
    size = next(((r["frameWidth"], r["frameHeight"]) for r in records if r.get("frameWidth")), (1280, 720))
    if lens or recon:
        undistort(records)
        k, k_source = lens_k(), LENS["source"] + "; joints undistorted (OPENCV k1 k2 p1 p2) onto this pinhole K"
    elif fx:
        k, k_source = fov_k(*size, 90.0), f"--fx {fx}"
        k[0, 0] = k[1, 1] = fx
    elif hfov_deg:
        k, k_source = fov_k(*size, hfov_deg), f"--hfov {hfov_deg} deg"
    elif world_meta.get("median_focal_px"):
        k, k_source = fov_k(*size, 90.0), "median focal_px of mentra_poses.json (PnP against iPhone LiDAR)"
        k[0, 0] = k[1, 1] = world_meta["median_focal_px"]
    else:
        k, k_source = fov_k(*size, DEFAULT_HFOV_DEG), f"default hfov {DEFAULT_HFOV_DEG} deg (unverified)"

    sides, evidence = track_sides(records, *size, max_gap_s)
    rows, lifted = [], {}
    for i, record in enumerate(records):
        hands = record.get("hands") or []
        named = [sides.get((i, j)) for j in range(len(hands))]
        counts = Counter(s["side"] for s in named if s)
        for hand, s in zip(hands, named):
            row = {"t": round(record["t"], 3), "frame_id": record["frameId"], "hand": s and s["side"],
                   "track": s and s["track"], "side_votes": s and s["votes"], "vision_label": hand.get("chirality")}
            if s is None:
                fit = reject("no_joints")
            elif counts[s["side"]] > 1:  # only with three or more hands in one record
                fit = reject("duplicate_side")
            else:
                fit = lift(hand, k, hand_scale, mirror=s["side"] == "left")
            row.update({key: fit[key] for key in QUALITY if key in fit})
            if fit["valid"]:
                pos, axes, aperture = gripper(fit["joints"], fit["rot"])
                row.update(pos_cam=pos, quat_cam=le.quat_xyzw(axes), aperture_m=aperture,
                           _uv=joints(hand)[0][[J["wrist"], J["middleMCP"]]])
                lifted[(record["frameId"], s["side"])] = (hand, fit)
            rows.append(row)
    still = jitter(rows)  # before smoothing
    smooth(rows, sigma_s, max_gap_s)
    still_smoothed = jitter(rows)  # the same still-hand pairs after smoothing
    for row in rows:
        if row["valid"]:
            row["gripper_open_0_1"] = float(np.clip(row["aperture_m"] / max_human_aperture_m, 0, 1))
    onsets, closed_starts = grasp(rows, close_below, open_above)

    lines = []
    for row in rows:
        out_row = {key: row.get(key) for key in ("t", "frame_id", "hand", "track", "side_votes", "vision_label",
                                                 "valid", "reason")}
        out_row.update(dict.fromkeys(["pos_cam", "quat_cam", "pos_ros", "quat_ros", "pos_world", "quat_world",
                                      "aperture_m", "gripper_open_0_1", "claw_width_m", "grasp", "segment"]))
        if row["valid"]:
            pos, q = row["pos_cam"], row["quat_cam"]
            out_row.update(pos_cam=pos, quat_cam=q, pos_ros=CAM_TO_ROS @ pos, quat_ros=le.qmul(Q_CAM_TO_ROS, q),
                           aperture_m=round(row["aperture_m"], 4), gripper_open_0_1=round(row["gripper_open_0_1"], 4),
                           claw_width_m=round(row["gripper_open_0_1"] * max_claw_width_m, 4),
                           grasp=row["grasp"], segment=row["segment"])
            if world_ids and recon:
                h = head_at(world_ids, world_c2w, row["frame_id"])
                if h:
                    m = h["c2w"]
                    out_row.update(pos_world=m[:3, :3] @ pos + m[:3, 3], quat_world=le.qmul(le.quat_xyzw(m[:3, :3]), q),
                                   world_pose_frame_id=h["pose_frame_id"], head_interpolated=h["interpolated"],
                                   head_near_frames=h["near"], head_far=h["far"])
            elif world_ids:
                i = bisect.bisect_left(world_ids, row["frame_id"])
                j = min((j for j in (i - 1, i) if 0 <= j < len(world_ids)), key=lambda j: abs(world_ids[j] - row["frame_id"]))
                if abs(world_ids[j] - row["frame_id"]) <= WORLD_MAX_FRAMES:
                    m = world_c2w[j]
                    out_row.update(pos_world=m[:3, :3] @ pos + m[:3, 3], quat_world=le.qmul(le.quat_xyzw(m[:3, :3]), q),
                                   world_pose_frame_id=world_ids[j])
        out_row.update({key: row.get(key) for key in QUALITY[2:]})
        lines.append(json.dumps({key: np.round(v, 5).tolist() if isinstance(v, np.ndarray) else v
                                 for key, v in out_row.items()}))

    valid = [r for r in rows if r["valid"]]
    aperture = [r["aperture_m"] for r in valid]
    seg = Counter(r["segment"] for r in valid)
    seg_time = {}
    for r in valid:
        seg_time.setdefault(r["segment"], []).append(r["t"])
    labelled = [r for r in rows if r["hand"] and r["vision_label"] in ("left", "right")]
    evidence["vision label matching the assigned side"] = sum(r["vision_label"] == r["hand"] for r in labelled)
    evidence["hands with a vision label"] = len(labelled)
    summary = {
        "hand_samples": len(rows), "valid": len(valid), "valid_fraction": round(len(valid) / len(rows), 3) if rows else None,
        "rejections": dict(Counter(r["reason"] for r in rows if not r["valid"]).most_common()),
        "median_depth_m": round(float(np.median([r["pos_cam"][2] for r in valid])), 3) if valid else None,
        "aperture_m": {"min": round(min(aperture), 4), "p5": round(float(np.percentile(aperture, 5)), 4),
                       "p95": round(float(np.percentile(aperture, 95)), 4), "max": round(max(aperture), 4)} if aperture else None,
        "grasp_onsets_in_segment": onsets, "segments_starting_closed": closed_starts,
        "segments": {"count": len(seg), "single_row": sum(n == 1 for n in seg.values()),
                     "rows_median": float(np.median(list(seg.values()))) if seg else None,
                     "duration_s_median": round(float(np.median([max(t) - min(t) for t in seg_time.values()])), 3) if seg else None},
        "quality_p50_p90": {"reproj_px": pct([r["reproj_px"] for r in valid]), "stretch": pct([r["stretch"] for r in valid]),
                            "pose_margin_px": pct([r["pose_margin_px"] for r in valid if r["pose_margin_px"] is not None])},
        "still_hand_jitter": still, "still_hand_jitter_smoothed": still_smoothed,
        "world_rows": sum('"pos_world": [' in line for line in lines),
        "sides": evidence,
    }
    out.mkdir(parents=True, exist_ok=True)
    summary["overlays"] = overlays(frames, lifted, k, out)
    clock_ids = [f["frameId"] for f in frames]
    synthetic = bool((manifest or {}).get("synthetic", False))
    meta = {
        "units": "metres; quaternions [x, y, z, w]; t in Unix epoch seconds",
        "synthetic": synthetic, "real": not synthetic,
        "frames": {
            "cam": "OpenCV optical frame of the Mentra image as stored (+X right, +Y down, +Z forward), origin at the camera centre",
            "ros": "REP-103 body frame at the camera centre (+X forward, +Y left, +Z up); p_ros = R @ p_cam",
            "cam_to_ros_R": CAM_TO_ROS.tolist(),
            "world": world_meta.get("world") or world_meta.get("no_poses") or "not available: no mentra_poses.json or --recon given",
            "gripper": "origin midway between thumb and index tips; +Y closing (thumb -> index), +Z approach "
                       "(palm distal direction, orthogonal to Y), +X = Y x Z; tips < 1 cm apart use palmar->dorsal for Y",
        },
        "intrinsics": {"k": np.round(k, 3).tolist(), "image_size": list(size), "source": k_source,
                       "hfov_deg": round(math.degrees(2 * math.atan(size[0] / 2 / k[0, 0])), 2),
                       "note": "depth and position scale linearly with fx; Mentra Live focal is not published"},
        "canonical_hand": {"source": "fixed adult hand: ANSUR II 2012 hand length/breadth, Buryanov & Kotiuk 2010 "
                                     "segment proportions; joint limits AAOS 1965 / Hume et al. 1990; no MANO or "
                                     "learned hand model",
                           "scale": hand_scale, "palm_m": CANON_PALM.round(4).tolist(), "palm_joints": PALM,
                           "chains_m": {k_: v[1] for k_, v in CHAINS.items()}, "joint_limits_deg": LIMITS,
                           "expected_depth_error": "~10-15% from hand-size spread, plus any focal error"},
        "sides": (
            "hand = the wearer's side from where the forearm enters the image (middle knuckle -> wrist line, "
            "extended to the bottom edge, right or left of centre), voted over each hand track (track id per "
            f"row; side_votes = [cues for that side, cues]). This run: {evidence.get('tracks', 0)} tracks; "
            f"{evidence.get('hands with an arm cue', 0)} of {evidence.get('hands', 0)} hands had an arm cue; in "
            f"two-hand records the arm cue matched image order for {evidence.get('two-hand arm cues matching image order', 0)} "
            f"of {evidence.get('two-hand arm cues', 0)} hands; {evidence.get('records split by image order', 0)} records "
            "had both hands vote one side and were split by image order. Apple Vision's chirality (vision_label) "
            f"matched the assigned side for {evidence['vision label matching the assigned side']} of "
            f"{evidence['hands with a vision label']} hands and is not used."),
        "timing": {"method": "local clock(): frameId -> epoch from the first frameId of each whole-second stamp "
                             "(JPEGs and hand records), advancing at that second's own frame rate (the run's median "
                             "rate before a stall), clamped into the record's own second",
                   "accuracy": "absolute: the record's whole second (<= 1 s, stamps are phone time with unmeasured "
                               "stream latency); relative: about one stream frame interval plus up to ~0.12 s from "
                               "where the second's first record fell",
                   "jpeg_frame_ids": [clock_ids[0], clock_ids[-1]] if clock_ids else None},
        "gripper_mapping": {"max_human_aperture_m": max_human_aperture_m, "max_claw_width_m": max_claw_width_m,
                            "grasp_close_below": close_below, "grasp_open_above": open_above},
        "smoothing": {"method": "centred (zero-lag) Gaussian on position, aperture and rotation within one segment of one "
                                "hand track; a new segment after a gap or a raw jump > 0.15 m, so never across a stream "
                                "stall", "sigma_s": sigma_s,
                      "max_gap_s": max_gap_s},
        "rejection_rules": {"min_hand_confidence": MIN_HAND_CONF, "min_joint_confidence": MIN_JOINT_CONF,
                            "max_reproj_px": f"max({MAX_REPROJ_PX}, {MAX_REPROJ_FRAC} x wrist->middleMCP px)",
                            "palm_pose_ambiguous": f"another palm pose > {PNP_ALT_DEG} deg away within {PNP_TIE_PX} px RMS",
                            "depth_range_m": DEPTH_RANGE_M, "arm_reach_m": ARM_REACH_M,
                            "finger": f"cost = deg past the joint limits + {HYPER_COST} x deg of hinge hyperextension "
                                      f"(+ deg out of the flexion plane, index); *_implausible: best root combination "
                                      f"costs > {FINGER_MAX_COST_DEG}; *_depth_ambiguous: combinations within "
                                      f"{FINGER_TIE_DEG} of the best put the tip > {TIP_GAP_M} m apart",
                            "max_bone_stretch": STRETCH_MAX},
        "accuracy": {
            "per_row": "reproj_px (palm RMS), palm_px (wrist -> middle knuckle length), pose_margin_px (RMS gap to "
                       "the best palm pose rotated > 30 deg away), stretch (largest finger bone stretch); "
                       "confidence = detector hand confidence x mean joint confidence, not a metric error",
            "this_run": "summary.still_hand_jitter: raw frame-to-frame change on hands that did not move in the image",
            "synthetic": "accepted rows of synthetic hands (MENTRA_CLAW.md), median / p90 of position, gripper "
                         "rotation, aperture: 0.3 px joint noise <= 0.8 cm / 6 deg / 7 mm (p90); 3 px 0.9 / 8.5 deg / "
                         "8 mm and 2.9 cm / 33 deg / 21 mm; 10 px (the real palm residual) 4.3 cm / 21 deg / 16 mm "
                         "and 8.6 cm / 112 deg / 35 mm. At real noise rotation and the grasp flag are coarse"},
        "provenance": {"run_id": (manifest or {}).get("session") or root.name, "manifest": manifest is not None,
                       "device": (manifest or {}).get("device"), "source": (manifest or {}).get("source"),
                       "phone": (manifest or {}).get("phone"),
                       "estimator": next((r.get("estimator") for r in records if r.get("estimator")), None),
                       "input": str(root), "mentra_poses": str(poses) if poses else None, "recon": str(recon) if recon else None,
                       "world_poses": {k_: v for k_, v in world_meta.items() if k_ != "provenance"} or None,
                       "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                       "tool": "local/mentra_retarget.py"},
        "summary": summary,
        "rows_file": "claw_actions.jsonl",
    }
    (out / "claw_actions.jsonl").write_text("\n".join(lines) + ("\n" if lines else ""))
    (out / "claw_actions.json").write_text(json.dumps(meta, indent=1))
    return meta


def overlays(frames: list[dict], lifted: dict, k: np.ndarray, out: Path, count: int = 3) -> list[dict]:
    """Observed joints (green), reprojected canonical palm (red) and gripper axes on the nearest JPEG."""
    if not lifted or not frames:
        return []
    ids = sorted({fid for fid, _ in lifted})
    exact = [i for i in ids if any(f["frameId"] == i for f in frames)]
    pool = exact if len(exact) >= count else ids
    picked = [pool[round(n * (len(pool) - 1) / max(count - 1, 1))] for n in range(min(count, len(pool)))]
    done = []
    for fid in dict.fromkeys(picked):
        frame = min(frames, key=lambda f: abs(f["frameId"] - fid))
        image = cv2.imread(str(frame["path"]))
        if image is None:
            continue
        for (hid, side), (hand, fit) in lifted.items():
            if hid != fid:
                continue
            uv = joints(hand)[0]
            for p in uv[~np.isnan(uv[:, 0])]:
                cv2.circle(image, tuple(int(v) for v in p), 4, (0, 255, 0), -1)
            palm = cv2.projectPoints(np.array([fit["joints"][n] for n in PALM]), np.zeros(3), np.zeros(3), k, None)[0][:, 0]
            for p in palm:
                cv2.circle(image, tuple(int(v) for v in p), 7, (0, 0, 255), 2)
            pos, axes, aperture = gripper(fit["joints"], fit["rot"])
            ends = cv2.projectPoints(np.vstack([pos, pos + 0.04 * axes.T]), np.zeros(3), np.zeros(3), k, None)[0][:, 0]
            for e, colour in zip(ends[1:], [(0, 0, 255), (0, 255, 0), (255, 0, 0)]):
                cv2.line(image, tuple(int(v) for v in ends[0]), tuple(int(v) for v in e), colour, 2)
            cv2.putText(image, f"{side} z={pos[2]:.2f}m ap={aperture * 100:.1f}cm rms={fit['reproj_px']}px",
                        tuple(int(v) for v in uv[0] + [10, 20]), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        name = f"overlay_{fid}.png"
        cv2.putText(image, f"hands frameId {fid} on JPEG {frame['frameId']}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX,
                    0.8, (255, 255, 255), 2)
        cv2.imwrite(str(out / name), image)
        done.append({"file": name, "hand_frame_id": fid, "jpeg_frame_id": frame["frameId"]})
    return done


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("run", type=Path, help="unpacked Mentra run folder or its zip")
    p.add_argument("--mentra-poses", type=Path, help="mentra_poses.json from local/mentra_align.py")
    p.add_argument("--recon", type=Path, help="Augur SfM job reconstruction.json (request.json + inputs/ beside it)")
    p.add_argument("--lens", action="store_true", help="undistort with the solved Mentra lens and use its K (implied by --recon)")
    p.add_argument("--out", type=Path, help="output folder (default ../augur-robotics-out/mentra-claw/<run>)")
    p.add_argument("--hfov", type=float, help=f"horizontal FOV deg of the 1280x720 stream (default {DEFAULT_HFOV_DEG})")
    p.add_argument("--fx", type=float, help="focal length in pixels (overrides --hfov)")
    p.add_argument("--hand-scale", type=float, default=1.0, help="wearer's hand size / canonical adult hand")
    p.add_argument("--max-human-aperture", type=float, default=0.10, help="thumb-index distance (m) = claw fully open")
    p.add_argument("--max-claw-width", type=float, default=0.08, help="claw opening (m) at gripper_open 1")
    a = p.parse_args(argv)
    with tempfile.TemporaryDirectory(prefix="mentra-claw-") as temp:
        root = find_root(a.run, Path(temp))
        out = a.out or HERE.parent.parent / "augur-robotics-out" / "mentra-claw" / root.name
        meta = process(root, out, a.mentra_poses, a.hfov, a.fx, a.hand_scale, a.max_human_aperture, a.max_claw_width,
                       recon=a.recon, lens=a.lens)
    print(json.dumps({"run": meta["provenance"]["run_id"], "out": str(out), **meta["summary"]}))


if __name__ == "__main__":
    main()
