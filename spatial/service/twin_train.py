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
then; the twin gives both for any demo. It outputs the next CHUNK joint targets (action chunking as ACT does) and
re-plans every step; the target sent is ACT's temporal ensemble of every chunk covering that step (ENSEMBLE_K), then held
within a per-joint slew limit of the last target (SLEW_MARGIN x the reference's own p99 step), in training rollouts,
evaluation and the video alike (Smoother; saved as "smoothing" in bc.pt and rl.pt; --no-smooth for A/B runs).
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
KIND_WEIGHT = {"estimated": 1.0, "interpolated": 0.3}
BRANCH_RAD, SETTLE_STEPS, OTHER_W, MIN_SEEN = 0.6, 12, 0.3, 0.3
BLOCK_S, VAL_EVERY, VAL_FIRST = 15.0, 5, 2
CHUNK, FUTURE, NOISE, NOISE_COPIES = 8, (1, 2, 4, 8), (0.05, 0.10), 4
# reward
W_POSE, W_KP, SIG_Q, SIG_P = 0.3, 0.5, 0.2, 0.04
W_REACH, W_HOLD, W_CARRY, W_PLACE, DROP_PENALTY = 0.1, 0.3, 0.2, 0.5, 2.0
SIG_REACH, SIG_CARRY = 0.05, 0.10
C_RATE, C_LIMIT, C_SELF = 2.0, 1.0, 0.1
TERM_M, DROP_M, REST_MPS, UPRIGHT_COS, MOVED_M, RACK_LEAD = 0.25, 0.08, 0.05, math.cos(math.radians(45)), 0.05, 5
# episodes
LEAD, TAIL, TRACK_STEPS, CHAIN_GAP_S, CHAIN_AFTER = 12, 25, 100, 10.0, 0.5
# PPO
RES = {"shoulder": 0.05, "elbow": 0.05, "wrist": 0.20, "finger": 0.15}
INIT_STD, GAMMA, LAM, CLIP, LR, EPOCHS, MINIBATCH, ENVS_PER_WORKER, ROLLOUT = 0.5, 0.98, 0.95, 0.2, 3e-4, 4, 512, 4, 64
# Network and batch sizes (--profile): "default" is the laptop recipe; "rental" is opt-in for a rented data-centre GPU
# (wider, deeper nets, bigger PPO minibatches and one more epoch, 4096 worlds unless --worlds). Saved as "net" in bc.pt,
# rl.pt and checkpoint.pt and in metrics.json settings. ponytail: rental sizes picked for an H200, not tuned.
PROFILES = {"default": dict(bc_hidden=512, bc_layers=2, ac_hidden=256, ac_layers=2, ppo_epochs=EPOCHS, mb_div=16, bc_batch=256, worlds=512),
            "rental": dict(bc_hidden=1024, bc_layers=3, ac_hidden=512, ac_layers=3, ppo_epochs=5, mb_div=8, bc_batch=512, worlds=4096)}
NET = dict(PROFILES["default"])  # main() sets it from --profile
# Stand-ins (no object asset): every cup-like item one cylinder, both pans one disc with a handle (robot metres, kg).
CUP = dict(radius=(0.02, 0.045), half=0.05, mass=0.3)  # radius: half the demo's grip aperture at the grasp, within these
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
FLIP_RAD = 0.005  # jitter metrics: a direction flip counts when both steps move the joint more than this (rad)
NINFO = 31  # step info: per side (arm err, finger err, palm m, tips m, scored) x2, selfcol, phase, grip, inside,
#            released, resting, upright, dropped, lift, reward, instance, side, sim unstable, per side (approach deg,
#            closing deg) x2, per side palm flagged x2, per side video reprojection px x2 (-1: no measured landmarks)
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
DR = {"object_xy_m": 0.02, "object_yaw_deg": 10.0, "cup_radius_scale": (0.9, 1.1), "object_mass_scale": (0.7, 1.3),
      "friction_scale": (0.7, 1.3), "gain_scale": (0.85, 1.15), "trunk_m": 0.01,
      "obs_q_rad": 0.01, "obs_qd_rad_s": 0.1, "obs_keypoint_m": 0.005}
DR_FIELDS = ("body_pos", "body_mass", "body_subtreemass", "body_inertia", "geom_size", "geom_aabb", "geom_rbound",
             "geom_friction", "actuator_gainprm", "actuator_biasprm")  # the model fields a draw sets (MuJoCo Warp batches each)
# --synth (make_synthetic): how far a variant moves the object's start and the target (robot metres, uniform per axis,
# and a turn about the vertical); a --synth-focus instance gets SYNTH_FOCUS_X x the variants; a variant whose IK misses
# its moved hand keypoints by more than SYNTH_IK_M anywhere is not generated. ponytail: ranges picked, not tuned.
SYNTH = {"object_xy_m": 0.03, "object_yaw_deg": 15.0, "target_xy_m": 0.03, "target_yaw_deg": 15.0}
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
        hand_px=hand_px, own_px=own_px, w_vid=W_VID,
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


def video_terms(ref, t, kp) -> tuple[np.ndarray, np.ndarray]:
    """The video term for n robots at grid steps t (n,) with keypoints kp (n, 2 NK, 3), sim frame: (reward (n,),
    px (n, 2): per side the confidence-weighted mean pixel error of its matched keypoints, -1 where the picture has no
    measured landmarks of that hand). TwinEnv.step and twin_gpu.GpuVecEnv.step both call this."""
    n = len(t)
    if ref.lens is None or ref.w_vid is None:
        return np.zeros(n), np.full((n, 2), -1.0)
    pts = kp.reshape(n, 2, NK, 3)[:, :, 1:]  # PALM, the two bases, the five tips: VID_LM's order
    pc = np.einsum("nij,nskj->nski", ref.cam_A[t], pts) + ref.cam_b[t][:, None, None]
    lens = ref.lens if getattr(ref, "lens_k", None) is None else (ref.lens_k[t][:, None, None], ref.lens_d[t][:, None, None])
    e = np.linalg.norm(project(pc, *lens) - ref.uv[t], axis=-1)
    e = np.minimum(np.nan_to_num(e, nan=VID_CAP_PX), VID_CAP_PX)  # behind the camera: the cap
    c = ref.uvc[t]
    cs = c.sum(-1)
    valid = cs > 0
    px = np.where(valid, (c * e).sum(-1) / np.maximum(cs, 1e-9), -1.0)
    kern = (c / (1 + (e / (SIG_VID * ref.hand_px[t][..., None])) ** 2)).sum(-1) / np.maximum(cs, 1e-9)
    r = ref.w_vid * (kern * valid).sum(1) / np.maximum(valid.sum(1), 1)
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
    # segments: pick-and-place steps weigh 1, the rest OTHER_W; held-out blocks widened to whole segments
    pick_place = [tuple(x) for x in ((segments or {}).get("primitives") or {}).get("pick_place_segments_s") or []]
    spans = [(step_at(ref, a_s), step_at(ref, b_s)) for a_s, b_s in pick_place]
    if pick_place:
        mult = np.full(K, OTHER_W)
        for a_s, b_s in pick_place:
            mult[step_at(ref, a_s):step_at(ref, b_s) + 1] = 1.0
        ref.w *= mult[:, None]
    block = int(round(BLOCK_S / DT))
    val = np.zeros(K, bool)
    for b in range(VAL_FIRST, -(-K // block), VAL_EVERY):
        lo0, hi0 = b * block, min((b + 1) * block, K)
        lo, hi = lo0, hi0
        for a, e in spans:  # a pick-and-place segment overlapping the block goes with it whole (half-open, no cascade)
            if a < hi0 and e > lo0:
                lo, hi = min(lo, a), max(hi, e)
        val[lo:hi] = True
    ref.val = val
    ref.scored = ref.w[:, [0, NS]] > 0
    set_slew(ref)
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


def set_slew(ref) -> None:
    """The slew limit: per joint, the reference's own p99 step on scored training steps (both ends scored, one run),
    with margin."""
    step_ok = (ref.scored[1:] & ref.scored[:-1] & ~ref.val[1:, None] & (ref.last[1:] == ref.last[:-1])[:, None])[:, np.repeat([0, 1], NS)]
    dq = np.abs(np.diff(ref.q, axis=0))
    p99 = np.array([np.percentile(dq[step_ok[:, i], i], 99) if step_ok[:, i].any() else 0.0 for i in range(NJ)])
    ref.slew, ref.ensemble_k = np.maximum(SLEW_MARGIN * p99, SLEW_MIN), ENSEMBLE_K
    ref.provenance["policy_smoothing"] = {
        "ensemble_k": ENSEMBLE_K, "slew_margin": SLEW_MARGIN, "slew_min_rad_per_step": SLEW_MIN,
        "reference_p99_step_rad": {s: [round(float(x), 4) for x in p99[NS * j:NS * j + 7]] for j, s in enumerate(SIDES)},
        "slew_rad_per_step": {s: {"arm": [round(float(x), 4) for x in ref.slew[NS * j:NS * j + 7]],
                                  "fingers_max": round(float(ref.slew[NS * j + 7:NS * j + NS].max()), 4)} for j, s in enumerate(SIDES)},
        "arm_order": list(ARM_JOINTS), "control_hz": FPS,
        "use": "BC chunks temporally ensembled (ACT), residual added, then each target held within slew of the last one; "
               "the same in training rollouts, evaluation and the video"}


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
    px_raw, px_ref = (video_terms(ref, has, kp_[has])[1] for kp_ in (ref.raw_kp, ref.kp))
    px_raw = np.where(ref.seen[has], px_raw, -1.0)  # the twin's own answers only, not the gap filling
    ref.video_reference = {
        what: {s_: video_stats(px[ref.val[has] == (s_ == "val")]) for s_ in ("train", "val")}
        for what, px in (("twin_answers", px_raw), ("reference_low_passed", px_ref),
                         ("twin_3d_hand", np.where(np.isfinite(ref.own_px[has]), ref.own_px[has], -1.0)))}
    ref.video_reference["what"] = (
        "kinematic, no sim: the matched robot keypoints at the twin's raw joint answers (twin_answers) and at the "
        "low-passed, gap-filled reference (reference_low_passed), and the twin's own 3D hand landmarks (twin_3d_hand: "
        "the lift's floor), projected through the same estimated camera onto the picture's measured 2D landmarks; "
        "per hand-step confidence-weighted mean px, every picture with that hand's landmarks")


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
             "cam_b", "uv", "uvc", "hand_px", "own_px", "qd", "kp", "raw_kp", "label_err", "pen", "track_w", "val", "scored")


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
                j.uvc[s:s + r.K] = 0.0
    j.stretches = [(int(x + s), int(y + s), v) for r, s in zip(refs, start) for x, y, v in r.stretches]
    j.instances = []
    for n, (r, s) in enumerate(zip(refs, start)):
        for inst in r.instances:
            i = dict(inst, run=n, **{k: int(inst[k] + s) for k in ("a", "b", "kg", "kr", "appear", "end")})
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
                "task_segments.json beside it where present, else none (runs[].segments); --segments and --objects are "
                "single-twin only",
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
            pick = lambda lo, hi: lo + int(np.argmin(speed[lo:hi] + 1e2 * (grip[lo:hi] > np.median(grip[lo:hi]))))  # noqa: E731
            kg, kr = a + pick(g0, g1), a + pick(g1, r1)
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
                            appear=max(int(a) - LEAD, 0), end=min(int(b) + TAIL, ref.K - 1), val=bool(ref.val[a:b].any())))
    for i, inst in enumerate(out):
        inst["id"] = i
    return out


