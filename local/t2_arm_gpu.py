"""Batched (PyTorch, GPU when it can) solve of the worker twin's Booster T2 arms: every sample of a side at once, in
place of worker_twin.T2Arms.reach / reach_gripper called sample by sample. Opt-in: worker_twin.py --arm-solver gpu.

    solve(arms, requests) -> (answers, info)

requests: one dict per hand, in time order, with what reach / reach_gripper get: side, t (s), lean (rad), yaw (rad,
the torso follow's, arms.yaw at that sample), target_w (worker metres: the palm point, or the gripper's grasp point),
axes_w (3x3, columns X, Y palmar / closing, Z distal / approach), and human (worker joint name -> worker position) for
the hand, open_0_1 for the gripper. Optional: source (tracked / interpolated / predicted: only tracked answers fit
the learned posture prior), off_picture (true: hand_tracks found the hand's 2D wrist off the picture; a soft target,
OFFPIC_W) and forearm ({normal_w, side_w, eye_w}: the forearm's plane through the camera where the picture shows it,
worker_twin's forearm_cue). answers: reach's / reach_gripper's fields, measured on the CPU by
T2Arms itself.

Method (per side and end effector, all samples at once):
1. Forward kinematics of the arm chain (trunk -> wrist roll link -> palm / grasp site) and of each Wuji finger, read
   from the same MuJoCo models T2Arms loads (test_t2_arm_gpu.py: within 1 mm of MuJoCo).
2. Candidates: robot_task.Task.solve_arm's damped least squares (palm point, distal axis, palmar axis signed for the
   hand / either way for the gripper, joint limits) from the standing, mid-range and elbow-out starts plus random ones,
   each then nudged onto the target by position-only DLS (as T2Arms._point); and the same DLS with the orientation at
   ORIENT_W, not nudged.
3. A path through the candidates over time (Viterbi): per sample _score (REACH_DEG_PER_CM per cm of miss plus the
   larger axis error; clear of the body CLEAR_DEG_PER_MM per mm of overlap, else a large constant plus PEN_DEG_PER_MM
   per mm: the arm misses rather than bury itself) plus the posture prior (_posture: the elbow's swivel, raised or
   extended upper arm, twists, joint limits, the forearm seen; after the rounds also a prior learned from this
   capture's own confident answers); plus T2_STEP_DEG_PER_RAD per rad of step, BRANCH_DEG_PER_RAD2 per joint step
   beyond BRANCH_FREE_RAD and STEP_JUMP_DEG for a step over 1 rad, between samples <= T2_PREV_S apart, and the first
   two, fading, across a gap up to GAP_KEEP_S; across any gap up to GAP_BRANCH_S a branch-change cost (swivel and
   twists, _gap_branch). Off-picture samples' target terms weigh OFFPIC_W. Then each sample is re-solved from its
   neighbours' choice, across gaps up to GAP_BRANCH_S too (nudge only, and full DLS; off the picture also the
   neighbours' choices as they are) and the path chosen again, ROUNDS (+ 1, under the learned prior) times. A sample whose answer is still over
   SELF_OVERLAP_OK_M inside the body then gets two candidates pushed out of it (_unbury: Adam with the overlap
   estimate at W_UNBURY) and the path is chosen once more. "Clear of the body" is MuJoCo's own contact check on the
   CPU (body_penetration: the whole arm with the fingers as step 5 solved them, or the gripper at its opening; not
   T2Arms._overlap's elbow-out, fingers-open check) for every candidate within reach, every pushed-out one and every
   chosen and refined answer; the approximation below only ranks the other candidates that miss anyway.
   target_inside_body: some candidate reached the target but every one that did was buried, and the answer does not
   reach clear of the body (downstream: mask it).
4. Trajectory refinement (Adam, projected onto the joint limits): palm point, both axes, joint steps between samples
   <= ARM_RUN_GAP_S apart (not across an IK branch change, > ARM_BRANCH_RAD), and the limb's overlap with the body
   (the elbow, forearm and hand's collision shapes as points against the rest of the robot's shapes as boxes,
   cylinders and the floor: an approximation, agreeing with MuJoCo on about half of the poses MuJoCo finds over 1 cm,
   so it steers the gradient only), and the posture prior at REFINE_PER_DEG. A sample keeps the refined answer where
   it alone is clear of the body (MuJoCo), else where it scores better than the path's on the path's own measure and
   is clear when the path's was; and no refined answer makes a step over 1 rad that the path does not.
5. Fingers (solved before the arm: they depend only on the worker's hand): each finger's damped least squares (T2Arms._finger_dls's targets and damping) from the open, curled and
   (second pass) previous sample's answer, chosen as T2Arms.fingers does.
6. Every answer posed and measured on the CPU by T2Arms.repose (MuJoCo: miss, axis errors, contact overlap, link
   poses); fingertip misses on the hand model; body_penetration_m (the whole arm and hand as posed, as twin_train's
   replay counts it).

Not modelled: the other arm moving (it stands at rest in every overlap; both arms posed together on dishes cec72231,
arm against arm was 1.5 % of the right hand's answers over 1 cm, the body 21.6 %). The overlap estimate is the limb's
surface points against the MJCF's own collision shapes (the trunk's is a box), not capsules: exact for the trunk.

The answers are offline and acausal: each sample's depends on later samples (the path and the smoothing term).

GPU sharing (device_slot): the exclusive flock on AUGUR_GPU_LOCK (else LOCAL_STORAGE_ROOT/.gpu.lock, else
/data/.gpu.lock; never created here) with no lock-less GPU job running or queued (local/cpu_worker.exclusive_jobs, which
asks the server at AUGUR_URL), held through steps 2-5 (including their MuJoCo checks of candidates within reach, on the
CPU), not through preparation or step 6. CUDA memory is capped at VRAM_CAP_BYTES; the process's CUDA context (a few
hundred MB outside that cap) stays until it exits. Without CUDA, fcntl or the lock file, or without the slot within
GPU_WAIT_S (env AUGUR_ARM_GPU_WAIT_S), it runs on the CPU with torch on CPU_THREADS threads; a CUDA failure (out of
memory under the cap) re-runs it there. info.device says which and why.
"""
from __future__ import annotations

import contextlib
import math
import os
import time
from pathlib import Path

import numpy as np
import torch

import worker_twin as wt

