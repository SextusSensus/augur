"""Mentra Live glasses run -> worker twin: the wearer's head, arms (shoulder, elbow, wrist) and both hands
(21 joints) in 3D over time, in the worker's own body frame. No room, no phone scan: body-centred only.

    python local/worker_twin.py <run dir or zip> <out dir> [--height 1.70] [--hfov 90] [--hand-scale 1.0]
                                [--capture-id <id>] [--photo-root <storage path of the run>] [--level-head]

Writes <out>/worker_twin.json and prints its summary as the last line. numpy + OpenCV, CPU only.
Self-check: local/test_worker_twin.py. Reuses mentra_arm (wrist fit, arm IK, body model, sides, clock)
and mentra_retarget (canonical palm, finger chain lifting, lens, head_at).

Frames (metres, right-handed):
- cam: OpenCV optical frame of the glasses image (+X right, +Y down, +Z forward), origin at the camera.
- worker: REP-103 axes (+X forward, +Y left, +Z up), origin on the floor under the neck pivot. It is
  mentra_arm's torso frame lifted by the neck pivot height (shoulder height 0.818 x stature), standing. The
  posture is estimated per sample (no IMU, no room; estimate_leans): the trunk leans forward about the hips (0.53 x
  stature), at most 50 deg, from a prior (the neck takes the head's downward pitch up to --neck-max, 45 deg) moved by
  where the tracked hands land on the body and by the forearm seen in the picture; the trunk turns against the head about its own axis (samples[].torso.twist_deg, + = left; the
  shoulders turn with it, the worker frame keeps facing the head's heading). Head translation is unknown (body-centred). p_worker = R_cam p_cam + eye, both per sample in
  samples[].head; the lean is samples[].torso.

Head pitch and roll: gravity read off each photo, the vertical vanishing point of its line segments (LSD,
RANSAC over the segments' planes through the camera, refit by SVD). A photo is kept only when that vertical
is plausible for a worker's head and agrees with its neighbours' (VP_* below); hand samples slerp between
kept photos on the frameId clock (mentra_retarget.head_at). Elsewhere the head is assumed level, and says so.
Tracked hands beyond the canonical arm are pulled in along the camera's rays (PULL_MIN, samples[].<side>.depth_pulled_by);
what still lies beyond (pull floor reached) is counted (summary.reach, after the pull).

Full video (optional). When the run folder has video.jsonl, its frames are read instead of the ~1 per second
JPEGs: each hand sample gets the exact picture its 2D joints came from, and head tilt is read on every one.
video.jsonl has one line per saved stream segment (the glasses' RTMP stream reconnects every ~24 s):
    {"file": "video/<name>.mp4", "frameId": <frameId of the segment's first picture>, "frames": <pictures>}
frameId numbers the decoded stream pictures, as in frames.jsonl and hand_arm_poses.jsonl, so picture i of a
segment is frameId + i. Files are the stream's H.264 as received, in MP4 (no re-encode), inside the run folder.
"""
from __future__ import annotations

import argparse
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
import hand_tracks as ht  # noqa: E402
import mentra_arm as ma  # noqa: E402
import forearm_cue as fc  # noqa: E402

mr, le = ma.mr, ma.mr.le
SCHEMA = "augur.worker-twin.v1"  # tracked twins add source.hands, <side>.source, wrist_cam, joints_cam: additive
J = mr.J
# Finger chains: base joint (on the palm) then three joints, bone lengths in metres. Thumb and index are
# mentra_retarget.CHAINS; middle, ring and little are scaled from the index by typical adult ratios
# (ponytail: an estimate; per-person lengths would come with --hand-scale or a measured hand).
FINGERS = {**{n: c for n, c in mr.CHAINS.items()},
           "middle": (["middleMCP", "middlePIP", "middleDIP", "middleTip"], [0.044, 0.027, 0.021]),
           "ring": (["ringMCP", "ringPIP", "ringDIP", "ringTip"], [0.041, 0.026, 0.021]),
           "little": (["littleMCP", "littlePIP", "littleDIP", "littleTip"], [0.033, 0.019, 0.018])}
LIMITS = {"thumb": mr.LIMITS["thumb"], **{n: mr.LIMITS["index"] for n in ("index", "middle", "ring", "little")}}
MAX_INTERP_GAP_S = 0.0  # nothing is interpolated: a side not placed in a record is null
NEAR_PHOTO_S = 0.5
# Gravity from a photo. A vertical is plausible for a worker's head when the camera looks at most 30 deg up
# and 80 deg down and rolls at most 20 deg (ponytail: a prior; a worker lying down or craning up is left level),
# and is kept when within 15 deg of the median of the plausible photos up to 120 stream frames (~4 s) away.
VP_MIN_SEGMENT_PX, VP_BAND_DEG, VP_ITERATIONS, VP_MIN_INLIERS = 40, 2.0, 400, 6
VP_PITCH_DEG, VP_ROLL_DEG, VP_NEIGHBOUR_DEG = (-30.0, 80.0), 20.0, 15.0
# Hands as a gravity check (2026-11-21): a picture's vertical is taken only if it leaves at least one of the picture's
# tracked wrists below the wearer's shoulders (eye - shoulder height, Drillis & Contini, x height). Looking down into a
# dishwasher the rack's wire grid gave a vertical 22 deg UP while the wearer looked about 70 deg down (dishes twin
# 686b5ace, 42.7-47.7 s): the robot lifted both hands over its head. Assumes the wearer works with at least one hand
# below the shoulders (dishes, sinks, benches); a picture with both hands raised loses its own vertical (counted,
# "hands_above_shoulders") and takes its neighbours'.
VP_HANDS_CHECK = True
HEAD_SMOOTH_FRAMES = 4.0  # sigma of the head's gravity smoothing, in stream frames of picture time (~0.13 s at 30 fps)
TO_WORLD = np.array([[1.0, 0, 0], [0, 0, 1], [0, -1, 0]])  # torso (REP-103) -> a +Y-up world, as head_at's poses use
# Posture (assumed). Hip joint height from the same Drillis & Contini model (greater trochanter, 0.530 H).
# NECK_SHARE: how much of the camera's pitch and roll swings the eye about the neck pivot (mentra_arm.solve's
# neck_share). At 1.0 the eye rides a rigid 22 cm stalk, so a camera looking 70 deg down sits level with the
# shoulders and 22 cm ahead of them, and wrists the arm cannot reach follow. At 0 the eye stays above the neck pivot
# and only the view turns, as when the eyes, the skull's own nod and the camera's mount take the pitch. Wrists within
# the arm's reach on four real runs (2026-11-19, hands and head pitch as placed then), share 1.0 / 0.5 / 0.25 / 0:
# 35 / 60 / 76 / 87 %, 37 / 86 / 93 / 96 %, 80 / 91 / 93 / 94 %, 77 / 81 / 81 / 82 % (median head pitch 70, 59, 31,
# 0 deg down). ponytail: one number chosen for reach, not a measured neck; a body-facing camera would measure it.
# NECK_MAX_DEG: the downward pitch the neck takes before the trunk leans by the rest (the lean's prior, below). 45 deg
# is the normal active cervical flexion range (AAOS, Greene & Heckman 1994, The Clinical Measurement of Joint Motion;
# reviews give 45-50). Until 2026-11-20 it was 90 (the trunk always upright): a worker looking 75 deg down into a
# dishwasher then had every hand at chest height against the torso. With NECK_SHARE 0 the eye stays on the trunk, so
# the lean DOES move the hands relative to the shoulders (the old note that reach did not depend on it held for
# neck_share 1, where the eye swings about the neck pivot). --neck-max and --neck-share are the knobs.
HIP_H, NECK_SHARE, NECK_MAX_DEG, TRUNK_MAX_DEG = 0.530, 0.0, 45.0, 50.0
# Trunk lean per sample (estimate_leans): on a 1 deg grid 0..TRUNK_MAX_DEG, a prior at the head pitch less NECK_MAX_DEG
# (sd LEAN_PRIOR_SD_DEG; the neck never past NECK_ROM_DEG), and where tracked hands are seen: each wrist within
# LEAN_REACH of the arm's length from its shoulder, outside the chest (front CHEST_FRONT_H x stature ahead of the neck
# pivot, CHEST_HALF_W_H x stature to each side, hips to shoulders; ponytail: a box at assumed adult proportions, ~0.25 m
# deep and ~0.34 m wide at 1.78 m, not measured), and where the picture shows the forearm (forearm_cue), some elbow the
# arm allows within LEAN_CUE_SD_DEG of the forearm's plane through the camera (at most LEAN_CUE_CAP: the cue can be
# wrong). In time a random walk of LEAN_RATE_DEG per sqrt(s) (Viterbi): a trunk does not snap.
LEAN_PRIOR_SD_DEG, NECK_ROM_DEG, LEAN_REACH, CHEST_FRONT_H, CHEST_HALF_W_H = 12.0, 60.0, 0.97, 0.07, 0.095
LEAN_CUE_SD_DEG, LEAN_CUE_CAP, LEAN_RATE_DEG = 10.0, 9.0, 20.0
# The trunk's turn against the head (estimate_leans, jointly with the lean): until 2026-11-23 the trunk always faced
# where the head faced. A worker who turns the head and not the shoulders then had a wrist 70-90 cm from its own
# shoulder (dishes twin 1cda6d04, left hand at 10, 37-41, 51-67, 130 s; the arm is 59 cm), and the lean that went with
# it was wrong too. Now the trunk turns about its own axis by TWIST_MAX_DEG at most (a TWIST_STEP_DEG grid), a prior
# at the head's heading (sd TWIST_SD_DEG), a random walk of TWIST_RATE_DEG per sqrt(s). The neck turns about 80 deg
# each way (AAOS, Greene & Heckman 1994), so the limit is the prior's, not the neck's. ponytail: sd and rate chosen,
# not measured; a body-facing camera would measure them.
TWIST_MAX_DEG, TWIST_STEP_DEG, TWIST_SD_DEG, TWIST_RATE_DEG = 45.0, 5.0, 20.0, 30.0
# A tracked hand placed beyond its own arm (wrist further than LEAN_REACH of the arm's length from its shoulder at the
# estimated posture) is pulled in along the camera's rays: the whole hand scaled about the camera, as hand_tracks'
# rescale, so it draws on the same pixels, until the wrist is LEAN_REACH of the arm's length from it (gate and target
# alike: no step; both rounds together scale it by PULL_MIN at most). One picture cannot tell
# a far hand from a small or edge-on one; a hand beyond the arm is the depth's error. On the dishes twin 1cda6d04 the
# left hand's range from the camera read 0.8-1.1 m (p90) at 4-12, 37-41, 51-68 and 126-133 s, 0.55-0.59 m elsewhere,
# mostly MediaPipe hands rescaled to EgoHand's size. samples[].<side>.depth_pulled_by keeps the factor.
PULL_MIN = 0.5
# videos.jsonl has no frameId: a segment's first one is matched against this many stills, trying this many pictures
# below the earliest still (stills are the sharpest of each fifth of a second: at most ~6 pictures in), and has to
# beat the next best first frameId by this factor.
STILL_PROBES, STILL_SEARCH, STILL_MARGIN = 7, 12, 0.7
# The robot claw each hand drives: mentra_retarget.gripper's pose (grasp point midway between thumb and index tips,
# +Y closing thumb -> index, +Z approach), opened by the thumb-index aperture over a full human opening (mentra_retarget's
# max_human_aperture_m) times Augur's gripper stroke (robot_sim.GRIP_OPEN_M: 12 cm since 2026-11-12, 8 cm before).
CLAW_HUMAN_MAX_M, CLAW_OPEN_M = 0.10, 0.12
# The robot: a Booster T2, its own arm links posed by its own joints (IK on spatial/service/robot_sim.py's T2, as
# robot_task.py drives it), with Booster's Wuji hands (booster_assets T2_31dof_WujiHand, BSD-3-Clause, added upstream
# 2026-09-03): 20 joints a hand, five fingers of four joints (finger1 the thumb, finger2 the index ... finger5 the little
# finger). Its arm is T2_31dof's (every arm joint and body matches; checked 2026-11-19: only the ankle ranges differ).
# The arm puts the robot's palm on the worker's: the middle finger's base (finger3_link1) on the middle knuckle, the
# palm's distal and palmar axes along the worker's (palm_axes). The fingers then follow the worker's (T2Arms.fingers).
# T2_BODIES: the links drawn, per side (the hand's come from HAND_GLB, written beside worker_twin.json).
SERVICE = HERE.parent / "spatial" / "service"
HAND_MJCF = "booster_assets_hands/robots/T2/T2_31dof_WujiHand/T2_31dof_WujiHand.xml"
HAND_GLB = "t2_wuji_hand.glb"
T2_ARM = ["shoulder_pitch_link", "shoulder_roll_link", "elbow_pitch_link", "elbow_yaw_link", "wrist_pitch_link", "wrist_yaw_link"]
HAND_BODIES = ["wrist_roll_link"] + [f"finger{f}_link{k}" for f in range(1, 6) for k in range(1, 5)]
T2_BODIES = T2_ARM + HAND_BODIES
# The same arm holding Booster's YS gripper (booster_assets T2_31dof_YSgripper, BSD-3-Clause; its arm matches T2_31dof),
# solved as well so the twin carries both end effectors (samples[].<side>.t2_gripper): a parallelogram linkage, per side
# six hinges at one angle, 0 = open (pads 9.1 cm apart) to 1.155 rad = shut; its grasp point midway between the pads,
# driven by the worker's claw (thumb and index tips) or, without them, posed from the palm half open.
YS_MJCF = "booster_assets/robots/T2/T2_31dof_YSgripper/T2_31dof_YSgripper.xml"
YS_GLB = "t2_ys_gripper.glb"
YS_BODIES = ["wrist_roll_link", "right_driving_link", "right_finger", "left_driving_link", "left_finger", "right_follower_link",
             "left_follower_link"]
# Finger retargeting: the worker's joints each robot finger follows, its base first, then the joints the robot's link3,
# link4 and fingertip go to. Each chain is laid out in the palm's own frame from its base, scaled by the robot finger's
# length over the worker's, and the finger's four joints are solved by damped least squares from the previous answer
# (position retargeting, as dex-retargeting and NVIDIA's hand retargeters do). FINGER_OK_M: a fingertip within this of
# its target (robot metres at the worker's size) counts as followed.
HAND_CHAINS = {1: ("thumbCMC", "thumbMP", "thumbIP", "thumbTip"), 2: ("indexMCP", "indexPIP", "indexDIP", "indexTip"),
               3: ("middleMCP", "middlePIP", "middleDIP", "middleTip"), 4: ("ringMCP", "ringPIP", "ringDIP", "ringTip"),
               5: ("littleMCP", "littlePIP", "littleDIP", "littleTip")}
FINGER_OK_M = 0.01
# Pinches (pinch(), as DexPilot keeps contacts: Handa et al. 2020): length-scaled targets leave the robot's thumb and
# fingertips apart where the worker's touch (the robot's fingers are longer: on dishes d5c62212 the thumb-index gap ran
# ~1.7 cm wider at the median). Where the worker's thumb tip is within PINCH_FROM_M of a fingertip, the two tip targets
# close to PINCH_GAP_M apart (worker metres: touching), fully at PINCH_TOUCH_M and under, linearly from the scaled gap
# between; its link4 target moves as far, link3's half as far (PINCH_SHIFT). The thumb pairs with its nearest finger
# of PINCH_FINGERS only (others closing on it too pulled a fist's little finger 4-6 mm off the reachable pose). ponytail: no hysteresis
# (DexPilot has one): a worker's gap hovering at 2-3 cm opens and closes the robot's pinch with it.
PINCH_FROM_M, PINCH_TOUCH_M, PINCH_GAP_M = 0.03, 0.02, 0.005
PINCH_FINGERS = (2, 3)  # index and middle: the ring and little finger near the thumb are a fist, not a pinch
# Finger targets, per point (link3, link4, tip): FINGER_ABS of the way from the worker's chain laid from the robot
# finger's own base at the robot finger's length (its shape) to the worker's own point itself, relative to the middle
# knuckle the palm sits on, at the worker's size (where it is: the tip on the worker's tip, as DexPilot's palm-to-tip
# vectors). The robot's fingers at the worker's size are ~1.5x the worker's (Wuji 0.136 m against a 0.092 m middle
# finger, x scale 1.27), so the shape and the tips cannot both match: the tip goes on the worker's, link4 halfway,
# link3 keeps the shape, and the finger's damped least squares weighs the three by FINGER_W. Until 2026-11-20 shape
# only: robot tips projected 53-85 px (p50) off the worker's in the video; with these, on the same arms, 22-38 px
# (dishes d5c62212, every 4th sample).
FINGER_ABS = np.array([0.0, 0.5, 1.0])
FINGER_W = np.array([0.3, 0.5, 1.0])
FINGER_ITERS = 80  # its iterations (40 before the weights: the light link3 and link4 rows converge slower near the limits)
LEAN_GRID_DEG = 1.0  # estimate_leans' grid step
# AUGUR_TWIN_PROFILE=rental (opt-in, a rented data-centre GPU): more finger iterations and a finer lean grid; t2_arm_gpu
# adds its own (more starts, iterations, rounds). Default unchanged. ponytail: sizes picked for an H200, not tuned.
TWIN_PROFILE = __import__("os").environ.get("AUGUR_TWIN_PROFILE", "default")
if TWIN_PROFILE == "rental":
    FINGER_ITERS, LEAN_GRID_DEG = 200, 0.25
PINCH_SHIFT = np.array([0.5, 1.0, 1.0])  # how far link3, link4 and the tip target move with the tip
# A human hand, not a claw (2026-11-20: on the dishes twin the finger DLS left DIP on its 1.57 rad stop on 65-70 % of
# tracked hands, thumb IP on its stop, abduction on its stop on 75-91 %). Each finger's DLS (fingers 2-5) adds the row
# FINGER_COUPLE_W x (DIP - FINGER_COUPLE x PIP), in metres per rad beside its point rows: human DIP follows PIP through
# the tendons, ~0.5-0.8 x. Its joints stay within finger_range: off the last FINGER_LIMIT_SHARE of each end of the
# robot's range (the open thumb's base, at its stop, excepted), PIP and DIP not bent backwards (>= 0), MCP >= -0.1 rad,
# abduction within +-FINGER_ABD_MAX. ponytail: a coupling row and narrower bounds, not a learned hand prior.
# Tuned 2026-11-20 on the dishes twin (every 3rd tracked hand, robot tips projected onto the worker's 2D tips, px
# p50/p90): no coupling or bounds 24.5/79.4 with 70 % claws; weight 0.02, band 8 %, spread 0.28: 27.9/78.3; these
# (0.01, 5 %, 0.32): 25.3/78.6, claws 0.2 %, no joint within 3 % of a stop, |DIP - 0.75 PIP| p50 0.16 rad.
FINGER_COUPLE, FINGER_COUPLE_W, FINGER_LIMIT_SHARE, FINGER_ABD_MAX = 0.7, 0.01, 0.05, 0.32


def finger_range(f: int, rng) -> tuple[np.ndarray, np.ndarray]:
    """(lo, hi) of finger f's four joints (Wuji order: MCP flex, abduction, PIP, DIP; the thumb's its own four) for the
    retarget, from the robot's ranges rng (4 x 2): FINGER_LIMIT_SHARE off each end, then the human bounds above."""
    rng = np.asarray(rng, float)
    lo, hi = rng[:, 0].copy(), rng[:, 1].copy()
    band = FINGER_LIMIT_SHARE * (hi - lo)
    lo, hi = lo + band, hi - band
    if f == 1:
        lo[0] = rng[0, 0]  # the thumb's base rotation rests on its stop when the hand is open
    else:
        lo = np.maximum(lo, [-0.1, -FINGER_ABD_MAX, 0.0, 0.0])
        hi = np.minimum(hi, [np.inf, FINGER_ABD_MAX, np.inf, np.inf])
    return lo, hi