def _flat(v) -> np.ndarray:
    v = np.array([v[0], v[1], 0.0])
    n = np.linalg.norm(v)
    return v / n if n > 1e-6 else np.array([1.0, 0.0, 0.0])


# ---- the sim -----------------------------------------------------------------------------------------------
def build_sim(objects_dir=None, instances=()) -> SimpleNamespace:
    """The T2 upper body with Wuji hands, a drawn sink, and per pick-and-place instance its object (an asset from
    objects_dir whose name shares a word with the instance's, else a stand-in), support, rack floor and target."""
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
    slots = []

    def supports(name, half_xy, rack):
        pick = world.add_body(name=f"pick_{name}", mocap=True, pos=[-5, 0, -2])
        pick.add_geom(type=box, pos=[0, 0, -0.01], size=[*half_xy, 0.01], rgba=[0.5, 0.5, 0.52, 1], **holds)
        place = world.add_body(name=f"place_{name}", mocap=True, pos=[-5, 0, -2])
        place.add_geom(type=box, pos=[0, 0, -0.01], size=[*rack, 0.01], rgba=[0.3, 0.32, 0.36, 0.6], **holds)
        for i in range(5):  # a rack's wires, drawn
            o = (i - 2) / 2 * 0.9
            place.add_geom(type=box, pos=[o * rack[0], 0, 0.004], size=[0.003, rack[1], 0.004], rgba=[0.8, 0.82, 0.85, 1], **drawn)
            place.add_geom(type=box, pos=[0, o * rack[1], 0.004], size=[rack[0], 0.003, 0.004], rgba=[0.8, 0.82, 0.85, 1], **drawn)
        target = world.add_body(name=f"target_{name}", mocap=True, pos=[-5, 0, -2])
        target.add_geom(type=box, pos=[0, 0, 0.15], size=[*rack, 0.15], rgba=[0.2, 0.8, 0.3, 0.12], **drawn)

    assets, assets_note = [], None
    if objects_dir:
        try:
            assets = read_manifest(Path(objects_dir))
        except Exception as error:  # noqa: BLE001  a broken objects folder leaves the stand-ins
            assets_note = f"objects not used ({type(error).__name__}: {error})"[:300]
    for inst in instances:  # one object per instance, so a chain of two has both
        name, n = f"i{inst['id']}", len(slots)
        rack, support = (0.2, 0.2), (0.25, 0.25)  # a rack, and a sink floor or counter: a nudged item stays on it
        asset = next((a for a in assets if set(inst["name"].lower().split()) & set(a["name"].lower().split())), None)
        if asset:
            try:
                body = attach_asset(spec, asset["mjcf"], name, [0.0, 40.0 + 2 * n, 0.3])
                supports(name, support, rack)
                slots.append(dict(name=name, kind=inst["kind"], standin=False, label=asset["name"], body_name=body, mjcf=str(asset["mjcf"]),
                                  grasp_local=None, bottom=None, reach_off=0.0, support=support, rack=rack))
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
        slots.append(dict(name=name, kind=inst["kind"], standin=True, label=f"stand-in {inst['kind']} for the {inst['name']}",
                          support=support, rack=rack, **info))
    m = spec.compile()
    return index_sim(m, slots, assets_note)