SEED_RANDOM = 12  # random starts per sample, beside standing, mid-range and both elbow-out ones
DLS_ITERS, NUDGE_ITERS, FINGER_ITERS = 40, 60, wt.FINGER_ITERS
ROUNDS = 2  # neighbour re-solve + path rounds
# Extra path cost of a step over 1 rad (summary.t2.joint_step_rad.over_1_rad_share): just under an unreached sample's,
# so the arm jumps to keep reaching clear of the body, or for a large axis gain held over many samples, not otherwise.
# On the 40 s slice, 60 / 300 / 1000: steps over 1 rad 3.2 / 2.7-2.9 / 2.2 % (all hands, before smooth_arms).
STEP_JUMP_DEG = 900.0
UNREACHED = 1000.0  # path cost of an answer more than SELF_OVERLAP_OK_M inside the body (plus PEN_DEG_PER_MM per mm)
# Visual fidelity (the twin is drawn over the worker's own hand in first person): every answer scores REACH_DEG_PER_CM
# per cm of palm-point miss (worker cm) plus its larger palm-axis error (deg): 1 cm of miss = 10 deg of turn (chosen
# 2026-11-20 for first-person overlays, where a palm turned 30 deg shows more than one 2 cm off). Before, an answer
# within T2_REACH_OK_M (2 cm) beat any that missed, whatever its axes. The refinement weighs them alike (both quadratic:
# 1 cm = 10 deg on one axis) with REFINE_STEEP x (miss beyond 1.5 cm / 1 cm)^2 on top (10 before), and keeps its answer
# where it scores better on this.
REACH_DEG_PER_CM, REFINE_STEEP = 10.0, 1.0
# With misses scored, candidates up to MUJOCO_CHECK_M (worker m) off compete: MuJoCo checks their overlap (it was those
# within T2_REACH_OK_M), and the picks are settled until all are MuJoCo's (3 passes before).
MUJOCO_CHECK_M, SETTLE_MAX = 0.10, 20
# Candidates: from every start, robot_task's DLS (position + 0.3 x orientation) nudged onto the point, and the same DLS
# with ORIENT_W x orientation, not nudged (the palm turned right, the point a little off).
ORIENT_W = 1.0
# Path cost per mm of the limb inside the robot's body (MuJoCo's overlap, worker mm). Beyond reach clear of the body,
# PEN_DEG_PER_MM against 1 per mm of miss: the arm misses the target rather than bury itself (a 1 cm burial costs as
# much as a 1 m miss). Among answers that reach clear (overlap <= SELF_OVERLAP_OK_M), CLEAR_DEG_PER_MM: a light push
# off the body. On dishes cec72231 before 2026-11-20 the path traded overlap 1:1 with miss: 20 % of the right hand's
# answers buried over 1 cm (twin_train replay: 22 %).
PEN_DEG_PER_MM, CLEAR_DEG_PER_MM = 100.0, 2.0
ADAM_ITERS, ADAM_LR = 150, 0.01
W_SMOOTH, SMOOTH_RAD = 1.0, 0.1  # joint step cost: W_SMOOTH x (step / SMOOTH_RAD)^2 per pair
W_OVERLAP, OVERLAP_MARGIN_M = 1.0, 0.003
# Unburying a path answer still inside the body: Adam on palm point, axes and the overlap estimate at W_UNBURY with
# UNBURY_MARGIN_M (worker m), from the answer and from it with the elbow swung out; MuJoCo checks every result.
UNBURY_ITERS, W_UNBURY, UNBURY_MARGIN_M = 200, 100.0, 0.005
FINAL_NUDGE_ITERS = 20
# Human posture prior (_posture; deg-equivalent, added to the path's cost beside the axis error, and to the refinement
# at REFINE_PER_DEG). The egocentric camera never sees the elbow, so the arm's redundancy (the elbow's swivel about the
# shoulder-wrist line) is set here, not by the target:
# - swivel: W_SWIVEL x (1 - cos(swivel - target swivel)) / 2 x (the elbow's offset from the line / the upper arm): the
#   elbow down, SWIVEL_OUT_DEG out from straight down (chosen: the low elbow of human reaching; not measured here), or
#   the learned swivel below; nothing for a straight arm;
# - the upper arm more than ELEV_DEG above horizontal, or more than BACK_DEG behind the trunk (RULA's raised and
#   extended upper arm, McAtamney & Corlett 1993): up to W_ELEV each, linear;
# - the twist joints (TWIST: upper arm j2, forearm j4) off mid-range: W_TWIST x (offset / half range)^2 each, as far
#   as the learned prior is thin;
# - within LIMIT_MARGIN of either end of a joint's range: W_LIMIT x (depth into the margin / margin)^2 per joint;
# - where the picture shows the forearm (request "forearm": its plane through the camera, forearm_cue): up to W_CUE,
#   (elbow's angle off that plane / CUE_SD_DEG)^2, 4 more on the wrong side of the wrist, capped at 9.
# A pose with every term at its worst costs ~150; natural ones a few. In the refinement the worst is worth ~0.25 of the
# loss, a 5 mm miss: a few mm of reach outweigh posture. The weights are chosen, not fitted.
W_SWIVEL, SWIVEL_OUT_DEG, W_ELEV, ELEV_DEG, BACK_DEG = 15.0, 20.0, 15.0, 10.0, 40.0
W_TWIST, TWIST, W_LIMIT, LIMIT_MARGIN, W_CUE, CUE_SD_DEG = 3.0, [2, 4], 5.0, 0.15, 20.0, 10.0
LIMIT_J = [0, 1, 2, 3, 4]  # the limit barrier's joints at W_LIMIT
# The wrist (j5 yaw, j6 roll) has its own barrier, W_LIMIT_WRIST in the same margin (2026-11-20: the dishes twin's right
# wrist sat within 5 % of a stop on 44 % / 59 % of tracked hands, its targets close to the body; the user chose a
# barrier over moving the targets). Light, so the palm's axes still win. Measured on that twin's 3276 right answers
# (within 5 % of a stop j5 / j6; axes within 20 deg; axis error p90): 0: 46 / 65 %, 61.5 %, 83 deg; 2: 42 / 54 %, 61.5 %,
# 83; 5: 37 / 50 %, 61.4 %, 83; 10: 32 / 43 %, 61.4 %, 89 (reach within 2 cm 88 % in all).
WRIST_LIMIT_J, W_LIMIT_WRIST = [5, 6], 5.0
REFINE_PER_DEG = 1.0 / 600.0
# Learned prior ("trained off the video"): after the path rounds, the swivel is regressed (cos, sin; least squares) on
# where the target is from the shoulder (trunk frame, in arm lengths), and the means and sds (at least LEARN_SD_MIN) of
# LEARN_J (j0 shoulder pitch, j2, j4) taken, over this capture's own confident answers (the right's pooled with the left's
# mirrored, MIRROR_*): tracked (request "source") and not off the picture,
# reaching clear of the body, axes within 15 deg, no step over ARM_BRANCH_RAD next to it, the elbow bent (offset
# >= LEARN_BEND of the upper arm). Its swivel replaces SWIVEL_OUT_DEG and its joint terms (W_JOINT x min(z^2, 9) / 9
# each) the twist terms by alpha = fitted / LEARN_FULL_N (at most 1), none below LEARN_MIN_N, and none where the target
# lies beyond LEARN_FAR_SD (Mahalanobis) of the fitted ones. Per capture only; info.per_side.*.posture_prior says which
# samples fitted it. ponytail: the confident answers come from this solver with the hand-picked prior, so it sharpens
# the capture's own habits; it is not independent evidence of the elbow (the forearm cue is).
LEARN_J, LEARN_SD_MIN, LEARN_BEND, W_JOINT = [0, 2, 4], 0.15, 0.3, 6.0
# The worker's own elbow (2026-11-23, user: the third-person robot does not move 1:1 with the worker): where the request
# carries the worker's arm ("worker_arm": shoulder, elbow, wrist, worker frame; worker_twin's mentra_arm elbow), the
# target swivel is that arm's own swivel (the elbow's turn about the shoulder-wrist line: arm-length free) at
# W_WORKER_SWIVEL in place of W_SWIVEL's hand-picked or learned one, unless the worker's arm is nearly straight
# (bend under WORKER_BEND_MIN of the upper arm: no swivel). On 1cda6d04 the robot's upper arm pointed 47 deg (left) and
# 58 deg (right) off the worker's (p50), its elbow ~20 cm from the worker's. ponytail: weight chosen, not fitted.
# Review fixes (same day): the worker's elbow here is mentra_arm's estimate (forearm along the hand: elbow_source
# hand_direction), not a measurement, so it weighs W_WORKER_SWIVEL_EST, used only on tracked on-picture hands without a
# forearm cue (the measured cue keeps W_CUE); a 2D-measured elbow (measured_2d) weighs W_WORKER_SWIVEL. The worker's
# elbow DIRECTION off the line is transferred (projected off the robot's own shoulder-wrist line), not the swivel angle,
# which flips near a vertical arm where the two lines differ by a few cm.
# EST 100 (40 in a test build cut the gain: upper arm vs worker p50 left 32 -> 42, right 48 -> 56 deg on 1cda6d04 w17 -> w18;
# the user wants the third-person robot to move 1:1 with the worker as shown).
W_WORKER_SWIVEL, W_WORKER_SWIVEL_EST, WORKER_BEND_MIN = 120.0, 100.0, 0.2
LEARN_MIN_N, LEARN_FULL_N, LEARN_FAR_SD = 30, 300, 3.0
# Path transitions: T2_STEP_DEG_PER_RAD per rad of step, plus BRANCH_DEG_PER_RAD2 x JOINT_W x (step beyond
# BRANCH_FREE_RAD)^2 per joint (a branch change: the shoulder pitch, upper arm and forearm twists weigh double), plus
# STEP_JUMP_DEG over 1 rad, between samples <= T2_PREV_S apart. Across a gap up to GAP_KEEP_S the same without the
# jump term, times exp(-(gap - T2_PREV_S) / GAP_TAU_S): the branch carries across a hand unseen for a moment.
BRANCH_DEG_PER_RAD2, BRANCH_FREE_RAD, GAP_KEEP_S, GAP_TAU_S = 150.0, 0.3, 3.0, 1.5
JOINT_W = np.array([2.0, 1.0, 2.0, 1.0, 2.0, 1.0, 1.0])
# Branch continuity across gaps (2026-11-20: the dishes twin's large palm arcs across gaps came from the two ends of a gap
# chosen on different IK branches; the transition above fades to nothing by GAP_KEEP_S). Across any gap up to
# GAP_BRANCH_S between two samples (not linked), W_GAP_BRANCH x (1 - cos(swivel change)) / 2 plus, per twist joint
# (TWIST), W_GAP_TWIST x min(((change - GAP_TWIST_FREE_RAD) / 1 rad)^2, 1): both ends of a gap share the elbow's side and
# the twists' branch where a candidate allows it, the hand's move across the gap itself free. The rounds also re-solve
# each gap end from the other end's choice, so such a candidate exists where the arm can reach that way.
W_GAP_BRANCH, W_GAP_TWIST, GAP_BRANCH_S, GAP_TWIST_FREE_RAD = 60.0, 30.0, 20.0, 0.5
# Off the picture (request "off_picture": hand_tracks marks a tracked hand whose 2D wrist is off the picture; its depth
# and wrist are a guess, and on the dishes twin 865 of 2653 right tracked hands were, jamming the right arm at its joint
# limits): its target terms (miss and axis error) weigh OFFPIC_W in the path and the refinement (the body's never), it
# is not fitted by the learned prior, and the path may hold the arm where a neighbour's choice left it (that answer, not
# nudged onto the target, is a candidate there).
OFFPIC_W = 0.1
# Idle swing (2026-11-23): the shoulder and elbow (IDLE_JOINTS) moving more than the hand's own move explains costs
# W_IDLE_DEG_PER_RAD per rad beyond IDLE_RAD_PER_M x the target's move (robot metres) plus IDLE_FREE_RAD, between linked
# samples. A spread-out branch change otherwise cost only the per-rad step: on the dishes twin 1cda6d04 at 4.2-4.9 s the
# right hand stayed within 4 cm while the arm swung 2.3 rad at the shoulder to match a guessed palm angle (the hand just
# below the picture). The wrist joints stay free: the palm may turn. ponytail: weights chosen, not fitted.
# IDLE_RAD_PER_M 12 (review: a radial reach needs ~7-20 rad/m summed over joints 0-3 on the T2's 0.218 / 0.212 m links);
# the hand's move is measured in the arm base's frame (the trunk moves per sample).
W_IDLE_DEG_PER_RAD, IDLE_RAD_PER_M, IDLE_FREE_RAD, IDLE_JOINTS = 250.0, 12.0, 0.02, [0, 1, 2, 3]
# The right arm's learned prior also from the left's confident answers, mirrored (2026-11-20: the left fitted 3079
# samples, the right 1219; the user wants the right to move like the left). MIRROR_SIGN: right q = MIRROR_SIGN x left q
# is the mirror image in the trunk's sagittal plane (measured: 0 m error on elbow, wrist and palm site over 200 random
# poses; test_t2_arm_gpu.py checks it), the target's lateral axis negated, the swivel unchanged (signed outward per
# side). Each mirrored sample weighs MIRROR_W of one of the right's own.
MIRROR_SIGN, MIRROR_INTO, MIRROR_W = np.array([1.0, -1.0, 1.0, -1.0, 1.0, -1.0, -1.0]), "right", 1.0
# Trunk solve (trunk(); 2026-11-23): the T2's trunk turn (yaw) and forward lean per record, chosen so both hands can
# reach their targets with the palm's own axes. Where the worker's hand sits beyond the T2's arm or inside its elbow's
# fold, the arm otherwise keeps the palm point and bends the wrist 50-90 deg off (the "twisted arm"); on the dishes twin
# 1cda6d04 trying trunks per sample cut the wrist's miss on such samples from 22 to 6 cm (right) and 27 to 13 cm (left).
# Grid: yaw every TRUNK_YAW_STEP_DEG within +-TRUNK_YAW_MAX_DEG, lean every TRUNK_LEAN_STEP_DEG from 0 to
# TRUNK_LEAN_MAX_DEG (within the waist's pitch range). Per state and hand: robot_task's DLS at ORIENT_W from the standing
# and mid-range starts, each also elbow-out, scored by _score (the overlap from the estimate, not MuJoCo). Prior about the
# caller's trunk (worker_twin: the worker's own trunk turn and lean, estimate_leans; the torso follow's lean until
# 2026-11-23), W_TRUNK x:
# (yaw off it / TRUNK_YAW_SD_DEG)^2, the lean's distance from it (TRUNK_LEAN_UP_SD_DEG above, TRUNK_LEAN_DOWN_SD_DEG
# below)^2: the trunk leaves it only where the hands gain (2026-11-23: a prior about yaw 0 and the worker's lean lost the
# follow's lean, and the left hand's axes, p90 16 -> 21 deg);
# in time a random walk (TRUNK_YAW_RATE_DEG, TRUNK_LEAN_RATE_DEG per sqrt(s), Viterbi), then a Gaussian of
# TRUNK_SMOOTH_S over the chosen grid states so the trunk moves smoothly. Chosen, not fitted.
TRUNK_YAW_MAX_DEG, TRUNK_YAW_STEP_DEG, TRUNK_LEAN_MAX_DEG, TRUNK_LEAN_STEP_DEG = 40.0, 10.0, 42.0, 7.0
W_TRUNK, TRUNK_YAW_SD_DEG, TRUNK_LEAN_UP_SD_DEG, TRUNK_LEAN_DOWN_SD_DEG = 10.0, 25.0, 8.0, 8.0
# Never more than TRUNK_LEAN_OVER_MAX_DEG past the prior's lean (2026-11-23, user: the robot leaned heavily in where the
# worker did not, 32 deg against the worker's 9 at 124 s of 1cda6d04, 42 against 23 at 72 s of 224347: the prior was
# the torso follow's reach-driven lean, up sd 15). worker_twin now passes the worker's own lean as the prior.
TRUNK_LEAN_OVER_MAX_DEG = 8.0
TRUNK_YAW_RATE_DEG, TRUNK_LEAN_RATE_DEG, TRUNK_SMOOTH_S, TRUNK_ROWS = 40.0, 25.0, 0.3, 32768
GPU_WAIT_S = float(os.environ.get("AUGUR_ARM_GPU_WAIT_S", 120))  # wait this long for the GPU slot, then the CPU
CPU_THREADS = 4  # torch threads on the CPU (the fallback shares the machine with the server's jobs)
VRAM_CAP_BYTES = 2.0e9
CHUNK, GRAD_CHUNK = 1024, 256  # samples per overlap evaluation, without and with gradients (VRAM)
if wt.TWIN_PROFILE == "rental":  # opt-in (AUGUR_TWIN_PROFILE=rental, see worker_twin): a rented data-centre GPU. ponytail: not tuned
    SEED_RANDOM, DLS_ITERS, NUDGE_ITERS, ROUNDS, ADAM_ITERS, UNBURY_ITERS, FINAL_NUDGE_ITERS = 64, 100, 150, 3, 400, 500, 50
    VRAM_CAP_BYTES, CHUNK, GRAD_CHUNK = 60e9, 8192, 2048


@contextlib.contextmanager
def device_slot(want: str = "cuda", wait_s: float = GPU_WAIT_S):
    """(torch device, note). CUDA only while holding the GPU slot as local/cpu_worker.gpu_slot takes it: the exclusive
    flock on the server's lock file (never created here), with no lock-less GPU job (cpu_worker.exclusive_jobs:
    objects, panoramas, ...) running or queued. Else the CPU after wait_s."""
    if want != "cuda" or not torch.cuda.is_available():
        yield torch.device("cpu"), "cpu" if want != "cuda" else "cpu: no CUDA"
        return
    try:
        import fcntl
    except ImportError:  # not POSIX (host Windows Python): the container's jobs cannot see us, so no GPU
        yield torch.device("cpu"), "cpu: no flock on this platform (the GPU slot cannot be shared)"
        return
    import cpu_worker

    path = os.environ.get("AUGUR_GPU_LOCK") or Path(os.environ.get("LOCAL_STORAGE_ROOT") or "/data") / ".gpu.lock"
    try:
        handle = open(path, "r+")
    except OSError as error:
        yield torch.device("cpu"), f"cpu: no GPU lock file ({error})"
        return
    started = time.monotonic()
    try:
        while True:
            busy = "the lock is held"
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                busy = cpu_worker.exclusive_jobs()
                if not busy:
                    break
                fcntl.flock(handle, fcntl.LOCK_UN)
            except BlockingIOError:
                pass
            if time.monotonic() - started > wait_s:
                yield torch.device("cpu"), f"cpu: GPU slot ({path}) busy for {wait_s:.0f} s ({busy})"
                return
            time.sleep(5.0)
        try:
            torch.cuda.set_per_process_memory_fraction(min(1.0, VRAM_CAP_BYTES / torch.cuda.get_device_properties(0).total_memory))
            torch.cuda.reset_peak_memory_stats()
        except RuntimeError as error:  # no CUDA context to be had (the card full from a job outside the slot, ...)
            fcntl.flock(handle, fcntl.LOCK_UN)
            yield torch.device("cpu"), f"cpu: CUDA did not start ({str(error)[:120]})"
            return
        try:
            yield torch.device("cuda"), f"cuda (GPU slot {path}, waited {time.monotonic() - started:.0f} s)"
        finally:
            with contextlib.suppress(RuntimeError):  # after a CUDA failure these raise again: the caller re-runs on the CPU
                torch.cuda.synchronize()
                torch.cuda.empty_cache()
            fcntl.flock(handle, fcntl.LOCK_UN)
    finally:
        handle.close()