def pinch(targets: dict, human: dict, scale: float) -> dict:
    """targets: finger -> (3,3) link3, link4, tip targets (any one frame, robot metres; None: not followed); human: the
    worker's joint name -> position (any frame, worker metres). The targets with pinches closed (copies where moved)."""
    if targets.get(1) is None or "thumbTip" not in human:
        return targets
    near = []
    for f in PINCH_FINGERS:
        tip = HAND_CHAINS[f][-1]
        if targets.get(f) is None or tip not in human:
            continue
        gap_w = float(np.linalg.norm(np.subtract(human[tip], human["thumbTip"])))
        w = float(np.clip((PINCH_FROM_M - gap_w) / (PINCH_FROM_M - PINCH_TOUCH_M), 0.0, 1.0))
        if w > 0:
            near.append((gap_w, w, f))
    if not near:
        return targets
    out = dict(targets)

    def close(f, toward, w, gap_w, keep=False):
        """Finger f's tip toward `toward` (the gap blended to the worker's), its link4 half as far; the thumb's
        partner (keep) moves half the way and the thumb the other half."""
        t = np.array(out[f], float)
        gap = float(np.linalg.norm(t[-1] - toward))
        u = (t[-1] - toward) / max(gap, 1e-9)
        want = (1 - w) * gap + w * PINCH_GAP_M / scale
        move = (toward + u * want - t[-1]) * (0.5 if keep else 1.0)
        t += PINCH_SHIFT[:, None] * move
        out[f] = t
        return move

    gap_w, w, f = min(near)
    thumb_tip = np.array(out[1][-1], float)
    move = close(f, thumb_tip, w, gap_w, keep=True)  # the partner halfway, the thumb the rest of the way
    t = np.array(out[1], float)
    t -= PINCH_SHIFT[:, None] * move
    out[1] = t
    return out
T2_REACH_OK_M = 0.02
# IK continuity (a warm start, as NVIDIA's hand retargeters run): the previous sample's answer (up to T2_PREV_S before)
# is tried first and kept when it reaches the target with both palm axes within T2_KEEP_DEG, so the arm follows the
# hand instead of hopping to another branch whenever that one fits the target's axes a little better (the claw axes of
# 2026-11-19's phone-hand twin turned a median 10 deg, p90 35 deg, between samples). Otherwise the standing and mid-range starts are tried as well,
# and among answers that reach, the least axis error plus T2_STEP_DEG_PER_RAD per rad of joint step wins. Measured
# 2026-11-19 on run 20261113-230535 (phone hands, before this): 21 % of steps <= 0.25 s apart moved a joint > 1 rad,
# 70 % of those where the target switched between claw and palm. ponytail: tuning knobs, not a trajectory optimiser;
# summary.t2.joint_step_rad reports the steps left.
# T2_KEEP_DEG 12 (was 25) with the nudged warm start, on 40 s of run 20261113-230535: arm steps over 1 rad 8.7 % -> 2.0 %,
# step p90 0.45 -> 0.08 rad, reach 84 -> 89 %, both axes within 15 deg 44 -> 32 % (25 deg kept: 22 %).
T2_PREV_S, T2_STEP_DEG_PER_RAD, T2_KEEP_DEG = 0.5, 30.0, 12.0
# Where the T2 hand's palm target goes (2026-11-21): "wrist" puts the robot's wrist joint on the worker's wrist, the palm
# axes on the worker's palm (T2Arms.palm_on_wrist); "knuckles" put the palm site on the worker's middle knuckle. The Wuji
# palm is about 16 cm wrist to knuckles against about 9 cm on a person, so knuckles on knuckles pulled the robot's wrist
# 7 cm toward the elbow and folded it onto its stop (dishes twin 686b5ace: the right elbow at its stop 57% of samples).
# The fingers keep their place relative to the palm either way.
T2_RETARGET = "wrist"
T2_STEP_M_PER_RAD = 0.02  # where nothing reaches clear of the body: 2 cm of extra miss per rad of step, so ties do not flip branches
# Quiet arms (smooth_arms): the robot's joint answers smoothed in time within runs no more than ARM_RUN_GAP_S apart and
# with no joint step over ARM_BRANCH_RAD (an IK branch change), then the robot posed again from them.
ARM_SMOOTH_S, FINGER_SMOOTH_S, ARM_RUN_GAP_S, ARM_BRANCH_RAD = 0.06, 0.04, 0.25, 0.6
# Torso follow: the T2's trunk turns toward where the hands work (TORSO_FOLLOW of their mean bearing, at most
# TORSO_YAW_MAX_DEG) and leans forward as far as the hands reach out beyond TORSO_EASY_REACH of its arm (at most
# TORSO_LEAN_MAX_DEG), both eased with time constant TORSO_TAU_S; its legs stay planted (waist joints counter-turned)
# and its head counter-turns to keep looking where the glasses look. ponytail: a follow rule, not a whole-body solve.
# With --arm-solver gpu the follow is replaced after the loop by t2_arm_gpu.trunk: the trunk where both hands reach with
# the palm's axes (robot.ik_solver.trunk); the follow stays for the cpu solver.
TORSO_FOLLOW, TORSO_YAW_MAX_DEG, TORSO_EASY_REACH, TORSO_LEAN_MAX_DEG, TORSO_TAU_S = 0.6, 35.0, 0.75, 25.0, 0.5
# No limb through the body: an IK answer whose elbow, forearm, wrist or hand overlaps the robot's trunk, head, legs or
# other arm by more than SELF_OVERLAP_OK_M (worker metres) loses to one that does not (more starts are tried for it).
SELF_OVERLAP_OK_M = 0.01
REACH_CAUSES = ["hand scale 1.0 unless measured: a smaller real hand reads as farther away",
                "the lens is estimated (solved on one unit), and depth scales with its focal length",
                "the posture is assumed (neck bend, then a lean at the hips), not measured"]


def r4(v, d=4):
    return None if v is None else [round(float(x), d) for x in v]


def angles(down) -> tuple[float, float]:
    """(pitch deg, + = camera looks below the horizon; roll deg) of a cam-frame gravity ("down") vector."""
    return (round(math.degrees(math.asin(float(np.clip(down[2], -1, 1)))), 1),
            round(math.degrees(math.atan2(float(down[0]), float(down[1]))), 1))


def plausible(down) -> bool:
    pitch, roll = angles(down)
    return VP_PITCH_DEG[0] <= pitch <= VP_PITCH_DEG[1] and abs(roll) <= VP_ROLL_DEG


def photo_down(image, k, dist, seed: int, wrists=None, below_m: float = 0.0) -> tuple[np.ndarray | None, str | None, int]:
    """(unit gravity in the cam frame, rejection reason, inlier segments) from one grey picture's vertical
    vanishing point. Each segment spans a plane through the camera; the vertical direction lies in the planes
    of all vertical edges. RANSAC tries only plausible verticals, so a dominant horizontal direction is not taken.
    wrists ((n, 3) cam-frame metres, the picture's tracked wrists): a vertical must also put the lowest of them at
    least below_m below the eye (VP_HANDS_CHECK)."""
    hands = np.asarray(wrists, float).reshape(-1, 3) if wrists is not None and len(wrists) else None
    level = lambda v: hands is None or float((hands @ v).max()) >= below_m  # noqa: E731  (v . p: metres below the eye)
    if image is None:
        return None, "unreadable", 0
    if dist is not None:
        image = cv2.undistort(image, k, dist)
    found = cv2.createLineSegmentDetector(0).detect(image)[0]
    s = np.zeros((0, 4)) if found is None else found.reshape(-1, 4).astype(float)
    length = np.hypot(s[:, 2] - s[:, 0], s[:, 3] - s[:, 1])
    s, length = s[length > VP_MIN_SEGMENT_PX], length[length > VP_MIN_SEGMENT_PX]
    if len(s) < VP_MIN_INLIERS:
        return None, "too_few_lines", len(s)
    kinv = np.linalg.inv(k)
    n = np.cross(np.c_[s[:, :2], np.ones(len(s))] @ kinv.T, np.c_[s[:, 2:], np.ones(len(s))] @ kinv.T)
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    rng, band = np.random.default_rng(seed), math.sin(math.radians(VP_BAND_DEG))
    best, score, refused = None, 0.0, False  # refused: a plausible vertical turned down by the hands check
    for _ in range(VP_ITERATIONS):
        i, j = rng.choice(len(n), 2, replace=False)
        v = np.cross(n[i], n[j])
        if np.linalg.norm(v) < 1e-6:
            continue
        v = v / np.linalg.norm(v) * (1 if v[1] >= 0 else -1)  # down is image-down (+Y) for a head not upside down
        if plausible(v) and not level(v):
            refused = True
        elif plausible(v) and length[np.abs(n @ v) < band].sum() > score:
            best, score = v, length[np.abs(n @ v) < band].sum()
    inliers = np.abs(n @ best) < band if best is not None else np.zeros(len(n), bool)
    if inliers.sum() < VP_MIN_INLIERS:
        return None, "hands_above_shoulders" if best is None and refused else "no_plausible_vertical", int(inliers.sum())
    v = np.linalg.svd(n[inliers] * length[inliers, None])[2][-1]
    v = v if v[1] >= 0 else -v
    if not plausible(v):
        return None, "no_plausible_vertical", int(inliers.sum())
    return (v, None, int(inliers.sum())) if level(v) else (None, "hands_above_shoulders", int(inliers.sum()))


def photo_row(frame_id: int, image, k, dist, source: str, wrists=None, below_m: float = 0.0) -> dict:
    """One picture's gravity, pitch, roll and inliers, or why it gave none."""
    down, reason, count = photo_down(image, k, dist, frame_id, wrists, below_m)
    return {"frame_id": frame_id, "source": source, "accepted": down is not None, "reason": reason, "inliers": count,
            **(dict(zip(("pitch_deg", "roll_deg"), angles(down)), down=down) if down is not None else {})}


def neighbour_check(out: list[dict]) -> list[dict]:
    """Drop a plausible picture when its pitch or roll is over VP_NEIGHBOUR_DEG from the median of 2+ plausible
    pictures within HEAD_MAX_SPAN_FRAMES."""
    plausible_rows = [r for r in out if r["accepted"]]
    for r in plausible_rows:
        near = [o for o in plausible_rows if o is not r and abs(o["frame_id"] - r["frame_id"]) <= mr.HEAD_MAX_SPAN_FRAMES]
        r["neighbours"] = len(near)
        if len(near) >= 2 and any(abs(r[key] - np.median([o[key] for o in near])) > VP_NEIGHBOUR_DEG for key in ("pitch_deg", "roll_deg")):
            r["accepted"], r["reason"] = False, "disagrees_with_neighbours"
    return out


def first_frame_id(file: Path, seg: dict, stills: list[dict]) -> tuple[int | None, str]:
    """(frameId of a segment's first picture, how it was found) when the index does not give it. Every still was
    encoded from one stream picture, so the video picture that matches a still best sits at index (the still's frameId
    - first). Every first id from the segment's earliest still down to STILL_SEARCH below it is tried against
    STILL_PROBES stills spread through the segment; the best wins if it beats the next clearly, else None and the
    video is not used. No clock is involved."""
    lo, hi = seg.get("startMonotonicMs"), seg.get("endMonotonicMs")
    if seg.get("dropped"):
        return None, f"videos.jsonl: {seg['dropped']} pictures were dropped, so later ones cannot be numbered"
    inside = lambda s: (lo is None or s.get("monotonicMs", lo) >= lo) and (hi is None or s.get("monotonicMs", hi) <= hi)  # noqa: E731
    mine = sorted((s for s in stills if inside(s)), key=lambda s: s["frameId"])
    small = lambda image: cv2.resize(image, (160, 90), interpolation=cv2.INTER_AREA).astype(np.float32)  # noqa: E731
    refs = {}
    for still in ([mine[i] for i in sorted(set(np.linspace(0, len(mine) - 1, STILL_PROBES).round().astype(int)))] if mine else []):
        image = cv2.imread(str(still["path"]), cv2.IMREAD_GRAYSCALE)
        if image is not None:
            refs[still["frameId"]] = small(image)
    if len(refs) < 3:
        return None, "videos.jsonl: under 3 readable stills inside the segment"
    base = mine[0]["frameId"]
    want = {f - base + d for f in refs for d in range(STILL_SEARCH + 1)}
    cap, n, pictures = cv2.VideoCapture(str(file)), 0, {}
    while n <= max(want) and cap.grab():
        if n in want:
            ok, picture = cap.retrieve()
            if ok:
                pictures[n] = small(cv2.cvtColor(picture, cv2.COLOR_BGR2GRAY))
        n += 1
    cap.release()
    cost = {d: float(np.mean([np.abs(pictures[f - base + d] - ref).mean() for f, ref in refs.items()]))
            for d in range(STILL_SEARCH + 1) if all(f - base + d in pictures for f in refs)}
    if len(cost) < 2:
        return None, "videos.jsonl: the video is shorter than its stills say"
    best, second = sorted(cost, key=cost.get)[:2]
    each = [min(cost, key=lambda d, f=f: np.abs(pictures[f - base + d] - refs[f]).mean()) for f in refs]
    if cost[best] > STILL_MARGIN * cost[second] or any(d != best for d in each):  # every still on its own has to agree
        return None, "videos.jsonl: no first frameId matches the stills clearly"
    return base - best, (f"videos.jsonl: pictures matched to {len(refs)} stills (mean difference {cost[best]:.1f} of 255; "
                         f"next best first frameId {cost[second]:.1f})")


def load_video(root: Path, stills: list[dict] | None = None, skipped: list | None = None) -> list[dict]:
    """Saved video segments whose file exists inside the run folder, in frameId order. video.jsonl gives each segment's
    first frameId. videos.jsonl (the capture app since 2026-11) gives clocks instead, so the first frameId is found
    from the stills (mentra_import._frames; first_frame_id). A segment that cannot be placed is left out and, when
    `skipped` is given, noted there with the reason."""
    out = []
    for name in ("video.jsonl", "videos.jsonl"):
        path = root / name
        if out or not path.is_file():
            continue
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                seg = json.loads(line)
            except ValueError:
                continue
            file = root / str(seg.get("file", ""))
            if not (file.is_file() and file.resolve().is_relative_to(root.resolve())):
                continue
            frame_id, how = (seg["frameId"], name) if isinstance(seg.get("frameId"), int) else first_frame_id(file, seg, stills or [])
            if frame_id is not None:
                out.append({"file": Path(seg["file"]).as_posix(), "frame_id": frame_id, "path": file, "frame_id_from": how})
            elif skipped is not None:
                skipped.append({"file": Path(seg["file"]).as_posix(), "reason": how})
    return sorted(out, key=lambda seg: seg["frame_id"])


def video_frames(segments: list[dict], wanted: set):
    """(frameId, picture (BGR), picture time s in its file, segment index) for every wanted frameId in the video,
    in order; sets each segment's "frames" to the pictures it holds."""
    for si, seg in enumerate(segments):
        cap, n = cv2.VideoCapture(str(seg["path"])), 0
        while cap.grab():
            if seg["frame_id"] + n in wanted:
                ok, picture = cap.retrieve()
                if ok:
                    yield seg["frame_id"] + n, picture, cap.get(cv2.CAP_PROP_POS_MSEC) / 1000, si
            n += 1
        cap.release()
        seg["frames"] = n


def trunk_pose(up, neck_max_deg: float = NECK_MAX_DEG, lean: float | None = None) -> tuple[float, np.ndarray]:
    """(forward lean of the trunk about the hips, rad; the trunk's up axis in the cam frame) for a cam-frame gravity
    "up": `lean` when given (estimate_leans), else the neck takes the head's downward pitch up to neck_max_deg and the
    trunk leans by the rest (<= TRUNK_MAX_DEG)."""
    if lean is None:
        lean = math.radians(min(max(angles(-np.asarray(up, float))[0] - neck_max_deg, 0.0), TRUNK_MAX_DEG))
    return lean, ma.torso_axes(np.asarray(up, float)) @ np.array([math.sin(lean), 0.0, math.cos(lean)])


def turned(shoulders: dict, twist: float) -> dict:
    """The body's shoulders turned by `twist` (rad, + = left) about the trunk's own axis (torso z)."""
    c, s = math.cos(twist), math.sin(twist)
    rz = np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])
    return {k: rz @ v for k, v in shoulders.items()}


def pull_factor(wrist_cam, side: str, up, lean: float, twist: float, body: dict, neck_share: float = NECK_SHARE,
                floor: float = PULL_MIN) -> float:
    """The factor (floor..1) to scale a hand about the camera so a wrist beyond LEAN_REACH of the arm's length from
    its shoulder lies at it (the trunk leaned by `lean` and turned by `twist`, estimate_leans; inside the arm, so
    mentra_arm.solve's strict reach test passes and the elbow keeps a bend); 1 when it already reaches, or when only
    moving it away would (a hand between the camera and the shoulder's reach)."""
    a, eye = head_pose(ma.torso_axes(np.asarray(up, float)) @ [math.sin(lean), 0.0, math.cos(lean)], body, neck_share)
    sc = a @ (turned(body["shoulder"], twist)[side] - eye)  # the shoulder, cam frame
    w, reach = np.asarray(wrist_cam, float), body["upper_arm_m"] + body["forearm_m"]
    reach *= LEAN_REACH  # gate and target alike: no step at the gate (a hand at full reach would chatter)
    if np.linalg.norm(w - sc) <= reach:
        return 1.0
    ww, ws = float(w @ w), float(w @ sc)
    disc = ws * ws - ww * (float(sc @ sc) - reach * reach)
    f = (ws + math.sqrt(disc)) / ww if disc >= 0 else ws / ww  # the far crossing of the arm's sphere, else the ray's nearest point
    return float(np.clip(f, floor, 1.0))


