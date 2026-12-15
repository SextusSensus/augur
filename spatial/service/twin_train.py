"""The Booster T2 with Wuji hands learns the work a worker twin shows, in MuJoCo: watch -> imitate -> reinforce.

    /mnt/models/venv/bin/python spatial/service/twin_train.py <worker_twin.json> [<worker_twin.json> ...] <out dir> [--task dishes]
        [--segments <task segments json>] [--objects <twin_objects job folder>] [--stage bc|rl|both] [--minutes 20]
        [--device cpu|cuda] [--gpu-slot-held] [--status <status.json>] [--seed 0] [--workers 8] [--resume <previous out dir>]
        [--no-smooth] [--video-weight 0.3] [--reference raw|cleaned]
        [--randomize] [--synth N] [--synth-weight 0.5] [--synth-focus <json list, or a file holding one>]

Writes into <out dir>: bc.pt and rl.pt (weights, normalisation, provenance), checkpoint.pt (what --resume continues
from: the actor-critic with its running obs statistics, the optimiser, iteration / step / minute totals, the lineage;
written every CKPT_EVERY_S and at the end), metrics.json (replaying the twin's own
joint answers vs the BC policy vs the RL policy, on tracking error and task terms; time, device, provenance; "gate":
the held-out real numbers a loop compares across rounds; "synthetic": what --synth made and kept),
curve.json (BC loss per epoch, RL reward and tracking error per iteration), rollout.mp4 (H.264) and rollout_strip.png.
The last stdout line is a one-line JSON summary. --status keeps a status JSON ({state, progress, message, stage})
fresh at least every 30 s, as local/cpu_worker.py's jobs write theirs. Self-check: spatial/service/test_twin_train.py.

## What the numbers are
Everything here is simulation, so synthetic: a policy that tracks the demo in MuJoCo has not been on a robot, and one
3-minute demo (one worker, one kitchen, one run) cannot give a policy that generalises to other kitchens, objects or
people. What the metrics do show: how closely each controller makes the simulated T2's hands follow the twin's
retargeted hands (closed loop, the controller acting on the sim's own state), on held-out stretches of the same run
too, and whether stand-in objects get grasped, carried and released inside a target region near where the worker
released theirs. Read them as "does this pipeline learn and is it measured honestly", not "the robot can load a
dishwasher".

## The sim (T2Sim)
Booster's T2_31dof_WujiHand MJCF (BSD-3-Clause), the same arm the twin's IK solved on. Fixed base: the trunk is
welded where the twin put it (shoulder joints above the worker frame's origin, feet on the floor); waist, head and
legs have no joints. 14 arm and 40 finger joints are position servos (kp, kv per GAINS; torque limits are the MJCF's own
motor limits); every body is gravity compensated (gravcomp, as a real arm controller's feed-forward); finger joints
get FINGER_ARMATURE and FINGER_DAMPING (the MJCF has none, and MuJoCo's solver fails on the bare fingers). Physics
500 Hz, control 25 Hz. Within each hand, finger-finger contacts are off; every other robot-robot contact counts as a
self-collision.
Scale: the robot is the real T2 at its own size and the worker's world is shrunk to it by the twin's robot.scale (the
twin's own convention: T2Arms divides worker targets by the scale). Joint angles are scale-free; every distance in
metrics.json is multiplied back by the scale, so it reads in worker metres like the twin's reach_error_m.

## The demo (load_twin, prepare)
The twin's T2 answers (samples[].<side>.t2: 7 arm joints q, 20 finger joints hand_q) put on a 25 Hz grid (the twin is
one sample per video picture, ~29 fps with stalls; each grid step takes the nearest sample within NEAR_S, else none).
Where a hand is not seen the reference slides from its last answer to its next one (before its first, the first;
after its last, the last), easing to the robot's rest pose from UNSEEN_HOLD_S into a gap. The answers are then
low-passed (Gaussian, REF_SMOOTH_S): the twin's hands jitter (palm speed p99 3.3 m/s on 12db572f, where reaching peaks
near 1.5) and replaying the raw answers swatted objects away; metrics.json reports how far that moved the palm.
--reference cleaned swaps the answers for local/twin_clean.py's labelled transform of them (augur.twin-clean.v2: the
playback's confidence-weighted RTS arm smoother, off-picture and predicted answers trusted less, and its human-hand finger
prior, no claw) before all of this; the raw stay in ref.q_raw, branch flips are still found on them, unanswered steps stay
masked, and provenance.reference / headline.reference say which target every number was measured against.
Weights per side and step, for BC and for which steps are scored: tracked (kind "estimated") 1, "interpolated" 0.3,
"predicted" and "estimated_invalid_reach" (the wearer's own arm does not reach that wrist, so the target itself may be
off) 0, held 0, 0 for SETTLE_STEPS after any arm joint step over BRANCH_RAD in the raw answers (an IK branch change or a
hand reappearing elsewhere), and 0 where the pose puts that arm or hand inside the robot's own body (the twin's IK never
checked; on 12db572f 39 % of the right hand's seen steps) or replaying it closed loop makes that side touch the body;
RL's tracking reward keeps MASK_TRACK_W of such a side (provenance.reference_masked counts them). With task segments, steps inside
pick-and-place segments weigh 1 and the rest OTHER_W.
Split: contiguous blocks of BLOCK_S seconds, every VAL_EVERY-th held out (from block VAL_FIRST), each held-out block
widened to whole task segments so no segment is cut; nothing from a held-out stretch is trained on.

## Several runs (several twins, one policy)
Given several worker_twin.json (same worker, kitchen and robot: robot model, scale, body neck height and trunk pivot
must match, else an error names the twin that differs), each is loaded and prepared on its own exactly as one twin is
(gap filling, low-pass, masks, its own held-out blocks and pick-and-place instances; task_segments.json beside each
twin where there is one, else none; --segments and --objects are for one twin only), then joined end to end in time
(join). ref.last[t] is the last step of t's run, and every look forward clamps to it as one twin's look-ahead clamps to
its end: no episode, BC window, FUTURE look-ahead, action chunk, chain, replay target or RL reset crosses a join, and
the slew limit's reference steps leave out the step across it. metrics.json gives the overall numbers and per run
(metrics.<controller>.per_run, headline.<controller>.per_run); provenance.runs lists each twin (path, capture id,
seconds, steps trained on and held out); split_key covers every twin, so --resume refuses another set. One twin runs
exactly as before.

## Watch -> imitate (BC)
The policy watches the demo: its input is the robot's own joints and velocities, its 18 hand keypoints (per side the
wrist, the palm point at the middle finger's base, the index and little finger bases, the five fingertips) and, FUTURE
steps ahead, where the demo's keypoints and joint answers will be (relative to its own), with whether each hand is seen
then; the twin gives both for any demo. It outputs the next CHUNK joint targets (action chunking as ACT does), each
the demo's joint answer for its step, read from its own input, plus what it learns (BC_TARGETS: one that learns nothing
replays the demo), and re-plans every step; the target sent is ACT's temporal ensemble of every chunk covering that
step (ENSEMBLE_K), low-passed (its deviation from the demo's answer moves TARGET_ALPHA of the way from the last one's:
FILTER_AROUND), then that deviation held within a per-joint slew limit of the last one's
(SLEW_MARGIN x the reference's own p99 step), and where a hand is not scored its forearm and wrist within the gap band
of the reference (GAP_BAND_*), in training rollouts, evaluation and the video alike (Smoother; saved as "smoothing" in
bc.pt and rl.pt; --no-smooth for A/B runs drops all but the band).
metrics.json gives arm jitter per controller (headline.*.jitter: speed, jerk, direction flips, largest step) against
the reference's own (headline.reference_jitter). Without that reference a single long demo has no signal for which part of the task
comes next. (Watching the keypoints alone was tried on 12db572f, 2026-11-19: BC then has to learn the arm's IK from ~3.5k
frames and was 11 cm off at the fingertips on its own training stretches, 20 cm held out, against replay's 1 and 6.)
Trained on demo states with joint noise (DART-style, NOISE rad) so it is not lost a little off the demo; weighted L1;
the checkpoint with the lowest held-out loss is kept; normalisation from the training split, saved in the checkpoint.

## Reinforce (PPO)
A residual on top of the frozen BC policy: RES rad per joint per unit of its Gaussian (not squashed: targets are
clipped to the joint limits and C_LIMIT charges what goes past them), its mean's last layer zeroed so it starts as BC; it also sees the active object's pose relative to the hand and the target, the phase and the grip.
Reward (reward()): 0.3 exp(-mean joint error^2 / SIG_Q^2) + 0.5 exp(-mean keypoint error^2 / SIG_P^2), DeepMimic style,
plus task terms while a pick-and-place instance is on, minus regularisers: the action's step beyond the demo's own
step (C_RATE), targets past the joint limits (C_LIMIT), any self-collision (C_SELF). Tracking the demo exactly scores
the most. Plus the video term (video_terms, W_VID, --video-weight): the 3D reference above is the twin's guess (assumed
posture, lens, hand size); the video's own evidence is where the hand model found each landmark in the picture. The
sim robot's palm point, index and little bases and five tips are projected through that picture's camera (the twin's
samples[].head and lens: estimated, not measured) and scored against those 2D landmarks with a robust kernel, weighted
by their confidence; RL only, in TwinEnv and GpuVecEnv alike. metrics.json headline.<controller>.video_reprojection_px
(p50, p90, share within VID_OK_PX) for replay, BC and RL, and headline.video_reference: the twin's own answers and 3D
hands against the video, kinematic (how far the twin already is from what was filmed). Training episodes: one primitive (a pick-and-place instance), then chains of two (curriculum: CHAIN_AFTER
of the RL time), and plain tracking windows; an episode ends early when a scored palm is TERM_M off or the object drops.
The PPO loss adds CAPS smoothness on the residual's mean (L_TEMPORAL, L_SPATIAL; --smoothness-weight, 0 for A/B):
without it the mean chattered more the longer RL ran, and resumed runs failed the gate's jitter ceiling. The learning
rate adapts to the policy's KL (KL_TARGET), and an episode that ends on its length is bootstrapped, not a dead end
(curve.json per iteration: kl, lr, caps_temporal, caps_spatial). RL returns its newest checkpoint within the guards
(jerk and fingertip error on the training stretches only: SELECT_EVERY_S, SELECT_JERK_X, SELECT_TIP_CAP_M; curve.json's
last entry "select"), and the exploration std is bounded (STD_RANGE, --std-max).

## Task: segments and objects
--segments (augur.task-segments.v1, times in video seconds = the twin's photo.t_s; default task_segments.json beside
the twin) gives the pick-and-place segments. Each (a multi-object segment split evenly in time) becomes an instance:
its hand (as annotated, else the one that moves more), the grasp step (that hand's slowest moment in the first half)
and the release step (slowest in the second half), the grasp point (between the thumb, index and middle tips) at each.
An instance whose hand is seen in under MIN_SEEN of its segment, or not at the grasp or release, is skipped (listed).
Its object waits on a support (a sink floor or counter, 50 cm square) where the demo's hand grasped it, placed only once
the hand is clear of it, and the target is a box over a rack floor where the demo's hand let go. Supports and rack
floors hold objects only (contact bit OBJECT_BIT): the robot's hand passes through them, as the demo's did. Task terms:
reach (hand to object), hold (thumb and another finger on it) and carry (object toward the target) between grasp and
release, place (inside the target, let go, at rest, upright either way up for cups) after, and a drop penalty.
Objects: --objects <folder> (a twin_objects job: manifest.json objects[].files["asset.xml"], matched to instances by a
shared name word) else stand-ins, labelled so everywhere: each cup, mug, tumbler and jar a cylinder as wide as the
demo's thumb-to-index grip at its grasp (CUP), each pan a disc with a handle (PAN). The sink basin and counter are drawn
(no collision) at the instances' median grasp. If MuJoCo goes unstable an episode ends there and is counted.
The twin has no room and its frame turns with the head (no yaw is measured), so "where the rack is" is where the hand
let go in that turning frame, not the kitchen's layout; its posture is assumed upright, so bending to the lower rack
puts the hand, and so the rack, too high.

## Wrong-way palms, and improving over runs
The twin's IK often reaches the palm point with the palm turned away from the worker's (on 12db572f half its answers
miss by over PALM_OK_DEG; more since worker_twin's T2_KEEP_DEG went to 12). Such rows are flagged (palm_ok as
local/twin_dataset.py's mask.robot_pose_ok): BC keeps only PALM_W_FLAGGED of their arm weight (fingers as placed), the
RL pose term likewise, and the RL reward adds a palm term toward the worker's palm axes (from wrist_q; the policy also
sees them), so the policy can beat its IK labels. metrics.json gives palm_axes_ok_share (both axes within PALM_OK_DEG of
the worker's, all scored steps and flagged rows) for replay, BC and RL, and headline.ik_labels for the labels
themselves; curve.json per RL iteration. --resume <a previous run's folder> loads its checkpoint.pt and bc.pt (checked:
same twin, inputs, joints, residual scale; the BC input statistics are recomputed and the difference reported, the
parent's kept) and continues PPO, so each run builds on the last; metrics.json "training" gives the lineage, this run's
and the cumulative RL minutes, iterations and steps, and curve.json carries the RL curve across the runs.

## Robustness: --randomize and --synth (both off by default, and off the run is as without them)
--randomize: domain randomization of the RL training episodes (TwinEnv and twin_gpu.GpuVecEnv alike), drawn per episode
within DR (dr_sample): the held object's start moved and turned, each stand-in cup's radius and each object's mass
scaled, every geom's sliding friction scaled, each actuator's kp and kv scaled, the welded trunk moved, and noise on the
joints, velocities and hand keypoints the policies see (not on the reward). Only episodes the trainer draws itself are
randomized: the evaluation (every real stretch and instance), the video, sim_gap and the --synth checks stay nominal.
The CPU envs of one process share one model (a copy is ~190 MB of meshes) and swap an episode's fields in around each
reset and step; the GPU env keeps those fields per world (MuJoCo Warp's batched model fields).
--synth N: MimicGen-style synthetic demos made before BC (make_synthetic), from the real pick-and-place instances of the
training split only (never a held-out instance, nor one whose window or look-ahead touches held-out steps): per
instance N variants (SYNTH_FOCUS_X x N for the ones --synth-focus names) with the object's start and the target moved
and turned within SYNTH; the active hand's arm keypoints over the instance's window moved with them object-centrically
(approach and grasp in the moved object's frame, the carry from there to the moved target, the release in the
target's, eased in from the real start and back onto the real demo by the window's end); its arm joints by the sim's
own IK (ik_arm; fingers as demonstrated); masked as prepare masks the real reference; replayed closed loop with the
replay controller and kept only where the trainer's own task_outcome says success. Kept windows sit after the real
steps in a copy of the reference that only the training envs and BC's data see; they are BC windows weighted
--synth-weight (their own split "synthetic": BC's normalisation and the kept checkpoint stay on real data) and RL
reset episodes (drawn with W x their count against the real primitives). The RL actor-critic's running observation
statistics are kept over every training episode, so they do take in the synthetic and the --randomize (noisy) ones. Every real-data number (metrics, headline,
gate) is measured on the real reference only. With --resume BC is the parent's, so the variants serve as RL resets
only. --synth-focus: instance ids (metrics.json instances[].id; the metrics' per_instance lists follow that order) or
{"run": <twin index, default 0>, "steps": [first, last]} ranges of that run's own grid steps naming every instance
whose segment overlaps them. metrics.json "synthetic" says what was asked, generated (IK within SYNTH_IK_M), kept and
per instance; its "simulation": true says what the top-level "synthetic": true said before 2026-11-23 (every number
in metrics.json is simulation).

## The gate (metrics.json "gate", augur.twin-train.gate.v1)
The held-out REAL numbers a loop compares across rounds, in one fixed shape (gate()): per controller (replay, bc, rl;
null when not run) the val fingertip and palm error p50 / p90 in worker metres, the val task success k / n with its
Wilson 95% interval, the val jitter, the scored hand-steps; which controller is the run's policy; split_key_sha, the
digest of the split key without its absolute paths (the files' contents are in it as hashes, so a rented box and the
laptop agree; --randomize and --synth are not in it); backend (the simulator trained and measured in: "mujoco", the CPU
one, or "mujoco_warp", the batched one) and device ("cpu" or "cuda"). Rounds compare only when all three match.

## As a server job
Paths are relative to this file; robot models under robot_sim.ROBOTS_DIR. CPU by default (small networks; the sim is
the cost). --device cuda takes the GPU slot (the flock on AUGUR_GPU_LOCK, else LOCAL_STORAGE_ROOT/.gpu.lock) and only
when the job queue (AUGUR_JOBS_URL, else localhost:AUGUR_PORT/jobs) has nothing else queued or running, else it runs
on the CPU and says why; --gpu-slot-held when the caller already holds that flock. The offscreen renderer uses EGL
from GL_DIR: the script re-runs itself once with it on LD_LIBRARY_PATH. A failure ends with status "error" and a
readable message.
"""
from __future__ import annotations

import argparse
import contextlib
import copy
import json
import math
import multiprocessing as mp
import os
import shutil
import sys
import threading
import time
import traceback
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "local")]
import robot_sim as rs  # noqa: E402  ROBOTS_DIR
from cpu_worker import write  # noqa: E402  status JSON written as the job server's own jobs write it

SCHEMA = "augur.twin-train.v1"
MJCF = "booster_assets_hands/robots/T2/T2_31dof_WujiHand/T2_31dof_WujiHand.xml"
GL_DIR = Path(os.environ.get("AUGUR_GL_DIR", "/mnt/models/hands-venv/gl"))
SIDES = ("left", "right")
ARM_JOINTS = ("shoulder_pitch", "shoulder_roll", "elbow_pitch", "elbow_yaw", "wrist_pitch", "wrist_yaw", "wrist_roll")
NAMES = [n for s in SIDES for n in [f"{s}_{j}_joint" for j in ARM_JOINTS] + [f"{s}_finger{f}_joint{k}" for f in range(1, 6) for k in range(1, 5)]]
NJ, NS = len(NAMES), len(NAMES) // 2  # 54 joints, 27 a side: 7 arm then 20 finger (finger1 the thumb ... finger5 the little)
ARM = np.r_[0:7, NS:NS + 7]
FINGERS = np.r_[7:NS, NS + 7:2 * NS]  # the 40 finger joints' columns
# Booster's standing arm pose (booster_deploy t2_walk default_joint_pos), for a side the twin never sees; fingers at 0.
DEFAULT_ARM = {"shoulder_pitch": 0.2, "shoulder_roll": -1.3, "elbow_yaw": -0.5}  # left; the right mirrors roll and yaw
# Keypoints per side: wrist roll link, palm point (finger3_link1, the twin's palm site), index base, little base, 5 tips.
KP_BODIES = ["wrist_roll_link", "finger3_link1", "finger2_link1", "finger5_link1"] + [f"finger{f}_link4" for f in range(1, 6)]
NK = len(KP_BODIES)
PALM, TIPS, GRASP = 1, slice(4, 9), [4, 5]  # grasp point: midway between the thumb and index tips (the twin's claw)

FPS, PHYS_DT = 25, 0.002
DT, SUBSTEPS = 1.0 / FPS, round(1.0 / FPS / PHYS_DT)
# (part of the joint name, kp N m/rad, kv N m s/rad). ponytail: chosen so replaying the twin tracks well, not measured
# on a T2; Booster's own locomotion gains are softer (wrists kp 2) because walking only swings the arms.
GAINS = (("shoulder", 150.0, 4.0), ("elbow", 150.0, 4.0), ("wrist", 20.0, 0.6), ("finger", 3.0, 0.08))
FINGER_ARMATURE, FINGER_DAMPING = 5e-4, 0.01
NEAR_S, REF_SMOOTH_S = 0.024, 0.1
UNSEEN_HOLD_S, UNSEEN_BLEND_S = 1.0, 1.0  # an unseen hand: slides between its answers, eased to the rest pose from this far into a gap (also before the first and after the last; palm axes stay held)
# Where a side's step is not scored (no hand seen, masked, or held out of scoring), the controller (Smoother) keeps that
# arm's forearm and wrist targets (GAP_BAND_JOINTS) within GAP_BAND_RAD of the reference, the band widening by
# GAP_BAND_RAMP per step away from such steps: with no measured hand there the policy turned the hand over (v3 on
# 2d146df9, closed loop: right palm >45 deg off its reference on 26 % of gap frames, >90 on 1 %; 0 % on scored
# frames). Part of the controller in training rollouts, evaluation, the video and play alike (gap_band).
GAP_BAND_RAD, GAP_BAND_RAMP, GAP_BAND_JOINTS = 0.5, 0.05, ("elbow_yaw", "wrist_pitch", "wrist_yaw", "wrist_roll")
GAP_BAND_MAX_RAD = 1.0  # the ramp ends here (10 steps either side of an unscored stretch): beyond it, no band
KIND_WEIGHT = {"estimated": 1.0, "interpolated": 0.3}
BRANCH_RAD, SETTLE_STEPS, OTHER_W, MIN_SEEN = 0.6, 12, 0.3, 0.3
# Palm turns (2026-11-30): the worker's wrist track flips (94 % of 331 flips on the 5 elbow-fix twins carry a tracking
# glitch sign: back within 1 s, low hand-model confidence or non-tracked samples next to it), the per-frame solver jumps
# branches, and some turns are real (a dish flipped). The prepared training reference still turned the palm > 90 deg
# within 0.3 s 14 times on those twins, and the v4 controller replays it faithfully. smooth_palm_turns (in prepare after
# the low-pass) takes a window around each such flip (the motion logger's rule) and each arm step over
# PALM_TURN_JUMP_RAD (the logger's snap limit, 7.5 rad/s), padded, grown until the hand's turn fits PALM_TURN_MAX_DEG_S
# at a minimum-jerk peak and the palm is calm (under half that) at both ends, up to PALM_TURN_MAX_WIN_S, and merges
# windows less than PALM_TURN_REJOIN_S apart; no window reaches across a held-out split's edge. In a window the wrist
# stays where the reference has it (the twins anchor the robot's wrist on the worker's; the raw answers' wrist strays
# 7-34 cm p99 from it) or, where the hand cannot turn there, on the twin's own answers' wrist path low-passed in space
# (raw_wrist), met to the reference's at the window's ends; only the hand's turn changes:
#   held (its ends' hands under PALM_TURN_HOLD_DEG apart: a flip that comes back, a glitch or a real turn and back,
#     counted as flips_held): turned the short way from the window's start to its end on a minimum-jerk profile;
#   turned (any other: a real turn, a flip that stays): the original palm path, the worker's way round, re-timed so its
#     turning runs on a minimum-jerk profile; but where that path turns over PALM_TURN_PATH_RATIO times its ends'
#     difference (glitches on the way, which re-timing would replay slowly) the short way between its ends (net_turned);
# the arm re-solved row by row from the row before (warm start, pulled toward it: one branch), every row within
# PALM_TURN_MISS_M of its targets and no row a snap. After it the arm rejoins the reference by the same solve on the
# reference's own hand, its posture eased toward the reference's at PALM_TURN_REJOIN_RAD_S at most, and the rest of the
# offset decays on a minimum-jerk profile at that rate before the next window or edge (else the window is undone).
# Where that fails: a held or net_turned window's arm is eased from its start pose to its end pose (the glitch
# dropped), a turned window's reference arm path is warped: re-timed so the palm turns at most PALM_TURN_MAX_DEG_S and the arm moves at most
# PALM_TURN_STEP_RAD (80 % of the snap limit) per step at the minimum-jerk peak (the whole arm's timing shifts), each
# widened to fit before the next window. palm_report then counts the flips and snap rows the final reference keeps.
# The user chose to slow real fast turns too (fidelity to the worker's speed traded for a gentler robot). 0: off
# (twin_play sets a run's own). PALM_TURN_VERSION: the algorithm's round (in the split key: a change of it is another
# reference).
PALM_TURN_MAX_DEG_S, PALM_TURN_STEP_RAD, PALM_TURN_JUMP_RAD, PALM_TURN_HOLD_DEG = 240.0, 0.24, 0.3, 60.0
PALM_TURN_PAD_S, PALM_TURN_MAX_WIN_S, PALM_TURN_PULL, PALM_TURN_VERSION = 0.2, 3.0, 0.002, 4
PALM_TURN_REJOIN_S, PALM_TURN_REJOIN_RAD_S, PALM_TURN_MEET_RAD, PALM_TURN_MISS_M = 1.0, 2.0, 0.05, 0.03
PALM_TURN_PATH_RATIO = 2.0
BLOCK_S, VAL_EVERY, VAL_FIRST = 15.0, 5, 2
CHUNK, FUTURE, NOISE, NOISE_COPIES = 8, (1, 2, 4, 8), (0.05, 0.10), 4
# reward
W_POSE, W_KP, SIG_Q, SIG_P = 0.3, 0.5, 0.2, 0.04
# Object first (2026-11-30, council step 6; the user: "we need to have it sentient"): the task terms raised to outweigh the
# tracking terms (W_POSE + W_KP = 0.8 a step): reach 0.1 -> 0.3, hold 0.3 -> 0.6, carry 0.2 -> 0.5, place 0.5 -> 2.0, a
# drop -2 -> -4. Alone (augur1-v8obj) it changed nothing in 150 min (policy 31 vs v7's 30 of 176): the episodes seldom
# reached the carry and the release; with --demo-starts they start there.
W_REACH, W_HOLD, W_CARRY, W_PLACE, DROP_PENALTY = 0.3, 0.6, 0.5, 2.0, 4.0
SIG_REACH, SIG_CARRY = 0.05, 0.10
C_RATE, C_LIMIT, C_SELF = 2.0, 1.0, 0.1
TERM_M, DROP_M, REST_MPS, UPRIGHT_COS, MOVED_M = 0.25, 0.08, 0.05, math.cos(math.radians(45)), 0.05
# episodes
LEAD, TAIL, TRACK_STEPS, CHAIN_GAP_S, CHAIN_AFTER = 12, 25, 100, 10.0, 0.5
# PPO
# Object first (2026-11-30): the residual widened so the policy can act (shoulder and elbow 0.05 rad let the hand move
# only 2-3 cm off the replayed path, so the policy equalled replay); about 8 cm now, the wrist and fingers a little more.
RES = {"shoulder": 0.15, "elbow": 0.15, "wrist": 0.30, "finger": 0.20}
# --demo-starts (2026-12-01, DemoStart): held states every DEMO_EVERY steps of the GPU replay, at most DEMO_CAP kept
DEMO_EVERY, DEMO_CAP = 5, 20000
INIT_STD, GAMMA, LAM, CLIP, LR, EPOCHS, MINIBATCH, ENVS_PER_WORKER, ROLLOUT = 0.5, 0.98, 0.95, 0.2, 3e-4, 4, 512, 4, 64
# CAPS smoothness (Mysore et al. 2021) on the residual's mean, in its Gaussian units, added to the PPO loss: temporal
# (one env's consecutive steps, within an episode) and spatial (the obs plus SIG_SPATIAL sd of noise, normalised units).
# Without it the mean chattered more the longer RL ran (arm jerk p90 46 after 34 min, 141-226 after 40 more; L40S
# 2026-11-24); the C_RATE reward term was ~0.005 against ~0.8 of tracking. --smoothness-weight scales both (0: off).
# ponytail: weights chosen (the paper's per-sample squared distance at about 1), not tuned here.
L_TEMPORAL, L_SPATIAL, SIG_SPATIAL = 1.0, 1.0, 0.05  # per sample: the squared distance summed over the joints, then the mean
# PPO hygiene (2026-11-24, as rsl_rl): the learning rate follows the policy's KL per minibatch toward KL_TARGET (x or /
# LR_STEP when over 2x or under 0.5x, within LR_RANGE), and an episode ending on its length (not on a failure) is
# bootstrapped with gamma x its value instead of read as a dead end.
KL_TARGET, LR_STEP, LR_RANGE = 0.05, 1.5, (1e-5, 1e-3)  # --kl-target; 0: the fixed LR (as before 2026-11-24)
# KL_TARGET: rsl_rl's 0.01 is for ~12 actions; with 54 the KL (summed over joints) sat at 0.02-0.03 even at the floor
# rate (H200 A/B 2026-11-24, resumed from the L40S round 1), so 0.01 drove the rate to 1e-5 within one iteration.
# ponytail: 0.05 scaled by the action count, not tuned.
# Checkpoint selection (2026-11-24, rule changed 2026-12-02): at the start, every SELECT_EVERY_S and at the end the
# actor-critic is run closed loop (deterministic, as the evaluation) over the TRAINING stretches only: the held-out ones
# stay unseen by every choice. RL keeps the NEWEST state within the guards (select_key): arm jerk p90 within
# SELECT_JERK_X x the BC policy's on the same stretches, and fingertip error p50 within SELECT_TIP_CAP_M; none within:
# the least jerky. Until 2026-12-02 it kept the lowest fingertip error. Since the v4 controller (2026-11-28) BC tracks
# at replay accuracy, so any residual tracks a little worse, and every run from augur1-v4 on kept its start (a zero
# residual) and discarded its RL. Tracking is a guard here, not the goal: the task reward may move the hand off the
# reference. curve.json: "select".
# The residual's exploration std (Gaussian units, x RES rad) is kept within STD_RANGE at the start (a resumed or warm
# started actor-critic too) and after every optimiser step; --std-max sets the upper bound. The 2026-12-02 noise sweep
# (augur1-v7's deterministic policy plus this noise, 176 paired episodes): task success 40 at 0, 35 at 0.15, 16 at 0.3,
# so training episodes at the old 0.5 seldom succeed and give PPO little task signal.
SELECT_EVERY_S, SELECT_JERK_X, SELECT_TIP_CAP_M, STD_RANGE = 600.0, 1.5, 0.02, (0.05, 1.0)
SMOOTH_W = 1.0  # main() sets it from --smoothness-weight
# Network and batch sizes (--profile): "default" is the laptop recipe; "rental" is opt-in for a rented data-centre GPU
# (wider, deeper nets, bigger PPO minibatches and one more epoch, 4096 worlds unless --worlds). Saved as "net" in bc.pt,
# rl.pt and checkpoint.pt and in metrics.json settings. ponytail: rental sizes picked for an H200, not tuned.
PROFILES = {"default": dict(bc_hidden=512, bc_layers=2, ac_hidden=256, ac_layers=2, ppo_epochs=EPOCHS, mb_div=16, bc_batch=256, worlds=512),
            "rental": dict(bc_hidden=1024, bc_layers=3, ac_hidden=512, ac_layers=3, ppo_epochs=5, mb_div=8, bc_batch=512, worlds=4096)}
NET = dict(PROFILES["default"])  # main() sets it from --profile
# Stand-ins (no object asset): every cup-like item one cylinder, both pans one disc with a handle (robot metres, kg).
CUP = dict(radius=(0.008, 0.06), half=0.05, mass=0.3)  # radius: the object's size prior (shape_grasps), within these
# Grasp shaping (shape_grasps, 2026-11-24): the demos' hands arrive closed on the object (the hand model closes the fingers
# through what they hold: thumb to index 1-3.5 cm at the grasp on twin 1cda6d04), so in replay the robot's palm and
# knuckles knocked every object off its support (0 of 11 grasped). Per pick-and-place, the object gets a real size from its
# name (OBJECT_RADIUS_M, a category prior: not measured; robot metres = real metres, the hand is the real T2's), and the
# active hand's 20 finger joints are reshaped inside the instance window: open to the object's width + PRE_CLEAR_M while
# approaching, closed to GRIP_SQUEEZE x its width from the grasp to the release (the squeeze is the grip force), open again
# after, eased back onto the demo by the window's end. The tracking reference (q, kp) follows the shaped hand; the twin's
# own answers (q_raw, raw_kp: the video term) stay. ponytail: one open pose (all finger joints 0) and a straight blend
# toward the demo's grasp shape, no contact optimisation.
OBJECT_RADIUS_M = {"mug": 0.04, "cup": 0.036, "tumbler": 0.037, "glass": 0.035, "jar": 0.04, "bottle": 0.035, "can": 0.033,
                   "lid": 0.015, "handle": 0.012, "board": 0.01, "plate": 0.01, "tray": 0.01, "sponge": 0.03, "brush": 0.015,
                   "knife": 0.01, "spatula": 0.012, "fork": 0.008, "spoon": 0.008, "towel": 0.02, "bowl": 0.012}
OBJECT_RADIUS_DEFAULT_M, PRE_CLEAR_M, GRIP_SQUEEZE, PRE_STEPS, RELEASE_STEPS = 0.03, 0.03, 0.85, 12, 8
# Approach and retreat (2026-11-24, round 2): in replay the open Wuji fingers, longer than the worker's, swept across the
# object 13-40 steps before the grasp and pushed it 8-14 cm off its support (7 of 8 picks on twin 1cda6d04). While the
# object waits on its support the active hand's arm keypoints (wrist, palm point, index and little bases) hold back
# STANDOFF_M along the object -> palm line of the grasp, easing in over STANDOFF_IN steps, and come straight in along it
# over the last APPROACH_STEPS before the grasp; after the release they back off along the place -> palm line over
# RETREAT_STEPS (ik_arm; a row whose IK misses by over IK_MISS_M keeps the demo). The object itself appears on its
# support only then (inst["show"], APPROACH_STEPS before the grasp): earlier the demo's own path, retargeted onto
# the larger hand, still crossed where it waits. The grip may close past the demo's own
# grasp shape (blend up to GRIP_ALPHA_MAX, joint limits clipped): the demo hand often stays 6-7 cm wide on a cup.
STANDOFF_M, STANDOFF_IN, APPROACH_STEPS, RETREAT_STEPS, IK_MISS_M, GRIP_ALPHA_MAX = 0.06, 8, 10, 10, 0.02, 2.5
# shape_grasps drives the fingers fully closed (GRIP_ALPHA_MAX) from the grasp to the release; with objects in the sim
# fit_holds replaces that with the synthesised grip (synth_grasp, below). Either way the position servo's push past
# contact is the grip force (no measured force: a stiffness choice, see GAINS).
LINE_IN, IK_POSTURE_PULL, GRIP_RAMP = 8, 0.002, 4
# Where the object sits in the hand (v4, 2026-11-25): a power grasp on the palm's side, at a hold offset (n out along the
# palm normal, f toward the fingers, l along the knuckles: hand_frame) from the palm point. Centred between the thumb and
# index tips (round 1) or on the palm -> tip line (round 2) only the fingertips reached it and the grip slipped. The
# default, PALM_FACE_M + radius + FIT_GAP_M out on the knuckle line: the palm's face for a ~10 cm cup with the thumb's
# base links (which cannot fold flat) is ~2.7 cm out (measured on the Booster MJCF: palm surface 1.0-1.1 cm, thumb base
# links and the palm's curve another 1.5 cm over the cup's height); the +normal side is the palm's for the right hand,
# -normal for the left (PALM_SIDE). fit_holds replaces it per pick on the object the sim has: the FIT_F x FIT_L
# candidates, each pushed out along the normal (FIT_N: from, to, step) to the first spot clear of the pre-shaped hand,
# then the fingers closed on it by synth_grasp and simulated (closed without gravity, then FIT_HOLD_STEPS with it). Held:
# it moves under FIT_CREEP_M over the hold's last second and under FIT_DRIFT_M in all (the squeeze pulls a cup up to
# ~2 cm deeper into the palm, then it stays); the held one creeping least wins, else the one moving least.
PALM_FACE_M, PALM_SIDE, FIT_GAP_M, FIT_DRIFT_M, FIT_CREEP_M = 0.027, (-1.0, 1.0), 0.003, 0.04, 0.003
# FIT_PREFER_TURN (2026-11-29): of the holds that keep their place, the one whose object turns least over the hold wins
# (before: the one creeping least). A grip on a line through a cup lets it pivot about that line while its place holds:
# on the elbow-fix twins the stand-in cups and the tumbler turned 25-60 deg in the carry and fell or landed tilted; the
# holds chosen then turned 4-14 deg in the 2 s static hold where others that kept their place turned 1-3. The turn runs
# from the object as put to the hold's end (the closing counts). On since its gate (2026-11-30, v7.sh: on the picks
# whose hold changed, replay success +16 / -9, noise floor 2; augur1-v6 on); False: as before (twin_play sets a run's own).
FIT_PREFER_TURN = True
FIT_F, FIT_L, FIT_N, FIT_CLOSE_STEPS, FIT_HOLD_STEPS = (-0.03, -0.02, -0.01, 0.0, 0.01, 0.02, 0.03), (-0.02, 0.0, 0.02), (0.02, 0.13, 0.005), 10, 50
# The grip (v4, synth_grasp, 2026-11-27): closing every finger toward the demo's grasp shape (up to GRIP_ALPHA_MAX) hit
# the object fingertips first and shoved it 2-10 cm; it held 3 of twin 1cda6d04's 8 picks on their meshes. Now per
# finger, close to contact: fingers 2-5 close joint 1, then 3, then 4, each in GRASP_STEP_RAD steps until a link it
# moves touches the object (the finger wraps it: proximal link first); the thumb's joints 1 and 2 from a THUMB_GRID over
# their ranges, then its joints 3 and 4 closed to contact the same way; the thumb setting whose contact point lies most
# opposite the fingers' (through the object's centre) wins. The closing joints then go GRASP_SQUEEZE_RAD past contact:
# the position servo's push there is the grip force, within Booster's per-joint torque limits (0.18-0.65 N m, unchanged).
# Measured on twin 1cda6d04 (hold test): 7 of 8 held on the stand-ins, 4 of 8 on the meshes (the blend: 6 and 3).
GRASP_STEP_RAD, GRASP_SQUEEZE_RAD, THUMB_GRID, GRASP_TOUCH_M = 0.02, 0.2, (8, 6), 0.004
# The hold squeeze (2026-11-29): the closing joints' 0.2 rad past contact was mostly used up while the fingers closed
# (the object settles 1-3 cm in the hand): on the red mug the fingers then pressed at 4-19 % of their joint-1 torque
# limit, and the first tumbler's grip, carried by the thumb's weak joints 3-4 at their limit, crept out over 1.4 s.
# Once grasped (after kg) the closing joints (fingers 2-5 joints 1, 3, 4; the thumb's 3, 4) go GRASP_HOLD_RAD further
# over GRIP_RAMP steps and hold there to the release; the servo saturates at Booster's torque limits (unchanged).
# Squeezing while closing instead shoved objects before the grip formed (the pan), and relaxing it before the
# lowering dropped the tumbler again. Measured on MuJoCo Warp (v4-bccheck-ref, 5 twins, the 11 picks x 16 small
# draws, paired; two seeds): drops 68 -> 51 and 71 -> 50 of 176 (replay; v4 68 -> 49, 66 -> 45; p <= 0.002), held
# >= 90 % up by 14-20, no grasp lost; placed upright not better (54 -> 39 over the four batches, each n.s.: a cup held
# firmer keeps its tilt when it meets the rack). 0.3 and 0.5 cut no more drops (the servo saturates by ~0.2 rad of
# error at kp 3) and cost more placements. The red mug and the pan still drop: not a grip-force problem.
# fit_holds' hold test is unchanged (it still picks the grip on the 0.2 rad squeeze).
GRASP_HOLD_RAD = 0.15
# Objects at rest (2026-11-29): a twin_objects asset's MJCF body quat is its settle test's end pose (the mesh dropped on
# a table in MuJoCo; manifest asset.sim.settle), while the mesh frame itself stands as the generator made it. TwinEnv,
# GpuVecEnv and fit_holds placed every object with a yaw only, in the mesh frame: the white frosted cup then settled
# 13 deg and slid 2.4 cm before the grasp, and flat lids stood on their edge. With OBJECT_REST an object is placed with
# its yaw on top of that rest rotation, its box (grasp point, height) is taken at rest, and "upright" (task success:
# "as at rest") and the object axis the policies see are its up axis at rest. A stand-in rests at the identity.
# A settle test can also end fallen over: the tall green cup's mesh (a 20 x 5 x 3.5 cm slab) tipped 97 deg. An asset of
# a standing kind (STANDING_PRIORS) that tipped more than REST_TIP_MAX_DEG would make the task a lying cup the demo
# never had, so its instance gets the grip-sized stand-in instead (labelled). The heading about the vertical is the
# drop's, as arbitrary as the mesh frame's was. False: as before (twin_play sets a run's own: off for runs before it).
OBJECT_REST = True
# The shaped arm's steps (2026-11-29): standoff's per-row IK falls back toward the demo's pose (or mixes toward it) where
# the arm cannot reach the planned one, and those rows jumped up to 0.6-1.5 rad in one 25 Hz step (every pick that
# dropped; the two white cups, which never dropped, stay under 0.15, partly because their releases came before any
# carry: see MIN_CARRY_M). The arm's joints are capped at ARM_SLEW_RAD per step
# outward from the grasp row (kept), past the window until caught up (at most ARM_SLEW_CATCHUP rows). Measured as a
# hook on MuJoCo Warp (augur1-v4 on the elbow-fix twins, 11 picks x 16 small draws, paired, seed 7): drops 62 -> 39
# replay and 55 -> 35 v4 (p < 0.001 each); held >= 90 % and placed within noise. 0: off (twin_play sets a run's own).
ARM_SLEW_RAD, ARM_SLEW_CATCHUP = 0.12, 25
# The release (2026-11-29): find_instances took the hand's slowest moment in a segment's second half, which on the
# elbow-fix rebuilt twins fell before the carry for the white frosted cups (8 and 10 steps after the grasp, the palm
# 2-5 cm from it: let go where it was picked up, never placed; on the v3 twins 27 steps and 12 cm). A release is now the
# slowest moment the palm has carried the object at least MIN_CARRY_M from its grasp position, if any; 0: off
# (twin_play sets a run's own).
MIN_CARRY_M = 0.08
REST_TIP_MAX_DEG = 30.0
STANDING_PRIORS = ("cup", "mug", "glass", "tumbler", "bottle", "can", "jar")
OPEN_APPROACH = True
# Approach from above, lift, lower, release (v4): the hand comes down onto the waiting object from STANDOFF_M straight
# above its grasp pose (an upright object then slides into the hand along its own axis: whatever of the pre-shaped hand
# is over the object's footprint at the grasp is above it, so the way down is clear; from the side, the forward-curled
# thumb tip shoved it 1-1.5 cm out of the palm). While held, the object stays at least LIFT_M over its grasp height
# (risen over LIFT_STEPS: the demos' hands often dipped 3-4 cm right after the grasp and dragged it through its support)
# until LOWER_STEPS before the release, then comes down to PRESS_M under the release pose, held there while the fingers
# open (the rack floor is at its bottom at the release: RACK_GAP_M), and the hand backs straight up.
LIFT_M, LIFT_STEPS, LOWER_STEPS, PRESS_M, RACK_GAP_M = 0.05, 8, 8, 0.005, 0.0# The hand lagged its reference ~1.4 cm on the way down: the descent ends PRE_STEPS before the grasp, where the fingers
# start closing, and the arm holds the grasp pose while they do; the lowering ends LOWER_SETTLE steps before the release.
# The rack floor appears as the lowering starts (RACK_LEAD before the release; earlier it could cut through the object
# still waiting on its support when the demo let go close to where it picked up).
LOWER_SETTLE = 4
# The scene around a pick-and-place (v4, 2026-11-27): a knocked object fell ~1 m to the floor plane, and a place point
# at or under its pick point (the demo's frame turns with the head) pressed the held object into its own pick support,
# wrenching it out of the hand. Now one counter per run (a slab COUNTER_HALF_M square, objects only, like the supports)
# at a height measured from the run's picks and places (set_counter): under its lowest support by DROP_M and an object's
# height, so a knocked object lands on it, still counts as dropped and no support is cut through; each pick support is taken away once the held object's
# bottom is PICK_CLEAR_M over it (a simplification: the twin gives no room to keep it in); the rack floor is
# RACK_FLOOR_HALF_M square (was 0.2) while the target counted as placed stays the 0.2 m one (success is not loosened).
COUNTER_HALF_M, PICK_CLEAR_M, RACK_FLOOR_HALF_M, RACK_LOWER_MAX_M = 1.0, 0.02, 0.3, 0.1
# The grip forms before the lift: the arm holds the grasp pose LIFT_DELAY steps (the squeeze ramp and 2 more), then lifts,
# the demo's own motion fading back in over the lift (it had dragged the object sideways as the fingers closed).
LIFT_DELAY = GRIP_RAMP + 2
RACK_LEAD = LOWER_SETTLE + LOWER_STEPS
UP = np.array([0.0, 0.0, 1.0])
PAN = dict(radius=0.10, half=0.015, handle=(0.07, 0.012, 0.01), mass=0.4)
BEAT_S, GPU_WAIT_S, VIDEO_STEPS = 20, float(os.environ.get("AUGUR_TWIN_GPU_WAIT_S", 600)), 300
OBJECT_BIT = 1 << 5
PEN_M = 0.0  # a reference pose whose hand or arm is this deep inside the robot's own body is not scored (was 0.01
#              to 2026-11-20; any depth now, and the closed-loop replay's own self-contacts as well: see prepare)
MASK_TRACK_W = 0.1  # RL tracking reward on such a masked side, of its full weight (C_SELF still charges any self-contact)
# Smoothing the policy (train and eval alike): ACT temporal ensembling of the overlapping chunks (a chunk made `age`
# steps ago weighs exp(ENSEMBLE_K * age) against the newest: ACT's w_i = exp(-k i), w_0 the oldest), then a slew limit
# on the final target: per joint SLEW_MARGIN x the reference's own p99 step on scored training steps, at least SLEW_MIN.
ENSEMBLE_K, SLEW_MARGIN, SLEW_MIN = 0.01, 1.5, 0.02  # -, -, rad per control step
# The target's low-pass (v4, 2026-11-27): v3's play files had jerk p90 about twice the reference's on the arm and
# fingers and 2-3x on the wrist, and its grips reversed closing direction 0.35-1.06 times a second while holding (the
# reference: never). Each target moves TARGET_ALPHA of the way from the last one (a first-order low-pass) before the
# slew limit (ref.alpha; None: off). Measured with v3's own policy (CPU MuJoCo, 2026-11-27): 0.7 cut jerk p90 7-19 %
# for +0.06-0.08 cm fingertip error; 0.5 cut it 17-33 % for +0.13-0.28 cm (motion logger, 5 twins: p90 -6..-11 %
# and -18..-22 %; its flagged spikes and the palm flips in tracked stretches follow the twins' own answers either
# way). An acceleration limit on the target's step made jerk and tracking worse (wrist +17-36 %, +0.4-2 cm): dropped.
TARGET_ALPHA = 0.7
# Fingers (v4): while held, v3's grips reversed their closing direction 0.3-0.5 times a second where replaying the
# reference's own grip never did: small corrections back and forth. Each finger target moves only by what its change
# exceeds FINGER_BACKLASH_RAD (a backlash: continuous, no jumps; a wobble smaller than it is ignored) (ref.backlash;
# None: off), only around grasps (grasp_backlash: PRE_STEPS before each grasp to RELEASE_STEPS after its release,
# easing in and out over BACKLASH_EDGE steps). With the low-pass, 0.04 halved v3's reversals (0.36 -> 0.18 /s,
# 1cda6d04); replaying the reference through both (MuJoCo Warp): picks 1/8 and holds 3/8 as without, fingertips +0.6 /
# +0.8 cm (train / held-out) of lag. One BC policy played on 5 twins (MuJoCo Warp, 2026-11-28): reversals while held
# 0.48 -> 0.17 /s with it; applied everywhere it also raised finger jerk p90 over the whole play 35 % (44 -> 59 rad/s^3:
# free finger motion sticks and slips), around grasps only it did not (44.4), +8 % within the grasps.
FINGER_BACKLASH_RAD = 0.04
BACKLASH_EDGE = 10
# The low-pass, the finger backlash and the slew limit act on the target's deviation from the reference's answer for the
# target's step (FILTER_AROUND "reference+slew", 2026-11-28; ref.filter_around), not on the target itself (None: every
# run before; "reference": the low-pass and backlash only, the slew still on the target, runs of 2026-11-28 before
# 22:00 UTC): the demo's own motion passes unfiltered (no lag; the grip's squeeze exactly) and only the policy's
# corrections are smoothed. twin_play plays each run with its own. The slew on the target itself clipped the demo's own
# fastest steps, finger closures most: with the BC's network removed, its targets were 0.29 cm (keypoints) off the
# demo's answers on held-out steps against 0.08 cm without the slew, and the closed-loop fingertip error was 0.70 cm
# against replay's 0.32, nearly all of it in a tail in two twins (medians 0.19 against 0.21). The reference's own steps
# then pass with no rate limit, as in replay: a joint-velocity cap for a real robot belongs in its runtime-safety layer.
FILTER_AROUND = "reference+slew"
AROUND = ("reference", "reference+slew")  # the filter_around values that act around the reference
# What a deployment must apply around the networks, in this order (Smoother; saved with the smoothing settings)
CONTROLLER_ORDER = ("temporal ensemble", "+ residual", "finger backlash", "low-pass", "slew limit", "gap band", "joint limits")
FLIP_RAD = 0.005  # jitter metrics: a direction flip counts when both steps move the joint more than this (rad)
NINFO = 32  # step info: per side (arm err, finger err, palm m, tips m, scored) x2, selfcol, phase, grip, inside,
#            released, resting, upright, dropped, lift, reward, instance, side, sim unstable, per side (approach deg,
#            closing deg) x2, per side palm flagged x2, per side video reprojection px x2 (-1: no measured landmarks),
#            time limit (1: the episode ended on its length, not on a failure: PPO bootstraps it)
# The video term (video_terms): the robot hand's keypoints projected through the twin's camera at that picture (its
# head pose samples[].head p, q and its lens: estimated / assumed, not measured) against the 2D landmarks the hand model
# found in that picture (measured). Robot keypoints to 21-point landmarks: the palm point (finger3_link1, where the
# twin's IK puts the worker's middle knuckle) to middleMCP, the index and little bases to their MCPs, the five link4 tips
# to the tips. The retarget copies the worker's finger directions at the robot's own finger lengths from the robot's
# bases, so bases and tips are off by the hands' difference even at the twin's own answers (headline.video_reference).
# The wrist landmark is left out: the retarget never puts the robot's wrist on it (the T2 palm at the worker's scale is longer).
VID_LM = (9, 5, 17, 4, 8, 12, 16, 20)  # 21-point layout index of keypoints 1..8 (PALM, index base, little base, tips)
# W_VID per side measured; robust (Cauchy) kernel 1 / (1 + (px / (SIG_VID x hand size px))^2), hand size the detected
# landmarks' box diagonal; landmarks weighed by their confidence. ponytail: W_VID chosen by two 8-min CPU runs on d5c62212.
W_VID, SIG_VID, VID_OK_PX, VID_CAP_PX = 0.3, 0.25, 30.0, 2000.0
# The palm flag (as local/twin_dataset.py's mask.robot_pose_ok): a twin answer is palm_ok when its palm point reached
# (t2.reach_error_m <= robot.reach_ok_m) and both palm axes are within PALM_OK_DEG of the worker's. Flagged rows (seen,
# not palm_ok) keep PALM_W_FLAGGED of their arm joints' weight in BC and in the RL pose term (the arm still follows the
# position), and the RL reward's palm term (W_PALM, SIG_ANG) asks for the WORKER's palm axes, not the IK label's.
PALM_OK_DEG, PALM_W_FLAGGED, W_PALM, SIG_ANG = 15.0, 0.1, 0.3, 20.0
CKPT_EVERY_S, MAX_MINUTES = 300.0, 180.0
# --reference: what BC imitates, RL tracks and every error is measured against. "raw": the twin's T2 answers;
# "cleaned": local/twin_clean.py (augur.twin-clean.v2), the playback's arm smoother and hand prior on the same answers.
REFERENCES = ("raw", "cleaned")
# --randomize (dr_sample): per RL training episode, robot metres. ponytail: "a few cm / degrees / percent", picked for
# robustness, not identified on a T2 or measured on the real objects; friction scales every geom (MuJoCo takes the
# larger of a contact pair's, so scaling the object's alone would hide under the hand's 1.0); a mass change leaves the
# compiled invweight0 (constraint softness scaling) nominal, in both sims alike (no mj_setConst per episode).
# 2026-11-24 (user: duplicated, semi-synthetic environments, more training): ranges widened from object 0.02 m / 10 deg,
# cup radius 0.9-1.1, mass 0.7-1.3, friction 0.7-1.3, gains 0.85-1.15, trunk 0.01 m. ponytail: chosen, not tuned.
DR = {"object_xy_m": 0.04, "object_yaw_deg": 20.0, "cup_radius_scale": (0.8, 1.2), "object_mass_scale": (0.5, 1.5),
      "friction_scale": (0.5, 1.5), "gain_scale": (0.8, 1.2), "trunk_m": 0.02,
      "obs_q_rad": 0.01, "obs_qd_rad_s": 0.1, "obs_keypoint_m": 0.005}
DR_FIELDS = ("body_pos", "body_mass", "body_subtreemass", "body_inertia", "geom_size", "geom_aabb", "geom_rbound",
             "geom_friction", "actuator_gainprm", "actuator_biasprm")  # the model fields a draw sets (MuJoCo Warp batches each)
# --synth (make_synthetic): how far a variant moves the object's start and the target (robot metres, uniform per axis,
# and a turn about the vertical); a --synth-focus instance gets SYNTH_FOCUS_X x the variants; a variant whose IK misses
# its moved hand keypoints by more than SYNTH_IK_M anywhere is not generated. ponytail: ranges picked, not tuned.
# 2026-11-24: widened from 0.03 m / 15 deg for object and target (more varied semi-synthetic demos; each is still kept
# only where the trainer's own task_outcome says success). ponytail: chosen, not tuned.
SYNTH = {"object_xy_m": 0.06, "object_yaw_deg": 30.0, "target_xy_m": 0.06, "target_yaw_deg": 30.0}
SYNTH_FOCUS_X, SYNTH_IK_M, IK_ITERS, IK_DAMP = 3, 0.01, 40, 0.02
GATE_SCHEMA = "augur.twin-train.gate.v1"


def part(name: str) -> str:
    return next(p for p, _, _ in GAINS if p in name)


# ---- status ------------------------------------------------------------------------------------------------
class Status:
    """--status: the status JSON, rewritten every BEAT_S s so a watcher sees life; also one line per change on stdout."""

    def __init__(self, path):
        self.path, self.fields, self.t0 = (Path(path) if path else None), {}, time.monotonic()
        self.lock = threading.Lock()
        if self.path:
            threading.Thread(target=self._beat, daemon=True).start()

    def __call__(self, state, progress, message, stage=None, **extra):
        progress = min(progress, 99) if state == "running" else progress  # 100 only when complete
        self.fields = dict(state=state, progress=int(round(progress)), message=message, stage=stage, **extra)
        self._write()
        print(f"[{time.monotonic() - self.t0:5.0f} s] {progress:3.0f}% {message}", flush=True)

    def _write(self):
        if self.path:
            with self.lock:
                write(self.path, **self.fields, elapsed_s=round(time.monotonic() - self.t0))

    def _beat(self):
        while True:
            time.sleep(BEAT_S)
            if self.fields:
                self._write()


# ---- the demo ----------------------------------------------------------------------------------------------
def load_twin(path, reference: str = "raw") -> SimpleNamespace:
    """The twin's T2 answers on a 25 Hz grid: q (K, 54; NaN where a side is not seen), per-joint weights, seen.
    reference "cleaned": q is local/twin_clean.py's labelled transform of those answers (q_raw keeps them)."""
    if reference not in REFERENCES:
        raise ValueError(f"reference {reference!r}: one of {REFERENCES}")
    path = Path(path)
    twin = json.loads(path.read_text())
    robot, samples = twin.get("robot") or {}, twin["samples"]
    names = [n for s in SIDES for n in robot["joints"][s] + robot["hand"]["joints"][s]]
    if names != NAMES:
        raise ValueError("the twin's robot is not the T2 with Wuji hands (robot.joints / robot.hand.joints differ)")
    t = np.array([s["t"] for s in samples], float)
    video_s = np.array([(s.get("photo") or {}).get("t_s", np.nan) if (s.get("photo") or {}).get("video", 0) == 0 else np.nan
                        for s in samples], float)
    grid = np.arange(0.0, t[-1] + 1e-9, DT)
    i = np.clip(np.searchsorted(t, grid), 1, len(t) - 1)
    i -= (grid - t[i - 1]) < (t[i] - grid)
    near = np.abs(t[i] - grid) <= NEAR_S
    K = len(grid)
    q, w, seen, kinds = np.full((K, NJ), np.nan), np.zeros((K, NJ)), np.zeros((K, 2), bool), Counter()
    palm_ok, waxes = np.zeros((K, 2), bool), np.full((K, 2, 2, 3), np.nan)  # waxes: the worker's palm (distal, palmar)
    reach_ok = float(robot.get("reach_ok_m", 0.02))
    turns = []  # (|lean|, |yaw|) deg of the twin's T2 trunk per placed hand
    lens_j = twin.get("lens") or {}
    lens = (np.array(lens_j["k"], float), np.array((lens_j.get("dist") or [0.0] * 4)[:4], float)) if lens_j.get("k") else None
    cam_r, cam_p, turn_k = np.tile(np.eye(3), (K, 1, 1)), np.zeros((K, 3)), np.tile(np.eye(3), (K, 1, 1))
    uv, uvc = np.zeros((K, 2, len(VID_LM), 2)), np.zeros((K, 2, len(VID_LM)))  # uvc 0: no measured landmark
    hand_px, own_px = np.ones((K, 2)), np.full((K, 2), np.nan)
    w_mcp = np.full((K, 2, 3), np.nan)  # the worker's middle knuckle (worker frame) where the picture has that hand's landmarks
    conf, offpic = np.zeros((K, 2)), np.zeros((K, 2), bool)  # the cleaned reference's anchor weights and off-picture wrists
    if reference == "cleaned":
        import twin_clean
    for k in np.flatnonzero(near):
        s = samples[i[k]]
        for j, side in enumerate(SIDES):
            a = (s.get(side) or {}).get("t2")
            if not a:
                continue
            cols = slice(NS * j, NS * j + NS)
            q[k, cols] = [*a["q"], *a["hand_q"]]
            seen[k, j] = True
            if reference == "cleaned":
                offpic[k, j] = twin_clean.offpicture(s.get(side), lens_j.get("image_size"))
                conf[k, j] = twin_clean.anchor_weight(a, offpic[k, j])
            kinds[f"{side} {a.get('kind')}"] += 1
            w[k, cols] = KIND_WEIGHT.get(a.get("kind"), 0.0)
            if a.get("target_inside_body"):  # the solver missed on purpose (target reachable only through the trunk): not a demo
                w[k, cols] = 0.0
                kinds[f"{side} target_inside_body"] += 1
            palm_ok[k, j] = (a.get("reach_error_m", 1.0) <= reach_ok and a.get("approach_error_deg", 180.0) <= PALM_OK_DEG
                             and a.get("closing_error_deg", 180.0) <= PALM_OK_DEG)
            if not palm_ok[k, j]:  # the IK label points the palm the wrong way: imitate its arm a little only
                w[k, NS * j:NS * j + 7] *= PALM_W_FLAGGED
            if s[side].get("wrist_q"):  # palm frame: y wrist -> middle knuckle (distal), z out of the palm (palmar)
                rot = _quat_xyzw(s[side]["wrist_q"])
                joints = s[side].get("joints") or []
                # distal as the twin's IK took it: wrist -> middle knuckle (joint 9), else the palm frame's y
                distal = (np.subtract(joints[9], joints[0]) if len(joints) > 9 and joints[0] and joints[9] else rot[:, 1])
                distal = distal / np.linalg.norm(distal)
                palmar = rot[:, 2] - (rot[:, 2] @ distal) * distal
                # The twin's T2 solved each arm with its trunk leaned and yawed (t2_head.lean_deg / yaw_deg; yaw absent on
                # older twins); the sim's trunk is upright and unturned, so the worker's axes go into that trunk's frame.
                head = s.get("t2_head") or {}
                lean, yaw = math.radians(head.get("lean_deg") or 0.0), math.radians(head.get("yaw_deg") or 0.0)
                turn = np.array([[math.cos(yaw), -math.sin(yaw), 0], [math.sin(yaw), math.cos(yaw), 0], [0, 0, 1]]) @ \
                    np.array([[math.cos(lean), 0, math.sin(lean)], [0, 1, 0], [-math.sin(lean), 0, math.cos(lean)]])
                waxes[k, j] = [turn.T @ distal, turn.T @ (palmar / np.linalg.norm(palmar))]
                turns.append((abs(math.degrees(lean)), abs(math.degrees(yaw))))
            for f, miss in (a.get("finger_tip_miss_m") or {}).items():
                if miss is None:  # the worker's finger was not all placed: its joints are the previous answer
                    w[k, NS * j + 3 + 4 * int(f):NS * j + 7 + 4 * int(f)] = 0.0
        # the video: this picture's camera, the T2 trunk's turn, and per side the measured 2D landmarks
        head, th = s.get("head") or {}, s.get("t2_head") or {}
        if head.get("q") and head.get("p"):
            cam_r[k], cam_p[k] = _quat_xyzw(head["q"]), head["p"]
            turn_k[k] = _turn(th.get("lean_deg"), th.get("yaw_deg"))
        for j, side in enumerate(SIDES):
            x = s.get(side) or {}
            pts = [p if p else None for p in x.get("joints_2d") or []]
            if len(pts) != 21 or not (head.get("q") and head.get("p")) or not all(pts[i] for i in VID_LM):
                continue
            uv[k, j] = [pts[i][:2] for i in VID_LM]
            uvc[k, j] = [pts[i][2] if len(pts[i]) > 2 else 1.0 for i in VID_LM]
            allp = np.array([p[:2] for p in pts if p], float)
            hand_px[k, j] = float(np.linalg.norm(allp.max(axis=0) - allp.min(axis=0)))
            js = x.get("joints") or []
            if len(js) == 21 and js[9]:
                w_mcp[k, j] = js[9]
            if lens is not None and len(js) == 21 and all(js[i] for i in VID_LM):  # the twin's own 3D hand, same camera: the lift's floor
                own = project(np.asarray([x["joints"][i] for i in VID_LM], float) @ cam_r[k] - cam_p[k] @ cam_r[k], *lens)
                own_px[k, j] = float((uvc[k, j] * np.linalg.norm(own - uv[k, j], axis=1)).sum() / max(uvc[k, j].sum(), 1e-9))
    ok = np.isfinite(video_s)
    dt = np.diff(t)
    src = twin.get("source") or {}
    q_raw, flags, ref_note = q.copy(), np.zeros((K, 2), int), {"variant": "raw", "what": "the twin's own T2 answers"}
    if reference == "cleaned":  # the arm RTS-smoothed by confidence, the fingers on the human-hand prior; gaps stay NaN
        arm, hand = q.reshape(K, 2, NS)[:, :, :7], q.reshape(K, 2, NS)[:, :, 7:]
        ca, ch, flags, stats = twin_clean.clean(grid, arm, hand, conf, offpic, twin_clean.geometry())
        q = np.concatenate([ca, ch], axis=2).reshape(K, NJ)
        ref_note = {"variant": "cleaned", **twin_clean.provenance(stats)}
    return SimpleNamespace(
        path=path, K=K, t=grid, q=q, q_raw=q_raw, ref_flags=flags, reference=reference, w=w, seen=seen, palm_ok=palm_ok, waxes=waxes, scale=float(robot.get("scale", 1.0)),
        video_t=(video_s[ok], t[ok]), lens=lens if uvc.any() else None, cam_r=cam_r, cam_p=cam_p, turn=turn_k, uv=uv, uvc=uvc,
        hand_px=hand_px, own_px=own_px, w_mcp=w_mcp, w_vid=W_VID,
        neck_m=(twin.get("body") or {}).get("neck_height_m"),
        pivot=None if robot.get("pivot_m") is None else np.array([robot["pivot_m"][0], -robot["pivot_m"][2], robot["pivot_m"][1]], float),
        lens_note={k_: lens_j.get(k_) for k_ in ("kind", "source", "image_size")} if lens_j else None,
        provenance={"twin": str(path), "twin_id": path.parent.name, "schema": twin.get("schema"),
                    "capture_id": src.get("capture_id"), "run": src.get("run"), "device": src.get("device"),
                    "synthetic_twin": bool(twin.get("synthetic")), "reference": ref_note, "robot_model": robot.get("model"),
                    "robot_scale": robot.get("scale"), "samples": len(samples),
                    "sample_dt_s_p50_max": [round(float(np.median(dt)), 4), round(float(dt.max()), 3)] if len(dt) else None,
                    "grid": f"{FPS} Hz, nearest sample within {NEAR_S} s ({int(near.sum())} of {K} steps have one)",
                    "kinds": dict(kinds),
                    "t2_trunk_turn": {"lean_deg_max": round(max((x[0] for x in turns), default=0.0), 1),
                                      "yaw_deg_max": round(max((x[1] for x in turns), default=0.0), 1),
                                      "use": "the twin's T2 trunk lean and yaw (samples[].t2_head) taken out of the worker's palm "
                                             "axes: the sim's trunk is fixed upright and unturned, its arm joints are the twin's"}})


def _quat_xyzw(qv) -> np.ndarray:
    x, y, z, w = (float(v) for v in qv)
    n = math.sqrt(x * x + y * y + z * z + w * w)
    x, y, z, w = x / n, y / n, z / n, w / n
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def _turn(lean_deg, yaw_deg) -> np.ndarray:
    """The twin's T2 trunk turn (worker_twin.T2Arms._lean): yaw about +Z after a forward lean about +Y."""
    lean, yaw = math.radians(lean_deg or 0.0), math.radians(yaw_deg or 0.0)
    return np.array([[math.cos(yaw), -math.sin(yaw), 0], [math.sin(yaw), math.cos(yaw), 0], [0, 0, 1]]) @ \
        np.array([[math.cos(lean), 0, math.sin(lean)], [0, 1, 0], [-math.sin(lean), 0, math.cos(lean)]])


def project(pc, k, dist) -> np.ndarray:
    """(..., 3) camera-frame points (OpenCV optical: +Z ahead) -> (..., 2) raw picture pixels through the OpenCV lens
    (k1 k2 p1 p2), as cv2.projectPoints. Points less than 5 cm ahead, or past where the lens model folds back (its radial
    map stops growing: with a negative k2 a point far off axis would land near the centre again), come out NaN.
    k (..., 3, 3) and dist (..., 4) may carry leading axes that broadcast against pc's (one lens per joined run)."""
    z = pc[..., 2]
    front = z > 0.05
    x, y = pc[..., 0] / np.where(front, z, 1.0), pc[..., 1] / np.where(front, z, 1.0)
    k1, k2, p1, p2 = np.moveaxis(np.asarray(dist), -1, 0)
    r2 = x * x + y * y
    rad = 1 + k1 * r2 + k2 * r2 * r2
    front &= 1 + 3 * k1 * r2 + 5 * k2 * r2 * r2 > 0  # d(r rad)/dr > 0
    xd, yd = x * rad + 2 * p1 * x * y + p2 * (r2 + 2 * x * x), y * rad + p1 * (r2 + 2 * y * y) + 2 * p2 * x * y
    uv = np.stack([k[..., 0, 0] * xd + k[..., 0, 1] * yd + k[..., 0, 2], k[..., 1, 1] * yd + k[..., 1, 2]], axis=-1)
    return np.where(front[..., None], uv, np.nan)


def video_terms(ref, t, kp, measured=False) -> tuple[np.ndarray, np.ndarray]:
    """The video term for n robots at grid steps t (n,) with keypoints kp (n, 2 NK, 3), sim frame: (reward (n,),
    px (n, 2): per side the confidence-weighted mean pixel error of its matched keypoints, -1 where the picture has no
    measured landmarks of that hand). TwinEnv.step calls this; twin_gpu.GpuVecEnv.step its torch twin, video_terms_torch."""
    n = len(t)
    if ref.lens is None or ref.w_vid is None:
        return np.zeros(n), np.full((n, 2), -1.0)
    pts = kp.reshape(n, 2, NK, 3)[:, :, 1:]  # PALM, the two bases, the five tips: VID_LM's order
    pc = np.einsum("nij,nskj->nski", ref.cam_A[t], pts) + ref.cam_b[t][:, None, None]
    if getattr(ref, "cam_off", None) is not None:  # the wrist anchor's offset taken off (prepare)
        pc = pc - ref.cam_off[t][:, :, None]
    lens = ref.lens if getattr(ref, "lens_k", None) is None else (ref.lens_k[t][:, None, None], ref.lens_d[t][:, None, None])
    e = np.linalg.norm(project(pc, *lens) - ref.uv[t], axis=-1)
    e = np.minimum(np.nan_to_num(e, nan=VID_CAP_PX), VID_CAP_PX)  # behind the camera: the cap
    c = (ref.uvc if measured else getattr(ref, "uvc_rw", ref.uvc))[t]  # uvc_rw: 0 in shaped grasp windows
    cs = c.sum(-1)
    valid = cs > 0
    px = np.where(valid, (c * e).sum(-1) / np.maximum(cs, 1e-9), -1.0)
    kern = (c / (1 + (e / (SIG_VID * ref.hand_px[t][..., None])) ** 2)).sum(-1) / np.maximum(cs, 1e-9)
    r = ref.w_vid * (kern * valid).sum(1) / np.maximum(valid.sum(1), 1)
    return r, px


def video_terms_torch(ref, t, kp):
    """video_terms (and project) on torch tensors, for twin_gpu.GpuVecEnv: ref carries the same per-step arrays as
    tensors on kp's device (cam_A, cam_b, uv, uvc, hand_px; lens as a (k, dist) pair, or lens_k / lens_d per step),
    t (n,) long, kp (n, 2 NK, 3). The same math in float32; the numpy one stays TwinEnv's."""
    import torch

    n = len(t)
    if ref.lens is None or ref.w_vid is None:
        return kp.new_zeros(n), kp.new_full((n, 2), -1.0)
    pts = kp.reshape(n, 2, NK, 3)[:, :, 1:]  # PALM, the two bases, the five tips: VID_LM's order
    pc = torch.einsum("nij,nskj->nski", ref.cam_A[t], pts) + ref.cam_b[t][:, None, None]
    if getattr(ref, "cam_off", None) is not None:  # the wrist anchor's offset taken off (prepare)
        pc = pc - ref.cam_off[t][:, :, None]
    k, dist = ref.lens if getattr(ref, "lens_k", None) is None else (ref.lens_k[t][:, None, None], ref.lens_d[t][:, None, None])
    z = pc[..., 2]
    front = z > 0.05
    zz = torch.where(front, z, 1.0)
    x, y = pc[..., 0] / zz, pc[..., 1] / zz
    k1, k2, p1, p2 = dist.unbind(-1)
    r2 = x * x + y * y
    rad = 1 + k1 * r2 + k2 * r2 * r2
    front = front & (1 + 3 * k1 * r2 + 5 * k2 * r2 * r2 > 0)  # d(r rad)/dr > 0
    xd, yd = x * rad + 2 * p1 * x * y + p2 * (r2 + 2 * x * x), y * rad + p1 * (r2 + 2 * y * y) + 2 * p2 * x * y
    uv = torch.stack([k[..., 0, 0] * xd + k[..., 0, 1] * yd + k[..., 0, 2], k[..., 1, 1] * yd + k[..., 1, 2]], -1)
    uv = torch.where(front[..., None], uv, float("nan"))
    e = torch.clamp(torch.nan_to_num((uv - ref.uv[t]).norm(dim=-1), nan=VID_CAP_PX), max=VID_CAP_PX)  # behind the camera: the cap
    c = getattr(ref, "uvc_rw", ref.uvc)[t]  # as video_terms: 0 in shaped grasp windows
    cs = c.sum(-1)
    valid = cs > 0
    px = torch.where(valid, (c * e).sum(-1) / cs.clamp(min=1e-9), -1.0)
    kern = (c / (1 + (e / (SIG_VID * ref.hand_px[t][..., None])) ** 2)).sum(-1) / cs.clamp(min=1e-9)
    r = ref.w_vid * (kern * valid).sum(1) / valid.sum(1).clamp(min=1)
    return r, px


def axis_errors(robot, worker) -> np.ndarray:
    """(..., 2) degrees between the robot's and the worker's palm axes (distal: approach; palmar: closing, signed),
    both (..., 2, 3) unit vectors."""
    return np.degrees(np.arccos(np.clip(np.sum(robot * worker, axis=-1), -1.0, 1.0)))


def step_at(ref, seconds: float) -> int:
    """Grid step of a video time (the task segments' clock: the twin's photo.t_s)."""
    xs, ts = ref.video_t
    tt = float(np.interp(seconds, xs, ts)) if len(xs) > 1 else seconds
    return int(np.clip(round(tt / DT), 0, ref.K - 1))


def prepare(ref, sim, segments: dict | None) -> None:
    """Fill, weight, split and segment the reference, in place: q slid and eased to rest where unseen, keypoints by FK, scored steps,
    train / val, the pick-and-place instances and the drawn sink's place."""
    K = ref.K
    ref.last = np.full(K, K - 1)  # the last step of each step's run (join: several runs end to end)
    held = ref.q.copy()  # the raw answers held through gaps: branch flips are found on these (a slide would hide them)
    for j in range(2):
        cols = slice(NS * j, NS * j + NS)
        if not ref.seen[:, j].any():
            ref.q[:, cols] = sim.default[cols]
            ref.waxes[:, j] = [[1.0, 0.0, 0.0], [0.0, 0.0, -1.0]]
            continue
        idx = np.where(ref.seen[:, j], np.arange(K), 0)
        np.maximum.accumulate(idx, out=idx)
        first = int(np.argmax(ref.seen[:, j]))
        idx[:first] = first
        held[:, cols] = ref.q_raw[idx, cols]  # raw even for the cleaned reference: smoothing must not hide a flip
        # unseen gaps: the last answer slides linearly to the next one, and from UNSEEN_HOLD_S into the gap towards the
        # robot's rest pose (fully there UNSEEN_BLEND_S later). Holding a mid-reach answer through a 15 s gap made the
        # replay and the policy park the arm against the waist and hip (12db572f-era twins; d5c62212: 71 % of replay
        # self-contact steps were unscored ones).
        k = np.arange(K)
        last_seen = int(np.flatnonzero(ref.seen[:, j])[-1])
        nxt = np.minimum.accumulate(np.where(ref.seen[:, j], k, K)[::-1])[::-1]
        nxt[nxt >= K] = last_seen
        a = np.where(k < first, np.inf, k - idx).astype(float)  # steps since the last seen answer
        b = np.where(k > last_seen, np.inf, nxt - k).astype(float)  # steps to the next one
        both = np.isfinite(a) & np.isfinite(b) & (a + b > 0)
        lin = np.where(both, a / np.where(both, a + b, 1.0), np.where(np.isfinite(b) & ~np.isfinite(a), 1.0, 0.0))[:, None]
        q = (1 - lin) * ref.q[idx, cols] + lin * ref.q[nxt, cols]
        rest = np.clip((np.minimum(a, b) * DT - UNSEEN_HOLD_S) / UNSEEN_BLEND_S, 0.0, 1.0)[:, None]
        ref.q[:, cols] = (1 - rest) * q + rest * sim.default[cols]
        ref.unseen_rest_steps = getattr(ref, "unseen_rest_steps", {})
        ref.unseen_rest_steps[SIDES[j]] = int((rest[:, 0] >= 1.0).sum())
        ref.waxes[:, j] = ref.waxes[idx, j]
    ref.has_axes = ~np.isnan(ref.waxes).any(axis=(2, 3))  # a hand without wrist_q: no palm term, not in the palm shares
    ref.waxes[np.isnan(ref.waxes)] = 0.0
    ref.flagged = ref.seen & ~ref.palm_ok
    jumps = 0
    for j in range(2):
        step = np.abs(np.diff(held[:, NS * j:NS * j + 7], axis=0)).max(axis=1)
        smear = int(math.ceil(3 * REF_SMOOTH_S / DT))  # the low-pass below spreads a jump this far back
        for k in np.flatnonzero(step > BRANCH_RAD) + 1:
            ref.w[max(k - smear, 0):k + SETTLE_STEPS, NS * j:NS * j + NS] = 0.0
            jumps += 1
    # The twin's hands jitter (palm speed p99 3.3 m/s on 12db572f; reaching peaks near 1.5): a short low-pass on the
    # joint answers, so the robot is not asked to swat at estimation noise. The jumps above were found before it.
    # ponytail: one filter over the whole track, so held and unscored answers bleed ~3 sigma into scored neighbours.
    from scipy.ndimage import gaussian_filter1d

    raw_kp = ref.raw_kp = fk(sim, np.clip(np.where(np.isnan(ref.q_raw), ref.q, ref.q_raw), sim.lo, sim.hi))  # the twin's own answers where seen
    ref.q = np.clip(gaussian_filter1d(ref.q, REF_SMOOTH_S / DT, axis=0, mode="nearest"), sim.lo, sim.hi)
    # held-out blocks widened to whole pick-and-place segments (from the segments only, not q: the repair keeps out of them)
    pick_place = [tuple(x) for x in ((segments or {}).get("primitives") or {}).get("pick_place_segments_s") or []]
    spans = [(step_at(ref, a_s), step_at(ref, b_s)) for a_s, b_s in pick_place]
    block = int(round(BLOCK_S / DT))
    val, core = np.zeros(K, bool), np.zeros(K, bool)  # core: the blocks with their whole overlapping spans (instance flags)
    for b in range(VAL_FIRST, -(-K // block), VAL_EVERY):
        lo0, hi0 = b * block, min((b + 1) * block, K)
        lo, hi, lo_c, hi_c = lo0, hi0, lo0, hi0
        for a, e in spans:  # a pick-and-place segment overlapping the block goes with it whole (half-open, no cascade),
            if a < hi0 and e > lo0:  # with the rows its grasp shaping rewrites (shape_grasps: LEAD before, TAIL + retreat after)
                lo, hi = min(lo, max(a - LEAD, 0)), max(hi, min(e + TAIL + RETREAT_STEPS, K))
                lo_c, hi_c = min(lo_c, a), max(hi_c, e)
        val[lo:hi] = True
        core[lo_c:hi_c] = True
    ref.provenance["palm_turns"] = smooth_palm_turns(ref, sim, val)  # PALM_TURN_MAX_DEG_S: flips held or slowed, snaps slowed
    ref.provenance["palm_turns"]["flagged_cleared"] = int((ref.flagged & ref.palm_fixed).sum())
    ref.flagged &= ~ref.palm_fixed  # the repaired arm is the target there, not the twin's flagged label (full RL pose weight)
    ref.qd = np.clip(np.vstack([np.zeros((1, NJ)), np.diff(ref.q, axis=0) / DT]), -10, 10)
    ref.kp = fk(sim, ref.q)
    ref.label_err = axis_errors(fk_axes(sim, ref.q), ref.waxes)  # (K, 2 sides, 2 axes): the IK labels' own palm error
    # the video camera per step, composed for sim-frame points: sim -> the twin's T2 frame (shoulders at the worker's
    # shoulder height over the scale, as worker_twin.T2Arms; the trunk turned about its hip pivot as t2_head says) ->
    # worker metres (x scale) -> this picture's camera (samples[].head: p the eye, q cam -> worker)
    ref.video_note = None
    if ref.lens is not None and ref.pivot is None and not np.allclose(ref.turn, np.eye(3)):
        ref.lens, ref.video_note = None, "off: the twin has no robot.pivot_m, so its T2 trunk's turn cannot be placed"
    shoulder = ref.neck_m / ref.scale if ref.neck_m else float(sim.shoulders[2])
    delta = np.array([-sim.shoulders[0], -sim.shoulders[1], shoulder - sim.shoulders[2]])
    pivot = ref.pivot if ref.pivot is not None else np.zeros(3)
    rt = np.transpose(ref.cam_r, (0, 2, 1))
    ref.cam_A = ref.scale * rt @ ref.turn
    ref.cam_b = np.einsum("kij,kj->ki", rt, ref.scale * (pivot + np.einsum("kij,j->ki", ref.turn, delta - pivot)) - ref.cam_p)
    # The anchor (2026-11-24): the twins put the robot's wrist on the worker's (worker_twin T2_RETARGET "wrist"), and the
    # Wuji palm is ~16 cm wrist to knuckles against ~9.5 cm on a person, so the robot hand sits several cm beyond the
    # worker's by design: its keypoints at the twin's own answers projected 118 / 180 px (left / right, p50, twin
    # 1cda6d04) from the measured landmarks, against 16 px for the worker's own 3D hand. The video term compares the hand
    # with that per-step offset (the twin's robot palm point minus the worker's middle knuckle, worker frame; nearest
    # step's where a step has none) taken off, as a camera-frame shift (cam_off), so only departures from the twin's
    # placement and the hand's own pose count.
    palm_w = ref.scale * (pivot + np.einsum("kij,ksj->ksi", ref.turn, raw_kp[:, [PALM, NK + PALM]] + delta - pivot))
    off = palm_w - getattr(ref, "w_mcp", np.full_like(palm_w, np.nan))
    steps = np.arange(len(off))
    for j in range(2):
        idx = np.flatnonzero(np.isfinite(off[:, j]).all(axis=1) & ref.seen[:, j])  # only steps with the twin's own answer
        if not len(idx):
            off[:, j] = 0.0
            continue
        hi = np.clip(np.searchsorted(idx, steps), 0, len(idx) - 1)
        lo = np.clip(hi - 1, 0, len(idx) - 1)
        off[:, j] = off[np.where(np.abs(idx[lo] - steps) < np.abs(idx[hi] - steps), idx[lo], idx[hi]), j]
    ref.cam_off = np.einsum("kij,ksj->ksi", rt, off)
    mag = np.linalg.norm(off, axis=2)[ref.seen] if ref.seen.any() else np.zeros(0)
    ref.provenance["video_anchor"] = {
        "offset_m_p50_p90": [round(float(x), 4) for x in np.percentile(mag, [50, 90])] if len(mag) else None,
        "what": "the twin's robot palm point minus the worker's middle knuckle (worker metres), taken off the robot's "
                "keypoints in the video term: the wrist anchor's built-in offset is not counted as error"}
    moved = np.linalg.norm(ref.kp - raw_kp, axis=2)[:, [PALM, NK + PALM]][ref.seen]
    ref.provenance["smoothing"] = {"gaussian_sigma_s": REF_SMOOTH_S, "palm_moved_m_p50_p90_vs_raw_answers": [round(float(x) * ref.scale, 4) for x in np.percentile(moved, [50, 90])]
                                   if len(moved) else None, "units": "worker metres"}
    # the twin's IK never checked the robot's own body: a pose with a hand inside the trunk cannot be followed. Masked
    # where the pose itself has that arm or hand in the body (kinematic) or replaying it touches the body (closed loop):
    # no BC weight, not scored, and RL's tracking reward keeps only MASK_TRACK_W of that side.
    ref.pen = penetration(sim, ref.q)
    inside = ref.pen > PEN_M
    replay_col = replay_contacts(sim, ref.q)
    masked = inside | replay_col
    for j in range(2):
        ref.w[masked[:, j], NS * j:NS * j + NS] = 0.0
    ref.track_w = np.where(masked, MASK_TRACK_W, 1.0)
    ref.lo, ref.hi = sim.lo, sim.hi
    # segments: pick-and-place steps weigh 1, the rest OTHER_W (the held-out blocks: before the palm-turn repair)
    if pick_place:
        mult = np.full(K, OTHER_W)
        for a_s, b_s in pick_place:
            mult[step_at(ref, a_s):step_at(ref, b_s) + 1] = 1.0
        ref.w *= mult[:, None]
    ref.val, ref.val_core = val, core
    ref.scored = ref.w[:, [0, NS]] > 0
    ref.provenance["reference_masked"] = {
        "rule": f"a side's step is masked where its arm or hand is over {PEN_M} m inside the robot's own body at the "
                "reference pose (kinematic) or touches the body when the reference is replayed closed loop: BC weight 0, "
                f"not scored, RL tracking reward x{MASK_TRACK_W} (the self-collision charge stays)",
        "mujoco": __import__("mujoco").__version__,  # the replay-contact count differs slightly between MuJoCo builds
        **{s: {"kinematic": int(inside[:, j].sum()), "replay_contact": int(replay_col[:, j].sum()), "masked": int(masked[:, j].sum()),
               "masked_seen": int((masked[:, j] & ref.seen[:, j]).sum())} for j, s in enumerate(SIDES)}}
    edges =np.flatnonzero(np.diff(val.astype(int))) + 1
    bounds = np.r_[0, edges, K]
    ref.stretches = [(int(a), int(b), bool(val[a])) for a, b in zip(bounds[:-1], bounds[1:]) if b - a > CHUNK + 2]
    ref.instances = find_instances(ref, segments) if pick_place else []
    q_unshaped = ref.q.copy()
    shape_grasps(ref, sim)
    ref.provenance["shaped_smoothing"] = smooth_shaped(ref, sim, q_unshaped)  # SHAPED_SMOOTH_S: the shaped rows' corners
    ref.provenance["palm_turns"]["left"] = palm_report(ref, sim) if PALM_TURN_MAX_DEG_S else None  # what the policy replays
    if PALM_TURN_MAX_DEG_S:  # said aloud: flips or snaps the reference keeps (train or held out), or a fallback it took
        pt_ = ref.provenance["palm_turns"]
        kept = {s_: v for s_, v in pt_["left"].items() if any(v["flips"].values()) or any(v["snap_rows"].values())}
        fell = {x: pt_[x] for x in ("ik_failed", "eased", "warped", "capped", "blends") if pt_.get(x)}
        if kept or fell:
            print(f"twin_train: the palm-turn repair left flips or snaps {kept or '(none)'}, fallbacks "
                  f"{fell or '(none)'} (see provenance palm_turns)", flush=True)
    set_slew(ref)  # after the grasp shaping: its finger closing and straight approach are reference steps too
    for n, inst in enumerate(ref.instances):
        inst["slot"] = n  # build_sim(.., ref.instances) gives instance n the n-th object
    set_layout(ref)
    ref.provenance.update(jumps_masked=jumps, scored_steps={s: int(ref.scored[:, j].sum()) for j, s in enumerate(SIDES)},
                          seen_steps={s: int(ref.seen[:, j].sum()) for j, s in enumerate(SIDES)},
                          unseen_at_rest_steps=getattr(ref, "unseen_rest_steps", {}),
                          seen_steps_inside_own_body={s: int((inside[:, j] & ref.seen[:, j]).sum()) for j, s in enumerate(SIDES)},
                          val_seconds=[[round(a * DT, 1), round(b * DT, 1)] for a, b, v in ref.stretches if v],
                          val_share=round(float(val.mean()), 3))
    set_video_reference(ref)
    ref.provenance["video"] = {
        "used": ref.lens is not None, "note": ref.video_note, "weight": ref.w_vid, "lens": ref.lens_note,
        "measured": "2D hand landmarks per picture (samples[].<side>.joints_2d: the hand model's, raw lens pixels) and their "
                    "confidence; hand steps with landmarks: " + json.dumps({s_: int((ref.uvc[:, j].sum(-1) > 0).sum()) for j, s_ in enumerate(SIDES)}),
        "camera": "NOT measured: samples[].head (p: the eye, assumed over the neck pivot of an assumed body; q: pitch and roll "
                  "from the picture's vertical vanishing point where a photo gave it, else level; yaw unmeasured, the torso's) "
                  "and the twin's lens (" + str((ref.lens_note or {}).get("kind")) + "); the T2 trunk turn from samples[].t2_head",
        "landmarks": "robot keypoint -> 21-point landmark: palm point (finger3_link1) -> middleMCP, finger2_link1 -> indexMCP, "
                     "finger5_link1 -> littleMCP, finger1..5 link4 tips -> thumb..little tips; only the palm point is put on "
                     "its landmark by the twin's IK, its fingers copy the worker's finger directions at the robot's own "
                     "finger lengths, so the bases and tips are off by the hands' difference even at the twin's answers; "
                     "the wrist landmark is not used (the retarget never puts the robot's wrist on it)",
        "forearm": "none: no forearm or elbow is measured in the pictures (MediaPipe and EgoHand give the hand only)",
        "kernel": f"per side confidence-weighted mean of 1 / (1 + (px / ({SIG_VID} x hand box diagonal px))^2), x weight, "
                  "averaged over the sides with landmarks; RL reward only (BC is unchanged)"}
    if val.mean() > 0.4:
        raise ValueError(f"held-out share {val.mean():.0%}: the task segments widened the held-out blocks too far")


def gap_band(ref) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The Smoother's per-step band (GAP_BAND_* above): (lo, hi) target limits (K, NJ), unbounded but for each side's
    GAP_BAND_JOINTS, which stay within w of the reference: w = GAP_BAND_RAD where that side's step is not scored,
    widening by GAP_BAND_RAMP per step away from such steps (no step in the band itself at a gap's edges); and
    (K, 2) whether a side is banded at all at that step."""
    w = np.where(~ref.scored, GAP_BAND_RAD, np.inf)  # (K, 2)
    same = ref.last[1:] == ref.last[:-1]  # within one run (the ramp stops at a join)
    for t in range(1, ref.K):  # the ramp: within GAP_BAND_RAMP per step of the neighbours' width
        if same[t - 1]:
            w[t] = np.minimum(w[t], w[t - 1] + GAP_BAND_RAMP)
    for t in range(ref.K - 2, -1, -1):
        if same[t]:
            w[t] = np.minimum(w[t], w[t + 1] + GAP_BAND_RAMP)
    w[w > GAP_BAND_MAX_RAD] = np.inf  # wide enough: no band (a scored stretch is not banded)
    lo, hi = np.full((ref.K, NJ), -np.inf), np.full((ref.K, NJ), np.inf)
    for j in range(2):
        cols = [NS * j + ARM_JOINTS.index(n) for n in GAP_BAND_JOINTS]
        lo[:, cols], hi[:, cols] = ref.q[:, cols] - w[:, j:j + 1], ref.q[:, cols] + w[:, j:j + 1]
    return lo, hi, np.isfinite(w)


def grasp_backlash(ref) -> np.ndarray | None:
    """The Smoother's finger backlash per step and side (K, 2): ref.backlash from PRE_STEPS before each of the side's
    grasps (kg) to RELEASE_STEPS after its release (kr), easing to 0 over BACKLASH_EDGE steps either side (within the
    run); 0 elsewhere, where finger motion passes as asked. None: off, or no grasps."""
    if getattr(ref, "backlash", None) is None or not getattr(ref, "instances", None):
        return None
    w = np.zeros((ref.K, 2))
    for inst in ref.instances:
        a0, a1 = inst["kg"] - PRE_STEPS, inst["kr"] + RELEASE_STEPS
        s = np.arange(max(a0 - BACKLASH_EDGE, 0), min(a1 + BACKLASH_EDGE, ref.K - 1) + 1)
        s = s[ref.last[s] == ref.last[inst["kg"]]]
        ease = np.clip(1.0 - np.maximum(np.maximum(a0 - s, s - a1), 0) / BACKLASH_EDGE, 0.0, 1.0)
        w[s, inst["side"]] = np.maximum(w[s, inst["side"]], ref.backlash * ease)
    return w


def backlash_where() -> dict:
    """grasp_backlash's windows as saved with the smoothing: what a deployment rebuilds from its own reference's grasps."""
    return {"pre_steps": PRE_STEPS, "release_steps": RELEASE_STEPS, "edge_steps": BACKLASH_EDGE,
            "rule": "per side, the full width from kg - pre_steps to kr + release_steps of each grasp, easing linearly to 0 "
                    "over edge_steps either side within the run, the largest where windows overlap; the width of the step "
                    "the target is for (min(t + 1, the run's last step))"}


def set_slew(ref) -> None:
    """The slew limit: per joint, the reference's own p99 step on scored training steps (both ends scored, one run),
    with margin."""
    step_ok = (ref.scored[1:] & ref.scored[:-1] & ~ref.val[1:, None] & (ref.last[1:] == ref.last[:-1])[:, None])[:, np.repeat([0, 1], NS)]
    dq = np.abs(np.diff(ref.q, axis=0))
    p99 = np.array([np.percentile(dq[step_ok[:, i], i], 99) if step_ok[:, i].any() else 0.0 for i in range(NJ)])
    ref.slew, ref.ensemble_k, ref.alpha = np.maximum(SLEW_MARGIN * p99, SLEW_MIN), ENSEMBLE_K, TARGET_ALPHA
    ref.backlash, ref.filter_around = FINGER_BACKLASH_RAD, FILTER_AROUND
    ref.provenance["policy_smoothing"] = {
        "ensemble_k": ENSEMBLE_K, "slew_margin": SLEW_MARGIN, "slew_min_rad_per_step": SLEW_MIN,
        "reference_p99_step_rad": {s: [round(float(x), 4) for x in p99[NS * j:NS * j + 7]] for j, s in enumerate(SIDES)},
        "slew_rad_per_step": {s: {"arm": [round(float(x), 4) for x in ref.slew[NS * j:NS * j + 7]],
                                  "fingers_max": round(float(ref.slew[NS * j + 7:NS * j + NS].max()), 4)} for j, s in enumerate(SIDES)},
        "arm_order": list(ARM_JOINTS), "control_hz": FPS, "target_alpha": TARGET_ALPHA, "finger_backlash_rad": FINGER_BACKLASH_RAD,
        "finger_backlash_where": backlash_where(), "filter_around": FILTER_AROUND,
        "gap_band": {"rad": GAP_BAND_RAD, "ramp_rad_per_step": GAP_BAND_RAMP, "max_rad": GAP_BAND_MAX_RAD, "joints": list(GAP_BAND_JOINTS)},
        "order": list(CONTROLLER_ORDER),
        "use": "BC chunks temporally ensembled (ACT), residual added, then on the target's deviation from the reference's answer "
               "for its step (filter_around) the finger backlash around grasps, the low-pass (target_alpha of the way from "
               "the last deviation) and the slew limit (the deviation within slew of the last one), and an unscored side's "
               "forearm and wrist within the gap band of the reference; the same in training rollouts, evaluation and the video"}


def set_layout(ref) -> None:
    """The drawn sink at the instances' median grasp; the work height from the scored keypoints."""
    picks = [i["pick"] for i in ref.instances]
    ref.layout = {"sink": np.median(picks, axis=0) if picks else None,
                  "work_z": float(np.percentile(ref.kp[ref.scored.any(axis=1)][:, :, 2], 2)) if ref.scored.any() else 0.6}


def set_video_reference(ref) -> None:
    """headline.video_reference: the twin's own answers and 3D hands against the video, kinematic."""
    ref.video_reference = None
    if ref.lens is None:
        return
    has = np.flatnonzero(ref.uvc.sum(axis=(1, 2)) > 0)  # pictures with measured landmarks of either hand
    px_raw = video_terms(ref, has, ref.raw_kp[has], measured=True)[1]
    # the reference outside the shaped pick-and-place windows (uvc_rw): inside them it leaves the worker's path on purpose
    px_ref = video_terms(ref, has, ref.kp[has])[1]
    px_raw = np.where(ref.seen[has], px_raw, -1.0)  # the twin's own answers only, not the gap filling
    ref.video_reference = {
        what: {s_: video_stats(px[ref.val[has] == (s_ == "val")]) for s_ in ("train", "val")}
        for what, px in (("twin_answers", px_raw), ("reference_low_passed", px_ref),
                         ("twin_3d_hand", np.where(np.isfinite(ref.own_px[has]), ref.own_px[has], -1.0)))}
    ref.video_reference["what"] = (
        "kinematic, no sim: the matched robot keypoints at the twin's raw joint answers (twin_answers) and at the "
        "low-passed, gap-filled reference (reference_low_passed), and the twin's own 3D hand landmarks (twin_3d_hand: "
        "the lift's floor), projected through the same estimated camera onto the picture's measured 2D landmarks; "
        "per hand-step confidence-weighted mean px, every picture with that hand's landmarks (reference_low_passed: but "
        "the shaped pick-and-place windows' active hand, 2026-11-24). Since 2026-11-24 the robot's "
        "keypoints have the twin's wrist-anchor offset taken off (provenance.video_anchor), so robot px (here and in "
        "headline.<controller>.video_reprojection_px) are not comparable with runs before")


def same_robot(refs) -> None:
    """Several twins teach one policy on one robot at one size: robot model, scale, body (neck height) and the T2
    trunk's pivot must be the first twin's."""
    a = refs[0]
    close = lambda x, y: (x is None and y is None) or (x is not None and y is not None and np.allclose(x, y, rtol=1e-6, atol=1e-9))  # noqa: E731
    for r in refs[1:]:
        for what, ok, x, y in (
                ("robot model", a.provenance["robot_model"] == r.provenance["robot_model"], a.provenance["robot_model"], r.provenance["robot_model"]),
                ("robot scale", close(a.scale, r.scale), a.scale, r.scale),
                ("body neck_height_m", close(a.neck_m, r.neck_m), a.neck_m, r.neck_m),
                ("robot pivot_m", close(a.pivot, r.pivot), a.pivot, r.pivot)):
            if not ok:
                raise ValueError(f"{r.path}: {what} {y} differs from {x} in {a.path}; several twins must share robot model, "
                                 "scale and body (train them apart)")


# per-step arrays of a prepared reference, joined along time
STEP_KEYS = ("q", "q_raw", "ref_flags", "w", "seen", "palm_ok", "waxes", "has_axes", "flagged", "cam_r", "cam_p", "turn", "cam_A",
             "cam_b", "cam_off", "uv", "uvc", "uvc_rw", "hand_px", "own_px", "qd", "kp", "raw_kp", "label_err", "pen", "track_w", "val", "scored")


def join(refs):
    """Several prepared runs (one sim, same robot) end to end in time, as one reference: each run keeps its own fill,
    masks, held-out blocks and instances; ref.last marks every run's end, which bounds every look forward (base_obs,
    TwinEnv, the replay target, twin_gpu) as one twin's end does. One run: returned as it is."""
    if len(refs) == 1:
        return refs[0]
    same_robot(refs)
    sizes = [r.K for r in refs]
    start = np.cumsum([0] + sizes[:-1])
    j = SimpleNamespace(**{k: np.concatenate([getattr(r, k) for r in refs]) for k in STEP_KEYS})
    j.K, j.run_start = int(sum(sizes)), start
    j.last = np.concatenate([np.full(n, s + n - 1) for s, n in zip(start, sizes)])
    a = refs[0]
    j.path, j.paths, j.reference, j.scale, j.w_vid, j.neck_m, j.pivot = a.path, [r.path for r in refs], a.reference, a.scale, a.w_vid, a.neck_m, a.pivot
    j.lo, j.hi = a.lo, a.hi
    lensed = [r for r in refs if r.lens is not None]
    j.lens, j.lens_note, j.video_note = (lensed[0].lens, lensed[0].lens_note, None) if lensed else (None, None, None)
    if lensed:  # each run projects through its own lens; a run without one has no video term, as on its own
        j.lens_k = np.concatenate([np.repeat(np.asarray((r.lens or j.lens)[0], float)[None], r.K, 0) for r in refs])
        j.lens_d = np.concatenate([np.repeat(np.asarray((r.lens or j.lens)[1], float)[None], r.K, 0) for r in refs])
        for r, s in zip(refs, start):
            if r.lens is None:
                j.uvc[s:s + r.K] = j.uvc_rw[s:s + r.K] = 0.0
    j.stretches = [(int(x + s), int(y + s), v) for r, s in zip(refs, start) for x, y, v in r.stretches]
    j.instances = []
    for n, (r, s) in enumerate(zip(refs, start)):
        for inst in r.instances:
            i = dict(inst, run=n, **{k: int(inst[k] + s) for k in ("a", "b", "kg", "kr", "appear", "end", "show") if k in inst})
            i["id"] = i["slot"] = len(j.instances)
            j.instances.append(i)
    runs = [{"twin": str(r.path), "twin_id": r.provenance["twin_id"], "capture_id": r.provenance["capture_id"],
             "seconds": round(r.K * DT, 2), "first_step": int(s), "steps": r.K,
             "train_steps": int((~r.val).sum()), "held_out_steps": int(r.val.sum()),
             "scored_hand_steps": {"train": int((r.scored & ~r.val[:, None]).sum()), "held_out": int((r.scored & r.val[:, None]).sum())},
             "held_out_seconds": r.provenance["val_seconds"], "instances": len(r.instances),
             "segments": r.provenance.get("segments"), "provenance": r.provenance} for r, s in zip(refs, start)]
    j.provenance = {
        "twin": [str(r.path) for r in refs], "twin_id": [r.provenance["twin_id"] for r in refs],
        "synthetic_twin": any(r.provenance["synthetic_twin"] for r in refs),
        "reference": {k: v for k, v in a.provenance["reference"].items() if k != "stats"},  # per-run stats: runs[].provenance
        "robot_model": a.provenance["robot_model"], "robot_scale": a.provenance["robot_scale"],
        "join": f"{len(refs)} runs end to end in time (steps {', '.join(f'{int(s)}-{int(s) + n - 1}' for s, n in zip(start, sizes))}): "
                "each prepared on its own (gap fill, low-pass, masks, its own held-out blocks and instances); no episode, BC "
                "window, look-ahead, action chunk, chain, replay target, slew reference step or RL reset crosses a join (a "
                "run's end bounds its look-ahead as one twin's end does). Task segments: each twin's own "
                "task_segments.json beside it where present, else none (runs[].segments); objects: each twin's objects/ (a "
                "twin_objects folder) beside it where present, else stand-ins; --segments and --objects are single-twin only",
        "runs": runs, "val_share": round(float(j.val.mean()), 3),
        "scored_steps": {s_: int(j.scored[:, i].sum()) for i, s_ in enumerate(SIDES)},
        "instances_skipped": [dict(x, run=n) for n, r in enumerate(refs) for x in r.provenance.get("instances_skipped", [])],
        "video": {"used": bool(lensed), "weight": a.w_vid, "per_run": "runs[].provenance.video"}}
    set_slew(j)  # reference steps within a run only
    set_layout(j)
    set_video_reference(j)
    return j


def find_instances(ref, segments: dict) -> list[dict]:
    """Pick-and-place instances: per pick-place segment (split evenly in time when it names several objects) the hand,
    the grasp step (its slowest moment in the first half), the release step (slowest in the second half), the grasp
    point at each, and the hand's radial direction at each (which way a pan's pan lies from its handle)."""
    by_span = {(round(s["start_s"], 1), round(s["end_s"], 1)): s for s in segments.get("segments") or []}
    out, skipped = [], ref.provenance.setdefault("instances_skipped", [])
    for a_s, b_s in segments["primitives"]["pick_place_segments_s"]:
        seg = by_span.get((round(a_s, 1), round(b_s, 1)), {})
        names = seg.get("objects") or ["object"]
        k0, k1 = step_at(ref, a_s), step_at(ref, b_s)
        edges = np.linspace(k0, k1, len(names) + 1).round().astype(int)
        text = (seg.get("grasp") or "").lower()
        for name, a, b in zip(names, edges[:-1], edges[1:]):
            n = b - a
            if n < 10:
                continue
            palms = [ref.kp[a:b, NK * j + PALM] for j in range(2)]
            moved = [float((np.linalg.norm(np.diff(p, axis=0), axis=1) * ref.seen[a + 1:b, j]).sum()) for j, p in enumerate(palms)]
            seen = ref.seen[a:b].mean(axis=0)
            side = 1 if "right hand" in text else 0 if "left hand" in text else int(np.argmax(moved))
            side_from = "annotation" if "hand" in text else "the hand that moves more"
            if seen[side] < MIN_SEEN and seen[1 - side] >= MIN_SEEN:  # the annotated hand unseen: the twin may have the sides swapped
                side, side_from = 1 - side, "the other hand (the annotated one is not seen in the twin)"
            # the grasp: the hand's slowest moment in the first half while its grip (thumb to index tip) is at most its
            # median there; the release likewise in the second half
            speed = np.linalg.norm(np.diff(ref.kp[a:b + 1, NK * side + PALM], axis=0), axis=1)
            speed = np.convolve(speed, np.ones(5) / 5, mode="same") + 1e3 * ~ref.seen[a:b, side] + 0.5 * ~ref.scored[a:b, side]
            grip = np.linalg.norm(ref.kp[a:b, NK * side + GRASP[0]] - ref.kp[a:b, NK * side + GRASP[1]], axis=1)
            g0, g1, r1 = int(0.15 * n), int(0.5 * n), max(int(0.95 * n), int(0.5 * n) + 1)
            pick = lambda lo, hi, x=0.0: lo + int(np.argmin(speed[lo:hi] + 1e2 * (grip[lo:hi] > np.median(grip[lo:hi])) + x))  # noqa: E731
            kg = a + pick(g0, g1)
            # the release: a moment the palm has carried the object at least MIN_CARRY_M from where it grasped (its
            # slowest such moment in the second half); none such: the slowest one there, as before
            away = np.linalg.norm(ref.kp[a:b, NK * side + PALM] - ref.kp[kg, NK * side + PALM], axis=1)
            far = ((away[g1:r1] >= MIN_CARRY_M) & ref.seen[a + g1:a + r1, side]) if MIN_CARRY_M else np.zeros(r1 - g1, bool)
            kr = a + (pick(g1, r1, 1e4 * ~far) if far.any() else pick(g1, r1))
            carried = bool(far[kr - a - g1])
            if seen[side] < MIN_SEEN or not (ref.seen[kg, side] and ref.seen[kr, side]):
                skipped.append({"name": name, "start_s": round(a * DT, 1), "reason": f"hand seen in {seen.max():.0%} of the segment"
                                if seen.max() < MIN_SEEN else "no seen step at the grasp or the release"})
                continue
            radial = lambda k, s=side: _flat(ref.kp[k, NK * s + 2] - ref.kp[k, NK * s + 3])  # noqa: E731  little -> index base
            grasp = lambda k, s=side: ref.kp[k, [NK * s + g for g in GRASP]].mean(axis=0)  # noqa: E731
            tips = ref.kp[kg, [NK * side + g for g in GRASP]]
            aperture = float(np.linalg.norm(tips[0] - tips[1]))  # thumb tip to index tip
            target = "upper rack" if "upper" in (seg.get("action") or "") else "lower rack" if "lower" in (seg.get("action") or "") else "rack"
            out.append(dict(name=name, kind="pan" if "pan" in name.lower() else "cup", side=side, side_from=side_from, a=int(a), b=int(b),
                            kg=int(kg), kr=int(kr), pick=grasp(kg), place=grasp(kr), u_pick=radial(kg), u_place=radial(kr), aperture=aperture,
                            target=target, action=seg.get("action"), confidence=seg.get("confidence"),
                            carry_m=round(float(away[kr - a]), 4), release_from="carried" if carried else "slowest (no carry)",
                            appear=max(int(a) - LEAD, 0), end=min(int(b) + TAIL, ref.K - 1), val=bool(getattr(ref, "val_core", ref.val)[a:b].any())))
    for i, inst in enumerate(out):
        inst["id"] = i
    return out


def object_radius(inst) -> tuple[float, str]:
    """The grasped part's radius (robot metres = real metres) from the object's name: (radius, the word it came from)."""
    if inst["kind"] == "pan":
        return PAN["handle"][1], "pan handle"
    words = inst["name"].lower().replace(",", " ").split()
    for w in reversed(words):  # the head noun is usually last ("glass pot lid", "insulated tumbler")
        for k, r in OBJECT_RADIUS_M.items():
            if w.startswith(k):
                return r, k
    return OBJECT_RADIUS_DEFAULT_M, "default"


def hand_frame(kp, side):
    """A hand's frame from its keypoints kp (2 NK, 3): the palm point and unit vectors n (the palm normal, index base -
    little base x wrist -> palm point, toward the palm side), f (wrist -> palm point: toward the fingers), l = n x f
    (along the knuckles). The finger joints do not move it (the keypoints used sit on the hand's base)."""
    o = NK * side
    palm, f = kp[o + PALM], kp[o + PALM] - kp[o]
    n = np.cross(kp[o + 2] - kp[o + 3], f) * PALM_SIDE[side]
    f, n = f / max(float(np.linalg.norm(f)), 1e-9), n / max(float(np.linalg.norm(n)), 1e-9)
    return palm, n, f, np.cross(n, f)


def object_centre(kp, side, hold) -> np.ndarray:
    """Where a held object's centre (its pick point) sits in the hand: hold (n, f, l) metres from the palm point."""
    palm, n, f, l = hand_frame(kp, side)
    return palm + hold[0] * n + hold[1] * f + hold[2] * l


def default_hold(radius) -> tuple:
    """The hold before fit_holds measures one: on the knuckle line, the object's side PALM_FACE_M + FIT_GAP_M out."""
    return (PALM_FACE_M + radius + FIT_GAP_M, 0.0, 0.0)


def _palm_rot(kp, side) -> np.ndarray:
    """The hand frame (hand_frame's n, f, l as columns), a rotation matrix."""
    return np.column_stack(hand_frame(kp, side)[1:])


def _rot_deg(a, b) -> float:
    return float(np.degrees(np.arccos(np.clip((np.trace(a.T @ b) - 1.0) / 2.0, -1.0, 1.0))))


def smooth_palm_turns(ref, sim, val=None) -> dict:
    """PALM_TURN_MAX_DEG_S (the constants above), in place on one twin's ref.q arm columns (prepare: one run; val its
    held-out rows: no window reaches across a split's edge). Sets ref.palm_fixed (K, 2): the rows whose hand it moved off
    the worker's, where neither the palm term nor the palm metrics count (has_axes off), nor the video reward (uvc_rw,
    shape_grasps), and whose observed worker palm (waxes) is the repaired hand's. -> stats for the provenance, its
    constants too (twin_play)."""
    import mujoco
    from scipy.ndimage import gaussian_filter1d
    from scipy.spatial.transform import Rotation, Slerp

    K = ref.K
    ref.palm_fixed = np.zeros((K, 2), bool)
    stats = {"version": PALM_TURN_VERSION, "max_deg_s": PALM_TURN_MAX_DEG_S, "step_rad": PALM_TURN_STEP_RAD,
             "jump_rad": PALM_TURN_JUMP_RAD, "hold_deg": PALM_TURN_HOLD_DEG, "pad_s": PALM_TURN_PAD_S,
             "max_win_s": PALM_TURN_MAX_WIN_S, "pull": PALM_TURN_PULL, "rejoin_s": PALM_TURN_REJOIN_S,
             "rejoin_rad_s": PALM_TURN_REJOIN_RAD_S, "meet_rad": PALM_TURN_MEET_RAD, "miss_m": PALM_TURN_MISS_M,
             "path_ratio": PALM_TURN_PATH_RATIO,
             "flips_found": 0, "jumps_found": 0, "held": 0, "flips_held": 0, "net_turned": 0, "turned": 0, "raw_wrist": 0, "ik_failed": 0,
             "eased": 0, "warped": 0, "capped": 0, "rejoin_rows": 0, "blends": 0, "turned_path_ratio_max": None,
             "blend_palm_dev_deg_max": None, "fixed_rows": 0, "max_row_step_rad": 0.0, "ik_miss_m_p50_p99_max": None,
             "units": "ik miss: robot metres, of the rows kept"}
    if not PALM_TURN_MAX_DEG_S:
        return stats
    d, kp, orig = mujoco.MjData(sim.m), fk(sim, ref.q), ref.q.copy()
    lag_max = int(0.3 / DT + 1e-6)  # the motion logger's palm flip: > 90 deg within 0.3 s
    pad, cap, rejoin = (int(round(x / DT)) for x in (PALM_TURN_PAD_S, PALM_TURN_MAX_WIN_S, PALM_TURN_REJOIN_S))
    v_max, pull_step = PALM_TURN_STEP_RAD / DT, PALM_TURN_REJOIN_RAD_S * DT
    edge = np.zeros(K, bool)  # the first row of a split's stretch (training or held out)
    if val is not None:
        edge[1:] = np.asarray(val, bool)[1:] != np.asarray(val, bool)[:-1]
    seg = np.cumsum(edge)
    s_lo, s_hi = np.r_[0, np.flatnonzero(edge)], np.r_[np.flatnonzero(edge) - 1, K - 1]  # each stretch's first and last row
    mj = lambda x: x ** 3 * (10 - 15 * x + 6 * x ** 2)  # noqa: E731  minimum jerk, 0 -> 1
    ang = lambda x, y: np.degrees(np.arccos(np.clip((np.einsum("...ji,...ji->...", x, y) - 1.0) / 2.0, -1.0, 1.0)))  # noqa: E731
    misses, tries = [], []
    for j in range(2):
        cols, o = np.arange(NS * j, NS * j + 7), NK * j
        R = np.array([_palm_rot(kp[k], j) for k in range(K)])
        th = np.r_[0.0, ang(R[1:], R[:-1])]  # deg the palm turns into row k
        dq = np.r_[0.0, np.abs(np.diff(orig[:, cols], axis=0)).max(axis=1)]  # rad the arm's fastest joint moves into row k
        cart = gaussian_filter1d(ref.raw_kp[:, o], REF_SMOOTH_S / DT, axis=0, mode="nearest")  # the twin's own answers' wrist
        flip = np.zeros(K, bool)
        for lag in range(1, lag_max + 1):
            for x in np.flatnonzero(ang(R[lag:], R[:-lag]) > 90.0):
                flip[x:x + lag + 1] = True
        jump = dq > PALM_TURN_JUMP_RAD
        jump[:-1] |= jump[1:]  # a jump's row and the one before it
        stats["flips_found"] += int((flip & ~np.r_[False, flip[:-1]]).sum())
        stats["jumps_found"] += int((jump & ~flip & ~np.r_[False, jump[:-1]]).sum())
        hit = flip | jump
        first, end_ = hit & (~np.r_[False, hit[:-1]] | edge), hit & (~np.r_[hit[1:], False] | np.r_[edge[1:], False])
        wins = []  # [first row, last row, its stretch's first and last row]
        for a0, b0 in zip(np.flatnonzero(first), np.flatnonzero(end_)):
            lo, hi = int(s_lo[seg[a0]]), int(s_hi[seg[a0]])
            wins.append([max(int(a0) - pad, lo), min(int(b0) + pad, hi), lo, hi])

        def kind(a, b):  # -> ("held" | "net" | "path", deg the hand turns): the short way between its ends (a small
            # difference, or a path turning PALM_TURN_PATH_RATIO times more: glitches on the way), else the worker's own path
            net = float(ang(R[a], R[b]))  # noqa: B023
            if net < PALM_TURN_HOLD_DEG:
                return "held", net
            path = float(th[a + 1:b + 1].sum())  # noqa: B023
            return ("net", net) if path > PALM_TURN_PATH_RATIO * net else ("path", path)

        def need(a, b):  # rows the hand's turn needs at the minimum-jerk peak (15/8 of the mean; the wrist keeps the worker's time)
            return math.ceil(1.875 * kind(a, b)[1] / PALM_TURN_MAX_DEG_S / DT)

        def fast(k):  # the palm turning into row k too fast for a window to start or end on: over half the limit
            return 0 < k < K and th[k] / DT > PALM_TURN_MAX_DEG_S / 2  # noqa: B023

        while True:  # each window grown in its stretch until it fits, starts and ends calm (up to the cap), then merged
            for w in wins:
                while w[1] - w[0] < cap:
                    nd = need(w[0], w[1])
                    if w[1] - w[0] < nd and (w[0] > w[2] or w[1] < w[3]):
                        g = max((min(nd, cap) - (w[1] - w[0]) + 1) // 2, 1)
                        w[0], w[1] = max(w[0] - g, w[2]), min(w[1] + g, w[3])
                        continue
                    lf, rf = w[0] > w[2] and fast(w[0]), w[1] < w[3] and fast(w[1] + 1)
                    if not (lf or rf):
                        break
                    w[0], w[1] = w[0] - int(lf), w[1] + int(rf)
            merged = []
            for w in sorted(wins):
                if merged and w[2] == merged[-1][2] and w[0] <= merged[-1][1] + rejoin:  # a rejoin never reaches the next
                    merged[-1][1] = max(merged[-1][1], w[1])
                else:
                    merged.append(w)
            if len(merged) == len(wins):
                break
            wins = merged

        def solve(k, targets, q_prev, toward):  # one continuity step: warm-started at the row before's arm and pulled
            # toward `toward` at PALM_TURN_REJOIN_RAD_S at most -> (arm, within PALM_TURN_MISS_M and no snap)
            start = ref.q[k].copy()
            start[cols] = q_prev[cols]  # noqa: B023
            prefer = q_prev[cols] + np.clip(toward - q_prev[cols], -pull_step, pull_step)  # noqa: B023
            qn, miss = ik_arm_posture(sim, d, start, targets, j, prefer, PALM_TURN_PULL)  # noqa: B023
            tries.append(miss)
            return qn, miss <= PALM_TURN_MISS_M and float(np.abs(qn[cols] - q_prev[cols]).max()) <= PALM_TURN_JUMP_RAD  # noqa: B023

        def retimed(a, b):  # the original palm path, the worker's way round, its turning on a minimum-jerk profile
            cum = np.r_[0.0, np.cumsum(th[a + 1:b + 1] + 1e-9)]  # noqa: B023
            x = np.interp(mj((np.arange(a + 1, b + 1) - a) / (b - a)) * cum[-1], cum, np.arange(a, b + 1, dtype=float))
            i0 = np.minimum(x.astype(int), b - 1)
            r0 = Rotation.from_matrix(R[i0])  # noqa: B023
            step = (r0.inv() * Rotation.from_matrix(R[i0 + 1])).as_rotvec()  # noqa: B023  one row's turn: small, unambiguous
            return (r0 * Rotation.from_rotvec((x - i0)[:, None] * step)).as_matrix()

        def follow(a, b, rs, path):  # the hand at rs (rows a + 1 .. b) about a wrist on path (K, 3), met to the reference's
            # wrist at a and b -> the arm at b, or None (rows restored)
            wa, wb = kp[a, o] - path[a], kp[b, o] - path[b]  # noqa: B023
            hand = kp[a, o:o + 4] - kp[a, o]  # noqa: B023  the hand's 4 points about its wrist (rigid)
            q_prev = ref.q[a].copy()
            for k, rk in zip(range(a + 1, b + 1), rs):
                s_ = (k - a) / (b - a)
                qn, ok = solve(k, path[k] + (1 - s_) * wa + s_ * wb + hand @ (rk @ R[a].T).T, q_prev,  # noqa: B023
                               orig[a, cols] + s_ * (orig[b, cols] - orig[a, cols]))  # noqa: B023
                if not ok:
                    ref.q[a + 1:k, cols] = orig[a + 1:k, cols]  # noqa: B023
                    return None
                ref.q[k, cols], q_prev = qn[cols], qn  # noqa: B023
            return q_prev

        def rejoin_after(b, lim, q_prev):  # back onto the reference from row b + 1, ending before row lim -> the last row
            # written, or None (its rows restored) when the offset left cannot decay before lim (it would snap there)
            k = b + 1
            while k < min(b + 1 + rejoin, lim) and np.abs(q_prev[cols] - orig[k - 1, cols]).max() >= PALM_TURN_MEET_RAD:  # noqa: B023
                qn, ok = solve(k, kp[k, o:o + 4], q_prev, orig[k, cols])  # noqa: B023
                if not ok:
                    break
                ref.q[k, cols], q_prev = qn[cols], qn  # noqa: B023
                k += 1
            off = q_prev[cols] - orig[k - 1, cols]  # noqa: B023  what is left decays on top of the reference's own motion
            mag = float(np.abs(off).max())
            big = mag >= PALM_TURN_MEET_RAD
            n = max(math.ceil(1.875 * mag / PALM_TURN_REJOIN_RAD_S / DT), 2)
            if k + n > lim:
                if big and lim < K:
                    ref.q[b + 1:k, cols] = orig[b + 1:k, cols]  # noqa: B023
                    return None
                n = lim - k  # a small offset, or the track's end
            for m_ in range(n):
                s_ = mj((m_ + 1) / n)
                ref.q[k + m_, cols] = orig[k + m_, cols] + (1 - s_) * off  # noqa: B023
                if big and s_ < 1.0:
                    ref.palm_fixed[k + m_, j] = True  # noqa: B023
                    blends.append(k + m_)  # noqa: B023
            stats["rejoin_rows"] += k - b - 1
            stats["blends"] += int(big and n > 0)
            return k + n - 1

        def secs(a, b):  # each original step a -> b at the limits: the palm at PALM_TURN_MAX_DEG_S, the arm's fastest joint at v_max
            return np.maximum(np.maximum(th[a + 1:b + 1] / PALM_TURN_MAX_DEG_S, dq[a + 1:b + 1] / v_max), 1e-6)  # noqa: B023

        def warp(a, b):  # a turned window's fallback: the original arm path re-timed, its steps at their seconds on a
            # minimum-jerk profile
            cum = np.r_[0.0, np.cumsum(secs(a, b))]
            x = np.interp(mj((np.arange(a + 1, b) - a) / (b - a)) * cum[-1], cum, np.arange(a, b + 1, dtype=float))
            i0 = np.minimum(x.astype(int), b - 1)
            f = (x - i0)[:, None]
            ref.q[a + 1:b, cols] = (1 - f) * orig[i0][:, cols] + f * orig[i0 + 1][:, cols]  # noqa: B023

        def ease(a, b):  # a held window's fallback: the arm eased from its start pose to its end pose (the glitch dropped)
            s_ = mj((np.arange(a + 1, b) - a) / (b - a))[:, None]
            ref.q[a + 1:b, cols] = (1 - s_) * orig[a, cols] + s_ * orig[b, cols]  # noqa: B023

        def widen(a, b, rows_of, floor, ceil):  # grown about its middle until rows_of(a, b) fit, within [floor, ceil]
            while b - a < rows_of(a, b) and (a > floor or b < ceil):
                a, b = max(a - 1, floor), min(b + 1, ceil)
            return a, b

        blends, last = [], -1  # last: the last row an earlier window (with its rejoin) wrote
        for n_, (a, b, lo, hi) in enumerate(wins):
            if b - a < 2:
                continue
            lim = min(wins[n_ + 1][0] if n_ + 1 < len(wins) else K, hi + 1)
            kd = kind(a, b)[0]
            small = kd != "path"  # the short way between its ends, else the worker's own way round
            rs = (Slerp([0.0, 1.0], Rotation.from_matrix(R[[a, b]]))(mj((np.arange(a + 1, b + 1) - a) / (b - a))).as_matrix()
                  if small else retimed(a, b))
            done = None
            for path in (kp[:, o], cart):  # the reference's own wrist, else the twin's answers' own wrist path
                tries.clear()
                arm = follow(a, b, rs, path)
                if arm is not None and (done := rejoin_after(b, lim, arm)) is None:
                    ref.q[a + 1:b + 1, cols] = orig[a + 1:b + 1, cols]
                if done is not None:
                    misses.extend(tries)
                    stats["raw_wrist"] += int(path is cart)
                    break
            if done is not None:
                ref.palm_fixed[a + 1:b + 1, j] = True
                stats[{"held": "held", "net": "net_turned", "path": "turned"}[kd]] += 1
                stats["flips_held"] += int(kd == "held" and flip[a:b + 1].any())
                stats["capped"] += int(b - a < need(a, b))
                if kd != "held":
                    ratio = float(th[a + 1:b + 1].sum()) / max(float(ang(R[a], R[b])), 1e-6)
                    stats["turned_path_ratio_max"] = round(max(stats["turned_path_ratio_max"] or 0.0, ratio), 2)
                last = done
                continue
            stats["ik_failed"] += 1
            floor, ceil = max(lo, last + 1), lim - 1
            if small:  # held or net_turned: drop the glitch (a warp would replay it)
                rows_of = lambda a_, b_: math.ceil(1.875 * float(np.abs(orig[b_, cols] - orig[a_, cols]).max()) / v_max / DT)  # noqa: E731, B023
                a, b = widen(a, b, rows_of, floor, ceil)
                ease(a, b)
                stats["eased"] += 1
            else:
                rows_of = lambda a_, b_: math.ceil(1.875 * float(secs(a_, b_).sum()) / DT)  # noqa: E731, B023
                a, b = widen(a, b, rows_of, floor, ceil)
                warp(a, b)
                stats["warped"] += 1
            ref.palm_fixed[a + 1:b, j] = True
            stats["capped"] += int(b - a < rows_of(a, b))
            last = b
        rows = np.flatnonzero(ref.palm_fixed[:, j])
        if len(rows):
            ref.waxes[rows, j] = fk_axes(sim, ref.q[rows])[:, j]  # the observed palm: the repaired hand's
        if blends:
            rb = np.array([_palm_rot(x, j) for x in fk(sim, ref.q[blends])])
            stats["blend_palm_dev_deg_max"] = round(max(stats["blend_palm_dev_deg_max"] or 0.0, float(ang(rb, R[blends]).max())), 1)
        ch = np.flatnonzero(np.abs(ref.q[:, cols] - orig[:, cols]).max(axis=1) > 1e-9)
        if len(ch):
            r_ = np.unique(np.clip(np.r_[ch, ch + 1], 1, K - 1))
            stats["max_row_step_rad"] = max(stats["max_row_step_rad"],
                                            round(float(np.abs(ref.q[r_][:, cols] - ref.q[r_ - 1][:, cols]).max()), 4))
    ref.has_axes &= ~ref.palm_fixed
    stats["fixed_rows"] = int(ref.palm_fixed.sum())
    if misses:
        stats["ik_miss_m_p50_p99_max"] = [round(float(x), 4) for x in np.percentile(misses, [50, 99, 100])]
    return stats


def palm_turn_key() -> list | None:
    """The palm-turn repair as the split key records it (None when off): its round and every constant, so a run plays
    and resumes only with the reference it trained on (twin_play compares it)."""
    return [PALM_TURN_VERSION, PALM_TURN_MAX_DEG_S, PALM_TURN_STEP_RAD, PALM_TURN_JUMP_RAD, PALM_TURN_HOLD_DEG, PALM_TURN_PAD_S,
            PALM_TURN_MAX_WIN_S, PALM_TURN_PULL, PALM_TURN_REJOIN_S, PALM_TURN_REJOIN_RAD_S, PALM_TURN_MEET_RAD,
            PALM_TURN_MISS_M, PALM_TURN_PATH_RATIO] if PALM_TURN_MAX_DEG_S else None


def palm_report(ref, sim) -> dict:
    """What the final reference still asks the policy to replay, per side and split: the motion logger's palm flips (more
    than 90 deg within 0.3 s) and snap rows (an arm joint over PALM_TURN_JUMP_RAD in one 25 Hz step)."""
    kp, out = fk(sim, ref.q), {}
    for j, side in enumerate(SIDES):
        R = np.array([_palm_rot(kp[k], j) for k in range(ref.K)])
        flip = np.zeros(ref.K, bool)
        for lag in range(1, int(0.3 / DT + 1e-6) + 1):
            for x in np.flatnonzero(np.einsum("kji,kji->k", R[lag:], R[:-lag]) < 1.0):
                flip[x:x + lag + 1] = True
        fs = np.flatnonzero(flip & ~np.r_[False, flip[:-1]])
        snap = np.flatnonzero(np.r_[False, np.abs(np.diff(ref.q[:, NS * j:NS * j + 7], axis=0)).max(axis=1) > PALM_TURN_JUMP_RAD])
        out[side] = {"flips": {"train": int((~ref.val[fs]).sum()), "held_out": int(ref.val[fs].sum())},
                     "snap_rows": {"train": int((~ref.val[snap]).sum()), "held_out": int(ref.val[snap].sum())}}
    return out


def ik_arm_posture(sim, d, q, targets, side, prefer, pull=IK_POSTURE_PULL) -> tuple[np.ndarray, float]:
    """ik_arm with a pull toward a preferred arm posture (prefer, 7): damped least squares on the keypoint error plus
    pull x (prefer - q), so the redundant 7-joint arm keeps the posture it would have rather than any that reaches."""
    import mujoco

    m, cols, q = sim.m, np.arange(NS * side, NS * side + 7), q.copy()
    bodies, jac = sim.kp_body[NK * side:NK * side + 4], np.zeros((3, sim.m.nv))
    for it in range(IK_ITERS + 1):
        d.qpos[sim.qadr] = q
        mujoco.mj_kinematics(m, d)
        err = targets - d.xpos[bodies]
        miss = float(np.linalg.norm(err, axis=1).max())
        if it == IK_ITERS or (miss < 1e-4 and np.abs(prefer - q[cols]).max() < 1e-3):
            return q, miss
        mujoco.mj_comPos(m, d)
        J = np.vstack([(mujoco.mj_jacBody(m, d, jac, None, int(b)), jac[:, sim.dadr[cols]].copy())[1] for b in bodies])
        dq = np.linalg.solve(J.T @ J + (IK_DAMP ** 2 + pull) * np.eye(7), J.T @ err.ravel() + pull * (prefer - q[cols]))
        q[cols] = np.clip(q[cols] + np.clip(dq, -0.2, 0.2), sim.lo[cols], sim.hi[cols])
    return q, miss


def standoff(ref, sim, inst, rows, a0, a1, hold) -> dict:
    """The active arm's path around one pick-and-place (v4; the constants above): held STANDOFF_M straight above the
    grasp pose while the object waits, brought straight down onto it, holding the grasp pose while the fingers close;
    while holding, the object (at hold in the hand) carried along the demo's own object path with the hand turned as at
    the grasp (an upright object stays upright), kept LIFT_M over its grasp height until the lowering onto the release
    point, PRESS_M under it, where the hand stays while the fingers open; then straight up STANDOFF_M and eased back onto
    the demo. ref.q's arm columns in rows rewritten by ik_arm; a row the arm cannot reach mixes toward the demo's own
    pose (then the demo itself); the grasp row is untouched. -> (IK stats, the object's point at the release)."""
    import mujoco

    j, kg, kr = inst["side"], inst["kg"], inst["kr"]
    ease = lambda x: np.clip(x, 0.0, 1.0) ** 2 * (3 - 2 * np.clip(x, 0.0, 1.0))  # noqa: E731  smoothstep
    arm = np.arange(NK * j, NK * j + 4)
    rel_end, arrive = kr + RELEASE_STEPS, kg - PRE_STEPS  # the hand at the grasp pose as the fingers start closing
    w = np.where(rows < kg, ease((rows - a0) / STANDOFF_IN) * (1 - ease((rows - (arrive - APPROACH_STEPS)) / APPROACH_STEPS)),
                 np.where(rows > rel_end, ease((rows - rel_end) / RETREAT_STEPS) * (1 - ease((rows - a1) / RETREAT_STEPS)), 0.0))
    # line: how much of the arm's pose is the pinned one (the grasp pose before the grasp, the carried one while held,
    # the release pose after), against the demo's own: blended in over the LINE_IN steps before the final approach (the
    # demo's own path, on the larger hand, led with the wrist into the object), held through the carry and the release,
    # faded out after the retreat
    line = np.where(rows < kg, ease((rows - (arrive - APPROACH_STEPS - LINE_IN)) / LINE_IN),
                    np.where(rows > kr, 1 - ease((rows - min(rel_end + RETREAT_STEPS, a1)) / RETREAT_STEPS), 1.0))
    line = np.where(rows < kg, line * ease((rows - a0) / STANDOFF_IN), line)  # a short lead-in: no jump at the window start
    # the carry: the object at the grasp point for LIFT_DELAY steps (the grip forms), then onto the demo's own object path
    # over the lift; the hand's pose there is the grasp pose moved with it (no turn)
    c = lambda r: object_centre(ref.kp[int(r)], j, hold)  # noqa: E731  the demo's object point
    c_g = c(kg)
    follow = ease((rows - kg - LIFT_DELAY) / LIFT_STEPS)
    path = np.array([c_g + fo * (c(min(r, kr)) - c_g) for r, fo in zip(rows, np.where(rows > kr, 1.0, follow))])
    pinned = np.where((rows < kg)[:, None, None], ref.kp[kg][arm][None], ref.kp[kg][arm][None] + (path - c_g)[:, None, :])
    base = (1 - line)[:, None, None] * ref.kp[rows][:, arm] + line[:, None, None] * pinned
    # the height: at least the grasp height + LIFT_M while held, lowered to PRESS_M under the release point over the
    # LOWER_STEPS ending LOWER_SETTLE before it, held there while the fingers open, the press fading as the hand backs up
    z_obj = path[:, 2]
    lift = np.maximum(0.0, c_g[2] + LIFT_M * follow - z_obj)
    down = ease((rows - (kr - LOWER_SETTLE - LOWER_STEPS)) / LOWER_STEPS)
    dz = np.where((rows > kg) & (rows <= kr), (1 - down) * lift - down * PRESS_M,
                  np.where(rows > kr, -PRESS_M * (1 - ease((rows - rel_end) / RETREAT_STEPS)), 0.0))
    d, worst, kept, mixed, held = mujoco.MjData(sim.m), 0.0, 0, 0, set()
    demo, cols = ref.q.copy(), np.arange(NS * j, NS * j + 7)
    pos = {int(r): n for n, r in enumerate(rows)}
    # solved outward from the grasp, backwards to the window's start and forwards to its end, each row warm-started on
    # its neighbour's answer with a pull toward the demo's own arm posture: the elbow stays on one branch and the answer
    # meets the demo where the weights fade (starts from blended joint poses flipped the elbow)
    for order in (range(kg - 1, a0 - 1, -1), range(kg + 1, int(rows[-1]) + 1)):
        q = demo[kg].copy()
        for r in order:
            n = pos.get(r)
            if n is None or (w[n] <= 1e-3 and line[n] <= 1e-3 and abs(dz[n]) <= 1e-5):
                q = demo[r].copy()
                continue
            want = base[n] + (w[n] * STANDOFF_M + dz[n]) * UP
            fallback = ref.kp[r, arm] + dz[n] * UP if kg < r <= rel_end else base[n]  # held: the demo's own turn; else no standoff
            for mix in (0.0, 0.33, 0.66, 1.0):  # a pose the arm cannot reach: toward the fallback
                start = demo[r].copy()
                start[cols] = q[cols]
                qn, miss = ik_arm_posture(sim, d, start, (1 - mix) * want + mix * fallback, j, demo[r, cols])
                if miss <= IK_MISS_M and penetration(sim, qn[None])[0, j] > PEN_M:
                    miss = 9.0  # inside the robot's own body: not a pose to train on
                if miss <= IK_MISS_M:
                    break
            if miss > IK_MISS_M and rel_end < r <= a1:  # after the release, to the window's end: the hand holds where it
                held.add(r)                              # was (the demo's own pose there came down onto the placed cup)
                ref.q[r, cols] = q[cols]
                continue
            if miss > IK_MISS_M:
                kept, q = kept + 1, demo[r].copy()
                continue
            mixed += mix > 0
            worst = max(worst, miss)
            ref.q[r, cols] = qn[cols]
            q = qn
    # out of a held stretch: eased from the held pose over RETREAT_STEPS (not a one-step jump back to the demo)
    for h in sorted(r for r in held if r + 1 not in held):
        for k in range(1, RETREAT_STEPS + 1):
            r = h + k
            if r in held or r > int(rows[-1]) or ref.last[r] != ref.last[h]:
                break
            e = ease(k / (RETREAT_STEPS + 1))
            ref.q[r, cols] = (1 - e) * ref.q[h, cols] + e * ref.q[r, cols]
    lo_r, hi_r = max(a0 - 1, 0), min(int(rows[-1]) + 1, ref.K - 1)
    raw = np.abs(np.diff(ref.q[lo_r:hi_r + 1, cols], axis=0)).max(initial=0.0)
    # the cap stays clear of the same hand's other picks: after the previous one's release, before the next one's grasp
    same = [i for i in ref.instances if i["side"] == j and i is not inst and not i.get("synthetic")]
    floor = max([int(i["kr"]) + RELEASE_STEPS + 1 for i in same if i["kg"] < kg], default=0)
    ceil = min([int(i["kg"]) - 1 for i in same if i["kg"] > kg], default=ref.K - 1)
    planned = ref.q.copy() if ARM_SLEW_RAD else None
    slewed = arm_slew(ref, cols, kg, a0, int(rows[-1]), floor, ceil) if ARM_SLEW_RAD else []
    out = [r for r in slewed if r < rows[0] or r > rows[-1]]  # caught up past the window: their keypoints here
    if out:
        ref.kp[out] = fk(sim, ref.q[out])
        ref.uvc_rw[out, j] = 0.0  # off the worker's path, as the window's rows
        lo_r, hi_r = max(min(lo_r, min(out) - 1), 0), min(max(hi_r, max(out) + 1), ref.K - 1)
    # what the cap cost: the palm's distance from its planned place where the hand meets the object (the grasp's close
    # and lift) and leaves it (the lowering and the release), and capped rows that go inside the robot's own body
    span = [r for r in slewed if kg - PRE_STEPS <= r <= kg + LIFT_DELAY or kr - LOWER_SETTLE - LOWER_STEPS <= r <= rel_end]
    palm_dev = float(np.linalg.norm(fk(sim, ref.q[span])[:, NK * j + PALM] - fk(sim, planned[span])[:, NK * j + PALM],
                                    axis=1).max()) if span else 0.0
    # rows the cap put inside the body (the demo's own pose can be inside already: those are not the cap's) are not
    # scored, as any reference pose inside the body (PEN_M)
    inside = 0
    if slewed:
        sl = np.array(slewed)
        pushed = sl[(penetration(sim, ref.q[sl])[:, j] > PEN_M) & ~(penetration(sim, planned[sl])[:, j] > PEN_M)]
        ref.scored[pushed, j] = False
        inside = len(pushed)
    ref.qd[lo_r + 1:hi_r + 1] = np.clip(np.diff(ref.q[lo_r:hi_r + 1], axis=0) / DT, -10, 10)
    at_kr = path[int(np.flatnonzero(rows == kr)[0])] if (rows == kr).any() else c(kr)
    step = np.abs(np.diff(ref.q[lo_r:hi_r + 1, cols], axis=0)).max(initial=0.0)
    return {"standoff_ik_miss_m": round(worst, 4), "standoff_rows_kept_demo": kept, "standoff_rows_mixed": int(mixed),
            "standoff_rows_held_clear": len(held), "standoff_arm_step_max_rad": round(float(step), 4),
            "standoff_arm_step_raw_max_rad": round(float(raw), 4), "standoff_arm_slew_rows": len(slewed),
            "standoff_slew_palm_dev_m": round(palm_dev, 4), "standoff_slew_rows_inside_body": inside,
            "lift_max_m": round(float(lift[(rows > kg) & (rows <= kr)].max(initial=0.0)), 4)}, at_kr


def arm_slew(ref, cols, kg, lo, hi, floor=0, ceil=None) -> list:
    """ARM_SLEW_RAD: the arm's joints (cols) capped at ARM_SLEW_RAD per 25 Hz step outward from the grasp row kg (kept
    as is), forwards and backwards within its run and [floor, ceil] (the same hand's previous release, next grasp);
    past [lo, hi] a pass stops once it has caught up with the unchanged rows (no new jump at the window's edge), at
    most ARM_SLEW_CATCHUP rows out. -> the rows it changed."""
    run_lo = max(int(max(x for x in getattr(ref, "run_start", [0]) if x <= kg)), int(floor))
    run_hi = min(int(ref.last[kg]), int(ref.K - 1 if ceil is None else ceil))
    changed = []
    for d, start, stop in ((1, kg + 1, min(run_hi, hi + ARM_SLEW_CATCHUP)), (-1, kg - 1, max(run_lo, lo - ARM_SLEW_CATCHUP))):
        r = start
        while (r <= stop) if d > 0 else (r >= stop):
            prev = ref.q[r - d, cols]
            new = prev + np.clip(ref.q[r, cols] - prev, -ARM_SLEW_RAD, ARM_SLEW_RAD)
            if np.abs(new - ref.q[r, cols]).max() > 1e-9:
                ref.q[r, cols] = new
                changed.append(r)
            elif (r > hi) if d > 0 else (r < lo):
                break  # caught up past the window
            r += d
    return changed


def shape_grasps(ref, sim) -> None:
    """Per pick-and-place instance, the active hand's fingers reshaped around the object (OBJECT_RADIUS_M, GRIP_SQUEEZE
    above), ref.q / ref.kp / ref.qd rewritten inside [appear, end], the grasp and place points and the aperture taken
    from the shaped hand; provenance grasp_shaping per instance."""
    note, free = [], {0: 0, 1: 0}  # per side, the first row the next instance may reshape
    ref.uvc_rw = ref.uvc.copy()  # the video term's landmark weights in the reward and metrics (uvc stays the measurement)
    if getattr(ref, "palm_fixed", None) is not None:
        ref.uvc_rw[ref.palm_fixed] = 0.0  # smooth_palm_turns turned the hand off the worker's there
    order, demo_q = sorted(ref.instances, key=lambda i: i["kg"]), ref.q.copy()
    lead_in = STANDOFF_IN + LINE_IN + APPROACH_STEPS + PRE_STEPS
    for n_, inst in enumerate(order):
        j, kg, kr, a0, a1 = inst["side"], inst["kg"], inst["kr"], inst["appear"], inst["end"]
        a0 = int(min(max(a0, free[j]), kg - 1))  # windows overlap where one segment names several objects
        nxt = next((x["kg"] for x in order[n_ + 1:] if x["side"] == j), None)
        if nxt is not None:  # the next object on this hand needs its own lead-in: this one's tail and retreat end first
            a1 = int(min(a1, max(nxt - lead_in - RETREAT_STEPS, kr + RELEASE_STEPS + 1, (kr + nxt) // 2 - RETREAT_STEPS)))
        free[j] = a1 + RETREAT_STEPS + 1
        cols = np.arange(NS * j + 7, NS * j + NS)
        radius, word = object_radius(inst)
        width = 2 * radius
        closed = demo_q[kg, cols].copy()  # the demo's own grasp shape (an earlier instance may have reshaped nearby rows)
        q_open = np.clip(np.zeros(len(cols)), ref.lo[cols] if hasattr(ref, "lo") else sim.lo[cols], sim.hi[cols])
        alphas = np.linspace(0.0, GRIP_ALPHA_MAX, 101)  # past 1: closing further than the demo's grasp shape
        Q = np.repeat(ref.q[kg][None], len(alphas), axis=0)
        Q[:, cols] = q_open + alphas[:, None] * (closed - q_open)
        kp = fk(sim, Q)
        gap = np.linalg.norm(kp[:, NK * j + GRASP[0]] - kp[:, NK * j + GRASP[1]], axis=1)

        def alpha_for(target):  # the last blend, closing from open, before the thumb-index gap first falls under target
            under = np.flatnonzero(gap < target)
            k = (under[0] - 1) if len(under) else len(alphas) - 1
            return float(alphas[max(k, 0)])
        a_pre, a_grip = alpha_for(width + PRE_CLEAR_M), alpha_for(GRIP_SQUEEZE * width)
        pre, grip = q_open + a_pre * (closed - q_open), q_open + a_grip * (closed - q_open)
        if OPEN_APPROACH:
            pre = q_open
        # to RETREAT_STEPS past the window: the open hand and the retreat hold to its end (its last step checks the hand
        # is clear of the placed object) and ease back onto the demo after it
        rows = np.arange(a0, min(a1 + RETREAT_STEPS, ref.K - 1, nxt - 2 if nxt is not None else ref.K) + 1)
        w_pre = np.clip((rows - a0) / max(kg - PRE_STEPS - a0, 1), 0, 1)  # demo -> open, over the approach
        f = (1 - w_pre)[:, None] * ref.q[rows][:, cols] + w_pre[:, None] * pre
        close = (rows >= kg - PRE_STEPS) & (rows < kg)
        wc = np.clip((rows - (kg - PRE_STEPS)) / PRE_STEPS, 0, 1)[:, None]
        f = np.where(close[:, None], (1 - wc) * pre + wc * grip, f)  # pre -> the contact shape, by the grasp
        # held: from the contact shape to fully curled over GRIP_RAMP steps (contact stops the fingers on the object
        # and the servo's push is the grip); released: back to the contact shape in 2 steps, then fully open
        squeeze = q_open + GRIP_ALPHA_MAX * (closed - q_open)
        wg = np.clip((rows - kg) / GRIP_RAMP, 0, 1)[:, None]
        f = np.where(((rows >= kg) & (rows <= kr))[:, None], (1 - wg) * grip + wg * squeeze, f)
        rel = (rows > kr) & (rows <= kr + RELEASE_STEPS)
        wr = np.clip((rows - kr - 2) / max(RELEASE_STEPS - 2, 1), 0, 1)[:, None]
        # v4: opened all the way (every finger at once): back to the pre shape alone, the thumb let go first and the
        # still-pressing fingertips tipped the placed object over
        f = np.where(rel[:, None], np.where((rows - kr <= 2)[:, None], grip, (1 - wr) * grip + wr * q_open), f)
        back = rows > kr + RELEASE_STEPS
        wb = np.clip((rows - a1) / RETREAT_STEPS, 0, 1)[:, None]
        f = np.where(back[:, None], (1 - wb) * q_open + wb * ref.q[rows][:, cols], f)
        ref.q[np.ix_(rows, cols)] = np.clip(f, sim.lo[cols], sim.hi[cols])
        ref.w[np.ix_(rows, cols)] = np.maximum(ref.w[np.ix_(rows, cols)], 1.0 * ref.scored[rows, j][:, None])  # the shaped fingers are targets
        ref.kp[rows] = fk(sim, ref.q[rows])
        # the retreat holds its standoff to the window's end (the episode's last step checks the hand is clear) and
        # eases back onto the demo over the RETREAT_STEPS after it
        wide = rows
        hold = default_hold(radius)  # fit_holds measures the real one on the object the sim has
        misses, place_pt = standoff(ref, sim, inst, wide, a0, a1, hold)
        ref.kp[wide] = fk(sim, ref.q[wide])
        ref.uvc_rw[rows, j] = 0.0  # the video reward: not scored where the shaped grasp leaves the worker's path
        lo_r, hi_r = max(a0 - 1, 0), min(int(wide[-1]) + 1, ref.K - 1)
        ref.qd[lo_r + 1:hi_r + 1] = np.clip(np.diff(ref.q[lo_r:hi_r + 1], axis=0) / DT, -10, 10)
        grasp_pt = lambda k: object_centre(ref.kp[k], j, hold)  # noqa: E731
        # the object waits off-scene until the hand holds its standoff: it appears on its support just before the
        # straight final approach (the episode still starts at appear)
        inst.update(pick=grasp_pt(kg), place=place_pt, hold=hold, u_place=inst["u_pick"],  # carried unturned: a pan's pan points as at the grasp
                     aperture=float(width), radius_m=radius, radius_from=word,
                    demo_aperture=float(inst["aperture"]), show=int(max(a0, kg - PRE_STEPS - APPROACH_STEPS)))
        note.append({"id": inst["id"], "name": inst["name"], "radius_m": radius, "from": word, "demo_gap_m": round(float(gap[-1]), 4),
                     "open_gap_m": round(float(gap[0]), 4), "alpha_pre": a_pre, "alpha_grip": a_grip,
                     "grip_gap_m": round(float(np.interp(a_grip, alphas, gap)), 4), **misses})
    # from the final reference (a later pick's own pass can repair a jump an earlier one's stats still show)
    left, by_id = [], {i["id"]: i for i in order}
    for x in note:
        inst = by_id[x["id"]]
        j_, lo_, hi_ = inst["side"], max(int(inst["appear"]) - 1, 0), min(int(inst["end"]) + RETREAT_STEPS + 1, ref.K - 1)
        c_ = np.arange(NS * j_, NS * j_ + 7)
        if ARM_SLEW_RAD and np.abs(np.diff(ref.q[lo_:hi_ + 1, c_], axis=0)).max(initial=0.0) > ARM_SLEW_RAD + 1e-4:
            left.append(x["id"])
    if left:
        print(f"twin_train: the shaped arm still steps over {ARM_SLEW_RAD} rad at picks {left} (see grasp_shaping)", flush=True)
    if ref.instances:
        ref.provenance["grasp_shaping"] = {"per_instance": note, "radius_m": dict(OBJECT_RADIUS_M), "default_m": OBJECT_RADIUS_DEFAULT_M,
                                           "pre_clear_m": PRE_CLEAR_M, "grip_squeeze": GRIP_SQUEEZE,
                                           "standoff_m": STANDOFF_M, "approach_steps": APPROACH_STEPS, "retreat_steps": RETREAT_STEPS,
                                           "grip_alpha_max": GRIP_ALPHA_MAX, "palm_face_m": PALM_FACE_M, "lift_m": LIFT_M, "press_m": PRESS_M,
                                           "arm_slew_rad": ARM_SLEW_RAD, "arm_slew_catchup": ARM_SLEW_CATCHUP,
                                           "min_carry_m": MIN_CARRY_M,  # find_instances' release rule (0: as before)
                                           # 2026-12-03, keyed: fit_holds' finger rounding and prepare's arm smoothing (0 / False: as before)
                                           "finger_smooth_s": FINGER_SMOOTH_S, "finger_letgo": bool(FINGER_LETGO),
                                           "shaped_smooth_s": SHAPED_SMOOTH_S, "shaped_lock": bool(SHAPED_LOCK),
                                           # picks where a jump over the cap is left (catch-up ran out, or a neighbour)
                                           "arm_slew_left": left,
                                           "what": "object sizes are category priors from the name (not measured); the active "
                                                   "hand's fingers reshaped around them in each pick-and-place window; the "
                                                   "arm's steps there capped at arm_slew_rad per 25 Hz step (0: not capped)"}


SHAPED_SMOOTH_S = 0.0  # s, sigma of smooth_shaped's Gaussian over the rows shape_grasps rewrote (0: off). Held at 0
# (2026-12-03) until version 2's re-gate (armgate.py) keeps it; 0.06 was version 1's and version 2's
SHAPED_SMOOTH_FINGERS = False  # the fingers too (2026-12-02 MODE=ref: whole-side smoothing doubled finger jerk after the release)
SHAPED_LOCK = True  # 2026-12-03: the grasp and placement rows kept exact (version 1 without it tilted two cups at the release)


def shaped_lock_rows(ref, j) -> np.ndarray:
    """The rows smooth_shaped leaves exact on side j: per instance of that hand, kg - PRE_STEPS .. kg + LIFT_DELAY and
    kr - LOWER_SETTLE - LOWER_STEPS .. kr + RELEASE_STEPS (shape_grasps' contact spans, as its slew report counts them)."""
    lock = np.zeros(ref.K, bool)
    for inst in getattr(ref, "instances", None) or []:
        if int(inst["side"]) != j:
            continue
        kg, kr = int(inst["kg"]), int(inst["kr"])
        lock[max(kg - PRE_STEPS, 0):max(kg + LIFT_DELAY + 1, 0)] = True
        lock[max(kr - LOWER_SETTLE - LOWER_STEPS, 0):max(kr + RELEASE_STEPS + 1, 0)] = True
    return lock


def smooth_shaped(ref, sim, before) -> dict | None:
    """SHAPED_SMOOTH_S (2026-12-02): shape_grasps writes the active arm row by row (IK, its reach fallbacks, the slew
    cap) after prepare's low-pass, so its corners reach the robot as jerk: the final reference's wrist jerk p95 was 3-9
    times higher inside the pick-and-place windows than outside them, 10-43 times in the held phase. Per side, a
    zero-phase Gaussian over the arm joints (j0-j6; the fingers too with SHAPED_SMOOTH_FINGERS, which doubled finger
    jerk after the release) of the rows it changed, blended in by a smooth mask (1 on those rows, easing to 0 within
    about 3 sigma, so nothing further out moves; the blend keeps joint limits, and the Gaussian itself makes no step
    larger than the rows' own); ref.kp and ref.qd recomputed. SHAPED_LOCK (2026-12-03): the mask is 0 on
    shaped_lock_rows and eases back over about 3 sigma, so the arrival, grasp, lowering, press and release poses are
    shape_grasps' own. -> what it moved."""
    if not SHAPED_SMOOTH_S:
        return None
    from scipy.ndimage import gaussian_filter1d

    sig, out, rows = SHAPED_SMOOTH_S / DT, {"sigma_s": SHAPED_SMOOTH_S, "lock": bool(SHAPED_LOCK)}, np.zeros(ref.K, bool)
    for j, side in enumerate(SIDES):
        cols = np.arange(NS * j, NS * j + (NS if SHAPED_SMOOTH_FINGERS else 7))  # the arm (j0-j6), or the whole side
        changed = (np.abs(ref.q[:, cols] - before[:, cols]) > 1e-9).any(axis=1)
        if not changed.any():
            continue
        m = np.clip(3.0 * gaussian_filter1d(changed.astype(float), sig, mode="constant"), 0.0, 1.0)
        m[changed] = 1.0
        locked = shaped_lock_rows(ref, j) if SHAPED_LOCK else np.zeros(ref.K, bool)
        if locked.any():
            keep = np.clip(3.0 * gaussian_filter1d(locked.astype(float), sig, mode="constant"), 0.0, 1.0)
            keep[locked] = 1.0
            m *= 1.0 - keep
        g = gaussian_filter1d(ref.q[:, cols], sig, axis=0, mode="nearest")
        new = np.clip((1 - m)[:, None] * ref.q[:, cols] + m[:, None] * g, sim.lo[cols], sim.hi[cols])
        new[locked] = ref.q[locked][:, cols]  # exact, not merely within float error of the blend
        moved = np.abs(new - ref.q[:, cols])
        ref.q[:, cols] = new
        rows |= m > 0
        out[side] = {"rows_changed": int(changed.sum()), "rows_blended": int((m > 0).sum()), "rows_locked": int(locked.sum()),
                     "arm_moved_max_rad": round(float(moved[:, :7].max()), 4),
                     "fingers_moved_max_rad": round(float(moved[:, 7:].max(initial=0.0)), 4)}
    if rows.any():
        kp0 = ref.kp[rows].copy()
        ref.kp[rows] = fk(sim, ref.q[rows])
        d = np.linalg.norm((ref.kp[rows] - kp0).reshape(int(rows.sum()), -1, 3), axis=-1)
        out["keypoints_moved_m"] = {"p95": round(float(np.percentile(d, 95)), 4), "max": round(float(d.max()), 4)}
        ref.qd = np.clip(np.vstack([np.zeros((1, NJ)), np.diff(ref.q, axis=0) / DT]), -10, 10)
    return out

def _fcol(j, f, k) -> int:
    """q column of side j's finger f (1 the thumb .. 5 the little), joint k (1..4)."""
    return NS * j + 7 + (f - 1) * 4 + (k - 1)


def synth_grasp(sim, d, q_pre, j, og, centre) -> tuple:
    """Close side j's fingers from q_pre onto the object geoms og (centre: its centre) as d holds them (GRASP_* above):
    -> (the grip pose: contact + GRASP_SQUEEZE_RAD on the closing joints, the contact pose, info) or (None, None, info)
    when no finger or thumb setting reaches it. Kinematic only (mj_kinematics + mj_geomDistance); d.qpos is left at
    the last pose tried."""
    import mujoco

    m = sim.m
    geoms = {}

    def links(f, k0):
        if (f, k0) not in geoms:
            names = {f"{SIDES[j]}_finger{f}_link{k}" for k in range(k0, 5)}
            geoms[f, k0] = [g for g in range(m.ngeom) if m.body(m.geom_bodyid[g]).name in names and m.geom_contype[g]]
        return geoms[f, k0]

    def dist(gs, q, ft=None):
        d.qpos[sim.qadr] = q
        mujoco.mj_kinematics(m, d)
        best, pt = 1.0, None
        for a in gs:
            for b in og:
                x = mujoco.mj_geomDistance(m, d, a, b, 0.02, ft)
                if x < best:
                    best, pt = x, (None if ft is None else ft[3:].copy())
        return best, pt

    def close(q, f, k):  # joint k of finger f up from where it is to the first touch (bisected); -> touched
        c, gs = _fcol(j, f, k), links(f, k)
        if dist(gs, q)[0] <= 0.0:
            return True
        while q[c] + GRASP_STEP_RAD <= sim.hi[c]:
            q[c] += GRASP_STEP_RAD
            if dist(gs, q)[0] <= 0.0:
                a, b = q[c] - GRASP_STEP_RAD, q[c]
                for _ in range(6):
                    q[c] = 0.5 * (a + b)
                    a, b = (a, q[c]) if dist(gs, q)[0] <= 0.0 else (q[c], b)
                q[c] = a
                return True
        q[c] = sim.hi[c]
        return False

    ft = np.zeros(6)
    q, closing = q_pre.copy(), []
    for f in (2, 3, 4, 5):
        for k in (1, 3, 4):
            close(q, f, k)
            closing.append(_fcol(j, f, k))
    pts = [dist(links(f, 1), q, ft) for f in (2, 3, 4, 5)]
    pts = [p for x, p in pts if x < GRASP_TOUCH_M]
    info = {"fingers_touching": len(pts)}
    if not pts:
        return None, None, info
    cf, best = np.mean(pts, axis=0) - centre, None
    t1s = np.linspace(sim.lo[_fcol(j, 1, 1)], sim.hi[_fcol(j, 1, 1)], THUMB_GRID[0])
    t2s = np.linspace(sim.lo[_fcol(j, 1, 2)], sim.hi[_fcol(j, 1, 2)], THUMB_GRID[1])
    for t1 in t1s:
        for t2 in t2s:
            qt = q.copy()
            qt[_fcol(j, 1, 1)], qt[_fcol(j, 1, 2)] = t1, t2
            qt[_fcol(j, 1, 3)] = qt[_fcol(j, 1, 4)] = max(sim.lo[_fcol(j, 1, 3)], 0.0)
            if dist(links(1, 1), qt)[0] <= 0.0:
                continue  # this thumb setting starts inside the object
            if not (close(qt, 1, 3) | close(qt, 1, 4)):
                continue
            x, ct = dist(links(1, 1), qt, ft)
            if x > GRASP_TOUCH_M:
                continue
            a = ct - centre
            cos = float(a @ cf / max(np.linalg.norm(a) * np.linalg.norm(cf), 1e-9))
            if best is None or cos < best[0]:
                best = (cos, qt)
    if best is None:
        return None, None, info
    contact, grip = best[1], best[1].copy()
    for c in closing + [_fcol(j, 1, 3), _fcol(j, 1, 4)]:
        grip[c] = min(grip[c] + GRASP_SQUEEZE_RAD, sim.hi[c])
    return grip, contact, {**info, "thumb_cos": round(best[0], 3)}


def fit_holds(ref, sim) -> None:
    """Per real pick-and-place, where its object (the one this sim has: an asset or the stand-in) sits in the hand and
    the fingers' grip on it (FIT_*, GRASP_* above): at the grasp pose with the fingers pre-shaped, each candidate offset
    is pushed out along the palm normal to the first spot clear of the hand, the grip synthesised there (synth_grasp;
    none: the blend toward the demo's shape), then simulated: the fingers closed to it without gravity, then
    FIT_HOLD_STEPS with it. inst hold, pick and place follow the winner (the shaped arm path does not depend on it) and
    the active hand's fingers in ref.q / kp / qd from the close to the release take its grip, its closing joints
    GRASP_HOLD_RAD further once grasped (the hold squeeze, ramped in over GRIP_RAMP steps after kg); provenance
    grasp_fit. Then smooth_fingers (FINGER_SMOOTH_S) rounds the active hand's finger corners around every pick, the
    held rows kept (provenance finger_smoothing).
    Deterministic (MuJoCo on the CPU)."""
    import mujoco

    m, d = sim.m, mujoco.MjData(sim.m)
    g0, sub, note = m.opt.gravity.copy(), int(round(1 / FPS / PHYS_DT)), []
    try:
        for inst in ref.instances:
            if inst.get("synthetic"):
                continue
            s, j, kg, kr = sim.slots[inst["slot"]], inst["side"], inst["kg"], inst["kr"]
            cols = np.arange(NS * j + 7, NS * j + NS)
            # the rows the grip is written into: the close (from the open hand, PRE_STEPS before the grasp) to the
            # release, inside this instance's own shaped window and run (not the previous or next one's rows)
            run0 = int(max(x for x in getattr(ref, "run_start", [0]) if x <= kg))
            nxt = min((x["show"] for x in ref.instances if not x.get("synthetic") and x["side"] == j and x["kg"] > kg), default=ref.K)
            lo_r = max(kg - PRE_STEPS + 1, inst["show"] + 1, run0 + 1)
            hi_r = min(kr + RELEASE_STEPS, int(ref.last[kr]), nxt - 1)
            q_pre, q_sq = ref.q[kg].copy(), ref.q[kg].copy()
            q_pre[cols], q_sq[cols] = ref.q[lo_r - 1, cols], ref.q[min(kg + GRIP_RAMP, kr), cols]
            og = [g for g in range(m.ngeom) if m.geom_bodyid[g] == s["body"] and m.geom_contype[g]]
            yaw = math.atan2(inst["u_pick"][1], inst["u_pick"][0]) if s["reach_off"] else 0.0
            rot, quat = _yaw(yaw), _yaw_rest(yaw, s["rest"])
            body = s["body"]

            def place(off):  # the robot at the grasp pose, fingers pre-shaped; the object at off; -> the hand's frame
                mujoco.mj_resetData(m, d)
                d.qpos[sim.qadr], d.ctrl[sim.act] = q_pre, q_pre
                for s2 in sim.slots:
                    d.qpos[s2["qadr"]:s2["qadr"] + 7] = [*s2["park"], 1, 0, 0, 0]
                    for k in s2["mocap"].values():
                        d.mocap_pos[k] = [-5.0, 0.0, -2.0]
                mujoco.mj_kinematics(m, d)
                fr = hand_frame(keypoints(sim, d), j)
                d.qpos[s["qadr"]:s["qadr"] + 7] = [*(fr[0] + off[0] * fr[1] + off[1] * fr[2] + off[2] * fr[3] - rot @ s["grasp_w"]), *quat]
                mujoco.mj_kinematics(m, d)  # positions and contacts only: a probe deep inside the hand can fail the solver
                mujoco.mj_collision(m, d)
                return fr

            def clear():
                return min([c.dist for c in d.contact[:d.ncon] if body in (m.geom_bodyid[c.geom1], m.geom_bodyid[c.geom2])] or [1.0]) >= -1e-3

            def in_hand(fr):
                return np.array([(d.xpos[body] - fr[0]) @ a for a in fr[1:]])

            def hold(off, q_grip):  # -> (creep over the hold's last second, total move in the hand, turn in deg)
                r0 = in_hand(place(off))  # from where it was put: closing the fingers counts too
                up0 = d.xmat[body].reshape(3, 3) @ s["up"]  # its axis as put (the turn counts the closing too)
                m.opt.gravity[:] = 0
                for k in range(FIT_CLOSE_STEPS):
                    wk = (k + 1) / FIT_CLOSE_STEPS
                    d.ctrl[sim.act] = (1 - wk) * q_pre + wk * q_grip
                    for _ in range(sub):
                        mujoco.mj_step(m, d)
                m.opt.gravity[:] = g0
                for k in range(FIT_HOLD_STEPS):
                    for _ in range(sub):
                        mujoco.mj_step(m, d)
                    if k == FIT_HOLD_STEPS - FPS - 1:
                        mujoco.mj_kinematics(m, d)
                        mid = in_hand(hand_frame(keypoints(sim, d), j))
                mujoco.mj_kinematics(m, d)
                end = in_hand(hand_frame(keypoints(sim, d), j))
                turn = math.degrees(math.acos(float(np.clip(up0 @ (d.xmat[body].reshape(3, 3) @ s["up"]), -1.0, 1.0))))
                return float(np.linalg.norm(end - mid)), float(np.linalg.norm(end - r0)), turn

            best, tried, turns = None, 0, []
            for fo in FIT_F:
                for lo in FIT_L:
                    no = next((x for x in np.arange(*FIT_N) if (place((x, fo, lo)), clear())[1]), None)
                    if no is None:
                        continue
                    off = (float(no + FIT_GAP_M), float(fo), float(lo))
                    place(off)
                    grip, contact, info = synth_grasp(sim, d, q_pre, j, og, d.xpos[s["body"]].copy())
                    # the blend toward the demo's grasp shape is tried too (it held the pan's handle better)
                    for grip, contact, info in ([(grip, contact, info)] if grip is not None else []) + [(q_sq, ref.q[kg], {})]:
                        creep, drift, turn = hold(off, grip)
                        tried += 1
                        ok = key_ok(creep, drift)
                        if ok:
                            turns.append(turn)
                        # held ones first; of them the least turning (FIT_PREFER_TURN) or the least creeping
                        key = (not ok, (turn if FIT_PREFER_TURN else creep) if ok else (creep if drift <= FIT_DRIFT_M else drift))
                        if best is None or key < best[0]:
                            best = (key, off, creep, drift, grip, contact, info, turn)
            if best is None:  # nothing clear of the hand out to FIT_N's end: the default stays
                note.append({"id": inst["id"], "name": inst["name"], "hold_m": None, "tried": 0})
                continue
            _, off, creep, drift, grip, contact, info, turn = best
            old = inst["hold"]
            # the release row: the grasp pose carried along the object path, PRESS_M lower (where standoff's IK fell back
            # toward the demo's own turn the hand's frame there differs and this place is approximate)
            _, n, f, l = hand_frame(ref.kp[kr], j)
            inst["place"] = inst["place"] + sum((a - b) * u for a, b, u in zip(off, old, (n, f, l)))
            inst["hold"], inst["pick"] = off, object_centre(ref.kp[kg], j, off)
            # the fingers: pre -> the grip by the grasp, held to the release; then 2 steps to the contact pose (the
            # squeeze let go; FINGER_LETGO: halfway at the first, else all at once) and open over the rest of
            # RELEASE_STEPS (shape_grasps' open hand after)
            rows = np.arange(lo_r, hi_r + 1)
            q_open = np.clip(np.zeros(len(cols)), sim.lo[cols], sim.hi[cols])
            w = np.clip((rows - (lo_r - 1)) / max(kg - (lo_r - 1), 1), 0, 1)[:, None]
            wr = np.clip((rows - kr - 2) / max(RELEASE_STEPS - 2, 1), 0, 1)[:, None]
            fq = np.where((rows <= kr)[:, None], (1 - w) * q_pre[cols] + w * grip[cols],
                          (1 - wr) * contact[cols] + wr * q_open)
            # once grasped, the hold squeeze: the closing joints GRASP_HOLD_RAD further over GRIP_RAMP steps, to the release
            tight = grip.copy()
            hc = [_fcol(j, f, k) for f in (2, 3, 4, 5) for k in (1, 3, 4)] + [_fcol(j, 1, 3), _fcol(j, 1, 4)]
            tight[hc] = np.minimum(grip[hc] + GRASP_HOLD_RAD, sim.hi[hc])
            wh = np.clip((rows - kg) / GRIP_RAMP, 0, 1)[:, None]
            fq = np.where(((rows > kg) & (rows <= kr))[:, None], (1 - wh) * grip[cols] + wh * tight[cols], fq)
            if FINGER_LETGO:  # the first step after the release halfway from the release row's fingers to the contact pose
                wk = min(max((kr - kg) / GRIP_RAMP, 0.0), 1.0)
                fq = np.where((rows == kr + 1)[:, None], 0.5 * ((1 - wk) * grip[cols] + wk * tight[cols] + contact[cols]), fq)
            ref.q[np.ix_(rows, cols)] = np.clip(fq, sim.lo[cols], sim.hi[cols])
            ref.kp[rows] = fk(sim, ref.q[rows])
            end = min(hi_r + 1, int(ref.last[kr]))  # its next step too, within the run
            ref.qd[lo_r:end + 1] = np.clip(np.diff(ref.q[lo_r - 1:end + 1], axis=0) / DT, -10, 10)
            note.append({"id": inst["id"], "name": inst["name"], "hold_m": [round(x, 4) for x in off], "creep_m": round(creep, 4),
                         "drift_m": round(drift, 4), "turn_deg": round(turn, 2), "held": key_ok(creep, drift),
                         "synthesised": "thumb_cos" in info, **info, "tried": tried,
                         # the turn of every hold that kept its place (creep and drift): FIT_PREFER_TURN's choice
                         "held_turns_deg": [round(x, 1) for x in sorted(turns)]})
    finally:
        m.opt.gravity[:] = g0
    ref.provenance["finger_smoothing"] = smooth_fingers(ref, sim)  # FINGER_SMOOTH_S: the shaped grip's corners
    set_counter(ref, sim)
    if note and getattr(ref, "slew", None) is not None:
        set_slew(ref)  # the fitted grip's closing and release are reference steps too (prepare's slew predates them)
    if note:
        ref.provenance["grasp_fit"] = {"per_instance": note, "what": "per pick, the object's place in the hand (palm normal, "
                                       "toward the fingers, along the knuckles; metres from the palm point) and the fingers' "
                                       "grip (closed to contact per finger, the thumb opposed, then squeezed GRASP_SQUEEZE_RAD) "
                                       f"that a simulated hold keeps: fingers closed without gravity, then {FIT_HOLD_STEPS / FPS:.1f} s "
                                       f"with it, under {FIT_CREEP_M} m over its last second and {FIT_DRIFT_M} m in all; on this "
                                       "sim's objects; once grasped the closing joints go grasp_hold_rad further (the hold squeeze)",
                                       "grasp_squeeze_rad": GRASP_SQUEEZE_RAD, "grasp_hold_rad": GRASP_HOLD_RAD,
                                       "prefer_turn": FIT_PREFER_TURN}  # the least turning held hold wins (else least creep)



FINGER_SMOOTH_S = 0.06  # s, sigma of smooth_fingers' Gaussian over the active hand's fingers around each pick (0: off)
FINGER_LETGO = True  # fit_holds lets the squeeze go over the 2 steps after the release (False: all in the first)


def smooth_fingers(ref, sim) -> dict | None:
    """FINGER_SMOOTH_S (2026-12-02): the grasp shaping writes the active hand's fingers (thumb and fingers 2-5) as
    straight-line blends (the close from PRE_STEPS before the grasp, the squeeze over GRIP_RAMP, the let-go and the
    open over RELEASE_STEPS, the way back after the retreat), and their corners were the largest finger and thumb jerk
    the robot made (gdrmotion on augur1-v9demo-r4, mean over the joints: 6672 rad/s^3 in the reference at the release,
    3012 reached; 1247 and 858 where the close starts). Per side and joined run (never across one twin's end), a
    zero-phase Gaussian over the finger joints of every instance's rows (appear to RETREAT_STEPS past its end), blended
    in by a smooth mask easing to 0 within about 3 sigma outside them; the held rows (grasp to release) are never moved,
    so the grip and its timing stay as fit_holds fitted them. ref.kp and ref.qd recomputed where it moved. -> what it
    moved."""
    if not FINGER_SMOOTH_S or not ref.instances:
        return None
    from scipy.ndimage import gaussian_filter1d

    sig, out, rows = FINGER_SMOOTH_S / DT, {"sigma_s": FINGER_SMOOTH_S}, np.zeros(ref.K, bool)
    starts = [int(x) for x in getattr(ref, "run_start", [0])]
    for j, side in enumerate(SIDES):
        cols = np.arange(NS * j + 7, NS * j + NS)
        span, held = np.zeros(ref.K, bool), np.zeros(ref.K, bool)
        for inst in ref.instances:
            if inst["side"] == j:
                span[int(inst["appear"]):min(int(inst["end"]) + RETREAT_STEPS, int(ref.last[inst["kg"]])) + 1] = True
                held[int(inst["kg"]):int(inst["kr"]) + 1] = True
        if not span.any():
            continue
        m, g = np.zeros(ref.K), ref.q[:, cols].copy()
        for s0, s1 in zip(starts, starts[1:] + [ref.K]):
            m[s0:s1] = np.clip(3.0 * gaussian_filter1d(span[s0:s1].astype(float), sig, mode="constant"), 0.0, 1.0)
            g[s0:s1] = gaussian_filter1d(ref.q[s0:s1, cols], sig, axis=0, mode="nearest")
        m[span], m[held] = 1.0, 0.0
        new = np.clip((1 - m)[:, None] * ref.q[:, cols] + m[:, None] * g, sim.lo[cols], sim.hi[cols])
        moved = np.abs(new - ref.q[:, cols])
        ref.q[:, cols] = new
        rows |= m > 0
        out[side] = {"rows_blended": int((m > 0).sum()), "held_rows_kept": int(held.sum()),
                     "thumb_moved_max_rad": round(float(moved[:, :4].max()), 4),
                     "fingers_moved_max_rad": round(float(moved[:, 4:].max()), 4)}
    if rows.any():
        ref.kp[rows] = fk(sim, ref.q[rows])
        k = np.flatnonzero(rows | np.r_[False, rows[:-1]])
        k = k[(k > 0) & ~np.isin(k, starts)]  # a run's first row keeps its own (no step from the run before)
        ref.qd[k] = np.clip((ref.q[k] - ref.q[k - 1]) / DT, -10, 10)
    return out

def set_counter(ref, sim) -> None:
    """Each instance's counter_z: its run's counter top (COUNTER_HALF_M above), low enough that an object of the run
    resting on it, even upright, is under its own drop height (lowest support - DROP_M, TwinEnv's drop_z), with 1 cm
    to spare: a knocked object counts as dropped and cannot slide into a target; from the real instances' pick and
    place (a synthetic variant made later copies its source's)."""
    low = {}
    for inst in ref.instances:
        if inst.get("synthetic"):
            continue
        b = sim.slots[inst["slot"]]["bottom"]
        z = min(inst["pick"][2] - b, inst["place"][2] - b - RACK_GAP_M) - DROP_M - b - 0.01
        low[inst.get("run", 0)] = min(low.get(inst.get("run", 0), z), z)
    for inst in ref.instances:
        if inst.get("run", 0) in low:
            inst["counter_z"] = float(low[inst.get("run", 0)])
    ref.provenance["counter_z"] = {str(k): round(v, 4) for k, v in low.items()}


def key_ok(creep, drift) -> bool:
    """fit_holds' held test."""
    return creep <= FIT_CREEP_M and drift <= FIT_DRIFT_M


def _flat(v) -> np.ndarray:
    v = np.array([v[0], v[1], 0.0])
    n = np.linalg.norm(v)
    return v / n if n > 1e-6 else np.array([1.0, 0.0, 0.0])


# ---- the sim -----------------------------------------------------------------------------------------------
def build_sim(objects_dir=None, instances=()) -> SimpleNamespace:
    """The T2 upper body with Wuji hands, a drawn sink, and per pick-and-place instance its object (an asset from
    objects_dir whose name shares a word with the instance's, else a stand-in), support, rack floor and target.
    objects_dir: one folder for every instance, or a list with one folder (or None) per joined run, by instance["run"]."""
    import mujoco

    spec = mujoco.MjSpec.from_file(str(rs.ROBOTS_DIR / MJCF))
    path = rs.ROBOTS_DIR / MJCF
    spec.meshdir = str((path.parent / (spec.meshdir or "")).resolve())
    spec.texturedir = str((path.parent / (spec.texturedir or "")).resolve())
    joints = {j.name: j for j in spec.worldbody.find_all(mujoco.mjtObj.mjOBJ_JOINT)}
    keep = set(NAMES)
    for a in list(spec.actuators):
        if a.target not in keep:
            spec.delete(a)
    for name, j in joints.items():
        if name not in keep:  # the free joint (fixed base), waist, head, legs
            spec.delete(j)
    for a in spec.actuators:
        _, kp, kv = next(g for g in GAINS if g[0] in a.target)
        effort = float(abs(a.ctrlrange[1]))  # the MJCF's motor torque limit
        a.gaintype, a.biastype = mujoco.mjtGain.mjGAIN_FIXED, mujoco.mjtBias.mjBIAS_AFFINE
        a.gainprm[0] = kp
        a.biasprm[0:3] = [0.0, -kp, -kv]
        a.ctrlrange, a.ctrllimited = list(joints[a.target].range), 1
        a.forcerange, a.forcelimited = [-effort, effort], 1
    for name in NAMES:
        if "finger" in name:
            joints[name].armature, joints[name].damping = FINGER_ARMATURE, [FINGER_DAMPING, 0.0, 0.0]
    for b in spec.worldbody.find_all(mujoco.mjtObj.mjOBJ_BODY):
        b.gravcomp = 1.0
    for side in SIDES:
        hand = [f"{side}_wrist_roll_link"] + [f"{side}_finger{f}_link{k}" for f in range(1, 6) for k in range(1, 5)]
        for i, x in enumerate(hand):
            for y in hand[i + 1:]:
                spec.add_exclude(bodyname1=x, bodyname2=y)
    spec.option.timestep, spec.option.integrator = PHYS_DT, mujoco.mjtIntegrator.mjINT_IMPLICITFAST
    world = spec.worldbody
    if not any(g.type == mujoco.mjtGeom.mjGEOM_PLANE for g in world.geoms):  # the MJCF brings its own floor
        world.add_geom(name="augur_floor", type=mujoco.mjtGeom.mjGEOM_PLANE, size=[0, 0, 0.05], rgba=[0.62, 0.6, 0.56, 1])
    world.add_light(pos=[1.2, 0.0, 2.6], dir=[-0.4, 0.0, -1.0])
    box, cyl = mujoco.mjtGeom.mjGEOM_BOX, mujoco.mjtGeom.mjGEOM_CYLINDER
    drawn = dict(contype=0, conaffinity=0)
    # Supports and rack floors hold objects only: the demo's hands were never checked against a scene and pass where a
    # slab would be, and a finger servoed into a static slab made MuJoCo's solver fail. Objects touch everything.
    holds, held = dict(contype=OBJECT_BIT, conaffinity=OBJECT_BIT), dict(contype=1 | OBJECT_BIT, conaffinity=1 | OBJECT_BIT)
    # the sink and counter, drawn only: basin 45 x 40 x 20 cm, counter slabs either side (positioned at reset)
    sink = world.add_body(name="sink", mocap=True, pos=[-5, 0, -2])
    steel, stone = [0.72, 0.74, 0.76, 0.55], [0.45, 0.45, 0.47, 1.0]
    for pos, size, rgba in (([0, 0, -0.005], [0.225, 0.2, 0.005], steel), ([0.225, 0, 0.1], [0.005, 0.2, 0.1], steel),
                            ([-0.225, 0, 0.1], [0.005, 0.2, 0.1], steel), ([0, 0.2, 0.1], [0.225, 0.005, 0.1], steel),
                            ([0, -0.2, 0.1], [0.225, 0.005, 0.1], steel), ([0, 0.45, 0.19], [0.3, 0.25, 0.01], stone),
                            ([0, -0.45, 0.19], [0.3, 0.25, 0.01], stone)):
        sink.add_geom(type=box, pos=pos, size=size, rgba=rgba, **drawn)
    counter = world.add_body(name="counter", mocap=True, pos=[-5, 0, -2])  # the run's counter (COUNTER_HALF_M), objects only
    counter.add_geom(type=box, pos=[0, 0, -0.01], size=[COUNTER_HALF_M, COUNTER_HALF_M, 0.01], rgba=[0.55, 0.53, 0.5, 1], **holds)
    slots = []

    def supports(name, half_xy, rack):
        pick = world.add_body(name=f"pick_{name}", mocap=True, pos=[-5, 0, -2])
        pick.add_geom(type=box, pos=[0, 0, -0.01], size=[*half_xy, 0.01], rgba=[0.5, 0.5, 0.52, 1], **holds)
        place = world.add_body(name=f"place_{name}", mocap=True, pos=[-5, 0, -2])
        fl = (RACK_FLOOR_HALF_M, RACK_FLOOR_HALF_M)  # the floor; the target (rack) is what counts as placed
        place.add_geom(type=box, pos=[0, 0, -0.01], size=[*fl, 0.01], rgba=[0.3, 0.32, 0.36, 0.6], **holds)
        for i in range(5):  # a rack's wires, drawn
            o = (i - 2) / 2 * 0.9
            place.add_geom(type=box, pos=[o * fl[0], 0, 0.004], size=[0.003, fl[1], 0.004], rgba=[0.8, 0.82, 0.85, 1], **drawn)
            place.add_geom(type=box, pos=[0, o * fl[1], 0.004], size=[fl[0], 0.003, 0.004], rgba=[0.8, 0.82, 0.85, 1], **drawn)
        target = world.add_body(name=f"target_{name}", mocap=True, pos=[-5, 0, -2])
        target.add_geom(type=box, pos=[0, 0, 0.15], size=[*rack, 0.15], rgba=[0.2, 0.8, 0.3, 0.12], **drawn)

    dirs, by_run, assets_note = objects_dir if isinstance(objects_dir, (list, tuple)) else [objects_dir], {}, None
    for k, folder in enumerate(dirs):
        if folder:
            try:
                by_run[k] = read_manifest(Path(folder))
            except Exception as error:  # noqa: BLE001  a broken objects folder leaves that run's stand-ins
                assets_note = f"objects not used ({type(error).__name__}: {error})"[:300]
    for inst in instances:  # one object per instance, so a chain of two has both
        name, n = f"i{inst['id']}", len(slots)
        assets = by_run.get(inst.get("run", 0) if len(dirs) > 1 else 0, [])
        rack, support = (0.2, 0.2), (0.25, 0.25)  # a rack, and a sink floor or counter: a nudged item stays on it
        # the asset sharing the most name words (the first of a tie); one twin_objects built without a mesh means the
        # stand-in below, never another object's mesh
        words = lambda x: set(x.lower().replace(",", " ").split())  # noqa: E731
        best = max(((len(words(inst["name"]) & words(a["name"])), -k, a) for k, a in enumerate(assets)), default=None,
                   key=lambda x: x[:2])
        asset = best[2] if best and best[0] and not best[2].get("primitive") else None
        fell = None
        if asset and _fell(asset):  # its mesh fell over in its own settle test: the stand-in, labelled
            fell, asset = asset, None
        if asset:
            try:
                body = attach_asset(spec, asset["mjcf"], name, [0.0, 40.0 + 2 * n, 0.3])
                supports(name, support, rack)
                slots.append(dict(name=name, kind=inst["kind"], standin=False, label=asset["name"], body_name=body, mjcf=str(asset["mjcf"]),
                                  grasp_local=None, bottom=None, reach_off=0.0, support=support, rack=rack, settle=asset.get("settle")))
                continue
            except Exception as error:  # noqa: BLE001
                assets_note = f"{asset['name']}: not used ({type(error).__name__}: {error})"[:300]
        body = world.add_body(name=f"obj_{name}", pos=[0.0, 40.0 + 2 * n, 0.1])  # parked far out of view
        body.add_freejoint()
        if inst["kind"] == "cup":  # as wide as the demo's grip at the grasp, so following the closing hand meets it
            radius = float(np.clip(0.5 * inst["aperture"], CUP["radius"][0], CUP["radius"][1]))
            body.add_geom(type=cyl, size=[radius, CUP["half"], 0], mass=CUP["mass"], rgba=[0.85, 0.25, 0.2, 1],
                          friction=[1.2, 0.01, 0.001], condim=4, **held)
            info = dict(grasp_local=np.zeros(3), bottom=CUP["half"], reach_off=0.0, size_m=[round(2 * radius, 3), 2 * CUP["half"]])
        else:
            hx, hy, hz = PAN["handle"]
            dx = hx + PAN["radius"] - 0.01
            body.add_geom(type=box, size=[hx, hy, hz], mass=0.1, rgba=[0.15, 0.15, 0.15, 1], friction=[1.2, 0.01, 0.001], condim=4, **held)
            body.add_geom(type=cyl, pos=[dx, 0, -0.012], size=[PAN["radius"], PAN["half"], 0], mass=PAN["mass"] - 0.1,
                          rgba=[0.75, 0.76, 0.78, 1], friction=[1.0, 0.01, 0.001], condim=4, **held)
            info = dict(grasp_local=np.zeros(3), bottom=0.012 + PAN["half"], reach_off=dx, size_m=[2 * PAN["radius"], 2 * hx])
        supports(name, support, rack)
        why = "" if fell is None else (f" (its mesh {fell['name']} fell over in its settle test: tipped "
                                       f"{fell['settle']['tipped_deg']:.0f} deg)")
        slots.append(dict(name=name, kind=inst["kind"], standin=True, label=f"stand-in {inst['kind']} for the {inst['name']}{why}",
                          support=support, rack=rack, settle=None if fell is None else dict(fell["settle"], fell=True), **info))
    m = spec.compile()
    return index_sim(m, slots, assets_note)


def objects_dirs(objects, twins) -> list:
    """Per twin, its twin_objects folder or None: `objects` (--objects) for one twin; several twins: the objects/ beside
    each twin that has a manifest.json (as each twin's task_segments.json beside it), else that twin's instances get
    stand-ins."""
    twins = [Path(x) for x in twins]
    if len(twins) == 1:
        return [objects]
    return [str(x.parent / "objects") if (x.parent / "objects" / "manifest.json").is_file() else None for x in twins]


def read_manifest(folder: Path) -> list[dict]:
    """A twin_objects job's holdable objects: manifest.json objects[] with files["asset.xml"] (relative to the folder).
    ponytail: its props (sink basin, racks) are not used yet; the drawn sink and the rack floors stand in."""
    manifest = json.loads((folder / "manifest.json").read_text())
    entries = manifest.get("objects", []) if isinstance(manifest, dict) else manifest
    out = []
    for e in entries:
        rel = (e.get("files") or {}).get("asset.xml") or e.get("mjcf")
        if rel and (folder / rel).is_file():
            # primitive: twin_objects' own stand-in (no mesh); build_sim uses its grip-sized stand-in for that instance
            # settle: its settle test (the MJCF body quat is where it ended), with the class prior it was built from
            st = ((e.get("asset") or {}).get("sim") or {}).get("settle") or {}
            out.append({"name": str(e.get("name") or ""), "mjcf": folder / rel,
                        "primitive": ((e.get("asset") or {}).get("engine")) == "primitive",
                        "settle": {"tipped_deg": st.get("tipped_deg"), "pass": st.get("pass"),
                                   "prior": str(e.get("prior_key") or e.get("class") or "")}})
    return out


def _fell(asset) -> bool:
    """OBJECT_REST: whether an asset of a standing kind (STANDING_PRIORS) fell over in its settle test (tipped more than
    REST_TIP_MAX_DEG), so its rest pose is not the object as the demo held it."""
    st = asset.get("settle") or {}
    prior = set(str(st.get("prior") or "").lower().replace("_", " ").replace("-", " ").split())  # "Wine_glass" -> glass
    return bool(OBJECT_REST and st.get("tipped_deg") is not None and st["tipped_deg"] > REST_TIP_MAX_DEG
                and prior & set(STANDING_PRIORS))


def attach_asset(spec, path: Path, name: str, park) -> str:
    """An object MJCF's first body attached as a free body named obj_<name>_...; its colliding geoms also rest on the
    supports. ponytail: written before the twin_objects job existed; checked on a hand-made MJCF only."""
    import mujoco

    child = mujoco.MjSpec.from_file(str(path))
    child.meshdir = str((path.parent / (child.meshdir or "")).resolve())
    child.texturedir = str((path.parent / (child.texturedir or "")).resolve())
    body = spec.worldbody.add_frame(pos=park).attach_body(child.worldbody.first_body(), f"obj_{name}_", "")
    if not any(j.type == mujoco.mjtJoint.mjJNT_FREE for j in body.joints):
        body.add_freejoint()
    for g in body.find_all(mujoco.mjtObj.mjOBJ_GEOM):
        if g.contype or g.conaffinity:
            g.contype, g.conaffinity = g.contype | OBJECT_BIT, g.conaffinity | OBJECT_BIT
    return body.name


def index_sim(m, slots, assets_note=None) -> SimpleNamespace:
    """Addresses, keypoint offsets, geom masks; the trunk moved so the shoulders sit above the origin, feet on the floor."""
    import mujoco

    obj = mujoco.mjtObj
    jid = [mujoco.mj_name2id(m, obj.mjOBJ_JOINT, n) for n in NAMES]
    bid = lambda n: mujoco.mj_name2id(m, obj.mjOBJ_BODY, n)  # noqa: E731
    d = mujoco.MjData(m)
    mujoco.mj_kinematics(m, d)
    trunk = bid("trunk")
    robot = np.zeros(m.nbody, bool)
    for b in range(1, m.nbody):
        x = b
        while x and x != trunk:
            x = m.body_parentid[x]
        robot[b] = x == trunk
    rgeom = robot[m.geom_bodyid] & ((m.geom_contype != 0) | (m.geom_conaffinity != 0))
    low = min(float(d.geom_xpos[g][2] + (d.geom_xmat[g].reshape(3, 3) @ m.geom_aabb[g, :3])[2]
                    - np.abs(d.geom_xmat[g].reshape(3, 3)[2]) @ m.geom_aabb[g, 3:]) for g in np.flatnonzero(rgeom))
    shoulders = (d.xpos[bid("left_shoulder_pitch_link")] + d.xpos[bid("right_shoulder_pitch_link")]) / 2
    m.body_pos[trunk] += [-shoulders[0], 0.0, -low]
    mujoco.mj_kinematics(m, d)
    shoulders = (d.xpos[bid("left_shoulder_pitch_link")] + d.xpos[bid("right_shoulder_pitch_link")]) / 2  # (0, ~0, z)
    kp_body, kp_local = [], []
    for side in SIDES:
        for name in KP_BODIES:
            b = bid(f"{side}_{name}")
            kp_body.append(b)
            kp_local.append(np.zeros(3) if not name.endswith("link4") else _tip(m, d, bid(f"{side}_{name[:-1]}3"), b))
    hand_side, geom_side = np.full(m.ngeom, -1), np.full(m.ngeom, -1)
    thumb = np.zeros(m.ngeom, bool)
    for j, side in enumerate(SIDES):
        for g in range(m.ngeom):
            name = mujoco.mj_id2name(m, obj.mjOBJ_BODY, int(m.geom_bodyid[g])) or ""
            if robot[m.geom_bodyid[g]] and name.startswith(f"{side}_") and any(p in name for p in ("shoulder", "elbow", "wrist", "finger")):
                geom_side[g] = j  # the arm and hand only: a hand on a thigh is that hand's
            if name.startswith(f"{side}_") and ("finger" in name or "wrist_roll" in name):
                hand_side[g] = j
                thumb[g] = "finger1_" in name
    for s in slots:
        s["body"] = bid(s.get("body_name") or f"obj_{s['name']}")
        jnt = int(m.body_jntadr[s["body"]])
        s["qadr"], s["dadr"] = int(m.jnt_qposadr[jnt]), int(m.jnt_dofadr[jnt])
        s["geoms"] = np.zeros(m.ngeom, bool)
        for g in range(m.ngeom):  # the body and anything attached below it
            x = int(m.geom_bodyid[g])
            while x and x != s["body"]:
                x = int(m.body_parentid[x])
            s["geoms"][g] = x == s["body"] and (m.geom_contype[g] or m.geom_conaffinity[g])
        s["mocap"] = {k: int(m.body_mocapid[bid(f"{k}_{s['name']}")]) for k in ("pick", "place", "target")}
        s["park"] = np.array(m.body_pos[s["body"]], float)
        # its rest rotation (OBJECT_REST): the body's own quat from its MJCF; a stand-in's is the identity
        s["rest"] = np.array(m.body_quat[s["body"]] if OBJECT_REST else [1.0, 0.0, 0.0, 0.0], float)
        rest = np.empty(9)
        mujoco.mju_quat2Mat(rest, s["rest"])
        rest = rest.reshape(3, 3)
        s["up"] = rest[2].copy()  # the world's up at rest, in the body's frame
        if s["grasp_local"] is None:  # an asset: its colliding geoms' box at rest (its own frame turned by its rest rotation)
            lo, hi = _aabb(m, d, s, rest)
            s["grasp_local"], s["bottom"] = rest.T @ ((lo + hi) / 2), float((hi[2] - lo[2]) / 2)
        s["grasp_w"] = rest @ np.asarray(s["grasp_local"], float)  # body origin to grasp point at rest, before the yaw
    palm_local, wrist = [], []
    for j, side in enumerate(SIDES):  # distal: wrist roll link -> middle finger base; palmar: where that finger curls
        w = bid(f"{side}_wrist_roll_link")
        rw = d.xmat[w].reshape(3, 3)
        distal = rw.T @ (d.xpos[bid(f"{side}_finger3_link1")] - d.xpos[w])
        distal /= np.linalg.norm(distal)
        k = NK * j + 6  # the middle fingertip
        tip = lambda k=k, w=w, rw=rw: rw.T @ (d.xpos[kp_body[k]] + d.xmat[kp_body[k]].reshape(3, 3) @ kp_local[k] - d.xpos[w])  # noqa: E731
        before = tip()
        adr = m.jnt_qposadr[mujoco.mj_name2id(m, obj.mjOBJ_JOINT, f"{side}_finger3_joint1")]
        d.qpos[adr] += 0.3
        mujoco.mj_kinematics(m, d)
        palmar = tip() - before
        d.qpos[adr] -= 0.3
        mujoco.mj_kinematics(m, d)
        palmar -= (palmar @ distal) * distal
        palm_local.append(np.column_stack([distal, palmar / np.linalg.norm(palmar)]))  # columns: distal, palmar
        wrist.append(w)
    lo, hi = m.jnt_range[jid].T.copy()
    default = np.zeros(NJ)
    for j, sign in ((0, 1.0), (1, -1.0)):
        for n, v in DEFAULT_ARM.items():
            default[NS * j + ARM_JOINTS.index(n)] = v * (sign if n != "shoulder_pitch" else 1.0)
    return SimpleNamespace(
        m=m, qadr=m.jnt_qposadr[jid].copy(), dadr=m.jnt_dofadr[jid].copy(),
        act=np.array([mujoco.mj_name2id(m, obj.mjOBJ_ACTUATOR, n) for n in NAMES]), lo=lo, hi=hi,
        default=np.clip(default, lo, hi), kp_body=np.array(kp_body), kp_local=np.array(kp_local), robot_geom=rgeom,
        hand_side=hand_side, geom_side=geom_side, thumb=thumb, slots=slots, sink=int(m.body_mocapid[bid("sink")]),
        counter=int(m.body_mocapid[bid("counter")]),
        res=np.array([RES[part(n)] for n in NAMES]), assets_note=assets_note, palm_local=np.array(palm_local), wrist=np.array(wrist),
        trunk_pos=[round(float(x), 4) for x in m.body_pos[trunk]], shoulders=shoulders.copy(), trunk=trunk)


def _tip(m, d, link3: int, link4: int) -> np.ndarray:
    """A fingertip in its link4 frame: the far end of link4's drawn mesh along link3 -> link4 (as worker_twin.T2Arms)."""
    import mujoco

    direction = d.xmat[link4].reshape(3, 3).T @ (d.xpos[link4] - d.xpos[link3])
    verts = []
    for g in range(m.ngeom):
        if m.geom_bodyid[g] != link4 or m.geom_type[g] != mujoco.mjtGeom.mjGEOM_MESH or m.geom_contype[g] or m.geom_conaffinity[g]:
            continue
        k, rot = m.geom_dataid[g], np.zeros(9)
        mujoco.mju_quat2Mat(rot, m.geom_quat[g])
        verts.append(m.mesh_vert[m.mesh_vertadr[k]:m.mesh_vertadr[k] + m.mesh_vertnum[k]] @ rot.reshape(3, 3).T + m.geom_pos[g])
    v = np.vstack(verts)
    return v[int(np.argmax(v @ direction))]


def _aabb(m, d, slot, rest=None) -> tuple[np.ndarray, np.ndarray]:
    """The slot's colliding geoms' box in the body's own frame, or (rest: its rotation matrix) in that frame turned by it."""
    body = slot["body"]
    rot, pos = d.xmat[body].reshape(3, 3), d.xpos[body]
    turn = rot.T if rest is None else rest @ rot.T
    pts = []
    for g in np.flatnonzero(slot["geoms"]):
        r = d.geom_xmat[g].reshape(3, 3)
        c = d.geom_xpos[g] + r @ m.geom_aabb[g, :3]
        for corner in np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]) * m.geom_aabb[g, 3:]:
            pts.append(turn @ (c + r @ corner - pos))
    pts = np.array(pts)
    return pts.min(axis=0), pts.max(axis=0)


def keypoints(sim, d) -> np.ndarray:
    """(18, 3) keypoints in robot metres, world frame (the trunk is fixed)."""
    rot = d.xmat[sim.kp_body].reshape(-1, 3, 3)
    return d.xpos[sim.kp_body] + np.einsum("kij,kj->ki", rot, sim.kp_local)


def palm_axes(sim, d) -> np.ndarray:
    """(2 sides, 2 axes, 3): the robot palm's distal and palmar axes in the world."""
    rot = d.xmat[sim.wrist].reshape(2, 3, 3)
    return np.einsum("sij,sjk->ski", rot, sim.palm_local)


def fk_axes(sim, q) -> np.ndarray:
    import mujoco

    d = mujoco.MjData(sim.m)
    out = np.empty((len(q), 2, 2, 3))
    for i, qi in enumerate(q):
        d.qpos[sim.qadr] = qi
        mujoco.mj_kinematics(sim.m, d)
        out[i] = palm_axes(sim, d)
    return out


def fk(sim, q) -> np.ndarray:
    import mujoco

    d = mujoco.MjData(sim.m)
    out = np.empty((len(q), 2 * NK, 3))
    for i, qi in enumerate(q):
        d.qpos[sim.qadr] = qi
        mujoco.mj_kinematics(sim.m, d)
        out[i] = keypoints(sim, d)
    return out


def penetration(sim, q) -> np.ndarray:
    """(N, 2) how deep (m) each side's arm or hand is inside the robot's own body at each pose (0: clear)."""
    import mujoco

    d, out = mujoco.MjData(sim.m), np.zeros((len(q), 2))
    for i, qi in enumerate(q):
        d.qpos[sim.qadr] = qi
        mujoco.mj_fwdPosition(sim.m, d)
        g1, g2, dist = d.contact.geom1[:d.ncon], d.contact.geom2[:d.ncon], d.contact.dist[:d.ncon]
        both = sim.robot_geom[g1] & sim.robot_geom[g2]
        for j in range(2):
            sel = both & ((sim.geom_side[g1] == j) | (sim.geom_side[g2] == j))
            out[i, j] = max(0.0, -float(dist[sel].min())) if sel.any() else 0.0
    return out


def replay_contacts(sim, q) -> np.ndarray:
    """(N, 2) whether each side's arm or hand touches the robot's own body when the poses q are replayed closed loop
    (position servos, as the replay controller; robot-alone sim) from q[0]. MuJoCo failing resets to the pose."""
    import mujoco

    m, d, out = sim.m, mujoco.MjData(sim.m), np.zeros((len(q), 2), bool)
    bad = True
    for k, qk in enumerate(q):
        if bad:  # the start, or MuJoCo failed last step
            mujoco.mj_resetData(m, d)
            d.qpos[sim.qadr] = qk
        d.ctrl[sim.act] = qk
        before = int(d.warning[mujoco.mjtWarning.mjWARN_BADQACC].number)
        try:
            for _ in range(SUBSTEPS):
                mujoco.mj_step(m, d)
            bad = int(d.warning[mujoco.mjtWarning.mjWARN_BADQACC].number) > before
        except mujoco.FatalError:
            bad = True
        if bad:
            continue
        mujoco.mj_kinematics(m, d)
        mujoco.mj_collision(m, d)
        g1, g2 = d.contact.geom1[:d.ncon], d.contact.geom2[:d.ncon]
        both = sim.robot_geom[g1] & sim.robot_geom[g2]
        for j in range(2):
            out[k, j] = bool((both & ((sim.geom_side[g1] == j) | (sim.geom_side[g2] == j))).any())
    return out


def jitter(runs) -> dict:
    """Arm joint motion on scored steps, per side: speed p50/p90/p99 (rad/s), jerk p90 (rad/s^3), direction flips
    (consecutive steps of one joint moving opposite ways, each over FLIP_RAD) as a share of joint-steps and per joint
    per second, and the largest single-step change (rad). runs: per episode (steps, NINFO + NJ), the last NJ columns
    the step's joint change; a step after the sim went unstable is not counted."""
    speed, jerk, flips, pairs, big = [], [], 0, 0, 0.0
    for x in runs:
        if not len(x):
            continue
        dq, ok = x[:, NINFO:NINFO + NJ], x[:, 22] == 0
        for j in range(2):
            sc = (x[:, 5 * j + 4] > 0) & ok
            d = dq[:, NS * j:NS * j + 7]
            speed.append(np.abs(d[sc]).ravel() / DT)
            big = max(big, float(np.abs(d[sc]).max()) if sc.any() else 0.0)
            p = sc[1:] & sc[:-1]
            a, b = d[1:][p], d[:-1][p]
            flips += int(((np.abs(a) > FLIP_RAD) & (np.abs(b) > FLIP_RAD) & (np.sign(a) != np.sign(b))).sum())
            pairs += a.size
            t3 = sc[2:] & sc[1:-1] & sc[:-2]
            jerk.append(np.abs(d[2:] - 2 * d[1:-1] + d[:-2])[t3].ravel() / DT ** 3)
    speed, jerk = np.concatenate(speed or [[]]), np.concatenate(jerk or [[]])
    if not len(speed):
        return {"joint_steps": 0}
    return {"speed_rad_s": {f"p{q}": round(float(np.percentile(speed, q)), 3) for q in (50, 90, 99)},
            "jerk_rad_s3_p90": round(float(np.percentile(jerk, 90)), 1) if len(jerk) else None,
            "flip_share": round(flips / pairs, 4) if pairs else None,
            "flips_per_joint_s": round(flips / pairs * FPS, 3) if pairs else None,
            "max_step_rad": round(big, 4), "joint_steps": int(len(speed))}


def video_stats(px) -> dict:
    """Per hand-step reprojection px (video_terms; -1: no landmarks, left out): p50, p90, share within VID_OK_PX."""
    px = np.asarray(px, float).ravel()
    px = px[px >= 0]
    if not len(px):
        return {"hand_steps": 0}
    return {"p50": round(float(np.median(px)), 1), "p90": round(float(np.percentile(px, 90)), 1),
            f"within_{VID_OK_PX:.0f}px": round(float((px <= VID_OK_PX).mean()), 4), "hand_steps": int(len(px))}


def reference_jitter(ref, val: bool) -> dict:
    """jitter() of the reference itself (kinematic, after the low-pass) on one split's scored stretches."""
    runs = []
    for a, b, v in ref.stretches:
        if v == val:
            x = np.zeros((b - a - 1, NINFO + NJ))
            x[:, [4, 9]] = ref.scored[a + 1:b]
            x[:, NINFO:] = np.diff(ref.q[a:b], axis=0)
            runs.append(x)
    return jitter(runs)


def base_obs(q, qd, kp, ref, t: int) -> np.ndarray:
    """What the BC policy sees: its joints, velocities, keypoints, and FUTURE steps ahead the demo's keypoints and
    joint answers (relative to its own) with whether each hand is seen then."""
    ahead = [min(t + f, ref.last[t]) for f in FUTURE]  # padded with the run's last step, never into the next run
    return np.concatenate([q, 0.1 * qd, kp.ravel(), (ref.kp[ahead] - kp).ravel(), (ref.q[ahead] - q).ravel(),
                           ref.seen[ahead].ravel().astype(float)]).astype(np.float32)


NB = NJ * 2 + 2 * NK * 3 * (1 + len(FUTURE)) + NJ * len(FUTURE) + 2 * len(FUTURE)  # 602
NO = NB + 15 + 24 + 1  # + task part + palm axes (the worker's next, the robot's now) + time left
REL_Q = slice(NJ * 2 + 2 * NK * 3 * (1 + len(FUTURE)), NB - 2 * len(FUTURE))  # base_obs's ref.q[ahead] - q (FUTURE x NJ)
# The BC's targets (BC_TARGETS, 2026-11-28). "reference": each of its CHUNK targets is the demo's joint answer for that
# step plus what the network adds; the answer comes from the BC's own input (q plus base_obs's ref.q[ahead] - q: exact
# at the FUTURE steps, linear between them by ANCHOR_W, held past the last), so a BC that has learnt nothing replays the
# demo. "absolute" (every BC before): the angles themselves, a lossy copy of what it is shown. v3 (MuJoCo Warp, held-out
# steps): fingertips 4.1 cm off where replaying the same answers is 0.3 cm, arm jerk p90 46.5 against 26.2 rad/s^3.
BC_TARGETS = "reference"
ANCHOR_W = np.array([[np.interp(c + 1, FUTURE, e) for e in np.eye(len(FUTURE))] for c in range(CHUNK)])  # (CHUNK, FUTURE)


def reward(q, kp, q_ref, kp_ref, a_raw, a, a_prev, rate_ref, selfcol=False, wq=None, wk=None, track_scale=1.0) -> tuple[float, float]:
    """(tracking + regularisers, of which tracking): maximal when q and kp equal the demo's and the action steps as the
    demo does. wq / wk weigh joints / keypoints (the env lowers a flagged side's arm and palm-orientation points, and a
    masked side's all); track_scale scales the tracking (MASK_TRACK_W when both sides are masked). Task and palm terms
    are added by the env."""
    wq = np.ones(len(q)) if wq is None else wq
    wk = np.ones(len(kp)) if wk is None else wk
    track = track_scale * (W_POSE * math.exp(-float(np.sum(wq * (q - q_ref) ** 2) / wq.sum()) / SIG_Q ** 2)
                           + W_KP * math.exp(-float(np.sum(wk * np.sum((kp - kp_ref) ** 2, axis=-1)) / wk.sum()) / SIG_P ** 2))
    penalty = C_RATE * float(np.mean(((a - a_prev) - rate_ref) ** 2)) + C_LIMIT * float(np.mean(np.abs(a_raw - a))) + C_SELF * bool(selfcol)
    return track - penalty, track


class TwinEnv:
    """One simulated T2 following the reference from `start` for `length` steps; `plan`: instance ids whose objects
    take part (each appears at its own `appear` step). randomize: the episodes it draws itself (reset_random) get a
    --randomize draw; reset(start, length, plan) stays nominal unless given one."""

    def __init__(self, sim, ref, seed=0, terminate=True, mix=None, randomize=False):
        import mujoco

        self.mj, self.sim, self.ref, self.m = mujoco, sim, ref, sim.m
        self.d = mujoco.MjData(sim.m)
        self.rng, self.terminate = np.random.default_rng(seed), terminate
        self.mix = mix or {"primitive": 0.7, "chain": 0.0}
        self.randomize, self.dr = randomize, None  # dr: this episode's --randomize draw (None: nominal)
        self.nominal = {k: getattr(sim.m, k).copy() for k in DR_FIELDS} if randomize else None
        # training episodes, and the FUTURE steps their observations look ahead, stay clear of held-out steps
        look = max(FUTURE)
        clear = lambda a, b: not ref.val[a:min(b + look + 1, ref.last[a] + 1)].any()  # noqa: E731
        train = [(a, b) for a, b, v in ref.stretches if not v and b - a > TRACK_STEPS + look + 1]
        self.track_starts = np.concatenate([np.arange(a, b - TRACK_STEPS - look) for a, b in train]) if train else np.array([0])
        ins = [i for i in ref.instances if not i["val"] and not i.get("synthetic") and clear(i["appear"], i["end"])]
        self.primitives = [i["id"] for i in ins]
        self.synth = [i["id"] for i in ref.instances if i.get("synthetic")]  # --synth: kept variants, training episodes only
        self.chains = [(x["id"], y["id"]) for x, y in zip(ins, ins[1:]) if ref.last[x["a"]] == ref.last[y["a"]]  # one run
                       and (y["appear"] - x["end"]) * DT < CHAIN_GAP_S and clear(x["appear"], y["end"])]

    def reset_random(self):
        spec = sample_episode(self, self.rng)
        return self.reset(*spec, dr=dr_sample(self.sim, self.rng, self.nominal) if self.randomize else None)

    def reset(self, start, length, plan=(), dr=None):
        self.dr = dr
        with self._params():
            return self._reset(start, length, plan)

    def step(self, action):
        with self._params():
            return self._step(action)

    @contextlib.contextmanager
    def _params(self):
        """This episode's --randomize model fields in the model for the duration, the nominal ones back after (the envs
        of one process share one model)."""
        if self.dr is None:
            yield
            return
        if self.nominal is None:  # built without randomize but given a draw: the model is nominal here, keep it
            self.nominal = {k: getattr(self.m, k).copy() for k in DR_FIELDS}
        for k, v in self.dr["model"].items():
            getattr(self.m, k)[:] = v
        bvh = self.dr.get("bvh")
        if bvh is not None:
            bvh_nominal = self.m.bvh_aabb[bvh[0]].copy()
            self.m.bvh_aabb[bvh[0]] = bvh[1]
        try:
            yield
        finally:
            for k, v in self.nominal.items():
                getattr(self.m, k)[:] = v
            if bvh is not None:
                self.m.bvh_aabb[bvh[0]] = bvh_nominal

    def _reset(self, start, length, plan=()):
        mj, m, d, sim, ref = self.mj, self.m, self.d, self.sim, self.ref
        mj.mj_resetData(m, d)
        d.qpos[sim.qadr] = ref.q[start]
        d.ctrl[sim.act] = ref.q[start]
        for s in sim.slots:
            d.qpos[s["qadr"]:s["qadr"] + 7] = [*s["park"], 1, 0, 0, 0]
            for k in s["mocap"].values():
                d.mocap_pos[k] = [-5.0, 0.0, -2.0]
        if ref.layout.get("sink") is not None:
            d.mocap_pos[sim.sink] = [*ref.layout["sink"][:2], ref.layout["work_z"]]
        d.mocap_pos[sim.counter] = [-5.0, 0.0, -2.0]
        self.t, self.end = int(start), int(min(start + length, ref.last[start]))
        self.a_prev = ref.q[start].copy()
        self.plan, self.placed, self.inst, self.dropped = [ref.instances[i] for i in plan], set(), None, False
        self._appear()
        mj.mj_forward(m, d)
        return self.observe()

    def _appear(self):
        for n_, inst in enumerate(self.plan):
            if inst["id"] in self.placed or inst.get("show", inst["appear"]) > self.t:  # show: shape_grasps' standoff
                continue
            s, d = self.sim.slots[inst["slot"]], self.d
            pick, yaw = inst["pick"], math.atan2(inst["u_pick"][1], inst["u_pick"][0]) if s["reach_off"] else 0.0
            if self.dr is not None:  # --randomize: this episode's start offset (x, y, yaw)
                off = self.dr["object"][n_]
                pick, yaw = pick + [off[0], off[1], 0.0], yaw + off[2]
            rot = _yaw(yaw)
            body = pick - rot @ s["grasp_w"]
            foot = pick + rot @ [s["reach_off"], 0, 0]
            d.qpos[s["qadr"]:s["qadr"] + 7] = [*body, *_yaw_rest(yaw, s["rest"])]  # the yaw on top of its rest rotation
            d.qvel[s["dadr"]:s["dadr"] + 6] = 0
            d.mocap_pos[s["mocap"]["pick"]] = [foot[0], foot[1], pick[2] - s["bottom"]]
            rot_p = _yaw(math.atan2(inst["u_place"][1], inst["u_place"][0]))
            centre = inst["place"] + rot_p @ [s["reach_off"], 0, 0]
            floor = inst["place"][2] - s["bottom"] - RACK_GAP_M
            d.mocap_pos[s["mocap"]["target"]] = [centre[0], centre[1], floor]  # drawn only; the rack floor comes near the release
            if self.t < inst["kg"] - 2 and self._blocked(s):  # the hand is where the object goes: try again next step
                d.qpos[s["qadr"]:s["qadr"] + 7] = [*s["park"], 1, 0, 0, 0]
                continue
            if inst.get("counter_z") is not None:  # the run's counter under the work (fit_holds' set_counter)
                d.mocap_pos[self.sim.counter] = [pick[0], pick[1], inst["counter_z"]]
            self.mj.mj_fwdPosition(self.m, d)  # positions of the object just placed, for this step's observation
            self.inst = dict(inst, centre=np.array([centre[0], centre[1], floor + 0.1]), floor=floor, half=np.array(s["rack"]),
                             drop_z=min(inst["pick"][2] - s["bottom"], floor) - DROP_M, start_z=float(body[2]),
                             start=d.xpos[s["body"]].copy(), rack_at=np.array([centre[0], centre[1], floor]), rack_on=False, slot=s,
                             pick_top=float(pick[2] - s["bottom"]), pick_on=True)
            self.placed.add(inst["id"])
        inst = self.inst
        if inst is not None and not inst["rack_on"] and self.t >= inst["kr"] - RACK_LEAD:
            # The rack floor appears only near the release, under the object: earlier it could cut through the object
            # still waiting on its support when the demo let go close to where it picked up. An object held lower than
            # planned (it slid down in the grip, the arm sagged: 3-6 cm on 1cda6d04's meshes) is under the planned floor:
            # at the end of the lowering the floor and the target go to its actual bottom, at most RACK_LOWER_MAX_M lower.
            # (only an object that was lifted clear of its pick support: a cup shoved along its support is not placed)
            bottom, at = self._bottom(inst), inst["rack_at"][2]
            low = (not inst["pick_on"] and self.t >= inst["kr"] - LOWER_SETTLE
                   and at - RACK_LOWER_MAX_M <= bottom < at - 0.002)
            if low:
                dz = bottom - 0.002 - at
                inst["rack_at"], inst["centre"] = inst["rack_at"] + [0, 0, dz], inst["centre"] + [0, 0, dz]
                inst["floor"] += dz
                inst["drop_z"] = min(inst["drop_z"], inst["floor"] - DROP_M)
                # the counter and the drawn target with it (an object resting on the counter stays under drop_z)
                self.d.mocap_pos[self.sim.counter][2] += dz
                self.d.mocap_pos[inst["slot"]["mocap"]["target"]][2] += dz
            if low or bottom >= at - 0.002:
                self.d.mocap_pos[inst["slot"]["mocap"]["place"]] = inst["rack_at"]
                inst["rack_on"] = True
        if inst is not None and inst["pick_on"] and self.t > inst["kg"] and self._bottom(inst) >= inst["pick_top"] + PICK_CLEAR_M:
            self.d.mocap_pos[inst["slot"]["mocap"]["pick"]] = [-5.0, 0.0, -2.0]  # lifted clear: the pick support goes
            inst["pick_on"] = False

    def _bottom(self, inst) -> float:
        """The object's bottom height: its grasp point's height less its height over the base (upright approximation
        for the base): a floor appearing through it would throw it."""
        s, d = inst["slot"], self.d
        b = s["body"]
        return float(d.xpos[b][2] + (d.xmat[b].reshape(3, 3) @ s["grasp_local"])[2] - s["bottom"])

    def _blocked(self, slot) -> bool:
        """Whether the robot is inside the object just placed (positions and contacts recomputed for this)."""
        d, sim = self.d, self.sim
        self.mj.mj_fwdPosition(self.m, d)
        g1, g2, dist = d.contact.geom1[:d.ncon], d.contact.geom2[:d.ncon], d.contact.dist[:d.ncon]
        og = slot["geoms"]
        return bool(np.any(((og[g1] & sim.robot_geom[g2]) | (og[g2] & sim.robot_geom[g1])) & (dist < -0.002)))

    def observe(self):
        d, sim = self.d, self.sim
        q, qd, kp = d.qpos[sim.qadr], d.qvel[sim.dadr], keypoints(sim, d)
        if self.dr is not None:  # --randomize: noisy joints, velocities and keypoints in what the policies see
            q, qd, kp = (x + self.rng.normal(0.0, DR[k], x.shape) for x, k in ((q, "obs_q_rad"), (qd, "obs_qd_rad_s"), (kp, "obs_keypoint_m")))
        nxt = min(self.t + 1, self.ref.last[self.t])
        return np.concatenate([base_obs(q, qd, kp, self.ref, self.t), self._task_obs(kp),
                               self.ref.waxes[nxt].ravel(), palm_axes(sim, d).ravel(), [(self.end - self.t) / 250.0]]).astype(np.float32)

    def _task_obs(self, kp):
        out = np.zeros(15)
        if self.inst is None:
            return out
        inst, d = self.inst, self.d
        body = inst["slot"]["body"]
        out[inst["side"]] = 1
        out[2 + self._phase() - 1] = 1
        out[5:8] = d.xpos[body] - kp[[NK * inst["side"] + g for g in GRASP]].mean(axis=0)
        out[8:11] = d.xpos[body] - inst["centre"]
        out[11:14] = d.xmat[body].reshape(3, 3) @ inst["slot"]["up"]  # its up axis at rest, in the world
        out[14] = self._contacts()[0]
        return out

    def _phase(self) -> int:
        return 1 if self.t < self.inst["kg"] else 2 if self.t <= self.inst["kr"] else 3

    def _contacts(self) -> tuple[bool, bool, bool]:
        """(grip: the active hand's thumb and another of its parts on the object, any robot touch on it, self-collision)."""
        d, sim = self.d, self.sim
        g1, g2 = d.contact.geom1[:d.ncon], d.contact.geom2[:d.ncon]
        selfcol = bool(np.any(sim.robot_geom[g1] & sim.robot_geom[g2]))
        if self.inst is None:
            return False, False, selfcol
        og = self.inst["slot"]["geoms"]
        other = np.where(og[g1], g2, np.where(og[g2], g1, -1))
        other = other[other >= 0]
        mine = other[sim.hand_side[other] == self.inst["side"]]
        return bool(sim.thumb[mine].any() and (~sim.thumb[mine]).any()), bool(sim.robot_geom[other].any()), selfcol

    def _step(self, action):
        mj, m, d, sim, ref = self.mj, self.m, self.d, self.sim, self.ref
        a_raw = np.asarray(action, float)
        nonfinite = not np.isfinite(a_raw).all()  # a NaN or inf target: the episode ends as an unstable one (not a NaN reward)
        a = np.nan_to_num(np.clip(a_raw, sim.lo, sim.hi))
        d.ctrl[sim.act] = a
        bad = int(d.warning[mj.mjtWarning.mjWARN_BADQACC].number)
        try:
            for _ in range(SUBSTEPS):
                mj.mj_step(m, d)
            unstable = int(d.warning[mj.mjtWarning.mjWARN_BADQACC].number) > bad  # MuJoCo reset the data itself
        except mj.FatalError:
            unstable = True
        unstable = unstable or nonfinite
        if unstable:  # the episode ends here, counted (info[22]); the state goes back to the demo's so obs stays sane
            self.t = min(self.t + 1, ref.last[self.t])
            mj.mj_resetData(m, d)
            d.qpos[sim.qadr] = ref.q[self.t]
            mj.mj_forward(m, d)
            info = np.zeros(NINFO)
            info[20:23] = [-1 if self.inst is None else self.inst["id"], -1, 1]
            info[19], info[29:31] = -DROP_PENALTY, -1.0
            return self.observe(), -DROP_PENALTY, True, info
        mj.mj_kinematics(m, d)  # mj_step leaves positions one integration behind
        t = self.t = min(self.t + 1, int(self.ref.last[self.t]))  # never into the next joined run
        q, kp = d.qpos[sim.qadr], keypoints(sim, d)
        grip, touch, selfcol = self._contacts()
        wq, wk = np.ones(NJ), np.ones(2 * NK)
        for j in np.flatnonzero(ref.flagged[t]):  # the IK label's palm points the wrong way: follow its position only
            wq[NS * j:NS * j + 7] = PALM_W_FLAGGED
            wk[NK * j:NK * j + NK] = PALM_W_FLAGGED  # every keypoint but the palm point carries the label's palm orientation
            wk[NK * j + PALM] = 1.0
        tw = ref.track_w[t]  # a side whose reference is inside the body: tracked a little only
        wq, wk = wq * np.repeat(tw, NS), wk * np.repeat(tw, NK)
        r, _ = reward(q, kp, ref.q[t], ref.kp[t], a_raw, a, self.a_prev, ref.q[t] - ref.q[t - 1], selfcol, wq, wk, float(tw.max()))
        err = axis_errors(palm_axes(sim, d), ref.waxes[t])  # (2 sides, approach / closing deg)
        live = ref.scored[t] & ref.has_axes[t]
        err[~ref.has_axes[t]] = np.nan  # no worker palm here: left out of every palm share
        if live.any():  # the worker's palm orientation, which the IK label may miss
            r += W_PALM * float(np.mean(np.exp(-np.sum(err[live] ** 2, axis=1) / (2 * SIG_ANG ** 2))))
        vr, vpx = video_terms(ref, np.array([t]), kp[None])  # the hands where the video saw them
        r += float(vr[0])
        info = np.zeros(NINFO)
        info[23:27], info[27:29], info[29:31] = err.ravel(), ref.flagged[t], vpx[0]
        for j in range(2):
            c, kc = slice(NS * j, NS * j + NS), slice(NK * j, NK * j + NK)
            err = np.abs(q[c] - ref.q[t, c])
            dist = np.linalg.norm(kp[kc] - ref.kp[t, kc], axis=1)
            info[5 * j:5 * j + 5] = [err[:7].mean(), err[7:].mean(), dist[PALM], dist[TIPS].mean(), ref.scored[t, j]]
        info[10], info[20], info[21] = selfcol, -1, -1
        if self.inst is not None:
            inst, body = self.inst, self.inst["slot"]["body"]
            phase, rot = self._phase(), d.xmat[body].reshape(3, 3)
            pos = d.xpos[body] + rot @ [inst["slot"]["reach_off"], 0, 0]  # a pan's pan, not its handle
            up = abs(rot[2] @ inst["slot"]["up"]) >= UPRIGHT_COS or inst["kind"] == "pan"  # its up axis at rest
            moved = float(np.linalg.norm(d.xpos[body][:2] - inst["start"][:2])) >= MOVED_M  # an object never carried is not placed
            inside = moved and bool(np.all(np.abs(pos[:2] - inst["centre"][:2]) <= inst["half"]) and inst["floor"] - 0.02 <= pos[2] <= inst["floor"] + 0.3)
            resting = float(np.linalg.norm(d.qvel[inst["slot"]["dadr"]:inst["slot"]["dadr"] + 3])) < REST_MPS
            if phase == 1:  # to the grasp point (the body origin: a pan's handle)
                aim = object_centre(kp, inst["side"], inst["hold"])  # where the hand holds it
                r += W_REACH * math.exp(-float(np.sum((aim - d.xpos[body]) ** 2)) / SIG_REACH ** 2)
            elif phase == 2:
                r += W_HOLD * grip + W_CARRY * grip * math.exp(-float(np.sum((pos - inst["centre"]) ** 2)) / SIG_CARRY ** 2)
            else:
                r += W_PLACE * (inside and not touch and resting and up)
            if not self.dropped and pos[2] < inst["drop_z"] and not inside:
                self.dropped = True
                r -= DROP_PENALTY
            info[11:20] = [phase, grip, inside, not touch, resting, up, self.dropped, d.xpos[body][2] - inst["start_z"], 0]
            info[20], info[21] = inst["id"], inst["side"]
        info[19] = r
        self.a_prev = a
        self._appear()
        palm_off = max((info[5 * j + 2] for j in range(2) if ref.scored[t, j]), default=0.0)
        failed = self.terminate and (palm_off > TERM_M or self.dropped)
        info[31] = float(t >= self.end and not failed)
        return self.observe(), r, t >= self.end or failed, info


def _yaw(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


def _yaw_rest(a: float, rest) -> list:
    """The quaternion (w, x, y, z) of the rest rotation `rest` followed by a turn a about the world's z."""
    c, s = math.cos(a / 2), math.sin(a / 2)
    w, x, y, z = (float(v) for v in rest)
    return [c * w - s * z, c * x - s * y, c * y + s * x, c * z + s * w]


def sample_episode(env, rng) -> tuple:
    """A training episode (start, length, plan) as TwinEnv.reset_random and twin_gpu.GpuVecEnv draw it (env: its mix,
    primitives, synth, chains, track_starts, ref): a primitive (a --synth variant instead with the share W x their
    count against the real ones), a chain of two, else a tracking window."""
    r, ref = rng.random(), env.ref
    if r < env.mix["primitive"] and env.primitives:
        pool = env.primitives
        if env.synth:
            w = ref.synth_weight * len(env.synth)
            if rng.random() < w / (w + len(pool)):
                pool = env.synth
        i = ref.instances[int(rng.choice(pool))]
        return i["appear"], i["end"] - i["appear"], [i["id"]]
    if r < env.mix["primitive"] + env.mix["chain"] and env.chains:
        x, y = env.chains[int(rng.integers(len(env.chains)))]
        a, b = ref.instances[x], ref.instances[y]
        return a["appear"], b["end"] - a["appear"], [x, y]
    return int(rng.choice(env.track_starts)), TRACK_STEPS, []


def dr_sample(sim, rng, nominal, bvh=True) -> dict:
    """One episode's --randomize draw within DR: per plan place (two, a chain's) the object's start offset (x, y m,
    yaw rad), and the model fields (dr_model, from the nominal ones; bvh: the CPU sim's cup bounding volumes too,
    dr_bvh). A drawn episode's observations are noisy."""
    dr = {"object": np.column_stack([rng.uniform(-1, 1, (2, 2)) * DR["object_xy_m"], np.radians(rng.uniform(-1, 1, 2) * DR["object_yaw_deg"])]),
          "radius": rng.uniform(*DR["cup_radius_scale"], len(sim.slots)), "mass": rng.uniform(*DR["object_mass_scale"], len(sim.slots)),
          "friction": float(rng.uniform(*DR["friction_scale"])), "gain": rng.uniform(*DR["gain_scale"], NJ),
          "trunk": rng.uniform(-1, 1, 3) * DR["trunk_m"]}
    dr["model"], dr["bvh"] = dr_model(sim, nominal, dr), dr_bvh(sim, dr) if bvh else None
    return dr


def dr_bvh(sim, dr):
    """CPU MuJoCo only: each stand-in cup body's own bounding-volume rows (bvh_aabb: its broad- and midphase prune on
    them, compiled at the nominal radius) at a draw's radius, as (rows, values) or None; MuJoCo Warp prunes on
    geom_aabb and geom_rbound, which dr_model sets. Read from the model when it is nominal (outside an env's _params)."""
    m, rows, vals = sim.m, [], []
    for s, k_r in zip(sim.slots, dr["radius"]):
        if s["standin"] and s["kind"] == "cup":
            r = np.arange(m.body_bvhadr[s["body"]], m.body_bvhadr[s["body"]] + m.body_bvhnum[s["body"]])
            v = m.bvh_aabb[r].copy()
            v[:, 3:5] *= k_r
            rows.append(r)
            vals.append(v)
    return (np.concatenate(rows), np.concatenate(vals)) if rows else None


def dr_model(sim, nominal, dr) -> dict:
    """The DR_FIELDS of one draw: every geom's sliding friction, each actuator's kp and kv (NAMES order), the trunk's
    place, each object's mass (inertia and subtree masses with it) and each stand-in cup's radius (its bounds and
    inertia with it)."""
    m, p = sim.m, {k: v.copy() for k, v in nominal.items()}
    p["geom_friction"][:, 0] *= dr["friction"]
    p["actuator_gainprm"][sim.act, 0] *= dr["gain"]
    p["actuator_biasprm"][sim.act, 1:3] *= dr["gain"][:, None]
    p["body_pos"][sim.trunk] += dr["trunk"]
    for s, k_r, k_m in zip(sim.slots, dr["radius"], dr["mass"]):
        b = s["body"]
        dm, x = p["body_mass"][b] * (k_m - 1.0), b
        p["body_mass"][b] += dm
        p["body_inertia"][b] *= k_m
        while True:  # the object and every body above it (the world)
            p["body_subtreemass"][x] += dm
            if x == 0:
                break
            x = int(m.body_parentid[x])
        if s["standin"] and s["kind"] == "cup":  # one cylinder: radius r, half height h
            g = int(np.flatnonzero(s["geoms"])[0])
            r, h = p["geom_size"][g, 0], p["geom_size"][g, 1]
            p["body_inertia"][b] *= [(3 * (k_r * r) ** 2 + 4 * h * h) / (3 * r * r + 4 * h * h)] * 2 + [k_r ** 2]
            p["geom_size"][g, 0] *= k_r
            p["geom_aabb"][g, 3:5] *= k_r
            p["geom_rbound"][g] = math.hypot(k_r * r, h)
    return p


# ---- many envs in worker processes -------------------------------------------------------------------------
def _worker(conn, sim, ref, seeds, inherited=(), randomize=False):
    for c in inherited:  # the trainer's ends of the other workers' pipes, copied in by fork: closed, so EOF works
        c.close()
    try:
        _serve(conn, [TwinEnv(sim, ref, seed, randomize=randomize) for seed in seeds])
    except Exception:  # noqa: BLE001  the parent raises it (VecEnv._recv)
        try:
            conn.send(("error", traceback.format_exc()[-2000:]))
        except (BrokenPipeError, OSError):
            pass


def _serve(conn, envs):
    parent = os.getppid()
    while True:
        while not conn.poll(5.0):  # the trainer died (its pipe end can linger in a sibling): stop, do not hold the job
            if os.getppid() != parent:
                return
        try:
            cmd, arg = conn.recv()
        except EOFError:
            return
        if cmd == "reset":
            out = [(e.reset(*spec) if spec else e.reset_random()) for e, spec in zip(envs, arg)]
            conn.send((np.array(out), np.array([e.t for e in envs])))
        elif cmd == "step":
            actions, active, auto = arg
            obs, rew, done, info = np.zeros((len(envs), NO), np.float32), np.zeros(len(envs)), np.zeros(len(envs), bool), np.zeros((len(envs), NINFO))
            for i, e in enumerate(envs):
                if not active[i]:
                    continue
                obs[i], rew[i], done[i], info[i] = e.step(actions[i])
                if done[i] and auto:
                    obs[i] = e.reset_random()
            conn.send((obs, rew, done, info, np.array([e.t for e in envs])))
        elif cmd == "config":
            for e in envs:
                e.mix, e.terminate = arg
            conn.send(True)
        else:
            break


class VecEnv:
    """workers x ENVS_PER_WORKER TwinEnvs in forked processes (the compiled model and the reference are inherited);
    randomize: --randomize on the episodes they draw themselves."""

    def __init__(self, sim, ref, workers: int, seed: int, randomize: bool = False):
        ctx = mp.get_context("fork")
        self.n_local, self.conns, self.procs = ENVS_PER_WORKER, [], []
        for w in range(workers):
            a, b = ctx.Pipe()
            p = ctx.Process(target=_worker, args=(b, sim, ref, [seed * 1000 + w * 100 + i for i in range(ENVS_PER_WORKER)], list(self.conns) + [a],
                                                  randomize), daemon=True)
            p.start()
            b.close()  # the child's end lives in the child only, so its death reads as EOF here
            self.conns.append(a)
            self.procs.append(p)
        self.n, self.ref = workers * ENVS_PER_WORKER, ref  # ref: what each env's step t indexes

    def _recv(self):
        """Every worker's answer; a worker that raised or died (OOM kill) raises here instead of hanging the job."""
        got = []
        for c, p in zip(self.conns, self.procs):
            while not c.poll(5.0):
                if not p.is_alive():
                    raise RuntimeError(f"a sim worker died (exit code {p.exitcode}; out of memory?)")
            try:
                msg = c.recv()
            except EOFError:
                raise RuntimeError(f"a sim worker died (exit code {p.exitcode})") from None
            if isinstance(msg, tuple) and len(msg) == 2 and isinstance(msg[0], str) and msg[0] == "error":
                raise RuntimeError(f"a sim worker failed:\n{msg[1]}")
            got.append(msg)
        return got

    def config(self, mix, terminate):
        for c in self.conns:
            c.send(("config", (mix, terminate)))
        self._recv()

    def reset(self, specs=None):
        specs = specs or [None] * self.n
        for w, c in enumerate(self.conns):
            c.send(("reset", specs[w * self.n_local:(w + 1) * self.n_local]))
        got = self._recv()
        return np.concatenate([g[0] for g in got]), np.concatenate([g[1] for g in got])

    def step(self, actions, active=None, auto=True):
        active = np.ones(self.n, bool) if active is None else active
        for w, c in enumerate(self.conns):
            sl = slice(w * self.n_local, (w + 1) * self.n_local)
            c.send(("step", (actions[sl], active[sl], auto)))
        got = self._recv()
        return tuple(np.concatenate([g[i] for g in got]) for i in range(5))

    def close(self):
        for c in self.conns:
            try:
                c.send(("close", None))
            except (BrokenPipeError, OSError):
                pass
        for p in self.procs:
            p.join(timeout=5)
            if p.is_alive():
                p.terminate()


# ---- networks ----------------------------------------------------------------------------------------------
def _nets():
    import torch
    from torch import nn

    def mlp(n_in, n_out, hidden, zero_last=False, depth=2):
        layers = [nn.Linear(n_in, hidden), nn.ELU()]
        for _ in range(depth - 1):
            layers += [nn.Linear(hidden, hidden), nn.ELU()]
        layers.append(nn.Linear(hidden, n_out))
        if zero_last:
            nn.init.zeros_(layers[-1].weight)
            nn.init.zeros_(layers[-1].bias)
        return nn.Sequential(*layers)

    class BC(nn.Module):
        """Base observation -> the next CHUNK joint targets; normalisation inside (from the training split). targets
        "reference" (BC_TARGETS): the network gives each target less its anchor (the demo's answer for its step, read
        from the observation), its last layer zeroed so that it starts by replaying the demo; "absolute" (every BC before
        2026-11-28): the targets themselves. The kind is in the state dict (the anchor_w buffer: "reference" only), so a
        checkpoint of one kind does not load into the other."""

        def __init__(self, obs_mu, obs_sd, act_mu, act_sd, net=None, targets="absolute"):
            super().__init__()
            if targets not in ("reference", "absolute"):
                raise ValueError(f"BC targets {targets!r}: reference or absolute")
            net = net or NET
            self.net = mlp(NB, NJ * CHUNK, net["bc_hidden"], depth=net["bc_layers"], zero_last=targets == "reference")
            for k, v in dict(obs_mu=obs_mu, obs_sd=obs_sd, act_mu=act_mu, act_sd=act_sd).items():
                self.register_buffer(k, torch.as_tensor(np.asarray(v), dtype=torch.float32))
            if targets == "reference":
                self.register_buffer("anchor_w", torch.as_tensor(ANCHOR_W, dtype=torch.float32))

        def anchor(self, obs):  # what the targets are relative to, in radians (B, CHUNK, NJ): the demo's answers, or 0
            if not hasattr(self, "anchor_w"):
                return obs.new_zeros((len(obs), CHUNK, NJ))
            return obs[:, None, :NJ] + torch.einsum("cf,bfj->bcj", self.anchor_w, obs[:, REL_Q].reshape(-1, len(FUTURE), NJ))

        def forward(self, obs):  # normalised chunk (B, CHUNK, NJ), less the anchor
            return self.net((obs[:, :NB] - self.obs_mu) / self.obs_sd).view(-1, CHUNK, NJ)

        def act(self, obs):  # the first target, in radians
            return self.chunk(obs)[:, 0]

        def chunk(self, obs):  # all CHUNK targets, in radians (B, CHUNK, NJ)
            return self(obs) * self.act_sd + self.act_mu + self.anchor(obs)

    class ActorCritic(nn.Module):
        """The residual's Gaussian (mean zeroed at the start, so it begins as BC) and a value, on running-normalised obs."""

        def __init__(self):
            super().__init__()
            h, depth = NET["ac_hidden"], NET["ac_layers"]
            self.mu, self.v = mlp(NO, NJ, h, zero_last=True, depth=depth), mlp(NO, 1, h, depth=depth)
            self.log_std = nn.Parameter(torch.full((NJ,), math.log(INIT_STD)))
            self.register_buffer("o_mu", torch.zeros(NO))
            self.register_buffer("o_var", torch.ones(NO))
            self.register_buffer("o_n", torch.tensor(1e-4))

        def norm(self, obs):
            return ((obs - self.o_mu) / (self.o_var.sqrt() + 1e-6)).clamp(-5, 5)

        def update_norm(self, x):
            n, mu, var = x.shape[0], x.mean(0), x.var(0, unbiased=False)
            tot = self.o_n + n
            delta = mu - self.o_mu
            self.o_var.copy_((self.o_var * self.o_n + var * n + delta ** 2 * self.o_n * n / tot) / tot)
            self.o_mu.add_(delta * n / tot)
            self.o_n.copy_(tot)

        def forward(self, obs):
            o = self.norm(obs)
            return self.mu(o), self.log_std.exp().expand(obs.shape[0], -1), self.v(o).squeeze(-1)

    return torch, BC, ActorCritic


def grow_state(module, old: dict) -> None:
    """Load a narrower network's state into `module` (same depth and inputs, hidden layers at least as wide) so that it
    computes exactly what the narrower one did: each Linear keeps the old block; the old units ignore the new units below
    them (those columns zeroed), so the outputs are unchanged; the new units keep their fresh init and learn from there
    (--widen, 2026-11-24). Buffers and other parameters (normalisation, log_std) are copied as they are."""
    import torch
    from torch import nn

    new = module.state_dict()
    with torch.no_grad():
        for name, sub in module.named_children():
            if not isinstance(sub, nn.Sequential):
                continue
            lin = [i for i, m in enumerate(sub) if isinstance(m, nn.Linear)]
            for n_, i in enumerate(lin):
                ow, ob = old[f"{name}.{i}.weight"].to(sub[i].weight), old[f"{name}.{i}.bias"].to(sub[i].bias)
                o_out, o_in = ow.shape
                if o_out > sub[i].weight.shape[0] or o_in > sub[i].weight.shape[1] or (n_ == 0 and o_in != sub[i].weight.shape[1]):
                    raise ValueError(f"{name}.{i}: {tuple(ow.shape)} does not fit in {tuple(sub[i].weight.shape)}")
                if n_ == len(lin) - 1 and o_out != sub[i].weight.shape[0]:
                    raise ValueError(f"{name}.{i}: the output size differs")
                sub[i].weight[:o_out, o_in:] = 0.0  # the old units ignore the new ones below them
                sub[i].weight[:o_out, :o_in] = ow
                sub[i].bias[:o_out] = ob
        for k, v in old.items():  # buffers and plain parameters (normalisation, log_std, running obs stats)
            if k in new and not any(k.startswith(f"{c}.") for c, m in module.named_children() if isinstance(m, nn.Sequential)):
                if new[k].shape != v.shape:
                    raise ValueError(f"{k}: {tuple(v.shape)} vs {tuple(new[k].shape)}")
                module.state_dict()[k].copy_(v)


# ---- imitate ------------------------------------------------------------------------------------------------
def bc_data(sim, ref, rng, synthetic=()) -> dict:
    """(obs, chunk targets, weights) from demo states, train and val apart: train with NOISE_COPIES noisy copies.
    synthetic: (start, stop) steps of kept --synth windows in ref (after its real steps): their samples (noisy copies
    too) go to their own split "synthetic", weighted x ref.synth_weight; the real splits are drawn first, unchanged."""
    import mujoco

    d = mujoco.MjData(sim.m)
    sd = np.where(np.isin(np.arange(NJ), ARM), NOISE[0], NOISE[1])
    out = {}
    spans = {split: [(a, b) for a, b, v in ref.stretches if v == (split == "val")] for split in ("train", "val")}
    if len(synthetic):
        spans["synthetic"] = list(synthetic)
    for split, windows in spans.items():
        X, Y, W = [], [], []
        for a, b in windows:
            for k in range(a, b - max(CHUNK, *FUTURE) - 1):  # targets and look-ahead inside the stretch
                w = ref.w[k + 1:k + 1 + CHUNK]
                if split == "synthetic":
                    w = w * ref.synth_weight
                if w.sum() == 0:
                    continue
                for c in range(1 + (NOISE_COPIES if split != "val" else 0)):
                    q = ref.q[k] if c == 0 else np.clip(ref.q[k] + rng.normal(0, sd), sim.lo, sim.hi)
                    qd = ref.qd[k] if c == 0 else ref.qd[k] + rng.normal(0, 3 * sd)
                    d.qpos[sim.qadr] = q
                    mujoco.mj_kinematics(sim.m, d)
                    X.append(base_obs(q, qd, keypoints(sim, d), ref, k))
                    Y.append(ref.q[k + 1:k + 1 + CHUNK])
                    W.append(w)
        out[split] = (np.array(X, np.float32).reshape(-1, NB), np.array(Y, np.float32).reshape(-1, CHUNK, NJ),
                      np.array(W, np.float32).reshape(-1, CHUNK, NJ))
    return out


def train_bc(data, seconds: float, seed: int, device: str, status=None, epochs_max: int = 200, init=None):
    """Weighted L1 on normalised targets; AdamW; the epoch with the lowest held-out loss kept. -> (policy, curve).
    data["synthetic"] (--synth) is trained on with the real training split; normalisation and the held-out loss stay real."""
    torch, BC, _ = _nets()
    torch.manual_seed(seed)
    if not len(data["train"][0]):
        raise ValueError("no scored training steps for BC (every hand unseen, out of reach or held out?)")
    X, Y, W = data["train"]
    targets = BC_TARGETS if init is None else "reference" if "anchor_w" in init else "absolute"  # --init-from: the parent's kind
    policy = BC(X.mean(0), X.std(0) + 1e-3, np.zeros(NJ), np.ones(NJ), targets=targets)  # the action statistics below
    w_any = W.reshape(-1, NJ) > 0
    with torch.no_grad():  # what the network gives: each target less its anchor (0 for absolute targets)
        yf = (Y - policy.anchor(torch.as_tensor(X)).numpy()).reshape(-1, NJ)
    act_mu = np.array([yf[w_any[:, j], j].mean() if w_any[:, j].any() and targets == "absolute" else 0.0 for j in range(NJ)])  # reference: 0, its output is the anchor
    act_sd = np.array([max(yf[w_any[:, j], j].std(), 0.05) if w_any[:, j].any() else 1.0 for j in range(NJ)])
    policy.act_mu.copy_(torch.as_tensor(act_mu))
    policy.act_sd.copy_(torch.as_tensor(act_sd))
    policy = policy.to(device)
    if init is not None:  # --init-from: fine-tune the parent's BC (grown if --widen), its normalisation kept
        grow_state(policy, init)
    T = lambda a: torch.as_tensor(a, device=device)  # noqa: E731
    with torch.no_grad():
        sets = {k: (T(x), (T(y) - policy.anchor(T(x)) - policy.act_mu) / policy.act_sd, T(w)) for k, (x, y, w) in data.items() if len(x)}
    n_real = len(X)
    if "synthetic" in sets:  # --synth: in the training batches (after the real rows), weighted through their sample weights
        sets["train"] = tuple(torch.cat(p) for p in zip(sets["train"], sets.pop("synthetic")))
    opt = torch.optim.AdamW(policy.parameters(), lr=1e-3, weight_decay=1e-4)

    def loss_of(x, y, w):
        return (w * (policy(x) - y).abs()).sum() / w.sum().clamp(min=1e-6)

    curve, best, started, epoch = [], (math.inf, None), time.monotonic(), 0
    if targets == "reference" and "val" in sets:  # untrained, it replays the demo: an epoch is kept only if it beats that
        with torch.no_grad():
            best = (float(loss_of(*sets["val"])), {k: v.detach().clone() for k, v in policy.state_dict().items()})
    n = len(sets["train"][0])
    while epoch < epochs_max and time.monotonic() - started < seconds:
        policy.train()
        perm, total = torch.randperm(n, device=device), 0.0
        for s in range(0, n, NET["bc_batch"]):
            i = perm[s:s + NET["bc_batch"]]
            loss = loss_of(*(z[i] for z in sets["train"]))
            opt.zero_grad()
            loss.backward()
            opt.step()
            total += loss.item() * len(i)
        policy.eval()
        with torch.no_grad():  # no held-out samples: the real training rows' loss chooses (never the synthetic ones)
            val = float(loss_of(*sets["val"])) if "val" in sets else total / n if n == n_real else float(loss_of(*(z[:n_real] for z in sets["train"])))
        epoch += 1
        curve.append({"epoch": epoch, "train_loss": round(total / n, 5), "val_loss": round(val, 5), "s": round(time.monotonic() - started, 1)})
        if val < best[0]:
            best = (val, {k: v.detach().clone() for k, v in policy.state_dict().items()})
        if status and epoch % 5 == 0:
            status(f"BC epoch {epoch}: train loss {total / n:.4f}, held-out {val:.4f}")
    if best[1] is None:
        raise ValueError(f"BC never gave a finite held-out loss in {epoch} epoch(s)")
    policy.load_state_dict(best[1])
    return policy.eval(), curve


# ---- evaluate -----------------------------------------------------------------------------------------------
def run_episodes(vec, specs, act) -> list[np.ndarray]:
    """Each spec (start, length, plan) run to its end, closed loop; `act(obs, t, fresh)` -> actions (fresh: which envs
    just started an episode). -> per spec (steps, NINFO + 2 NJ): the step info, the step's joint change, the joints after it."""
    vec.config({"primitive": 0.0, "chain": 0.0}, False)
    out = []
    for r in range(0, len(specs), vec.n):
        batch = specs[r:r + vec.n]
        obs, t = vec.reset(batch + [(0, 1, [])] * (vec.n - len(batch)))
        steps = [s[1] for s in batch]
        rec, ended, fresh = [[] for _ in batch], np.zeros(vec.n, bool), np.ones(vec.n, bool)
        for k in range(max(steps)):
            active = np.array([i < len(batch) and k < steps[i] for i in range(vec.n)]) & ~ended
            if not active.any():
                break
            q0 = obs[:, :NJ].copy()
            obs, _, done, info, t = vec.step(act(obs, t, fresh), active, auto=False)
            fresh[:] = False
            for i in np.flatnonzero(active):
                rec[i].append(np.r_[info[i], obs[i, :NJ] - q0[i], obs[i, :NJ]])
            ended |= done & active  # an episode that went unstable is not scored on after it
        out += [np.array(x).reshape(-1, NINFO + 2 * NJ) for x in rec]
    return out


class Smoother:
    """Per env, what turns the policy's chunks into the target sent: ACT temporal ensembling (each future step's target
    a weighted mean of every chunk made so far that covers it; ref.ensemble_k None: the newest chunk's first), plus the
    residual, then (CONTROLLER_ORDER), given t, the finger backlash of the target's step (grasp_backlash: around
    grasps a finger target moves only by what its change exceeds it; None: off), the low-pass a = last + ref.alpha
    (a - last) (None: off) and the slew limit |a - last| <= ref.slew (None: off), all three given t on the deviation
    from the reference's answers (rq: ref.q, ref.filter_around "reference+slew"; "reference": the slew on the target;
    the target's step against the last target's, t) else on the target itself, and given t, the gap band of the
    target's step (gap_band;
    ref.band_on False or t None: none). `fresh` envs start over from their joints. The same object type drives training
    rollouts, the evaluation and the video. steps / banded / clipped: env-steps seen, those with a band on, and of them
    those where it changed a target (the controller's share, not the policy's)."""

    def __init__(self, ref):
        self.k, self.slew, self.lo, self.hi, self.s = ref.ensemble_k, ref.slew, ref.lo, ref.hi, None
        self.alpha, self.backlash = getattr(ref, "alpha", None), grasp_backlash(ref)  # backlash: (K, 2) or None
        fa = getattr(ref, "filter_around", None)
        if fa not in (None, *AROUND):  # never played as None: a run from newer code needs that code
            raise ValueError(f"filter_around {fa!r} is not one of None, {', '.join(AROUND)}")
        self.slew_around = fa == "reference+slew"  # the slew on the deviation's step too, else on the target's
        around = fa in AROUND and any(x is not None for x in (self.alpha, self.backlash, self.slew if self.slew_around else None))
        self.rq = np.asarray(ref.q) if around else None  # what the backlash, low-pass and slew act around (None: the target)
        self.band = gap_band(ref) if hasattr(ref, "scored") and hasattr(ref, "q") and getattr(ref, "band_on", True) else None
        self.last = getattr(ref, "last", None)
        self.steps = self.banded = self.clipped = 0

    def __call__(self, chunk, residual, q, fresh, t=None):
        n = len(chunk)
        if self.s is None or len(self.s) != n:
            self.s, self.w, self.prev = np.zeros((n, CHUNK, NJ)), np.zeros((n, CHUNK)), q.copy()
            fresh = np.ones(n, bool)
        fresh = np.asarray(fresh, bool)
        self.s[fresh], self.w[fresh], self.prev[fresh] = 0.0, 0.0, q[fresh]
        if self.k is None:
            base = chunk[:, 0]
        else:
            self.s += chunk
            self.w += 1.0
            base = self.s[:, 0] / self.w[:, :1]
            g = math.exp(self.k)  # one step older: every stored chunk gains exp(k) on the next newest
            self.s = np.concatenate([self.s[:, 1:], np.zeros((n, 1, NJ))], axis=1) * g
            self.w = np.concatenate([self.w[:, 1:], np.zeros((n, 1))], axis=1) * g
        tn = None
        if t is not None and self.last is not None:
            t = np.asarray(t, int)
            tn = np.minimum(t + 1, self.last[t])  # the step this target is for
        a = base + residual
        # the backlash and low-pass act on deviations from the reference (this target's step and the last's), or on targets
        r0, r1 = (self.rq[t], self.rq[tn]) if self.rq is not None and tn is not None else (0.0, 0.0)
        a, last = a - r1, self.prev - r0
        if self.backlash is not None and tn is not None:  # finger targets around grasps: only what a change exceeds it
            d = a[:, FINGERS] - last[:, FINGERS]
            w = np.repeat(self.backlash[tn], NS - 7, axis=1)  # FINGERS: the left hand's, then the right's
            a[:, FINGERS] = last[:, FINGERS] + np.sign(d) * np.maximum(np.abs(d) - w, 0.0)
        if self.alpha is not None:
            a = last + self.alpha * (a - last)
        if self.slew is not None and self.slew_around:  # the deviation's step (r0 = r1 = 0 without t: the target's)
            a = last + np.clip(a - last, -self.slew, self.slew)
        a = a + r1
        if self.slew is not None and not self.slew_around:  # the target's step
            a = self.prev + np.clip(a - self.prev, -self.slew, self.slew)
        self.steps += n
        if self.band is not None and tn is not None:
            on = self.band[2][tn].any(axis=1)
            b = np.clip(a, self.band[0][tn], self.band[1][tn])
            self.banded += int(on.sum())
            self.clipped += int((on & (np.abs(b - a) > 1e-9).any(axis=1)).sum())
            a = b
        self.prev = np.clip(a, self.lo, self.hi)  # what the env applies
        return a


class SmootherTorch:
    """Smoother's math on torch tensors on one device (float32): train_rl's rollouts on the GPU env, which never leave
    it. The numpy Smoother stays for the CPU env, the evaluation and the video."""

    def __init__(self, ref, device):
        import torch

        f = lambda x: None if x is None else torch.as_tensor(np.asarray(x), dtype=torch.float32, device=device)  # noqa: E731
        self.torch, self.k, self.slew, self.lo, self.hi, self.s = torch, ref.ensemble_k, f(ref.slew), f(ref.lo), f(ref.hi), None
        self.alpha, self.backlash = getattr(ref, "alpha", None), f(grasp_backlash(ref))
        fa = getattr(ref, "filter_around", None)
        if fa not in (None, *AROUND):  # (Smoother)
            raise ValueError(f"filter_around {fa!r} is not one of None, {', '.join(AROUND)}")
        self.slew_around = fa == "reference+slew"  # Smoother's
        around = fa in AROUND and any(x is not None for x in (self.alpha, self.backlash, self.slew if self.slew_around else None))
        self.rq = f(ref.q) if around else None
        self.fingers = torch.as_tensor(FINGERS, dtype=torch.long, device=device)
        band = gap_band(ref) if hasattr(ref, "scored") and hasattr(ref, "q") and getattr(ref, "band_on", True) else None
        self.band = None if band is None else (f(band[0]), f(band[1]), torch.as_tensor(band[2], device=device))
        self.last = None if band is None and self.backlash is None and self.rq is None else \
            torch.as_tensor(np.asarray(ref.last), dtype=torch.long, device=device)

    def __call__(self, chunk, residual, q, fresh, t=None):
        torch, n = self.torch, len(chunk)
        if self.s is None or len(self.s) != n:
            self.s, self.w, self.prev = chunk.new_zeros((n, CHUNK, NJ)), chunk.new_zeros((n, CHUNK)), q.clone()
            fresh = torch.ones(n, dtype=torch.bool, device=chunk.device)
        fresh = torch.as_tensor(fresh, dtype=torch.bool, device=chunk.device)
        self.s, self.w = torch.where(fresh[:, None, None], 0.0, self.s), torch.where(fresh[:, None], 0.0, self.w)
        self.prev = torch.where(fresh[:, None], q, self.prev)
        if self.k is None:
            base = chunk[:, 0]
        else:
            self.s, self.w = self.s + chunk, self.w + 1.0
            base = self.s[:, 0] / self.w[:, :1]
            g = math.exp(self.k)  # one step older: every stored chunk gains exp(k) on the next newest
            self.s = torch.cat([self.s[:, 1:], self.s.new_zeros((n, 1, NJ))], 1) * g
            self.w = torch.cat([self.w[:, 1:], self.w.new_zeros((n, 1))], 1) * g
        tn = None
        if t is not None and self.last is not None:
            t = torch.as_tensor(t, dtype=torch.long, device=chunk.device)
            tn = torch.minimum(t + 1, self.last[t])  # the step this target is for (Smoother)
        a = base + residual
        r0, r1 = (self.rq[t], self.rq[tn]) if self.rq is not None and tn is not None else (0.0, 0.0)  # (Smoother)
        a, last = a - r1, self.prev - r0
        if self.backlash is not None and tn is not None:  # finger targets around grasps (Smoother)
            f = self.fingers
            d = a[:, f] - last[:, f]
            w = self.backlash[tn].repeat_interleave(NS - 7, dim=1)
            a[:, f] = last[:, f] + torch.sign(d) * torch.clamp(d.abs() - w, min=0.0)
        if self.alpha is not None:
            a = last + self.alpha * (a - last)
        if self.slew is not None and self.slew_around:  # (Smoother)
            a = last + torch.clamp(a - last, -self.slew, self.slew)
        a = a + r1
        if self.slew is not None and not self.slew_around:
            a = self.prev + torch.clamp(a - self.prev, -self.slew, self.slew)
        if self.band is not None and tn is not None:
            a = torch.clamp(a, self.band[0][tn], self.band[1][tn])
        self.prev = torch.clamp(a, self.lo, self.hi)  # what the env applies
        return a


def controllers(ref, bc=None, ac=None, torch=None, device="cpu"):
    """act(obs, t, fresh) for replay (the twin's own next joint answers as targets), BC and RL (BC + the residual's
    mean), the last two through a Smoother each (state per env; fresh: the envs that just started an episode)."""
    out = {"replay": lambda obs, t, fresh=None: ref.q[np.minimum(t + 1, ref.last[t])]}
    if bc is not None:
        smooth = Smoother(ref)

        def bc_act(obs, t, fresh):
            with torch.no_grad():
                chunk = bc.chunk(torch.as_tensor(obs, device=device)).cpu().numpy()
            return smooth(chunk, 0.0, obs[:, :NJ], fresh, t)
        bc_act.smoother = smooth
        out["bc"] = bc_act
    if ac is not None:
        res = torch.as_tensor(np.array([RES[part(n)] for n in NAMES]), dtype=torch.float32, device=device)
        smooth_rl = Smoother(ref)

        def rl_act(obs, t, fresh):
            with torch.no_grad():
                o = torch.as_tensor(obs, device=device)
                chunk, residual = bc.chunk(o).cpu().numpy(), (res * ac(o)[0]).cpu().numpy()
            return smooth_rl(chunk, residual, obs[:, :NJ], fresh, t)
        rl_act.smoother = smooth_rl
        out["rl"] = rl_act
    return out


def evaluate(vec, ref, act) -> dict:
    """Tracking over every stretch (no objects), train and held-out apart, and each pick-and-place instance. A GPU env
    evaluates on its own small batch (vec.eval_vec): stepping all its training worlds for a few dozen episodes is waste."""
    vec = getattr(vec, "eval_vec", None) or vec
    sm = getattr(act, "smoother", None)
    band0 = (sm.steps, sm.banded, sm.clipped) if sm is not None else None
    pieces = []
    for a, b, v in ref.stretches:
        for s in range(a, b - 1, 375):
            pieces.append(((s, min(375, b - 1 - s), []), v))
    track = run_episodes(vec, [p[0] for p in pieces], act)
    out = {split: tracking_metrics([x for x, (_, v) in zip(track, pieces) if v == (split == "val")], ref.scale) for split in ("train", "val")}
    if band0 is not None:  # the gap band is part of this controller: how often it changed a target (tracking episodes)
        s, n, c = sm.steps - band0[0], sm.banded - band0[1], sm.clipped - band0[2]
        out["gap_band"] = {"env_steps": int(s), "banded_env_steps": int(n), "clipped_share_of_banded": round(c / n, 4) if n else None,
                           "clipped_share_of_all": round(c / s, 4) if s else None,
                           "what": "tracking episodes: env-steps, those with the gap band on (a side unscored or within "
                                   "GAP_BAND_MAX_RAD of its ramp) and the share where it changed the target the policy "
                                   "asked for: the controller's doing, not the policy's"}
    runs = []
    if ref.instances:
        specs = [(i["appear"], i["end"] - i["appear"], [i["id"]]) for i in ref.instances]
        runs = run_episodes(vec, specs, act)
        out["task"] = {split: task_metrics([(i, x) for i, x in zip(ref.instances, runs) if i["val"] == (split == "val")], ref.scale)
                       for split in ("train", "val")}
        out["task"]["per_instance"] = [dict(task_outcome(i, x, ref.scale), name=i["name"], val=i["val"]) for i, x in zip(ref.instances, runs)]
    if len(getattr(ref, "paths", ())) > 1:  # several joined runs: the same numbers per run
        run_of = lambda k: int(np.searchsorted(ref.run_start, k, side="right")) - 1  # noqa: E731
        out["per_run"] = [
            {"twin": str(p), **{split: tracking_metrics([x for x, ((s, _, _), v) in zip(track, pieces) if run_of(s) == n and v == (split == "val")],
                                                       ref.scale) for split in ("train", "val")},
             **({"task": {split: task_metrics([(i, x) for i, x in zip(ref.instances, runs) if i["run"] == n and i["val"] == (split == "val")],
                                              ref.scale) for split in ("train", "val")}} if ref.instances else {})}
            for n, p in enumerate(ref.paths)]
    return out


def claw_share(x) -> float | None:
    """Share of scored hand-steps whose fingers form a claw (local/twin_clean.claw, the council's eval.py rule): rows
    (steps, NINFO + 2 NJ), the joints after each step last."""
    from twin_clean import claw

    if x.shape[1] < NINFO + 2 * NJ:
        return None
    hits = [claw(x[x[:, 5 * j + 4] > 0][:, NINFO + NJ + NS * j + 7:NINFO + NJ + NS * j + NS]) for j in range(2)]
    n = sum(len(h) for h in hits)
    return round(float(sum(h.sum() for h in hits)) / n, 4) if n else None


def tracking_metrics(runs, scale) -> dict:
    if not runs or not sum(len(r) for r in runs):
        return {"steps": 0}
    info = np.concatenate(runs)
    rows = np.concatenate([info[info[:, 5 * j + 4] > 0][:, 5 * j:5 * j + 4] for j in range(2)])
    stat = lambda v, k=1.0: {"mean": round(float(v.mean()) * k, 4), "p50": round(float(np.median(v)) * k, 4),  # noqa: E731
                             "p90": round(float(np.percentile(v, 90)) * k, 4)} if len(v) else None
    ok, flag, unflagged = [], [], []
    for j in range(2):
        s_ = info[:, 5 * j + 4] > 0
        e = info[s_][:, 23 + 2 * j:25 + 2 * j]
        has = ~np.isnan(e).any(axis=1)
        ok.append(np.max(e[has], axis=1) <= PALM_OK_DEG)
        flag.append(info[s_][has, 27 + j] > 0)
        unflagged.append(info[s_][info[s_][:, 27 + j] == 0][:, 5 * j:5 * j + 4])
    ok, flag, unflagged = np.concatenate(ok), np.concatenate(flag), np.concatenate(unflagged)
    palm = {"all": round(float(ok.mean()), 4) if len(ok) else None, "flagged": round(float(ok[flag].mean()), 4) if flag.any() else None,
            "steps": int(len(ok)), "flagged_steps": int(flag.sum()),
            # tracking against the IK labels where they point the palm right (on flagged rows following them is not the goal)
            "unflagged_palm_error_m": round(float(unflagged[:, 2].mean()) * scale, 4) if len(unflagged) else None,
            "unflagged_fingertip_error_m": round(float(unflagged[:, 3].mean()) * scale, 4) if len(unflagged) else None}
    return {"steps": len(info), "scored_hand_steps": len(rows), "jitter": jitter(runs), "palm_axes_ok_share": palm,
            "finger_claw_share": claw_share(info),
            "video_reprojection_px": video_stats(info[info[:, 22] == 0][:, 29:31]),
            "arm_joint_error_rad": stat(rows[:, 0]),
            "finger_joint_error_rad": stat(rows[:, 1]), "palm_error_m": stat(rows[:, 2], scale),
            "fingertip_error_m": stat(rows[:, 3], scale), "self_collision_share": round(float((info[:, 10] > 0).mean()), 4),
            "mean_reward": round(float(info[:, 19].mean()), 4), "episodes": len(runs),
            "episodes_sim_unstable": int(sum(bool(r[:, 22].any()) for r in runs if len(r)))}


def task_outcome(inst, x, scale=1.0) -> dict:
    hold = x[(x[:, 11] == 2)]
    final = x[-1] if len(x) else np.zeros(NINFO)
    inner = hold[5:-5] if len(hold) > 12 else hold
    return {"grasped": bool(hold[:, 12].any()) if len(hold) else False,
            "held_share": round(float(inner[:, 12].mean()), 3) if len(inner) else 0.0,
            "placed": bool(final[11] == 3 and final[13] and final[14] and final[15]), "upright": bool(final[16]),
            "dropped": bool(x[:, 17].any()), "max_lift_m": round(float(x[:, 18].max()) * scale, 4) if len(x) else 0.0,
            "sim_unstable": bool(x[:, 22].any()) if len(x) else False}


def task_metrics(pairs, scale) -> dict:
    if not pairs:
        return {"instances": 0}
    outs = [task_outcome(i, x, scale) for i, x in pairs]
    n = len(outs)
    rate = lambda key: {"count": sum(o[key] for o in outs), "of": n, "wilson95": wilson(sum(o[key] for o in outs), n)}  # noqa: E731
    for o in outs:
        o["success"] = succeeded(o)
    return {"instances": n, "grasped": rate("grasped"), "placed": rate("placed"), "dropped": rate("dropped"),
            "success": rate("success"), "held_share_mean": round(float(np.mean([o["held_share"] for o in outs])), 3),
            "max_lift_m_mean": round(float(np.mean([o["max_lift_m"] for o in outs])), 4)}


def succeeded(o) -> bool:
    """A pick-and-place task_outcome that counts as success: grasped, placed upright, not dropped."""
    return bool(o["grasped"] and o["placed"] and o["upright"] and not o["dropped"])


def wilson(k, n, z=1.96):
    if not n:
        return None
    p, den = k / n, 1 + z * z / n
    c, h = (p + z * z / (2 * n)) / den, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [round(max(c - h, 0.0), 3), round(min(c + h, 1.0), 3)]


def gate(metrics, key, policy, backend=None, device=None) -> dict:
    """metrics.json "gate": the held-out REAL numbers a loop compares across rounds, one fixed shape (GATE_SCHEMA)."""
    import hashlib

    def one(m):
        if not m:
            return None
        val = m.get("val") or {}
        task = ((m.get("task") or {}).get("val") or {}).get("success")
        k, n = (task["count"], task["of"]) if task else (0, 0)
        return {"fingertip_error_m": {q: (val.get("fingertip_error_m") or {}).get(q) for q in ("p50", "p90")},
                "palm_error_m": {q: (val.get("palm_error_m") or {}).get(q) for q in ("p50", "p90")},
                "task_success": {"k": k, "n": n, "rate": round(k / n, 4) if n else None, "wilson95": wilson(k, n)},
                "jitter": val.get("jitter"), "scored_hand_steps": val.get("scored_hand_steps", 0)}
    paths_out = {k: v for k, v in key.items() if k not in KEY_PATHS}  # their contents: the *_sha entries
    return {"schema": GATE_SCHEMA, "split_key_sha": hashlib.sha256(json.dumps(paths_out, sort_keys=True, default=_jsonable).encode()).hexdigest()[:16],
            "policy": policy, "backend": backend, "device": device, "replay": one(metrics.get("replay")), "bc": one(metrics.get("bc")), "rl": one(metrics.get("rl")),
            "what": "held-out real stretches (val) and held-out real instances only, never synthetic data; closed-loop MuJoCo, "
                    "nominal (no --randomize); distances in worker metres per scored hand-step (fingertip: the mean of the five "
                    "tips), jitter as metrics.<controller>.val.jitter; compare rounds only with the same split_key_sha, backend "
                    "(mujoco: the CPU sim; mujoco_warp: the batched one, whatever device it ran on) and device"}


# ---- synthetic demos (--synth) --------------------------------------------------------------------------------
def ik_arm(sim, d, q, targets, side) -> tuple[np.ndarray, float]:
    """One side's 7 arm joints by damped least squares on the sim's own kinematics, so its wrist, palm point and index
    and little bases (keypoints 0-3, which the arm alone places) reach targets (4, 3), from q (NJ; the fingers and the
    other side kept); d: scratch MjData. -> (q, the largest miss in robot metres)."""
    import mujoco

    m, cols, q = sim.m, np.arange(NS * side, NS * side + 7), q.copy()
    bodies, jac = sim.kp_body[NK * side:NK * side + 4], np.zeros((3, sim.m.nv))
    for it in range(IK_ITERS + 1):
        d.qpos[sim.qadr] = q
        mujoco.mj_kinematics(m, d)
        err = targets - d.xpos[bodies]
        miss = float(np.linalg.norm(err, axis=1).max())
        if miss < 1e-4 or it == IK_ITERS:
            return q, miss
        mujoco.mj_comPos(m, d)
        rows = []
        for b in bodies:
            mujoco.mj_jacBody(m, d, jac, None, int(b))
            rows.append(jac[:, sim.dadr[cols]].copy())
        J = np.vstack(rows)
        dq = np.linalg.solve(J.T @ J + IK_DAMP ** 2 * np.eye(7), J.T @ err.ravel())
        q[cols] = np.clip(q[cols] + np.clip(dq, -0.2, 0.2), sim.lo[cols], sim.hi[cols])
    return q, miss


def synth_window(sim, ref, inst, rng, d) -> dict:
    """One --synth variant of a real instance over its window (appear .. end): the object's start moved (x, y) and
    turned about the vertical, the target likewise; the active hand's arm keypoints moved object-centrically (eased in
    from the real start onto the moved object by just before the grasp, carried from the moved object's frame to the
    moved target's between grasp and release, then eased back onto the real demo by the window's end); its arm joints
    by ik_arm (warm-started on the last step's answer plus the demo's own step), fingers and the other side as
    demonstrated; the worker's palm axes turned with the hand."""
    s, e, j, kg, kr = inst["appear"], inst["end"], inst["side"], inst["kg"], inst["kr"]
    dp, dq = (np.r_[rng.uniform(-1, 1, 2) * SYNTH[f"{w}_xy_m"], 0.0] for w in ("object", "target"))
    tp, tq = (math.radians(rng.uniform(-1, 1) * SYNTH[f"{w}_yaw_deg"]) for w in ("object", "target"))
    k = np.arange(s, e + 1)
    ease = lambda x: np.clip(x, 0.0, 1.0) ** 2 * (3 - 2 * np.clip(x, 0.0, 1.0))  # noqa: E731  smoothstep
    w = np.where(k <= kg, ease((k - s) / max(kg - PRE_STEPS - APPROACH_STEPS - LINE_IN - s, min(kg - s, STANDOFF_IN))), np.where(k < kr, 1.0, 1 - ease((k - kr - 3) / max(e - kr - 3, 1))))
    to = np.where(k <= kg, 0.0, np.where(k < kr, ease((k - kg) / max(kr - kg, 1)), 1.0))  # the object's frame -> the target's
    theta = w * ((1 - to) * tp + to * tq)
    pivot = (1 - to)[:, None] * inst["pick"] + to[:, None] * inst["place"]
    shift = w[:, None] * ((1 - to)[:, None] * dp + to[:, None] * dq)
    rot = np.array([_yaw(x) for x in theta])
    targets = np.einsum("kij,knj->kni", rot, ref.kp[s:e + 1, NK * j:NK * j + 4] - pivot[:, None]) + (pivot + shift)[:, None]
    cols = np.arange(NS * j, NS * j + 7)
    q, miss = ref.q[s:e + 1].copy(), np.zeros(len(k))
    for n in range(len(k)):
        if n:
            q[n, cols] = np.clip(q[n - 1, cols] + ref.q[s + n, cols] - ref.q[s + n - 1, cols], sim.lo[cols], sim.hi[cols])
        q[n], miss[n] = ik_arm(sim, d, q[n], targets[n], j)
    waxes = ref.waxes[s:e + 1].copy()
    waxes[:, j] = np.einsum("kij,kaj->kai", rot, waxes[:, j])
    rz = lambda a, u: _yaw(a) @ np.asarray(u, float)  # noqa: E731
    return {"inst": dict(inst, synthetic=True, source=inst["id"], val=False, pick=inst["pick"] + dp, place=inst["place"] + dq,
                         u_pick=rz(tp, inst["u_pick"]), u_place=rz(tq, inst["u_place"]),
                         moved={"object_m": dp[:2].round(4).tolist(), "object_deg": round(math.degrees(tp), 2),
                                "target_m": dq[:2].round(4).tolist(), "target_deg": round(math.degrees(tq), 2)}),
            "s": s, "e": e, "q": q, "waxes": waxes, "miss": float(miss.max())}


def finish_window(sim, ref, win) -> dict:
    """A variant's per-step arrays (STEP_KEYS): copied from its real window, then its own joints, keypoints, velocities
    and palm axes; masked as prepare masks the real reference (an arm or hand inside the body, kinematic or in a
    closed-loop replay: no BC weight, not scored, RL tracking x MASK_TRACK_W); no twin answer, label or video landmark
    (those saw the real hand)."""
    s, e, q = win["s"], win["e"], win["q"]
    arr = {k: np.array(getattr(ref, k)[s:e + 1], copy=True) for k in STEP_KEYS + (("lens_k", "lens_d") if hasattr(ref, "lens_k") else ())}
    kp = fk(sim, q)
    arr.update(q=q, kp=kp, raw_kp=kp, waxes=win["waxes"], qd=np.clip(np.vstack([ref.qd[s:s + 1], np.diff(q, axis=0) / DT]), -10, 10))
    arr["q_raw"][:], arr["label_err"][:], arr["own_px"][:], arr["uvc"][:], arr["uvc_rw"][:] = np.nan, np.nan, np.nan, 0.0, 0.0
    arr["pen"] = penetration(sim, q)
    masked = (arr["pen"] > PEN_M) | replay_contacts(sim, q)
    for j in range(2):
        arr["w"][masked[:, j], NS * j:NS * j + NS] = 0.0
    arr["track_w"] = np.where(masked | (arr["track_w"] < 1), MASK_TRACK_W, 1.0)
    arr["scored"] = arr["w"][:, [0, NS]] > 0
    arr["val"][:] = False
    return dict(win, arrays=arr)


def with_windows(ref, wins, weight):
    """The reference with synthetic windows appended after its real steps (each its own run for every look forward:
    ref.last), their instances after the real ones (ids renumbered, the source's object slot); the real steps,
    stretches and instances untouched, so a real episode runs on it exactly as on ref. No windows: ref itself."""
    if not wins:
        return ref
    out = SimpleNamespace(**vars(ref))
    for k in wins[0]["arrays"]:
        setattr(out, k, np.concatenate([getattr(ref, k)] + [w["arrays"][k] for w in wins]))
    sizes = [w["e"] - w["s"] + 1 for w in wins]
    starts = ref.K + np.cumsum([0] + sizes[:-1])
    out.K = int(ref.K + sum(sizes))
    out.last = np.concatenate([ref.last] + [np.full(n, st + n - 1) for st, n in zip(starts, sizes)])
    out.instances = list(ref.instances) + [
        dict(w["inst"], id=len(ref.instances) + n, **{k: int(w["inst"][k] - w["s"] + st) for k in ("a", "b", "kg", "kr", "appear", "end", "show")
                                                       if k in w["inst"]})
        for n, (w, st) in enumerate(zip(wins, starts))]
    out.synth_windows, out.synth_weight = [(int(st), int(st + n)) for st, n in zip(starts, sizes)], float(weight)
    return out


def focus_instances(ref, focus) -> tuple[set, dict | None]:
    """--synth-focus: the instance ids it names, from ids (ints or {"instance": id}; metrics.json instances[].id) and
    {"run": r (default 0), "steps": [first, last]} ranges of that run's own grid steps (inclusive), which name every
    instance of that run whose segment overlaps them. -> (ids, a note for metrics.json)."""
    if not focus:
        return set(), None
    starts = [int(x) for x in getattr(ref, "run_start", [0])]
    ids, unmatched = set(), []
    for x in focus:
        if isinstance(x, dict) and "steps" in x:
            r = int(x.get("run", 0))
            lo, hi = (int(v) + starts[r] for v in x["steps"]) if 0 <= r < len(starts) else (1, 0)
            hit = {i["id"] for i in ref.instances if i.get("run", 0) == r and i["a"] <= hi and i["b"] >= lo}
        else:
            i = int(x["instance"] if isinstance(x, dict) else x)
            hit = {i} if 0 <= i < len(ref.instances) else set()
        ids |= hit
        if not hit:
            unmatched.append(x)
    return ids, {"asked": focus, "instances": sorted(ids), "held_out_ignored": sorted(i for i in ids if ref.instances[i]["val"]),
                 "unmatched": unmatched, "variants_x": SYNTH_FOCUS_X}


def synthetic_block(n=0, weight=None, **extra) -> dict:
    """metrics.json "synthetic", one shape whether or not --synth ran."""
    return {"simulation": True, "what": "every number in metrics.json is simulation; the counts below are --synth's "
                                        "MimicGen-style demos, made from the real training-split instances only",
            "per_instance_asked": n, "weight": weight, "asked": 0, "generated": 0, "kept": 0, "success_rate": None,
            "success_wilson95": None, "per_instance": [], "bc_samples": 0, "used_for": [], "excluded": [], "focus": None, **extra}


def read_focus(value):
    """--synth-focus: a JSON list, given inline or as a file holding one."""
    if not value:
        return None
    try:
        text = Path(value).read_text() if Path(value).is_file() else value
    except OSError:  # a long inline list is no file name
        text = value
    focus = json.loads(text)
    if not isinstance(focus, list):
        raise ValueError('--synth-focus: a JSON list of instance ids or {"run": r, "steps": [first, last]} ranges')
    return focus


SYNTH_CACHE_VERSION = 9  # 9: objects placed at rest (OBJECT_REST); 8: v4 review fixes (held-pose ease-out, floor lowering only once lifted); 7: v4 round 2 (held retreat, floor at the object's bottom); 6: v4 synthesised grip (synth_grasp); 5: v4 grasp (hold fit, approach from above, lift, lower); 4: synth ease before the object shows; 3: grasp shaping round 2 (the object shows at "show"); 2: wider SYNTH ranges (2026-11-24); bump when synth_window / finish_window / the replay check change what a variant is
_SYNTH = None  # (sim, ref) for make_synthetic's forked workers


def _synth_job(job) -> dict:
    """One --synth variant (instance id, variant index, seed) in a forked worker: synth_window on its own generator,
    finish_window when the IK reached; else just the miss."""
    import mujoco

    sim, ref = _SYNTH
    i, v, seed = job
    win = synth_window(sim, ref, ref.instances[i], np.random.default_rng([seed, i, v]), mujoco.MjData(sim.m))
    return finish_window(sim, ref, win) if win["miss"] <= SYNTH_IK_M else {"miss": win["miss"]}


def files_sha(path) -> str | None:
    """A file's bytes, or every file under a folder (sorted by path), hashed; None when absent."""
    import hashlib

    path = Path(path) if path else None
    if not path or not path.exists():
        return None
    h = hashlib.sha256()
    for f in sorted(x for x in path.rglob("*") if x.is_file()) if path.is_dir() else [path]:
        h.update(str(f.relative_to(path) if path.is_dir() else f.name).encode())
        h.update(f.read_bytes())
    return h.hexdigest()[:16]


def synth_key(sim, ref, i, seed) -> str:
    """What instance i's cached variants are, exactly: its window's reference arrays (and whether the joined reference
    carries per-step lens rows), the instance as it is (id, slot, run, absolute steps: a cached window is used as
    stored), its object (the slot and its asset folder's files), the robot MJCF's bytes, the stand-in sizes, the ranges,
    IK, gains, the masking and task-success thresholds, MuJoCo, the --synth-seed and SYNTH_CACHE_VERSION."""
    import hashlib

    import mujoco

    inst, h = ref.instances[i], hashlib.sha256()
    s, e = inst["appear"], inst["end"]
    for k in STEP_KEYS:
        h.update(np.ascontiguousarray(getattr(ref, k)[s:e + 1]).tobytes())
    slot = sim.slots[inst["slot"]]
    h.update(json.dumps({"inst": {k: inst[k] for k in ("id", "slot", "run", "side", "kind", "pick", "place", "u_pick", "u_place",
                                                       "aperture", "a", "b", "kg", "kr", "appear", "end", "show") if k in inst},
                         "lens_rows": hasattr(ref, "lens_k"),
                         "slot": {k: slot.get(k) for k in ("name", "label", "standin", "size_m", "mjcf")},
                         "rest": np.round(slot["rest"], 6).tolist(),  # OBJECT_REST: how the object is placed
                         "object_files": files_sha(Path(slot["mjcf"]).parent) if slot.get("mjcf") else None,
                         "robot_mjcf": files_sha(rs.ROBOTS_DIR / MJCF), "cup": CUP, "pan": PAN,
                         "synth": SYNTH, "ik": [SYNTH_IK_M, IK_ITERS, IK_DAMP], "gains": GAINS, "dt": [PHYS_DT, FPS],
                         "finger": [FINGER_ARMATURE, FINGER_DAMPING], "mask": [PEN_M, MASK_TRACK_W],
                         "success": [DROP_M, REST_MPS, UPRIGHT_COS, MOVED_M, RACK_LEAD, LEAD, TAIL, OBJECT_BIT,
                                     PICK_CLEAR_M, RACK_FLOOR_HALF_M, RACK_LOWER_MAX_M, COUNTER_HALF_M],
                         "mujoco": mujoco.__version__, "seed": seed, "v": SYNTH_CACHE_VERSION}, sort_keys=True, default=_jsonable).encode())
    return h.hexdigest()[:24]


def make_synthetic(sim, ref, n, weight, focus, seed, workers, say=None, cache=None) -> SimpleNamespace:
    """--synth: per real training-split instance whose window and look-ahead stay clear of held-out steps (TwinEnv's
    primitives), n variants (synth_window; SYNTH_FOCUS_X x n for --synth-focus ones; variant v of instance i drawn from
    its own generator [seed, i, v], so a count raised later keeps the first ones), those within SYNTH_IK_M of their
    moved keypoints finished (finish_window) in up to `workers` forked processes, and replayed closed loop with the
    replay controller on the CPU sim (as are the sources, for comparison), kept where task_outcome succeeds. cache: a
    folder where each variant's outcome (and each source's) is kept under synth_key, so a later round reuses them.
    -> (ref: the reference with the kept windows appended, or ref itself; windows: their (start, stop) steps; block:
    metrics.json "synthetic")."""
    import pickle

    global _SYNTH
    t0 = time.monotonic()
    prims = TwinEnv(sim, ref, 0).primitives
    eligible = [i for i in prims if ref.instances[i]["end"] - ref.instances[i]["kr"] >= 8]  # room to ease back onto the demo
    focus_ids, focus_note = focus_instances(ref, focus)
    keys = {i: synth_key(sim, ref, i, seed) for i in eligible}
    asked = {i: n * (SYNTH_FOCUS_X if i in focus_ids else 1) for i in eligible}
    folder = lambda i: Path(cache) / keys[i]  # noqa: E731
    # ponytail: the cache is our own pickles in the run's folder tree, trusted like the checkpoints beside it
    res, source = {}, {}
    for i in eligible:
        for v in range(asked[i]):
            f = folder(i) / f"{v}.pkl" if cache else None
            if f is not None and f.is_file():
                res[(i, v)] = pickle.loads(f.read_bytes())
        f = folder(i) / "source.json" if cache else None
        if f is not None and f.is_file():
            source[i] = json.loads(f.read_text())["success"]
    jobs = [(i, v) for i in eligible for v in range(asked[i]) if (i, v) not in res]
    reused = len(res)
    _SYNTH = (sim, ref)
    procs = max(1, min(workers, len(jobs)))
    if procs > 1:
        from concurrent.futures import ProcessPoolExecutor  # a killed worker raises BrokenProcessPool, never hangs

        with ProcessPoolExecutor(procs, mp_context=mp.get_context("fork")) as pool:
            made = list(pool.map(_synth_job, [(i, v, seed) for i, v in jobs]))
    else:
        made = [_synth_job((i, v, seed)) for i, v in jobs]
    _SYNTH = None
    if say and jobs:
        say(f"Synthetic demos: {sum('arrays' in w for w in made)} of {len(jobs)} new variants within IK reach ({reused} reused)")
    cands = [((i, v), w) for (i, v), w in zip(jobs, made) if "arrays" in w]
    todo_src = [i for i in eligible if i not in source]
    ref_c = with_windows(ref, [w for _, w in cands], weight)
    specs = [(x["appear"], x["end"] - x["appear"], [x["id"]]) for x in ref_c.instances[len(ref.instances):]]
    specs += [(ref.instances[i]["appear"], ref.instances[i]["end"] - ref.instances[i]["appear"], [i]) for i in todo_src]
    runs = []
    if specs:
        vec = VecEnv(sim, ref_c, max(1, min(workers, -(-len(specs) // ENVS_PER_WORKER))), 0)
        try:
            runs = run_episodes(vec, specs, controllers(ref_c)["replay"])
        finally:
            vec.close()
    ok = {iv: succeeded(task_outcome(x_i, x)) for (iv, _), x_i, x in zip(cands, ref_c.instances[len(ref.instances):], runs)}
    source.update({i: succeeded(task_outcome(ref.instances[i], x)) for i, x in zip(todo_src, runs[len(cands):])})
    wins = dict(cands)
    for (i, v), w in zip(jobs, made):
        res[(i, v)] = {"miss": w["miss"], "generated": "arrays" in w, "kept": ok.get((i, v), False),
                       "window": wins[(i, v)] if ok.get((i, v)) else None}
        if cache:
            folder(i).mkdir(parents=True, exist_ok=True)
            tmp = folder(i) / f".{v}.pkl.tmp"
            tmp.write_bytes(pickle.dumps(res[(i, v)]))
            os.replace(tmp, folder(i) / f"{v}.pkl")
    if cache:
        for i in todo_src:
            folder(i).mkdir(parents=True, exist_ok=True)
            (folder(i) / "source.json").write_text(json.dumps({"success": source[i]}), newline="\n")
    per = {}
    for i in eligible:
        rows = [res[(i, v)] for v in range(asked[i])]
        miss = [r["miss"] * ref.scale for r in rows]
        per[i] = {"id": i, "name": ref.instances[i]["name"], "run": ref.instances[i].get("run", 0), "focus": i in focus_ids,
                  "asked": asked[i], "generated": sum(r["generated"] for r in rows), "kept": sum(r["kept"] for r in rows),
                  "ik_miss_m": {"p50": round(float(np.median(miss)), 4), "max": round(float(np.max(miss)), 4)} if miss else None,
                  "source_replay_success": source.get(i)}
    kept = [res[(i, v)]["window"] for i in eligible for v in range(asked[i]) if res[(i, v)]["kept"]]
    out = with_windows(ref, kept, weight)
    gen, total = sum(r["generated"] for r in per.values()), sum(asked.values())
    seconds = time.monotonic() - t0
    block = synthetic_block(
        n, weight, asked=total, generated=gen, kept=len(kept),
        success_rate=round(len(kept) / gen, 4) if gen else None, success_wilson95=wilson(len(kept), gen),
        per_instance=list(per.values()),
        excluded=[{"id": i["id"], "name": i["name"], "reason": "held out" if i["val"] else "its window or look-ahead touches held-out steps"
                   if i["id"] not in prims else "its window ends under 8 steps after the release (its run's end)"}
                  for i in ref.instances if i["id"] not in per],
        focus=focus_note, ranges=dict(SYNTH, units="robot metres and degrees, uniform"),
        ik={"keypoints": "wrist, palm point, index and little bases of the active hand", "max_miss_m": SYNTH_IK_M,
            "iterations": IK_ITERS, "damping": IK_DAMP, "units": "max_miss_m robot metres; per_instance ik_miss_m worker metres"},
        kept_steps=int(sum(w["e"] - w["s"] + 1 for w in kept)), seconds=round(seconds, 1),
        seconds_per_variant=round(seconds / total, 3) if total else None, seed=seed,
        cache={"dir": str(cache) if cache else None, "variants_reused": reused, "variants_made": len(jobs)},
        rl_reset_share_of_primitives=round(weight * len(kept) / (weight * len(kept) + len(prims)), 4) if kept else 0.0,
        method="MimicGen-style: object-centric moves of the real demo's active hand (approach and grasp in the moved object's "
               "frame, carry to the moved target, release in its frame, eased onto the real demo at both ends), arm joints by "
               "the sim's IK, replayed closed loop with the replay controller; kept only where task_outcome succeeds "
               "(grasped, placed upright, not dropped). Synthetic: BC windows weighted by weight and RL reset episodes only; "
               "never in the held-out split or any metric of the real data")
    return SimpleNamespace(ref=out, windows=getattr(out, "synth_windows", []), block=block)


# ---- reinforce ----------------------------------------------------------------------------------------------
def residual_use(mu_abs, res) -> dict:
    """An iteration's mean |residual| (rad) per joint group from the policy's mean action, the exploration noise left
    out and before the smoothing (mu_abs: per rollout step the worlds' mean |mu|; res: the scales): whether the policy
    itself acts, and where. The applied targets' gap to the reference is the env's telemetry (by_phase)."""
    import torch

    m = (torch.stack(mu_abs).mean(0) * res).cpu().numpy()
    out = {}
    for name, v in zip(NAMES, m):
        out.setdefault(part(name), []).append(float(v))
    return {k: round(float(np.mean(v)), 4) for k, v in out.items()}


def code_tag() -> dict:
    """This code's own files by content (sha256, 12 hex): what exactly trained a run."""
    import hashlib

    here = Path(__file__).resolve().parent
    return {"dir": str(here), "files": {n: hashlib.sha256((here / n).read_bytes()).hexdigest()[:12]
                                        for n in ("twin_train.py", "twin_gpu.py", "twin_play.py", "robot_sim.py") if (here / n).is_file()}}


def ledger(out: Path, record: dict) -> None:
    """One JSON line per run event in the runs' ledger (AUGUR_LEDGER, else ledger.jsonl beside the run's folder; for a
    <name>/run layout one up): what ran, on which code, with which tags, how it ended. Never fails the run."""
    try:
        path = Path(os.environ.get("AUGUR_LEDGER") or ((out.parent.parent if out.name == "run" else out.parent) / "ledger.jsonl"))
        line = json.dumps(dict(record, run=str(out), pid=os.getpid(), at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())), default=_jsonable)
        fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)  # one write: lines of two runs never interleave
        try:
            os.write(fd, (line + "\n").encode("utf-8"))
        finally:
            os.close(fd)
    except Exception as error:  # noqa: BLE001
        print(f"twin_train: ledger not written ({error})", flush=True)


def rollout_stats(info, std, caps_t, caps_s) -> dict:
    """An RL iteration's curve sums and counts from its step info (torch (steps x envs, NINFO), on whatever device the
    env left it), reduced there and read to the host once: scored hand-steps (tips, palm, joint errors), the palm axes
    within PALM_OK_DEG (all, flagged), grip while holding, the mean reward, the video px median (as np.median), the
    action std and the CAPS terms (lists of 0-d tensors)."""
    import torch

    sc = [info[:, 5 * j + 4] > 0 for j in range(2)]
    pick = lambda m, x: torch.where(m, x, 0.0).sum()  # noqa: E731
    ax = [sc[j] & ~info[:, 23 + 2 * j].isnan() & ~info[:, 24 + 2 * j].isnan() for j in range(2)]
    ok = [ax[j] & (torch.maximum(info[:, 23 + 2 * j], info[:, 24 + 2 * j]) <= PALM_OK_DEG) for j in range(2)]
    fl = [ax[j] & (info[:, 27 + j] > 0) for j in range(2)]
    hold = info[:, 11] == 2
    px = info[:, 29:31].reshape(-1)
    valid = px >= 0
    n_px = valid.sum()
    srt = torch.sort(torch.where(valid, px, float("inf"))).values
    med = (srt[((n_px - 1) // 2).clamp(min=0)] + srt[(n_px // 2).clamp(max=len(srt) - 1)]) / 2
    z = info.new_zeros(())
    vals = {"sc_n": sc[0].sum() + sc[1].sum(), "tips": pick(sc[0], info[:, 3]) + pick(sc[1], info[:, 8]),
            "palm": pick(sc[0], info[:, 2]) + pick(sc[1], info[:, 7]),
            "joint": sum(pick(sc[j][:, None], info[:, 5 * j:5 * j + 2]) for j in range(2)),
            "ok_n": ax[0].sum() + ax[1].sum(), "ok": ok[0].sum() + ok[1].sum(), "fl_n": fl[0].sum() + fl[1].sum(),
            "ok_fl": (ok[0] & fl[0]).sum() + (ok[1] & fl[1]).sum(), "hold_n": hold.sum(), "grip": pick(hold, info[:, 12]),
            "reward": info[:, 19].mean(), "px_n": n_px, "px_p50": med, "std": std,
            "caps_t": torch.stack(caps_t).mean() if caps_t else z, "caps_s": torch.stack(caps_s).mean() if caps_s else z}
    got = torch.stack([v.to(device=info.device, dtype=torch.float64) for v in vals.values()]).tolist()
    return dict(zip(vals, got))


def select_key(within: bool, iteration: int, jerk: float) -> tuple:
    """train_rl's checkpoint order, the lowest kept: the newest state within the guards, else the least jerky."""
    return (0, -iteration) if within else (1, jerk)


def train_rl(vec, ref, bc, seconds: float, seed: int, device: str, status=None, iterations_max: int = 100000, init=None, save=None):
    """PPO on the residual. Curriculum: single primitives (and tracking windows) first, chains of two after CHAIN_AFTER
    of the time. init: a checkpoint dict to continue from (actor-critic with its running obs normalisation, optimiser,
    iteration and step counts; a resumed run goes straight to the chain phase); save(ac, opt, iterations, env_steps, curve,
    phase) is called every CKPT_EVERY_S. -> (actor-critic, curve, optimiser, (iterations, env_steps) in all, phase)."""
    torch, _, ActorCritic = _nets()
    from torch.distributions import Normal

    torch.manual_seed(seed)
    ac = ActorCritic().to(device)
    opt = torch.optim.Adam(ac.parameters(), lr=LR)
    it0 = steps0 = 0
    resumed_chain = bool(init) and init.get("phase") == "chain" or bool(init) and bool(ref.instances)  # resumed: no primitive phase again
    if init:
        if init.get("grow"):  # --init-from with --widen: the parent's actor-critic grown into this width, a fresh optimiser
            grow_state(ac, init["ac"])
        else:
            ac.load_state_dict(init["ac"])
            opt.load_state_dict(init["opt"])
        it0, steps0 = int(init["iterations"]), int(init["env_steps"])
    with torch.no_grad():  # a resumed or warm-started std within this run's STD_RANGE (--std-max) from the first rollout
        ac.log_std.clamp_(math.log(STD_RANGE[0]), math.log(STD_RANGE[1]))
    res = torch.as_tensor(np.array([RES[part(n)] for n in NAMES]), dtype=torch.float32, device=device)
    phase = None
    curve, started, it, steps = [], time.monotonic(), 0, 0
    last_save = started
    # the GPU env (twin_gpu): obs, actions, rewards, dones and info stay on its device, the smoothing too (same math)
    gpu = bool(getattr(vec, "torch_step", False))
    if gpu:  # the rollouts live on the env's device: no per-step copies
        want, have = torch.device(device), torch.device(vec.tdev)
        if want.type == "cuda" and want.index is None:
            want = torch.device("cuda", torch.cuda.current_device())
        if (want.type, want.index or 0) != (have.type, have.index or 0):
            raise ValueError(f"train_rl device {device} is not the GPU env's {vec.tdev}")
    # the same smoothing the evaluation applies, its gap band over the envs' own reference (tcur indexes it; --synth:
    # the real steps, then the synthetic windows)
    obs, smooth = None, SmootherTorch(vec.ref, device) if gpu else Smoother(vec.ref)
    sel_specs = [(s_, min(375, b - 1 - s_), []) for a, b, v in ref.stretches if not v for s_ in range(a, b - 1, 375)]
    sel_vec = getattr(vec, "eval_vec", None) or vec

    def measure(ctrl) -> tuple[float, float]:
        m = tracking_metrics(run_episodes(sel_vec, sel_specs, ctrl), ref.scale)
        return float((m.get("fingertip_error_m") or {}).get("p50") or math.inf), float((m.get("jitter") or {}).get("jerk_rad_s3_p90") or math.inf)

    sel = {"bc_tip": None, "bc_jerk": None, "log": []}
    if sel_specs:
        sel["bc_tip"], sel["bc_jerk"] = measure(controllers(ref, bc, None, torch, device)["bc"])
    best = {"state": None, "key": None}

    def consider(label):  # the evaluation's own deterministic RL controller on the training stretches
        if not sel_specs:
            return
        tip, jk = measure(controllers(ref, bc, ac.eval(), torch, device)["rl"])
        ac.train()
        within = (sel["bc_jerk"] is None or jk <= SELECT_JERK_X * sel["bc_jerk"]) and tip <= SELECT_TIP_CAP_M
        key = select_key(within, it0 + it, jk)
        sel["log"].append({"iteration": it0 + it, "at": label, "fingertip_m_p50": round(tip, 4), "jerk_p90": round(jk, 1), "within": within})
        if best["key"] is None or key < best["key"]:
            best.update(state=copy.deepcopy(ac.state_dict()), key=key, iteration=it0 + it)
        restart[0] = True  # the envs were used for the measurement (the CPU env shares them): start the episodes over

    restart = [False]
    if init:
        consider("start")
    elif sel_specs:  # fresh: the residual starts at zero, so the start is BC, measured above
        ok = sel["bc_tip"] <= SELECT_TIP_CAP_M
        sel["log"].append({"iteration": it0, "at": "start (BC)", "fingertip_m_p50": round(sel["bc_tip"], 4), "jerk_p90": round(sel["bc_jerk"], 1), "within": ok})
        best.update(state=copy.deepcopy(ac.state_dict()), key=select_key(ok, it0, sel["bc_jerk"]), iteration=it0)
    last_sel = time.monotonic()
    while it < iterations_max and time.monotonic() - started < seconds:
        if time.monotonic() - last_sel > SELECT_EVERY_S:
            consider("periodic")
            last_sel = time.monotonic()
        if restart[0]:
            restart[0], phase = False, None
        want = "chain" if ref.instances and (resumed_chain or time.monotonic() - started > CHAIN_AFTER * seconds) else "primitive"
        if want != phase:
            phase = want
            vec.config({"primitive": 0.6, "chain": 0.0} if phase == "primitive" else {"primitive": 0.35, "chain": 0.35}, True)
            obs, tcur = vec.reset(as_torch=True) if gpu else vec.reset()  # tcur: each env's step (the gap band's)
            fresh = torch.ones(len(obs), dtype=torch.bool, device=obs.device) if gpu else np.ones(len(obs), bool)
            if it == 0 and not init:
                ac.update_norm(torch.as_tensor(obs, device=device))
        buf = {k: [] for k in ("o", "u", "logp", "v", "r", "done", "tl")}
        infos, mu_abs, bc_gap = [], [], []
        for _ in range(ROLLOUT):
            o = torch.as_tensor(obs, device=device)
            with torch.no_grad():
                chunk = bc.chunk(o)
                mu, std, v = ac(o)
                mu_abs.append(mu.abs().mean(0))  # telemetry: the policy's own residual (residual_use)
                if gpu and hasattr(vec, "R"):  # telemetry: BC's newest chunk's first target (before the smoother's ensemble) against the reference's next step
                    d = (chunk[:, 0] - vec.R.q[torch.minimum(tcur + 1, vec.R.last[tcur])]).abs()
                    bc_gap.append(torch.stack([d[:, vec.arm_cols].mean(), d[:, vec.finger_cols].mean()]))
                u = mu + std * torch.randn_like(mu)
                logp = Normal(mu, std, validate_args=False).log_prob(u).sum(-1)  # no argument check: it reads the device every step
            if gpu:
                # a fresh world's smoothing starts at the env's last applied targets: the reference's pose at a drawn
                # start, a demo start's own squeeze (its measured fingers stop at the object)
                seed_q = vec.a_prev if hasattr(vec, "a_prev") else o[:, :NJ]
                obs, r, done, info, tcur = vec.step(smooth(chunk, res * u, seed_q, fresh, tcur), as_torch=True)
                fresh = done  # auto reset: these envs observe a new episode now
            else:
                obs, r, done, info, tcur = vec.step(smooth(chunk.cpu().numpy(), (res * u).cpu().numpy(), obs[:, :NJ], fresh, tcur))
                fresh = done.astype(bool)
            f32 = lambda x: torch.as_tensor(x, dtype=torch.float32, device=device)  # noqa: E731
            for k, x in zip(buf, (o, u, logp, v, f32(r), f32(done), f32(info[:, 31]))):
                buf[k].append(x)
            infos.append(torch.as_tensor(info))  # the GPU env's stays on its device; the CPU env's on the host
        with torch.no_grad():
            last_v = ac(torch.as_tensor(obs, device=device))[2]
        O, U, LP, V = (torch.stack(buf[k]) for k in ("o", "u", "logp", "v"))
        R, D = torch.stack(buf["r"]) * 0.1, torch.stack(buf["done"])
        R = R + GAMMA * V * torch.stack(buf["tl"])  # a time limit is no dead end: bootstrap (rsl_rl's V(s_t) stand-in)
        adv, gae = torch.zeros_like(R), torch.zeros_like(last_v)
        for k in reversed(range(ROLLOUT)):
            nxt = last_v if k == ROLLOUT - 1 else V[k + 1]
            delta = R[k] + GAMMA * nxt * (1 - D[k]) - V[k]
            gae = delta + GAMMA * LAM * (1 - D[k]) * gae
            adv[k] = gae
        ret = adv + V
        explained = 1.0 - adv.var() / ret.var().clamp(min=1e-12)  # telemetry: the critic's share of the returns' variance
        cont = (D[:-1] == 0).reshape(-1)  # step k's env still in the same episode at k + 1
        O0, O1 = O[:-1].reshape(-1, O.shape[-1])[cont], O[1:].reshape(-1, O.shape[-1])[cont]
        O, U, LP, adv, ret = (x.reshape(-1, *x.shape[2:]) for x in (O, U, LP, adv, ret))
        adv = (adv - adv.mean()) / (adv.std() + 1e-8)
        kls, caps_t, caps_s, clipped, first = [], [], [], [], True
        for _ in range(NET["ppo_epochs"]):
            perm = torch.randperm(len(O), device=device)
            mb = max(MINIBATCH, len(O) // NET["mb_div"])  # thousands of GPU worlds: bigger minibatches (16 updates an epoch, not 4)
            for s in range(0, len(O), mb):
                i = perm[s:s + mb]
                mu, std, v = ac(O[i])
                logr = Normal(mu, std, validate_args=False).log_prob(U[i]).sum(-1) - LP[i]
                ratio = logr.exp()
                clipped.append(((ratio - 1).abs() > CLIP).float().mean().detach())  # telemetry: PPO's clip fraction
                loss = -torch.min(ratio * adv[i], ratio.clamp(1 - CLIP, 1 + CLIP) * adv[i]).mean() + 0.5 * (v - ret[i]).pow(2).mean()
                if SMOOTH_W > 0:
                    on = ac.norm(O[i])
                    ls = (mu - ac.mu(on + SIG_SPATIAL * torch.randn_like(on))).pow(2).sum(-1).mean()
                    loss = loss + SMOOTH_W * L_SPATIAL * ls
                    caps_s.append(ls.detach())
                    if len(O0):
                        j = torch.randint(len(O0), (len(i),), device=device)
                        lt = (ac.mu(ac.norm(O0[j])) - ac.mu(ac.norm(O1[j]))).pow(2).sum(-1).mean()
                        loss = loss + SMOOTH_W * L_TEMPORAL * lt
                        caps_t.append(lt.detach())
                with torch.no_grad():
                    kl = (torch.expm1(logr) - logr).mean().item()  # KL(old || new), k3 estimator
                kls.append(kl)
                g = opt.param_groups[0]
                if KL_TARGET and not first and kl > 2 * KL_TARGET:  # the first minibatch is on-policy (KL 0): not evidence
                    g["lr"] = max(LR_RANGE[0], g["lr"] / LR_STEP)
                elif KL_TARGET and not first and kl < KL_TARGET / 2:
                    g["lr"] = min(LR_RANGE[1], g["lr"] * LR_STEP)
                first = False
                opt.zero_grad()
                loss.backward()
                torch.nn.utils.clip_grad_norm_(ac.parameters(), 1.0)
                opt.step()
                with torch.no_grad():  # the bounds on the parameter itself: a clamp in forward would trap it (no gradient)
                    ac.log_std.clamp_(math.log(STD_RANGE[0]), math.log(STD_RANGE[1]))
        ac.update_norm(O)  # after the update: the ratios above compare like with like
        it += 1
        steps += ROLLOUT * vec.n
        st = rollout_stats(torch.cat(infos), ac.log_std.exp().mean().detach(), caps_t, caps_s)  # where the info is; one read
        curve.append({"iteration": it0 + it, "env_steps": steps0 + steps, "phase": phase, "s": round(time.monotonic() - started, 1),
                      "palm_axes_ok_share": round(st["ok"] / st["ok_n"], 4) if st["ok_n"] else None,
                      "palm_axes_ok_share_flagged": round(st["ok_fl"] / st["fl_n"], 4) if st["fl_n"] else None,
                      "mean_reward": round(st["reward"], 4),
                      "tracking_error_m": round(st["tips"] / st["sc_n"] * ref.scale, 4) if st["sc_n"] else None,
                      "palm_error_m": round(st["palm"] / st["sc_n"] * ref.scale, 4) if st["sc_n"] else None,
                      "joint_error_rad": round(st["joint"] / (2 * st["sc_n"]), 4) if st["sc_n"] else None,
                      "video_reprojection_px_p50": round(st["px_p50"], 1) if st["px_n"] else None,
                      "grip_share_while_holding": round(st["grip"] / st["hold_n"], 3) if st["hold_n"] else None,
                      "action_std": round(st["std"], 3),
                      "kl": round(float(np.mean(kls)), 5), "lr": float(f"{opt.param_groups[0]['lr']:.3g}"),
                      "caps_temporal": round(st["caps_t"], 5) if caps_t else None,
                      "caps_spatial": round(st["caps_s"], 5) if caps_s else None,
                      # telemetry: the policy's own residual, PPO's health, and (GPU env; MultiGpuVecEnv has none) episode
                      # ends per pick and kind, reward terms, steps and the policy's gap per phase, failure rates
                      "residual_mu_rad": residual_use(mu_abs, res),
                      "residual_std_rad": residual_use([ac.log_std.exp().detach()], res),  # the exploration noise's size
                      "bc_gap_rad": dict(zip(("arm", "finger"), (round(x, 4) for x in torch.stack(bc_gap).mean(0).tolist()))) if bc_gap else None,
                      "value_explained_var": round(float(explained), 4),
                      "clip_frac": round(float(torch.stack(clipped).mean()), 4) if clipped else None,
                      "telemetry": vec.telemetry() if hasattr(vec, "telemetry") else None})
        if status and it % 10 == 0:
            c = curve[-1]
            status(f"RL iteration {it0 + it} ({phase}): reward {c['mean_reward']:.3f}, fingertips {c['tracking_error_m']} m off, "
                   f"palm axes ok {c['palm_axes_ok_share']}")
        if save and time.monotonic() - last_save > CKPT_EVERY_S:
            save(ac, opt, it0 + it, steps0 + steps, curve, phase)
            last_save = time.monotonic()
    consider("end")
    if best["state"] is not None:
        ac.load_state_dict(best["state"])
    if curve:
        curve[-1]["select"] = {"chosen_iteration": best.get("iteration"), "bc_jerk_p90": sel["bc_jerk"], "jerk_cap_x": SELECT_JERK_X,
                               "tip_cap_m": SELECT_TIP_CAP_M, "rule": "newest within the guards", "split": "train stretches only", "log": sel["log"]}
    return ac.eval(), curve, opt, (it0 + it, steps0 + steps), phase


# ---- video --------------------------------------------------------------------------------------------------
def render(sim, ref, act, spec, out_mp4: Path, out_png: Path, label: str, size=(480, 360)) -> dict:
    """One episode in this process, drawn offscreen: the robot, the demo's keypoints as green dots, labels. Without a
    GPU EGL driver (this container has Mesa's software one) a frame costs ~0.1-1 s, so no shadows or reflections."""
    import cv2
    import mujoco
    import robot_camera  # write_mp4: H.264 through ffmpeg (or PyAV), as the robot head videos

    started = time.monotonic()
    env = TwinEnv(sim, ref, 0, terminate=False)
    obs = env.reset(*spec)
    r = mujoco.Renderer(sim.m, size[1], size[0])
    r.scene.flags[mujoco.mjtRndFlag.mjRND_SHADOW] = False
    r.scene.flags[mujoco.mjtRndFlag.mjRND_REFLECTION] = False
    cam = mujoco.MjvCamera()
    inst = ref.instances[spec[2][0]] if spec[2] else None
    look = (inst["pick"] + inst["place"]) / 2 if inst else ref.kp[spec[0]].mean(axis=0)
    cam.lookat[:], cam.distance, cam.azimuth, cam.elevation = look, 1.7, 205.0, -28.0
    frames = []
    for k in range(spec[1]):
        r.update_scene(env.d, cam)
        for p in ref.kp[env.t][[NK * j + i for j in range(2) for i in (PALM, 4, 5, 6, 7, 8)]]:
            if r.scene.ngeom < r.scene.maxgeom:
                mujoco.mjv_initGeom(r.scene.geoms[r.scene.ngeom], mujoco.mjtGeom.mjGEOM_SPHERE, [0.009, 0, 0], p, np.eye(3).ravel(),
                                    np.array([0.1, 0.9, 0.2, 0.7], np.float32))
                r.scene.ngeom += 1
        img = np.ascontiguousarray(r.render())
        name = env.inst["name"] if env.inst else ""
        text = f"{label} | t {env.t * DT:5.1f} s | {name} (stand-in)" if env.inst and env.inst["slot"]["standin"] else f"{label} | t {env.t * DT:5.1f} s | {name}"
        cv2.putText(img, text, (8, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 255, 255), 1, cv2.LINE_AA)
        cv2.putText(img, "simulation (synthetic); green dots: the demo's hand keypoints", (8, size[1] - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.36,
                    (255, 255, 255), 1, cv2.LINE_AA)
        frames.append(img)
        obs, _, done, _ = env.step(act(obs[None], np.array([env.t]), np.array([k == 0]))[0])
        if done:
            break
    r.close()
    robot_camera.write_mp4(frames, FPS, out_mp4)
    picks = np.linspace(0, len(frames) - 1, 6).round().astype(int)
    strip = np.concatenate([cv2.resize(frames[i], (size[0] // 2, size[1] // 2), interpolation=cv2.INTER_AREA) for i in picks], axis=1)
    cv2.imwrite(str(out_png), cv2.cvtColor(strip, cv2.COLOR_RGB2BGR))
    return {"file": out_mp4.name, "strip": out_png.name, "frames": len(frames), "fps": FPS, "size": list(size),
            "render_s": round(time.monotonic() - started, 1),
            "episode": {"start_s": round(spec[0] * DT, 2), "steps": spec[1], "instances": [ref.instances[i]["name"] for i in spec[2]]},
            "controller": label}


# ---- GPU -----------------------------------------------------------------------------------------------------
def gpu_devices(args) -> list[str]:
    """--gpus K: the GPU sim's devices, cuda:0..K-1, one learner on cuda:0 (twin_gpu.MultiGpuVecEnv). The environment
    variable AUGUR_TWIN_GPU_DEVICES (a comma list) overrides it: the tests put two parts on one card."""
    listed = [d.strip() for d in os.environ.get("AUGUR_TWIN_GPU_DEVICES", "").split(",") if d.strip()]
    if listed:
        return listed
    k = max(1, int(getattr(args, "gpus", 1) or 1))
    if k > 1:
        import torch

        if torch.cuda.device_count() < k:
            raise ValueError(f"--gpus {k}: this machine has {torch.cuda.device_count()} CUDA devices")
    return [f"cuda:{i}" for i in range(k)]


def pick_device(args, status):
    """(device, lock handle or None, note). CUDA only with the GPU slot and an otherwise idle queue; else the CPU."""
    if args.device != "cuda":
        return "cpu", None, "CPU as asked"
    import torch

    if not torch.cuda.is_available():
        return "cpu", None, "CUDA is not available here"
    if args.gpu_slot_held:
        return "cuda", None, "GPU slot held by the caller (--gpu-slot-held)"
    import fcntl
    import urllib.request

    url = os.environ.get("AUGUR_JOBS_URL") or f"http://localhost:{os.environ.get('AUGUR_PORT', '8787')}/jobs"
    try:
        key = os.environ.get("AUGUR_API_KEY")
        req = urllib.request.Request(url, headers={"Authorization": f"Bearer {key}"} if key else {})
        jobs = json.loads(urllib.request.urlopen(req, timeout=5).read()).get("jobs", [])
        busy = [j["job_id"] for j in jobs if j.get("state") in ("queued", "running") and j.get("job_id") != os.environ.get("JOB_ID")]
    except Exception as error:  # noqa: BLE001
        return "cpu", None, f"could not read the job queue ({type(error).__name__}): CPU"
    if busy:
        return "cpu", None, f"the job queue has {len(busy)} other job(s): CPU"
    path = os.environ.get("AUGUR_GPU_LOCK") or Path(os.environ.get("LOCAL_STORAGE_ROOT") or "/data") / ".gpu.lock"
    handle, started = open(path, "a+"), time.monotonic()
    while True:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return "cuda", handle, f"GPU slot taken ({path})"
        except BlockingIOError:
            if time.monotonic() - started > GPU_WAIT_S:
                handle.close()
                return "cpu", None, f"the GPU slot stayed busy for {GPU_WAIT_S:.0f} s: CPU"
            status("running", 3, "Waiting for the GPU slot")
            time.sleep(15)


# ---- main ---------------------------------------------------------------------------------------------------
def run(args, status) -> dict:
    t0 = time.monotonic()
    budget = args.minutes * 60.0
    deadline = t0 + budget
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    args.code_tag = code_tag()
    ledger(out, {"event": "start", "tags": list(getattr(args, "tag", None) or []), "argv": getattr(args, "argv", None),
                 "code": args.code_tag, "resume": args.resume, "init_from": getattr(args, "init_from", None)})
    progress = lambda: min(99.0, 100.0 * (time.monotonic() - t0) / budget)  # noqa: E731
    say = lambda msg, stage=None: status("running", progress(), msg, stage)  # noqa: E731
    say("Reading the worker twin")
    twins = [Path(x) for x in (args.twin if isinstance(args.twin, (list, tuple)) else [args.twin])]
    if len(twins) > 1 and (args.segments or args.objects):
        raise ValueError("--segments and --objects are for one twin; with several, each twin's own task_segments.json and "
                         "objects/ (a twin_objects folder) beside it are used")
    seg_paths = [Path(args.segments) if args.segments else x.parent / "task_segments.json" for x in twins]
    seg_list = [json.loads(x.read_text()) if x.is_file() else None for x in seg_paths]
    segments = next((s for s in seg_list if s), None)  # the task label: the first twin's segments that exist
    task = args.task or (segments or {}).get("task") or "unlabelled"
    detail = ((segments or {}).get("summary") or "").split(":")[0].strip().rstrip(".").lower() or None
    refs = [load_twin(x, getattr(args, "reference", "raw")) for x in twins]
    same_robot(refs)
    for r in refs:
        r.w_vid = float(getattr(args, "video_weight", W_VID))
    device, lock, device_note = pick_device(args, status)
    import torch

    torch.set_num_threads(int(os.environ.get("AUGUR_TRAIN_TORCH_THREADS", "4")))
    say("Building the T2 with Wuji hands in MuJoCo")
    sim = build_sim()  # the robot alone: the demo's keypoints and the pick-and-place instances come from it
    for n, (r, s, sp) in enumerate(zip(refs, seg_list, seg_paths)):
        if len(refs) > 1:
            say(f"Preparing run {n + 1} of {len(refs)} ({r.path.parent.name})")
            r.provenance["segments"] = str(sp) if s else None
        prepare(r, sim, s)
        if len(refs) > 1 and not r.val.any():  # VAL_FIRST x BLOCK_S: a run under ~30 s has no held-out block
            say(f"Run {n + 1} ({r.path.parent.name}) has no held-out stretch: it trains only, per_run val is empty")
    ref = join(refs)
    ref.objects_dirs = objects_dirs(args.objects, twins)  # read once: the sim, the provenance and the split key agree
    seg_note = [str(sp) if s else None for s, sp in zip(seg_list, seg_paths)] if len(refs) > 1 else (str(seg_paths[0]) if seg_list[0] else None)
    if args.no_smooth:  # for A/B runs: the newest chunk's first target, no low-pass or slew limit (the masking and gap band stay)
        ref.ensemble_k = ref.slew = ref.alpha = ref.backlash = ref.filter_around = None
        ref.provenance["policy_smoothing"]["applied"] = False
    if ref.instances:
        sim = build_sim(ref.objects_dirs, ref.instances)  # the same robot plus an object per instance
        say("Fitting each object in the hand (a simulated hold per candidate)")
        fit_holds(ref, sim)
    lineage = 0
    if args.resume and (Path(args.resume) / "checkpoint.pt").is_file():  # another seed per run of a lineage
        lineage = 1 + len(torch.load(Path(args.resume) / "checkpoint.pt", map_location="cpu", weights_only=False).get("lineage") or [])
    rng = np.random.default_rng(args.seed + lineage)
    synth = None
    if getattr(args, "synth", 0) > 0:  # the training envs and BC see the kept variants; every measurement the real ref
        say(f"Making synthetic demos (MimicGen-style): {args.synth} variants per real training instance")
        cache = os.environ.get("AUGUR_TWIN_SYNTH_CACHE") or Path(args.out).resolve().parent / ".twin_synth_cache"
        synth = make_synthetic(sim, ref, args.synth, args.synth_weight, read_focus(args.synth_focus), getattr(args, "synth_seed", 0),
                               args.workers, say, cache)  # --synth-seed, not --seed: a loop's later rounds reuse the variants
    train_ref, randomize = synth.ref if synth else ref, bool(getattr(args, "randomize", False))
    backend, sim_note = args.sim, None
    if backend == "auto":  # the GPU simulator whenever this run has the GPU (the default since 2026-11-19)
        backend = "gpu" if device == "cuda" and gpu_sim_ready() else "cpu"
    elif backend == "gpu" and device != "cuda":
        backend, sim_note = "cpu", f"--sim gpu without the GPU ({device_note}): the CPU simulator instead"
    if backend == "gpu":
        import mujoco
        import twin_gpu
        import warp

        devices = gpu_devices(args)
        say(f"Starting {args.worlds} GPU simulations (MuJoCo Warp)" + (f" over {len(devices)} GPUs" if len(devices) > 1 else ""))
        vec = (twin_gpu.MultiGpuVecEnv(sim, train_ref, args.worlds, args.seed + lineage, devices, randomize=randomize) if len(devices) > 1
               else twin_gpu.GpuVecEnv(sim, train_ref, args.worlds, args.seed + lineage, device=devices[0], randomize=randomize))
        n_eval = sum(-(-(b - 1 - a) // 375) for a, b, _ in ref.stretches) + len(ref.instances)
        vec.eval_vec = twin_gpu.GpuVecEnv(sim, ref, max(8, min(n_eval, args.worlds)), args.seed + lineage)
        gap_specs = [(i["appear"], min(i["end"] - i["appear"], 150), [i["id"]]) for i in ref.instances][:8] \
            + [(a, 150, []) for a, b, _ in ref.stretches if b - a > 160][:4]
        if getattr(args, "demo_starts", 0.0) > 0:  # held states of the replayed reference, before any RL
            if len(devices) > 1:
                ref.provenance["demo_starts"] = {"share": 0.0, "note": "--demo-starts: one GPU only (MultiGpuVecEnv has none); off"}
            else:
                say("Capturing held states of the reference on the GPU (demo-state starts)")
                st = vec.capture_demo(DEMO_EVERY, DEMO_CAP)
                vec.demo_share = float(args.demo_starts) if st["snapshots"] else 0.0
                ref.provenance["demo_starts"] = dict(st, share=vec.demo_share, asked=float(args.demo_starts), what=(
                    "DemoStart (arXiv 2409.06613): the reference replayed on the GPU (its next step as the target) over drawn "
                    "training primitives; every every_steps steps of a world gripping its object, not dropped, from the grasp "
                    "to RELEASE_STEPS past the release, its whole state kept (at most DEMO_CAP); share: the drawn RL training "
                    "episodes that start from one of them instead (the evaluation never does)"))
        elif len(devices) == 1:  # the replay's own outcomes under these draws: the training telemetry's baseline
            say("Replaying the reference on the GPU (the training telemetry's baseline)")
            ref.provenance["replay_baseline"] = vec.capture_demo(DEMO_EVERY, 0)["replay_telemetry"]
        say("Measuring the GPU simulator against the CPU one on the same actions")
        gap = twin_gpu.sim_gap(sim, ref, twin_gpu.GpuVecEnv(sim, ref, max(len(gap_specs), 1), args.seed), gap_specs, ref.scale)
        ref.provenance["sim"] = {"backend": "gpu", "engine": f"MuJoCo Warp {twin_gpu.mjw_version()} on "
                                 f"{warp.get_device('cuda:0').name} (mujoco {mujoco.__version__})", "worlds": args.worlds,
                                 "gpus": len(devices), "worlds_per_gpu": getattr(vec, "sizes", [args.worlds]),
                                 "gap_vs_cpu": gap, "note": sim_note,
                                 "step_math": "observations, rewards, task logic and resets in torch float32 on the GPU, rollouts "
                                              "kept there (since 2026-11-24; the CPU env: numpy float64)"}
    else:
        import mujoco

        vec = VecEnv(sim, train_ref, args.workers, args.seed + lineage, randomize=randomize)
        if getattr(args, "demo_starts", 0.0) > 0:
            ref.provenance["demo_starts"] = {"share": 0.0, "asked": float(args.demo_starts), "note": "--demo-starts: the GPU sim only; off"}
        ref.provenance["sim"] = {"backend": "cpu", "engine": f"MuJoCo {mujoco.__version__} (CPU), {args.workers} processes x "
                                 f"{ENVS_PER_WORKER} envs", "note": sim_note}
    args.sim_backend = backend
    try:
        return _train(args, status, say, ref, sim, vec, rng, out, t0, deadline, device, device_note, task, detail, seg_note, synth)
    finally:
        vec.close()
        if lock:
            lock.close()


def _train(args, status, say, ref, sim, vec, rng, out, t0, deadline, device, device_note, task, detail, seg_note, synth=None):
    torch, BC, ActorCritic = _nets()
    budget = deadline - t0
    curve, timing, metrics = {"bc": [], "rl": []}, {}, {}
    obj_dirs = getattr(ref, "objects_dirs", None) or objects_dirs(args.objects, getattr(ref, "paths", [ref.path]))
    prov = dict(ref.provenance, seed=args.seed, segments=seg_note,
                robot_mjcf=f"{rs.ROBOTS_DIR / MJCF} (BSD-3-Clause, BoosterRobotics/booster_assets)",
                objects=[{"slot": s["name"], "label": s["label"], "standin": s["standin"], **({"mjcf": s["mjcf"]} if s.get("mjcf") else {}),
                          **({"size_m": s["size_m"]} if s.get("size_m") else {})} for s in sim.slots],
                objects_note=sim.assets_note or (None if any(obj_dirs) else
                                                 "stand-ins: no --objects folder (several twins: no objects/ beside any)"),
                objects_dirs=obj_dirs,
                trunk_pos_m=sim.trunk_pos, workers=args.workers, envs=vec.n, tool="spatial/service/twin_train.py",
                video_sim="the CPU reference simulator replays the policy for the video, whatever trained it")
    if getattr(args, "randomize", False):
        prov["randomize"] = {"ranges": dict(DR), "fields": list(DR_FIELDS),
                             "what": "per RL training episode the trainer draws (never the evaluation, the video or sim_gap)"}
    if synth is not None:
        prov["synthetic_demos"] = {k: synth.block[k] for k in ("per_instance_asked", "weight", "asked", "generated", "kept", "focus", "ranges")}
    prov["object_rest"] = {
        "on": OBJECT_REST, "tip_max_deg": REST_TIP_MAX_DEG, "standing_priors": list(STANDING_PRIORS),
        "rest_quat": {s["name"]: np.round(s["rest"], 6).tolist() for s in sim.slots},
        "slots": {s["name"]: {"label": s["label"], "settle": s.get("settle"),
                              "use": ("stand-in: its mesh fell over in its settle test" if (s.get("settle") or {}).get("fell")
                                      else "stand-in" if s["standin"] else "mesh at its settle pose")} for s in sim.slots},
        "what": "each object placed with its yaw on top of its MJCF body quat (w, x, y, z), twin_objects' settle-test end "
                "pose, which can be a fallen pose; its box and up axis taken at that pose, and task success's 'upright' "
                "means as at rest. A standing kind whose mesh tipped over tip_max_deg in its settle test gets the "
                "grip-sized stand-in (absent: every object placed with a yaw only, in its mesh frame)"}
    parent = Path(args.resume) if args.resume else None
    prior, training = None, {"resumed_from": None, "lineage": [], "normalisation": None, "backends": [args.sim_backend]}
    key = split_key(ref, args)
    prov["split_key"] = key
    init_dir, warm_bc, warm_rl = (Path(args.init_from) if getattr(args, "init_from", None) else None), None, None
    if init_dir:  # --init-from: a warm start on rebuilt twins of the same recordings (a new lineage, not --resume)
        bck = torch.load(init_dir / "bc.pt", map_location=device, weights_only=False)
        bad = [k for k, want in (("obs", NB), ("chunk", CHUNK), ("joints", NAMES)) if bck.get(k) != want]
        if tuple(bck.get("future") or ()) != FUTURE:
            bad.append("future steps")
        if (bck.get("split") or {}).get("val_steps_sha") != key.get("val_steps_sha"):
            bad.append("held-out steps (training from it would use steps it held out, or the reverse)")
        if bad:
            raise ResumeRefused(f"--init-from {init_dir}: {', '.join(bad)} differ in its bc.pt")
        warm_bc = bck["state_dict"]
        if args.stage in ("rl", "both"):
            ck = torch.load(init_dir / "checkpoint.pt", map_location=device, weights_only=False)
            bad = [k for k, want in (("obs", NO), ("joints", NAMES), ("residual_rad", dict(RES))) if ck.get(k) != want]
            if bad:
                raise ResumeRefused(f"--init-from {init_dir}: {', '.join(bad)} differ in its checkpoint.pt")
            warm_rl = {"ac": ck["ac"], "opt": ck["opt"], "iterations": 0, "env_steps": 0, "phase": ck.get("phase"),
                       "grow": args.widen > 1}
        training["warm_start"] = {
            "from": str(init_dir), "widen": args.widen, "net_parent": getattr(args, "init_net", None), "net": dict(NET),
            "parent_split": {k: (bck.get("split") or {}).get(k) for k in ("twin_sha", "val_steps_sha", "scored_sha")},
            "what": "the parent's BC fine-tuned on these twins (its normalisation kept) and its actor-critic continued"
                    + (" (grown: the new units start silent, so the start computes the parent's policy; fresh optimiser)"
                       if args.widen > 1 else " (its optimiser state too)")
                    + "; step counts start at 0; the held-out steps are the parent's"}
    if parent:  # continue a previous run's RL: its BC (copied here), actor-critic, running obs stats and optimiser
        status("running", 100 * (time.monotonic() - t0) / budget, f"Resuming from {parent}", "rl")
        if args.stage == "bc":
            raise ValueError("--resume continues a previous run's RL: use --stage rl or both")
        if not (parent / "checkpoint.pt").is_file():
            raise ResumeRefused(f"start fresh (no --resume): {parent / 'checkpoint.pt'} is missing, that run never reached RL")
        prior = torch.load(parent / "checkpoint.pt", map_location=device, weights_only=False)
        missing = [k for k in ("ac", "opt", "iterations", "env_steps", "obs", "joints", "residual_rad") if k not in prior]
        wrong = missing + [k for k, want in (("obs", NO), ("joints", NAMES), ("residual_rad", dict(RES))) if k not in missing and prior.get(k) != want]
        if wrong:
            raise ResumeRefused(f"start fresh (no --resume): {', '.join(wrong)} missing or different in {parent / 'checkpoint.pt'}")
        check_key(prior.get("split"), key, parent / "checkpoint.pt")
        bc = load_bc(parent / "bc.pt", ref, device)
        check_key(ck_split(parent / "bc.pt"), key, parent / "bc.pt")
        if (parent / "bc.pt").resolve() != (out / "bc.pt").resolve():
            shutil.copyfile(parent / "bc.pt", out / "bc.pt")
        x = bc_data(sim, ref, rng)["train"][0]  # the BC input statistics, recomputed on this twin as it loads now
        shift = float(np.max(np.abs(x.mean(0) - bc.obs_mu.cpu().numpy()) / bc.obs_sd.cpu().numpy())) if len(x) else None
        training.update(resumed_from=str(parent), lineage=list(prior.get("lineage") or []) + [str(parent)],
                        backends=list(prior.get("backends") or ["cpu"]) + [args.sim_backend],
                        normalisation="kept the parent's (the networks were trained on them); recomputed BC input means differ by "
                                      + (f"at most {shift:.3g} sd" if shift is not None else "an unknown amount (no BC samples)")
                                      + "; the RL obs running stats continue from the checkpoint",
                        parent_headline=json.loads((parent / "metrics.json").read_text()).get("headline") if (parent / "metrics.json").is_file() else None)
    elif args.stage in ("bc", "both"):
        status("running", 100 * (time.monotonic() - t0) / budget, "Imitating: behavior cloning on the twin's answers", "bc")
        started = time.monotonic()
        data = bc_data(sim, synth.ref if synth else ref, rng, synth.windows if synth else ())  # the real samples as without --synth
        if synth is not None:
            synth.block["bc_samples"] = int(len(data["synthetic"][0])) if "synthetic" in data else 0
        bc, curve["bc"] = train_bc(data, min(max(0.12 * budget, 60.0), 240.0) if args.stage == "both" else 0.4 * budget, args.seed, device,
                                   lambda m: status("running", 100 * (time.monotonic() - t0) / budget, m, "bc"), init=warm_bc)
        _finite(bc, "BC")
        torch.save({"state_dict": bc.state_dict(), "schema": SCHEMA, "kind": "bc", "obs": NB, "chunk": CHUNK, "future": FUTURE,
                    "joints": NAMES, "split": key, "smoothing": smoothing(ref), "net": dict(NET), "provenance": prov}, out / "bc.pt")
        timing["bc_s"] = round(time.monotonic() - started, 1)
        prov["bc_samples"] = {k: int(len(v[0])) for k, v in data.items()}
        del data
    else:
        bc = load_bc(out / "bc.pt", ref, device)
    act = controllers(ref, bc, None, torch, device)
    started = time.monotonic()
    for name in ("replay", "bc"):
        status("running", 100 * (time.monotonic() - t0) / budget, f"Measuring {name} in the sim, closed loop", "bc")
        metrics[name] = evaluate(vec, ref, act[name])
    timing["eval_s"] = round(time.monotonic() - started, 1)
    ac = None
    if args.stage in ("rl", "both"):
        seconds = deadline - time.monotonic() - 0.6 * timing["eval_s"] - 120.0  # the RL evaluation and the video after it
        if seconds < 30:
            prov["rl_note"] = f"skipped: {seconds:.0f} s left in --minutes {args.minutes}"
            if parent:  # the chain goes on from the parent's checkpoint
                shutil.copyfile(parent / "checkpoint.pt", out / "checkpoint.pt")
        else:
            status("running", 100 * (time.monotonic() - t0) / budget, "Reinforcing: PPO on a residual over BC", "rl")
            started = time.monotonic()
            minutes0 = float((prior or {}).get("rl_minutes") or 0.0)

            parent_curve = (json.loads((parent / "curve.json").read_text()).get("rl") or []) if parent and (parent / "curve.json").is_file() \
                else list((prior or {}).get("curve") or [])

            def save(ac_, opt_, iterations, env_steps, rl_curve, phase):  # what the next run resumes from (--resume <this folder>)
                _finite(ac_, "the RL policy")  # a NaN policy never becomes the next run's start
                rl = parent_curve + [dict(c, run=out.parent.name if out.name == "run" else out.name) for c in rl_curve]
                torch.save({"schema": SCHEMA, "kind": "rl_checkpoint", "ac": ac_.state_dict(), "opt": opt_.state_dict(),
                            "iterations": iterations, "env_steps": env_steps, "rl_minutes": minutes0 + (time.monotonic() - started) / 60,
                            "phase": phase, "obs": NO, "joints": NAMES, "residual_rad": dict(RES), "split": key, "twin": ref.provenance["twin"],
                            "lineage": training["lineage"], "backends": training["backends"], "curve": rl, "net": dict(NET), "saved_at": time.strftime("%Y-%m-%dT%H:%M:%S")}, out / ".checkpoint.pt.tmp")
                os.replace(out / ".checkpoint.pt.tmp", out / "checkpoint.pt")
                (out / "curve.json").write_text(json.dumps({"bc": curve["bc"], "rl": rl}, default=_jsonable), newline="\n")

            ac, curve["rl"], opt, (iterations, env_steps), phase = train_rl(
                vec, ref, bc, seconds, args.seed + len(training["lineage"]), device,
                lambda m: status("running", 100 * (time.monotonic() - t0) / budget, m, "rl"), init=prior if parent else warm_rl, save=save)
            save(ac, opt, iterations, env_steps, curve["rl"], phase)
            timing["rl_s"] = round(time.monotonic() - started, 1)
            training.update(this_run={"rl_minutes": round(timing["rl_s"] / 60, 2), "iterations": len(curve["rl"]),
                                      "env_steps": env_steps - int((prior or {}).get("env_steps") or 0)},
                            cumulative={"rl_minutes": round(minutes0 + timing["rl_s"] / 60, 2), "iterations": iterations, "env_steps": env_steps})
            curve["rl"] = parent_curve + [dict(c, run=out.parent.name if out.name == "run" else out.name) for c in curve["rl"]]  # the learning curve across runs, oldest first
            torch.save({"state_dict": ac.state_dict(), "schema": SCHEMA, "kind": "rl_residual", "residual_rad": dict(RES), "obs": NO,
                        "joints": NAMES, "base": "bc.pt", "smoothing": smoothing(ref), "net": dict(NET), "provenance": prov}, out / "rl.pt")
            act = controllers(ref, bc, ac, torch, device)
            status("running", 100 * (time.monotonic() - t0) / budget, "Measuring rl in the sim, closed loop", "rl")
            metrics["rl"] = evaluate(vec, ref, act["rl"])
    if getattr(vec, "overflow", None) is not None:  # GPU sim: steps where contacts or constraint rows ran out
        over = dict(vec.overflow)
        for k, v in (getattr(getattr(vec, "eval_vec", None), "overflow", None) or {}).items():  # the measured rollouts too
            over[k] = over.get(k, 0) + v
        prov.setdefault("sim", ref.provenance.get("sim") or {})["overflow"] = over
    if getattr(vec, "demo_used", 0):  # demo-state starts: how many training episodes began from a kept state
        prov.setdefault("demo_starts", ref.provenance.get("demo_starts") or {})["used"] = int(vec.demo_used)
    best = "rl" if ac is not None else "bc"
    video = None
    try:
        status("running", 97, "Drawing a rollout video", "rl" if ac is not None else "bc")
        held = [i for i in ref.instances if i["val"]] or ref.instances
        if held:
            chain = [i for i in held if ref.val[i["a"]] == ref.val[held[0]["a"]] and ref.last[i["a"]] == ref.last[held[0]["a"]]][:2]
            spec = (chain[0]["appear"], min(chain[-1]["end"] - chain[0]["appear"], VIDEO_STEPS), [i["id"] for i in chain])
        else:
            a, b, _ = max((s for s in ref.stretches if s[2]), key=lambda s: s[1] - s[0], default=ref.stretches[0])
            spec = (a, min(b - a - 1, VIDEO_STEPS), [])
        video = render(sim, ref, act[best], spec, out / "rollout.mp4", out / "rollout_strip.png", f"{best.upper()} policy")
    except Exception as error:  # noqa: BLE001  no video is not a failed training
        video = {"error": f"{type(error).__name__}: {error}"[:300]}
    timing["total_s"] = round(time.monotonic() - t0, 1)
    mean = lambda m, key: ((m.get("val") or {}).get(key) or {}).get("mean")  # noqa: E731
    headline = {name: {"val_fingertip_error_m": mean(m, "fingertip_error_m"), "val_palm_error_m": mean(m, "palm_error_m"),
                       "val_arm_joint_error_rad": mean(m, "arm_joint_error_rad"),
                       "palm_axes_ok_share": {s_: (m.get(s_) or {}).get("palm_axes_ok_share") for s_ in ("train", "val")},
                       "task_success": {s: ((m.get("task") or {}).get(s) or {}).get("success") for s in ("train", "val")} if m.get("task") else None,
                       "self_collision_share": {s_: (m.get(s_) or {}).get("self_collision_share") for s_ in ("train", "val")},
                       "jitter": {s_: (m.get(s_) or {}).get("jitter") for s_ in ("train", "val")},
                       # the jitter and self-collision above include steps where the controller's gap band, not the
                       # policy, set the forearm and wrist: how often it did
                       "gap_band": m.get("gap_band"),
                       "finger_claw_share": {s_: (m.get(s_) or {}).get("finger_claw_share") for s_ in ("train", "val")},
                       "video_reprojection_px": {s_: (m.get(s_) or {}).get("video_reprojection_px") for s_ in ("train", "val")},
                       **({"per_run": [{"twin": r["twin"], "val_fingertip_error_m": mean(r, "fingertip_error_m"),
                                        "val_palm_error_m": mean(r, "palm_error_m"),
                                        "train_fingertip_error_m": ((r.get("train") or {}).get("fingertip_error_m") or {}).get("mean"),
                                        "task_success": {s: ((r.get("task") or {}).get(s) or {}).get("success") for s in ("train", "val")}
                                        if r.get("task") else None} for r in m["per_run"]]} if m.get("per_run") else {})}
                for name, m in metrics.items()}
    headline["video_reference"] = ref.video_reference
    headline["ik_labels"] = {s_: label_palm(ref, s_ == "val") for s_ in ("train", "val")}
    headline["reference_jitter"] = {s_: reference_jitter(ref, s_ == "val") for s_ in ("train", "val")}
    headline["reference"] = ref.reference  # "raw" or "cleaned" (provenance.reference: the transform, its knobs and counts)
    if synth is not None:
        synth.block["used_for"] = (["bc"] if synth.block["bc_samples"] else []) + (["rl_resets"] if synth.block["kept"] and ac is not None else [])
    result = {
        "schema": SCHEMA, "synthetic": synth.block if synth is not None else synthetic_block(),
        "task": f"{task} ({detail})" if detail else task, "task_label": task,
        "what": "closed-loop MuJoCo rollouts of the T2 (Wuji hands) following the worker twin: replay = the twin's own joint "
                "answers as position targets; bc = the imitation policy; rl = BC + the PPO residual. Distances in worker metres "
                "(sim metres x robot scale); scored steps only (seen, in the wearer's reach, not right after a jump)",
        "limits": ["one 3-minute demo of one worker in one kitchen: no claim of generalisation beyond held-out stretches of the same run"
                   if len(getattr(ref, "paths", ())) < 2 else
                   f"{len(ref.paths)} demos, taken to be one worker in one kitchen (only robot model, scale, body and pivot are "
                   "checked): held-out stretches are blocks of those same runs (per_run), "
                   "not a held-out run, worker or kitchen; no claim of generalisation beyond them",
                   "the reference is the twin's retargeted answers: its own errors (assumed posture, head-yaw-turning frame, hand size, "
                   "a hand often unseen or out of reach) are in the target",
                   "objects are stand-ins unless --objects (several twins: objects/ beside each); support, rack and sink positions come from where the demo's hand grasped "
                   "and let go, not from a measured room",
                   "task success counts are tiny (Wilson 95% intervals given); sim gains are chosen, not identified on a T2",
                   "no separate test split: the BC checkpoint is chosen on the same held-out stretches the val numbers come from",
                   "video_reprojection_px is against measured 2D landmarks but through an estimated camera (head pitch and roll "
                   "from vanishing lines, no head yaw or position measured, eye over an assumed body) and the twin's lens "
                   "(solved on another unit when provenance.video.lens says so): part of every px is the camera's error, the "
                   "same for every controller; headline.video_reference.twin_3d_hand is the floor the twin's own hands reach; "
                   "the robot hand is not a human hand (the T2 palm at the worker's scale), so 0 px is not reachable either"],
        "device": device, "device_note": device_note, "minutes_budget": args.minutes, "timing_s": timing, "headline": headline,
        "gate": gate(metrics, key, best, {"gpu": "mujoco_warp", "cpu": "mujoco"}[args.sim_backend], device), "training": training,
        "palm": {"flag": f"palm_ok = t2.reach_error_m <= robot.reach_ok_m and approach and closing error <= {PALM_OK_DEG:.0f} deg "
                         "(local/twin_dataset.py mask.robot_pose_ok); flagged = seen and not palm_ok",
                 "share": "palm_axes_ok_share: scored steps whose robot palm has both axes within "
                          f"{PALM_OK_DEG:.0f} deg of the WORKER's palm (wrist_q), all and on flagged rows; headline.ik_labels: the "
                          "same for the IK labels themselves (kinematic, after the low-pass) and twin_flag_ok, the twin's own flag",
                 "bc_weight_flagged_arm": PALM_W_FLAGGED, "rl": {"w_palm": W_PALM, "sigma_deg": SIG_ANG},
                 "curve": "curve.json rl[].palm_axes_ok_share* are from the stochastic training rollouts (train episodes, "
                          "exploration noise): compare runs with the deterministic evaluation (headline, training.parent_headline)"},
        "metrics": metrics, "video": video,
        "instances": [{k: (np.round(v, 4).tolist() if isinstance(v, np.ndarray) else v) for k, v in i.items() if k not in ("u_pick", "u_place")}
                      | {"slot": sim.slots[i["slot"]]["label"], "grasp_s": round(i["kg"] * DT, 2), "release_s": round(i["kr"] * DT, 2)}
                      for i in ref.instances],
        "settings": {"fps": FPS, "physics_dt": PHYS_DT, "gains": [list(g) for g in GAINS], "finger_armature": FINGER_ARMATURE,
                     "kind_weight": KIND_WEIGHT, "branch_rad": BRANCH_RAD, "other_segment_weight": OTHER_W, "chunk": CHUNK,
                     "future_steps": list(FUTURE), "noise_rad": list(NOISE), "residual_rad": RES,
                     "bc_targets": "reference" if hasattr(bc, "anchor_w") else "absolute",
                     "reward": {"w_pose": W_POSE, "w_kp": W_KP, "sig_q_rad": SIG_Q, "sig_p_m": SIG_P, "w_reach": W_REACH,
                                "w_hold": W_HOLD, "w_carry": W_CARRY, "w_place": W_PLACE, "drop_penalty": DROP_PENALTY,
                                "c_rate": C_RATE, "c_limit": C_LIMIT, "c_self": C_SELF, "mask_track_w": MASK_TRACK_W,
                                "w_video": ref.w_vid, "sig_video_hand_share": SIG_VID, "video_ok_px": VID_OK_PX},
                     "jitter": {"flip_rad": FLIP_RAD, "what": "arm joints, scored steps, closed loop: speed from each 25 Hz "
                                "step's joint change; jerk its third difference; a flip = consecutive steps moving one joint "
                                "opposite ways, both over flip_rad; headline.reference_jitter: the reference itself"},
                     "smoothing": smoothing(ref),
                     "ppo": {"gamma": GAMMA, "lambda": LAM, "clip": CLIP, "lr": LR, "epochs": NET["ppo_epochs"],
                             "minibatch": f"max({MINIBATCH}, batch / {NET['mb_div']})", "rollout": ROLLOUT, "init_std": INIT_STD,
                             "adaptive_lr": {"kl_target": KL_TARGET, "step": LR_STEP, "range": list(LR_RANGE)} if KL_TARGET else None,
                             "time_limit_bootstrap": True,
                             "caps": {"temporal": L_TEMPORAL * SMOOTH_W, "spatial": L_SPATIAL * SMOOTH_W, "spatial_sigma": SIG_SPATIAL,
                                      "what": "added to the PPO loss: per sample the squared change of the residual's mean (Gaussian "
                                              "units) summed over the joints, between consecutive steps of an episode and under obs "
                                              "noise (normalised units), averaged over the minibatch"},
                             "selection": {"every_s": SELECT_EVERY_S, "jerk_cap_x_bc": SELECT_JERK_X, "tip_cap_m": SELECT_TIP_CAP_M, "rule": "newest within the guards", "split": "train stretches only"},
                             "std_range": list(STD_RANGE)},
                     "profile": getattr(args, "profile", "default"), "net": dict(NET), "worlds": getattr(args, "worlds", None),
                     **({"randomize": dict(DR)} if getattr(args, "randomize", False) else {})},
        "provenance": prov,
    }
    prov.update(code=getattr(args, "code_tag", None), argv=getattr(args, "argv", None), tags=list(getattr(args, "tag", None) or []))
    (out / "metrics.json").write_text(json.dumps(result, indent=1, default=_jsonable), newline="\n")
    (out / "curve.json").write_text(json.dumps(curve, default=_jsonable), newline="\n")
    return {"ok": True, "out": str(out), "task": result["task"], "device": device, "minutes": round(timing["total_s"] / 60, 1),
            "resumed_from": training["resumed_from"], "cumulative": training.get("cumulative"),
            "headline": headline, "video": (video or {}).get("file"), "metrics": "metrics.json", "curve": "curve.json"}


def smoothing(ref) -> dict:
    """What a deployment must apply around the networks to act as they were trained and measured (Smoother)."""
    return {"on": ref.ensemble_k is not None or ref.slew is not None, "ensemble_k": ref.ensemble_k, "chunk": CHUNK,
            "slew_rad_per_step": None if ref.slew is None else [round(float(x), 5) for x in ref.slew], "joints": "NAMES order",
            "target_alpha": getattr(ref, "alpha", None), "finger_backlash_rad": getattr(ref, "backlash", None),
            "finger_backlash_where": backlash_where(), "filter_around": getattr(ref, "filter_around", None),
            "gap_band": {"rad": GAP_BAND_RAD, "ramp_rad_per_step": GAP_BAND_RAMP, "max_rad": GAP_BAND_MAX_RAD,
                         "joints": list(GAP_BAND_JOINTS)} if getattr(ref, "band_on", True) else None,
            "order": list(CONTROLLER_ORDER), "control_hz": FPS}


def _finite(net, what: str) -> None:
    for name, v in net.state_dict().items():
        if v.is_floating_point() and not bool(v.isfinite().all()):
            raise ValueError(f"{what} has non-finite values in {name}: not saved")


def ck_split(path: Path) -> dict | None:
    import torch

    return torch.load(path, map_location="cpu", weights_only=False).get("split")


def load_bc(path: Path, ref, device):
    """A BC checkpoint, checked to fit this run (inputs, chunk, joints, look-ahead, twin)."""
    torch, BC, _ = _nets()
    if not path.is_file():
        raise FileNotFoundError(f"{path} is missing: run --stage bc or both first")
    ck = torch.load(path, map_location=device, weights_only=False)
    mismatch = [k for k, want in (("obs", NB), ("chunk", CHUNK), ("joints", NAMES)) if ck.get(k) != want]
    if tuple(ck.get("future") or ()) != FUTURE:
        mismatch.append("future steps")
    saved = (ck.get("split") or {}).get("twin_sha")  # the twin's content (a checkpoint from before it: its path)
    twin = (ck.get("provenance") or {}).get("twin") or ""
    if (saved != twin_sha(ref)) if saved is not None else \
            [Path(x).resolve() for x in (twin if isinstance(twin, list) else [twin])] != [x.resolve() for x in getattr(ref, "paths", [ref.path])]:
        mismatch.append("twin")
    if mismatch:
        raise ResumeRefused(f"start fresh (run --stage bc or both): {', '.join(mismatch)} differ in {path}")
    bc = BC(np.zeros(NB), np.ones(NB), np.zeros(NJ), np.ones(NJ), ck.get("net") or PROFILES["default"],  # its own sizes and kind
            targets="reference" if "anchor_w" in ck["state_dict"] else "absolute").to(device)
    bc.load_state_dict(ck["state_dict"])
    return bc.eval()


def split_key(ref, args) -> dict:
    """What a BC or RL checkpoint must share with a run that continues it: the held-out steps (hashed), the segments and
    objects (paths and content hashes), the BC palm weight."""
    import hashlib

    def digest(path):
        path = Path(path) if path else None
        if not path or not path.exists():
            return None
        files = sorted(path.rglob("*.json")) + sorted(path.rglob("*.xml")) if path.is_dir() else [path]
        h = hashlib.sha256()
        for f in files:
            h.update(f.read_bytes())
        return h.hexdigest()[:16]

    paths = getattr(ref, "paths", [ref.path])  # several joined twins: every twin and its segments, in order
    one = lambda xs: xs[0] if len(paths) == 1 else xs  # noqa: E731  one twin: the key as before
    # twin, segments and objects: paths for the record, compared by their *_sha content (check_key), so a ledger moved
    # to another machine resumes
    segs = [Path(args.segments) if args.segments else p.parent / "task_segments.json" for p in paths]
    objs = getattr(ref, "objects_dirs", None) or objects_dirs(args.objects, paths)
    return {"val_steps_sha": hashlib.sha256(np.flatnonzero(ref.val).astype(np.int64).tobytes()).hexdigest()[:16],
            "segments": one([str(s.resolve()) if s.is_file() else None for s in segs]),
            "segments_sha": one([digest(s if s.is_file() else None) for s in segs]),
            # several twins: one entry per twin, or None when none has objects (the key of runs from before 2026-11-24)
            "objects": one([str(Path(o).resolve()) if o else None for o in objs]) if any(objs) else None,
            "objects_sha": one([digest(o) for o in objs]) if any(objs) else None,
            "palm_w_flagged": PALM_W_FLAGGED, "twin": one([str(p.resolve()) for p in paths]), "twin_sha": twin_sha(ref),
            # the target itself: a raw-reference run cannot be continued on the cleaned one or back
            **({"reference": ref.provenance["reference"].get("transform", "raw")} if ref.reference != "raw" else {}),
            # the action dynamics and the scored set: a run trained under other smoothing or masking cannot be continued
            "smoothing": {"on": ref.slew is not None, "ensemble_k": ref.ensemble_k, "pen_m": PEN_M},
            # the controller around the networks (v4): the target's low-pass, the finger backlash around grasps and the gap band
            "controller": {"target_alpha": getattr(ref, "alpha", None), "finger_backlash_rad": getattr(ref, "backlash", None),
                           "backlash_edge": BACKLASH_EDGE,
                           # absent: the low-pass and backlash on the targets (every run before 2026-11-28; --no-smooth)
                           **({"filter_around": ref.filter_around} if getattr(ref, "filter_around", None) else {}),
                           "band_rad": GAP_BAND_RAD, "band_ramp": GAP_BAND_RAMP, "band_max": GAP_BAND_MAX_RAD,
                           "band_joints": list(GAP_BAND_JOINTS), "order": list(CONTROLLER_ORDER)},
            # the reward: a run trained with another video weight (or before the video term: None) cannot be continued
            "w_video": ref.w_vid if ref.lens is not None else None, "sig_video": SIG_VID if ref.lens is not None else None,
            # 1: the video term has the wrist anchor's offset taken off (2026-11-24); a run trained before cannot be resumed
            "video_anchor": 1 if ref.lens is not None else None,
            # the shaped pick-and-place reference (prepare's shape_grasps): another shaping cannot be resumed
            # (through JSON: its tuples as lists, as metrics.json and a resumed key read them)
            "grasp_shaping": json.loads(json.dumps([PRE_CLEAR_M, GRIP_SQUEEZE, PRE_STEPS, RELEASE_STEPS, STANDOFF_M, STANDOFF_IN, APPROACH_STEPS,
                              RETREAT_STEPS, IK_MISS_M, GRIP_ALPHA_MAX, LINE_IN, IK_POSTURE_PULL, GRIP_RAMP,
                              # v4: the hold, its fit, approach from above, lift, lower, press, rack
                              PALM_FACE_M, PALM_SIDE, FIT_GAP_M, FIT_DRIFT_M, FIT_F, FIT_L, FIT_N, FIT_CLOSE_STEPS, FIT_HOLD_STEPS,
                              LIFT_M, LIFT_STEPS, LOWER_STEPS, PRESS_M, RACK_GAP_M, LOWER_SETTLE, LIFT_DELAY,
                              # v4: the synthesised grip
                              FIT_CREEP_M, GRASP_STEP_RAD, GRASP_SQUEEZE_RAD, THUMB_GRID, GRASP_TOUCH_M,
                              # 2026-11-29: the hold squeeze once grasped (absent when 0: the key of every run before it)
                              *([GRASP_HOLD_RAD] if GRASP_HOLD_RAD else []),
                              # 2026-11-29: the shaped arm's step cap (absent when 0: the key of every run before it)
                              *(["arm_slew", ARM_SLEW_RAD, ARM_SLEW_CATCHUP] if ARM_SLEW_RAD else []),
                              # 2026-11-29: the release after a carry (absent when 0: the key of every run before it)
                              *(["min_carry", MIN_CARRY_M] if MIN_CARRY_M else []),
                              # 2026-11-29: the least turning hold (absent when off: the key of every run before it)
                              *(["fit_turn"] if FIT_PREFER_TURN else []),
                              # v4: the scene and the open approach
                              COUNTER_HALF_M, PICK_CLEAR_M, RACK_FLOOR_HALF_M, RACK_LOWER_MAX_M, OPEN_APPROACH,
                              # 2026-11-29: objects placed at rest, fallen standing meshes as stand-ins (absent when
                              # off: the key of every run before it)
                              *(["object_rest", REST_TIP_MAX_DEG, list(STANDING_PRIORS)] if OBJECT_REST else []),
                              # 2026-12-03: the finger corners rounded and the squeeze let go over 2 steps; the
                              # shaped arm smoothed with its contact rows exact; each absent when off (the key
                              # of every run before them), kept apart so either can be reverted
                              *(["finger_smooth", FINGER_SMOOTH_S, bool(FINGER_LETGO)] if (FINGER_SMOOTH_S or FINGER_LETGO) else []),
                              *(["shaped_smooth", SHAPED_SMOOTH_S, bool(SHAPED_LOCK)] if SHAPED_SMOOTH_S else [])]))
            if ref.instances else None,
            # 2026-11-30: fast palm turns slowed, branch jumps re-solved (absent when off: the key of every run before it)
            **({"palm_turns": palm_turn_key()} if PALM_TURN_MAX_DEG_S else {}),
            "scored_sha": hashlib.sha256(np.ascontiguousarray(ref.scored).tobytes()).hexdigest()[:16],
            # the actor-critic's sizes: a --profile rental checkpoint cannot be continued under the default one or back
            **({"net": dict(NET)} if NET != PROFILES["default"] else {})}


KEY_PATHS = ("twin", "segments", "objects")  # split_key entries kept for the record only: their *_sha carry the content


def twin_sha(ref):
    """The twin file's bytes hashed (a list of them for joined runs, in order)."""
    paths = getattr(ref, "paths", [ref.path])
    shas = [files_sha(p) for p in paths]
    return shas[0] if len(paths) == 1 else shas


def check_key(saved: dict | None, want: dict, path: Path) -> None:
    """Everything in `want` but the paths must match (the simulator backend is not in it: a lineage may switch,
    recorded in metrics.json training.backends; a checkpoint from before twin_sha is refused: start fresh)."""
    diff = [k for k in want if k not in KEY_PATHS and (saved or {}).get(k) != want[k]]
    if "reference" in (saved or {}) and "reference" not in want:  # absent = raw (checkpoints from before the option)
        diff.append("reference")
    if "net" in (saved or {}) and "net" not in want:  # a --profile rental checkpoint under the default profile
        diff.append("net")
    if "palm_turns" in (saved or {}) and "palm_turns" not in want:  # a palm-turn repaired checkpoint without the repair
        diff.append("palm_turns")
    if diff:
        raise ResumeRefused(f"start fresh (no --resume): {', '.join(diff)} differ from {path}, trained on another split or "
                            "inputs; resuming would mix held-out steps into training")


class ResumeRefused(ValueError):
    """--resume onto a checkpoint that does not fit this run; main()'s failure line carries error_kind "resume_refused"."""


def label_palm(ref, val: bool) -> dict:
    """The IK labels' own palm-axis share on the scored steps of one split (kinematic; the policies' is closed loop)."""
    rows = ref.scored & (ref.val[:, None] == val) & ref.has_axes
    ok = ref.label_err.max(axis=2) <= PALM_OK_DEG
    flag = rows & ref.flagged
    return {"all": round(float(ok[rows].mean()), 4) if rows.any() else None,
            "flagged": round(float(ok[flag].mean()), 4) if flag.any() else None,
            "twin_flag_ok": round(float(ref.palm_ok[rows].mean()), 4) if rows.any() else None,
            "steps": int(rows.sum()), "flagged_steps": int(flag.sum())}


def _jsonable(x):
    if isinstance(x, np.ndarray):
        return x.tolist()
    if isinstance(x, (np.integer, np.floating, np.bool_)):
        return x.item()
    return str(x)


def main(argv=None) -> int:
    global SMOOTH_W, KL_TARGET, STD_RANGE  # set from the arguments below (declared before the defaults read KL_TARGET)
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("twin", nargs="+", help="worker_twin.json (its job folder is its parent); several: runs of one worker and robot, "
                                           "joined in time with hard boundaries (one policy learns from all)")
    p.add_argument("out", help="output folder")
    p.add_argument("--task", help="task label (default: the segments file's task, else 'unlabelled')")
    p.add_argument("--segments", help="task segments JSON (augur.task-segments.v1); default task_segments.json beside the twin")
    p.add_argument("--objects", help="a twin_objects job folder (manifest.json + an MJCF per object); default: stand-ins")
    p.add_argument("--stage", choices=("bc", "rl", "both"), default="both")
    p.add_argument("--minutes", type=float, default=20.0, help=f"time budget for the whole run (at most {MAX_MINUTES:.0f})")
    p.add_argument("--resume", help="a previous twin_train run folder: continue its RL (checkpoint.pt, bc.pt)")
    p.add_argument("--init-from", metavar="RUN", help="warm start from a previous run folder on rebuilt twins of the same "
                   "recordings: its bc.pt starts the BC (fine-tuned here), its checkpoint.pt the RL; its held-out steps must "
                   "be this run's (not --resume: a new lineage)")
    p.add_argument("--widen", type=int, default=1, metavar="W",
                   help="with --init-from: hidden layers W x the parent's width, grown so the start computes the parent's policy")
    p.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    p.add_argument("--gpu-slot-held", action="store_true", help="the caller already holds the GPU slot's flock")
    p.add_argument("--status", help="status JSON to keep fresh")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--workers", type=int, default=max(1, min(8, (os.cpu_count() or 4) - 4)), help="CPU sim processes (4 envs each)")
    p.add_argument("--sim", choices=("auto", "gpu", "cpu"), default="auto",
                   help="simulator: gpu (MuJoCo Warp, batched), cpu (MuJoCo, processes), auto = gpu when the run has the GPU")
    p.add_argument("--worlds", type=int, help="GPU sim worlds (parallel envs; default 512, --profile rental 4096)")
    p.add_argument("--profile", choices=tuple(PROFILES), default="default",
                   help="network and batch sizes: default (the laptop recipe) or rental (bigger, for a rented data-centre GPU)")
    p.add_argument("--no-smooth", action="store_true", help="no chunk ensembling or slew limit (A/B runs only)")
    p.add_argument("--kl-target", type=float, default=KL_TARGET, metavar="KL",
                   help=f"RL's learning rate follows the policy's KL toward this (default {KL_TARGET}; 0: fixed rate {LR})")
    p.add_argument("--smoothness-weight", type=float, default=1.0, metavar="W",
                   help="scales RL's CAPS smoothness loss on the residual (0: off, as before 2026-11-24; A/B runs)")
    p.add_argument("--std-max", type=float, default=1.0, metavar="S",
                   help="upper bound of the residual's exploration std, Gaussian units x RES rad (default 1.0; 2026-12-02)")
    p.add_argument("--reference", choices=REFERENCES, default="raw",
                   help="what is imitated and scored: the twin's raw T2 answers, or local/twin_clean.py's cleaned transform of them")
    p.add_argument("--video-weight", type=float, default=W_VID,
                   help=f"RL reward weight of the video reprojection term (default {W_VID}; 0: off, still measured)")
    p.add_argument("--gpus", type=int, default=1,
                   help="GPUs for the GPU sim (--sim gpu): the --worlds split over cuda:0..N-1, one policy and PPO update on cuda:0")
    p.add_argument("--randomize", action="store_true",
                   help="domain randomization of the RL training episodes (DR); the evaluation stays nominal")
    p.add_argument("--tag", action="append", default=[], metavar="TEXT",
                   help="a label for this run in its provenance and the runs' ledger (repeatable), e.g. 'demo-starts 0.5'")
    p.add_argument("--demo-starts", type=float, default=0.0, metavar="F",
                   help="demo-state starts (DemoStart): this share of the drawn RL training episodes starts from a state of the "
                        "reference replayed on the GPU while it holds its object (grasp to release); 0: off; --sim gpu only")
    p.add_argument("--synth", type=int, default=0, metavar="N",
                   help="N MimicGen-style synthetic variants per real training-split pick-and-place instance (default 0: none)")
    p.add_argument("--synth-weight", type=float, default=0.5, metavar="W", help="BC weight (and RL reset share factor) of the synthetic demos")
    p.add_argument("--synth-seed", type=int, default=0, help="seed of the synthetic variants and their cache key, apart from "
                                                             "--seed (default 0), so a loop's rounds reuse them")
    p.add_argument("--synth-focus", metavar="JSON", help='instances to oversample: a JSON list (or a file holding one) of instance ids '
                                                         'and {"run": r, "steps": [first, last]} ranges')
    args = p.parse_args(argv)
    args.argv = list(argv) if argv is not None else sys.argv[1:]
    if args.synth < 0 or args.synth_weight < 0 or args.smoothness_weight < 0 or args.kl_target < 0:
        p.error("--synth, --synth-weight, --smoothness-weight and --kl-target must be >= 0")
    SMOOTH_W, KL_TARGET = args.smoothness_weight, args.kl_target
    if not 0.05 < args.std_max <= 1.0:
        p.error("--std-max must be in (0.05, 1.0]")
    STD_RANGE = (0.05, args.std_max)
    NET.clear()
    NET.update(PROFILES[args.profile])
    if args.widen < 1 or (args.widen > 1 and not args.init_from) or (args.init_from and args.resume):
        p.error("--widen needs --init-from (W >= 1), and --init-from and --resume exclude each other")
    if args.init_from:  # the parent's sizes, then --widen
        import torch

        net0 = torch.load(Path(args.init_from) / "bc.pt", map_location="cpu", weights_only=False).get("net") or PROFILES["default"]
        NET.update(net0)
        NET.update(bc_hidden=net0["bc_hidden"] * args.widen, ac_hidden=net0["ac_hidden"] * args.widen)
        args.init_net = dict(net0)
    args.worlds = args.worlds or NET["worlds"]
    if not 0 < args.minutes <= MAX_MINUTES:
        p.error(f"--minutes must be in (0, {MAX_MINUTES:.0f}]")
    status = Status(args.status)
    status("running", 1, "Starting", "bc" if args.stage != "rl" else "rl")
    try:
        summary = run(args, status)
    except Exception as error:  # noqa: BLE001  a readable error for the job's status, the trace for its log
        traceback.print_exc()
        message = f"{type(error).__name__}: {error}"[:300]
        kind = {"error_kind": "resume_refused"} if isinstance(error, ResumeRefused) else {}
        status("error", status.fields.get("progress", 0), message, status.fields.get("stage"), **kind)
        print(json.dumps({"ok": False, "error": message, **kind}))
        ledger(Path(args.out), {"event": "failed", "error": message, "tags": list(args.tag or [])})
        return 1
    status("complete", 100, f"Trained in {summary['minutes']} min on the {summary['device']}: see metrics.json", "rl" if args.stage != "bc" else "bc")
    ledger(Path(args.out), {"event": "end", "tags": list(args.tag or []), "minutes": summary.get("minutes"),
                            "headline": summary.get("headline"), "resumed_from": summary.get("resumed_from")})
    print(json.dumps(summary, default=_jsonable))
    return 0


SIM_GPU_PYTHON = Path(os.environ.get("AUGUR_PYTHON_SIM_GPU", "/mnt/models/sim-gpu-venv/bin/python"))


def gpu_sim_ready() -> bool:
    try:
        import mujoco_warp  # noqa: F401
        import warp

        return warp.is_cuda_available()
    except Exception:  # noqa: BLE001
        return False


def ensure_sim_python() -> None:
    """The GPU simulator (MuJoCo Warp) lives in its own venv (SIM_GPU_PYTHON, kept apart from the server's): unless
    --sim cpu, the script re-runs itself once with that Python when this one lacks it."""
    pre = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    pre.add_argument("--sim", default="auto")
    pre.add_argument("--device", default="cpu")
    known, _ = pre.parse_known_args(sys.argv[1:])
    gpu_run = known.device == "cuda" and known.sim != "cpu"  # a CPU run stays on the server venv's MuJoCo
    if not gpu_run or os.environ.get("AUGUR_SIM_REEXEC") or not SIM_GPU_PYTHON.is_file():
        return
    try:
        import mujoco_warp  # noqa: F401
    except Exception:  # noqa: BLE001
        os.environ["AUGUR_SIM_REEXEC"] = "1"
        os.execv(str(SIM_GPU_PYTHON), [str(SIM_GPU_PYTHON), *sys.argv])


def ensure_gl() -> None:
    """MuJoCo's offscreen renderer through EGL: GL_DIR must be on LD_LIBRARY_PATH when the process starts (the dynamic
    linker reads it once), so the script re-runs itself once with it set."""
    if GL_DIR.is_dir() and not os.environ.get("MUJOCO_GL"):
        os.environ.update(MUJOCO_GL="egl", PYOPENGL_PLATFORM="egl", LP_NUM_THREADS=os.environ.get("LP_NUM_THREADS", "4"),
                          LD_LIBRARY_PATH=":".join(x for x in (str(GL_DIR), os.environ.get("LD_LIBRARY_PATH")) if x))
        os.execv(sys.executable, [sys.executable, *sys.argv])


if __name__ == "__main__":
    ensure_sim_python()
    ensure_gl()
    sys.exit(main())