def body_penetration(arms, side: str, rounded: bool = True) -> float:
    """How deep (worker metres) `side`'s whole arm and hand, fingers or gripper as posed, is inside any other part of the
    robot (the other arm at rest included), on the end-effector model as arms.repose left it (arms.hand_d): MuJoCo's own
    contacts, pairs within the hand not counted, as twin_train's replay counts them (twin_train.penetration). Wider
    than self_overlap_m (the solver's check: elbow out, fingers open)."""
    mj, hand, hd = arms.mj, arms.hand, arms.hand_d
    sets = arms.__dict__.setdefault("_pen_sets", {})
    if side not in sets:
        root = lambda n: mj.mj_name2id(hand, mj.mjtObj.mjOBJ_BODY, f"{side}_{n}")  # noqa: E731
        under = lambda r: np.array([wt.T2Arms._under(hand, b, r) for b in range(hand.nbody)])  # noqa: E731
        sets[side] = (under(root("shoulder_pitch_link")), under(root("wrist_roll_link")))
    arm, grip = sets[side]
    mj.mj_fwdPosition(hand, hd)
    b1, b2 = hand.geom_bodyid[hd.contact.geom1[:hd.ncon]], hand.geom_bodyid[hd.contact.geom2[:hd.ncon]]
    sel = (arm[b1] | arm[b2]) & ~(grip[b1] & grip[b2]) & (b1 > 0) & (b2 > 0)  # the floor (world) is not the body
    deepest = max(0.0, -float(hd.contact.dist[:hd.ncon][sel].min())) * arms.scale if sel.any() else 0.0
    return round(deepest, 4) if rounded else deepest


def _mat(mj, quat) -> np.ndarray:
    r = np.zeros(9)
    mj.mju_quat2Mat(r, np.asarray(quat, float))
    return r.reshape(3, 3)


def _cross(a, b):
    return torch.linalg.cross(a, b, dim=-1)


class Chain:
    """Hinge chain from MuJoCo bodies (root first): body offsets, rotations, joint axes and anchors, limits."""

    def __init__(self, mj, model, bodies: list[int], dev, dtype=torch.float32):
        jnt = [int(model.body_jntadr[b]) for b in bodies]
        assert all(model.body_jntnum[b] == 1 and model.jnt_type[j] == mj.mjtJoint.mjJNT_HINGE for b, j in zip(bodies, jnt))
        t = lambda x: torch.as_tensor(np.asarray(x, float), dtype=dtype, device=dev)  # noqa: E731
        self.n, self.dev, self.dtype = len(bodies), dev, dtype
        self.pos, self.rot = t(model.body_pos[bodies]), t([_mat(mj, model.body_quat[b]) for b in bodies])
        axis = model.jnt_axis[jnt] / np.linalg.norm(model.jnt_axis[jnt], axis=1, keepdims=True)
        self.axis, self.jpos = t(axis), t(model.jnt_pos[jnt])
        k = np.zeros((len(bodies), 3, 3))
        k[:, 0, 1], k[:, 0, 2], k[:, 1, 0], k[:, 1, 2], k[:, 2, 0], k[:, 2, 1] = -axis[:, 2], axis[:, 1], axis[:, 2], -axis[:, 0], -axis[:, 1], axis[:, 0]
        self.k, self.k2 = t(k), t(k @ k)
        self.lo, self.hi = t(model.jnt_range[jnt, 0]), t(model.jnt_range[jnt, 1])
        self.eye = torch.eye(3, dtype=dtype, device=dev)

    def fk(self, r0, p0, q):
        """Per body after its joint: rotations (B,J,3,3), origins (B,J,3), joint anchors (B,J,3), world axes (B,J,3)."""
        rs, ps, an, ws = [], [], [], []
        r, p = r0, p0
        for i in range(self.n):
            p = p + torch.einsum("bij,j->bi", r, self.pos[i])
            r = r @ self.rot[i]
            s, c = torch.sin(q[:, i])[:, None, None], torch.cos(q[:, i])[:, None, None]
            rj = self.eye + s * self.k[i] + (1 - c) * self.k2[i]
            a = p + torch.einsum("bij,j->bi", r, self.jpos[i])  # the anchor stays put as the joint turns
            r = r @ rj
            p = a - torch.einsum("bij,j->bi", r, self.jpos[i])
            rs.append(r), ps.append(p), an.append(a), ws.append(torch.einsum("bij,j->bi", r, self.axis[i]))
        return torch.stack(rs, 1), torch.stack(ps, 1), torch.stack(an, 1), torch.stack(ws, 1)

    def clamp(self, q):
        return torch.maximum(torch.minimum(q, self.hi), self.lo)


class Side:
    """One side's arm (and for the hand, fingers) on `dev`: chain, site, limb points and the body's shapes."""

    def __init__(self, arms, side: str, dev):
        mj, m, hand = arms.mj, arms.task.m, arms.hand
        self.arms, self.side, self.dev = arms, side, dev
        body = lambda model, n: mj.mj_name2id(model, mj.mjtObj.mjOBJ_BODY, n)  # noqa: E731
        names = arms.joint_names[side]
        bodies, b = [], body(m, f"{side}_wrist_roll_link")
        while len(bodies) < len(names):
            bodies.insert(0, b)
            b = m.body_parentid[b]
        assert [mj.mj_id2name(m, mj.mjtObj.mjOBJ_JOINT, m.body_jntadr[x]) for x in bodies] == list(names)
        self.base, self.chain_bodies = b, bodies  # the trunk; the arm's bodies in the IK model
        self.chain = Chain(mj, m, bodies, dev)
        site = arms.site[side]
        self.site_r = torch.as_tensor(_mat(mj, m.site_quat[site]), dtype=torch.float32, device=dev)
        self.site_p = np.array(m.site_pos[site], float)
        # Limb points: the collision shapes of every body from the elbow out (T2Arms.limb), on the hand model at its
        # zero pose (as T2Arms._overlap poses it: fingers open, gripper at rest), each in its arm-chain body's frame.
        hd = mj.MjData(hand)
        mj.mj_kinematics(hand, hd)
        chain_names = [mj.mj_id2name(m, mj.mjtObj.mjOBJ_BODY, x) for x in bodies]
        in_chain = {body(hand, n): i for i, n in enumerate(chain_names)}
        limb = arms.limb[side]
        collide = [g for g in range(hand.ngeom) if hand.geom_contype[g] or hand.geom_conaffinity[g]]
        points, owner = [], []
        for g in (g for g in collide if hand.geom_bodyid[g] in limb):
            a = hand.geom_bodyid[g]
            while a not in in_chain:
                a = hand.body_parentid[a]
            local = self._points(mj, hand, g)  # geom frame
            world = local @ hd.geom_xmat[g].reshape(3, 3).T + hd.geom_xpos[g]
            points.append((world - hd.xpos[a]) @ hd.xmat[a].reshape(3, 3))
            owner += [in_chain[a]] * len(local)
        self.points = torch.as_tensor(np.vstack(points), dtype=torch.float32, device=dev)
        self.owner = torch.as_tensor(owner, device=dev)
        # The rest of the robot: every other collision shape, as T2Arms._overlap counts it (posed per sample).
        mine = {body(hand, n) for n in chain_names}  # this arm's own links move with it: never a fixed obstacle
        self.obstacles = [g for g in collide if hand.geom_bodyid[g] not in limb | mine]
        kind, cen, half = [], [], []
        for g in self.obstacles:
            t = hand.geom_type[g]
            if t == mj.mjtGeom.mjGEOM_PLANE:
                kind.append(2), cen.append([0, 0, 0]), half.append([0, 0, 0])
            elif t == mj.mjtGeom.mjGEOM_CYLINDER:
                kind.append(1), cen.append([0, 0, 0]), half.append([hand.geom_size[g][0]] * 2 + [hand.geom_size[g][1]])
            else:  # box, mesh (its bounding box in the geom frame: an over-estimate of a rounded shape)
                kind.append(0), cen.append(hand.geom_aabb[g][:3]), half.append(hand.geom_aabb[g][3:])
        t = lambda x, dt=torch.float32: torch.as_tensor(np.asarray(x), dtype=dt, device=dev)  # noqa: E731
        self.kind, self.cen, self.half = t(kind, torch.long), t(cen), t(half)
        # Posture (_posture): the shoulder (roll joint's anchor), elbow (flexion joint's) and wrist (wrist yaw's) are
        # anchors 1, 3 and 5; the upper arm's length at rest; outward is +Y of the trunk on the left, -Y on the right.
        ik = mj.MjData(m)
        mj.mj_kinematics(m, ik)
        base = self.base
        _, _, an, _ = self.chain.fk(t(ik.xmat[base].reshape(1, 3, 3)), t(ik.xpos[base][None]), t(np.asarray(arms.rest[side])[None]))
        self.upper, self.fore = float((an[0, 3] - an[0, 1]).norm()), float((an[0, 5] - an[0, 3]).norm())
        self.out_sign = 1.0 if side == "left" else -1.0

    @staticmethod
    def _points(mj, model, g) -> np.ndarray:
        """Surface points of a collision geom in its own frame: cylinder rings, box corners, a mesh's vertices
        (farthest-point subsampled: 32 for a large mesh, 4 for a finger's)."""
        t, size = model.geom_type[g], model.geom_size[g]
        if t == mj.mjtGeom.mjGEOM_CYLINDER:
            a = np.linspace(0, 2 * math.pi, 8, endpoint=False)
            ring = np.column_stack([size[0] * np.cos(a), size[0] * np.sin(a), np.zeros(8)])
            return np.vstack([ring + [0, 0, z] for z in (-size[1], 0.0, size[1])] + [[[0, 0, -size[1]], [0, 0, size[1]]]])
        if t == mj.mjtGeom.mjGEOM_MESH:
            k = model.geom_dataid[g]
            v = model.mesh_vert[model.mesh_vertadr[k]:model.mesh_vertadr[k] + model.mesh_vertnum[k]].astype(float)
            n = 32 if np.ptp(v, axis=0).max() > 0.05 else 4
            pick = [int(np.argmax(np.linalg.norm(v - v.mean(0), axis=1)))]
            d = np.linalg.norm(v - v[pick[0]], axis=1)
            while len(pick) < min(n, len(v)):
                pick.append(int(np.argmax(d)))
                d = np.minimum(d, np.linalg.norm(v - v[pick[-1]], axis=1))
            return v[pick]
        c, h = model.geom_aabb[g][:3], model.geom_aabb[g][3:]
        return c + h * np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float)

    def site(self, rs, ps, site_p):
        """Site position (B,3) and frame (B,3,3); site_p (B,3) in the wrist roll link."""
        return ps[:, -1] + torch.einsum("bij,bj->bi", rs[:, -1], site_p), rs[:, -1] @ self.site_r

    def sdf(self, rs, ps, obs_r, obs_p):
        """Signed distance (B,P,O) of each limb point from each body shape (negative: inside)."""
        x = torch.einsum("bpij,pj->bpi", rs[:, self.owner], self.points) + ps[:, self.owner]
        loc = torch.einsum("bpoi,boij->bpoj", x[:, :, None, :] - obs_p[:, None], obs_r) - self.cen
        q = loc.abs() - self.half
        box = torch.sqrt((q.clamp(min=0) ** 2).sum(-1) + 1e-12) + q.amax(-1).clamp(max=0)
        c2 = torch.stack([torch.sqrt(loc[..., 0] ** 2 + loc[..., 1] ** 2 + 1e-12) - self.half[:, 0], loc[..., 2].abs() - self.half[:, 2]], -1)
        cyl = torch.sqrt((c2.clamp(min=0) ** 2).sum(-1) + 1e-12) + c2.amax(-1).clamp(max=0)
        return torch.where(self.kind == 0, box, torch.where(self.kind == 1, cyl, loc[..., 2]))


def _swivel(s: Side, r0, an):
    """(swivel angle rad: 0 = elbow straight down from the shoulder-wrist line, + outward; the elbow's offset from the
    line (B,3); the line's two unit normals, down and out) for FK anchors an (B,J,3)."""
    sh, el, wr = an[:, 1], an[:, 3], an[:, 5]
    ax = wr - sh
    ax = ax / ax.norm(dim=-1, keepdim=True).clamp(min=1e-6)
    off = (el - sh) - ((el - sh) * ax).sum(-1, keepdim=True) * ax
    down = torch.tensor([0.0, 0.0, -1.0], device=an.device).expand_as(ax)
    ud = down - (down * ax).sum(-1, keepdim=True) * ax
    ud = ud / ud.norm(dim=-1, keepdim=True).clamp(min=1e-3)
    out = r0[:, :, 1] * s.out_sign
    uo = out - (out * ax).sum(-1, keepdim=True) * ax - (out * ud).sum(-1, keepdim=True) * ud
    uo = uo / uo.norm(dim=-1, keepdim=True).clamp(min=1e-3)
    return torch.atan2((off * uo).sum(-1), (off * ud).sum(-1)), off, ud, uo