def estimate_leans(times, ups, seen: list[list[dict]], body: dict, neck_max_deg: float = NECK_MAX_DEG,
                   neck_share: float = NECK_SHARE) -> tuple[np.ndarray, np.ndarray, list[dict]]:
    """Each record's trunk lean (rad), the trunk's turn against the head (rad, + = left; TWIST_* above) and the
    evidence, from the head's pitch and the tracked hands it sees (LEAN_* above). seen[i]: per observed hand {"side",
    "wrist_cam", "cue": None or (normal, side) of the forearm's plane in the cam frame (forearm_cue.plane_cam)}.
    Without any hand in the whole run: the old rule (the neck takes up to neck_max_deg, no turn) exactly."""
    pitch = np.array([angles(-np.asarray(u, float))[0] for u in ups], float)
    prior = np.clip(pitch - neck_max_deg, 0.0, TRUNK_MAX_DEG)
    if not any(seen):
        return np.radians(prior), np.zeros(len(ups)), [{"kind": "assumed", "hands": 0, "forearm_cues": 0} for _ in ups]
    grid = np.arange(0.0, TRUNK_MAX_DEG + LEAN_GRID_DEG / 2, LEAN_GRID_DEG)
    twists = np.arange(-TWIST_MAX_DEG, TWIST_MAX_DEG + TWIST_STEP_DEG / 2, TWIST_STEP_DEG)
    cy, sy = np.cos(np.radians(twists))[None, :], np.sin(np.radians(twists))[None, :]
    lean_cost = ((grid[None] - prior[:, None]) / LEAN_PRIOR_SD_DEG) ** 2 + (np.maximum(pitch[:, None] - grid[None] - NECK_ROM_DEG, 0) / 3.0) ** 2
    cost = lean_cost[:, :, None] + ((twists / TWIST_SD_DEG) ** 2)[None, None, :]  # (record, lean, twist)
    height = body["height_m"]
    upper, fore = body["upper_arm_m"], body["forearm_m"]
    neck_len = (ma.SHOULDER_H - HIP_H) * height
    front, half = CHEST_FRONT_H * height, CHEST_HALF_W_H * height
    turn = np.linspace(0, 2 * math.pi, 24, endpoint=False)
    z = np.array([0.0, 0.0, 1.0])
    for i, hands in enumerate(seen):
        if not hands:
            continue
        base = ma.torso_axes(np.asarray(ups[i], float))
        poses = [head_pose(base @ [math.sin(lean), 0.0, math.cos(lean)], body, neck_share) for lean in np.radians(grid)]
        a = np.array([p[0] for p in poses])  # (lean, 3, 3) torso (head-facing) -> cam
        eye = np.array([p[1] for p in poses])  # (lean, 3) the eye, torso frame
        for h in hands:
            wc = np.asarray(h["wrist_cam"], float)
            wh = np.einsum("lji,j->li", a, wc) + eye  # (lean, 3) the wrist in the head-facing torso frame
            # ... in the turned trunk's frame (each twist): turn the wrist back by the twist about torso z
            w = np.stack([cy * wh[:, :1] + sy * wh[:, 1:2], -sy * wh[:, :1] + cy * wh[:, 1:2],
                          np.broadcast_to(wh[:, 2:3], (len(grid), len(twists)))], -1)  # (lean, twist, 3)
            s = body["shoulder"][h["side"]]
            d = np.linalg.norm(w - s, axis=-1)
            c = (np.maximum(d - LEAN_REACH * (upper + fore), 0.0) / 0.03) ** 2
            chest = (np.abs(w[..., 1]) < half + 0.03) & (-neck_len < w[..., 2]) & (w[..., 2] < 0.05)  # level with the chest: in front of it
            c += np.where(chest, (np.maximum(front + 0.03 - w[..., 0], 0.0) / 0.03) ** 2, 0.0)
            if h.get("cue") is not None:  # the elbows this arm allows (a circle, or one on the line when stretched)
                n_c, side_c = h["cue"]
                u = (w - s) / np.maximum(d, 1e-6)[..., None]
                x = np.minimum((d * d + upper * upper - fore * fore) / (2 * np.maximum(d, 1e-6)), upper)
                r = np.sqrt(np.maximum(upper * upper - x * x, 0.0))
                p = np.where((np.abs(u[..., 2]) < 0.95)[..., None], np.cross(u, z), np.cross(u, [1.0, 0.0, 0.0]))
                p /= np.linalg.norm(p, axis=-1, keepdims=True)
                q = np.cross(u, p)
                e = (s + x[..., None] * u)[..., None, :] + r[..., None, None] * (np.cos(turn)[:, None] * p[..., None, :]
                                                                                 + np.sin(turn)[:, None] * q[..., None, :])  # (lean, twist, 24, 3)
                e = np.stack([cy[..., None] * e[..., 0] - sy[..., None] * e[..., 1], sy[..., None] * e[..., 0] + cy[..., None] * e[..., 1],
                              e[..., 2]], -1)  # back to the head-facing torso frame
                e_c = np.einsum("lji,ltki->ltkj", a, e - eye[:, None, None, :])  # cam frame
                off = np.degrees(np.arcsin(np.clip(e_c @ n_c / np.linalg.norm(e_c, axis=-1), -1, 1)))
                wrong_side = (e_c - wc) @ side_c < 0
                c += np.minimum(((off / LEAN_CUE_SD_DEG) ** 2 + 4.0 * wrong_side).min(-1), LEAN_CUE_CAP)
            cost[i] += c
    # Viterbi over time: random walks of LEAN_RATE_DEG and TWIST_RATE_DEG per sqrt(s), one axis after the other (the
    # step cost is a sum of the two, so the minimum separates).
    dt = np.maximum(np.diff(np.asarray(times, float)), 0.02)
    step_l, step_t = (grid[None, :] - grid[:, None]) ** 2, (twists[None, :] - twists[:, None]) ** 2
    n, nl, nt = cost.shape
    total = cost[0].copy()
    back_l, back_t = np.zeros(cost.shape, np.int16), np.zeros(cost.shape, np.int16)
    for i in range(1, n):
        m = total[:, None, :] + (step_l / (LEAN_RATE_DEG ** 2 * dt[i - 1]))[:, :, None]  # (lean from, lean to, twist from)
        back_l[i], m = m.argmin(0), m.min(0)  # (lean to, twist from)
        m = m[:, :, None] + (step_t / (TWIST_RATE_DEG ** 2 * dt[i - 1]))[None]  # (lean to, twist from, twist to)
        back_t[i], total = m.argmin(1), m.min(1) + cost[i]
    lp, tp = np.zeros(n, int), np.zeros(n, int)
    lp[-1], tp[-1] = np.unravel_index(int(total.argmin()), (nl, nt))
    for i in range(n - 1, 0, -1):
        tp[i - 1] = back_t[i, lp[i], tp[i]]
        lp[i - 1] = back_l[i, lp[i], tp[i - 1]]
    evidence = [{"kind": "estimated" if h else "assumed", "hands": len(h), "forearm_cues": sum(x.get("cue") is not None for x in h)}
                for h in seen]
    return np.radians(grid[lp]), np.radians(twists[tp]), evidence


def claw_of(p3: dict, palm_rot, r_cam, to_w) -> dict | None:
    """The robot claw a hand drives (cam-frame joints p3 and palm rotation; r_cam, to_w: cam -> worker), or None
    without both the thumb and index tips."""
    if "thumbTip" not in p3 or "indexTip" not in p3:
        return None
    pos, axes, aperture = mr.gripper(p3, palm_rot)
    opening = float(np.clip(aperture / CLAW_HUMAN_MAX_M, 0.0, 1.0))
    return {"p": r4(to_w(pos)), "q": r4(le.quat_xyzw(r_cam @ axes)), "aperture_m": round(aperture, 4),
            "open_0_1": round(opening, 3), "width_m": round(opening * CLAW_OPEN_M, 4), "kind": "estimated"}