def read_manifest(folder: Path) -> list[dict]:
    """A twin_objects job's holdable objects: manifest.json objects[] with files["asset.xml"] (relative to the folder).
    ponytail: its props (sink basin, racks) are not used yet; the drawn sink and the rack floors stand in."""
    manifest = json.loads((folder / "manifest.json").read_text())
    entries = manifest.get("objects", []) if isinstance(manifest, dict) else manifest
    out = []
    for e in entries:
        rel = (e.get("files") or {}).get("asset.xml") or e.get("mjcf")
        if rel and (folder / rel).is_file():
            out.append({"name": str(e.get("name") or ""), "mjcf": folder / rel})
    return out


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
        if s["grasp_local"] is None:  # an asset: its colliding geoms' box in its own frame (at the identity pose)
            lo, hi = _aabb(m, d, s)
            s["grasp_local"], s["bottom"] = (lo + hi) / 2, float((hi[2] - lo[2]) / 2)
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


def _aabb(m, d, slot) -> tuple[np.ndarray, np.ndarray]:
    body = slot["body"]
    rot, pos = d.xmat[body].reshape(3, 3), d.xpos[body]
    pts = []
    for g in np.flatnonzero(slot["geoms"]):
        r = d.geom_xmat[g].reshape(3, 3)
        c = d.geom_xpos[g] + r @ m.geom_aabb[g, :3]
        for corner in np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]) * m.geom_aabb[g, 3:]:
            pts.append(rot.T @ (c + r @ corner - pos))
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
        self.t, self.end = int(start), int(min(start + length, ref.last[start]))
        self.a_prev = ref.q[start].copy()
        self.plan, self.placed, self.inst, self.dropped = [ref.instances[i] for i in plan], set(), None, False
        self._appear()
        mj.mj_forward(m, d)
        return self.observe()

    def _appear(self):
        for n_, inst in enumerate(self.plan):
            if inst["id"] in self.placed or inst["appear"] > self.t:
                continue
            s, d = self.sim.slots[inst["slot"]], self.d
            pick, yaw = inst["pick"], math.atan2(inst["u_pick"][1], inst["u_pick"][0]) if s["reach_off"] else 0.0
            if self.dr is not None:  # --randomize: this episode's start offset (x, y, yaw)
                off = self.dr["object"][n_]
                pick, yaw = pick + [off[0], off[1], 0.0], yaw + off[2]
            rot = _yaw(yaw)
            body = pick - rot @ s["grasp_local"]
            foot = pick + rot @ [s["reach_off"], 0, 0]
            d.qpos[s["qadr"]:s["qadr"] + 7] = [*body, math.cos(yaw / 2), 0, 0, math.sin(yaw / 2)]
            d.qvel[s["dadr"]:s["dadr"] + 6] = 0
            d.mocap_pos[s["mocap"]["pick"]] = [foot[0], foot[1], pick[2] - s["bottom"]]
            rot_p = _yaw(math.atan2(inst["u_place"][1], inst["u_place"][0]))
            centre = inst["place"] + rot_p @ [s["reach_off"], 0, 0]
            floor = inst["place"][2] - s["bottom"] - 0.005
            d.mocap_pos[s["mocap"]["target"]] = [centre[0], centre[1], floor]  # drawn only; the rack floor comes near the release
            if self.t < inst["kg"] - 2 and self._blocked(s):  # the hand is where the object goes: try again next step
                d.qpos[s["qadr"]:s["qadr"] + 7] = [*s["park"], 1, 0, 0, 0]
                continue
            self.mj.mj_fwdPosition(self.m, d)  # positions of the object just placed, for this step's observation
            self.inst = dict(inst, centre=np.array([centre[0], centre[1], floor + 0.1]), floor=floor, half=np.array(s["rack"]),
                             drop_z=min(inst["pick"][2] - s["bottom"], floor) - DROP_M, start_z=float(body[2]),
                             start=d.xpos[s["body"]].copy(), rack_at=np.array([centre[0], centre[1], floor]), rack_on=False, slot=s)
            self.placed.add(inst["id"])
        inst = self.inst
        if inst is not None and not inst["rack_on"] and self.t >= inst["kr"] - RACK_LEAD:
            # The rack floor appears only near the release: earlier it could cut through the object still waiting on its
            # support when the demo let go close to where it picked up.
            self.d.mocap_pos[inst["slot"]["mocap"]["place"]] = inst["rack_at"]
            inst["rack_on"] = True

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
        out[11:14] = d.xmat[body].reshape(3, 3)[:, 2]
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
        a = np.clip(a_raw, sim.lo, sim.hi)
        d.ctrl[sim.act] = a
        bad = int(d.warning[mj.mjtWarning.mjWARN_BADQACC].number)
        try:
            for _ in range(SUBSTEPS):
                mj.mj_step(m, d)
            unstable = int(d.warning[mj.mjtWarning.mjWARN_BADQACC].number) > bad  # MuJoCo reset the data itself
        except mj.FatalError:
            unstable = True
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
            up = abs(rot[2, 2]) >= UPRIGHT_COS or inst["kind"] == "pan"
            moved = float(np.linalg.norm(d.xpos[body][:2] - inst["start"][:2])) >= MOVED_M  # an object never carried is not placed
            inside = moved and bool(np.all(np.abs(pos[:2] - inst["centre"][:2]) <= inst["half"]) and inst["floor"] - 0.02 <= pos[2] <= inst["floor"] + 0.3)
            resting = float(np.linalg.norm(d.qvel[inst["slot"]["dadr"]:inst["slot"]["dadr"] + 3])) < REST_MPS
            if phase == 1:  # to the grasp point (the body origin: a pan's handle)
                r += W_REACH * math.exp(-float(np.sum((kp[[NK * inst["side"] + g for g in GRASP]].mean(axis=0) - d.xpos[body]) ** 2)) / SIG_REACH ** 2)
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
        done = t >= self.end or (self.terminate and (palm_off > TERM_M or self.dropped))
        return self.observe(), r, done, info