def _posture(s: Side, q, r0, an, prior: dict, scale: float):
    """Posture cost (B,), deg-equivalent (module constants W_*), of arms q (B,J) with FK anchors an. prior: per row
    "phi" (target swivel, rad) and "alpha" (the learned prior's share), and "cue_n", "cue_s", "cue_eye", "cue_has" (the
    forearm's plane: normal, elbow side, camera, worker frame); "mu", "sd" (LEARN_J) when learned."""
    _, off, ud, uo = _swivel(s, r0, an)
    phi = prior["phi"]
    want = torch.cos(phi)[:, None] * ud + torch.sin(phi)[:, None] * uo
    if prior.get("wdir") is not None:  # the worker's elbow direction off the robot's own shoulder-wrist line
        ax = an[:, 5] - an[:, 1]
        ax = ax / ax.norm(dim=-1, keepdim=True).clamp(min=1e-6)
        wv = prior["wdir"] - (prior["wdir"] * ax).sum(-1, keepdim=True) * ax
        wn = wv.norm(dim=-1, keepdim=True)
        use = (prior["whas"] > 0)[:, None] & (wn > 0.3)
        want = torch.where(use, wv / wn.clamp(min=1e-6), want)
    w_sw = prior["sw_w"] if prior.get("sw_w") is not None else W_SWIVEL  # W_WORKER_SWIVEL where the worker's arm is known
    if prior.get("wdir") is not None and prior.get("sw_w") is not None:  # the worker's weight only where its direction is used
        w_sw = torch.where(use[:, 0], prior["sw_w"], torch.full_like(prior["sw_w"], W_SWIVEL))
    cost = w_sw * (off.norm(dim=-1) - (off * want).sum(-1)) / (2 * s.upper)
    upper = an[:, 3] - an[:, 1]
    upper = upper / upper.norm(dim=-1, keepdim=True).clamp(min=1e-6)
    rise, back = upper[:, 2], -(upper * r0[:, :, 0]).sum(-1)  # sin of the upper arm's elevation; of its reach behind
    for v, deg in ((rise, ELEV_DEG), (back, BACK_DEG)):
        lim = math.sin(math.radians(deg))
        cost = cost + W_ELEV * ((v - lim) / (1 - lim)).clamp(min=0)
    lo, hi = s.chain.lo, s.chain.hi
    margin = LIMIT_MARGIN * (hi - lo)
    deep = ((margin - torch.minimum(q - lo, hi - q)).clamp(min=0) / margin) ** 2
    cost = cost + W_LIMIT * deep[:, LIMIT_J].sum(-1) + W_LIMIT_WRIST * deep[:, WRIST_LIMIT_J].sum(-1)
    alpha = prior["alpha"]
    twist = (((q - (hi + lo) / 2) / ((hi - lo) / 2))[:, TWIST] ** 2).sum(-1)
    cost = cost + (1 - alpha) * W_TWIST * twist
    if prior.get("mu") is not None:
        z = ((q[:, LEARN_J] - prior["mu"]) / prior["sd"]) ** 2
        cost = cost + alpha * W_JOINT * (z.clamp(max=9) / 9).sum(-1)
    v = an[:, 3] * scale - prior["cue_eye"]
    off_deg = torch.rad2deg(torch.asin(((v * prior["cue_n"]).sum(-1) / v.norm(dim=-1).clamp(min=1e-6)).clamp(-1, 1)))
    wrong = (((an[:, 3] - an[:, 5]) * prior["cue_s"]).sum(-1) < 0).float()
    return cost + prior["cue_has"] * W_CUE * (((off_deg / CUE_SD_DEG) ** 2 + 4 * wrong).clamp(max=9) / 9)


def _axis_cos(frame, axes, signed: bool):
    """(cos distal/approach error, cos palmar/closing error) of site frames against the target axes (B,3,3)."""
    ca = (frame[..., 2] * axes[..., 2]).sum(-1)
    cc = (frame[..., 1] * axes[..., 1]).sum(-1)
    return ca, cc if signed else cc.abs()


def _dls(s: Side, q, r0, p0, site_p, target, axes, signed: bool, iters: int, w_rot: float = 0.3):
    """robot_task.Task.solve_arm's iteration on a batch: position + w_rot (0.3, as solve_arm) x orientation, damping 0.05,
    within limits."""
    approach, closing = axes[..., 2], axes[..., 1]
    ex = torch.tensor([1.0, 0, 0], device=q.device).expand_as(approach)
    ey = torch.tensor([0, 1.0, 0], device=q.device).expand_as(approach)
    eye6 = 0.05 ** 2 * torch.eye(6, device=q.device)
    for _ in range(iters):
        rs, ps, an, ws = s.chain.fk(r0, p0, q)
        x, f = s.site(rs, ps, site_p)
        z, y = f[..., 2], f[..., 1]
        err_r = _cross(z, approach)
        across = _cross(z, torch.where(z[:, :1].abs() < 0.9, ex, ey))
        err_r = err_r + torch.where(((z * approach).sum(-1) < 0)[:, None], across / across.norm(dim=-1, keepdim=True), torch.zeros_like(z))
        yc = (y * closing).sum(-1)
        c = closing if signed else torch.where((yc >= 0)[:, None], closing, -closing)
        err_r = err_r + _cross(y, c)
        if signed:
            turn = torch.where(((_cross(y, closing) * z).sum(-1) >= 0)[:, None], z, -z)
            err_r = err_r + torch.where((yc < 0)[:, None], turn, torch.zeros_like(z))
        jac = torch.cat([_cross(ws, x[:, None] - an), w_rot * ws], -1).transpose(1, 2)  # (B,6,J)
        e = torch.cat([target - x, w_rot * err_r], -1)
        dq = (jac.transpose(1, 2) @ torch.linalg.solve(jac @ jac.transpose(1, 2) + eye6, e[..., None]))[..., 0]
        q = s.chain.clamp(q + dq)
    rs, ps, _, _ = s.chain.fk(r0, p0, q)
    return q, (target - s.site(rs, ps, site_p)[0]).norm(dim=-1)


def _nudge(s: Side, q, r0, p0, site_p, target, iters: int = NUDGE_ITERS):
    """T2Arms._point on a batch: position-only DLS (damping 0.05), ending at the best arm seen."""
    best_q, best = q.clone(), torch.full(q.shape[:1], math.inf, device=q.device)
    eye3 = 0.05 ** 2 * torch.eye(3, device=q.device)
    for _ in range(iters):
        rs, ps, an, ws = s.chain.fk(r0, p0, q)
        x, _ = s.site(rs, ps, site_p)
        err = target - x
        n = err.norm(dim=-1)
        better = n < best
        best_q, best = torch.where(better[:, None], q, best_q), torch.where(better, n, best)
        jac = _cross(ws, x[:, None] - an).transpose(1, 2)  # (B,3,J)
        dq = (jac.transpose(1, 2) @ torch.linalg.solve(jac @ jac.transpose(1, 2) + eye3, err[..., None]))[..., 0]
        q = s.chain.clamp(q + dq)
    return best_q, best


def _unbury(s: Side, q, r0, p0, site_p, target, axes, signed, obs_r, obs_p, scale: float):
    """Arms (B,J) pushed out of the body: Adam on the palm point, both axes and the overlap estimate (Side.sdf) at
    W_UNBURY beyond UNBURY_MARGIN_M, within the joint limits. Each sample alone (no smoothing term)."""
    w_ax = 1.0 / (1.0 - math.cos(math.radians(10.0)))
    qv = q.clone().requires_grad_(True)
    opt = torch.optim.Adam([qv], lr=ADAM_LR)
    for _ in range(UNBURY_ITERS):
        opt.zero_grad()
        for a in range(0, len(q), GRAD_CHUNK):
            k = slice(a, a + GRAD_CHUNK)
            rs, ps, _, _ = s.chain.fk(r0[k], p0[k], qv[k])
            x, f = s.site(rs, ps, site_p[k])
            ca, cc = _axis_cos(f, axes[k], signed)
            pen = ((-s.sdf(rs, ps, obs_r[k], obs_p[k]) + UNBURY_MARGIN_M / scale).clamp(min=0) * scale / 0.005) ** 2
            loss = (((target[k] - x).norm(dim=-1) * scale / 0.01) ** 2).sum() + w_ax * ((1 - ca) + (1 - cc)).sum() + W_UNBURY * pen.sum()
            loss.backward()
        opt.step()
        with torch.no_grad():
            qv.copy_(s.chain.clamp(qv))
    return qv.detach()


def _measure(s: Side, q, r0, p0, site_p, target, axes, signed, obs_r, obs_p):
    """(miss m, larger axis error deg, overlap estimate m), robot metres, no grad, in chunks."""
    out = []
    with torch.no_grad():
        for a in range(0, len(q), CHUNK):
            k = slice(a, a + CHUNK)
            rs, ps, _, _ = s.chain.fk(r0[k], p0[k], q[k])
            x, f = s.site(rs, ps, site_p[k])
            ca, cc = _axis_cos(f, axes[k], signed)
            err = torch.rad2deg(torch.acos(torch.stack([ca, cc], -1).clamp(-1, 1))).amax(-1)
            ov = (-s.sdf(rs, ps, obs_r[k], obs_p[k])).clamp(min=0).flatten(1).amax(-1)
            out.append(torch.stack([(target[k] - x).norm(dim=-1), err, ov], -1))
    return torch.cat(out).cpu().numpy()


def _score(metric, scale, w=1.0) -> np.ndarray:
    """An answer's cost (deg-equivalent) from metric (...,3: miss, larger axis error, overlap; robot metres): its miss at
    REACH_DEG_PER_CM plus its axis error, both times w (the target's weight: OFFPIC_W off the picture); clear of the body
    (SELF_OVERLAP_OK_M) a light push off it at CLEAR_DEG_PER_MM per mm, else UNREACHED plus PEN_DEG_PER_MM per mm (a
    1 cm burial costs as much as a 1 m miss)."""
    miss, err, ov = metric[..., 0] * scale, metric[..., 1], metric[..., 2] * scale
    return (w * (REACH_DEG_PER_CM * 100.0 * miss + err)
            + np.where(ov <= wt.SELF_OVERLAP_OK_M, CLEAR_DEG_PER_MM * 1000.0 * ov, UNREACHED + PEN_DEG_PER_MM * 1000.0 * ov))


def _gap_branch(d, phi_a, phi_b) -> np.ndarray:
    """Branch-change cost across a gap (W_GAP_BRANCH, W_GAP_TWIST) for joint changes d (...,J) and swivels phi_a, phi_b."""
    twist = np.minimum(((np.abs(d[..., TWIST]) - GAP_TWIST_FREE_RAD).clip(min=0)) ** 2, 1.0).sum(-1)
    return W_GAP_BRANCH * (1 - np.cos(phi_b - phi_a)) / 2 + W_GAP_TWIST * twist


def _path(cand_q, metric, post, link, carry, scale, w=None, bridge=None, phi=None, hand_step=None) -> np.ndarray:
    """Viterbi over candidates (N,S,J) with metric (N,S,3) and posture cost post (N,S): per-sample index of the chosen
    candidate. link: within T2_PREV_S of the previous sample; carry: the transition's weight (1 when linked, less
    across a gap up to GAP_KEEP_S, 0 beyond: a fresh start); w (N,): the target terms' weight; bridge (N,): a gap up to
    GAP_BRANCH_S before the sample, where _gap_branch of the candidates' swivels phi (N,S; read on those rows and the
    ones before) is added; hand_step (N,): the target's move from the previous sample (robot metres), for the idle
    swing term (W_IDLE_DEG_PER_RAD) on linked steps."""
    unary = post + _score(metric, scale, 1.0 if w is None else np.asarray(w, float)[:, None])
    bridge = np.zeros(len(unary), bool) if bridge is None else bridge
    n_s = cand_q.shape[1]
    cost, back = unary[0].copy(), np.zeros((len(unary), n_s), int)
    for n in range(1, len(unary)):
        if carry[n] > 0 or bridge[n]:
            d = cand_q[n][None, :, :] - cand_q[n - 1][:, None, :]
            pair = (wt.T2_STEP_DEG_PER_RAD * np.linalg.norm(d, axis=-1)
                    + BRANCH_DEG_PER_RAD2 * (JOINT_W * np.maximum(np.abs(d) - BRANCH_FREE_RAD, 0.0) ** 2).sum(-1))
            pair = pair + STEP_JUMP_DEG * (np.abs(d).max(-1) > 1.0) if link[n] else carry[n] * pair
            if link[n] and hand_step is not None:  # the arm swinging more than the hand moved
                swing = np.abs(d[..., IDLE_JOINTS]).sum(-1)
                pair = pair + W_IDLE_DEG_PER_RAD * np.maximum(swing - IDLE_RAD_PER_M * hand_step[n] - IDLE_FREE_RAD, 0.0)
            if bridge[n]:
                pair = pair + _gap_branch(d, phi[n - 1][:, None], phi[n][None, :])
            tot = cost[:, None] + pair
            back[n] = tot.argmin(0)
            cost = tot.min(0) + unary[n]
        else:
            back[n] = int(cost.argmin())
            cost = cost.min() + unary[n]
    pick = np.zeros(len(unary), int)
    pick[-1] = int(cost.argmin())
    for n in range(len(unary) - 1, 0, -1):
        pick[n - 1] = back[n, pick[n]]
    return pick