class T2Arms:
    """A standing Booster T2 with Wuji hands putting each palm on the worker's with its own 7-joint arms:
    robot_task.Task.solve_arm (damped least squares on the palm point, its distal and palmar axes, within the joint
    limits) on robot_sim's T2 with a site at the hand's palm (palm_axes), then each finger on the worker's (fingers). The robot is the worker's size (lengths divide by `scale`,
    the worker's shoulder height over the T2's), its shoulder joints above the worker frame's origin, and its trunk leans
    about its own hip-pitch axis. Kinematic only: balance on the standing legs is not checked. Needs MuJoCo and the robot
    models (robot_sim.ROBOTS_DIR)."""

    def __init__(self, shoulder_z: float, tool: str = "hand"):
        """tool: "hand" (Wuji, reach) or "gripper" (YS, reach_gripper)."""
        self.tool = tool
        if str(SERVICE) not in sys.path:
            sys.path.insert(0, str(SERVICE))
        import types

        import mujoco
        import robot_sim as rs
        import robot_task as rt

        sides = {"left": 1.0, "right": -1.0}
        # The hand model first: its palm frame in each wrist roll link becomes the IK site (palm_axes columns: X, Y the
        # palmar normal, Z distal). Bodies found by walking the tree: spec.body() can return the wrong one once bodies
        # were added (robot_sim.add_grippers).
        self.mj = mujoco
        hand = self.hand = mujoco.MjModel.from_xml_path(str(rs.ROBOTS_DIR / (HAND_MJCF if tool == "hand" else YS_MJCF)))
        self.hand_d = mujoco.MjData(hand)
        self.palm = {side: self._palm(side) for side in sides} if tool == "hand" else None
        spec, _ = rs.scene_spec("t2")
        wrists = {b.name: b for b in spec.worldbody.find_all(mujoco.mjtObj.mjOBJ_BODY)}
        site_name = "palm" if tool == "hand" else "ys_grip"
        for side, sign in sides.items():
            quat = np.zeros(4)
            if tool == "hand":
                mujoco.mju_mat2Quat(quat, self.palm[side]["axes"].ravel())
                wrists[f"{side}_wrist_roll_link"].add_site(name=f"{side}_palm", pos=self.palm[side]["origin"].tolist(), quat=quat.tolist())
            else:  # the YS grasp frame: +Y closing (the link's Z), +Z approach along the fingers (its +Y left, -Y right)
                y, z = np.array([0.0, 0.0, 1.0]), np.array([0.0, sign, 0.0])
                mujoco.mju_mat2Quat(quat, np.column_stack([np.cross(y, z), y, z]).ravel())
                wrists[f"{side}_wrist_roll_link"].add_site(name=f"{side}_ys_grip", quat=quat.tolist())
        robot = rs.Robot(spec.compile())
        cfg = rs.booster_task("t2")
        names, default = list(cfg.robot.joint_names), np.array(cfg.robot.default_joint_pos, float)
        lift, _ = rs.standing_offset(robot, names, default)  # joints at the standing pose, root at the origin
        m, d = robot.m, robot.d
        d.qpos[robot.q0 + 2] = lift
        mujoco.mj_forward(m, d)
        body = lambda n: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, n)  # noqa: E731
        joint = lambda n: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, n)  # noqa: E731
        self.site = {side: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_SITE, f"{side}_{site_name}") for side in sides}
        assert all(m.site_bodyid[self.site[side]] == body(f"{side}_wrist_roll_link") for side in sides)
        # The shoulder joints above the worker frame's origin (the T2's sit 6 cm ahead of its root).
        shoulders = (d.xpos[body("left_shoulder_pitch_link")] + d.xpos[body("right_shoulder_pitch_link")]) / 2
        self.offset = np.array([-shoulders[0], 0.0, 0.0])
        d.qpos[robot.q0] += self.offset[0]
        mujoco.mj_forward(m, d)
        self.scale = shoulder_z / float(shoulders[2])
        self.shoulder_half_width = float(abs(d.xpos[body("left_shoulder_pitch_link")][1]))
        self.pivot = (d.xanchor[joint("left_hip_pitch_joint")] + d.xanchor[joint("right_hip_pitch_joint")]) / 2
        self.stand = d.qpos.copy()
        arm = {side: (np.array([names.index(n) for n in rs.ARMS["t2"][side]["joints"]]), list(rs.ARMS["t2"][side]["joints"]))
               for side in sides}
        # What Task.solve_arm reads off a Task, nothing more.
        self.task = types.SimpleNamespace(mj=mujoco, m=m, d=d, ik_data=mujoco.MjData(m), robot=robot, arm=arm, ik_last={},
                                          policy=types.SimpleNamespace(default=default), site=self.site.get)
        self.solve, self.rs, self.mj, self.robot = rt.Task.solve_arm, rs, mujoco, robot
        self.joint_names = {side: arm[side][1] for side in sides}
        # IK starts: the standing pose, each arm joint mid-range, and the previous sample's answer (reach's prev).
        self.rest = {side: default[arm[side][0]].copy() for side in sides}
        # An elbow-out start: the shoulder rolled 0.5 rad away from the body (shoulder_roll is the arm's second joint;
        # its sign per side from which way the elbow moves away from the trunk).
        self.out = {side: np.zeros(len(arm[side][1])) for side in sides}
        for side in sides:
            jr = joint(arm[side][1][1])
            probe = mujoco.MjData(m)
            probe.qpos[:] = d.qpos
            elbow = body(f"{side}_elbow_pitch_link")
            mujoco.mj_kinematics(m, probe)
            y0 = probe.xpos[elbow][1]
            probe.qpos[m.jnt_qposadr[jr]] += 0.3
            mujoco.mj_kinematics(m, probe)
            outward = (probe.xpos[elbow][1] - y0) * (1.0 if side == "left" else -1.0) > 0
            self.out[side][1] = 0.5 if outward else -0.5
        self.mid = {side: m.jnt_range[[joint(n) for n in arm[side][1]]].mean(axis=1) for side in sides}
        # The palm site from the wrist roll joint, in the site's own frame (robot metres; one rigid link): palm_on_wrist.
        self.site_from_wrist = {side: d.site_xmat[self.site[side]].reshape(3, 3).T
                                @ (d.site_xpos[self.site[side]] - d.xanchor[joint(arm[side][1][-1])]) for side in sides}
        # Neck: yaw then pitch (+ down), the T2's own joints; its pitch range is narrower than a person's neck.
        self.neck = [rt.HEAD["yaw"], rt.HEAD["pitch"]]
        self.yaw = 0.0
        waist = {n: joint(f"waist_{n}_joint") for n in ("yaw", "pitch")}
        self.waist = ({"yaw": m.jnt_qposadr[waist["yaw"]], "pitch": m.jnt_qposadr[waist["pitch"]],
                       "pitch_range": m.jnt_range[waist["pitch"]].copy()} if min(waist.values()) >= 0 else None)
        self.head_yaw_range = m.jnt_range[joint(rt.HEAD["yaw"])].copy()
        self.neck_range = m.jnt_range[joint(rt.HEAD["pitch"])].copy()
        self.head_bodies = [body("head_yaw_link"), body("head_pitch_link")]
        # The hand model: its root and every joint it shares with the IK model copied by name; its finger joints its own.
        name = lambda j: mujoco.mj_id2name(hand, mujoco.mjtObj.mjOBJ_JOINT, j)  # noqa: E731
        free = next(j for j in range(hand.njnt) if hand.jnt_type[j] == mujoco.mjtJoint.mjJNT_FREE)
        pairs = [(hand.jnt_qposadr[free] + i, robot.q0 + i) for i in range(7)]
        pairs += [(hand.jnt_qposadr[j], m.jnt_qposadr[joint(name(j))]) for j in range(hand.njnt) if j != free and joint(name(j)) >= 0]
        self.copy = np.array(pairs).T
        self.body_names = T2_BODIES if tool == "hand" else T2_ARM + YS_BODIES
        # The limb for the overlap check: from the elbow out (the upper arm touches the trunk at the shoulder by design).
        bodies_of = lambda root: {b for b in range(hand.nbody) if self._under(hand, b, root)}  # noqa: E731
        self.limb = {side: bodies_of(mujoco.mj_name2id(hand, mujoco.mjtObj.mjOBJ_BODY, f"{side}_elbow_pitch_link")) for side in sides}
        self.bodies = {side: [mujoco.mj_name2id(hand, mujoco.mjtObj.mjOBJ_BODY, f"{side}_{n}") for n in self.body_names] for side in sides}
        self.hand_joint_names = {side: [f"{side}_finger{f}_joint{k}" for f in range(1, 6) for k in range(1, 5)] for side in sides}
        if tool == "gripper":  # its hinges set together, and where its pads meet at each opening
            moving = {side: self.bodies[side][len(T2_ARM) + 1:] for side in sides}  # below the wrist roll link
            self.hinges = {side: hand.jnt_qposadr[[j for j in range(hand.njnt) if hand.jnt_bodyid[j] in moving[side]]] for side in sides}
            self.shut = float(hand.jnt_range[mujoco.mj_name2id(hand, mujoco.mjtObj.mjOBJ_JOINT, "left_gripper_joint")][1])
            self.q_grid = np.linspace(0.0, self.shut, 48)
            self.table = {side: self._table(side) for side in sides}
            self.max_gap = float(self.table["left"][0][0])

    @staticmethod
    def _under(model, body: int, root: int) -> bool:
        """Whether `body` is `root` or below it in the model's tree."""
        while body > 0:
            if body == root:
                return True
            body = model.body_parentid[body]
        return False

    def _table(self, side: str) -> tuple[np.ndarray, np.ndarray]:
        """(pad gap m, grasp point in the wrist roll link) at each q_grid angle of the YS gripper: the gap between the pads'
        inner faces along the closing axis, the point midway between the pads' boxes."""
        mj, ys, d = self.mj, self.hand, self.hand_d
        mesh = lambda g: mj.mj_id2name(ys, mj.mjtObj.mjOBJ_MESH, ys.geom_dataid[g]) if ys.geom_type[g] == mj.mjtGeom.mjGEOM_MESH else None  # noqa: E731
        pads = [next(g for g in range(ys.ngeom) if mesh(g) == f"{side}_{f}_finger_force_sensor") for f in ("right", "left")]  # +Z, -Z
        wrist = self.bodies[side][len(T2_ARM)]
        gaps, points = [], []
        for q in self.q_grid:
            d.qpos[:] = ys.qpos0
            d.qpos[self.hinges[side]] = q
            mj.mj_kinematics(ys, d)
            boxes = []
            for g in pads:
                k = ys.geom_dataid[g]
                v = ys.mesh_vert[ys.mesh_vertadr[k]:ys.mesh_vertadr[k] + ys.mesh_vertnum[k]] @ d.geom_xmat[g].reshape(3, 3).T + d.geom_xpos[g]
                v = (v - d.xpos[wrist]) @ d.xmat[wrist].reshape(3, 3)
                boxes.append((v.min(axis=0), v.max(axis=0)))
            (lo_a, hi_a), (lo_b, hi_b) = boxes
            gaps.append(lo_a[2] - hi_b[2])
            points.append((lo_a + hi_a + lo_b + hi_b) / 4)
        return np.array(gaps), np.array(points)

    def reach_gripper(self, side: str, lean: float, grip_w, axes_w, open_0_1: float, prev=None) -> dict:
        """The YS gripper twin of reach: the grasp point at grip_w (worker metres) with the claw's axes axes_w (columns X, Y
        closing, Z approach; closing either way round), the gripper opened to open_0_1 of its stroke; the same starts,
        warm start and choice as reach. Also the hinge angle and pad gap."""
        robot, task, m, site = self.robot, self.task, self.task.m, self.site[side]
        gaps, points = self.table[side]
        gap = float(np.clip(open_0_1, 0.0, 1.0)) * self.max_gap
        q_grip = float(np.interp(gap, gaps[::-1], self.q_grid[::-1]))
        m.site_pos[site] = [np.interp(q_grip, self.q_grid, points[:, i]) for i in range(3)]
        self._lean(lean)
        axes_w = np.asarray(axes_w, float)
        target = np.asarray(grip_w, float) / self.scale
        ik, qadr = task.ik_data, robot.qadr(self.joint_names[side])
        deg = lambda c: math.degrees(math.acos(float(np.clip(c, -1, 1))))  # noqa: E731
        axis_errors = lambda frame: (deg(frame[:, 2] @ axes_w[:, 2]), deg(abs(frame[:, 1] @ axes_w[:, 1])))  # noqa: E731
        _, q, residual, miss, errors, overlap = self._choose(side, target, axes_w, prev, axis_errors)
        ik.qpos[:] = task.d.qpos
        ik.qpos[qadr] = q
        self.mj.mj_kinematics(m, ik)
        grasp = ik.site_xpos[site].copy()
        hd = self.hand_d
        hd.qpos[:] = self.hand.qpos0
        hd.qpos[self.copy[0]] = ik.qpos[self.copy[1]]
        hd.qpos[self.hinges[side]] = q_grip
        self.mj.mj_kinematics(self.hand, hd)
        return {"q": r4(q), "grip_q": round(q_grip, 4), "gap_m": round(gap, 4), "self_overlap_m": round(overlap * self.scale, 4),
                "reach_error_m": round(miss * self.scale, 4),
                "pose_error_m": round(residual * self.scale, 4), "approach_error_deg": round(errors[0], 1),
                "closing_error_deg": round(errors[1], 1), "grasp": r4(self.rs.to_augur(grasp, 0.0)),
                "bodies": self._poses(hd, self.bodies[side]), "kind": "estimated", "_axis_errors": axis_errors}

    def _palm(self, side: str) -> dict:
        """The hand's geometry in its wrist roll link at the hand's zero pose: the palm site (origin at the middle finger's
        base, axes columns X = Y x Z, Y palmar (where the fingers curl), Z distal (wrist roll joint -> middle finger
        base)), and per finger its joints' qpos/dof addresses and ranges, its link1/link3/link4 bodies, its fingertip (the
        far end of link4's visual mesh, in link4's frame) and its length (link1 -> link3 -> link4 -> tip)."""
        mj, hand, d = self.mj, self.hand, self.hand_d
        body = lambda n: mj.mj_name2id(hand, mj.mjtObj.mjOBJ_BODY, f"{side}_{n}")  # noqa: E731
        joint = lambda n: mj.mj_name2id(hand, mj.mjtObj.mjOBJ_JOINT, f"{side}_{n}")  # noqa: E731
        d.qpos[:] = hand.qpos0
        mj.mj_kinematics(hand, d)
        w = body("wrist_roll_link")
        local = lambda x: d.xmat[w].reshape(3, 3).T @ (x - d.xpos[w])  # noqa: E731
        fingers = {}
        for f in range(1, 6):
            links = [body(f"finger{f}_link{k}") for k in (1, 3, 4)]
            j = [joint(f"finger{f}_joint{k}") for k in range(1, 5)]
            direction = d.xmat[links[2]].reshape(3, 3).T @ (d.xpos[links[2]] - d.xpos[links[1]])  # link3 -> link4, in link4
            verts = []
            for g in range(hand.ngeom):  # link4's visual meshes, in link4's frame
                if hand.geom_bodyid[g] != links[2] or hand.geom_type[g] != mj.mjtGeom.mjGEOM_MESH or hand.geom_contype[g] or hand.geom_conaffinity[g]:
                    continue
                k, rot = hand.geom_dataid[g], np.zeros(9)
                mj.mju_quat2Mat(rot, hand.geom_quat[g])
                verts.append(hand.mesh_vert[hand.mesh_vertadr[k]:hand.mesh_vertadr[k] + hand.mesh_vertnum[k]] @ rot.reshape(3, 3).T + hand.geom_pos[g])
            verts = np.vstack(verts)
            tip = verts[np.argmax(verts @ direction)]
            points = [d.xpos[links[0]], d.xpos[links[1]], d.xpos[links[2]], d.xpos[links[2]] + d.xmat[links[2]].reshape(3, 3) @ tip]
            fingers[f] = {"qadr": hand.jnt_qposadr[j], "dadr": hand.jnt_dofadr[j], "range": hand.jnt_range[j].copy(), "links": links,
                          "tip": tip, "length": float(sum(np.linalg.norm(b - a) for a, b in zip(points, points[1:])))}
        origin = local(d.xpos[body("finger3_link1")])
        distal = origin / np.linalg.norm(origin)
        tip = lambda: local(d.xpos[fingers[3]["links"][2]] + d.xmat[fingers[3]["links"][2]].reshape(3, 3) @ fingers[3]["tip"])  # noqa: E731
        before = tip()
        d.qpos[fingers[3]["qadr"][0]] += 0.3  # curl the middle finger at its base: its tip moves palmar
        mj.mj_kinematics(hand, d)
        palmar = tip() - before
        d.qpos[:] = hand.qpos0
        mj.mj_kinematics(hand, d)
        palmar = palmar - (palmar @ distal) * distal
        palmar /= np.linalg.norm(palmar)
        return {"origin": origin, "axes": np.column_stack([np.cross(palmar, distal), palmar, distal]), "fingers": fingers}

    def fingers(self, side: str, human: dict, prev=None) -> tuple[np.ndarray, dict]:
        """The hand's 20 finger joints (HAND_CHAINS order, qpos units) that put its fingers where the worker's are, and
        per finger its fingertip's miss (robot metres at the worker's size; None where the worker's finger is not all
        there). human: the worker's joint name -> position in the palm frame of palm_axes (X, Y palmar, Z distal; origin
        anywhere; worker metres: the robot is the worker's size). From `prev` (the previous answer) when given, else the
        open hand. Targets: FINGER_ABS, then pinch()."""
        mj, hand, d, palm = self.mj, self.hand, self.hand_d, self.palm[side]
        w = self.mj.mj_name2id(hand, mj.mjtObj.mjOBJ_BODY, f"{side}_wrist_roll_link")
        q = np.clip(hand.qpos0[np.concatenate([palm["fingers"][f]["qadr"] for f in range(1, 6)])] if prev is None else np.asarray(prev, float),
                    *np.concatenate([np.array(finger_range(f, palm["fingers"][f]["range"])) for f in range(1, 6)], axis=1))
        d.qpos[:] = hand.qpos0
        jacp = np.zeros((3, hand.nv))
        misses = {}
        # Every finger's targets first (each finger's base, link1, does not move with its own joints), then pinches.
        mj.mj_kinematics(hand, d)
        frame = d.xmat[w].reshape(3, 3) @ palm["axes"]  # palm axes in the world, for the targets
        origin = d.xpos[w] + d.xmat[w].reshape(3, 3) @ palm["origin"]  # the palm site (the robot's middle knuckle)
        all_targets = {}
        for f, chain in HAND_CHAINS.items():
            fg = palm["fingers"][f]
            if any(n not in human for n in chain):
                all_targets[f] = None
                continue
            mine = np.array([human[n] for n in chain], float)
            length = sum(np.linalg.norm(b - a) for a, b in zip(mine, mine[1:]))
            shape = d.xpos[fg["links"][0]] + (mine[1:] - mine[0]) @ frame.T * (fg["length"] / max(length, 1e-6))
            if "middleMCP" in human:
                shape += FINGER_ABS[:, None] * (origin + (mine[1:] - human["middleMCP"]) @ frame.T / self.scale - shape)
            all_targets[f] = shape
        all_targets = pinch(all_targets, human, self.scale)
        for f, chain in HAND_CHAINS.items():
            fg, k = palm["fingers"][f], slice(4 * (f - 1), 4 * f)
            if all_targets[f] is None:
                misses[f] = None
                continue
            targets = all_targets[f]
            d.qpos[fg["qadr"]] = q[k]
            mj.mj_kinematics(hand, d)
            lo, hi = finger_range(f, fg["range"])
            # From the previous answer (or open), then, when that ends over 2 mm off, from a curled start: the open start
            # does not find a fist (measured: 53-100 mm off on a reachable closed pose), the curled one does.
            found = [self._finger_dls(fg, d, jacp, targets, q[k], f)]
            if found[0][0] > 0.002:
                found.append(self._finger_dls(fg, d, jacp, targets, lo + 0.8 * (hi - lo), f))
            q[k] = min(found, key=lambda x: x[0])[1]
            d.qpos[fg["qadr"]] = q[k]
            mj.mj_kinematics(hand, d)
            tip_now = d.xpos[fg["links"][2]] + d.xmat[fg["links"][2]].reshape(3, 3) @ fg["tip"]
            misses[f] = round(float(np.linalg.norm(targets[-1] - tip_now)) * self.scale, 4)
        return q, misses

    def _finger_dls(self, fg: dict, d, jacp, targets, start, f: int = 2) -> tuple[float, np.ndarray]:
        """(3-point error, FINGER_W weighted; joints) of finger f's damped least squares to its link3, link4 and tip
        targets from `start`, within finger_range, with the DIP-PIP coupling row (FINGER_COUPLE) for fingers 2-5."""
        mj, hand = self.mj, self.hand
        lo, hi = finger_range(f, fg["range"])
        couple = f != 1
        d.qpos[fg["qadr"]] = np.clip(start, lo, hi)
        for _ in range(FINGER_ITERS):
            mj.mj_kinematics(hand, d)
            mj.mj_comPos(hand, d)  # mj_jac needs it
            points = [d.xpos[fg["links"][1]], d.xpos[fg["links"][2]], d.xpos[fg["links"][2]] + d.xmat[fg["links"][2]].reshape(3, 3) @ fg["tip"]]
            err = np.concatenate([wgt * (t - p) for wgt, t, p in zip(FINGER_W, targets, points)])
            if np.linalg.norm(err) < 1e-4:
                break
            rows = []
            for wgt, body_, point in zip(FINGER_W, [fg["links"][1], fg["links"][2], fg["links"][2]], points):
                mj.mj_jac(hand, d, jacp, None, point, body_)
                rows.append(wgt * jacp[:, fg["dadr"]].copy())
            if couple:  # DIP - FINGER_COUPLE x PIP toward 0
                qf = d.qpos[fg["qadr"]]
                rows.append(FINGER_COUPLE_W * np.array([[0.0, 0.0, -FINGER_COUPLE, 1.0]]))
                err = np.r_[err, -FINGER_COUPLE_W * (qf[3] - FINGER_COUPLE * qf[2])]
            jac = np.vstack(rows)
            step = jac.T @ np.linalg.solve(jac @ jac.T + 0.01 ** 2 * np.eye(len(jac)), err)
            d.qpos[fg["qadr"]] = np.clip(d.qpos[fg["qadr"]] + step, lo, hi)
        mj.mj_kinematics(hand, d)
        points = [d.xpos[fg["links"][1]], d.xpos[fg["links"][2]], d.xpos[fg["links"][2]] + d.xmat[fg["links"][2]].reshape(3, 3) @ fg["tip"]]
        return float(np.linalg.norm(np.concatenate([wgt * (t - p) for wgt, t, p in zip(FINGER_W, targets, points)]))), d.qpos[fg["qadr"]].copy()

    def _lean(self, lean: float) -> None:
        """The standing pose with the trunk (the root) leaned forward by `lean` rad about the hip-pitch axis and turned by
        self.yaw rad about the vertical through it (torso follow); the waist joints turn the legs back, so they stay
        planted, and the head turns back by the yaw (within its range) to keep looking ahead."""
        robot, d = self.robot, self.task.d
        d.qpos[:] = self.stand
        yaw = getattr(self, "yaw", 0.0)
        pitch_r = np.array([[math.cos(lean), 0.0, math.sin(lean)], [0.0, 1.0, 0.0], [-math.sin(lean), 0.0, math.cos(lean)]])
        yaw_r = np.array([[math.cos(yaw), -math.sin(yaw), 0.0], [math.sin(yaw), math.cos(yaw), 0.0], [0.0, 0.0, 1.0]])
        turn = yaw_r @ pitch_r
        d.qpos[robot.q0:robot.q0 + 3] = self.pivot + turn @ (self.stand[robot.q0:robot.q0 + 3] - self.pivot)
        quat = np.zeros(4)
        self.mj.mju_mat2Quat(quat, turn.ravel())
        d.qpos[robot.q0 + 3:robot.q0 + 7] = quat
        if self.waist is not None:  # legs planted: the waist undoes the trunk's turn and lean
            d.qpos[self.waist["yaw"]] = -yaw
            d.qpos[self.waist["pitch"]] = float(np.clip(-lean, *self.waist["pitch_range"]))

    def _overlap(self, side: str) -> float:
        """The deepest overlap (robot metres) between `side`'s elbow, forearm, wrist and hand links and any other part of
        the robot, with the robot posed as ik_data is (fingers open, gripper at rest), measured on the end-effector
        model's collision shapes (MuJoCo's own contact detection)."""
        mj, hand, hd = self.mj, self.hand, self.hand_d
        hd.qpos[:] = hand.qpos0
        hd.qpos[self.copy[0]] = self.task.ik_data.qpos[self.copy[1]]
        mj.mj_fwdPosition(hand, hd)
        mine, deepest = self.limb[side], 0.0
        for i in range(hd.ncon):
            c = hd.contact[i]
            if c.dist < 0 and (hand.geom_bodyid[c.geom1] in mine) != (hand.geom_bodyid[c.geom2] in mine):
                deepest = max(deepest, -float(c.dist))
        return deepest

    def _poses(self, data, bodies) -> list:
        return [r4(np.r_[self.rs.to_augur(data.xpos[b], 0.0), self.rs.quat_to_augur_xyzw(data.xquat[b])]) for b in bodies]

    def posture(self, lean: float, pitch_deg: float, roll_deg: float, yaw: float = 0.0) -> tuple[float, dict]:
        """The T2's trunk lean (rad) and its head on its own neck, for the worker's head pitch (deg down) and lean (rad):
        the trunk leans as the worker's does and the neck takes the worker's neck bend within the T2's range. How far the
        T2's head then points short of the glasses is reported (deg), roll too: the T2's neck has none. (Until 2026-11-19
        the trunk bowed by what the neck could not take, up to 50 deg.) Head links' poses as reach's bodies."""
        neck = math.radians(pitch_deg) - lean
        pitch = float(np.clip(neck, *self.neck_range))
        t2_lean = float(np.clip(lean, 0.0, math.radians(TRUNK_MAX_DEG)))  # the worker's lean only: no bow to match the view
        self.yaw = float(yaw)
        self._lean(t2_lean)
        ik = self.task.ik_data
        ik.qpos[:] = self.task.d.qpos
        head_yaw = float(np.clip(-self.yaw, *self.head_yaw_range))
        ik.qpos[self.robot.qadr(self.neck)] = [head_yaw, pitch]
        self.mj.mj_kinematics(self.task.m, ik)
        return t2_lean, {"lean_deg": round(math.degrees(t2_lean), 1), "yaw_deg": round(math.degrees(self.yaw), 1),
                         "q": [round(head_yaw, 4), round(pitch, 4)],
                         "pitch_short_deg": round(pitch_deg - math.degrees(t2_lean + pitch), 1), "roll_short_deg": round(roll_deg, 1),
                         "bodies": self._poses(ik, self.head_bodies), "kind": "estimated"}

    def _point(self, side: str, target) -> float:
        """The grasp point's least miss of `target` (robot metres) with any orientation: damped least squares on position
        only, from the arm in ik_data, which ends at the best arm seen (never worse than where it started)."""
        mj, m, ik, site = self.mj, self.task.m, self.task.ik_data, self.site[side]
        names = self.joint_names[side]
        qadr, dadr = self.robot.qadr(names), self.robot.dadr(names)
        lo, hi = m.jnt_range[[mj.mj_name2id(m, mj.mjtObj.mjOBJ_JOINT, n) for n in names]].T
        jacp, jacr = np.zeros((3, m.nv)), np.zeros((3, m.nv))
        best = (math.inf, None)
        for _ in range(60):
            mj.mj_kinematics(m, ik)
            mj.mj_comPos(m, ik)
            err = target - ik.site_xpos[site]
            if np.linalg.norm(err) < best[0]:
                best = (float(np.linalg.norm(err)), ik.qpos[qadr].copy())
            if best[0] < 1e-3:
                break
            mj.mj_jacSite(m, ik, jacp, jacr, site)
            jac = jacp[:, dadr]
            ik.qpos[qadr] = np.clip(ik.qpos[qadr] + jac.T @ np.linalg.solve(jac @ jac.T + 0.05 ** 2 * np.eye(3), err), lo, hi)
        ik.qpos[qadr] = best[1]
        mj.mj_kinematics(m, ik)
        return best[0]

    def _choose(self, side: str, target, axes_w, prev, axis_errors) -> tuple:
        """The IK answer to keep: (key, q, residual, miss, axis errors, overlap). Starts: the previous answer, standing,
        mid-range, then (only while every answer so far buries the limb in the body) standing and mid-range with the
        elbow swung out. An answer reaches when its site is within T2_REACH_OK_M and its limb overlaps the body by at
        most SELF_OVERLAP_OK_M; among those the least axis error plus T2_STEP_DEG_PER_RAD per rad of step from `prev`
        wins, else the least miss plus overlap. The previous answer is kept outright when it reaches with both axes
        within T2_KEEP_DEG."""
        robot, task, site = self.robot, self.task, self.site[side]
        ik, qadr = task.ik_data, robot.qadr(self.joint_names[side])
        out = self.out[side]
        # The previous answer is tried first as it is, only nudged onto the target (position DLS: the least change), then
        # re-solved from: solve_arm from a warm start can still land on another branch of the arm (measured on run
        # 20261113-230535: arm steps over 1 rad on 8.7 % of pairs while the hand moved a median 8 mm and 1.6 deg).
        seeds = [x for x in (prev, prev, self.rest[side], self.mid[side]) if x is not None]
        best, n = None, 0
        while n < len(seeds) + 2:
            if n >= len(seeds):  # elbow swung out: only when nothing so far is clear of the body
                if best is not None and best[0][0] == 0:
                    break
                seed = (self.rest[side] if n == len(seeds) else self.mid[side]) + out
            else:
                seed = seeds[n]
                if n and prev is not None and best[0][0] == 0 and max(best[4]) <= T2_KEEP_DEG:
                    break  # the warm start reaches, clear of the body, with the axes close enough: keep it
            nudge_only = prev is not None and n == 0
            n += 1
            if nudge_only:
                q, residual = np.asarray(prev, float), math.nan
            else:
                q, residual = self._solve(side, np.asarray(seed, float), target, axes_w)
            ik.qpos[:] = task.d.qpos
            ik.qpos[qadr] = q
            miss = self._point(side, target)
            if nudge_only:
                residual = miss  # no orientation solve: its pose error is its position miss
            errors = axis_errors(ik.site_xmat[site].reshape(3, 3))
            q = ik.qpos[qadr].copy()
            overlap = self._overlap(side)
            step = 0.0 if prev is None else T2_STEP_DEG_PER_RAD * float(np.linalg.norm(q - np.asarray(prev, float)))
            clear = overlap * self.scale <= SELF_OVERLAP_OK_M
            key = (0, 0.0, max(errors) + step) if miss * self.scale <= T2_REACH_OK_M and clear else                 (1, miss + overlap + T2_STEP_M_PER_RAD / self.scale * (step / T2_STEP_DEG_PER_RAD), 0.0)
            if best is None or key < best[0]:
                best = (key, q, residual, miss, errors, overlap)
        return best

    def _solve(self, side: str, seed, target, axes_w) -> tuple[np.ndarray, float]:
        """robot_task.Task.solve_arm from one start: it tries d's arm, the policy default and ik_last, all `seed` here."""
        task = self.task
        task.d.qpos[self.robot.qadr(self.joint_names[side])] = seed
        task.policy.default[task.arm[side][0]] = seed
        task.ik_last = {side: np.asarray(seed, float)}
        return self.solve(task, side, target, axes_w[:, 2], closing=axes_w[:, 1], closing_signed=self.tool == "hand")

    def palm_on_wrist(self, side: str, wrist_w, axes_w) -> np.ndarray:
        """The palm site target (worker metres) that puts this side's wrist roll joint on wrist_w with the palm's axes
        axes_w (T2_RETARGET "wrist")."""
        return np.asarray(wrist_w, float) + np.asarray(axes_w, float) @ self.site_from_wrist[side] * self.scale

    def reach(self, side: str, lean: float, palm_w, axes_w, human=None, prev=None, prev_hand=None) -> dict:
        """The T2's `side` arm with its palm site at palm_w (worker metres) and the palm's axes axes_w (palm_axes columns:
        X, Y palmar, Z distal; worker frame), its trunk leaned by `lean` rad, and its fingers following `human` (the
        worker's joint name -> worker-frame position; fingers). Position first, from each start (`prev`: the previous
        sample's arm, then standing, then mid-range): solve_arm's answer for the palm point with the palm's axes (the
        palmar axis signed; pose_error_m: its position miss), then the least change that puts the palm point on the
        target or nearest it (reach_error_m: that miss, worker metres), the axes as close as that leaves them
        (approach_error_deg: distal axis; closing_error_deg: palmar axis). The previous answer is kept outright when it
        reaches with both axes within T2_KEEP_DEG; otherwise an answer that reaches wins, the least axis error plus
        T2_STEP_DEG_PER_RAD per rad of step from `prev` first; else the least miss. Also the finger joints and each
        finger's tip miss, the arm's joint angles, the palm point and each T2_BODIES link's pose (Augur frame, as the
        dashboard's /robots GLB nodes: +X forward, +Y up, +Z right; robot metres, before the scale)."""
        robot, task, m, site = self.robot, self.task, self.task.m, self.site[side]
        self._lean(lean)
        axes_w = np.asarray(axes_w, float)
        target = np.asarray(palm_w, float) / self.scale
        ik, qadr = task.ik_data, robot.qadr(self.joint_names[side])
        deg = lambda c: math.degrees(math.acos(float(np.clip(c, -1, 1))))  # noqa: E731
        axis_errors = lambda frame: (deg(frame[:, 2] @ axes_w[:, 2]), deg(frame[:, 1] @ axes_w[:, 1]))  # noqa: E731
        _, q, residual, miss, errors, overlap = self._choose(side, target, axes_w, prev, axis_errors)
        ik.qpos[:] = task.d.qpos
        ik.qpos[qadr] = q
        self.mj.mj_kinematics(m, ik)
        grasp = ik.site_xpos[site].copy()
        # The fingers, in the palm frame of the worker's hand: the robot's own palm frame, so the arm's miss does not move them.
        local = {name: axes_w.T @ (np.asarray(p, float) - np.asarray(palm_w, float)) for name, p in (human or {}).items()}
        q_hand, misses = self.fingers(side, local, prev_hand)
        hd = self.hand_d
        hd.qpos[:] = self.hand.qpos0
        hd.qpos[self.copy[0]] = ik.qpos[self.copy[1]]
        hd.qpos[np.concatenate([self.palm[side]["fingers"][f]["qadr"] for f in range(1, 6)])] = q_hand
        self.mj.mj_kinematics(self.hand, hd)
        return {"q": r4(q), "hand_q": r4(q_hand), "finger_tip_miss_m": {str(f): v for f, v in misses.items()},
                "self_overlap_m": round(overlap * self.scale, 4),
                "reach_error_m": round(miss * self.scale, 4), "pose_error_m": round(residual * self.scale, 4),
                "approach_error_deg": round(errors[0], 1), "closing_error_deg": round(errors[1], 1),
                "grasp": r4(self.rs.to_augur(grasp, 0.0)), "bodies": self._poses(hd, self.bodies[side]), "kind": "estimated",
                "_axis_errors": axis_errors}

    def repose(self, side: str, lean: float, q, extra=None, target_w=None, axis_errors=None) -> dict:
        """The robot posed from given arm joints q (and `extra`: the hand's 20 finger joints, or the gripper's hinge angle),
        its trunk leaned by `lean` rad: the site point (grasp), each T2_BODIES link's pose, the limb's overlap with the
        body (self_overlap_m), given target_w (worker metres) the site's miss of it (reach_error_m), and given
        axis_errors (reach's measure) the approach and closing errors."""
        robot, task, m, site = self.robot, self.task, self.task.m, self.site[side]
        self._lean(lean)
        if self.tool == "gripper" and extra is not None:  # the grasp site at the pads' midpoint for that opening
            points = self.table[side][1]
            m.site_pos[site] = [np.interp(extra, self.q_grid, points[:, i]) for i in range(3)]
        ik = task.ik_data
        ik.qpos[:] = task.d.qpos
        ik.qpos[robot.qadr(self.joint_names[side])] = q
        self.mj.mj_kinematics(m, ik)
        grasp = ik.site_xpos[site].copy()
        out = {"self_overlap_m": round(self._overlap(side) * self.scale, 4)}  # poses hand_d itself: before the posing below
        if axis_errors is not None:
            errors = axis_errors(ik.site_xmat[site].reshape(3, 3))
            out.update(approach_error_deg=round(errors[0], 1), closing_error_deg=round(errors[1], 1))
        hd = self.hand_d
        hd.qpos[:] = self.hand.qpos0
        hd.qpos[self.copy[0]] = ik.qpos[self.copy[1]]
        if extra is not None:
            adr = np.concatenate([self.palm[side]["fingers"][f]["qadr"] for f in range(1, 6)]) if self.tool == "hand" else self.hinges[side]
            hd.qpos[adr] = extra
        self.mj.mj_kinematics(self.hand, hd)
        out.update(grasp=r4(self.rs.to_augur(grasp, 0.0)), bodies=self._poses(hd, self.bodies[side]))
        if target_w is not None:
            out["reach_error_m"] = round(float(np.linalg.norm(grasp - np.asarray(target_w, float) / self.scale)) * self.scale, 4)
        return out

    def write_glb(self, path: Path, budget: int = 30_000) -> None:
        """The hand's links (HAND_BODIES, both sides) as a glTF binary for the dashboard: one node per body, named like
        it, its meshes in the body's own frame (as robot_sim.web_glb's nodes), decimated to about `budget` triangles."""
        import open3d as o3d
        import trimesh

        mj, ys = self.mj, self.hand
        bodies = [b for side in self.bodies for b in self.bodies[side][len(T2_ARM):]]
        visual = [g for g in range(ys.ngeom) if ys.geom_bodyid[g] in bodies and ys.geom_type[g] == mj.mjtGeom.mjGEOM_MESH
                  and not (ys.geom_contype[g] or ys.geom_conaffinity[g])]
        total = sum(int(ys.mesh_facenum[ys.geom_dataid[g]]) for g in visual)
        scene = trimesh.Scene()
        for b in bodies:
            parts = []
            for g in (g for g in visual if ys.geom_bodyid[g] == b):
                k = ys.geom_dataid[g]
                v = ys.mesh_vert[ys.mesh_vertadr[k]:ys.mesh_vertadr[k] + ys.mesh_vertnum[k]].astype(float)
                f = ys.mesh_face[ys.mesh_faceadr[k]:ys.mesh_faceadr[k] + ys.mesh_facenum[k]]
                target = max(int(budget * len(f) / total), 60)
                if len(f) > target:
                    o = o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(v), o3d.utility.Vector3iVector(f))
                    o = o.simplify_quadric_decimation(target)
                    v, f = np.asarray(o.vertices), np.asarray(o.triangles)
                rot = np.zeros(9)
                mj.mju_quat2Mat(rot, ys.geom_quat[g])
                part = trimesh.Trimesh(v @ rot.reshape(3, 3).T + ys.geom_pos[g], f, process=False)
                part.visual = trimesh.visual.ColorVisuals(part, vertex_colors=np.tile((np.clip(ys.geom_rgba[g], 0, 1) * 255).astype(np.uint8), (len(v), 1)))
                parts.append(part)
            name = mj.mj_id2name(ys, mj.mjtObj.mjOBJ_BODY, b)
            scene.add_geometry(trimesh.util.concatenate(parts), node_name=name, geom_name=f"{name}-mesh")
        path.parent.mkdir(parents=True, exist_ok=True)
        scene.export(path)