def _yaw(a: float) -> np.ndarray:
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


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
        self.n = workers * ENVS_PER_WORKER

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
        """Base observation -> the next CHUNK joint targets; normalisation inside (from the training split)."""

        def __init__(self, obs_mu, obs_sd, act_mu, act_sd, net=None):
            super().__init__()
            net = net or NET
            self.net = mlp(NB, NJ * CHUNK, net["bc_hidden"], depth=net["bc_layers"])
            for k, v in dict(obs_mu=obs_mu, obs_sd=obs_sd, act_mu=act_mu, act_sd=act_sd).items():
                self.register_buffer(k, torch.as_tensor(np.asarray(v), dtype=torch.float32))

        def forward(self, obs):  # normalised chunk (B, CHUNK, NJ)
            return self.net((obs[:, :NB] - self.obs_mu) / self.obs_sd).view(-1, CHUNK, NJ)

        def act(self, obs):  # the first target, in radians
            return self(obs)[:, 0] * self.act_sd + self.act_mu

        def chunk(self, obs):  # all CHUNK targets, in radians (B, CHUNK, NJ)
            return self(obs) * self.act_sd + self.act_mu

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


def train_bc(data, seconds: float, seed: int, device: str, status=None, epochs_max: int = 200):
    """Weighted L1 on normalised targets; AdamW; the epoch with the lowest held-out loss kept. -> (policy, curve).
    data["synthetic"] (--synth) is trained on with the real training split; normalisation and the held-out loss stay real."""
    torch, BC, _ = _nets()
    torch.manual_seed(seed)
    if not len(data["train"][0]):
        raise ValueError("no scored training steps for BC (every hand unseen, out of reach or held out?)")
    X, Y, W = data["train"]
    w_any = W.reshape(-1, NJ) > 0
    yf = Y.reshape(-1, NJ)
    act_mu = np.array([yf[w_any[:, j], j].mean() if w_any[:, j].any() else 0.0 for j in range(NJ)])
    act_sd = np.array([max(yf[w_any[:, j], j].std(), 0.05) if w_any[:, j].any() else 1.0 for j in range(NJ)])
    policy = BC(X.mean(0), X.std(0) + 1e-3, act_mu, act_sd).to(device)
    T = lambda a: torch.as_tensor(a, device=device)  # noqa: E731
    sets = {k: (T(x), (T(y) - policy.act_mu) / policy.act_sd, T(w)) for k, (x, y, w) in data.items() if len(x)}
    n_real = len(X)
    if "synthetic" in sets:  # --synth: in the training batches (after the real rows), weighted through their sample weights
        sets["train"] = tuple(torch.cat(p) for p in zip(sets["train"], sets.pop("synthetic")))
    opt = torch.optim.AdamW(policy.parameters(), lr=1e-3, weight_decay=1e-4)

    def loss_of(x, y, w):
        return (w * (policy(x) - y).abs()).sum() / w.sum().clamp(min=1e-6)

    curve, best, started, epoch = [], (math.inf, None), time.monotonic(), 0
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
    residual, then the slew limit |target - last target| <= ref.slew (None: off). `fresh` envs start over from their
    joints. The same object type drives training rollouts, the evaluation and the video."""

    def __init__(self, ref):
        self.k, self.slew, self.lo, self.hi, self.s = ref.ensemble_k, ref.slew, ref.lo, ref.hi, None

    def __call__(self, chunk, residual, q, fresh):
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
        a = base + residual
        if self.slew is not None:
            a = self.prev + np.clip(a - self.prev, -self.slew, self.slew)
        self.prev = np.clip(a, self.lo, self.hi)  # what the env applies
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
            return smooth(chunk, 0.0, obs[:, :NJ], fresh)
        out["bc"] = bc_act
    if ac is not None:
        res = torch.as_tensor(np.array([RES[part(n)] for n in NAMES]), dtype=torch.float32, device=device)
        smooth_rl = Smoother(ref)

        def rl_act(obs, t, fresh):
            with torch.no_grad():
                o = torch.as_tensor(obs, device=device)
                chunk, residual = bc.chunk(o).cpu().numpy(), (res * ac(o)[0]).cpu().numpy()
            return smooth_rl(chunk, residual, obs[:, :NJ], fresh)
        out["rl"] = rl_act
    return out


def evaluate(vec, ref, act) -> dict:
    """Tracking over every stretch (no objects), train and held-out apart, and each pick-and-place instance. A GPU env
    evaluates on its own small batch (vec.eval_vec): stepping all its training worlds for a few dozen episodes is waste."""
    vec = getattr(vec, "eval_vec", None) or vec
    pieces = []
    for a, b, v in ref.stretches:
        for s in range(a, b - 1, 375):
            pieces.append(((s, min(375, b - 1 - s), []), v))
    track = run_episodes(vec, [p[0] for p in pieces], act)
    out = {split: tracking_metrics([x for x, (_, v) in zip(track, pieces) if v == (split == "val")], ref.scale) for split in ("train", "val")}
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
    w = np.where(k <= kg, ease((k - s) / max(kg - 4 - s, 1)), np.where(k < kr, 1.0, 1 - ease((k - kr - 3) / max(e - kr - 3, 1))))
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
    arr["q_raw"][:], arr["label_err"][:], arr["own_px"][:], arr["uvc"][:] = np.nan, np.nan, np.nan, 0.0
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
        dict(w["inst"], id=len(ref.instances) + n, **{k: int(w["inst"][k] - w["s"] + st) for k in ("a", "b", "kg", "kr", "appear", "end")})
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


SYNTH_CACHE_VERSION = 1  # bump when synth_window / finish_window / the replay check change what a variant is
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
                                                       "aperture", "a", "b", "kg", "kr", "appear", "end") if k in inst},
                         "lens_rows": hasattr(ref, "lens_k"),
                         "slot": {k: slot.get(k) for k in ("name", "label", "standin", "size_m", "mjcf")},
                         "object_files": files_sha(Path(slot["mjcf"]).parent) if slot.get("mjcf") else None,
                         "robot_mjcf": files_sha(rs.ROBOTS_DIR / MJCF), "cup": CUP, "pan": PAN,
                         "synth": SYNTH, "ik": [SYNTH_IK_M, IK_ITERS, IK_DAMP], "gains": GAINS, "dt": [PHYS_DT, FPS],
                         "finger": [FINGER_ARMATURE, FINGER_DAMPING], "mask": [PEN_M, MASK_TRACK_W],
                         "success": [DROP_M, REST_MPS, UPRIGHT_COS, MOVED_M, RACK_LEAD, LEAD, TAIL, OBJECT_BIT],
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
        ac.load_state_dict(init["ac"])
        opt.load_state_dict(init["opt"])
        it0, steps0 = int(init["iterations"]), int(init["env_steps"])
    res = torch.as_tensor(np.array([RES[part(n)] for n in NAMES]), dtype=torch.float32, device=device)
    phase = None
    curve, started, it, steps = [], time.monotonic(), 0, 0
    last_save = started
    obs, smooth = None, Smoother(ref)  # the same smoothing the evaluation applies
    while it < iterations_max and time.monotonic() - started < seconds:
        want = "chain" if ref.instances and (resumed_chain or time.monotonic() - started > CHAIN_AFTER * seconds) else "primitive"
        if want != phase:
            phase = want
            vec.config({"primitive": 0.6, "chain": 0.0} if phase == "primitive" else {"primitive": 0.35, "chain": 0.35}, True)
            obs, _ = vec.reset()
            fresh = np.ones(len(obs), bool)
            if it == 0 and not init:
                ac.update_norm(torch.as_tensor(obs, device=device))
        buf = {k: [] for k in ("o", "u", "logp", "v", "r", "done")}
        infos = []
        for _ in range(ROLLOUT):
            o = torch.as_tensor(obs, device=device)
            with torch.no_grad():
                chunk = bc.chunk(o).cpu().numpy()
                mu, std, v = ac(o)
                u = mu + std * torch.randn_like(mu)
                logp = Normal(mu, std).log_prob(u).sum(-1)
            action = smooth(chunk, (res * u).cpu().numpy(), obs[:, :NJ], fresh)
            obs, r, done, info, _ = vec.step(action)
            fresh = done.astype(bool)  # auto reset: these envs observe a new episode now
            for k, x in zip(buf, (o, u, logp, v, torch.as_tensor(r, dtype=torch.float32, device=device),
                                  torch.as_tensor(done, dtype=torch.float32, device=device))):
                buf[k].append(x)
            infos.append(info)
        with torch.no_grad():
            last_v = ac(torch.as_tensor(obs, device=device))[2]
        O, U, LP, V = (torch.stack(buf[k]) for k in ("o", "u", "logp", "v"))
        R, D = torch.stack(buf["r"]) * 0.1, torch.stack(buf["done"])
        adv, gae = torch.zeros_like(R), torch.zeros_like(last_v)
        for k in reversed(range(ROLLOUT)):
            nxt = last_v if k == ROLLOUT - 1 else V[k + 1]
            delta = R[k] + GAMMA * nxt * (1 - D[k]) - V[k]
            gae = delta + GAMMA * LAM * (1 - D[k]) * gae
            adv[k] = gae
        ret = adv + V
        O, U, LP, adv, ret = (x.reshape(-1, *x.shape[2:]) for x in (O, U, LP, adv, ret))
        adv = (adv - adv.mean()) / (adv.std() + 1e-8)
        for _ in range(NET["ppo_epochs"]):
            perm = torch.randperm(len(O), device=device)
            mb = max(MINIBATCH, len(O) // NET["mb_div"])  # thousands of GPU worlds: bigger minibatches (16 updates an epoch, not 4)
            for s in range(0, len(O), mb):
                i = perm[s:s + mb]
                mu, std, v = ac(O[i])
                ratio = (Normal(mu, std).log_prob(U[i]).sum(-1) - LP[i]).exp()
                loss = -torch.min(ratio * adv[i], ratio.clamp(1 - CLIP, 1 + CLIP) * adv[i]).mean() + 0.5 * (v - ret[i]).pow(2).mean()
                opt.zero_grad()
                loss.backward()
                torch.nn.utils.clip_grad_norm_(ac.parameters(), 1.0)
                opt.step()
        ac.update_norm(O)  # after the update: the ratios above compare like with like
        it += 1
        steps += ROLLOUT * vec.n
        info = np.concatenate(infos)
        scored = np.concatenate([info[info[:, 5 * j + 4] > 0][:, 5 * j:5 * j + 4] for j in range(2)])
        hold = info[info[:, 11] == 2]
        es = [info[info[:, 5 * j + 4] > 0][:, [23 + 2 * j, 24 + 2 * j, 27 + j]] for j in range(2)]
        es = [e[~np.isnan(e[:, :2]).any(axis=1)] for e in es]
        ok = [np.max(e[:, :2], axis=1) <= PALM_OK_DEG for e in es]
        fl = [e[:, 2] > 0 for e in es]
        ok, fl = np.concatenate(ok), np.concatenate(fl)
        curve.append({"iteration": it0 + it, "env_steps": steps0 + steps, "phase": phase, "s": round(time.monotonic() - started, 1),
                      "palm_axes_ok_share": round(float(ok.mean()), 4) if len(ok) else None,
                      "palm_axes_ok_share_flagged": round(float(ok[fl].mean()), 4) if fl.any() else None,
                      "mean_reward": round(float(info[:, 19].mean()), 4),
                      "tracking_error_m": round(float(scored[:, 3].mean()) * ref.scale, 4) if len(scored) else None,
                      "palm_error_m": round(float(scored[:, 2].mean()) * ref.scale, 4) if len(scored) else None,
                      "joint_error_rad": round(float(scored[:, :2].mean()), 4) if len(scored) else None,
                      "video_reprojection_px_p50": video_stats(info[:, 29:31]).get("p50"),
                      "grip_share_while_holding": round(float(hold[:, 12].mean()), 3) if len(hold) else None,
                      "action_std": round(ac.log_std.exp().mean().item(), 3)})
        if status and it % 10 == 0:
            c = curve[-1]
            status(f"RL iteration {it0 + it} ({phase}): reward {c['mean_reward']:.3f}, fingertips {c['tracking_error_m']} m off, "
                   f"palm axes ok {c['palm_axes_ok_share']}")
        if save and time.monotonic() - last_save > CKPT_EVERY_S:
            save(ac, opt, it0 + it, steps0 + steps, curve, phase)
            last_save = time.monotonic()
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
    progress = lambda: min(99.0, 100.0 * (time.monotonic() - t0) / budget)  # noqa: E731
    say = lambda msg, stage=None: status("running", progress(), msg, stage)  # noqa: E731
    say("Reading the worker twin")
    twins = [Path(x) for x in (args.twin if isinstance(args.twin, (list, tuple)) else [args.twin])]
    if len(twins) > 1 and (args.segments or args.objects):
        raise ValueError("--segments and --objects are for one twin; with several, each twin's own task_segments.json beside it is used")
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
    seg_note = [str(sp) if s else None for s, sp in zip(seg_list, seg_paths)] if len(refs) > 1 else (str(seg_paths[0]) if seg_list[0] else None)
    if args.no_smooth:  # for A/B runs: the newest chunk's first target, no slew limit (the masking stays)
        ref.ensemble_k = ref.slew = None
        ref.provenance["policy_smoothing"]["applied"] = False
    if ref.instances:
        sim = build_sim(args.objects, ref.instances)  # the same robot plus an object per instance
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

        say(f"Starting {args.worlds} GPU simulations (MuJoCo Warp)")
        vec = twin_gpu.GpuVecEnv(sim, train_ref, args.worlds, args.seed + lineage, randomize=randomize)
        n_eval = sum(-(-(b - 1 - a) // 375) for a, b, _ in ref.stretches) + len(ref.instances)
        vec.eval_vec = twin_gpu.GpuVecEnv(sim, ref, max(8, min(n_eval, args.worlds)), args.seed + lineage)
        gap_specs = [(i["appear"], min(i["end"] - i["appear"], 150), [i["id"]]) for i in ref.instances][:8] \
            + [(a, 150, []) for a, b, _ in ref.stretches if b - a > 160][:4]
        say("Measuring the GPU simulator against the CPU one on the same actions")
        gap = twin_gpu.sim_gap(sim, ref, twin_gpu.GpuVecEnv(sim, ref, max(len(gap_specs), 1), args.seed), gap_specs, ref.scale)
        ref.provenance["sim"] = {"backend": "gpu", "engine": f"MuJoCo Warp {twin_gpu.mjw_version()} on "
                                 f"{warp.get_device('cuda:0').name} (mujoco {mujoco.__version__})", "worlds": args.worlds,
                                 "gap_vs_cpu": gap, "note": sim_note}
    else:
        import mujoco

        vec = VecEnv(sim, train_ref, args.workers, args.seed + lineage, randomize=randomize)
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
    prov = dict(ref.provenance, seed=args.seed, segments=seg_note,
                robot_mjcf=f"{rs.ROBOTS_DIR / MJCF} (BSD-3-Clause, BoosterRobotics/booster_assets)",
                objects=[{"slot": s["name"], "label": s["label"], "standin": s["standin"], **({"mjcf": s["mjcf"]} if s.get("mjcf") else {}),
                          **({"size_m": s["size_m"]} if s.get("size_m") else {})} for s in sim.slots],
                objects_note=sim.assets_note or ("stand-ins: no --objects folder" if not args.objects else None),
                trunk_pos_m=sim.trunk_pos, workers=args.workers, envs=vec.n, tool="spatial/service/twin_train.py",
                video_sim="the CPU reference simulator replays the policy for the video, whatever trained it")
    if getattr(args, "randomize", False):
        prov["randomize"] = {"ranges": dict(DR), "fields": list(DR_FIELDS),
                             "what": "per RL training episode the trainer draws (never the evaluation, the video or sim_gap)"}
    if synth is not None:
        prov["synthetic_demos"] = {k: synth.block[k] for k in ("per_instance_asked", "weight", "asked", "generated", "kept", "focus", "ranges")}
    parent = Path(args.resume) if args.resume else None
    prior, training = None, {"resumed_from": None, "lineage": [], "normalisation": None, "backends": [args.sim_backend]}
    key = split_key(ref, args)
    prov["split_key"] = key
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
                                   lambda m: status("running", 100 * (time.monotonic() - t0) / budget, m, "bc"))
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
                rl = parent_curve + [dict(c, run=out.name) for c in rl_curve]
                torch.save({"schema": SCHEMA, "kind": "rl_checkpoint", "ac": ac_.state_dict(), "opt": opt_.state_dict(),
                            "iterations": iterations, "env_steps": env_steps, "rl_minutes": minutes0 + (time.monotonic() - started) / 60,
                            "phase": phase, "obs": NO, "joints": NAMES, "residual_rad": dict(RES), "split": key, "twin": ref.provenance["twin"],
                            "lineage": training["lineage"], "backends": training["backends"], "curve": rl, "net": dict(NET), "saved_at": time.strftime("%Y-%m-%dT%H:%M:%S")}, out / ".checkpoint.pt.tmp")
                os.replace(out / ".checkpoint.pt.tmp", out / "checkpoint.pt")
                (out / "curve.json").write_text(json.dumps({"bc": curve["bc"], "rl": rl}, default=_jsonable), newline="\n")

            ac, curve["rl"], opt, (iterations, env_steps), phase = train_rl(
                vec, ref, bc, seconds, args.seed + len(training["lineage"]), device,
                lambda m: status("running", 100 * (time.monotonic() - t0) / budget, m, "rl"), init=prior, save=save)
            save(ac, opt, iterations, env_steps, curve["rl"], phase)
            timing["rl_s"] = round(time.monotonic() - started, 1)
            training.update(this_run={"rl_minutes": round(timing["rl_s"] / 60, 2), "iterations": len(curve["rl"]),
                                      "env_steps": env_steps - int((prior or {}).get("env_steps") or 0)},
                            cumulative={"rl_minutes": round(minutes0 + timing["rl_s"] / 60, 2), "iterations": iterations, "env_steps": env_steps})
            curve["rl"] = parent_curve + [dict(c, run=out.name) for c in curve["rl"]]  # the learning curve across runs, oldest first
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
                   "objects are stand-ins unless --objects; support, rack and sink positions come from where the demo's hand grasped "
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
                     "reward": {"w_pose": W_POSE, "w_kp": W_KP, "sig_q_rad": SIG_Q, "sig_p_m": SIG_P, "w_reach": W_REACH,
                                "w_hold": W_HOLD, "w_carry": W_CARRY, "w_place": W_PLACE, "drop_penalty": DROP_PENALTY,
                                "c_rate": C_RATE, "c_limit": C_LIMIT, "c_self": C_SELF, "mask_track_w": MASK_TRACK_W,
                                "w_video": ref.w_vid, "sig_video_hand_share": SIG_VID, "video_ok_px": VID_OK_PX},
                     "jitter": {"flip_rad": FLIP_RAD, "what": "arm joints, scored steps, closed loop: speed from each 25 Hz "
                                "step's joint change; jerk its third difference; a flip = consecutive steps moving one joint "
                                "opposite ways, both over flip_rad; headline.reference_jitter: the reference itself"},
                     "smoothing": smoothing(ref),
                     "ppo": {"gamma": GAMMA, "lambda": LAM, "clip": CLIP, "lr": LR, "epochs": NET["ppo_epochs"],
                             "minibatch": f"max({MINIBATCH}, batch / {NET['mb_div']})", "rollout": ROLLOUT, "init_std": INIT_STD},
                     "profile": getattr(args, "profile", "default"), "net": dict(NET), "worlds": getattr(args, "worlds", None),
                     **({"randomize": dict(DR)} if getattr(args, "randomize", False) else {})},
        "provenance": prov,
    }
    (out / "metrics.json").write_text(json.dumps(result, indent=1, default=_jsonable), newline="\n")
    (out / "curve.json").write_text(json.dumps(curve, default=_jsonable), newline="\n")
    return {"ok": True, "out": str(out), "task": result["task"], "device": device, "minutes": round(timing["total_s"] / 60, 1),
            "resumed_from": training["resumed_from"], "cumulative": training.get("cumulative"),
            "headline": headline, "video": (video or {}).get("file"), "metrics": "metrics.json", "curve": "curve.json"}


def smoothing(ref) -> dict:
    """What a deployment must apply around the networks to act as they were trained and measured (Smoother)."""
    return {"on": ref.ensemble_k is not None or ref.slew is not None, "ensemble_k": ref.ensemble_k, "chunk": CHUNK,
            "slew_rad_per_step": None if ref.slew is None else [round(float(x), 5) for x in ref.slew], "joints": "NAMES order",
            "control_hz": FPS}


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
    bc = BC(np.zeros(NB), np.ones(NB), np.zeros(NJ), np.ones(NJ), ck.get("net") or PROFILES["default"]).to(device)  # its own sizes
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
    return {"val_steps_sha": hashlib.sha256(np.flatnonzero(ref.val).astype(np.int64).tobytes()).hexdigest()[:16],
            "segments": one([str(s.resolve()) if s.is_file() else None for s in segs]),
            "segments_sha": one([digest(s if s.is_file() else None) for s in segs]),
            "objects": str(Path(args.objects).resolve()) if args.objects else None, "objects_sha": digest(args.objects),
            "palm_w_flagged": PALM_W_FLAGGED, "twin": one([str(p.resolve()) for p in paths]), "twin_sha": twin_sha(ref),
            # the target itself: a raw-reference run cannot be continued on the cleaned one or back
            **({"reference": ref.provenance["reference"].get("transform", "raw")} if ref.reference != "raw" else {}),
            # the action dynamics and the scored set: a run trained under other smoothing or masking cannot be continued
            "smoothing": {"on": ref.slew is not None, "ensemble_k": ref.ensemble_k, "pen_m": PEN_M},
            # the reward: a run trained with another video weight (or before the video term: None) cannot be continued
            "w_video": ref.w_vid if ref.lens is not None else None, "sig_video": SIG_VID if ref.lens is not None else None,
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
    p.add_argument("--reference", choices=REFERENCES, default="raw",
                   help="what is imitated and scored: the twin's raw T2 answers, or local/twin_clean.py's cleaned transform of them")
    p.add_argument("--video-weight", type=float, default=W_VID,
                   help=f"RL reward weight of the video reprojection term (default {W_VID}; 0: off, still measured)")
    p.add_argument("--randomize", action="store_true",
                   help="domain randomization of the RL training episodes (DR); the evaluation stays nominal")
    p.add_argument("--synth", type=int, default=0, metavar="N",
                   help="N MimicGen-style synthetic variants per real training-split pick-and-place instance (default 0: none)")
    p.add_argument("--synth-weight", type=float, default=0.5, metavar="W", help="BC weight (and RL reset share factor) of the synthetic demos")
    p.add_argument("--synth-seed", type=int, default=0, help="seed of the synthetic variants and their cache key, apart from "
                                                             "--seed (default 0), so a loop's rounds reuse them")
    p.add_argument("--synth-focus", metavar="JSON", help='instances to oversample: a JSON list (or a file holding one) of instance ids '
                                                         'and {"run": r, "steps": [first, last]} ranges')
    args = p.parse_args(argv)
    if args.synth < 0 or args.synth_weight < 0:
        p.error("--synth and --synth-weight must be >= 0")
    NET.clear()
    NET.update(PROFILES[args.profile])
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
        return 1
    status("complete", 100, f"Trained in {summary['minutes']} min on the {summary['device']}: see metrics.json", "rl" if args.stage != "bc" else "bc")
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