def _arm(s: Side, reqs, base, site_p, obs, qpos, extra, signed: bool, dev, gen, mirror=None) -> tuple[np.ndarray, np.ndarray, dict]:
    """Joint answers (N,J) and target_inside_body (N,) for one side's requests (time order); qpos: each sample's posed
    robot (T2Arms._lean); extra: each sample's finger joints (N,20) or gripper hinge angle (N,); mirror: the other
    side's confident answers already mirrored ({rel, phi, q}: MIRROR_*), pooled into the learned prior. The info's
    "_confident" is this side's own ({rel, phi, q}, unmirrored)."""
    arms, n, j = s.arms, len(reqs), s.chain.n
    ik, qadr = arms.task.ik_data, arms.robot.qadr(arms.joint_names[s.side])
    hand, hd = arms.hand, arms.hand_d
    ext_adr = (np.concatenate([arms.palm[s.side]["fingers"][f]["qadr"] for f in range(1, 6)]) if arms.tool == "hand"
               else arms.hinges[s.side])
    checked = [0]

    def mujoco_overlap(metric, qs, rows, every=False):
        """Candidates within reach (every: all of them) get MuJoCo's own overlap (body_penetration: the whole arm, the
        fingers or gripper as solved for that sample) in place of the approximation."""
        pick_rows = np.arange(len(metric)) if every else np.nonzero(metric[:, 0] * arms.scale <= MUJOCO_CHECK_M)[0]
        for k in pick_rows:
            ik.qpos[:] = qpos[rows[k]]
            ik.qpos[qadr] = qs[k]
            hd.qpos[:] = hand.qpos0
            hd.qpos[arms.copy[0]] = ik.qpos[arms.copy[1]]
            hd.qpos[ext_adr] = extra[rows[k]]
            metric[k, 2] = body_penetration(arms, s.side, rounded=False) / arms.scale
        checked[0] += len(pick_rows)
        return metric
    t = lambda x: torch.as_tensor(np.asarray(x, float), dtype=torch.float32, device=dev)  # noqa: E731
    r0, p0 = t([b[0] for b in base]), t([b[1] for b in base])
    obs_r, obs_p = t([o[0] for o in obs]), t([o[1] for o in obs])
    target = t([np.asarray(r["target_w"], float) / arms.scale for r in reqs])
    axes, sp = t([r["axes_w"] for r in reqs]), t(site_p)
    times = np.array([r["t"] for r in reqs], float)
    link = np.r_[False, np.diff(times) <= wt.T2_PREV_S]
    gap = np.r_[np.inf, np.diff(times)]
    carry = np.where(link, 1.0, np.where(gap <= GAP_KEEP_S, np.exp(-(gap - wt.T2_PREV_S) / GAP_TAU_S), 0.0))
    bridge = ~link & (gap <= GAP_BRANCH_S)
    tgt = np.array([np.asarray(r["target_w"], float) / arms.scale for r in reqs])
    tgt = np.einsum("nji,nj->ni", np.array([b[0] for b in base], float), tgt - np.array([b[1] for b in base], float))  # arm base frame
    hand_step = np.r_[0.0, np.linalg.norm(np.diff(tgt, axis=0), axis=1)]  # robot metres, for the idle swing term
    offpic = np.array([bool(r.get("off_picture")) for r in reqs])
    w_t = np.where(offpic, OFFPIC_W, 1.0)
    phi_rows = np.nonzero(bridge | np.r_[bridge[1:], False])[0]  # the rows whose swivels _path reads
    # off-picture runs as (last on-picture row before or None, first after or None), for the blend candidates
    off_runs, i = [], 0
    while i < n:
        if offpic[i]:
            k = i
            while k < n and offpic[k]:
                k += 1
            off_runs.append((i - 1 if i > 0 else None, k if k < n else None))
            i = k
        else:
            i += 1
    lo, hi = s.chain.lo.cpu().numpy(), s.chain.hi.cpu().numpy()
    side = s.side
    # The posture prior (_posture): the hand-picked swivel and no learned share until fit() below; the forearm's plane
    # through the camera where the picture shows it.
    fore = [r.get("forearm") for r in reqs]
    zero3 = np.zeros(3)
    prior = {"phi": t(np.full(n, math.radians(SWIVEL_OUT_DEG))), "alpha": t(np.zeros(n)), "mu": None, "sd": None,
             "cue_n": t([f["normal_w"] if f else zero3 for f in fore]), "cue_s": t([f["side_w"] if f else zero3 for f in fore]),
             "cue_eye": t([f["eye_w"] if f else zero3 for f in fore]), "cue_has": t([float(f is not None) for f in fore])}
    per_row = ("phi", "alpha", "cue_n", "cue_s", "cue_eye", "cue_has", "sw_w", "wdir", "whas")
    # the worker's own swivel where the request carries the worker's arm (W_WORKER_SWIVEL)
    w_dir, w_has, w_wt = np.zeros((n, 3)), np.zeros(n, bool), np.zeros(n)
    seen_ok = np.array([r.get("source") in (None, "tracked") and not r.get("off_picture") and r.get("forearm") is None for r in reqs])
    arm_rows = [i for i, r in enumerate(reqs) if r.get("worker_arm") is not None and seen_ok[i]]
    if arm_rows:
        pts = np.zeros((len(arm_rows), 6, 3))
        pts[:, [1, 3, 5]] = [np.asarray(reqs[i]["worker_arm"], float) / arms.scale for i in arm_rows]
        with torch.no_grad():
            ph, off_w, _, _ = _swivel(s, r0[torch.as_tensor(arm_rows, device=dev)], t(pts))
        upper_w = np.linalg.norm(pts[:, 3] - pts[:, 1], axis=1)
        bent = off_w.norm(dim=-1).cpu().numpy() >= WORKER_BEND_MIN * np.maximum(upper_w, 1e-6)
        offn = off_w.cpu().numpy()
        w_dir[arm_rows] = offn / np.maximum(np.linalg.norm(offn, axis=1, keepdims=True), 1e-9)
        w_has[arm_rows] = bent
        w_wt[arm_rows] = [W_WORKER_SWIVEL if reqs[i].get("elbow_source") == "measured_2d" else W_WORKER_SWIVEL_EST for i in arm_rows]

    def worker_swivel():  # the worker's elbow direction over whatever swivel the prior holds (hand-picked or learned)
        prior["wdir"], prior["whas"] = t(w_dir), t(w_has.astype(float))
        prior["sw_w"] = t(np.where(w_has, w_wt, W_SWIVEL))
    worker_swivel()

    def posture_of(qs, rows) -> np.ndarray:
        """The posture cost of arms qs (M,J) for samples rows (M,)."""
        out = []
        with torch.no_grad():
            for a in range(0, len(qs), CHUNK):
                ri = torch.as_tensor(rows[a:a + CHUNK], device=dev)
                qq = t(qs[a:a + CHUNK])
                _, _, an, _ = s.chain.fk(r0[ri], p0[ri], qq)
                out.append(_posture(s, qq, r0[ri], an, {k: (prior[k][ri] if k in per_row else prior[k]) for k in prior}, arms.scale))
        return torch.cat(out).cpu().numpy() if out else np.zeros(0)
    starts = [arms.rest[side], arms.mid[side], arms.rest[side] + arms.out[side], arms.mid[side] + arms.out[side]]
    starts = np.clip(np.array(starts, float), lo, hi)
    starts = np.vstack([starts, lo + (hi - lo) * gen.random((SEED_RANDOM, j))])
    n_s = len(starts)
    rep = lambda x: x.repeat_interleave(n_s, 0) if torch.is_tensor(x) else x  # noqa: E731
    q0 = t(np.tile(starts, (n, 1)))
    q, _ = _dls(s, q0, rep(r0), rep(p0), rep(sp), rep(target), rep(axes), signed, DLS_ITERS)
    q, _ = _nudge(s, q, rep(r0), rep(p0), rep(sp), rep(target))
    q_rot, _ = _dls(s, q0, rep(r0), rep(p0), rep(sp), rep(target), rep(axes), signed, DLS_ITERS, ORIENT_W)
    q = torch.cat([q.view(n, n_s, j), q_rot.view(n, n_s, j)], 1).reshape(-1, j)
    n_s *= 2
    cand = q.view(n, n_s, j)
    cand_np = cand.cpu().numpy()
    metric = mujoco_overlap(_measure(s, q, rep(r0), rep(p0), rep(sp), rep(target), rep(axes), signed, rep(obs_r), rep(obs_p)),
                            cand_np.reshape(-1, j), np.repeat(np.arange(n), n_s)).reshape(n, n_s, 3)
    post = posture_of(cand_np.reshape(-1, j), np.repeat(np.arange(n), n_s)).reshape(n, n_s)
    def swivels(cq) -> np.ndarray:
        """(N,S) swivel of every candidate on phi_rows (NaN elsewhere: _path does not read them)."""
        out = np.full(cq.shape[:2], np.nan)
        if len(phi_rows):
            with torch.no_grad():
                rows = torch.as_tensor(np.repeat(phi_rows, cq.shape[1]), device=dev)
                _, _, an, _ = s.chain.fk(r0[rows], p0[rows], t(cq[phi_rows].reshape(-1, j)))
                out[phi_rows] = _swivel(s, r0[rows], an)[0].cpu().numpy().reshape(len(phi_rows), -1)
        return out

    def path():
        return _path(cand_np, metric, post, link, carry, arms.scale, w_t, bridge, swivels(cand_np), hand_step)
    pick = path()
    learned = {"fitted_samples": 0}
    confident = {}

    def fit(pick) -> dict:
        """The learned prior (LEARN_*) from the chosen answers that are confident; into `prior`. Its provenance."""
        sel_q, m = cand_np[np.arange(n), pick], metric[np.arange(n), pick]
        with torch.no_grad():
            _, _, an, _ = s.chain.fk(r0, p0, t(sel_q))
            phi, off, _, _ = _swivel(s, r0, an)
            rel = torch.einsum("bji,bj->bi", r0, target - an[:, 0]) / (s.upper + s.fore)  # trunk frame, arm lengths
        phi, bend, rel = phi.cpu().numpy(), (off.norm(dim=-1) / s.upper).cpu().numpy(), rel.cpu().numpy()
        src = [r.get("source") for r in reqs]
        tracked = (np.array([x == "tracked" for x in src]) if any(x is not None for x in src) else np.ones(n, bool)) & ~offpic
        big = (np.abs(np.diff(sel_q, axis=0)).max(1) > wt.ARM_BRANCH_RAD) & link[1:]
        good = (tracked & (m[:, 0] * arms.scale <= wt.T2_REACH_OK_M) & (m[:, 2] * arms.scale <= wt.SELF_OVERLAP_OK_M) & (m[:, 1] <= 15.0)
                & ~np.r_[False, big] & ~np.r_[big, False] & (bend >= LEARN_BEND))
        runs = []  # the fitted samples' times, as runs of neighbours <= T2_PREV_S apart
        for i in np.nonzero(good)[0]:
            if runs and runs[-1][2] == i - 1 and link[i]:
                runs[-1][1:] = [round(float(times[i]), 3), i]
            else:
                runs.append([round(float(times[i]), 3), round(float(times[i]), 3), i])
        note = {"fitted_samples": int(good.sum()), "of": n, "fitted_t_runs": [r[:2] for r in runs],
                "rule": "tracked and on the picture, reaching clear of the body, axes within 15 deg, no step over ARM_BRANCH_RAD next "
                        "to it, elbow bent",
                "scope": "this capture's own answers (no other capture); not held out"}
        confident.update(rel=rel[good], phi=phi[good], q=sel_q[good])
        # pooled with the other side's mirrored confident answers (MIRROR_*), each weighing MIRROR_W
        m_n = 0 if mirror is None else len(mirror["phi"])
        p_rel = np.r_[rel[good], mirror["rel"]] if m_n else rel[good]
        p_phi = np.r_[phi[good], mirror["phi"]] if m_n else phi[good]
        p_q = np.r_[sel_q[good][:, LEARN_J], mirror["q"][:, LEARN_J]] if m_n else sel_q[good][:, LEARN_J]
        wgt = np.r_[np.ones(int(good.sum())), np.full(m_n, MIRROR_W)]
        n_eff = float(wgt.sum())
        note.update(mirrored_samples=m_n, mirror_weight=MIRROR_W if m_n else None)
        if n_eff < LEARN_MIN_N:
            return {**note, "used": False}
        x = np.c_[np.ones(n), rel]
        xp = np.c_[np.ones(len(p_rel)), p_rel]
        sw = np.sqrt(wgt)[:, None]
        coef = np.linalg.lstsq(xp * sw, np.c_[np.cos(p_phi), np.sin(p_phi)] * sw, rcond=None)[0]
        hat, hat_p = (np.arctan2((a @ coef)[:, 1], (a @ coef)[:, 0]) for a in (x, xp))
        wrap = lambda a: (a + math.pi) % (2 * math.pi) - math.pi  # noqa: E731
        mean_r = np.average(p_rel, axis=0, weights=wgt)
        cov_r = np.cov(p_rel.T, aweights=wgt) + 1e-4 * np.eye(3)
        far = np.sqrt(np.einsum("ni,ij,nj->n", rel - mean_r, np.linalg.inv(cov_r), rel - mean_r))
        alpha = min(1.0, n_eff / LEARN_FULL_N) * (far <= LEARN_FAR_SD)
        hand = math.radians(SWIVEL_OUT_DEG)
        mu = np.average(p_q, axis=0, weights=wgt)
        sd = np.maximum(np.sqrt(np.average((p_q - mu) ** 2, axis=0, weights=wgt)), LEARN_SD_MIN)
        prior.update(phi=t(hand + alpha * wrap(hat - hand)), alpha=t(alpha), mu=t(mu), sd=t(sd))
        worker_swivel()
        return {**note, "used": True, "swivel_deg": {"fitted_median": round(math.degrees(float(np.median(p_phi))), 1),
                                                     "fit_residual_sd": round(math.degrees(float(np.sqrt(np.average(wrap(p_phi - hat_p) ** 2, weights=wgt)))), 1),
                                                     "hand_picked": SWIVEL_OUT_DEG},
                "swivel_on_target_coef": np.round(coef, 3).tolist(), "joints": [arms.joint_names[side][i] for i in LEARN_J],
                "joint_mean_rad": np.round(mu, 3).tolist(), "joint_sd_rad": np.round(sd, 3).tolist(),
                "alpha_mean": round(float(alpha.mean()), 3), "beyond_fitted_share": round(float((far > LEARN_FAR_SD).mean()), 3)}

    for rnd in range(ROUNDS + 1):  # re-solve each sample from its neighbours' choice (nudge only, and full DLS), then choose again
        if rnd == ROUNDS:  # the learned prior from the path so far, then one more round under it
            learned = fit(pick)
            post = posture_of(cand_np.reshape(-1, j), np.repeat(np.arange(n), cand_np.shape[1])).reshape(n, -1)
            pick = path()
        sel = cand_np[np.arange(n), pick]
        prev_q = np.where(((carry > 0) | bridge)[:, None], np.roll(sel, 1, 0), sel)  # across a gap too: the branch carries
        next_q = np.where(np.r_[(carry[1:] > 0) | bridge[1:], False][:, None], np.roll(sel, -1, 0), sel)
        seeds = t(np.concatenate([prev_q, next_q]))
        two = lambda x: torch.cat([x, x])  # noqa: E731
        nudged, _ = _nudge(s, seeds, two(r0), two(p0), two(sp), two(target))
        full, _ = _dls(s, seeds, two(r0), two(p0), two(sp), two(target), two(axes), signed, DLS_ITERS)
        full, _ = _nudge(s, full, two(r0), two(p0), two(sp), two(target))
        # off the picture: the joint-space blend (by time) between the choices on the picture either side of the run, and the
        # previous sample's choice as it is (hold), neither nudged onto the doubtful target; elsewhere the nudged ones
        # again (no new candidate)
        blend = sel.copy()
        for a_, b_ in off_runs:
            qa, qb = (sel[a_] if a_ is not None else None), (sel[b_] if b_ is not None else None)
            if qa is None and qb is None:
                continue  # the whole side is off the picture: keep the path's own choice (no NaN candidate)
            for i in range(a_ + 1 if a_ is not None else 0, b_ if b_ is not None else n):
                if qa is None or qb is None:
                    blend[i] = qa if qb is None else qb
                else:
                    blend[i] = qa + (times[i] - times[a_]) / max(times[b_] - times[a_], 1e-6) * (qb - qa)
        hold = [torch.where(t(offpic)[:, None] > 0, t(q_), nudged[a:a + n]) for q_, a in ((blend, 0), (prev_q, n))]
        new = torch.stack([nudged[:n], nudged[n:], full[:n], full[n:], *hold], 1)  # (N,6,J)
        k_new = new.shape[1]
        quad = lambda x: x.repeat_interleave(k_new, 0)  # noqa: E731
        new_np = new.cpu().numpy()
        m_new = mujoco_overlap(_measure(s, new.reshape(-1, j), quad(r0), quad(p0), quad(sp), quad(target), quad(axes), signed,
                                        quad(obs_r), quad(obs_p)), new_np.reshape(-1, j), np.repeat(np.arange(n), k_new)).reshape(n, k_new, 3)
        cand_np = np.concatenate([cand_np, new_np], 1)
        metric = np.concatenate([metric, m_new], 1)
        post = np.concatenate([post, posture_of(new_np.reshape(-1, j), np.repeat(np.arange(n), k_new)).reshape(n, k_new)], 1)
        pick = path()

    def settle(pick):
        """The picks MuJoCo-checked (the estimate ranks those that miss, and can miss a burial), written back into
        metric, and the path chosen again until the picks are all MuJoCo's (it ends: each pass only swaps estimates
        for MuJoCo's; SETTLE_MAX passes at most)."""
        rows = np.arange(n)
        for _ in range(SETTLE_MAX):
            m = mujoco_overlap(metric[rows, pick].copy(), cand_np[rows, pick], rows, every=True)
            if np.array_equal(m[:, 2], metric[rows, pick, 2]):
                break
            metric[rows, pick, 2] = m[:, 2]
            pick = path()
        return pick
    pick = settle(pick)
    # Unbury: a sample whose path answer does not reach clear of the body gets two candidates pushed out of the body
    # (as it is, and with the elbow swung out; MuJoCo-checked even when they miss), from the least buried candidate
    # that reaches (the nearest clear pose, where the others clear of the body may miss far), else from its path
    # answer when that is buried. Then the path is chosen again. The other samples get their path answer twice there.
    miss_m, ov_m = metric[..., 0] * arms.scale, metric[..., 2] * arms.scale
    reaching_buried = (miss_m <= wt.T2_REACH_OK_M) & (ov_m > wt.SELF_OVERLAP_OK_M)
    pick_ok = (miss_m[np.arange(n), pick] <= wt.T2_REACH_OK_M) & (ov_m[np.arange(n), pick] <= wt.SELF_OVERLAP_OK_M)
    pick_buried = ov_m[np.arange(n), pick] > wt.SELF_OVERLAP_OK_M
    buried = np.nonzero((reaching_buried.any(1) | pick_buried) & ~pick_ok)[0]
    if len(buried):
        b, at = len(buried), np.concatenate([buried, buried])
        was = np.where(reaching_buried[buried].any(1)[:, None],
                       cand_np[buried, np.where(reaching_buried, ov_m, np.inf)[buried].argmin(1)], cand_np[buried, pick[buried]])
        bi = torch.as_tensor(at, device=dev)
        un = _unbury(s, t(np.clip(np.concatenate([was, was + arms.out[side]]), lo, hi)), r0[bi], p0[bi], sp[bi], target[bi],
                     axes[bi], signed, obs_r[bi], obs_p[bi], arms.scale)
        un_np = un.cpu().numpy()
        m_un = mujoco_overlap(_measure(s, un, r0[bi], p0[bi], sp[bi], target[bi], axes[bi], signed, obs_r[bi], obs_p[bi]),
                              un_np, at, every=True)
        unbury_clear = float((m_un[:, 2] * arms.scale <= wt.SELF_OVERLAP_OK_M).reshape(2, b).any(0).mean())
        add_q = np.repeat(cand_np[np.arange(n), pick][:, None], 2, 1)
        add_m = np.repeat(metric[np.arange(n), pick][:, None], 2, 1)
        add_q[buried, 0], add_q[buried, 1], add_m[buried, 0], add_m[buried, 1] = un_np[:b], un_np[b:], m_un[:b], m_un[b:]
        add_p = np.repeat(post[np.arange(n), pick][:, None], 2, 1)
        p_un = posture_of(un_np, at)
        add_p[buried, 0], add_p[buried, 1] = p_un[:b], p_un[b:]
        cand_np, metric, post = np.concatenate([cand_np, add_q], 1), np.concatenate([metric, add_m], 1), np.concatenate([post, add_p], 1)
        pick = settle(path())
    # The target is reached only with the limb inside the body: some candidate reaches, every one that does is buried.
    near_c, clear_c = metric[..., 0] * arms.scale <= wt.T2_REACH_OK_M, metric[..., 2] * arms.scale <= wt.SELF_OVERLAP_OK_M
    reach_buried = (near_c & ~clear_c).any(1) & ~(near_c & clear_c).any(1)
    sel = cand_np[np.arange(n), pick]
    # Every chosen answer (and refined one below) gets MuJoCo's overlap, so the two compare on one measure.
    sel_metric = mujoco_overlap(metric[np.arange(n), pick].copy(), sel, np.arange(n), every=True)
    # Trajectory refinement.
    smooth = np.r_[False, np.diff(times) <= wt.ARM_RUN_GAP_S] & np.r_[False, np.abs(np.diff(sel, axis=0)).max(1) <= wt.ARM_BRANCH_RAD]
    pairs = torch.as_tensor(np.nonzero(smooth)[0], device=dev)
    qv = t(sel).clone().requires_grad_(True)
    opt = torch.optim.Adam([qv], lr=ADAM_LR)
    w_ax = 1.0 / (1.0 - math.cos(math.radians(10.0)))
    scale = arms.scale
    wt_t = t(w_t)
    for _ in range(ADAM_ITERS):
        opt.zero_grad()
        rs, ps, an, _ = s.chain.fk(r0, p0, qv)
        x, f = s.site(rs, ps, sp)
        d = (target - x).norm(dim=-1) * scale
        ca, cc = _axis_cos(f, axes, signed)
        loss = (wt_t * ((d / 0.01) ** 2 + REFINE_STEEP * ((d - 0.015).clamp(min=0) / 0.01).pow(2) + w_ax * ((1 - ca) + (1 - cc)))).sum()
        loss = loss + REFINE_PER_DEG * _posture(s, qv, r0, an, prior, scale).sum()
        if len(pairs):
            loss = loss + W_SMOOTH * (((qv[pairs] - qv[pairs - 1]) / SMOOTH_RAD) ** 2).sum()
        loss.backward()
        for a in range(0, n, GRAD_CHUNK):
            k = slice(a, a + GRAD_CHUNK)
            rs, ps, _, _ = s.chain.fk(r0[k], p0[k], qv[k])
            pen = ((-s.sdf(rs, ps, obs_r[k], obs_p[k]) + OVERLAP_MARGIN_M / scale).clamp(min=0) * scale / 0.005) ** 2
            (W_OVERLAP * pen.sum()).backward()
        opt.step()
        with torch.no_grad():
            qv.copy_(s.chain.clamp(qv))
    # Position first, as the cpu solver (T2Arms._point after solve_arm): the refined arm nudged onto the target.
    refined, _ = _nudge(s, qv.detach(), r0, p0, sp, target, FINAL_NUDGE_ITERS)
    refined_np = refined.cpu().numpy()
    r_metric = mujoco_overlap(_measure(s, refined, r0, p0, sp, target, axes, signed, obs_r, obs_p), refined_np, np.arange(n), every=True)
    ok = lambda mt: (mt[:, 0] * scale <= wt.T2_REACH_OK_M) & (mt[:, 2] * scale <= wt.SELF_OVERLAP_OK_M)  # noqa: E731
    clear = lambda mt: mt[:, 2] * scale <= wt.SELF_OVERLAP_OK_M  # noqa: E731
    # The refined answer is kept where it scores better (_score plus posture: the path's own measure; both overlaps
    # MuJoCo's), and never where it buries the limb when the path's answer was clear of the body.
    rows = np.arange(n)
    score_r = _score(r_metric, scale, w_t) + posture_of(refined_np, rows)
    score_s = _score(sel_metric, scale, w_t) + posture_of(sel, rows)
    unburies = clear(r_metric) & ~clear(sel_metric)
    take = unburies | ((clear(r_metric) | ~clear(sel_metric)) & (score_r <= score_s))
    final = np.where(take[:, None], refined_np, sel)
    # Refinement adds no jump: where a step over 1 rad between samples <= T2_PREV_S apart is not the path's own, both
    # ends go back to the path's answers (repeated, as a revert can make a new one next to it; it ends, as take only
    # shrinks), except an end whose refined answer alone reaches clear of the body, or alone is clear of it.
    while True:
        jump = link[1:] & (np.abs(np.diff(final, axis=0)).max(1) > 1.0) & (np.abs(np.diff(sel, axis=0)).max(1) <= 1.0)
        back = np.zeros(n, bool)
        back[1:] |= jump
        back[:-1] |= jump
        back &= take & ~unburies
        if not back.any():
            break
        take &= ~back
        final = np.where(take[:, None], refined_np, sel)
    inside = reach_buried & ~ok(np.where(take[:, None], r_metric, sel_metric))
    # The forearm cue against the answers: the elbow within 20 deg of the forearm's plane, on the elbow's side.
    has = prior["cue_has"].cpu().numpy() > 0
    agree = None
    if has.any():
        with torch.no_grad():
            _, _, an, _ = s.chain.fk(r0, p0, t(final))
            v = an[:, 3] * scale - prior["cue_eye"]
            off_deg = torch.rad2deg(torch.asin(((v * prior["cue_n"]).sum(-1) / v.norm(dim=-1).clamp(min=1e-6)).clamp(-1, 1))).abs()
            right = ((an[:, 3] - an[:, 5]) * prior["cue_s"]).sum(-1) >= 0
            agree = round(float(((off_deg <= 20) & right).cpu().numpy()[has].mean()), 3)
    return final, inside, {"candidates": int(cand_np.shape[1]), "refined_kept_share": round(float(take.mean()), 3) if n else None,
                           "unbury_tried": int(len(buried)),
                           "unbury_clear_share": round(unbury_clear, 3) if len(buried) else None, "target_inside_body": int(inside.sum()),
                           "mujoco_overlap_checks": checked[0], "posture_prior": learned, "_confident": confident,
                           "off_picture_samples": int(offpic.sum()), "gap_bridges": int(bridge.sum()), "worker_elbow_rows": int(w_has.sum()), "worker_elbow_measured_rows": int((w_has & (w_wt == W_WORKER_SWIVEL)).sum()), "idle_swing": {"deg_per_rad": W_IDLE_DEG_PER_RAD, "free_rad_per_m": IDLE_RAD_PER_M},
                           "forearm_cue": {"samples": int(has.sum()), "share": round(float(has.mean()), 3) if n else None,
                                           "agree_share": agree, "agree": "elbow within 20 deg of the forearm's plane, on its side"}}