def smooth_arms(samples: list[dict], solvers: dict) -> list[float]:
    """Smooth each side's robot joint answers (samples[].<side>.<key>, key -> its T2Arms) in time and re-pose the robot
    from them, in place. A run is a stretch of samples with an answer, at most ARM_RUN_GAP_S apart and no joint stepping
    more than ARM_BRANCH_RAD (a change of IK branch is kept, not blended). Arm joints are smoothed with a centred Gaussian
    of ARM_SMOOTH_S, finger joints or the gripper's hinge with FINGER_SMOOTH_S; reach_error_m, the axis errors and
    self_overlap_m are measured again from the smoothed pose, and where smoothing would leave the target beyond both the
    solved miss and T2_REACH_OK_M, or bury the limb deeper than both the solved answer and SELF_OVERLAP_OK_M, the solved
    answer stays (smoothed: false). finger_tip_miss_m stays the solved fingers' miss. Returns the largest arm joint step between a side's answers <= 0.25 s apart, after smoothing."""
    steps = []
    for key, arms in solvers.items():
        if arms is None:
            continue
        extra_key = "hand_q" if arms.tool == "hand" else "grip_q"
        for side in ("left", "right"):
            runs, run, prev = [], [], None
            for i, x in enumerate(samples):
                a = x[side].get(key) if x[side] else None
                if a is None:
                    runs.append(run)
                    run, prev = [], None
                    continue
                if prev is not None and (x["t"] - samples[run[-1]]["t"] > ARM_RUN_GAP_S
                                         or np.abs(np.subtract(a["q"], prev)).max() > ARM_BRANCH_RAD):
                    runs.append(run)
                    run = []
                run.append(i)
                prev = a["q"]
            runs.append(run)
            for run in (r for r in runs if len(r) >= 3):
                t = np.array([samples[i]["t"] for i in run])
                answers = [samples[i][side][key] for i in run]
                w_arm = np.exp(-0.5 * ((t[:, None] - t[None, :]) / ARM_SMOOTH_S) ** 2)
                w_arm /= w_arm.sum(axis=1, keepdims=True)
                w_ext = np.exp(-0.5 * ((t[:, None] - t[None, :]) / FINGER_SMOOTH_S) ** 2)
                w_ext /= w_ext.sum(axis=1, keepdims=True)
                q = w_arm @ np.array([a["q"] for a in answers], float)
                extra = np.array([np.atleast_1d(a[extra_key]) for a in answers], float)
                extra = w_ext @ extra
                for n, (i, a) in enumerate(zip(run, answers)):
                    lean = math.radians(samples[i]["t2_head"]["lean_deg"]) if samples[i].get("t2_head") else 0.0
                    arms.yaw = math.radians(samples[i]["t2_head"].get("yaw_deg", 0.0)) if samples[i].get("t2_head") else 0.0
                    e = extra[n] if arms.tool == "hand" else float(extra[n][0])
                    posed = arms.repose(side, lean, q[n], e, a.get("_target"), a.get("_axis_errors"))
                    if (a.get("_target") is not None and posed["reach_error_m"] > max(a["reach_error_m"], T2_REACH_OK_M))                             or posed["self_overlap_m"] > max(a["self_overlap_m"], SELF_OVERLAP_OK_M):
                        a["smoothed"] = False  # smoothing would lose the target or bury the limb here: the solved answer stays
                        continue
                    if "body_penetration_m" in a:  # GPU solver answers: keep its wider guarantee (whole arm, fingers as posed)
                        import t2_arm_gpu

                        if t2_arm_gpu.body_penetration(arms, side) > max(a["body_penetration_m"], SELF_OVERLAP_OK_M):
                            a["smoothed"] = False
                            continue
                    a.update(posed, q=r4(q[n]), smoothed=True)
                    a[extra_key] = r4(e) if arms.tool == "hand" else round(e, 4)
            if key == "t2":
                last = None
                for x in samples:
                    a = x[side].get(key) if x[side] else None
                    if a is not None and last is not None and x["t"] - last[0] <= 0.25:
                        steps.append(float(np.abs(np.subtract(a["q"], last[1])).max()))
                    last = (x["t"], a["q"]) if a is not None else None
    return steps


def head_pose(up, body: dict, neck_share: float = NECK_SHARE) -> tuple[np.ndarray, np.ndarray]:
    """(torso -> cam axes, eye in the torso frame) for a cam-frame "up", as mentra_arm.solve places the head."""
    a = ma.torso_axes(np.asarray(up, float))
    return a, ma.scaled_rotation(a.T @ mr.CAM_TO_ROS.T, neck_share) @ body["eye_upright"]


def fingers(uv, conf, k, r, t, mirror: bool, scale: float) -> tuple[dict, dict]:
    """Palm joints from the fitted canonical palm, then each finger lifted on its image rays at its bone
    lengths (mentra_retarget.chain_options / violation). A finger that is low confidence, implausible or
    depth-ambiguous is left out ({name: reason}), never guessed."""
    sign = np.array([-1.0 if mirror else 1.0, 1.0, 1.0])
    p3 = {n: r @ c + t for n, c in zip(mr.PALM, mr.canon(mirror, scale))}
    missing = {}
    for name, (names, lengths) in FINGERS.items():
        idx = [J[n] for n in names[1:]]
        if np.isnan(uv[idx]).any() or conf[idx].min() < mr.MIN_JOINT_CONF:
            missing[name] = "low_confidence"
            continue
        if name == "thumb":
            first = r @ (mr.THUMB_REST * sign)
            axis = np.cross(first, r @ (mr.THUMB_FLEX * sign))
        else:
            c = mr.CANON_PALM[mr.PALM.index(names[0])] * sign
            first, axis = r @ (c / np.linalg.norm(c)), r[:, 0].copy()
        axis /= np.linalg.norm(axis)
        scored = sorted(((mr.violation(p3[names[0]], pts, first, LIMITS[name], axis, name != "thumb"), pts, s)
                         for pts, s in mr.chain_options(uv[idx], k, p3[names[0]], [x * scale for x in lengths])),
                        key=lambda o: o[0])
        if not scored or scored[0][0] > mr.FINGER_MAX_COST_DEG or scored[0][2] > mr.STRETCH_MAX:
            missing[name] = "implausible"
            continue
        tips = np.array([o[1][-1] for o in scored if o[0] <= scored[0][0] + mr.FINGER_TIE_DEG])
        if np.linalg.norm(tips - tips[0], axis=1).max() > mr.TIP_GAP_M:
            missing[name] = "depth_ambiguous"
            continue
        p3.update(zip(names[1:], scored[0][1]))
    return p3, missing


def project(points_cam: np.ndarray, k, dist) -> np.ndarray:
    return cv2.projectPoints(points_cam.reshape(-1, 1, 3), np.zeros(3), np.zeros(3), k, dist)[0][:, 0]