def _fingers(arms, side: str, reqs, dev) -> tuple[np.ndarray, list]:
    """(N,20) finger joints and per hand its targets per finger (wrist roll link frame, or None), as T2Arms.fingers."""
    mj, hand, palm = arms.mj, arms.hand, arms.palm[side]
    hd = mj.MjData(hand)
    mj.mj_kinematics(hand, hd)
    w = mj.mj_name2id(hand, mj.mjtObj.mjOBJ_BODY, f"{side}_wrist_roll_link")
    rw, pw = hd.xmat[w].reshape(3, 3), hd.xpos[w]
    n = len(reqs)
    q_all = np.tile(hand.qpos0[np.concatenate([palm["fingers"][f]["qadr"] for f in range(1, 6)])], (n, 1))
    q_all = np.clip(q_all, *np.concatenate([np.array(wt.finger_range(f, palm["fingers"][f]["range"])) for f in range(1, 6)], axis=1))
    targets = [dict() for _ in reqs]
    times = np.array([r["t"] for r in reqs], float)
    prev = np.r_[-1, np.arange(n - 1)]
    prev[np.r_[True, np.diff(times) > wt.T2_PREV_S]] = -1
    tt = lambda x: torch.as_tensor(np.asarray(x, float), dtype=torch.float32, device=dev)  # noqa: E731
    humans = [{name: np.asarray(r["axes_w"], float).T @ (np.asarray(p, float) - np.asarray(r["target_w"], float))
               for name, p in (r.get("human") or {}).items()} for r in reqs]
    chains = {}
    for f, chain_names in wt.HAND_CHAINS.items():  # every finger's targets first, then pinches (wt.pinch), as T2Arms.fingers
        fg = palm["fingers"][f]
        bodies = [mj.mj_name2id(hand, mj.mjtObj.mjOBJ_BODY, f"{side}_finger{f}_link{i}") for i in range(1, 5)]
        assert list(hand.jnt_qposadr[[hand.body_jntadr[b] for b in bodies]]) == list(fg["qadr"])
        # link1's origin (the targets' base, as T2Arms.fingers reads it) does not move with its own joint
        assert not np.any(hand.jnt_pos[hand.body_jntadr[bodies[0]]])
        base = hand.body_parentid[bodies[0]]
        chains[f] = (bodies, rw.T @ hd.xmat[base].reshape(3, 3), rw.T @ (hd.xpos[base] - pw))
        link1 = rw.T @ (hd.xpos[bodies[0]] - pw)
        for i, human in enumerate(humans):
            if any(c not in human for c in chain_names):
                targets[i][f] = None
                continue
            mine = np.array([human[c] for c in chain_names], float)
            length = sum(np.linalg.norm(b - a) for a, b in zip(mine, mine[1:]))
            shape = link1 + (mine[1:] - mine[0]) @ palm["axes"].T * (fg["length"] / max(length, 1e-6))
            if "middleMCP" in human:  # toward the worker's own points (wt.FINGER_ABS), as T2Arms.fingers
                shape = shape + wt.FINGER_ABS[:, None] * (palm["origin"] + (mine[1:] - human["middleMCP"]) @ palm["axes"].T / arms.scale - shape)
            targets[i][f] = shape
    targets = [wt.pinch(tg, human, arms.scale) for tg, human in zip(targets, humans)]
    for f, chain_names in wt.HAND_CHAINS.items():
        fg, k = palm["fingers"][f], slice(4 * (f - 1), 4 * f)
        bodies, rb, pb = chains[f]
        idx = [i for i in range(n) if targets[i][f] is not None]
        tg = [targets[i][f] for i in idx]
        if not idx:
            continue
        chain = Chain(mj, hand, bodies, dev)
        tip = tt(fg["tip"])
        lo, hi = wt.finger_range(f, fg["range"])  # the retarget's bounds (T2Arms._finger_dls), not the model's stops
        chain.lo, chain.hi = tt(lo), tt(hi)
        couple = f != 1

        def run(q, target):
            r0 = tt(rb).expand(len(q), 3, 3)
            p0 = tt(pb).expand(len(q), 3)
            mask = torch.tensor([[1, 1, 1, 0], [1, 1, 1, 1], [1, 1, 1, 1]], dtype=torch.float32, device=dev)
            eye9, eye10 = 0.01 ** 2 * torch.eye(9, device=dev), 0.01 ** 2 * torch.eye(10, device=dev)
            crow = tt([[0.0, 0.0, -wt.FINGER_COUPLE_W * wt.FINGER_COUPLE, wt.FINGER_COUPLE_W]])[None]
            wgt = tt(wt.FINGER_W)[None, :, None]  # the points' weights, as T2Arms._finger_dls
            for it in range(FINGER_ITERS + 1):
                rs, ps, an, ws = chain.fk(r0, p0, q)
                pts = torch.stack([ps[:, 2], ps[:, 3], ps[:, 3] + torch.einsum("bij,j->bi", rs[:, 3], tip)], 1)  # (B,3,3)
                err = (wgt * (target - pts)).reshape(len(q), 9)
                if it == FINGER_ITERS:
                    return q, err.norm(dim=-1)
                jac = _cross(ws[:, None], pts[:, :, None] - an[:, None]) * mask[None, :, :, None] * wgt[..., None]  # (B,3pts,4,3)
                jac = jac.permute(0, 1, 3, 2).reshape(len(q), 9, 4)
                if couple:  # DIP - FINGER_COUPLE x PIP toward 0, as T2Arms._finger_dls
                    jac = torch.cat([jac, crow.expand(len(q), 1, 4)], 1)
                    err = torch.cat([err, -wt.FINGER_COUPLE_W * (q[:, 3:4] - wt.FINGER_COUPLE * q[:, 2:3])], 1)
                eye = eye10 if couple else eye9
                dq = (jac.transpose(1, 2) @ torch.linalg.solve(jac @ jac.transpose(1, 2) + eye, err[..., None]))[..., 0]
                q = chain.clamp(q + dq)

        target = tt(tg)
        m = len(idx)
        q_open, e_open = run(tt(q_all[idx][:, k]), target)
        q_curl, e_curl = run(tt(np.tile(lo + 0.8 * (hi - lo), (m, 1))), target)
        e_open, e_curl = e_open.cpu().numpy(), e_curl.cpu().numpy()
        first = np.where((e_open <= e_curl)[:, None], q_open.cpu().numpy(), q_curl.cpu().numpy())
        q_all[idx, k] = first
        # Second pass, as T2Arms.fingers: from the previous sample's answer, kept when within 2 mm, else the best start.
        has = np.array([prev[i] >= 0 for i in idx])
        q_prev, e_prev = run(tt(q_all[[prev[i] if prev[i] >= 0 else i for i in idx]][:, k]), target)
        q_prev, e_prev = q_prev.cpu().numpy(), e_prev.cpu().numpy()
        best = np.minimum(np.minimum(e_open, e_curl), e_prev)
        use_prev = has & ((e_prev <= 0.002) | (e_prev <= best))
        q_all[np.array(idx)[use_prev], k] = q_prev[use_prev]
        for i in range(n):  # a finger not all there: the previous sample's answer, as T2Arms.fingers keeps prev_hand
            if targets[i][f] is None and prev[i] >= 0:
                q_all[i, k] = q_all[prev[i], k]
    return q_all, targets