def process(root: Path, out: Path, height: float = ma.DEFAULT_HEIGHT_M, hfov_deg: float | None = None,
            hand_scale: float = 1.0, hand_scale_source: str = "default 1.0 (canonical adult hand: not measured)",
            capture_id: str | None = None, photo_root: str | None = None, level_head: bool = False,
            neck_max_deg: float = NECK_MAX_DEG, robot: bool = True, hands: Path | None = None,
            neck_share: float = NECK_SHARE, arm_solver: str = "cpu") -> dict:
    """arm_solver: "cpu" (T2Arms.reach per sample) or "gpu" (local/t2_arm_gpu.py: all samples of a side at once,
    on the GPU when its slot is free, answers measured by T2Arms on the CPU)."""
    if arm_solver not in ("cpu", "gpu"):
        raise ValueError(f"arm_solver {arm_solver!r}: cpu or gpu")
    batch = {"t2": [], "t2_gripper": []}  # gpu: (request, answer dict filled in after the loop)
    manifest = json.loads((root / "manifest.json").read_text()) if (root / "manifest.json").is_file() else {}
    frames, records, size, sides, side_evidence = ma.load_run(root)
    tracker, clock = None, []  # clock: where each video file starts on the stills' clock, and from what
    if hands:  # the video's own hands (hand_tracks.py) in place of the phone's: one record per picture
        tracker, records = ht.load(hands)
        records.sort(key=lambda r: r["frameId"])
        # Time: each picture's own time in its video file, plus where that file starts on the stills' clock (the median
        # over the stills inside it). Not mentra_retarget.clock, which spreads pictures evenly between whole-second
        # stamps and so loses the stream's stalls. A segment with no still starts where the last one left off; none starts
        # before the last one ended (whole-second stamps can put a median a little early), so time never runs backwards.
        still_t, start, end = {f["frameId"]: f["t"] for f in frames if "t" in f}, 0.0, None
        for si in sorted({r["picture"][0] for r in records}):
            mine = [r for r in records if r["picture"][0] == si]
            offsets = [still_t[r["frameId"]] - r["picture"][1] for r in mine if r["frameId"] in still_t]
            start = float(np.median(offsets)) if offsets else start
            clamped = end is not None and start + mine[0]["picture"][1] < end
            if clamped:
                start = end - mine[0]["picture"][1]
            for r in mine:
                r["t"] = start + r["picture"][1]
            clock.append({"video": si, "start_s": round(start, 3), "from": f"{len(offsets)} stills" if offsets else "after the previous video",
                          "moved_to_previous_end": clamped})
            end = mine[-1]["t"] + 1 / mr.STREAM_FPS
            start = end
        sides, side_evidence = mr.track_sides(records, *size, 0.4)
    if not records and (manifest.get("import") or {}).get("kind") == "video_only":  # local/mentra_from_video.py's runs
        raise SystemExit(f"{root}: a video-only run has no phone hand records; its hands come only from the video tracker "
                         "(--hands), which did not run or failed: no empty twin")
    raw = [[mr.joints(h) for h in r.get("hands") or []] for r in records]  # photo pixels, before undistortion
    device = manifest.get("device")
    if hfov_deg:
        k, dist = mr.fov_k(*size, hfov_deg), None
        lens = {"kind": "assumed", "model": "pinhole", "hfov_deg": hfov_deg, "source": "--hfov (no calibration)"}
    else:
        mr.undistort(records)  # joints onto the pinhole lens_k() image; raw pixels kept above
        k, dist = mr.lens_k(), np.array(mr.LENS["dist"])
        same = device and device in mr.LENS["source"]
        lens = {"kind": "estimated" if same else "assumed", "model": "opencv (k1 k2 p1 p2)", "dist": mr.LENS["dist"],
                "source": mr.LENS["source"] + ("" if same else f"; this run's device is {device!r}: lens not solved for it")}
    lens.update(k=np.round(k, 3).tolist(), image_size=list(size),
                hfov_deg=round(math.degrees(2 * math.atan(size[0] / 2 / k[0, 0])), 2))

    body = ma.body_model(height)
    lift = np.array([0.0, 0.0, ma.SHOULDER_H * height])  # torso (neck pivot) -> worker (floor), standing upright
    hip, neck_len = np.array([0.0, 0.0, HIP_H * height]), (ma.SHOULDER_H - HIP_H) * height  # trunk pivot, hips to neck
    t2, t2_note, glb, glb_note = None, "--no-robot" if not robot else None, None, None
    if robot:
        try:
            t2 = T2Arms(lift[2])
        except Exception as error:  # no MuJoCo or robot models here: the twin keeps the human arm chain only
            t2_note = f"{type(error).__name__}: {error}"[:300]
    t2g, glb_g, gripper_note = None, None, None
    if t2:
        try:  # the same arm with YS grippers, for the gripper style (samples[].<side>.t2_gripper)
            t2g = T2Arms(lift[2], tool="gripper")
            t2g.write_glb(out / YS_GLB)
            glb_g = YS_GLB
        except Exception as error:
            gripper_note = f"{type(error).__name__}: {error}"[:300]
    if t2:
        try:  # the hand's meshes for the dashboard; without them it still draws the T2's arms
            t2.write_glb(out / HAND_GLB)
            glb = HAND_GLB
        except Exception as error:
            glb_note = f"{type(error).__name__}: {error}"[:300]
    # Pictures to read gravity from: the video's picture of every hand sample when the run has video, plus the JPEGs
    # outside it; the JPEGs alone otherwise. video_at keeps where each sample's picture is, for the viewer.
    video_skipped = []
    video, video_at, gravity = load_video(root, frames, video_skipped), {}, []
    if tracker and [s["frame_id"] for s in tracker["video"]] != [s["frame_id"] for s in video]:
        raise SystemExit(f"{hands}: its pictures are numbered from {[s['frame_id'] for s in tracker['video']]}, this run's video from "
                         f"{[s['frame_id'] for s in video]}: detect the hands again")
    tracked, tracked_counts = ht.assemble(records, raw, sides, k, hand_scale) if tracker else ({}, None)
    rescale = tracked_counts.pop("rescale", None) if tracked_counts else None
    off_counts = tracked_counts.pop("off_picture", None) if tracked_counts else None
    cues = {}  # (frameId, side): the forearm's direction in the picture (forearm_cue), tracked hands only
    for fid, picture, pts, si in video_frames(video, {r["frameId"] for r in records}):
        video_at[fid] = (si, pts)
        if not level_head:
            wrists = [tracked[(fid, sd)]["wrist"] for sd in ("left", "right")
                      if VP_HANDS_CHECK and (tracked.get((fid, sd)) or {}).get("kind") == "tracked"]
            gravity.append(photo_row(fid, cv2.cvtColor(picture, cv2.COLOR_BGR2GRAY), k, dist, "video", wrists,
                                     (ma.EYE_H - ma.SHOULDER_H) * height))
        mask = None
        for side in ("left", "right"):
            th = tracked.get((fid, side))
            if th and th["kind"] == "tracked" and th.get("raw"):
                mask = fc.skin(picture) if mask is None else mask
                got = fc.direction(picture, *th["raw"], mask=mask)
                if got:
                    cues[(fid, side)] = got
    if not level_head:
        in_video = lambda fid: any(seg["frame_id"] <= fid < seg["frame_id"] + seg["frames"] for seg in video)  # noqa: E731
        gravity += [photo_row(f["frameId"], cv2.imread(str(f["path"]), cv2.IMREAD_GRAYSCALE), k, dist, "jpeg")
                    for f in frames if not in_video(f["frameId"])]
        gravity = neighbour_check(sorted(gravity, key=lambda g: g["frame_id"]))
    kept = [g for g in gravity if g["accepted"]]
    # Each picture's gravity is noisy (per 40 ms: median 1.5 deg, p90 9.5 deg on run 20261113-230535, far more than a head
    # turns), so a kept picture's "down" is the inlier-weighted mean of the kept ones within a centred Gaussian of
    # HEAD_SMOOTH_FRAMES stream frames of picture time, so never across a stream stall (raw kept as down_raw). Sparse
    # JPEG-only runs have no neighbours that close: unchanged.
    if kept:
        time_of = {r["frameId"]: r["t"] for r in records if "t" in r}
        ts = np.array([time_of.get(g["frame_id"], g["frame_id"] / mr.STREAM_FPS) for g in kept], float)
        down = np.array([g["down"] for g in kept], float)
        w = np.exp(-0.5 * ((ts[:, None] - ts[None, :]) * mr.STREAM_FPS / HEAD_SMOOTH_FRAMES) ** 2) * np.array([g["inliers"] for g in kept], float)[None, :]
        smooth = w @ down
        smooth /= np.linalg.norm(smooth, axis=1, keepdims=True)
        for g, d in zip(kept, smooth):
            g["down_raw"], g["down"] = g["down"], d
    for g in kept:  # pitch and roll as the samples use them (smoothed); summary.head's statistics stay those of the raw pictures
        g["pitch_smoothed_deg"], g["roll_smoothed_deg"] = (round(float(x), 2) for x in angles(g["down"]))
    ids, inliers = [g["frame_id"] for g in kept], {g["frame_id"]: g["inliers"] for g in kept}
    c2ws = []
    for g in kept:
        m = np.eye(4)
        m[:3, :3] = TO_WORLD @ ma.torso_axes(-g["down"]).T
        c2ws.append(m)

    def head_for(frame_id) -> tuple[np.ndarray, dict]:
        """(cam-frame up, head fields) at a stream frame: slerp between kept photos, else the nearest one within
        ~0.5 s, else level (assumed)."""
        h = mr.head_at(ids, c2ws, frame_id) if ids else None
        if h is None and ids:
            j = min(range(len(ids)), key=lambda j: abs(ids[j] - frame_id))
            if abs(ids[j] - frame_id) <= mr.WORLD_MAX_FRAMES:
                h = {"c2w": c2ws[j], "between": (ids[j], ids[j]), "near": abs(ids[j] - frame_id)}
        if h is None:
            return np.array([0.0, -1.0, 0.0]), {"kind": "assumed", "pitch_deg": 0.0, "roll_deg": 0.0,
                                                "source": "level (--level-head)" if level_head else "level: no kept photo close enough"}
        up = h["c2w"][:3, :3].T @ [0.0, 1.0, 0.0]
        return up, {"kind": "estimated", **dict(zip(("pitch_deg", "roll_deg"), angles(-up))), "source": "photo vertical vanishing point",
                    "photos": list(h["between"]), "inliers": [inliers[f] for f in h["between"]], "near_frames": round(float(h["near"]), 1)}

    t0 = records[0]["t"] if records else 0.0
    by_time = sorted(frames, key=lambda f: f["t"])
    samples, rejections, missing_fingers, palm_rms, conf2d = [], Counter(), Counter(), [], []
    reproj = {True: [], False: []}  # per joint px: palm (the PnP fit) / fingers
    placed_t, reach = {"left": [], "right": []}, Counter()
    t2g_prev = {}  # per side (t, joint angles) of the last gripper arm
    follow = {"yaw": 0.0, "lean": 0.0, "t": None}  # torso follow, eased from record to record (TORSO_*)
    arm_len = body["upper_arm_m"] + body["forearm_m"]
    t2_prev, t2_steps = {}, []  # per side (t, joint angles) of the last T2 arm; max joint step between samples <= 0.25 s apart
    # The trunk's lean per record (estimate_leans): from the head's pitch, and where tracked hands are seen from where
    # they land relative to the body and from the forearm in the picture (cues).
    heads, seen, cue_planes = [head_for(r["frameId"]) for r in records], [], {}
    for r in records:
        hs = []
        for side in ("left", "right"):
            th = tracked.get((r["frameId"], side))
            if not th or th["kind"] != "tracked":
                continue
            plane = None
            if (r["frameId"], side) in cues:  # the picture's pixels onto the pinhole k, then the forearm's plane
                d2, w_px, _ = cues[(r["frameId"], side)]
                pts = np.array([w_px, w_px + 30.0 * d2], float)
                if dist is not None:
                    pts = cv2.undistortPoints(pts.reshape(-1, 1, 2), k, dist, P=k)[:, 0]
                plane = cue_planes[(r["frameId"], side)] = fc.plane_cam(k, pts[0], (pts[1] - pts[0]) / np.linalg.norm(pts[1] - pts[0]))
            hs.append({"side": side, "wrist_cam": th["wrist"], "cue": plane})
        seen.append(hs)
    leans, twists, lean_evidence = estimate_leans([r["t"] for r in records], [u for u, _ in heads], seen, body, neck_max_deg, neck_share)
    # Hands beyond their own arm are pulled in along the rays (PULL_MIN), then the posture is estimated again from them
    # and the pull repeated at that posture (the final one: every hand within reach of the posture the samples use,
    # except where PULL_MIN stops it).
    pulled = {}  # (frameId, side): the product of the factors
    for rnd in range(2):
        for i, r in enumerate(records):
            for side in ("left", "right"):
                th = tracked.get((r["frameId"], side))
                if not th:
                    continue
                f = pull_factor(th["wrist"], side, heads[i][0], float(leans[i]), float(twists[i]), body, neck_share,
                                PULL_MIN / pulled.get((r["frameId"], side), 1.0))  # both rounds together at most PULL_MIN
                if f < 1.0:
                    th.update(wrist=th["wrist"] * f, joints=np.asarray(th["joints"], float) * f)
                    pulled[(r["frameId"], side)] = pulled.get((r["frameId"], side), 1.0) * f
            for h in seen[i]:
                h["wrist_cam"] = tracked[(r["frameId"], h["side"])]["wrist"]
        if rnd == 0 and pulled:
            leans, twists, lean_evidence = estimate_leans([r["t"] for r in records], [u for u, _ in heads], seen, body, neck_max_deg, neck_share)
        elif rnd == 0:
            break
    for i, record in enumerate(records):
        up, head = heads[i]
        lean, trunk_up = trunk_pose(up, neck_max_deg, float(leans[i]))
        a, eye = head_pose(trunk_up, body, neck_share)  # trunk -> cam axes; eye in the trunk frame (mentra_arm's torso frame, leaned)
        bend = np.array([[math.cos(lean), 0.0, math.sin(lean)], [0.0, 1.0, 0.0], [-math.sin(lean), 0.0, math.cos(lean)]])
        place = lambda p, bend=bend: hip + bend @ (np.asarray(p, float) + [0.0, 0.0, neck_len])  # trunk frame -> worker  # noqa: E731
        r_cam, eye = bend @ a.T, place(eye)  # cam -> worker
        head.update(p=r4(eye), q=r4(le.quat_xyzw(r_cam)))
        to_w = lambda p, r_cam=r_cam, eye=eye: r_cam @ p + eye  # noqa: E731
        torso = {"lean_deg": round(math.degrees(lean), 1), "neck_deg": round(head["pitch_deg"] - math.degrees(lean), 1),
                 "twist_deg": round(math.degrees(float(twists[i])), 1), **lean_evidence[i]}
        body_i = {**body, "shoulder": turned(body["shoulder"], float(twists[i]))}  # the trunk turned against the head
        photo = min(by_time, key=lambda f: abs(f["t"] - record["t"])) if by_time else None
        if record["frameId"] in video_at:  # the exact picture the hand joints came from
            si, pts = video_at[record["frameId"]]
            photo = {"frame_id": record["frameId"], "video": si, "t_s": round(pts, 4), "dt_s": 0.0}
        elif photo:
            photo = {"frame_id": photo["frameId"], "file": str(photo.get("file") or Path(photo["path"]).relative_to(root).as_posix()),
                     "dt_s": round(abs(photo["t"] - record["t"]), 3)}
        sample = {"t": round(record["t"] - t0, 3), "frame_id": record["frameId"], "photo": photo,
                  "head": head, "torso": torso, "left": None, "right": None}
        if t2:
            t2_lean, sample["t2_head"] = t2.posture(max(lean, follow["lean"]), head["pitch_deg"], head["roll_deg"], follow["yaw"])
            if t2g:
                t2g.yaw = t2.yaw
            record_targets = []
        hands_here = record.get("hands") or []
        named = [sides.get((i, j)) for j in range(len(hands_here))]
        dup = Counter(x["side"] for x in named if x)
        if tracker:  # placed, smoothed and gap-filled beforehand (hand_tracks.assemble): at most one hand a side
            todo = [(None, None, {"side": side, "track": tracked[(record["frameId"], side)].get("track")})
                    for side in ("left", "right") if (record["frameId"], side) in tracked]
        else:
            todo = [(j, hand, ns) for j, (hand, ns) in enumerate(zip(hands_here, named))]
        for j, hand, ns in todo:
            side = ns and ns["side"]
            if side is None or dup[side] > 1 and not tracker:
                rejections["no_joints" if side is None else "duplicate_side"] += 1
                continue
            mirror, th = side == "left", tracked.get((record["frameId"], side))
            if th:
                fit = {"t": th["wrist"], "rot": th["rot"], "confidence": th.get("score"), "reproj_px": th.get("reproj_px")}
                p3, missing, elbow_px = dict(zip(le.HAND_JOINTS, th["joints"])), {}, None
                raw_uv, raw_conf = th["raw"] if th.get("raw") else (np.full((21, 2), np.nan), np.zeros(21))
            else:
                fit = ma.wrist_fit(hand, k, hand_scale, mirror)
                if not fit["valid"]:
                    rejections[fit["reason"]] += 1
                    continue
                elbow_px, _ = ma.arm_elbow(record, hand)
                uv, conf = mr.joints(hand)
                p3, missing = fingers(uv, conf, k, fit["rot"], fit["t"], mirror, hand_scale)
                raw_uv, raw_conf = raw[i][j]
            forearm = (np.asarray(p3["middleMCP"]) - np.asarray(p3["wrist"])) if "middleMCP" in p3 else None
            sol = ma.solve(fit["t"], side, trunk_up, body_i, k, elbow_px, neck_share, forearm_cam=forearm)
            observed = not th or th["kind"] == "tracked"  # not interpolated or predicted: those are kept out of the stats below
            if observed:
                reach[sol["reach"]] += 1
            missing_fingers.update(missing.values())
            names = [n for n in le.HAND_JOINTS if n in p3]
            proj = project(np.array([p3[n] for n in names]), k, dist)
            seen = [m for m, n in enumerate(names) if raw_conf[J[n]] >= mr.MIN_JOINT_CONF]
            for m in seen:
                reproj[names[m] in mr.PALM].append(float(np.linalg.norm(proj[m] - raw_uv[J[names[m]]])))
            if fit["reproj_px"] is not None:
                palm_rms.append(fit["reproj_px"])
            conf2d += [float(c) for c in raw_conf if c > 0]
            if observed:
                placed_t[side].append(record["t"] - t0)
            claw = claw_of(p3, fit["rot"], r_cam, to_w)
            t2_arm = None
            if t2 and "middleMCP" in p3:  # the robot's palm on the worker's, its fingers on the worker's fingers
                distal = r_cam @ (p3["middleMCP"] - p3["wrist"])
                distal /= np.linalg.norm(distal)
                palmar = r_cam @ fit["rot"][:, 2]  # the palm frame's z: where the fingers curl (checked on real hands)
                palmar = palmar - (palmar @ distal) * distal
                palmar /= np.linalg.norm(palmar)
                axes = np.column_stack([np.cross(palmar, distal), palmar, distal])
                # A target from a wrist beyond the wearer's own arm is marked: it may be a misplaced hand, not a far one.
                last = t2_prev.get(side)
                near = last is not None and record["t"] - last[0] <= T2_PREV_S
                palm_t = (t2.palm_on_wrist(side, to_w(p3["wrist"]), axes) if T2_RETARGET == "wrist" and "wrist" in p3
                          else np.asarray(to_w(p3["middleMCP"]), float))
                shift = palm_t - np.asarray(to_w(p3["middleMCP"]), float)  # the fingers move with the palm
                human = {n: np.asarray(to_w(v), float) + shift for n, v in p3.items()}
                record_targets.append(np.asarray(to_w(p3["middleMCP"]), float))  # torso follow: the worker's hand, as before
                if arm_solver == "gpu":  # solved after the loop, all samples at once (t2_arm filled in place)
                    t2_arm = {}
                    plane = cue_planes.get((record["frameId"], side))  # the forearm seen: its plane through the camera
                    batch["t2"].append(({"side": side, "t": record["t"], "rec": i, "lean": t2_lean, "yaw": t2.yaw, "target_w": palm_t,
                                         "worker_arm": [place(sol["torso"]["shoulder"]), place(sol["torso"]["elbow"]), np.asarray(to_w(fit["t"]), float)], "elbow_source": sol["elbow_source"],
                                         "axes_w": axes, "human": human, "source": th["kind"] if th else "phone",
                                         **({"off_picture": True} if th and th["kind"] == "tracked" and th.get("off_picture") else {}),
                                         **({"forearm": {"normal_w": r_cam @ plane[0], "side_w": r_cam @ plane[1], "eye_w": eye}} if plane else {})},
                                        t2_arm))
                else:
                    t2_arm = t2.reach(side, t2_lean, palm_t, axes, human,
                                      prev=last[1] if near else None, prev_hand=last[2] if near else None)
                    if last is not None and record["t"] - last[0] <= 0.25:
                        t2_steps.append(float(np.abs(np.subtract(t2_arm["q"], last[1])).max()))
                    t2_prev[side] = (record["t"], t2_arm["q"], t2_arm["hand_q"])
                t2_arm.update({"target": "palm", "kind": "estimated" if sol["reach_ok"] else "estimated_invalid_reach",
                               "_target": palm_t})
            t2_grip = None
            if t2g:  # the gripper style: the claw target, or without the thumb and index tips one posed from the palm, half open
                if claw:
                    grip, gaxes, _ = mr.gripper(p3, fit["rot"])
                    grip, gaxes, opening = to_w(grip), r_cam @ gaxes, claw["open_0_1"]
                else:
                    palm_w = r_cam @ fit["rot"]
                    gy, gz = -palm_w[:, 2], palm_w[:, 1]
                    grip, gaxes, opening = to_w(p3["middleMCP"]) + 0.03 * gz, np.column_stack([np.cross(gy, gz), gy, gz]), 0.5
                if arm_solver == "gpu":
                    t2_grip = {}
                    batch["t2_gripper"].append(({"side": side, "t": record["t"], "rec": i, "lean": t2_lean, "yaw": t2g.yaw, "target_w": grip,
                                                 "worker_arm": [place(sol["torso"]["shoulder"]), place(sol["torso"]["elbow"]), np.asarray(to_w(fit["t"]), float)], "elbow_source": sol["elbow_source"],
                                                 "axes_w": gaxes, "open_0_1": opening, "source": th["kind"] if th else "phone",
                                                 **({"off_picture": True} if th and th["kind"] == "tracked" and th.get("off_picture") else {})}, t2_grip))
                else:
                    lastg = t2g_prev.get(side)
                    t2_grip = t2g.reach_gripper(side, t2_lean, grip, gaxes, opening,
                                                prev=lastg[1] if lastg is not None and record["t"] - lastg[0] <= T2_PREV_S else None)
                    t2g_prev[side] = (record["t"], t2_grip["q"])
                t2_grip.update({"target": "claw" if claw else "palm", "kind": "estimated" if sol["reach_ok"] else "estimated_invalid_reach",
                                "_target": np.asarray(grip, float)})
            sample[side] = {
                "shoulder": r4(place(sol["torso"]["shoulder"])), "elbow": r4(place(sol["torso"]["elbow"])),
                "wrist": r4(to_w(fit["t"])), "wrist_q": r4(le.quat_xyzw(r_cam @ fit["rot"])),
                "joints": [r4(to_w(p3[n])) if n in p3 else None for n in le.HAND_JOINTS],
                "joints_2d": [None if np.isnan(raw_uv[m]).any() else [round(float(raw_uv[m, 0]), 1), round(float(raw_uv[m, 1]), 1),
                                                                    round(float(raw_conf[m]), 2)] for m in range(21)],
                "wrist_cam": r4(fit["t"]), "joints_cam": [r4(p3[n]) if n in p3 else None for n in le.HAND_JOINTS],
                "source": th["kind"] if th else "phone", **({"model": th["model"]} if th and th.get("model") else {}),
                **({"relabelled": th["relabelled"], "range_shift_m": th["range_shift_m"], "off_picture": th.get("off_picture", False),
                    "palm_out": th.get("palm_out"), "confidence_model": th.get("score_model")} if th and th["kind"] == "tracked" else {}),
                "confidence": fit["confidence"], "palm_reproj_px": fit["reproj_px"], "track": ns["track"],
                "elbow_source": sol["elbow_source"], "reach_ok": sol["reach_ok"],
                "forearm_2d": ([*r4(cues[(record["frameId"], side)][0]), cues[(record["frameId"], side)][2]]
                               if (record["frameId"], side) in cues else None), "fingers_missing": missing or None, "claw": claw, "t2": t2_arm, "t2_gripper": t2_grip,
                "kind": {"joints_2d": "measured", "confidence": "measured", "wrist": "estimated", "wrist_q": "estimated",
                         "joints": "estimated", "elbow": "estimated" if sol["reach_ok"] else "estimated_invalid_reach",
                         "shoulder": "assumed"},
            }
            if th:  # a model's hand: its fingers are the model's learned shape (no per-finger gate); an interpolated one has no 2D
                between = th["kind"] != "tracked"  # interpolated across a short gap, or predicted through a longer one
                filled = th["kind"] + ("" if sol["reach_ok"] else "_invalid_reach")
                sample[side]["kind"].update({"joints_2d": "none", "confidence": "none", "wrist": th["kind"], "wrist_q": th["kind"],
                                             "joints": th["kind"], "elbow": filled} if between else {"joints": "estimated_model_shape"})
                if th.get("rescaled_by"):
                    sample[side]["rescaled_by"] = th["rescaled_by"]
                if (record["frameId"], side) in pulled:  # beyond its own arm: pulled in along the rays (PULL_MIN)
                    sample[side]["depth_pulled_by"] = round(pulled[(record["frameId"], side)], 3)
                if th["kind"] == "predicted":
                    sample[side].update(predicted_how=th["how"], predicted_s=th["predicted_s"])
                if claw:
                    claw["kind"] = th["kind"] if between else "estimated_model_shape"
                for key in ("t2", "t2_gripper"):
                    if between and sample[side].get(key):
                        sample[side][key]["kind"] = filled
        if t2 and record_targets:  # torso follow: toward where this record's hands are, eased (TORSO_TAU_S)
            mean = np.mean(record_targets, axis=0)  # worker frame (REP-103), origin under the neck pivot
            want_yaw = float(np.clip(TORSO_FOLLOW * math.atan2(mean[1], max(mean[0], 0.05)), *np.radians([-TORSO_YAW_MAX_DEG, TORSO_YAW_MAX_DEG])))
            torso_len = (ma.SHOULDER_H - HIP_H) * height
            excess = max(float(np.hypot(*(np.max([t[:2] for t in record_targets], axis=0)))) - TORSO_EASY_REACH * arm_len, 0.0)
            want_lean = math.asin(min(excess / torso_len, math.sin(math.radians(TORSO_LEAN_MAX_DEG))))
            dt = record["t"] - follow["t"] if follow["t"] is not None else 1.0
            ease = 1.0 - math.exp(-max(dt, 0.0) / TORSO_TAU_S)
            follow.update(yaw=follow["yaw"] + ease * (want_yaw - follow["yaw"]), lean=follow["lean"] + ease * (want_lean - follow["lean"]),
                          t=record["t"])
        samples.append(sample)

    arm_info = {"solver": "cpu", "module": "local/worker_twin.py T2Arms", "profile": TWIN_PROFILE, "finger_iters": FINGER_ITERS, "retarget": T2_RETARGET}
    trunk_info = None
    if arm_solver == "gpu" and t2 and batch["t2"]:  # the trunk where both hands reach (t2_arm_gpu.trunk), in place of the follow
        import t2_arm_gpu

        times = np.array([r["t"] for r in records], float)
        worker_lean = np.radians([x["torso"]["lean_deg"] for x in samples])
        # near the worker's own trunk turn and lean (estimate_leans); never more than TRUNK_LEAN_OVER_MAX_DEG past that lean
        yaws, t2_leans, trunk_info = t2_arm_gpu.trunk(t2, [r for r, _ in batch["t2"]], times, np.asarray(twists, float), worker_lean)
        if yaws is not None:
            for i, x in enumerate(samples):
                _, x["t2_head"] = t2.posture(float(t2_leans[i]), x["head"]["pitch_deg"], x["head"]["roll_deg"], float(yaws[i]))
            for key in ("t2", "t2_gripper"):  # as smooth_arms and the final repose read it back (0.1 deg)
                for r, _ in batch[key]:
                    h = samples[r["rec"]]["t2_head"]
                    r["lean"], r["yaw"] = math.radians(h["lean_deg"]), math.radians(h["yaw_deg"])
    if arm_solver == "gpu":
        import t2_arm_gpu

        arm_info = {}
        for key, arms in (("t2", t2), ("t2_gripper", t2g)):
            if arms is None or not batch[key]:
                continue
            answers, info = t2_arm_gpu.solve(arms, [r for r, _ in batch[key]])
            arm_info[key] = {k: v for k, v in info.items() if k not in ("solver", "module")}
            for (_, slot), answer in zip(batch[key], answers):
                answer.pop("kind")  # the loop's kind (estimated_invalid_reach, interpolated, ...) stands
                slot.update(answer)
        arm_info = {"solver": "gpu", "module": "local/t2_arm_gpu.py", "profile": TWIN_PROFILE, "finger_iters": FINGER_ITERS, "retarget": T2_RETARGET,
                    "method": "all samples of a side at once: multi-start DLS candidates, a path over time (Viterbi), trajectory "
                              "refinement (Adam), then measured by T2Arms (MuJoCo) as the cpu solver's. Offline and acausal: "
                              "each sample's answer depends on later samples. pose_error_m is null (no single solve_arm answer)",
                    **({"trunk": trunk_info} if trunk_info else {}), **arm_info}
    if t2:  # quiet the arms: smooth each side's joint answers in time, then pose the robot from the smoothed joints
        t2_steps = smooth_arms(samples, {"t2": t2, "t2_gripper": t2g})
        import t2_arm_gpu  # body_penetration (MuJoCo) of the final, smoothed answers

        for x in samples:
            for key, arms in (("t2", t2), ("t2_gripper", t2g)):
                for side in ("left", "right"):
                    a = x[side].get(key) if x[side] and arms else None
                    if a:
                        head = x.get("t2_head") or {}
                        arms.yaw = math.radians(head.get("yaw_deg", 0.0))
                        arms.repose(side, math.radians(head.get("lean_deg", 0.0)), a["q"], a["hand_q"] if key == "t2" else a["grip_q"])
                        a["body_penetration_m"] = t2_arm_gpu.body_penetration(arms, side)
    for x in samples:
        for side in ("left", "right"):
            for key in ("t2", "t2_gripper"):
                if x[side] and x[side].get(key):
                    x[side][key].pop("_target", None)
                    x[side][key].pop("_axis_errors", None)

    def longest(ts):
        if len(ts) < 2:
            return None
        g = np.diff(ts)
        m = int(np.argmax(g))
        return {"s": round(float(g[m]), 3), "from_t": round(ts[m], 3)}
    n = len(samples)
    every = [s[side] for s in samples for side in ("left", "right") if s[side]]
    # The stats below are of observed hands only (source tracked, or the phone's): interpolated and predicted hands are
    # filled in, so they are counted apart (hands_by_source) and kept out of every share and error.
    placed = [d for d in every if d["source"] in ("tracked", "phone")]
    shoulder_wrist = [float(np.linalg.norm(np.subtract(d["wrist"], d["shoulder"]))) for d in placed]
    pitches = [g["pitch_deg"] for g in kept]
    pct3 = lambda v: [round(float(x), 1) for x in np.percentile(v, [10, 50, 90])] if v else None  # noqa: E731
    pct = lambda v, q: [round(float(x), 3) for x in np.percentile(v, q)] if v else None  # noqa: E731

    def t2_stats(arms):
        if not arms:
            return None
        share = lambda ok: round(sum(map(ok, arms)) / len(arms), 3)  # noqa: E731
        axes_ok = lambda a: a["approach_error_deg"] <= 15 and a["closing_error_deg"] <= 15  # noqa: E731
        return {"hands": len(arms), "full_pose_share": share(lambda a: a["reach_error_m"] <= T2_REACH_OK_M and axes_ok(a)),
                "reach_error_m_p50_p90": pct([a["reach_error_m"] for a in arms], [50, 90]),
                "within_reach_share": share(lambda a: a["reach_error_m"] <= T2_REACH_OK_M),
                "pose_within_reach_share": (share(lambda a: a["pose_error_m"] <= T2_REACH_OK_M)
                                            if all(a["pose_error_m"] is not None for a in arms) else None),  # null: --arm-solver gpu
                "axes_within_15_deg_share": share(axes_ok),
                "approach_error_deg_p50": round(float(np.median([a["approach_error_deg"] for a in arms])), 1),
                "closing_error_deg_p50": round(float(np.median([a["closing_error_deg"] for a in arms])), 1),
                # MuJoCo: the whole arm and hand as posed more than 1 cm (worker) inside the robot's own body
                "body_penetration_over_1cm_share": share(lambda a: a["body_penetration_m"] > 0.01),
                "target_inside_body_share": (share(lambda a: a["target_inside_body"])
                                             if all("target_inside_body" in a for a in arms) else None)}  # null: --arm-solver cpu
    summary = {
        "samples": n, "records_with_hands": sum(bool(r.get("hands")) for r in records), "duration_s": round(samples[-1]["t"], 1) if samples else 0, "photos": len(frames),
        "left_placed": sum(bool(s["left"]) and s["left"]["source"] in ("tracked", "phone") for s in samples),
        "right_placed": sum(bool(s["right"]) and s["right"]["source"] in ("tracked", "phone") for s in samples),
        "left_share": round(sum(bool(s["left"]) and s["left"]["source"] in ("tracked", "phone") for s in samples) / n, 3) if n else None,
        "right_share": round(sum(bool(s["right"]) and s["right"]["source"] in ("tracked", "phone") for s in samples) / n, 3) if n else None,
        "placed_note": "left/right_placed, the shares and every hand statistic count observed hands only; filled-in ones: hands_by_source",
        "hands_by_source": {side: dict(Counter(s[side]["source"] for s in samples if s[side])) for side in ("left", "right")},
        "t2_filled": ({kind: t2_stats([d["t2"] for d in every if d.get("t2") and d["source"] == kind]) for kind in ("interpolated", "predicted")}
                      if t2 else None),
        "hands_dropped": dict(rejections.most_common()), "fingers_missing": dict(missing_fingers.most_common()),
        "median_joint_confidence_2d": round(float(np.median(conf2d)), 3) if conf2d else None,
        "longest_gap": {s: longest(ts) for s, ts in placed_t.items()},
        "reprojection_px": {**{part: {"median": round(float(np.median(v)), 2), "p90": round(float(np.percentile(v, 90)), 2),
                                      "joints": len(v)} if v else None for part, v in (("palm", reproj[True]), ("fingers", reproj[False]))},
                            "note": "first-person check: 3D joints projected through the lens onto the photo pixels vs Vision's 2D "
                                    "joints. Palm = the canonical-palm PnP fit. Fingers are placed on their image rays, so they "
                                    "land ~0 px by construction (bone stretch only); this checks the fit, not the depth"},
        "hand_scale": hand_scale, "hand_scale_source": hand_scale_source, "lens": lens["kind"],
        "samples_photo_within_0_5s": sum(1 for s in samples if s["photo"] and s["photo"]["dt_s"] <= NEAR_PHOTO_S),
        "video": {"segments": len(video), "pictures": sum(seg["frames"] for seg in video),
                  "samples_with_their_picture": len(video_at)} if video else None,
        "head": {"method": "level (--level-head)" if level_head else "vertical vanishing point per picture",
                 "photos": len(gravity) if gravity else len(frames),
                 "from": dict(Counter(g["source"] for g in gravity)) or None,
                 "kept": len(kept), "dropped": dict(Counter(g["reason"] for g in gravity if not g["accepted"]).most_common()),
                 "pitch_down_deg_p10_50_90": pct3(pitches), "roll_deg_p10_50_90": pct3([g["roll_deg"] for g in kept]),
                 "inliers_median": int(np.median([g["inliers"] for g in kept])) if kept else None,
                 "photo_to_photo_pitch_change_deg_median": round(float(np.median(np.abs(np.diff(pitches)))), 1) if len(pitches) > 1 else None,
                 "samples_estimated_share": round(sum(s["head"]["kind"] == "estimated" for s in samples) / n, 3) if n else None},
        "wrist_height_m_median": round(float(np.median([d["wrist"][2] for d in placed])), 3) if placed else None,
        "claw_share": round(sum(1 for d in placed if d["claw"]) / len(placed), 3) if placed else None,
        # Split by whether the wearer's own arm reaches the wrist (else the target may be a misplaced hand). full_pose_share:
        # palm point within reach_ok_m and both palm axes within 15 deg. fingers: each fingertip's miss of its target.
        "t2_gripper": t2_stats([d["t2_gripper"] for d in placed if d.get("t2_gripper")]),
        "t2": ({**{group: t2_stats([d["t2"] for d in placed if d.get("t2") and keep(d)]) for group, keep in (
                    ("all", lambda d: True), ("wearer_reach_ok", lambda d: d["reach_ok"]),
                    ("wearer_reach_invalid", lambda d: not d["reach_ok"]))},
                "fingers": {"followed_m": FINGER_OK_M, **{name: (lambda v: {"tips": len(v), "tip_miss_m_p50_p90": pct(v, [50, 90]),
                                       "followed_share": round(sum(x <= FINGER_OK_M for x in v) / len(v), 3) if v else None})(
                    [x for d in placed if d.get("t2") for f, x in d["t2"]["finger_tip_miss_m"].items() if x is not None and f in keys])
                    for name, keys in (("all", "12345"), ("thumb", "1"), ("index", "2"), ("middle", "3"), ("ring", "4"), ("little", "5"))}},
                "joint_step_rad": {"pairs": len(t2_steps), "p50_p90": pct(t2_steps, [50, 90]),
                                   "over_1_rad_share": round(sum(x > 1 for x in t2_steps) / len(t2_steps), 3) if t2_steps else None,
                                   "note": "largest arm joint change between a side's T2 answers <= 0.25 s apart"},
                "head_pitch_short_deg_p50_p90": pct([x["t2_head"]["pitch_short_deg"] for x in samples], [50, 90]),
                "lean_deg_p50_p90": pct([x["t2_head"]["lean_deg"] for x in samples], [50, 90])} if t2 and placed else None),
        "torso_lean_deg_p50_p90": [round(float(x), 1) for x in np.percentile([x["torso"]["lean_deg"] for x in samples], [50, 90])] if samples else None,
        "reach": {"arm_m": round(body["upper_arm_m"] + body["forearm_m"], 3), "counts": dict(reach.most_common()),
                  "out_of_reach_share": round(1 - reach["ok"] / sum(reach.values()), 3) if reach else None,
                  "shoulder_wrist_m_median": round(float(np.median(shoulder_wrist)), 3) if shoulder_wrist else None,
                  "candidate_causes": REACH_CAUSES,
                  "rule": "counted after the depth pull (hands beyond the arm scaled about the camera to within it, by "
                          "source.hands.depth_pull.min_factor at most: samples[].<side>.depth_pulled_by, summary.hands_depth_pulled); an "
                          "out-of-reach elbow sits on the straight line, kind estimated_invalid_reach"},
    }
    if tracker:  # what the tracked path changes in the summary's meaning
        summary["hands_dropped"] = {key: n for key, n in tracked_counts.items() if key not in ("detected", "tracked", "interpolated", "predicted", "relabelled", "placed_by_egohand",
                                                                             "placed_by_mediapipe", "rescaled_to_egohand_size") and not key.startswith("egohand_") and n}
        summary["hands_egohand_rejected"] = {key: n for key, n in tracked_counts.items() if key.startswith("egohand_") and n} or None  # then placed as MediaPipe's
        summary["hands_placed_by"] = {key[len("placed_by_"):]: n for key, n in tracked_counts.items() if key.startswith("placed_by_")}
        summary["hands_tracked"], summary["hands_interpolated"] = tracked_counts.get("tracked", 0), tracked_counts.get("interpolated", 0)
        summary["hands_predicted"] = tracked_counts.get("predicted", 0)
        summary["hands_relabelled"] = tracked_counts.get("relabelled", 0)
        summary["hands_depth_pulled"] = {sd: sum(1 for (_, x) in pulled if x == sd) for sd in ("left", "right")}  # PULL_MIN
        summary["twist_deg_p10_50_90"] = [round(float(x), 1) for x in np.percentile([x["torso"]["twist_deg"] for x in samples], [10, 50, 90])] if samples else None
        summary["hands_off_picture"] = {**(off_counts or {}), "margin_px": ht.OFF_PICTURE_MARGIN_PX, "score_factor": ht.OFF_PICTURE_SCORE,
                                        "rule": "tracked hands whose 2D wrist is off the picture (or within margin_px of its border): "
                                                "<side>.off_picture, palm_out (palm landmarks off it), confidence x score_factor "
                                                "(confidence_model: the model's); a soft target for the gpu arm solver. Tracked hands "
                                                "only: interpolated and predicted ones are never marked"}
        summary["fingers_missing_note"] = ("always empty here: all 21 joints come from the hand model's shape, with no check that each "
                                           "finger was visible, so a hidden fingertip is the model's guess")
        summary["median_joint_confidence_2d_note"] = "the hand model's score per hand (it gives none per joint)"
        summary["records_with_hands_note"] = "video pictures with at least one detected hand"
        summary["reprojection_px"]["note"] = ("the smoothed 3D joints projected through the lens onto the picture vs the hand model's own 2D "
                                              "landmarks (tracked hands only): how far smoothing and the rigid 21-point fit (EgoHand's own joints, for its "
                                              "hands) moved them")
    twin = {
        "schema": SCHEMA, "synthetic": False,
        "frame": {"name": "worker", "axes": "REP-103: +X forward, +Y left, +Z up", "units": "metres; t in seconds from the first record",
                  "origin": "floor under the neck pivot (midway between the shoulder joints) of the upright torso",
                  "assumed": "posture (neck bend, then a lean at the hips and a turn of the trunk against the head: body.posture), head level "
                             "where no photo gave gravity; no head translation (body-centred)",
                  "joint_order": le.HAND_JOINTS,
                  "quaternions": "[x, y, z, w]. head.q turns cam (OpenCV optical) axes into the worker frame; wrist_q turns "
                                 "the palm frame (mentra_retarget: y wrist -> middle knuckle, z out of the palm) into it"},
        "room": None,  # a later step (mentra_align.py) may give a worker -> room transform; nothing here assumes one
        "source": {"capture_id": capture_id, "run": manifest.get("session") or root.name, "device": device,
                   "app": manifest.get("source", "mentra-live"), "phone": manifest.get("phone"),
                   "photo_root": photo_root,  # samples[].photo.file and video[].file are relative to this (storage path for /files/)
                   "video": [{"file": seg["file"], "frame_id": seg["frame_id"], "frames": seg["frames"]} for seg in video] or None,
                   "video_frame_ids": sorted({seg["frame_id_from"] for seg in video}) or None, "video_not_used": video_skipped or None,
                   "hands": ({**tracker["detector"], "detections": hands.name, "counts": tracked_counts, "smoothing_s": ht.SMOOTH_S,
                              "max_gap_filled_s": ht.MAX_GAP_S, "egohand": tracker.get("egohand"),
                              "prediction": {"bridge_max_s": ht.BRIDGE_S, "coast_max_s": ht.COAST_S, "coast_tau_s": ht.COAST_TAU_S,
                                             "velocity_window_s": ht.VELOCITY_S, "bridge_tangent_slack_m": ht.BRIDGE_TANGENT_SLACK_M,
                                             "method": "hand_tracks.predict: a gap of up to bridge_max_s between two seen hands of a "
                                                       "side is a cubic Hermite path with the hands' own velocities (each end's capped "
                                                       "at the gap's chord + bridge_tangent_slack_m), rotation slerped; at the start or "
                                                       "end of a longer absence the hand coasts on its last velocity fading with "
                                                       "coast_tau_s, for at most coast_max_s (samples[].<side>.source predicted, "
                                                       "predicted_how bridge / coast_out / coast_in, predicted_s: time to the nearest seen hand)"},
                              "clock": clock or None,
                              "rescale": {"per_side": rescale or None, "min_egohand_hands": ht.RESCALE_MIN_EGOHAND,
                                          "rule": "with at least min_egohand_hands EgoHand hands on a side, that side's MediaPipe "
                                                  "hands are scaled about the camera by factor (EgoHand's median hand size over "
                                                  "the assumed palm size): samples[].<side>.model mediapipe_rescaled, rescaled_by"},
                              "depth_pull": {"min_factor": PULL_MIN, "per_side": {sd: sum(1 for (_, x) in pulled if x == sd) for sd in ("left", "right")},
                                             "rule": "after the rescale: a hand whose wrist lies beyond the arm's length from its "
                                                     "shoulder at the estimated posture is scaled about the camera (same pixels, a "
                                                     "smaller hand) until the wrist is body.posture.params.reach_share_of_arm "
                                                     "of the arm from it, or by min_factor at most: samples[].<side>.depth_pulled_by; "
                                                     "egohand_scale_p10_50_90 is before it"},
                              "egohand_scale_p10_50_90": pct([h["shape_scale"] for h in tracked.values() if h.get("model") == "egohand"], [10, 50, 90]),
                              "method": "hand_tracks.py: side from the forearm's entry and track votes; each hand in 3D by NVIDIA "
                                        "EgoHand where it gave one (metric, its own hand size: samples[].<side>.model egohand), else "
                                        "the 2D tracker's 3D hand shape at the canonical palm size posed by a 21-point PnP (model "
                                        "mediapipe, or mediapipe_rescaled to EgoHand's size: see rescale); smoothed in time; short "
                                        "gaps interpolated, longer ones predicted (samples[].<side>.source: tracked / interpolated / "
                                        "predicted; see prediction)"}
                             if tracker else {"name": "Apple Vision (on the phone)", "method": "mentra_arm.wrist_fit + fingers lifted on rays"}),
                   "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "tool": "local/worker_twin.py"},
        "lens": lens,
        "body": {"height_m": height, "kind": "assumed", "source": "Drillis & Contini 1966 proportions (Winter 2009, Fig. 4.1)",
                 "upper_arm_m": round(body["upper_arm_m"], 4), "forearm_m": round(body["forearm_m"], 4),
                 "shoulder_width_m": round(ma.SHOULDER_W * height, 4), "neck_height_m": round(float(lift[2]), 4),
                 "eye_level_head": r4(body["eye_upright"] + lift), "hip_height_m": round(float(hip[2]), 4),
                 "posture": {"kind": "estimated where tracked hands are seen, else assumed (samples[].torso.kind, with its evidence: "
                                     "hands, forearm_cues)", "neck_max_deg": neck_max_deg, "trunk_max_deg": TRUNK_MAX_DEG, "lean_grid_deg": LEAN_GRID_DEG, "neck_share": neck_share,
                             "rule": "the trunk leans forward about the hips and turns against the head about its own axis (twist, + = left: "
                                     "the shoulders turn, the worker frame keeps the head's heading); standing legs. Lean and twist per sample "
                                     "(estimate_leans): a prior at the head's downward pitch less neck_max_deg (normal cervical flexion, "
                                     "AAOS), then where tracked hands are seen, the lean that keeps each wrist within the arm's reach and "
                                     "in front of the chest, and the arm's elbow on the forearm seen in the picture (forearm_cue: skin "
                                     "colour along rays from the wrist; samples[].<side>.forearm_2d), held smooth in time (Viterbi). "
                                     "neck_share of the head's pitch and roll swings the eye about the neck pivot (0: the eye stays above it)",
                             "params": {"prior_sd_deg": LEAN_PRIOR_SD_DEG, "neck_rom_deg": NECK_ROM_DEG, "reach_share_of_arm": LEAN_REACH,
                                        "chest_front_m": round(CHEST_FRONT_H * height, 3), "chest_half_width_m": round(CHEST_HALF_W_H * height, 3),
                                        "chest_kind": "assumed", "forearm_cue_sd_deg": LEAN_CUE_SD_DEG, "rate_deg_per_sqrt_s": LEAN_RATE_DEG,
                                        "forearm_cue": "local/forearm_cue.py: YCrCb skin range (Chai & Ngan 1999), no model",
                                        "twist_max_deg": TWIST_MAX_DEG, "twist_grid_deg": TWIST_STEP_DEG, "twist_prior_sd_deg": TWIST_SD_DEG,
                                        "twist_rate_deg_per_sqrt_s": TWIST_RATE_DEG, "twist_kind": "estimated where tracked hands are seen; elsewhere carried in time from them toward 0 (the prior)"}}, "finger_bones_m": {k_: v for k_, (_, v) in FINGERS.items()}},
        "head": {"kind": "estimated where a kept photo is near, else assumed level (samples[].head.kind)",
                 "method": "vertical vanishing point: LSD segments, RANSAC over their planes through the camera, SVD refit; then each "
                           "kept picture's down is the inlier-weighted Gaussian mean of its kept neighbours (smoothing_sigma_frames; "
                           "photos[].down_raw: before)",
                 "params": {"min_segment_px": VP_MIN_SEGMENT_PX, "inlier_band_deg": VP_BAND_DEG, "ransac_iterations": VP_ITERATIONS,
                            "min_inliers": VP_MIN_INLIERS, "plausible_pitch_down_deg": list(VP_PITCH_DEG), "max_abs_roll_deg": VP_ROLL_DEG,
                            "hands_check": ({"lowest_tracked_wrist_below_eye_m": round((ma.EYE_H - ma.SHOULDER_H) * height, 3),
                                             "note": "video pictures only: a vertical that puts every tracked wrist above the "
                                                     "shoulders is not taken (reason hands_above_shoulders)"} if VP_HANDS_CHECK else None),
                            "neighbour_agreement_deg": VP_NEIGHBOUR_DEG, "neighbour_window_frames": mr.HEAD_MAX_SPAN_FRAMES,
                            "interpolation": f"slerp between kept photos up to {mr.HEAD_MAX_SPAN_FRAMES} stream frames apart "
                                             f"(mentra_retarget.head_at), else the nearest within {mr.WORLD_MAX_FRAMES} frames, else level"},
                 "smoothing_sigma_frames": HEAD_SMOOTH_FRAMES,
                 "photos": [{**{key: g[key] for key in g if key not in ("down", "down_raw")}, "down": r4(g.get("down")),
                             **({"down_raw": r4(g["down_raw"])} if g.get("down_raw") is not None else {})} for g in gravity]},
        "rules": {"max_interp_gap_s": MAX_INTERP_GAP_S, "hand_gates": "mentra_arm.wrist_fit (palm confidence, PnP RMS, "
                  "pose ambiguity, depth range): a failing hand is dropped and counted in summary.hands_dropped",
                  "sides": "mentra_retarget.track_sides (forearm entry side), not Vision's label",
                  "claw": f"mentra_retarget.gripper pose (grasp point midway between thumb and index tips, +Y closing, +Z approach); "
                          f"open_0_1 = aperture / {CLAW_HUMAN_MAX_M} m, width_m = open_0_1 x {CLAW_OPEN_M} m (Augur's gripper "
                          "stroke, robot_sim.GRIP_OPEN_M); null when the thumb or index tip was left out",
                  "clock": "mentra_retarget.clock on frameId (whole-second stamps); relative time good to ~0.1-0.3 s"},
        "fields": {"measured": "joints_2d (photo pixels, raw lens), confidence, photo, time order",
                   "estimated": "head pitch and roll (gravity from the photos' vertical lines), wrist and wrist_q (canonical-palm "
                                "PnP, single camera), joints (fingers lifted on rays), elbow (2-link IK with an elbow-down swivel "
                                "prior unless Vision's 2D elbow matched)",
                   "assumed": "head level where no photo gave gravity, head yaw (the worker frame's heading), eye position, torso, "
                              "shoulders (canonical body, turned by the estimated trunk twist), body proportions, lens when not "
                              "solved for the device"},
        "robot": ({"model": "Booster T2 (booster_assets T2_31dof, as spatial/service/robot_sim.py 't2' builds it) at its standing "
                            "pose, with Booster's Wuji hands (booster_assets T2_31dof_WujiHand: the same arm, 20 finger joints a hand)",
                   "scale": round(t2.scale, 4), "offset_m": r4(t2.rs.to_augur(t2.offset, 0.0)), "pivot_m": r4(t2.rs.to_augur(t2.pivot, 0.0)),
                   "frame": "Augur (+X forward, +Y up, +Z right), robot metres before the scale. offset_m: the root's shift from the "
                            "/robots/t2.glb standing pose, putting the shoulder joints above the worker frame's origin; pivot_m: "
                            "the hip-pitch axis the trunk leans about",
                   "joints": t2.joint_names, "bodies": T2_BODIES,
                   "proportions": {"note": "the T2 scaled to the worker's shoulder height (worker: Drillis & Contini, assumed)",
                                   "shoulder_half_width_m": {"t2": round(t2.shoulder_half_width * t2.scale, 3), "worker": round(ma.SHOULDER_W * height / 2, 3)},
                                   "hip_height_m": {"t2": round(float(t2.pivot[2]) * t2.scale, 3), "worker": round(float(hip[2]), 3)}},
                   "gripper": ({"model": "T2_31dof_YSgripper", "glb": glb_g, "bodies": t2g.body_names, "max_gap_m": round(t2g.max_gap, 4),
                                "shut_rad": round(t2g.shut, 4),
                                "use": "samples[].<side>.t2_gripper: the same arm solved for the YS gripper (reach_gripper): its grasp "
                                       "point (midway between the pads) on the worker's claw (thumb and index tips; without them posed "
                                       "from the palm, half open), closing either way round; gap_m = the claw's open_0_1 x max_gap_m"}
                               if t2g else {"model": None, "reason": gripper_note}),
                   "hand": {"model": "T2_31dof_WujiHand", "glb": glb, "glb_error": glb_note,
                            "joints": {side: t2.hand_joint_names[side] for side in ("left", "right")},
                            "palm": "site on the wrist roll link at the middle finger's base (finger3_link1); axes X, Y palmar "
                                    "(where the fingers curl), Z distal (wrist roll joint -> middle finger base). The worker's: "
                                    "the middle knuckle, distal wrist -> middle knuckle, palmar the palm frame's z",
                            "fingers": "per finger (finger1 thumb ... finger5 little) the worker's chain (base joint, then the joints "
                                       "for link3, link4 and the tip) laid out in the palm frame from its base, scaled by the robot "
                                       "finger's length over the worker's; its four joints by damped least squares from the previous "
                                       f"answer, within their limits. finger_tip_miss_m: each tip's miss (robot metres at the worker's "
                                       f"size; null where the worker's finger was not all placed); within {FINGER_OK_M} m counts as followed. "
                                       "hand_q: the 20 finger joints in robot.hand.joints order; for a finger whose tip miss is null "
                                       "(the worker's finger not all placed) they are the previous answer or the open hand: mask them"},
                   "posture": "the T2's trunk leans about its hip-pitch axis as the worker's does (body.posture) and its neck "
                              f"takes the worker's neck bend within its range ({math.degrees(t2.neck_range[0]):.0f} to "
                              f"{math.degrees(t2.neck_range[1]):.0f} deg); how far its head then points short of the glasses is "
                              "samples[].t2_head.pitch_short_deg (its neck has no roll: roll_short_deg). Kinematic only: balance on "
                              "the standing legs and the arms' collisions with the body are not checked",
                   "poses": "samples[].<side>.t2.bodies: [x, y, z, qx, qy, qz, qw] per body in the frame above; .grasp: the palm "
                            "point [x, y, z]; "
                            "samples[].t2_head.bodies: head_yaw_link and head_pitch_link the same way",
                   "ik": f"first the previous sample's answer (<= {T2_PREV_S} s before) only nudged onto the target by position damped least "
                         f"squares (no re-solve; kept outright when it reaches, clear of the body, with both axes within {T2_KEEP_DEG:.0f} deg), "
                         "then position first, per sample from up to three starts: the previous sample's answer (<= "
                         f"{T2_PREV_S} s before), the standing pose, mid-range. From each, robot_task.Task.solve_arm (damped least "
                         "squares on the palm point, its distal axis and its palmar axis (signed), within the joint limits; "
                         "pose_error_m: the position miss of its answer), then the least change that puts the palm point on the "
                         "target (reach_error_m: its miss, worker metres), the axes as close as that leaves them "
                         "(approach_error_deg: distal; closing_error_deg: palmar, 0-180). The previous answer is kept outright "
                         f"when it reaches with both axes within {T2_KEEP_DEG:.0f} deg (a warm start); otherwise an answer that "
                         f"reaches wins, the least axis error plus {T2_STEP_DEG_PER_RAD:.0f} deg per rad of joint step from the "
                         f"previous answer first; else the least miss plus {T2_STEP_M_PER_RAD} m per rad of step. q is per sample, not an action trajectory: joints can "
                         "still jump between samples (summary.t2.joint_step_rad); mask those pairs before using q as actions. "
                         "kind estimated_invalid_reach: the wearer's own arm does not reach that wrist, so the target itself "
                         "may be off",
                   "ik_solver": arm_info, "reach_ok_m": T2_REACH_OK_M, "licence": "BSD-3-Clause models (BoosterRobotics/booster_assets; the Wuji "
                                                            "hand variant fetched 2026-11-19 at commit 12a9751)"}
                  if t2 else {"model": None, "reason": t2_note}),
        "licences": {"detector": f"{manifest.get('detector', 'YOLO11')} (Ultralytics, AGPL-3.0); detections not used in this file",
                     "hands_2d": "Apple Vision (on the phone)"},
        "limits": ("a picture for every hand sample, from the full video" if video_at else "about one photo per second") + "; hands at 5-8 Hz in 2D lifted to 3D by estimate; head pitch and roll from the "
                  "photos' vertical lines, no head position or turning",
        "summary": summary, "samples": samples,
    }
    if tracker:  # the rules, fields and licences as the tracked path has them
        twin["rules"].update(
            max_interp_gap_s=ht.MAX_GAP_S,
            hand_gates="hand_tracks.place (palm shape; 21-point PnP RMS, or for EgoHand's hands its joints against the 2D "
                       f"landmarks at twice that gate and its hand size within {ht.EGOHAND_SIZE} of the canonical palm; depth range) and smooth (a hand on under "
                       f"{ht.MIN_SEGMENT} pictures in a row); dropped hands are counted in summary.hands_dropped",
            sides="mentra_retarget.track_sides (forearm entry side, voted along a track), not the hand model's label; a hand whose "
                  "label differs has its shape mirrored in depth (<side>.relabelled), and one given the other side than most of "
                  "its track is dropped (side_conflict)",
            clock="each picture's time in its video file, anchored on the stills' stamps; t and photo.t_s move together")
        twin["fields"] = {
            "measured": "joints_2d of tracked hands (picture pixels, raw lens: the hand model's 2D landmarks), confidence (its score "
                        "per hand), the picture, time order",
            "estimated": "head pitch and roll (gravity from the pictures' vertical lines); wrist, wrist_q and joints (NVIDIA "
                         "EgoHand's metric hand where <side>.model is egohand, else the 2D tracker's 3D hand shape at an assumed "
                         "palm size; one camera, smoothed in time); elbow (2-link IK, elbow-down swivel prior: "
                         "the phone's 2D elbows are not used here)",
            "interpolated": f"hands in gaps of up to {ht.MAX_GAP_S} s inside a track (<side>.source interpolated): no 2D joints, no "
                            "confidence; mask them where only observed hands should count",
            "predicted": f"hands where a side was hidden or out of view, up to {ht.BRIDGE_S} s between seen hands or {ht.COAST_S} s "
                         "past one (<side>.source predicted; source.hands.prediction): a kinematic guess, no 2D joints; their "
                         "elbow, claw and robot answers carry kind predicted. Mask them where only observed hands should count",
            "assumed": "head level where no picture gave gravity, head yaw (the worker frame's heading), eye position, torso, "
                       "shoulders (canonical body, turned and leaned by body.posture), body proportions, hand size, lens when "
                       "not solved for the device"}
        twin["licences"]["hands_2d"] = f"{tracker['detector']['name']} ({tracker['detector']['package']}, {tracker['detector']['licence']})"
        if tracker.get("egohand"):
            twin["licences"]["hands_3d"] = f"{tracker['egohand']['name']} ({tracker['egohand']['licence']})"
        twin["limits"] = ("hands tracked on every picture of the video by a hand model, depth from " +
                          ("NVIDIA EgoHand's own hand-size estimate where it gave a hand (else an assumed hand size); " if tracker.get("egohand")
                           else "an assumed hand size; ") + "hands beyond the arm pulled in along the rays (depth_pulled_by); fingers are "
                          "the model's shape, also where hidden; head pitch and roll from the pictures' vertical lines, no head "
                          "position or turning; shoulders and elbows are not seen")
    if t2 and arm_solver == "gpu":  # robot.ik describes the cpu solver's per-sample choice
        twin["robot"]["ik"] = ("--arm-solver gpu: robot.ik_solver.method (local/t2_arm_gpu.py), not the per-sample warm start. "
                               "reach_error_m: the palm point's miss of its target (worker metres); approach_error_deg: the distal "
                               "axis; closing_error_deg: the palmar axis (0-180); "
                               "kind estimated_invalid_reach as for the cpu solver; q is still per sample, not an action trajectory: "
                               "mask pairs that step far (summary.t2.joint_step_rad) before using q as actions. "
                               "The arm misses its target rather than go over self_overlap_m 1 cm into the body; "
                               "target_inside_body true: the target was reached only inside the body, so the answer is the "
                               "nearest clear one found (or the least buried): mask it as a demonstration of that target")
    if t2:
        twin["robot"]["body_penetration"] = ("samples[].<side>.t2.body_penetration_m (and t2_gripper's): how deep (worker metres) "
                                             "the whole arm and hand, fingers or gripper as posed, is inside any other part of the "
                                             "robot (the other arm at rest), MuJoCo contacts, pairs within the hand not counted, "
                                             "measured after smoothing; summary.t2.*.body_penetration_over_1cm_share")
    if t2:
        twin["robot"]["posture"] = (("the T2's trunk turns (yaw) and leans where both hands reach with the palm's axes "
                                     "(robot.ik_solver.trunk; samples[].t2_head.yaw_deg, lean_deg), near the worker's own trunk turn and lean (samples[].torso.twist_deg, lean_deg; at most robot.ik_solver.trunk's over-lean cap past it),"
                                     if trunk_info and "skipped" not in trunk_info else
                                     "the T2's trunk leans as the worker's does (body.posture),") + " and its neck takes the worker's neck bend "
                                    f"within its range ({math.degrees(t2.neck_range[0]):.0f} to {math.degrees(t2.neck_range[1]):.0f} deg); "
                                    "how far its head then points short of the glasses is samples[].t2_head.pitch_short_deg (its neck "
                                    "has no roll: roll_short_deg). Kinematic only: balance is not checked; the arms' overlap with "
                                    "the body is (self_overlap_m, body_penetration_m: robot.body_penetration)")
    out.mkdir(parents=True, exist_ok=True)
    (out / "worker_twin.json").write_text(json.dumps(twin, separators=(",", ":")))
    return twin


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("run", type=Path, help="unpacked Mentra run folder or its zip")
    p.add_argument("out", type=Path)
    p.add_argument("--height", type=float, default=ma.DEFAULT_HEIGHT_M, help="wearer's stature m (recorded)")
    p.add_argument("--hfov", type=float, help="assume a pinhole lens with this horizontal FOV deg (default: the solved Mentra lens)")
    p.add_argument("--hand-scale", type=float, help="wearer's hand / canonical adult hand")
    p.add_argument("--capture-id")
    p.add_argument("--photo-root", help="storage path of the run folder, recorded so the dashboard can fetch the photos")
    p.add_argument("--level-head", action="store_true", help="skip gravity from the photos: head assumed level throughout")
    p.add_argument("--neck-max", type=float, default=NECK_MAX_DEG, help="deg of downward head pitch the neck takes before the trunk leans")
    p.add_argument("--neck-share", type=float, default=NECK_SHARE, help="share of the head's pitch and roll that swings the eye about the neck pivot")
    p.add_argument("--hands", type=Path, help="hand_tracks.py detections of the run's video, used in place of the phone's hand records")
    p.add_argument("--no-robot", action="store_true", help="skip the Booster T2 arms (MuJoCo IK)")
    p.add_argument("--arm-solver", choices=("cpu", "gpu"), default="cpu",
                   help="T2 arm IK: cpu (T2Arms per sample) or gpu (local/t2_arm_gpu.py, batched; recorded in robot.ik_solver)")
    a = p.parse_args(argv)
    extra = {"hand_scale": a.hand_scale, "hand_scale_source": "--hand-scale"} if a.hand_scale else {}
    with tempfile.TemporaryDirectory(prefix="worker-twin-") as temp:
        twin = process(mr.find_root(a.run, Path(temp)), a.out, a.height, a.hfov, capture_id=a.capture_id, photo_root=a.photo_root,
                       level_head=a.level_head, neck_max_deg=a.neck_max, robot=not a.no_robot, hands=a.hands, neck_share=a.neck_share,
                       arm_solver=a.arm_solver, **extra)
    print(json.dumps(twin["summary"]))


if __name__ == "__main__":
    main()