def trunk(arms, requests: list[dict], times, yaw_c, lean_c, device: str = "cuda") -> tuple[np.ndarray | None, np.ndarray | None, dict]:
    """(yaw (R,), lean (R,) rad, info): the T2 hand twin's trunk per record (TRUNK_*). requests: the hand's (module doc;
    side, target_w, axes_w, off_picture used, and "rec": the record's index); times (R,): every record's t, in order;
    yaw_c, lean_c (R,): the prior's centre per record (rad; worker_twin: the worker's trunk turn and lean). GPU only: without the GPU slot, or on a CUDA failure, (None, None,
    info with the reason) and the caller keeps its own trunk (the grid on the CPU would add minutes beside the server's
    jobs)."""
    t_start = time.monotonic()
    mj, m, task, hand = arms.mj, arms.task.m, arms.task, arms.hand
    times, yaw_c, lean_c = np.asarray(times, float), np.asarray(yaw_c, float), np.asarray(lean_c, float)
    ys = np.radians(np.arange(-TRUNK_YAW_MAX_DEG, TRUNK_YAW_MAX_DEG + 1e-6, TRUNK_YAW_STEP_DEG))
    ls = np.radians(np.arange(0.0, TRUNK_LEAN_MAX_DEG + 1e-6, TRUNK_LEAN_STEP_DEG))
    states = np.array([(y, lean) for y in ys for lean in ls])  # (S,2)
    yaw0 = arms.yaw
    hd = mj.MjData(hand)
    posed = []  # per state: trunk-chain bodies and collision geoms, as solve's prep
    for y, lean in states:
        arms.yaw = float(y)
        arms._lean(float(lean))
        mj.mj_kinematics(m, task.d)
        hd.qpos[:] = hand.qpos0
        hd.qpos[arms.copy[0]] = task.d.qpos[arms.copy[1]]
        mj.mj_kinematics(hand, hd)
        posed.append((task.d.xmat.reshape(-1, 3, 3).copy(), task.d.xpos.copy(), hd.geom_xmat.reshape(-1, 3, 3).copy(), hd.geom_xpos.copy()))
    arms.yaw = yaw0
    rec = np.array([r["rec"] for r in requests], int)
    n_s = len(states)
    cost = np.zeros((len(times), n_s))
    with device_slot(device, GPU_WAIT_S) as (dev, note):
        if dev.type != "cuda":
            return None, None, {"skipped": f"no GPU ({note}): the torso follow kept"}
        t = lambda x: torch.as_tensor(np.asarray(x, float), dtype=torch.float32, device=dev)  # noqa: E731
        try:
            with torch.no_grad():
                for side in ("left", "right"):
                    mine = [i for i, r in enumerate(requests) if r["side"] == side]
                    if not mine:
                        continue
                    s = Side(arms, side, dev)
                    br, bp = t([p[0][s.base] for p in posed]), t([p[1][s.base] for p in posed])
                    orr, orp = t([p[2][s.obstacles] for p in posed]), t([p[3][s.obstacles] for p in posed])
                    starts = t(np.clip([arms.rest[side], arms.mid[side], arms.rest[side] + arms.out[side], arms.mid[side] + arms.out[side]],
                                       s.chain.lo.cpu().numpy(), s.chain.hi.cpu().numpy()))
                    k = len(starts)
                    target = t([np.asarray(requests[i]["target_w"], float) / arms.scale for i in mine])
                    axes = t([requests[i]["axes_w"] for i in mine])
                    w = np.where([bool(requests[i].get("off_picture")) for i in mine], OFFPIC_W, 1.0)
                    sp = torch.as_tensor(s.site_p, dtype=torch.float32, device=dev)
                    per = max(1, TRUNK_ROWS // (n_s * k))  # requests per batch
                    for a in range(0, len(mine), per):
                        b = min(a + per, len(mine))
                        nr = b - a
                        ri = torch.arange(a, b, device=dev).repeat_interleave(n_s * k)  # request, then state, then start
                        si = torch.arange(n_s, device=dev).repeat_interleave(k).repeat(nr)
                        q0 = starts.repeat(nr * n_s, 1)
                        q, _ = _dls(s, q0, br[si], bp[si], sp.expand(len(q0), 3), target[ri], axes[ri], True, DLS_ITERS, ORIENT_W)
                        met = _measure(s, q, br[si], bp[si], sp.expand(len(q0), 3), target[ri], axes[ri], True, orr[si], orp[si])
                        sc = _score(met, arms.scale, np.repeat(w[a:b], n_s * k)).reshape(nr, n_s, k).min(-1)
                        np.add.at(cost, rec[mine[a:b]], sc)
                    del s
        except RuntimeError as error:  # CUDA out of memory (VRAM_CAP_BYTES) or another CUDA failure: keep the follow
            return None, None, {"skipped": f"CUDA failed ({type(error).__name__}: {str(error)[:120]}): the torso follow kept"}
    t_eval = time.monotonic()
    y_s, l_s = states[:, 0], states[:, 1]
    lw = lean_c[:, None]
    prior = W_TRUNK * ((np.degrees(y_s - yaw_c[:, None]) / TRUNK_YAW_SD_DEG) ** 2
                       + np.where(l_s >= lw, np.degrees(l_s - lw) / TRUNK_LEAN_UP_SD_DEG, np.degrees(lw - l_s) / TRUNK_LEAN_DOWN_SD_DEG) ** 2)
    prior = prior + np.where(l_s[None] > lw + math.radians(TRUNK_LEAN_OVER_MAX_DEG) + 1e-9, 1e9, 0.0)  # hard cap over the prior's lean
    total = cost + prior
    dy = np.degrees(y_s[:, None] - y_s[None]) / TRUNK_YAW_RATE_DEG
    dl = np.degrees(l_s[:, None] - l_s[None]) / TRUNK_LEAN_RATE_DEG
    step = W_TRUNK * (dy ** 2 + dl ** 2)  # (S from, S to), per second
    back = np.zeros((len(times), n_s), dtype=np.int32)
    acc = total[0].copy()
    for i in range(1, len(times)):
        c = acc[:, None] + step / max(times[i] - times[i - 1], 0.02)
        back[i] = np.argmin(c, axis=0)
        acc = c[back[i], np.arange(n_s)] + total[i]
    path = np.zeros(len(times), dtype=np.int64)
    path[-1] = int(np.argmin(acc))
    for i in range(len(times) - 1, 0, -1):
        path[i - 1] = back[i, path[i]]
    raw = states[path]
    lo, hi = np.searchsorted(times, times - 3 * TRUNK_SMOOTH_S), np.searchsorted(times, times + 3 * TRUNK_SMOOTH_S, side="right")
    out = np.empty_like(raw)
    for i in range(len(times)):
        wgt = np.exp(-0.5 * ((times[lo[i]:hi[i]] - times[i]) / TRUNK_SMOOTH_S) ** 2)
        out[i] = wgt @ raw[lo[i]:hi[i]] / wgt.sum()
    lc_s = np.array([np.exp(-0.5 * ((times[lo[i]:hi[i]] - times[i]) / TRUNK_SMOOTH_S) ** 2) @ lean_c[lo[i]:hi[i]]
                     / np.exp(-0.5 * ((times[lo[i]:hi[i]] - times[i]) / TRUNK_SMOOTH_S) ** 2).sum() for i in range(len(times))])
    cap = lc_s + math.radians(TRUNK_LEAN_OVER_MAX_DEG)  # over the prior smoothed as the trunk is: no worker-lean noise passed on
    over = out[:, 1] - cap
    out[:, 1] = np.minimum(out[:, 1], cap)  # the cap holds after smoothing too
    has = np.zeros(len(times), bool)
    has[rec] = True
    base = np.argmin(np.abs(y_s[None] - yaw_c[:, None]) / math.radians(TRUNK_YAW_STEP_DEG) + np.abs(l_s[None] - lw) / math.radians(TRUNK_LEAN_STEP_DEG), axis=1)
    info = {"method": "per record a grid of trunk yaw x lean, both hands' DLS at ORIENT_W scored as the path's (_score), plus a prior "
                      "and a random walk in time (Viterbi), then Gaussian-smoothed (TRUNK_*). Chosen from the hand twin's palm "
                      "targets only; the gripper twin uses the same trunk. hand_cost_p50_p90: the hands' _score summed per record "
                      "at the Viterbi grid states (grid_path; the applied trunk is the smoothed one between them) and at the grid "
                      "state nearest the prior's centre (prior_grid). The lean never exceeds the prior's by TRUNK_LEAN_OVER_MAX_DEG "
                      "(lean_over_cap_deg), on the grid and after smoothing (lean_capped_after_smoothing)",
            "lean_over_cap_deg": TRUNK_LEAN_OVER_MAX_DEG, "lean_capped_after_smoothing": int((over > 1e-9).sum()),
            "lean_minus_prior_deg_max": round(float(np.degrees((out[has, 1] - lean_c[has]).max())), 2) if has.any() else None,
            "device": note, "states": int(n_s), "records": int(len(times)), "records_with_hands": int(has.sum()),
            "yaw_deg_p10_50_90": np.round(np.degrees(np.percentile(out[has, 0], [10, 50, 90])), 1).tolist() if has.any() else None,
            "yaw_minus_prior_deg_p10_50_90": np.round(np.degrees(np.percentile(out[has, 0] - yaw_c[has], [10, 50, 90])), 1).tolist() if has.any() else None,
            "lean_minus_prior_deg_p10_50_90": np.round(np.degrees(np.percentile(out[has, 1] - lean_c[has], [10, 50, 90])), 1).tolist() if has.any() else None,
            "hand_cost_p50_p90": {"grid_path": np.round(np.percentile(cost[has, path[has]], [50, 90]), 1).tolist() if has.any() else None,
                                  "prior_grid": np.round(np.percentile(cost[has, base[has]], [50, 90]), 1).tolist() if has.any() else None},
            "seconds": {"evaluate": round(t_eval - t_start, 1), "path": round(time.monotonic() - t_eval, 1)}}
    return out[:, 0], out[:, 1], info


def solve(arms, requests: list[dict], device: str = "cuda") -> tuple[list[dict], dict]:
    """Answers for T2Arms `arms` (tool hand or gripper) to `requests` (module doc), same order, and how they were got."""
    t_start = time.monotonic()
    mj, m, task, hand = arms.mj, arms.task.m, arms.task, arms.hand
    gripper = arms.tool == "gripper"
    signed = not gripper
    answers: list[dict | None] = [None] * len(requests)
    info = {"solver": "gpu", "module": "local/t2_arm_gpu.py", "per_side": {}}
    # CPU: per request the trunk's pose (lean, yaw), the body's shapes, the gripper's site and opening.
    prep = []
    hd = mj.MjData(hand)
    for r in requests:
        side = r["side"]
        arms.yaw = float(r["yaw"])
        arms._lean(float(r["lean"]))
        mj.mj_kinematics(m, task.d)
        hd.qpos[:] = hand.qpos0
        hd.qpos[arms.copy[0]] = task.d.qpos[arms.copy[1]]
        mj.mj_kinematics(hand, hd)
        extra = {}
        if gripper:
            gaps, points = arms.table[side]
            gap = float(np.clip(r["open_0_1"], 0.0, 1.0)) * arms.max_gap
            q_grip = float(np.interp(gap, gaps[::-1], arms.q_grid[::-1]))
            extra = {"gap": gap, "q_grip": q_grip, "site_p": np.array([np.interp(q_grip, arms.q_grid, points[:, i]) for i in range(3)])}
        prep.append({**extra, "geom": (hd.geom_xmat.reshape(-1, 3, 3).copy(), hd.geom_xpos.copy()), "qpos": task.d.qpos.copy(),
                     "d_xmat": task.d.xmat.reshape(-1, 3, 3).copy(), "d_xpos": task.d.xpos.copy()})
    t_prep = time.monotonic()

    def stage(dev):
        """Every side's arm (and fingers) on `dev`; fills answers and info.per_side."""
        threads = torch.get_num_threads()
        if dev.type == "cpu":  # shares the machine with the server's jobs
            torch.set_num_threads(min(threads, CPU_THREADS))
        try:
            gen = np.random.default_rng(0)
            confident = {}
            for side in ("left", "right"):
                mine = [i for i, r in enumerate(requests) if r["side"] == side]
                if not mine:
                    continue
                s = Side(arms, side, dev)
                reqs = [requests[i] for i in mine]
                base = [(prep[i]["d_xmat"][s.base], prep[i]["d_xpos"][s.base]) for i in mine]
                obs = [(prep[i]["geom"][0][s.obstacles], prep[i]["geom"][1][s.obstacles]) for i in mine]
                site_p = [prep[i]["site_p"] if gripper else s.site_p for i in mine]
                # the fingers first (they do not depend on the arm): the arm's overlap checks pose them
                fq, ftargets = (None, None) if gripper else _fingers(arms, side, reqs, dev)
                extra = np.array([prep[i]["q_grip"] for i in mine]) if gripper else fq
                other = confident.get("left" if side == "right" else "right")
                mirror = ({"rel": other["rel"] * [1.0, -1.0, 1.0], "phi": other["phi"], "q": other["q"] * MIRROR_SIGN}
                          if side == MIRROR_INTO and other and len(other.get("phi", ())) else None)
                q, inside, side_info = _arm(s, reqs, base, site_p, obs, [prep[i]["qpos"] for i in mine], extra, signed, dev, gen, mirror)
                confident[side] = side_info.pop("_confident")
                info["per_side"][side] = {"hands": len(mine), **side_info}
                for a, i in enumerate(mine):
                    answers[i] = {"q": q[a], "hand_q": None if gripper else fq[a], "targets": None if gripper else ftargets[a],
                                  "inside": bool(inside[a])}
                del s
        finally:
            torch.set_num_threads(threads)

    # The slot is held for the whole stage, including its MuJoCo contact checks of candidates within reach (CPU,
    # info.per_side.*.mujoco_overlap_checks at ~0.12 ms each); preparation and the final measuring run outside it.
    failed = None
    with device_slot(device, GPU_WAIT_S) as (dev, note):
        info["device"] = note
        try:
            stage(dev)
            if dev.type == "cuda":
                info["peak_vram_mb"] = round(torch.cuda.max_memory_allocated() / 2 ** 20, 1)
        except RuntimeError as error:  # CUDA out of memory (VRAM_CAP_BYTES) or another CUDA failure: again on the CPU
            if dev.type != "cuda":
                raise
            failed = f"{type(error).__name__}: {str(error)[:120]}"
    if failed:
        info["device"] += f"; failed on cuda ({failed}), solved again on the cpu"
        stage(torch.device("cpu"))
    t_gpu = time.monotonic()
    # CPU: pose and measure every answer with T2Arms itself (MuJoCo), as reach / reach_gripper report.
    deg = lambda c: math.degrees(math.acos(float(np.clip(c, -1, 1))))  # noqa: E731
    out = []
    for r, p, a in zip(requests, prep, answers):
        side, axes_w = r["side"], np.asarray(r["axes_w"], float)
        if gripper:
            axis_errors = lambda frame, axes_w=axes_w: (deg(frame[:, 2] @ axes_w[:, 2]), deg(abs(frame[:, 1] @ axes_w[:, 1])))  # noqa: E731
        else:
            axis_errors = lambda frame, axes_w=axes_w: (deg(frame[:, 2] @ axes_w[:, 2]), deg(frame[:, 1] @ axes_w[:, 1]))  # noqa: E731
        arms.yaw = float(r["yaw"])
        extra = p["q_grip"] if gripper else a["hand_q"]
        posed = arms.repose(side, float(r["lean"]), a["q"], extra, r["target_w"], axis_errors)
        pen = body_penetration(arms, side)
        ans = {"q": wt.r4(a["q"]), "self_overlap_m": posed["self_overlap_m"], "reach_error_m": posed["reach_error_m"],
               "body_penetration_m": pen,
               # reached only inside the body: the answer is the nearest clear one found (or the least buried)
               "target_inside_body": a["inside"] and not (posed["reach_error_m"] <= wt.T2_REACH_OK_M and pen <= wt.SELF_OVERLAP_OK_M),
               # pose_error_m: null (reach's is solve_arm's miss before its nudge; no such single solve here)
               "pose_error_m": None, "approach_error_deg": posed["approach_error_deg"],
               "closing_error_deg": posed["closing_error_deg"], "grasp": posed["grasp"], "bodies": posed["bodies"],
               "kind": "estimated", "_axis_errors": axis_errors}
        if gripper:
            ans = {**ans, "grip_q": round(p["q_grip"], 4), "gap_m": round(p["gap"], 4)}
        else:  # fingertip misses measured on the posed hand model (hand_d, as repose left it)
            hdd, palm = arms.hand_d, arms.palm[side]
            w = mj.mj_name2id(hand, mj.mjtObj.mjOBJ_BODY, f"{side}_wrist_roll_link")
            rw, pw = hdd.xmat[w].reshape(3, 3), hdd.xpos[w]
            misses = {}
            for f in range(1, 6):
                tg = a["targets"].get(f)
                if tg is None:
                    misses[str(f)] = None
                    continue
                l4 = palm["fingers"][f]["links"][2]
                tip = hdd.xpos[l4] + hdd.xmat[l4].reshape(3, 3) @ palm["fingers"][f]["tip"]
                misses[str(f)] = round(float(np.linalg.norm(rw @ tg[-1] + pw - tip)) * arms.scale, 4)
            ans = {**ans, "hand_q": wt.r4(a["hand_q"]), "finger_tip_miss_m": misses}
        out.append(ans)
    info["seconds"] = {"prepare_cpu": round(t_prep - t_start, 1), "solve": round(t_gpu - t_prep, 1),
                       "verify_cpu": round(time.monotonic() - t_gpu, 1)}
    return out, info
