"""Robots walking in a captured scene: CPU MuJoCo, headless, for sim evaluation of humanoid policies.

The scene is the job's own collision geometry as a MuJoCo heightfield (MuJoCo collides a mesh geom as
its convex hull, which would fill every room). Geometry above the robot's height is dropped, so a
doorway or a table edge the robot fits under stays open; ceilings are gone. Geometry that hangs over
the floor (a desk top, a shelf, a door lintel: nothing under it for OVERHANG_M) is taken out of the
heightfield and added as boxes, so feet go under a desk and a robot fits through a door whose lintel
is just above its head. Small holes in the capture (up to ~HOLE_M across) are floor; bigger unscanned
areas are unknown: no spawn, no planned path, and a run that walks onto one stops ("unscanned"). The robot MJCF is loaded as published, its own ground plane removed and its friction/condim
moved onto the heightfield. Visual meshes the model gives no collision shape (hands, head and hip
covers) get massless scene-only collision copies, so nothing drawn passes through a wall or the floor.

Frames. Augur world: metres, +Y up, gravity-levelled (worker.publish). MuJoCo world: +Z up, the
floor at z = 0. A point goes p_mj = (x, -z, y - floor_h) and back p = (x, z_mj + floor_h, -y_mj): a
+90 deg rotation about X plus the floor offset (to_mj / to_augur). Yaw is about world up in both,
0 = the robot facing +X. Body poses in rollout.json are in the Augur frame, [x, y, z, qx, qy, qz, qw].

Policies (all at 50 Hz, physics 500 Hz, PD torques computed here):
- K1, T1, T2: booster_deploy's locomotion task configs and TorchScript checkpoints, its own policy
  class, through a headless controller (no viewer, no stdin, no evdev).
- G1, H1, H1-2: unitree_rl_gym deploy_mujoco configs + motion.pt, its observation code ported, on
  unitree_rl_gym's own leg-only MJCF models (upper body rigid), the models those policies were trained
  and sim2sim-checked on. (On the full menagerie models H1 fell even standing still.)
- Go2, B2: PD stand only (no policy downloaded).

Grippers: G1, H1, H1-2, T2 and Tien Kung carry Augur's 2-finger parallel gripper on both hands (GRIPPERS):
position-servo fingers, 0-12 cm, the claw frame of local/MENTRA_CLAW.md; the Galbots carry their makers' own
(NATIVE_GRIPPERS); payload per robot in PAYLOAD_KG. --grip schedules it, --hold hands it a test box, and
--grasp-check (grasp_check) tests that it holds the box through a 20 s walk and lets go when opened. A closed
gripper's arm is held at its default pose (carry pose; CARRY_SWING keeps part of Tien Kung's swing).

Runs in the models venv, CPU only (no GPU: the fitting queue owns it):
  CUDA_VISIBLE_DEVICES= nice /mnt/models/venv/bin/python robot_sim.py <job_dir> --robot k1 \
      --spawn X Y Z --yaw 0 --vx 0.5 --wz 0 --seconds 10 --out <job_dir>/robot_sim/<run>
  ... robot_sim.py --flat --robot k1 --out /tmp/k1-flat   (flat floor, no job)
  ... robot_sim.py --build-web [--robots k1,g1]           (robot GLBs + robots.json for the viewer)
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from pathlib import Path

import numpy as np

ROBOTS_DIR = Path(os.environ.get("AUGUR_ROBOTS_DIR", "/mnt/models/robots"))
SCHEMA = "augur.robot-rollout.v1"
CELL_M = 0.025  # heightfield grid
HEADROOM_M = 0.15  # geometry this far above the robot's top still blocks it
FPS = 50

ROBOTS = {
    "k1": dict(name="Booster K1", kind="humanoid", policy="booster", task="k1_walk", module="k1",
               licence="BSD-3-Clause model (BoosterRobotics/booster_assets); Apache-2.0 policy (BoosterRobotics/booster_deploy)"),
    "t1": dict(name="Booster T1", kind="humanoid", policy="booster", task="t1_walk", module="t1",
               licence="BSD-3-Clause model (BoosterRobotics/booster_assets); Apache-2.0 policy (BoosterRobotics/booster_deploy)"),
    "t2": dict(name="Booster T2", kind="humanoid", policy="booster", task="t2_walk", module="t2",
               licence="BSD-3-Clause model (BoosterRobotics/booster_assets); Apache-2.0 policy (BoosterRobotics/booster_deploy)"),
    # G1: Unitree's g1_23dof_rev_1_0, the walking model g1_12dof with its upper body unwelded (the same masses, body poses
    # and feet; checked 2026-11-12): add_arm_joints welds its waist again and gives every joint g1_12dof's dynamics.
    "g1": dict(name="Unitree G1", kind="humanoid", policy="unitree", config="g1",
               mjcf="unitree_rl_gym/resources/robots/g1_description/g1_23dof_rev_1_0.xml",
               licence="BSD-3-Clause model and policy (unitreerobotics/unitree_rl_gym)"),
    "h1": dict(name="Unitree H1", kind="humanoid", policy="unitree", config="h1", mjcf="unitree_rl_gym/resources/robots/h1/h1.xml",
               licence="BSD-3-Clause model and policy (unitreerobotics/unitree_rl_gym)"),
    "h1_2": dict(name="Unitree H1-2", kind="humanoid", policy="unitree", config="h1_2",
                 mjcf="unitree_rl_gym/resources/robots/h1_2/h1_2_12dof.xml",
                 licence="BSD-3-Clause model and policy (unitreerobotics/unitree_rl_gym)"),
    "go2": dict(name="Unitree Go2", kind="quadruped", policy="stand", mjcf="mujoco_menagerie/unitree_go2/go2.xml",
                licence="BSD-3-Clause (google-deepmind/mujoco_menagerie unitree_go2)"),
    "b2": dict(name="Unitree B2", kind="quadruped", policy="stand", mjcf="unitree_mujoco/unitree_robots/b2/b2.xml",
               stand={"hip": 0.0, "thigh": 0.8, "calf": -1.5},  # its keyframe is lying down
               licence="BSD-3-Clause (unitreerobotics/unitree_mujoco)"),
    # X-Humanoid's open Tien Kung (UBTECH sells it as Walker Tienkung), with the walking policy and MuJoCo model of
    # TienKung-Lab, the repo that trained it (its sim2sim.py is what TienKungPolicy ports).
    "tienkung": dict(name="Tien Kung 2 Lite", kind="humanoid", policy="tienkung",
                     mjcf="tienkung_lab/legged_lab/assets/tienkung2_lite/mjcf/tienkung.xml",
                     licence="OpenAtom Open Hardware License 1.0 model (Open-X-Humanoid/TienKung_URDF, via TienKung-Lab); "
                             "BSD-3-Clause policy (Open-X-Humanoid/TienKung-Lab Exported_policy/walk.pt)"),
    # Galaxy General Robotics' wheeled humanoids, from their planar-base MJCFs. The base_x / base_y / base_yaw joints become
    # one free joint that BasePolicy drives (no learned policy). Every link has its own collision meshes (own_collision:
    # no cover_visuals), the actuators stay the models' own position servos, and the grippers are the maker's
    # (NATIVE_GRIPPERS). pose: the default joint positions (the rest stay at 0); arms ready ahead of the chassis with the
    # grippers pointing down (damped least squares, 2026-11-11), S1's torso lifted 0.3 m, One Golf's legs upright with
    # the shoulders at 1.26 m.
    "galbot_s1": dict(name="Galbot S1", kind="wheeled humanoid", policy="base", own_collision=True,
                      mjcf="galbot_s1_description/mjcf/galbot_s1.xml",
                      pose={"torso_lift_joint1": 0.3,
                            **{f"{side}_arm_joint{k + 1}": s * v for side, s in (("left", 1), ("right", -1))
                               for k, v in enumerate((1.647, 1.388, -0.934, -2.12, -2.5, -0.428, 0.161))}},
                      licence="Apache-2.0 model (GalaxyGeneralRobotics/galbot_s1_description)"),
    "galbot_one": dict(name="Galbot One Golf", kind="wheeled humanoid", policy="base", own_collision=True,
                       mjcf="galbot_one_golf_description/mjcf/galbot_one_golf_planar_base.xml",
                       pose={"leg_joint1": 0.468, "leg_joint2": 1.645, "leg_joint3": 1.163,
                             **{f"{side}_arm_joint{k + 1}": s * v for side, s in (("left", 1), ("right", -1))
                                for k, v in enumerate((1.687, 1.281, -0.7, -1.865, 0.028, -0.68, 0.319))}},
                       licence="Apache-2.0 model (GalaxyGeneralRobotics/galbot_one_golf_description)"),
}

# ---- grippers -------------------------------------------------------------------------------------
# A 2-finger parallel gripper on both hands of these humanoids: the claw that mentra_retarget.py writes
# targets for (local/MENTRA_CLAW.md). Same frame (+Y closing, +Z approach, X = Y x Z). It opens 0-12 cm since
# 2026-11-12 (the user's choice: a coffee cup is 8-9 cm across), wider than the claw's 8 cm --max-claw-width
# default, so a claw row's gripper_open_0_1 of 1 now opens it 12 cm. Two slide
# fingers, coupled, on one MuJoCo position actuator (GRIP_FORCE_N per pad at most); the pads touch graspable
# objects and the scene, never the robot (OBJECT_BIT). Augur's own gripper, not a maker's hand: the masses and force
# are plausible, not measured. Mounts are in the parent body's frame, measured on the standing pose
# (2026-11-11). The walking models' arms do not reach (G1, H1, H1-2: rigid upper body; T2: its policy
# swings them), so a robot brings a gripper to an object by walking.
GRIP_OPEN_M = 0.12  # full opening between the pads (0.08 until 2026-11-12)
GRIP_FORCE_N = 20.0  # per finger
GRIP_SPEED_MPS = 0.2  # opening or closing speed of the width (a full close in 0.6 s)
GRIP_POINT_Z = 0.065  # grasp point (site "<side>_augur_grip"): midway between the pads, 2.5 cm in from the tips
# The gripper's boxes as (centre, half sizes) in their own body frames, for anything that draws them (robot_camera):
# the palm on <side>_augur_gripper (4 x 15 x 3 cm: the open fingers' outer faces reach 7.2 cm out), and each finger on
# <side>_augur_finger_a / _b (2.4 x 1.2 x 6 cm).
GRIP_PALM = ([0, 0, 0.015], [0.02, 0.075, 0.015])
GRIP_FINGER = ([0, 0, 0.03], [0.012, 0.006, 0.03])
OBJECT_BIT = 1 << 5  # contype bit of finger pads and graspable objects
SIDES = (("left", 1), ("right", -1))
GRIPPERS = {
    # G1: the gripper replaces the rubber hand on the wrist roll link, 4 cm past its frame (that link's length in
    # g1_29dof), and the bare roll link keeps its own mesh. (Before the arms moved, the same mount sat on the pelvis.)
    "g1": {side: dict(parent=f"{side}_wrist_roll_rubber_hand", base=[0.04, 0, 0], approach=[1, 0, 0], closing=[0, 1, 0],
                      drop_meshes=[f"{side}_wrist_roll_rubber_hand"], wrist=(f"{side}_wrist_roll_link", [0, 0, 0]))
           for side, s in SIDES},
    "h1": {side: dict(parent="pelvis", base=[0.3245, 0.214 * s, 0.0881], approach=[1, 0, 0], closing=[0, 1, 0])  # no hands: at the forearm's end
           for side, s in SIDES},
    "h1_2": {side: dict(parent=f"{side}_wrist_yaw_link", base=[0.054, 0, 0], approach=[1, 0, 0], closing=[0, 1, 0],  # replaces the 5-finger hand
                        drop_meshes=[f"{side[0].upper()}_hand_base_link"], drop_children=True)
             for side, s in SIDES},
    "t2": {side: dict(parent=f"{side}_wrist_roll_link", base=[0, 0, 0], approach=[0, s, 0], closing=[1, 0, 0],  # replaces the solid hand
                      drop_meshes=[f"{side}_wrist_roll_link_with_hand", f"{side}_wrist_roll_link_collision"])
           for side, s in SIDES},
    # Tien Kung 2 Lite has no wrists or hands: at the forearm's end, 0.34 m down its elbow link (the mesh ends at 0.355)
    "tienkung": {side: dict(parent=f"elbow_pitch_{side[0]}_link", base=[0, 0, -0.34], approach=[0, 0, -1], closing=[1, 0, 0])
                 for side, s in SIDES},
}
# The carry pose keeps this fraction of the policy's own swing on a closed gripper's arm (0 = held still). Tien Kung's
# policy balances with its arms: held still (0), it fell 1.9 s into a right-hand carry (re-run 2026-11-12; the left-hand
# carry stayed up); at full swing the box slid 4.7 cm. Its
# gripper points down, so the box hangs in the pads' plane and creeps with the swing (0.2 kg, 0.5 m/s, 2026-11-12): kept
# 0.30, the right hand's box slid 20 mm in 30 s; kept 0.15, 10.5 mm in 30 s and 19 mm in 60 s (21 mm while turning), no
# fall. The left hand creeps faster: at 0.15 it passed the 3 cm "held" limit after about 40 s (at 0.10 too).
CARRY_SWING = {"tienkung": 0.15}
# Each arm, as plain data for robot_task: joints, shoulder to wrist (the carry pose holds the ones the policy commands;
# robot_task's IK moves them); reach_at, [forward, left] m in the root's frame: where an object sits for that hand to
# reach it pointing down (the middle of the IK residual sweep's reachable patch); reach_z, [low, high] m above the floor:
# the grasp heights that spot was measured to work for. T2's: robot_task's sweep.
ARMS = {
    "t2": {side: dict(joints=[f"{side}_{j}_joint" for j in ("shoulder_pitch", "shoulder_roll", "elbow_pitch", "elbow_yaw", "wrist_pitch",
                                                            "wrist_yaw", "wrist_roll")], reach_at=[0.29, 0.22 * s], reach_z=[0.8, 1.0])
           for side, s in SIDES},
    # G1 (arm joints since 2026-11-12): 1.3 m tall, and its wrist only rolls: pointing down at 0.8-1.0 m it reached 4 grid
    # points in all, none at all three heights. Its arms move (robot_task can set their targets), but it does not pick.
    "g1": {side: dict(joints=[f"{side}_{j}_joint" for j in ("shoulder_pitch", "shoulder_roll", "shoulder_yaw", "elbow", "wrist_roll")],
                      reach_at=None) for side, s in SIDES},
    # H1-2 (arm joints added, add_arm_joints; swept 2026-11-12): standing, it cannot reach 0.8 m (a 0.75 m table's object)
    # anywhere 0.25 m or more ahead of its hips, even with the gripper tilted 60 deg; closer in, its hip and thigh meet the
    # table edge (robot_task: stuck 0.37 m short). At counter height it can: 0.25-0.40 m ahead pointing down at 0.9 m;
    # (0.30, 0.25) reaches within 1 mm at 0.90-0.95 m, 1.3 cm off at 0.85 m and 1.6 cm at 1.0 m.
    "h1_2": {side: dict(joints=[f"{side}_{j}_joint" for j in ("shoulder_pitch", "shoulder_roll", "shoulder_yaw", "elbow_pitch", "elbow_roll",
                                                              "wrist_pitch", "wrist_yaw")], reach_at=[0.30, 0.25 * s], reach_z=[0.9, 0.95])
             for side, s in SIDES},
    # No wrist: the forearm points the gripper, and it points down only in patches no wider than one height.
    "tienkung": {side: dict(joints=[f"{j}_{side[0]}_joint" for j in ("shoulder_pitch", "shoulder_roll", "shoulder_yaw", "elbow_pitch")],
                            reach_at=None) for side, s in SIDES},
    # Galbots, swept 2026-11-12 (robot standing in its pose, 5 cm grid, restarts): S1 reaches 0-0.80 m ahead and 0-0.60 m
    # out at all three heights, One Golf 0-0.65 m and 0-0.60 m; reach_at is the grid point with all 8 neighbours reachable,
    # nearest the patch's middle. The arms are mirror images: measured on the right, mirrored for the left.
    **{key: {side: dict(joints=[f"{side}_arm_joint{k}" for k in range(1, 8)], reach_at=[ahead, 0.30 * s], reach_z=[0.8, 1.0])
             for side, s in SIDES} for key, ahead in (("galbot_s1", 0.45), ("galbot_one", 0.35))},
}
# The makers' own grippers, as their MJCFs publish them: one position servo (joint), the linkage tied to it by the
# MJCF's joint equalities. robot_spec renames the servo <side>_augur_finger and adds the grasp point site
# <side>_augur_grip, so Gripper drives them like Augur's. ctrl: the servo targets (rad) of a full close and a full
# opening. Grasp point: on `body` at `pos`, frame as GRIPPERS' (approach, closing), where a 4 cm object sits between the
# pads. jaws: names (or name prefixes) of the geoms of each jaw; the grip force is their contact force, the width their
# gap, or with `contacts` (bodies on each jaw) the gap between those along the closing axis.
# Measured on the models (2026-11-11): S1 closes one jaw onto a fixed one (8.3 cm open to 0.3 cm closed between its
# contact frames; its jaw meshes include thin plates that mj_geomDistance reads as touching, hence the frames), the pads
# 2-4 cm off the gripper's axis. One Golf's fingers close symmetrically (12.5 cm to 0) about the maker's TCP.
# Pad friction 1.5: One Golf's fingertip material (its README); S1 publishes none, the same is used.
# n_per_nm: grip force per jaw per N m of servo torque, holding the 4 cm test box with the servo at its limit (2026-11-12):
# S1 1696 N at 50 N m (its MJCF's servo through a short linkage: it would crush most things), One Golf 55 N at 5 N m.
# Gripper.limit_force caps a pick through it (approximate: the linkage's ratio changes with the opening).
NATIVE_GRIPPERS = {
    "galbot_s1": {side: dict(joint=f"{side}_active_joint1", ctrl=(1.636, 0.0), body=f"{side}_gripper_base_link",
                             pos=[0.11, -0.036 * s, -0.074], approach=[1, 0, 0], closing=[0, 0, 1],
                             jaws=([f"{side}_active_link2_collision"],
                                   [f"{side}_gripper_base_link_collision_{side}_gripper_base_link_part{n}" for n in parts]),
                             contacts=(f"{side}_active_contact_link", f"{side}_fixed_contact_link"), n_per_nm=33.9)
                  for (side, s), parts in zip(SIDES, ((1, 7, 8), (3, 6, 8)))},
    "galbot_one": {side: dict(joint=f"{side}_gripper_joint", ctrl=(1.703, 0.0), body=f"{side}_gripper_base_link",
                              pos=[0.14, 0, 0], approach=[1, 0, 0], closing=[0, 0, 1],
                              jaws=([f"{side}_gripper_r_finger_link_collision"], [f"{side}_gripper_l_finger_link_collision"]), n_per_nm=11.0)
                   for side, _ in SIDES},
}
# Arm joints for the Unitree walking models, whose upper body is welded rigid (add_arm_joints): the maker's full model
# gives each joint's body, axis and range, its URDF the effort limit (N m); armature, damping and friction loss are what
# every leg joint of the walking model has (read from it). UnitreePolicy holds them at 0 (the walking model's pose) with
# kp = ARM_KP_PER_NM x effort, kd likewise.
UNITREE_ARMS = {
    # G1's model has the arm joints (ROBOTS): its waist is welded and every hinge joint gets g1_12dof's dynamics (its
    # legs' armature, damping and friction loss, read from that file).
    "g1": dict(weld=["waist_yaw_joint"], dynamics_from="unitree_rl_gym/resources/robots/g1_description/g1_12dof.xml",
               effort={"shoulder_pitch": 25.0, "shoulder_roll": 25.0, "shoulder_yaw": 25.0, "elbow": 25.0, "wrist_roll": 25.0}),  # g1_23dof_rev_1_0.urdf
    "h1_2": dict(full="unitree_rl_gym/resources/robots/h1_2/h1_2.xml",
                 effort={"shoulder_pitch": 40.0, "shoulder_roll": 40.0, "shoulder_yaw": 18.0, "elbow_pitch": 18.0, "elbow_roll": 19.0,
                         "wrist_pitch": 19.0, "wrist_yaw": 19.0}),  # h1_2.urdf
}
ARM_KP_PER_NM, ARM_KD_PER_NM = 5.0, 0.1  # shoulders 200 / 4: the policy's own hip gains are 200 / 2.5
NATIVE_PAD_FRICTION = 1.5
NATIVE_OPENING_M = {"galbot_s1": 0.083, "galbot_one": 0.125}  # the jaws' gap at a full opening (Gripper.state, measured)
# How far the jaws reach past the grasp point along the approach axis, the most over a full close (measured 2026-11-12;
# Augur's gripper: 0.025 m at any opening). S1's jaw swings out mid-stroke; One Golf's fingertips swing forward as they close.
NATIVE_TIP_M = {"galbot_s1": 0.030, "galbot_one": 0.046}
# The makers' servos follow slower than Augur's (One Golf's: kp 100, kv 20 Nm/rad, 5 N m), so the hand-over test object
# stays pinned longer for them: at HANDOVER_S, One Golf's fingers had not yet reached a 4 cm object and it fell.
NATIVE_HANDOVER_S = 1.0
HOLD_SIZE = [0.02, 0.02, 0.03]  # half sizes (gripper X, Y = closing, Z = approach) of the test object: 4 x 4 x 6 cm
HOLD_KG = 0.2
# Measured payload per robot: the HOLD_SIZE box at this mass, closed in the right gripper at t = 0 and carried 12 s at
# 0.5 m/s on a flat floor (grasp_check's closed run): "held" stays within 3 cm of the grasp point, "dropped" does not
# (None: nothing up to 2 kg, the heaviest tried, was dropped). A robot missing here was not measured.
PAYLOAD_KG = {
    # Augur's gripper widened to 12 cm (2026-11-12): T2, G1, H1, H1-2 and Tien Kung re-measured, unchanged.
    "h1": {"held": 1.0, "dropped": 2.0, "measured": "box carried at 0.5 m/s, 12 s, 2026-11-11"},
    # G1 and H1-2 again with their arm joints on PD (add_arm_joints), 2026-11-12: unchanged
    **{key: {"held": 1.0, "dropped": 2.0, "measured": "box carried at 0.5 m/s, 12 s, arm joints held on PD, 2026-11-12"} for key in ("g1", "h1_2")},
    # 2026-11-12, 0.2 / 1 / 2 kg (and 0.2 kg for 20 s): T2 in the carry pose, Galbots' own grippers; Tien Kung lost 1 kg (5 cm slide)
    **{key: {"held": 2.0, "dropped": None, "measured": "box carried at 0.5 m/s, 12 s, 2026-11-12"} for key in ("t2", "galbot_s1", "galbot_one")},
    "tienkung": {"held": 0.2, "dropped": 1.0, "measured": "box carried at 0.5 m/s, 12 s (0.2 kg also 20 s), carry swing 0.15, 2026-11-12",
                 # how long a 0.2 kg box stayed within 3 cm of the grasp point at 0.5 m/s (60 s runs; CARRY_SWING)
                 "held_for_s": {"right": 60, "left": 40},
                 "limit": "the left hand's 0.2 kg box creeps past 3 cm after about 40 s of walking; the right hand's stayed within 2 cm over 60 s"},
}
# The test object is held at the grasp point this long after t = 0, so a gripper can close on it: from a 12 cm opening
# the fingers take 0.4 s to reach the 4 cm box (0.3 s while the gripper opened 8 cm).
HANDOVER_S = 0.5

# ---- frames ---------------------------------------------------------------------------------------
Q_TO_MJ = np.array([math.sqrt(0.5), math.sqrt(0.5), 0.0, 0.0])  # wxyz, +90 deg about X: Augur -> MuJoCo
Q_TO_AUGUR = Q_TO_MJ * [1, -1, -1, -1]


def to_mj(p, floor_h: float) -> np.ndarray:
    p = np.asarray(p, float)
    return np.stack([p[..., 0], -p[..., 2], p[..., 1] - floor_h], axis=-1)


def to_augur(p, floor_h: float) -> np.ndarray:
    p = np.asarray(p, float)
    return np.stack([p[..., 0], p[..., 2] + floor_h, -p[..., 1]], axis=-1)


def qmul(a, b) -> np.ndarray:
    """Hamilton product of wxyz quaternions (broadcasts over leading axes)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    aw, ax, ay, az = np.moveaxis(a, -1, 0)
    bw, bx, by, bz = np.moveaxis(b, -1, 0)
    return np.stack([aw * bw - ax * bx - ay * by - az * bz, aw * bx + ax * bw + ay * bz - az * by,
                     aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw], axis=-1)


def quat_to_augur_xyzw(q_mj) -> np.ndarray:
    q = qmul(Q_TO_AUGUR, q_mj)
    return np.concatenate([q[..., 1:], q[..., :1]], axis=-1)


def yaw_quat(yaw: float) -> np.ndarray:
    return np.array([math.cos(yaw / 2), 0.0, 0.0, math.sin(yaw / 2)])


# ---- scene ----------------------------------------------------------------------------------------
def heightfield(points, floor_h: float, top_m: float, cell: float = CELL_M, margin: float = 1.0, min_hits: int = 2):
    """(heights [nrow, ncol] metres above the floor, x0, y0) in MuJoCo xy from Augur-frame points.
    A cell is its min_hits-th highest point under top_m above the floor; a cell with fewer points is
    floor (ponytail: drops lone floaters and treats capture holes as floor; fine at mesh-sample density).
    Row r is y = y0 + r*cell, column c is x = x0 + c*cell."""
    mj = to_mj(points, floor_h)
    mj = mj[(mj[:, 2] < top_m) & (mj[:, 2] > -1.0)]
    if not len(mj):
        raise ValueError("no scene geometry below the robot's height")
    lo = mj[:, :2].min(axis=0) - margin
    hi = mj[:, :2].max(axis=0) + margin
    ncol, nrow = (np.ceil((hi - lo) / cell).astype(int) + 1)
    col = np.clip(((mj[:, 0] - lo[0]) / cell).round().astype(int), 0, ncol - 1)
    row = np.clip(((mj[:, 1] - lo[1]) / cell).round().astype(int), 0, nrow - 1)
    flat = row * ncol + col
    order = np.lexsort((mj[:, 2], flat))  # by cell, then height
    flat, z = flat[order], mj[order, 2]
    last = np.r_[np.nonzero(np.diff(flat))[0], len(flat) - 1]  # each cell's highest point
    first = np.r_[0, last[:-1] + 1]
    keep = last - first + 1 >= min_hits
    top = np.zeros(nrow * ncol)
    top[flat[last[keep]]] = z[last[keep] - (min_hits - 1)]  # the min_hits-th highest: one stray point never sets a cell
    return top.reshape(nrow, ncol).astype(np.float32), float(lo[0]), float(lo[1])


def write_hfield(path: Path, heights: np.ndarray) -> None:
    """MuJoCo's custom heightfield file: int32 nrow, int32 ncol, float32 data (row-major).
    MuJoCo normalises the data to [0, 1] on load; scene_spec scales it back with size[2]."""
    with open(path, "wb") as out:
        np.array(heights.shape, np.int32).tofile(out)
        np.ascontiguousarray(heights, np.float32).tofile(out)


def load_points(job: Path, out: Path):
    """(Augur-frame surface points, floor height, provenance) from the job's collision geometry:
    collision.obj (+ collision.json floor), else the scene-detail mesh, else a collision mesh built
    now from the job's LiDAR frames / scene.ply (collision_mesh.build, into <out>/collision)."""
    import open3d as o3d
    from collision_mesh import build, floor_plane

    report = None
    if (job / "collision.obj").is_file():
        path = job / "collision.obj"
        if (job / "collision.json").is_file():
            report = json.loads((job / "collision.json").read_text())
    elif (job / "scene-detail.ply").is_file():
        path = job / "scene-detail.ply"
    else:
        report = build(job, out / "collision")
        path = out / "collision" / "collision.obj"
    mesh = o3d.io.read_triangle_mesh(str(path))
    if not mesh.has_triangles():
        raise ValueError(f"{path.name} has no triangles")
    floor = (report or {}).get("floor") or floor_plane(mesh)
    if floor is None:
        raise ValueError(f"{path.name}: no horizontal floor found; robot_sim needs a room or corridor scan")
    # Surface samples, not vertices: a decimated collision.obj has metre-long wall triangles.
    area = mesh.get_surface_area()
    n = int(min(max(area / (CELL_M / 2) ** 2, len(mesh.vertices)), 12_000_000))
    points = np.asarray(mesh.sample_points_uniformly(n).points)
    points = np.concatenate([points, np.asarray(mesh.vertices)])
    return points, float(floor["height_m"]), {"geometry": path.name, "floor": floor, "surface_samples": n}


GRID_KEYS = ("heights", "seen", "known", "ceiling", "boxes", "filled", "floor")
FLOOR_MEDIAN = 5  # cells; median filter on the floor cells of the heightfield (build_grid)
FLOAT_VOXEL_M = 0.05  # voxel size for telling floating blobs from structure
FLOAT_MIN_VOXELS = 400  # a blob this big (~1 m2 of surface) stays even if it touches nothing


def drop_floaters(points, floor_h: float, voxel: float = FLOAT_VOXEL_M, min_voxels: int = FLOAT_MIN_VOXELS, top_m: float = 3.5):
    """(points, report) with floating blobs removed: reconstruction debris in mid-air that touches neither
    the floor nor anything big. Points up to top_m above the floor are voxelised; 26-connected voxel
    blobs that reach the floor layer (below STEP_M) or have min_voxels or more stay, so walls, desks on
    legs, shelves within a voxel of their wall and things hanging from the ceiling (joined to it) stay.
    ponytail: a small object scanned without its support (a box seen only from the top) goes too."""
    from scipy import ndimage

    mj = to_mj(points, floor_h)
    inside = np.nonzero((mj[:, 2] > -1.0) & (mj[:, 2] < top_m))[0]
    if not len(inside):
        return points, {"floating_blobs_dropped": 0, "points_dropped": 0}
    lo = mj[inside].min(axis=0)
    idx = np.floor((mj[inside] - lo) / voxel).astype(np.int32)
    occupied = np.zeros(idx.max(axis=0) + 1, bool)
    occupied[tuple(idx.T)] = True
    labels, n = ndimage.label(occupied, structure=np.ones((3, 3, 3), bool))
    del occupied
    keep = np.bincount(labels.ravel(), minlength=n + 1) >= min_voxels
    floor_layer = max(1, int(np.ceil((STEP_M - lo[2]) / voxel)))
    keep[np.unique(labels[:, :, :floor_layer])] = True
    keep[0] = False
    gone = inside[~keep[labels[tuple(idx.T)]]]
    ok = np.ones(len(points), bool)
    ok[gone] = False
    return points[ok], {"floating_blobs_dropped": int(n - keep.sum()), "points_dropped": int(len(gone)),
                        "rule": f"{voxel} m voxels; dropped: not reaching {STEP_M} m above the floor and under {min_voxels} voxels"}


def build_grid(points, floor_h: float, top_m: float) -> dict:
    """The scene for one robot height: heightfield (overhangs taken out), observed and known cells,
    the underside height of overhangs (ceiling, inf where nothing hangs) and the overhang boxes.
    "filled" (bool): cells whose height was inferred, capture holes given the nearest captured floor's height
    (walked_floor adds the walk band's); "known" says the planner may route there, "filled" that the height
    underfoot is not measured. "floor" (bool): cells with measured floor, the sources of filled heights; it is
    not the walkable area."""
    heights, x0, y0 = heightfield(points, floor_h, top_m)
    if heights.size > 25_000_000:  # ponytail: refuse rather than coarsen; a 125 m square at 2.5 cm
        raise ValueError(f"scene is too large for a {CELL_M} m heightfield ({heights.shape[1]} x {heights.shape[0]} cells)")
    seen = observed_cells(points, floor_h, top_m, x0, y0, heights.shape)
    heights, ceiling, boxes = overhangs(points, floor_h, top_m, heights, x0, y0)
    from scipy import ndimage

    # A capture hole inside scanned floor (known_floor's closing: unseen, narrower than HOLE_M) is floor at the
    # height of the nearest captured floor, not at floor_h. A scan's floor is not one plane (b55e9c11's corridor
    # runs up to 7 cm under its fitted plane), and holes at floor_h were steps that tripped K1 (fit 581865b3).
    # Only the height changes: seen and known stay. Sources are cells with measured floor-level points and
    # nothing higher (under STEP_M), so a wall foot, a table leg or the floor_h under a desk never sets a hole,
    # and only within HOLE_M, so a hole by a thin wall does not take the next room's or another storey's floor.
    # Filled before the floor median, so the holes do not pull the floor round them to floor_h.
    # Wider holes stay at floor_h, except on the person's walk band, which walked_floor fills the same way.
    known = known_floor(seen)
    flat, z = _cells(points, floor_h, top_m, x0, y0, heights.shape)
    floor = (np.bincount(flat[np.abs(z) < STEP_M], minlength=heights.size) >= 2).reshape(heights.shape) & (np.abs(heights) < STEP_M)
    filled = known & ~seen & floor.any()
    if filled.any():
        dist, near = ndimage.distance_transform_edt(~floor, return_distances=True, return_indices=True)
        filled &= dist * CELL_M <= HOLE_M
        heights = np.where(filled, heights[near[0], near[1]], heights).astype(np.float32)
    # Floor scan noise (about +-1 cm, p99 3 cm on a LiDAR corridor) is not real relief: robots on small foot
    # spheres (Unitree G1, H1) fell standing still on it. A 5 x 5 median (12.5 cm) on floor cells keeps
    # anything wider than ~6 cm (sills, cables, mats) and leaves walls and boxes alone.
    smooth = ndimage.median_filter(heights, FLOOR_MEDIAN)
    heights = np.where(heights < STEP_M, smooth, heights).astype(np.float32)
    # A bump under 2 x STEP_M tall and smaller than DEBRIS_M2 is a scan speck, not an object: one 8 cm cell
    # on a flush tile-to-carpet seam closed a 0.70 m doorway to a 0.66 m robot (b55e9c11).
    # ponytail: a real object under 10 x 10 x 16 cm is erased too; keep a hazard layer if that matters.
    patch, n = ndimage.label(heights >= STEP_M)
    if n:
        idx = np.arange(1, n + 1)
        speck = (ndimage.sum_labels(np.ones_like(heights), patch, idx) * CELL_M * CELL_M < DEBRIS_M2) & (
            ndimage.maximum(heights, patch, idx) < 2 * STEP_M)
        heights = np.where(np.r_[False, speck][patch], np.minimum(smooth, STEP_M - 0.01), heights).astype(np.float32)
    return {"heights": heights, "x0": x0, "y0": y0, "floor_h": floor_h, "seen": seen, "known": known,
            "ceiling": ceiling, "boxes": boxes, "filled": filled, "floor": floor}


TRACK_M = 1.0  # unscanned floor this close to where the person walked counts as floor (scanned obstacles still block)


def walked_floor(job: Path, grid: dict) -> dict:
    """The grid with `known` extended by the capture's own track (walk_path.json): the person walked there, so
    there is floor, even where the phone (held forward) never saw it. Without this, unscanned bands across
    a corridor cut the known floor into islands no route could cross."""
    from scipy import ndimage

    try:
        track = np.array(json.loads((job / "walk_path.json").read_text())["position"], float)
    except (OSError, ValueError, KeyError):
        return grid
    mj = to_mj(track, grid["floor_h"])
    walked = np.zeros(grid["known"].shape, bool)
    col = np.round((mj[:, 0] - grid["x0"]) / CELL_M).astype(int)
    row = np.round((mj[:, 1] - grid["y0"]) / CELL_M).astype(int)
    ok = (row >= 0) & (row < walked.shape[0]) & (col >= 0) & (col < walked.shape[1])
    walked[row[ok], col[ok]] = True
    near = ndimage.distance_transform_edt(~walked) * CELL_M <= TRACK_M
    # The band's holes are floor at the captured floor's height within HOLE_M, as build_grid's closing holes are:
    # left at floor_h they were 6-8 cm steps beside K1's ankle (contacts at 9.5-9.7 s on 01c71bab and 581865b3).
    band, heights, filled = near & ~grid["known"], grid["heights"], grid["filled"]
    if band.any() and grid["floor"].any():
        dist, idx = ndimage.distance_transform_edt(~grid["floor"], return_distances=True, return_indices=True)
        band &= dist * CELL_M <= HOLE_M
        heights = np.where(band, heights[idx[0], idx[1]], heights).astype(np.float32)
        filled = filled | band
    return {**grid, "heights": heights, "filled": filled, "known": grid["known"] | near,
            "provenance": {**grid["provenance"], "known_from_track_m2": round(float((near & ~grid["known"]).sum()) * CELL_M**2, 1)}}


def scene_grid(job: Path, out: Path, top_m: float) -> dict:
    """build_grid for a job's scene plus "provenance", cached in <job>/robot_sim/cache per top height:
    loading and gridding a big scan takes ~55 s, and placing a robot (a short settle run) should not pay
    that every time. The cache is dropped when the job's geometry files change."""
    sources = [job / name for name in ("collision.obj", "collision.json", "scene-detail.ply", "scene.ply") if (job / name).is_file()]
    stamp = max((p.stat().st_mtime_ns for p in sources), default=0)
    cache = job / "robot_sim" / "cache" / f"grid7-{round(top_m * 100)}cm.npz"  # grid7: capture holes at the captured floor's height
    try:
        with np.load(cache) as z:
            if int(z["stamp"]) == stamp:
                return walked_floor(job, {**{k: z[k] for k in GRID_KEYS}, "x0": float(z["x0"]), "y0": float(z["y0"]), "floor_h": float(z["floor_h"]),
                                         "provenance": {**json.loads(str(z["provenance"])), "grid_cache": cache.name}})
    except (OSError, KeyError, ValueError):
        pass
    points, floor_h, provenance = load_points(job, out)
    points, provenance["floaters"] = drop_floaters(points, floor_h)
    grid = build_grid(points, floor_h, top_m)
    cache.parent.mkdir(parents=True, exist_ok=True)
    part = cache.with_name(cache.stem + f".{os.getpid()}.npz")
    np.savez(part, **grid, stamp=stamp, provenance=json.dumps(provenance))
    part.replace(cache)
    return walked_floor(job, {**grid, "provenance": provenance})


def robot_spec(key: str):
    import mujoco

    info = ROBOTS[key]
    if info["policy"] == "booster":
        cfg = booster_task(key)
        path = Path(cfg.robot.mjcf_path.replace("{BOOSTER_ASSETS_DIR}", str(ROBOTS_DIR / "booster_assets")))
    else:
        path = ROBOTS_DIR / info["mjcf"]
    spec = mujoco.MjSpec.from_file(str(path))
    spec.meshdir = str((path.parent / (spec.meshdir or "")).resolve())  # absolute, so scene.xml loads from anywhere
    spec.texturedir = str((path.parent / (spec.texturedir or "")).resolve())
    ground = None
    for geom in list(spec.worldbody.geoms):
        if geom.type == mujoco.mjtGeom.mjGEOM_PLANE:
            ground = dict(friction=list(geom.friction), condim=int(geom.condim), solref=list(geom.solref), solimp=list(geom.solimp))
            spec.delete(geom)
    if info["policy"] == "base":
        wheeled_base(spec)
    add_arm_joints(spec, key)
    if not info.get("own_collision"):
        cover_visuals(spec)
    add_grippers(spec, key)  # after cover_visuals: its pads use SCENE_BIT, which cover_visuals checks is free
    add_native_grippers(spec, key)
    return spec, path, ground


def add_arm_joints(spec, key: str) -> int:
    """UNITREE_ARMS[key] onto a walking model. With `full`: its arm bodies are welded on, and each joint is added as the
    maker's full model has it (body, axis, position, range), with the walking model's leg armature and damping and a
    torque motor at the URDF's effort limit; the bodies, masses and the pose at 0 stay the walking model's. Without: the
    model has the arm joints; `weld` goes and every hinge gets the walking model's dynamics. Returns the arm joint count."""
    import mujoco

    arms = UNITREE_ARMS.get(key)
    if not arms:
        return 0
    on = mujoco.mjtLimited.mjLIMITED_TRUE
    if "full" not in arms:  # the model has them (G1): weld what the walking model never had, match its joint dynamics
        weld = set(arms.get("weld", ()))
        for element in [a for a in spec.actuators if a.target in weld] + [spec.joint(n) for n in weld]:
            spec.delete(element)
        walking = mujoco.MjModel.from_xml_path(str(ROBOTS_DIR / arms["dynamics_from"]))
        legs = [j for j in range(walking.njnt) if walking.jnt_type[j] == mujoco.mjtJoint.mjJNT_HINGE]
        dynamics = {mujoco.mj_id2name(walking, mujoco.mjtObj.mjOBJ_JOINT, j): (float(walking.dof_armature[walking.jnt_dofadr[j]]),
                    float(walking.dof_damping[walking.jnt_dofadr[j]]), float(walking.dof_frictionloss[walking.jnt_dofadr[j]])) for j in legs}
        if len(set(dynamics.values())) != 1:
            raise ValueError(f"{key}: the walking model's joints differ in armature / damping / friction loss; map them per joint")
        arm_dynamics = next(iter(dynamics.values()))  # the arms get what every leg joint has
        for joint in spec.worldbody.find_all(mujoco.mjtObj.mjOBJ_JOINT):
            if joint.type == mujoco.mjtJoint.mjJNT_HINGE:
                armature, damping, frictionloss = dynamics.get(joint.name, arm_dynamics)
                joint.armature, joint.frictionloss = armature, frictionloss
                joint.damping = [damping, 0.0, 0.0]  # MuJoCo 3.9: linear damping, then two higher-order terms
        count = 0
        for act in spec.actuators:
            effort = next((v for part, v in arms["effort"].items() if act.target.endswith(f"_{part}_joint")), None)
            if effort is not None:
                act.forcelimited, act.forcerange = on, [-effort, effort]
                count += 1
        return count
    full = mujoco.MjModel.from_xml_path(str(ROBOTS_DIR / arms["full"]))
    legs = {(float(j.armature), float(j.damping[0]), float(j.frictionloss))
            for j in spec.worldbody.find_all(mujoco.mjtObj.mjOBJ_JOINT) if j.type == mujoco.mjtJoint.mjJNT_HINGE}
    if len(legs) != 1:
        raise ValueError(f"{key}: the walking model's joints differ in armature / damping / friction loss: {legs}")
    armature, damping, frictionloss = legs.pop()  # the arms get what every leg joint has
    added = []
    for side, _ in SIDES:
        for part in arms["effort"]:
            name = f"{side}_{part}_joint"
            j = mujoco.mj_name2id(full, mujoco.mjtObj.mjOBJ_JOINT, name)
            added.append((name, j, spec.body(mujoco.mj_id2name(full, mujoco.mjtObj.mjOBJ_BODY, int(full.jnt_bodyid[j]))), arms["effort"][part]))
    for name, j, body, effort in added:  # every body looked up before anything is added (add_grippers)
        if body.joints:
            raise ValueError(f"{key}: {body.name} already has a joint")
        body.add_joint(name=name, type=mujoco.mjtJoint.mjJNT_HINGE, axis=full.jnt_axis[j].tolist(), pos=full.jnt_pos[j].tolist(),
                       limited=on, range=full.jnt_range[j].tolist(), armature=armature, damping=[damping, 0.0, 0.0], frictionloss=frictionloss)
        act = spec.add_actuator(name=name, target=name, trntype=mujoco.mjtTrn.mjTRN_JOINT)
        act.forcelimited, act.forcerange = on, [-effort, effort]
    return len(added)


NATIVE_SERVOS = "augur_native_servos"  # model text: Robot keeps every actuator as the model's own position servo


def wheeled_base(spec) -> None:
    """A planar-base MJCF (Galbot) made a free-moving robot: its base_x / base_y / base_yaw joints and their velocity
    actuators go, base_link gets the free joint BasePolicy drives, and the wheels turn frictionless (they carry the
    weight; BasePolicy's force stands in for their traction). The model keeps its own position servos (NATIVE_SERVOS)."""
    import mujoco

    names = ("base_x_joint", "base_y_joint", "base_yaw_joint")
    root = spec.body("base_link")  # looked up before anything is added (add_grippers)
    doomed = ([a for a in spec.actuators if a.target in names] + [s for s in spec.sensors if s.objname in names]  # jointvel sensors
              + [spec.joint(n) for n in names])
    wheels = [g for b in spec.worldbody.find_all(mujoco.mjtObj.mjOBJ_BODY) if "wheel" in b.name for g in b.geoms if g.conaffinity]
    if not wheels:  # both Galbots name their wheel bodies so; another model's casters would keep their friction
        raise ValueError("wheeled_base found no collision geom on a body named *wheel*")
    for element in doomed:
        spec.delete(element)
    root.add_freejoint()
    for geom in wheels:  # priority: a contact takes the higher-priority geom's condim (else the larger, the floor's 3)
        geom.condim, geom.priority = 1, 1
    spec.add_text(name=NATIVE_SERVOS, data="1")


def add_native_grippers(spec, key: str) -> int:
    """NATIVE_GRIPPERS[key] onto a robot spec: the servo renamed <side>_augur_finger, its close / open targets as numeric
    <side>_augur_finger_ctrl, each jaw's geoms renamed <side>_augur_jaw_a<k> / _b<k> (pad friction, torsional friction
    against spinning), the grasp point site <side>_augur_grip, and with `contacts` the sites <side>_augur_jaw_a / _b on
    the two contact bodies. Returns the number of grippers."""
    import mujoco

    grips = NATIVE_GRIPPERS.get(key, {})
    bodies = {side: spec.body(g["body"]) for side, g in grips.items()}  # every body looked up before anything is added
    contacts = {side: [spec.body(n) for n in g["contacts"]] for side, g in grips.items() if "contacts" in g}
    geoms = list(spec.worldbody.find_all(mujoco.mjtObj.mjOBJ_GEOM))
    for side, pair in contacts.items():
        for tag, body in zip("ab", pair):
            body.add_site(name=f"{side}_augur_jaw_{tag}")
    for side, g in grips.items():
        next(a for a in spec.actuators if a.target == g["joint"]).name = f"{side}_augur_finger"
        spec.add_numeric(name=f"{side}_augur_finger_ctrl", data=list(g["ctrl"]))
        if g.get("n_per_nm"):
            spec.add_numeric(name=f"{side}_augur_finger_n_per_nm", data=[g["n_per_nm"]])
        for tag, prefixes in zip("ab", g["jaws"]):
            jaw = [geom for geom in geoms if any(geom.name == p or geom.name.startswith(p + "_") for p in prefixes)]  # part1 is not part10
            if not jaw:
                raise ValueError(f"{key}: no geoms named {prefixes}")
            for k, geom in enumerate(jaw):
                geom.name, geom.condim = f"{side}_augur_jaw_{tag}{k}", 4
                geom.friction = [NATIVE_PAD_FRICTION, *list(geom.friction)[1:]]
                # Stiff contact, as add_grippers' pads: at the default softness S1's 50 N m servo closed its jaws
                # through a held 0.2 kg box (soft contacts scale with the light box's mass) and squeezed it out.
                geom.solref, geom.solimp, geom.solmix = [0.004, 1.0], [0.95, 0.99, 0.001, 0.5, 2.0], 100.0
        a, c = np.asarray(g["approach"], float), np.asarray(g["closing"], float)
        quat = np.zeros(4)
        mujoco.mju_mat2Quat(quat, np.column_stack([np.cross(c, a), c, a]).ravel())
        bodies[side].add_site(name=f"{side}_augur_grip", pos=g["pos"], quat=quat.tolist())
    return len(grips)


def _box_inertial(body, half, pos, mass: float) -> None:
    """Explicit inertial of a solid box (some robot models compile with inertiafromgeom off)."""
    body.explicitinertial, body.mass, body.ipos = True, mass, list(pos)
    x, y, z = np.square(half)
    body.inertia = [mass / 3 * (y + z), mass / 3 * (x + z), mass / 3 * (x + y)]


def add_grippers(spec, key: str) -> int:
    """GRIPPERS[key] onto a robot spec: what each gripper replaces goes, then come its bodies, slide joints,
    position actuators and grasp-point site. Returns the number of grippers added."""
    import mujoco

    box = mujoco.mjtGeom.mjGEOM_BOX
    on = mujoco.mjtLimited.mjLIMITED_TRUE
    # Every parent is looked up before anything is added, and what goes is deleted last: in MuJoCo 3.9, spec.body()
    # after bodies were added earlier in the tree returns a body that many places up it (T2's right gripper
    # landed on the elbow).
    mounts = [(side, mount, spec.body(mount["parent"])) for side, mount in GRIPPERS.get(key, {}).items()]
    doomed = []
    for side, mount, parent in mounts:  # the hand's visual, collision and cover_visuals copies share its mesh
        doomed += [g for g in parent.geoms if g.meshname in mount.get("drop_meshes", ())]
        doomed += list(parent.bodies) if mount.get("drop_children") else []
    for side, mount, parent in mounts:
        if "wrist" in mount:  # the bare link that the dropped mesh drew with the hand
            name, pos = mount["wrist"]
            spec.add_mesh(name=name, file=f"{name}.STL")
            parent.add_geom(type=mujoco.mjtGeom.mjGEOM_MESH, meshname=name, pos=pos, contype=0, conaffinity=0, density=0,
                            group=1, rgba=[0.7, 0.7, 0.7, 1])
        a, c = np.asarray(mount["approach"], float), np.asarray(mount["closing"], float)
        quat = np.zeros(4)
        mujoco.mju_mat2Quat(quat, np.column_stack([np.cross(c, a), c, a]).ravel())
        base = parent.add_body(name=f"{side}_augur_gripper", pos=mount["base"], quat=quat.tolist())
        base.add_site(name=f"{side}_augur_grip", pos=[0, 0, GRIP_POINT_Z])
        parts = [(base, GRIP_PALM[1], GRIP_PALM[0], 0.15)]  # palm
        for f, s in (("a", 1), ("b", -1)):
            name = f"{side}_augur_finger_{f}"
            finger = base.add_body(name=name, pos=[0, 0.006 * s, 0.03])  # at q = 0 the pads touch
            # Light damping and armature: stable at the 500 Hz physics step and quick to follow a held object as the
            # arm swings (at 100 N s/m a finger lagged, lost contact and the box slipped out). Gripper.set ramps
            # the target instead, so a closing finger never crosses an object between two contact checks.
            finger.add_joint(name=name, type=mujoco.mjtJoint.mjJNT_SLIDE, axis=[0, s, 0], limited=on, range=[0, GRIP_OPEN_M / 2],
                             damping=4.0, armature=0.01)
            parts.append((finger, GRIP_FINGER[1], GRIP_FINGER[0], 0.04))  # finger
        # One motor drives both fingers, coupled like a rack and pinion (finger b = finger a), so a held object
        # stays centred. With a servo per finger, T2's arm swing pushed the box into the finger already at its force
        # limit; that finger gave way, the other lost grip, and the box ratcheted out along the pads.
        couple = spec.add_equality(type=mujoco.mjtEq.mjEQ_JOINT, name1=f"{side}_augur_finger_b", name2=f"{side}_augur_finger_a")
        couple.data[:5] = [0, 1, 0, 0, 0]
        couple.solref = [0.004, 1.0]
        act = spec.add_actuator(name=f"{side}_augur_finger", target=f"{side}_augur_finger_a", trntype=mujoco.mjtTrn.mjTRN_JOINT)
        act.set_to_position(kp=4000.0)  # ctrl = half the opening, m; the force splits over the two pads
        act.ctrllimited, act.ctrlrange = on, [0, GRIP_OPEN_M / 2]
        act.forcelimited, act.forcerange = on, [-2 * GRIP_FORCE_N, 2 * GRIP_FORCE_N]
        for body, half, pos, mass in parts:
            _box_inertial(body, half, pos, mass)
            # Rubber pads; touch objects and the scene only. MuJoCo's contacts are soft: at the default stiffness
            # (solref 0.02 s) a box hanging in T2's gripper crept out along the pads in ~2 s. The pads set a
            # stiff contact (solmix: theirs wins over the other geom's).
            body.add_geom(type=box, size=half, pos=pos, contype=OBJECT_BIT, conaffinity=OBJECT_BIT | SCENE_BIT, density=0,
                          condim=4, friction=[1.2, 0.02, 0.0001], solref=[0.004, 1.0], solimp=[0.95, 0.99, 0.001, 0.5, 2.0],
                          solmix=100.0, group=3)
            body.add_geom(type=box, size=half, pos=pos, contype=0, conaffinity=0, density=0, group=2, rgba=[0.15, 0.15, 0.17, 1])
    for element in doomed:
        spec.delete(element)
    return len(mounts)


class Gripper:
    """A compiled robot's grippers, Augur's (add_grippers) or the maker's (add_native_grippers): opening 0-1 per hand in,
    width and grip force out. Both are one position servo, <side>_augur_finger, driven between the targets of a full
    close and a full opening (numeric <side>_augur_finger_ctrl; Augur's: 0 to GRIP_OPEN_M / 2, half the width).
    sides: side -> (servo, qpos addresses of its joint and the joints tied to it, grasp point site). links: side -> the
    collision geoms of the gripper's body and every body below it (jaws and linkage: whatever can hold an object)."""

    def __init__(self, robot):
        import mujoco

        m = self.m = robot.m
        name = lambda kind, n: mujoco.mj_name2id(m, kind, n)
        self.sides, self.ctrl, self.coupled, self.jaws, self.contacts = {}, {}, {}, {}, {}
        self.links, self.slabs, self.force_range, self.n_per_nm = {}, {}, {}, {}
        self.robot_bodies = set(robot.bodies)
        for side, _ in SIDES:
            act = name(mujoco.mjtObj.mjOBJ_ACTUATOR, f"{side}_augur_finger")
            if act < 0:
                continue
            k = name(mujoco.mjtObj.mjOBJ_NUMERIC, f"{side}_augur_finger_ctrl")
            self.ctrl[side] = tuple(map(float, m.numeric_data[m.numeric_adr[k]:m.numeric_adr[k] + 2])) if k >= 0 else (0.0, GRIP_OPEN_M / 2)
            # The servo's joint, then each joint a joint equality ties to it (obj1 - ref1 = c0 + c1 (obj2 - ref2)), as
            # (qpos address, offset, gain): its position is offset + gain x the servo joint's.
            j = int(m.actuator_trnid[act, 0])
            rows = [(int(m.jnt_qposadr[j]), 0.0, 1.0)]
            for e in range(m.neq):
                if m.eq_type[e] != mujoco.mjtEq.mjEQ_JOINT or j not in (m.eq_obj1id[e], m.eq_obj2id[e]):
                    continue
                c0, c1 = map(float, m.eq_data[e, :2])
                if np.any(m.eq_data[e, 2:5]):
                    raise ValueError(f"gripper joint equality {e} is not linear; Gripper.reset only rebuilds linear ones")
                y, x = (int(m.jnt_qposadr[o]) for o in (m.eq_obj1id[e], m.eq_obj2id[e]))
                y0, x0 = float(m.qpos0[y]), float(m.qpos0[x])
                rows.append((y, y0 + c0 - c1 * x0, c1) if m.eq_obj2id[e] == j else (x, x0 - (y0 + c0) / c1, 1 / c1))
            self.coupled[side] = rows
            self.sides[side] = (act, np.array([r[0] for r in rows]), name(mujoco.mjtObj.mjOBJ_SITE, f"{side}_augur_grip"))
            jaws = [[g for g in range(m.ngeom) if (mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, g) or "").startswith(f"{side}_augur_jaw_{t}")]
                    for t in "ab"]
            self.force_range[side] = m.actuator_forcerange[act].copy()
            base = int(m.site_bodyid[self.sides[side][2]])
            below = {base}
            for b in range(base + 1, m.nbody):  # bodies are numbered depth-first: a body's descendants follow it
                if m.body_parentid[b] in below:
                    below.add(b)
            self.links[side] = [g for g in range(m.ngeom) if m.geom_bodyid[g] in below and (m.geom_contype[g] or m.geom_conaffinity[g])]
            if all(jaws):  # the maker's gripper
                self.jaws[side] = jaws
                pair = [name(mujoco.mjtObj.mjOBJ_SITE, f"{side}_augur_jaw_{t}") for t in "ab"]
                if min(pair) >= 0:  # its contact frames give the width
                    self.contacts[side] = pair
                else:  # else the gap between the jaws' hulls along the closing axis (their mesh vertices or box corners)
                    self.slabs[side] = [[(g, self._corners(g)) for g in jaw] for jaw in jaws]
                k = name(mujoco.mjtObj.mjOBJ_NUMERIC, f"{side}_augur_finger_n_per_nm")
                self.n_per_nm[side] = float(m.numeric_data[m.numeric_adr[k]]) if k >= 0 else None

    def _corners(self, g: int) -> np.ndarray:
        """A collision geom's hull points in its own frame: mesh vertices, or a box's corners."""
        import mujoco

        m = self.m
        if m.geom_type[g] == mujoco.mjtGeom.mjGEOM_MESH:
            i = m.geom_dataid[g]
            return m.mesh_vert[m.mesh_vertadr[i]:m.mesh_vertadr[i] + m.mesh_vertnum[i]].astype(float)
        return np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float) * m.geom_size[g]

    def limit_force(self, side: str, newtons: float | None = None) -> float:
        """Cap a hand's grip force at about `newtons` per pad (Augur's) or per jaw (the maker's: through the measured
        pad force per N m of servo torque, NATIVE_GRIPPERS n_per_nm, plus the servo joint's own friction loss, which
        the servo must beat to close at all; approximate: the linkage's ratio changes with the opening and the joint
        friction holds either way), for a fragile object; None restores the model's own limit. Returns the servo's
        force limit now set (N, or N m for a maker's hinge servo)."""
        act = self.sides[side][0]
        if newtons is None:
            self.m.actuator_forcerange[act] = self.force_range[side]
        else:
            if side in self.jaws and not self.n_per_nm.get(side):
                raise ValueError(f"no measured pad force per N m for the {side} gripper: cannot cap it")
            friction = float(self.m.dof_frictionloss[self.m.jnt_dofadr[self.m.actuator_trnid[act, 0]]])
            cap = 2.0 * newtons if side not in self.jaws else newtons / self.n_per_nm[side] + friction
            self.m.actuator_forcerange[act] = [-min(cap, float(np.abs(self.force_range[side]).max())),
                                               min(cap, float(np.abs(self.force_range[side]).max()))]
        self.m.actuator_forcelimited[act] = 1
        return float(np.abs(self.m.actuator_forcerange[act]).max())

    def _target(self, side: str, opening: float) -> float:
        closed, full = self.ctrl[side]
        return closed + float(np.clip(opening, 0, 1)) * (full - closed)

    def reset(self, d, side: str, opening: float) -> None:
        """Put a hand at `opening` (0 closed - 1 open) at once: the servo's target and its joints, linkage included."""
        act = self.sides[side][0]
        d.ctrl[act] = self._target(side, opening)
        for adr, offset, gain in self.coupled[side]:
            d.qpos[adr] = offset + gain * d.ctrl[act]

    def set(self, d, opening: dict, dt: float) -> None:
        """Move each hand's target toward `opening` (0 closed - 1 open): a full stroke in GRIP_OPEN_M / GRIP_SPEED_MPS (0.6 s)."""
        for side, (act, _, _) in self.sides.items():
            closed, full = self.ctrl[side]
            step = GRIP_SPEED_MPS / 2 * dt * (abs(full - closed) / (GRIP_OPEN_M / 2))
            d.ctrl[act] += np.clip(self._target(side, opening[side]) - d.ctrl[act], -step, step)

    def state(self, d) -> dict:
        """side -> (width between the pads m, grip force per pad N). Augur's: the fingers' travel and half the servo's
        force. The maker's: the gap between its contact frames along the closing axis (S1), or between the jaws' hulls
        along it (One Golf: mj_geomDistance read 0 on single frames there); and half the normal force of every contact
        between the gripper's links (jaws and linkage: One Golf lifted a cup on its inner knuckles) and anything not
        the robot (the held object, or a table they press on)."""
        import mujoco

        m, out, f6 = self.m, {}, np.zeros(6)
        for side, (act, q, site) in self.sides.items():
            if side not in self.jaws:
                out[side] = (float(d.qpos[q].sum()), abs(float(d.actuator_force[act])) / 2)
                continue
            closing = d.site_xmat[site].reshape(3, 3)[:, 1]
            if side in self.contacts:
                i, k = self.contacts[side]
                width = abs(float((d.site_xpos[i] - d.site_xpos[k]) @ closing))
            else:
                a, b = (np.concatenate([(v @ d.geom_xmat[g].reshape(3, 3).T + d.geom_xpos[g]) @ closing for g, v in jaw])
                        for jaw in self.slabs[side])
                width = max(a.min() - b.max(), b.min() - a.max(), 0.0)
            links, force = set(self.links[side]), 0.0
            for i, c in enumerate(d.contact[:d.ncon]):
                for mine, other in ((c.geom1, c.geom2), (c.geom2, c.geom1)):
                    if mine in links and m.geom_bodyid[other] not in self.robot_bodies:
                        mujoco.mj_contactForce(m, d, i, f6)
                        force += f6[0]
                        break
            out[side] = (max(float(width), 0.0), force / 2)
        return out


def gripper_info(key: str, grippers: Gripper) -> dict | None:
    """What a rollout's gripper columns mean for this robot, for outcome.json (simulate, robot_task): the gripper, its
    sides, opening, force limit, frame, width and force definitions and measured payload. None without grippers."""
    if not grippers.sides:
        return None
    info = {"model": "Augur's 2-finger parallel gripper (not the maker's hand): position-servo slide fingers, rubber pads",
            "sides": list(grippers.sides), "max_opening_m": GRIP_OPEN_M, "force_limit_n_per_finger": GRIP_FORCE_N,
            "width": "the two fingers' travel", "force_n": "half the finger servo's force, N per pad",
            "frame": "+Y closing, +Z approach (MENTRA_CLAW.md gripper frame); grasp point site <side>_augur_grip",
            "payload_kg": PAYLOAD_KG.get(key)}
    if grippers.jaws:  # the maker's gripper, not Augur's
        side = next(iter(grippers.jaws))
        info.update(model=f"{ROBOTS[key]['name']}'s own gripper, as its MJCF publishes it: one position servo, the linkage tied by joint equalities",
                    max_opening_m=NATIVE_OPENING_M[key], force_limit_n_per_finger=None,
                    servo_force_limit=float(abs(grippers.force_range[side]).max()),
                    servo_force_unit="N m (a hinge servo through the linkage)",
                    pad_force_per_servo_nm=grippers.n_per_nm.get(side),
                    width=("distance between the maker's two jaw contact frames along the closing axis" if grippers.contacts else
                           "gap between the two fingers' collision hulls along the closing axis"),
                    force_n="normal force of every contact between the gripper's links (jaws and linkage) and anything not the "
                            "robot (the held object, or a table they press on), halved: N per jaw")
    return info


SCENE_BIT = 1 << 4  # contype bit of the scene geom that only cover_visuals' copies answer to


def cover_visuals(spec) -> int:
    """Visual meshes with no collision shape of their own (G1's and H1-2's hands, T2's head, hip and
    shoulder covers) would pass through walls and the floor. Each gets a massless collision copy of the
    same mesh (MuJoCo collides it as its convex hull) that touches the scene only: contype 0, conaffinity
    SCENE_BIT, so no self-contact the walking policy never trained with. Feet are left as published (their
    collision shapes are what the policy stands on). Returns the number of copies."""
    import mujoco

    m = spec.compile()
    d = mujoco.MjData(m)
    mujoco.mj_forward(m, d)  # qpos0: legs straight, so the feet are the lowest collision geoms
    collide = [g for g in range(m.ngeom) if (m.geom_contype[g] or m.geom_conaffinity[g]) and m.geom_bodyid[g]]
    if any((m.geom_contype[g] | m.geom_conaffinity[g]) & SCENE_BIT for g in collide):
        raise ValueError("robot model already uses collision bit SCENE_BIT; pick another")
    low = {}
    for g in collide:
        low[m.geom_bodyid[g]] = min(low.get(m.geom_bodyid[g], np.inf), d.geom_xpos[g][2] - m.geom_rbound[g])
    lowest = min(low.values())
    feet = {mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, b) for b, z in low.items() if z < lowest + 0.05}
    added = 0
    for body in spec.worldbody.find_all(mujoco.mjtObj.mjOBJ_BODY):
        if body.name in feet:
            continue
        geoms = list(body.geoms)
        covered = {g.meshname for g in geoms if (g.contype or g.conaffinity) and g.type == mujoco.mjtGeom.mjGEOM_MESH}
        for g in geoms:
            if g.type != mujoco.mjtGeom.mjGEOM_MESH or g.contype or g.conaffinity or g.meshname in covered:
                continue
            body.add_geom(type=mujoco.mjtGeom.mjGEOM_MESH, meshname=g.meshname, pos=list(g.pos), quat=list(g.quat),
                          contype=0, conaffinity=SCENE_BIT, density=0, group=3)
            covered.add(g.meshname)
            added += 1
    return added


def scene_spec(key: str, heights=None, x0=0.0, y0=0.0, hfield_file: Path | None = None, cell: float = CELL_M, boxes=None):
    """Robot MJCF + the scene: a heightfield and overhang boxes, or (heights None) a flat plane at z = 0."""
    spec, path, ground = robot_spec(key)
    add_scene(spec, heights, x0, y0, hfield_file, cell, ground, boxes)
    return spec, path


def add_scene(spec, heights=None, x0=0.0, y0=0.0, hfield_file: Path | None = None, cell: float = CELL_M, ground=None, boxes=None):
    import mujoco

    ground = ground or dict(friction=[1.0, 0.005, 0.0001], condim=3, solref=[0.02, 1.0], solimp=[0.9, 0.95, 0.001, 0.5, 2.0])
    if heights is None:
        geom = spec.worldbody.add_geom(name="augur_floor", type=mujoco.mjtGeom.mjGEOM_PLANE, size=[0, 0, 1])
    else:
        nrow, ncol = heights.shape
        lo, hi = float(heights.min()), float(heights.max())
        rx, ry = (ncol - 1) * cell / 2, (nrow - 1) * cell / 2
        spec.add_hfield(name="augur_scene", file=str(hfield_file), size=[rx, ry, max(hi - lo, 1e-3), 0.1])
        geom = spec.worldbody.add_geom(name="augur_scene", type=mujoco.mjtGeom.mjGEOM_HFIELD, hfieldname="augur_scene",
                                       pos=[x0 + rx, y0 + ry, lo])
    geom.friction, geom.condim, geom.solref, geom.solimp = ground["friction"], ground["condim"], ground["solref"], ground["solimp"]
    geom.contype = 1 | SCENE_BIT  # cover_visuals' copies touch the scene and nothing else
    geom.rgba = [0.55, 0.55, 0.55, 1]
    for i, (x, y, z, hx, hy, hz) in enumerate(boxes if boxes is not None else ()):  # overhangs (overhangs())
        box = spec.worldbody.add_geom(name=f"augur_overhang_{i}", type=mujoco.mjtGeom.mjGEOM_BOX,
                                      pos=[float(x), float(y), float(z)], size=[float(hx), float(hy), float(hz)])
        box.friction, box.condim, box.solref, box.solimp = geom.friction, geom.condim, geom.solref, geom.solimp
        box.contype, box.rgba = geom.contype, geom.rgba
    return geom


# ---- control --------------------------------------------------------------------------------------
class Robot:
    """A compiled model with the robot's free joint, joints by name and actuators turned into torque
    motors (ctrl = torque), so every policy writes PD torques the same way."""

    def __init__(self, model):
        import mujoco

        self.m, self.d = model, mujoco.MjData(model)
        body = lambda j: mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_BODY, int(model.jnt_bodyid[j])) or ""
        loose = [j for j in range(model.njnt) if model.jnt_type[j] == mujoco.mjtJoint.mjJNT_FREE]
        free = [j for j in loose if not body(j).startswith("augur_")]  # augur_object: a graspable object, not the robot
        if len(free) != 1:
            raise ValueError(f"expected one free joint, found {len(free)}")
        self.root = int(model.jnt_bodyid[free[0]])
        self.q0, self.v0 = int(model.jnt_qposadr[free[0]]), int(model.jnt_dofadr[free[0]])
        self.bodies = [b for b in range(model.nbody) if self._is_robot(b)]
        self.joint_names = [mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_JOINT, j) for j in range(model.njnt) if j not in loose]
        self.limit = np.zeros(model.nu)
        for a in range(model.nu):
            if model.actuator_forcelimited[a]:
                self.limit[a] = np.abs(model.actuator_forcerange[a]).max()
            elif model.actuator_ctrllimited[a] and model.actuator_biastype[a] == 0:
                self.limit[a] = np.abs(model.actuator_ctrlrange[a]).max()
            else:
                j = model.actuator_trnid[a, 0]
                self.limit[a] = np.abs(model.jnt_actfrcrange[j]).max() if model.jnt_actfrclimited[j] else 500.0
        # Every actuator but the grippers' position servos (add_grippers) becomes a torque motor, unless the model keeps
        # its own servos (wheeled_base): pd then gives them position targets.
        native = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_TEXT, NATIVE_SERVOS) >= 0
        self.servo = np.array([native or "augur_finger" in (mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_ACTUATOR, a) or "")
                               for a in range(model.nu)], bool)
        motor = ~self.servo
        model.actuator_dyntype[motor] = 0
        model.actuator_gaintype[motor] = 0
        model.actuator_biastype[motor] = 0
        model.actuator_gainprm[motor] = 0
        model.actuator_gainprm[motor, 0] = 1
        model.actuator_biasprm[motor] = 0
        model.actuator_ctrllimited[motor] = 0
        self.act_joint = {mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_JOINT, int(model.actuator_trnid[a, 0])): a for a in range(model.nu)}

    def _is_robot(self, b: int) -> bool:
        while b and b != self.root:
            b = self.m.body_parentid[b]
        return b == self.root

    def qadr(self, names):
        import mujoco
        return np.array([self.m.jnt_qposadr[mujoco.mj_name2id(self.m, mujoco.mjtObj.mjOBJ_JOINT, n)] for n in names])

    def dadr(self, names):
        import mujoco
        return np.array([self.m.jnt_dofadr[mujoco.mj_name2id(self.m, mujoco.mjtObj.mjOBJ_JOINT, n)] for n in names])

    def pd(self, names, target, kp, kd, limit=None):
        """Torques for joints `names` toward `target`; actuators of other joints keep their ctrl. A model's own position
        servos (wheeled_base) take the target itself and their own gains."""
        q, v = self.d.qpos[self.qadr(names)], self.d.qvel[self.dadr(names)]
        acts = np.array([self.act_joint[n] for n in names])
        tau = np.asarray(kp) * (np.asarray(target) - q) - np.asarray(kd) * v
        lim = self.limit[acts] if limit is None else np.minimum(np.asarray(limit), self.limit[acts])
        ctrl = np.clip(tau, -lim, lim)
        servo = self.servo[acts]
        if servo.any():
            ctrl[servo] = np.broadcast_to(np.asarray(target, float), ctrl.shape)[servo]
        self.d.ctrl[acts] = ctrl


def booster_task(key: str):
    """booster_deploy's registered task config (importing its task module registers it once)."""
    root = str(ROBOTS_DIR / "booster_deploy")
    if root not in sys.path:
        sys.path.insert(0, root)
    import importlib
    from booster_deploy.utils.registry import get_task, list_tasks

    info = ROBOTS[key]
    if info["task"] not in list_tasks():
        importlib.import_module(f"tasks.locomotion.robots.{info['module']}")
    return get_task(info["task"])


class BoosterPolicy:
    """booster_deploy's own LocomotionPolicy behind a headless controller (MujocoController minus the
    viewer and stdin): same observations, same PD gains and effort limits, policy_dt 0.02, decimation 10."""

    def __init__(self, key: str, robot: Robot, cmd):
        import torch
        from booster_deploy.controllers.base_controller import BaseController

        torch.set_num_threads(1)
        cfg = booster_task(key)
        cfg.policy.device = "cpu"
        cfg.policy.enable_safety_fallback = False  # robot_sim records the fall itself
        names = list(cfg.robot.joint_names)
        self.robot, self.names, self.torch = robot, names, torch
        outer = self

        class Headless(BaseController):
            def update_state(self):
                d = robot.d
                self.robot.data.joint_pos = torch.as_tensor(d.qpos[robot.qadr(names)], dtype=torch.float32)
                self.robot.data.joint_vel = torch.as_tensor(d.qvel[robot.dadr(names)], dtype=torch.float32)
                self.robot.data.root_pos_w = torch.as_tensor(d.qpos[robot.q0:robot.q0 + 3], dtype=torch.float32)
                self.robot.data.root_quat_w = torch.as_tensor(d.qpos[robot.q0 + 3:robot.q0 + 7], dtype=torch.float32)
                self.robot.data.root_lin_vel_b = torch.as_tensor(d.qvel[robot.v0:robot.v0 + 3], dtype=torch.float32)
                self.robot.data.root_ang_vel_b = torch.as_tensor(d.qvel[robot.v0 + 3:robot.v0 + 6], dtype=torch.float32)

            def ctrl_step(self, dof_targets):
                outer.targets = dof_targets.numpy().astype(float)

            def run(self):
                raise NotImplementedError

        self.controller = Headless(cfg)
        self.cmd_used = self.set_cmd(*cmd)
        self.kp = cfg.robot.joint_stiffness
        self.kd = cfg.robot.joint_damping
        self.effort = cfg.robot.effort_limit
        self.default = np.array(cfg.robot.default_joint_pos, float)
        self.targets = self.default.copy()
        self.physics_dt, self.decimation = cfg.mujoco.physics_dt, cfg.mujoco.decimation
        self.source = f"booster_deploy task {ROBOTS[key]['task']} ({cfg.policy.checkpoint_path})"
        self.commanded = list(cfg.policy.policy_joint_names)  # the rest of `names` is held at default_joint_pos

    def set_cmd(self, vx, wz, vy=0.0) -> list:
        """Set the live velocity command (vy: sideways, + left), clamped to the task's limits; returns what was set."""
        c = self.controller.vel_command
        c.lin_vel_x, c.lin_vel_y, c.ang_vel_yaw = c.clamp_vx(vx), float(np.clip(vy, -c.vy_max, c.vy_max)), float(np.clip(wz, -c.vyaw_max, c.vyaw_max))
        return [c.lin_vel_x, c.lin_vel_y, c.ang_vel_yaw]

    def start(self):
        self.controller.update_state()
        self.controller.start()

    def step(self):  # once per policy tick
        self.controller.update_state()
        self.controller.ctrl_step(self.controller.policy_step())

    def torque(self):  # every physics step
        self.robot.pd(self.names, self.targets, self.kp, self.kd, self.effort)


class UnitreePolicy:
    """unitree_rl_gym deploy_mujoco.py, ported: 47/41-dim observation with a 0.8 s gait phase."""

    def __init__(self, key: str, robot: Robot, cmd):
        import torch
        import yaml

        torch.set_num_threads(1)
        root = ROBOTS_DIR / "unitree_rl_gym"
        c = yaml.safe_load((root / "deploy/deploy_mujoco/configs" / f"{ROBOTS[key]['config']}.yaml").read_text())
        self.policy = torch.jit.load(c["policy_path"].replace("{LEGGED_GYM_ROOT_DIR}", str(root)), map_location="cpu").eval()
        self.c, self.robot, self.torch = c, robot, torch
        n = c["num_actions"]
        # unitree_rl_gym's leg-only models: the policy's legs come first, then the arm joints add_arm_joints gave the
        # rigid upper body (none for G1 and H1). The policy never sees the arms: they hold the walking model's pose (0)
        # on PD (UNITREE_ARMS gains) unless robot_task moves their targets.
        joints = [j for j in robot.joint_names if "augur_finger" not in j]
        self.legs, held = joints[:n], joints[n:]
        arms = UNITREE_ARMS.get(key, {})
        gain = lambda part: next((v for k, v in arms.get("effort", {}).items() if k in part), 0.0)
        if any(part in j for j in self.legs for part in ("shoulder", "elbow", "wrist", "waist", "torso")):
            raise ValueError(f"{key}: the policy's {n} joints are not all legs: {self.legs}")
        if any(gain(j) <= 0 for j in held):
            raise ValueError(f"{key}: no effort limit (UNITREE_ARMS) for held joints {[j for j in held if gain(j) <= 0]}")
        self.names = self.legs + held
        self.kp = np.r_[np.array(c["kps"], float), [ARM_KP_PER_NM * gain(j) for j in held]]
        self.kd = np.r_[np.array(c["kds"], float), [ARM_KD_PER_NM * gain(j) for j in held]]
        self.default = np.r_[np.array(c["default_angles"], float), np.zeros(len(held))]
        self.targets = self.default.copy()
        self.action = np.zeros(n, np.float32)
        # ponytail: legged_gym's default training command range (+-1 m/s, +-1 rad/s); the per-robot env
        # configs are not downloaded. Outside it the policy is out of distribution and sprints off the map.
        self.cmd_used = self.set_cmd(*cmd)
        self.physics_dt, self.decimation = c["simulation_dt"], c["control_decimation"]
        self.t = 0.0
        self.source = f"unitree_rl_gym deploy/pre_train/{ROBOTS[key]['config']}/motion.pt"
        self.commanded = list(self.legs)

    def set_cmd(self, vx, wz, vy=0.0) -> list:
        self.cmd = np.clip([vx, vy, wz], -1.0, 1.0).astype(np.float32)
        return self.cmd.tolist()

    def start(self):
        pass

    def step(self):
        d, r, c = self.robot.d, self.robot, self.c
        n = len(self.legs)
        qw, qx, qy, qz = d.qpos[r.q0 + 3:r.q0 + 7]
        gravity = [2 * (-qz * qx + qw * qy), -2 * (qz * qy + qw * qx), 1 - 2 * (qw * qw + qz * qz)]
        self.t += self.physics_dt * self.decimation  # deploy_mujoco: phase from the time after this tick's physics
        phase = self.t % 0.8 / 0.8
        obs = np.concatenate([d.qvel[r.v0 + 3:r.v0 + 6] * c["ang_vel_scale"], gravity, self.cmd * np.array(c["cmd_scale"]),
                              (d.qpos[r.qadr(self.legs)] - self.default[:n]) * c["dof_pos_scale"],
                              d.qvel[r.dadr(self.legs)] * c["dof_vel_scale"], self.action,
                              [math.sin(2 * math.pi * phase), math.cos(2 * math.pi * phase)]]).astype(np.float32)
        assert obs.size == c["num_obs"], (obs.size, c["num_obs"])
        with self.torch.no_grad():
            self.action = self.policy(self.torch.from_numpy(obs)[None]).numpy().reshape(-1)[:n]
        self.targets = np.r_[self.action * c["action_scale"] + self.default[:n], self.targets[n:]]  # the arms keep their targets

    def torque(self):
        self.robot.pd(self.names, self.targets, self.kp, self.kd)


class TienKungPolicy:
    """TienKung-Lab's walking policy (Exported_policy/walk.pt) with its sim2sim.py ported: per 50 Hz step 75
    observations over a 10-step history (oldest first), a two-leg gait clock (0.85 s cycle, offsets 0.38 / 0.88,
    air ratio 0.38), joints in Isaac Lab's order, PD on the MJCF's position-actuator stiffness (its joints carry
    their own damping), efforts capped at the training's limits.
    Measured (flat floor, 2026-11-12): walk.pt walks faster than a low command asks, in TienKung-Lab's own sim2sim.py
    loop too (0.38 m/s at 0.3, 0.61 at 0.5, 0.79 at 0.8; 0.02 at 0); this port matches that without grippers (0.40,
    0.61), and Augur's grippers (0.23 kg on each forearm, which training never had) add 4-6 cm/s (0.45, 0.65; 0.08 at 0)."""

    TO_ISAAC = [0, 6, 12, 16, 1, 7, 13, 17, 2, 8, 14, 18, 3, 9, 15, 19, 4, 10, 5, 11]  # sim2sim.mujoco_to_isaac_idx
    TO_MUJOCO = [0, 4, 8, 12, 16, 18, 1, 5, 9, 13, 17, 19, 2, 6, 10, 14, 3, 7, 11, 15]  # sim2sim.isaac_to_mujoco_idx
    DEFAULT = [0, -0.5, 0, 1.0, -0.5, 0, 0, -0.5, 0, 1.0, -0.5, 0, 0, 0.1, 0.0, -0.3, 0, -0.1, 0.0, -0.3]
    KP = [700, 700, 500, 700, 30, 16.8] * 2 + [60, 20, 10, 10] * 2  # tienkung.xml's <position> actuators
    EFFORT = [180, 300, 180, 300, 60, 30] * 2 + [52.5] * 8  # TienKung-Lab tienkung.py effort_limit_sim
    CYCLE_S, OFFSETS, AIR = 0.85, np.array([0.38, 0.88]), np.array([0.38, 0.38], np.float32)

    def __init__(self, key: str, robot: Robot, cmd):
        import torch

        torch.set_num_threads(1)
        self.policy = torch.jit.load(str(ROBOTS_DIR / "tienkung_lab/Exported_policy/walk.pt"), map_location="cpu").eval()
        self.robot, self.torch = robot, torch
        self.names = [j for j in robot.joint_names if "augur_finger" not in j]
        if len(self.names) != 20:
            raise ValueError(f"Tien Kung policy expects 20 joints, the model has {len(self.names)}")
        self.default = np.array(self.DEFAULT, float)
        self.kp, self.kd, self.effort = np.array(self.KP, float), np.zeros(20), np.array(self.EFFORT, float)
        self.targets = self.default.copy()
        self.action = np.zeros(20, np.float32)
        self.history = np.zeros(750, np.float32)
        self.phase, self.ticks = np.zeros(2), 0
        self.physics_dt, self.decimation = 0.005, 4
        self.cmd_used = self.set_cmd(*cmd)
        self.source = "TienKung-Lab Exported_policy/walk.pt (its sim2sim.py observations and joint order, ported)"
        self.commanded = list(self.names)

    def set_cmd(self, vx, wz, vy=0.0) -> list:
        # walk_cfg.py's training ranges (x -0.6..1.0, y +-0.5 m/s), turn +-1.0 rad/s as sim2sim.py clips it
        self.cmd = np.array([np.clip(vx, -0.6, 1.0), np.clip(vy, -0.5, 0.5), np.clip(wz, -1.0, 1.0)], np.float32)
        return self.cmd.tolist()

    def start(self):
        pass

    def step(self):
        d, r = self.robot.d, self.robot
        q, v = d.qpos[r.qadr(self.names)], d.qvel[r.dadr(self.names)]
        gravity = _rot(d.qpos[r.q0 + 3:r.q0 + 7]).T @ [0.0, 0.0, -1.0]  # the IMU site sits unrotated on the root body
        obs = np.concatenate([d.qvel[r.v0 + 3:r.v0 + 6], gravity, self.cmd, (q - self.default)[self.TO_ISAAC], v[self.TO_ISAAC],
                              self.action, np.sin(2 * np.pi * self.phase), np.cos(2 * np.pi * self.phase), self.AIR])
        self.history = np.roll(self.history, -75)
        self.history[-75:] = obs
        with self.torch.no_grad():
            out = self.policy(self.torch.from_numpy(np.clip(self.history, -100, 100).astype(np.float32))).numpy().reshape(-1)[:20]
        self.action = np.clip(out, -100, 100).astype(np.float32)
        self.targets = (self.action * 0.25)[self.TO_MUJOCO] + self.default
        self.ticks += 1
        self.phase = (self.ticks * self.physics_dt * self.decimation / self.CYCLE_S + self.OFFSETS) % 1.0

    def torque(self):
        self.robot.pd(self.names, self.targets, self.kp, self.kd, self.effort)


class StandPolicy:
    """PD to a standing pose (keyframe 'home', or ROBOTS[key]['stand'] by joint-name part)."""

    def __init__(self, key: str, robot: Robot, cmd):
        import mujoco

        m = robot.m
        self.robot, self.names = robot, [n for n in robot.joint_names if n in robot.act_joint]
        stand = ROBOTS[key].get("stand")
        k = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_KEY, "home")
        if stand:
            self.default = np.array([next(v for part, v in stand.items() if part in n) for n in self.names])
        elif k >= 0:
            self.default = m.key_qpos[k][robot.qadr(self.names)].copy()
        else:
            self.default = m.qpos0[robot.qadr(self.names)].copy()
        lim = robot.limit[[robot.act_joint[n] for n in self.names]]
        self.kp, self.kd = 2.0 * lim, 0.1 * lim  # ponytail: gains from the force limit; tune per robot if one sags
        self.targets, self.cmd_used, self.physics_dt, self.decimation = self.default, [0.0, 0.0, 0.0], 0.002, 10
        self.source = "PD stand (no locomotion policy downloaded)"
        self.commanded = []

    def start(self):
        pass

    def step(self):
        pass

    def torque(self):
        self.robot.pd(self.names, self.targets, self.kp, self.kd)


class BasePolicy:
    """A wheeled base (wheeled_base), no learned policy. The commanded velocity (forward, sideways, turn) is ramped at
    ACCEL into a setpoint, and the base follows the setpoint through a force and a torque at its root that stand in for
    wheel traction: proportional-integral on the velocity error (TRACK_S time constant, critically damped on position)
    plus the pull of gravity along a sloping floor, so it holds its place on a slope instead of creeping, capped at what
    rubber wheels can push before they slip (TRACTION x m g). The wheels themselves are frictionless rollers. It brakes the same way during the settle (brake), and lets go
    once tilted past TIP_DEG (its wheels are off the floor). rollout.json records the setpoint, force and torque per
    frame (simulate). Arms, torso and head hold ROBOTS[key]['pose'] on the model's own position servos."""

    LIMITS = (1.0, 1.0, 4.0)  # |forward|, |sideways| m/s and |turn| rad/s: the planar-base MJCFs' velocity actuators' ctrlrange
    TRACK_S = 0.1
    # ponytail: assumed, not published; measure on the robot if a base looks too quick, slips too late or tips too early
    ACCEL = (1.0, 2.0)  # setpoint ramp, m/s^2 and rad/s^2
    TRACTION = 0.6  # wheel rubber on a floor: the force cap is TRACTION x m g (holds on slopes up to 31 deg)
    WHEEL_LEVER_M = 0.25  # the wheels' distance from the base's centre (both Galbots): the turn torque cap's lever
    TIP_DEG = 20.0  # a Galbot's tip-over angle is about 25-30 deg (base half-width over its centre of mass height)

    def __init__(self, key: str, robot: Robot, cmd):
        import mujoco

        m = robot.m
        self.robot = robot
        grip = {j for j, a in robot.act_joint.items() if "augur_finger" in (mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_ACTUATOR, a) or "")}
        self.names = [n for n in robot.joint_names if n in robot.act_joint and n not in grip]
        pose = ROBOTS[key].get("pose", {})
        self.default = np.array([pose.get(n, 0.0) for n in self.names], float)
        self.kp = self.kd = np.zeros(len(self.names))  # unused: the servos have their own gains
        self.targets = self.default.copy()
        self.physics_dt = float(m.opt.timestep)
        self.decimation = max(1, round(1 / FPS / self.physics_dt))
        self.cmd_used = self.set_cmd(*cmd)
        self.setpoint = np.zeros(3)  # forward, sideways m/s and turn rad/s, in the base's frame
        self.integral = np.zeros(3)  # velocity error, world x, y and turn, integrated: the position error
        self.applied, self.saturated = np.zeros(3), False  # the last physics step's force (world x, y, N), torque (N m), cap hit
        self.source = ("scripted wheeled base, no learned policy: the commanded velocity, ramped, tracked by a force and torque "
                       "at the base standing in for wheel traction (the wheels are frictionless); arms, torso and head held "
                       "by the model's position servos")
        self.commanded = []

    def set_cmd(self, vx, wz, vy=0.0) -> list:
        self.cmd = np.clip([vx, vy, wz], np.negative(self.LIMITS), self.LIMITS).astype(float)
        return self.cmd.tolist()

    def info(self) -> dict:
        """The base model's constants, for outcome.json."""
        return {"model": "scripted velocity tracking: a force and a torque at the root stand in for wheel traction; "
                         "the wheels are frictionless rollers (no wheel joints or wheel dynamics)",
                "limits": {"forward_mps": self.LIMITS[0], "sideways_mps": self.LIMITS[1], "turn_radps": self.LIMITS[2]},
                "setpoint_ramp": {"mps2": self.ACCEL[0], "radps2": self.ACCEL[1]}, "track_s": self.TRACK_S,
                "traction_g": self.TRACTION, "wheel_lever_m": self.WHEEL_LEVER_M, "lets_go_tilted_deg": self.TIP_DEG,
                "assumed": "ramp, traction, lever and tip angle are assumed, not the maker's figures"}

    def start(self):
        pass

    def step(self):
        pass

    def torque(self):
        self.robot.pd(self.names, self.targets, self.kp, self.kd)
        self._drive(self.cmd)

    def brake(self):
        """Hold the base still (setpoint ramped to 0), as its wheel motors would; simulate's settle calls this."""
        self._drive(np.zeros(3))

    def _drive(self, cmd):
        r, d, dt = self.robot, self.robot.d, self.physics_dt
        ramp = np.array([self.ACCEL[0], self.ACCEL[0], self.ACCEL[1]]) * dt
        self.setpoint += np.clip(cmd - self.setpoint, -ramp, ramp)
        root = d.qpos[r.q0:r.q0 + 7]
        yaw = root_yaw(root[3:7])
        c, s = math.cos(yaw), math.sin(yaw)
        vx, vy, wz = self.setpoint
        error = np.array([vx * c - vy * s, vx * s + vy * c, wz]) - d.qvel[[r.v0, r.v0 + 1, r.v0 + 5]]
        if 1 - 2 * (root[4] ** 2 + root[5] ** 2) < math.cos(math.radians(self.TIP_DEG)):  # tipping: the wheels are off the floor
            self.integral[:], self.applied[:], self.saturated = 0.0, 0.0, False
        else:
            self.integral += error * dt
            # The whole robot's mass and its inertia about the root's vertical axis, as the free joint sees them now.
            mass, inertia = d.qM[r.m.dof_Madr[r.v0]], d.qM[r.m.dof_Madr[r.v0 + 5]]
            accel = error / self.TRACK_S + self.integral / (4 * self.TRACK_S ** 2)
            # plus what holds it on a slope: the pull of gravity along the floor (the floor's normal taken as the base's up)
            up = _rot(root[3:7])[:, 2]
            along = r.m.opt.gravity - (r.m.opt.gravity @ up) * up
            push = np.r_[mass * (accel[:2] - along[:2]), inertia * accel[2]]
            cap = self.TRACTION * mass * 9.81
            scale = min(1.0, cap / max(np.linalg.norm(push[:2]), 1e-9))
            turn = float(np.clip(push[2], -cap * self.WHEEL_LEVER_M, cap * self.WHEEL_LEVER_M))
            self.saturated = scale < 1.0 or turn != push[2]
            if self.saturated:  # the wheels slip: do not wind the position error up
                self.integral -= error * dt
            self.applied[:] = [*(push[:2] * scale), turn]
        d.qfrc_applied[r.v0:r.v0 + 2] = self.applied[:2]  # world frame, at the root (3 cm above the floor)
        d.qfrc_applied[r.v0 + 5] = self.applied[2]


POLICIES = {"booster": BoosterPolicy, "unitree": UnitreePolicy, "tienkung": TienKungPolicy, "stand": StandPolicy, "base": BasePolicy}


def standing_offset(robot: Robot, names, pose) -> tuple[float, list[int]]:
    """Height of the root above the lowest collision geom with the joints at `pose` and the root at
    the origin, and the bodies within 3 cm of that lowest point (the feet)."""
    import mujoco

    m, d = robot.m, robot.d
    d.qpos[:] = m.qpos0
    d.qpos[robot.q0:robot.q0 + 7] = [0, 0, 0, 1, 0, 0, 0]
    d.qpos[robot.qadr(names)] = pose
    mujoco.mj_forward(m, d)
    lows = {}
    for g in range(m.ngeom):
        b = m.geom_bodyid[g]
        if b not in robot.bodies or not (m.geom_contype[g] or m.geom_conaffinity[g]):
            continue
        r = m.geom_rbound[g]
        if m.geom_type[g] == mujoco.mjtGeom.mjGEOM_MESH:
            mesh = m.geom_dataid[g]
            v = m.mesh_vert[m.mesh_vertadr[mesh]:m.mesh_vertadr[mesh] + m.mesh_vertnum[mesh]]
            low = float((v @ d.geom_xmat[g].reshape(3, 3).T + d.geom_xpos[g])[:, 2].min())
        elif m.geom_type[g] == mujoco.mjtGeom.mjGEOM_BOX:
            corners = np.array([[i, j, k] for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]) * m.geom_size[g]
            low = float((corners @ d.geom_xmat[g].reshape(3, 3).T + d.geom_xpos[g])[:, 2].min())
        elif m.geom_type[g] in (mujoco.mjtGeom.mjGEOM_SPHERE,):
            low = float(d.geom_xpos[g][2] - m.geom_size[g][0])
        elif m.geom_type[g] == mujoco.mjtGeom.mjGEOM_CAPSULE:
            axis = d.geom_xmat[g].reshape(3, 3)[:, 2] * m.geom_size[g][1]
            low = float(d.geom_xpos[g][2] - abs(axis[2]) - m.geom_size[g][0])
        else:
            low = float(d.geom_xpos[g][2] - r)
        lows[b] = min(low, lows.get(b, np.inf))
    lowest = min(lows.values())
    return -lowest, sorted(b for b, z in lows.items() if z < lowest + 0.03)


def footprint(robot: Robot) -> tuple[float, float]:
    """(radius, half-width) in metres of all the robot's geoms (visual and collision) around its root, in
    the pose robot.d holds with yaw 0 (facing +X). Every yaw fits in the radius; the half-width (|y|) is
    what a robot walking forward needs on each side."""
    import mujoco

    m, d = robot.m, robot.d
    root, r, w = d.xpos[robot.root][:2], 0.0, 0.0
    for g in range(m.ngeom):
        if m.geom_bodyid[g] not in robot.bodies:
            continue
        if m.geom_type[g] == mujoco.mjtGeom.mjGEOM_MESH:
            i = m.geom_dataid[g]
            v = (m.mesh_vert[m.mesh_vertadr[i]:m.mesh_vertadr[i] + m.mesh_vertnum[i]] @ d.geom_xmat[g].reshape(3, 3).T + d.geom_xpos[g])[:, :2] - root
            r, w = max(r, float(np.hypot(*v.T).max())), max(w, float(np.abs(v[:, 1]).max()))
        else:  # primitives: their bounding sphere
            c = d.geom_xpos[g][:2] - root
            r, w = max(r, float(np.hypot(*c)) + float(m.geom_rbound[g])), max(w, abs(float(c[1])) + float(m.geom_rbound[g]))
    return r, w


def _patch(heights, x0, y0, x, y, cell, radius) -> np.ndarray:
    """Heightfield cells within `radius` of (x, y); empty off the grid."""
    c0, c1 = math.floor((x - radius - x0) / cell), math.ceil((x + radius - x0) / cell)
    r0, r1 = math.floor((y - radius - y0) / cell), math.ceil((y + radius - y0) / cell)
    return heights[max(r0, 0):max(r1 + 1, 0), max(c0, 0):max(c1 + 1, 0)]


def terrain_z(heights, x0, y0, x, y, cell=CELL_M, radius=0.15) -> float:
    """Highest heightfield cell within `radius` of (x, y), metres above the floor (0 off the grid)."""
    patch = _patch(heights, x0, y0, x, y, cell, radius) if heights is not None else np.empty(0)
    return float(patch.max()) if patch.size else 0.0


STEP_M = 0.08  # terrain relief above this is an obstacle or an edge, below it is floor noise or a low sill


def relief(heights, x0, y0, x, y, cell=CELL_M, radius=0.05) -> float:
    """Height range of the heightfield within `radius` of (x, y), metres (0 off the grid)."""
    patch = _patch(heights, x0, y0, x, y, cell, radius) if heights is not None else np.empty(0)
    return float(np.ptp(patch)) if patch.size else 0.0


EDGE_M = 0.5  # the heightfield has a 1 m empty margin; this far past the last captured geometry is "left the scene"


def on_grid(heights, x0, y0, x, y, cell=CELL_M, inset=EDGE_M) -> bool:
    nrow, ncol = heights.shape
    return bool(x0 + inset <= x <= x0 + (ncol - 1) * cell - inset and y0 + inset <= y <= y0 + (nrow - 1) * cell - inset)


def observed_cells(points, floor_h, top_m, x0, y0, shape, cell=CELL_M, min_hits=2) -> np.ndarray:
    """Which heightfield cells the capture saw (same binning as heightfield); see known_floor for the rest."""
    flat, _ = _cells(points, floor_h, top_m, x0, y0, shape, cell)
    return (np.bincount(flat, minlength=shape[0] * shape[1]) >= min_hits).reshape(shape)


OVERHANG_M = 0.5  # an obstacle with nothing under it this high (a desk, a shelf, a lintel) hangs over the floor
DEBRIS_M2 = 0.01  # an overhang patch smaller than this (10 x 10 cm) is a speck of reconstruction debris
HOLE_M = 0.6  # unscanned floor narrower than this, inside scanned floor, is a capture hole and counts as floor


def _cells(points, floor_h, top_m, x0, y0, shape, cell=CELL_M):
    """(flat cell index, height above the floor) of the points between 1 m under the floor and top_m."""
    mj = to_mj(points, floor_h)
    mj = mj[(mj[:, 2] < top_m) & (mj[:, 2] > -1.0)]
    nrow, ncol = shape
    col = np.clip(((mj[:, 0] - x0) / cell).round().astype(int), 0, ncol - 1)
    row = np.clip(((mj[:, 1] - y0) / cell).round().astype(int), 0, nrow - 1)
    return row * ncol + col, mj[:, 2]


def _nth(flat, z, size, n, highest):
    """Per cell the n-th highest (or lowest) height, NaN for a cell with fewer than n points."""
    order = np.lexsort((z if highest else -z, flat))
    flat, z = flat[order], z[order]
    out = np.full(size, np.nan)
    if not len(flat):
        return out
    last = np.r_[np.nonzero(np.diff(flat))[0], len(flat) - 1]
    first = np.r_[0, last[:-1] + 1]
    keep = last - first + 1 >= n
    out[flat[last[keep]]] = z[last[keep] - (n - 1)]
    return out


def overhangs(points, floor_h, top_m, heights, x0, y0, cell=CELL_M, min_hits=2, q=0.1, top_q=0.02):
    """Split what hangs over the floor out of the heightfield. A cell whose lowest obstacle point (above
    STEP_M, the min_hits-th lowest) is OVERHANG_M or more above the floor gets its floor height in the
    heightfield, its underside in `ceiling` (inf elsewhere), and a box from the underside to its top.
    Patches of overhang smaller than DEBRIS_M2 are specks of reconstruction debris: removed (floor).
    Returns (heights, ceiling, boxes [[x, y, z, half x, half y, half z]] in MuJoCo metres). Boxes join
    runs of cells with the same underside (rounded down to q) and top (rounded up to top_q) along rows, then down the rows.
    ponytail: one box per run; thousands on a cluttered scan are fine for MuJoCo, coarsen q if not."""
    shape, size = heights.shape, heights.size
    flat, z = _cells(points, floor_h, top_m, x0, y0, shape, cell)
    up = z >= STEP_M
    low = _nth(flat[up], z[up], size, min_hits, highest=False).reshape(shape)
    base = np.nan_to_num(_nth(flat[~up], z[~up], size, min_hits, highest=True), nan=0.0).reshape(shape)
    low0 = np.nan_to_num(low, nan=0.0)
    over = low0 >= OVERHANG_M
    from scipy import ndimage

    patch, n = ndimage.label(over, structure=np.ones((3, 3), bool))
    big = np.bincount(patch.ravel(), minlength=n + 1) * cell * cell >= DEBRIS_M2
    big[0] = False
    debris = over & ~big[patch]
    over &= big[patch]
    ceiling = np.where(over, low0, np.inf).astype(np.float32)  # after the debris is gone
    lo = np.where(over, np.floor(low0 / q + 1e-6), 0).astype(int)  # 1e-6: 0.7 / 0.1 is 6.9999...
    # The top is kept to top_q (2 cm) and a slab may be that thin: rounded up to q, and at least q thick, a 2 cm table
    # top at 0.72 m stood at 0.80 m and an object on it
    # floated 8 cm over the scanned table in the head video. ponytail: more boxes on a bumpy top; coarsen top_q if MuJoCo slows.
    hi = np.where(over, np.ceil(np.maximum(heights, low0 + top_q) / top_q - 1e-6), 0).astype(int)
    boxes, open_ = [], {}  # open_: (first col, last col, lo, hi) -> first row

    def close(key, r0, r1):
        c0, c1, a, b = key
        boxes.append([x0 + (c0 + c1) / 2 * cell, y0 + (r0 + r1) / 2 * cell, (a * q + b * top_q) / 2,
                      (c1 - c0 + 1) / 2 * cell, (r1 - r0 + 1) / 2 * cell, (b * top_q - a * q) / 2])

    for r in range(shape[0] + 1):
        runs = set()
        if r < shape[0] and over[r].any():
            cols = np.nonzero(over[r])[0]
            cut = np.nonzero((np.diff(cols) != 1) | (np.diff(lo[r, cols]) != 0) | (np.diff(hi[r, cols]) != 0))[0]
            runs = {(int(cols[a]), int(cols[b]), int(lo[r, cols[a]]), int(hi[r, cols[a]]))
                    for a, b in zip(np.r_[0, cut + 1], np.r_[cut, len(cols) - 1])}
        for key in [k for k in open_ if k not in runs]:
            close(key, open_.pop(key), r - 1)
        for key in runs:
            open_.setdefault(key, r)
    heights = np.where(over | debris, base, heights).astype(np.float32)
    return heights, ceiling, np.array(boxes, np.float32).reshape(-1, 6)


def known_floor(seen, cell=CELL_M) -> np.ndarray:
    """Cells that are scanned, or a capture hole narrower than HOLE_M inside scanned area (closing)."""
    from scipy import ndimage

    r = max(1, round(HOLE_M / 2 / cell))
    yy, xx = np.ogrid[-r:r + 1, -r:r + 1]
    return seen | ndimage.binary_closing(seen, structure=xx * xx + yy * yy <= r * r, border_value=0)


def clear_spawn(heights, x0, y0, x, y, cell=CELL_M, radius=0.35, reach=0.75, tol=STEP_M, known=None, ceiling=None, height=0.0):
    """Nearest (x, y) within `reach` of the asked spawn where the robot's footprint (`radius`) is flat
    within `tol`, scanned (`known`) and free of overhangs lower than `height`, so it never starts on a
    wall top, a table edge, half on a box, under a desk, on unscanned floor, or with an arm or a leg
    inside a wall. Raises when the spawn is off the scene or nothing nearby is clear."""
    if not on_grid(heights, x0, y0, x, y):
        raise ValueError("spawn is outside the scanned scene")
    steps = np.arange(-reach, reach + 1e-9, 0.05)
    for dx, dy in sorted(((dx, dy) for dx in steps for dy in steps if math.hypot(dx, dy) <= reach), key=lambda o: math.hypot(*o)):
        if not on_grid(heights, x0, y0, x + dx, y + dy):
            continue
        if relief(heights, x0, y0, x + dx, y + dy, cell, radius) > tol:
            continue
        if known is not None and not _patch(known, x0, y0, x + dx, y + dy, cell, radius).all():
            continue
        if ceiling is not None and _patch(ceiling, x0, y0, x + dx, y + dy, cell, radius).min() < height:
            continue
        return float(x + dx), float(y + dy)
    raise ValueError(f"no flat, clear, scanned floor within {reach} m of the spawn; pick a spot on open floor")


GOAL_M = 0.3  # the goal counts as reached inside this radius: a walking policy does not stop on a point
LOOK_M = 0.4  # steer at the first planned waypoint further away than this


def plan_path(heights, x0, y0, start, goal, seen=None, cell=CELL_M, coarse=4, radius=0.3, snap=0.5,
              known=None, ceiling=None, height=0.0):
    """A* from `start` to `goal` (MuJoCo x, y) over the heightfield, on a `coarse` x `cell` grid. A cell
    is blocked where the terrain steps by more than STEP_M (a wall, a box, a table edge), where an overhang
    is lower than the robot's `height`, or where the floor is not `known` (unscanned beyond a capture
    hole), all grown by the robot's half-width `radius`. A goal on a blocked cell moves to the nearest
    free cell within `snap`. Capture holes (known but not seen) cost 5x, so the path prefers scanned
    floor. Returns the waypoints, or None when there is no way. Flat floor (no heightfield): a line.
    ponytail: a wall is found by its edge only, so a path can start on a wide flat table top."""
    start, goal = np.asarray(start, float), np.asarray(goal, float)
    if heights is None:
        return [start, goal]
    import heapq
    from scipy import ndimage

    step, r = cell * coarse, math.ceil(radius / (cell * coarse))
    # Obstacles on the fine grid, and the exact distance to them: growing them on the coarse grid rounded the
    # robot's half-width up to ~0.5 m and cut real corridors into pockets no route could leave.
    fine = ndimage.maximum_filter(heights, 3) - ndimage.minimum_filter(heights, 3) > STEP_M
    if ceiling is not None:
        fine |= ceiling < height
    blocked = (ndimage.distance_transform_edt(~fine) * cell < radius)[::coarse, ::coarse]
    raw = ndimage.maximum_filter(fine, coarse + 1)[::coarse, ::coarse]
    if known is not None:
        # Unscanned floor is not an obstacle: the robot's centre stays off it, but an arm may hang over it. Growing
        # it by the robot's width cut real corridors into islands (the floor at a wall's foot is often unscanned).
        unknown = known[::coarse, ::coarse] == 0
        blocked |= unknown
        raw = raw | unknown
    edge = round(EDGE_M / step)  # same rule as on_grid: the last half metre is off the scene
    blocked[:edge], blocked[-edge:], blocked[:, :edge], blocked[:, -edge:] = True, True, True, True
    nrow, ncol = blocked.shape
    rc = lambda p: (int(round((p[1] - y0) / step)), int(round((p[0] - x0) / step)))
    s, g = rc(start), rc(goal)
    if not all(0 <= a < nrow and 0 <= b < ncol for a, b in (s, g)):
        return None
    # The robot already stands at the start: near it, only the terrain itself blocks, not the footprint margin.
    win = (slice(max(s[0] - r, 0), s[0] + r + 1), slice(max(s[1] - r, 0), s[1] + r + 1))
    blocked[win] = raw[win]
    blocked[s] = False
    end = goal
    if blocked[g]:
        k = math.ceil(snap / step)
        r0, c0 = max(g[0] - k, 0), max(g[1] - k, 0)
        free = np.argwhere(~blocked[r0:g[0] + k + 1, c0:g[1] + k + 1]) + [r0, c0]
        gap = np.hypot(*(free - g).T) * step
        if not len(free) or gap.min() > snap:
            return None
        g = tuple(int(v) for v in free[np.argmin(gap)])
        end = np.array([x0 + g[1] * step, y0 + g[0] * step])
    B = blocked.tolist()
    extra = None if seen is None else (~seen[::coarse, ::coarse]).tolist()
    came, cost, heap = {s: None}, {s: 0.0}, [(0.0, s)]
    while heap:
        _, cur = heapq.heappop(heap)
        if cur == g:
            break
        a, b = cur
        for da, db in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            n = (a + da, b + db)
            if not (0 <= n[0] < nrow and 0 <= n[1] < ncol) or B[n[0]][n[1]] or (da and db and (B[a + da][b] or B[a][b + db])):
                continue  # no cutting a blocked corner on a diagonal
            new = cost[cur] + math.hypot(da, db) * (5.0 if extra and extra[n[0]][n[1]] else 1.0)
            if new < cost.get(n, math.inf):
                cost[n], came[n] = new, cur
                heapq.heappush(heap, (new + math.hypot(n[0] - g[0], n[1] - g[1]), n))
    if g not in came:
        return None
    cells = []
    while g is not None:
        cells.append(g)
        g = came[g]
    return [start, *(np.array([x0 + b * step, y0 + a * step]) for a, b in cells[::-1][1:-1]), end]


def root_yaw(q) -> float:
    """Heading about world up of a wxyz root quaternion (0 = facing +X)."""
    w, x, y, z = q
    return math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))


def steer(xy, yaw, target, cruise, gain=1.5, wz_max=1.0):
    """(vx, wz) that walks from `xy` facing `yaw` toward `target`: turn toward it, walk forward only
    once roughly facing it (turn on the spot when it is more than ~57 deg off)."""
    err = math.atan2(target[1] - xy[1], target[0] - xy[0]) - yaw
    err = (err + math.pi) % (2 * math.pi) - math.pi
    return (cruise * math.cos(err) if abs(err) < 1.0 else 0.0), float(np.clip(gain * err, -wz_max, wz_max))


def simulate(key: str, out: Path, job: Path | None = None, spawn=None, yaw: float = 0.0, cmd=(0.5, 0.0),
             seconds: float = 10.0, settle_s: float = 0.5, goal=None, follow: bool = False, grip=None,
             hold: str | None = None, hold_kg: float = HOLD_KG) -> dict:
    """Spawn `key` at Augur point `spawn` (its floor height is ignored: the robot stands on the
    heightfield there) facing `yaw`, settle, run its policy with cmd = (forward m/s, turn rad/s) for
    `seconds`; write rollout.json, outcome.json and scene.xml (+ scene.hfield) into `out`.
    With `goal` (an Augur point) the robot walks there instead: plan_path over the heightfield, then
    steer along it at up to |cmd[0]| m/s (0.5 if 0), stop inside GOAL_M and stand 1 s. `seconds` is then
    the time budget. A scripted go-to on top of the walking policy, not a learned navigation policy.
    Grippers (GRIPPERS robots): `grip` is [(t s, opening 0-1), ...] for both hands, a step schedule from the
    policy's start (open before its first entry). `hold` ("left" / "right") hands a HOLD_SIZE box of `hold_kg`
    into that gripper, like a hand-over: pinned at its grasp point until t = HANDOVER_S (NATIVE_HANDOVER_S for a
    maker's gripper; the gripper held open until t = 0, then following `grip`), then free."""
    import mujoco

    started = time.time()
    if key not in ROBOTS:
        raise ValueError(f"unknown robot {key!r}; one of {sorted(ROBOTS)}")
    if not 0 < seconds <= 120:
        raise ValueError("seconds must be in (0, 120]")
    info = ROBOTS[key]
    via, auto_start = None, False
    if follow:  # replay the recording's own route: the capture's camera track, thinned to one waypoint a metre
        if job is None or not (job / "walk_path.json").is_file():
            raise ValueError("this world has no recorded route (walk_path.json) to follow")
        track = np.array(json.loads((job / "walk_path.json").read_text())["position"], float)
        keep = [0]
        for i in range(1, len(track)):
            if np.hypot(*(track[i, [0, 2]] - track[keep[-1], [0, 2]])) >= 1.0:
                keep.append(i)
        via = track[keep]
        if len(via) < 2:
            raise ValueError("the recorded route is shorter than a metre")
        auto_start = spawn is None  # start at the first recorded point the robot can stand on (found once the scene is loaded)
        spawn = via[0].tolist() if spawn is None else spawn
        goal = via[-1].tolist()
    if goal is not None and info["policy"] == "stand":
        raise ValueError(f"{info['name']} has no walking policy here (PD stand only), so it cannot walk to a goal")
    if (grip or hold) and key not in GRIPPERS and key not in NATIVE_GRIPPERS:
        raise ValueError(f"{info['name']} has no grippers here; these do: {sorted({*GRIPPERS, *NATIVE_GRIPPERS})}")
    if hold not in (None, "left", "right"):
        raise ValueError("hold is left or right")
    schedule = sorted((float(t), float(v)) for t, v in (grip or []))
    out.mkdir(parents=True, exist_ok=True)

    # A first compile of the robot alone gives its height, which caps the scene.
    probe_spec, _ = scene_spec(key)
    probe = Robot(probe_spec.compile())
    policy = POLICIES[info["policy"]](key, probe, cmd)
    lift, _ = standing_offset(probe, policy.names, policy.default)
    mujoco.mj_forward(probe.m, probe.d)
    tops = [probe.d.geom_xpos[g][2] + probe.m.geom_rbound[g] for g in range(probe.m.ngeom) if probe.m.geom_bodyid[g] in probe.bodies]
    height = float(max(tops) + lift)
    radius, half_width = footprint(probe)
    radius, half_width = radius + 0.05, half_width + 0.05  # 5 cm air between the robot and a wall

    provenance, heights, x0, y0, floor_h = {"geometry": "flat plane"}, None, 0.0, 0.0, 0.0
    seen = known = ceiling = boxes = filled = None
    if job is not None:
        grid = scene_grid(job, out, round(height + HEADROOM_M, 2))
        heights, x0, y0, floor_h, provenance = grid["heights"], grid["x0"], grid["y0"], grid["floor_h"], grid["provenance"]
        seen, known, ceiling, boxes, filled = grid["seen"], grid["known"], grid["ceiling"], grid["boxes"], grid.get("filled")
        write_hfield(out / "scene.hfield", heights)
    spec, mjcf = scene_spec(key, heights, x0, y0, (out / "scene.hfield").resolve() if heights is not None else None, boxes=boxes)
    if hold is not None:  # parked out of the way; pinned to the grasp point from the first tick
        # MuJoCo's friction is soft: a box held by fixed pads crept down 0.7 mm/s (G1, 0.2 kg) and a 2 kg box fell
        # out in 6 s. The no-slip pass stops that (0.0 mm/s). Only for runs that hold an object, so walking-only
        # runs keep their contact solver. It does not stop T2's 4.7 mm/s slide along its swinging arm; the carry
        # pose below does.
        spec.option.noslip_iterations = 10
        box = spec.worldbody.add_body(name="augur_object", pos=[0, 0, -10])
        box.add_freejoint()
        _box_inertial(box, HOLD_SIZE, [0, 0, 0], hold_kg)
        box.add_geom(type=mujoco.mjtGeom.mjGEOM_BOX, size=HOLD_SIZE, contype=1 | OBJECT_BIT, conaffinity=1 | OBJECT_BIT, density=0,
                     condim=4, friction=[1.0, 0.02, 0.0001], rgba=[0.9, 0.5, 0.1, 1])
    (out / "scene.xml").write_text(spec.to_xml())
    robot = Robot(spec.compile())
    policy = POLICIES[info["policy"]](key, robot, cmd)
    m, d = robot.m, robot.d
    m.opt.timestep = policy.physics_dt
    lift, feet = standing_offset(robot, policy.names, policy.default)
    grippers = Gripper(robot)
    handover = NATIVE_HANDOVER_S if grippers.jaws else HANDOVER_S
    opening = {side: next((v for t, v in reversed(schedule) if t <= 0), 1.0) for side in grippers.sides}
    if hold is not None:
        obj = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "augur_object")
        oq, ov, site = m.jnt_qposadr[m.body_jntadr[obj]], m.jnt_dofadr[m.body_jntadr[obj]], grippers.sides[hold][2]
    # Carry pose: while a gripper is closed, its arm's shoulder and elbow stay at the default pose instead of
    # following the walking policy's swing (T2; the Unitree walking models have no arm joints). MuJoCo could not
    # keep a 200 g box between the pads through T2's +-45 deg swing: it slid out at 4.7 mm/s and fell at 11.4 s
    # (0.5 m/s); held still, it stays within 2.7 mm over 20 s. Cost, measured: 18 % less distance in 8 s at
    # 0.5 m/s and some sideways drift, which steering corrects. ponytail: the target jumps to the default pose at
    # the close; ramp it if a close in mid-swing jolts the object.
    carry = {side: np.array([policy.names.index(n) for n in ARMS.get(key, {}).get(side, {}).get("joints", ()) if n in policy.commanded], int)
             for side in grippers.sides}
    carry = {side: idx for side, idx in carry.items() if len(idx)}

    spawn_mj = to_mj(spawn if spawn is not None else [0.0, floor_h, 0.0], floor_h)
    asked = spawn_mj[:2].copy()
    if heights is not None:
        # No spawn asked: the capture origin is where the person stood, often unscanned or ringed by
        # near-camera floaters, so take the nearest clear floor within 5 m rather than refuse.
        starts = to_mj(via, floor_h)[:, :2] if auto_start else [asked]
        for n, start in enumerate(starts):
            # A recording starts where the person stood, and the floor under their feet is the one place the
            # phone did not scan: take the first recorded point with clear, scanned floor round it.
            try:
                spawn_mj[:2] = clear_spawn(heights, x0, y0, *start, radius=radius, reach=5.0 if spawn is None else 0.75,
                                           known=known, ceiling=ceiling, height=height)
            except ValueError:
                if n == len(starts) - 1:
                    raise
                continue
            if auto_start:
                # ... and from which the route goes on: a start boxed in by walls (a doorway, a closet) is no start.
                ahead = starts[n + 1:n + 4]
                if n < len(starts) - 2 and not any(plan_path(heights, x0, y0, spawn_mj[:2], w, seen, radius=half_width, known=known,
                                                             ceiling=ceiling, height=height) is not None for w in ahead):
                    continue
                via, asked = via[n:], np.asarray(start, float).copy()
            break
    ground = terrain_z(heights, x0, y0, spawn_mj[0], spawn_mj[1])
    d.qpos[:] = m.qpos0
    d.qpos[robot.q0:robot.q0 + 7] = [spawn_mj[0], spawn_mj[1], ground + lift + 0.01, *yaw_quat(yaw)]
    d.qpos[robot.qadr(policy.names)] = policy.default
    for side in grippers.sides:
        grippers.reset(d, side, 1.0 if side == hold else opening[side])  # start where the schedule starts
    d.qvel[:] = 0
    mujoco.mj_forward(m, d)
    nominal = lift  # root height above the ground when standing

    names = [mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, b) for b in robot.bodies]
    scene_geoms = {g for g in range(m.ngeom) if (mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, g) or "").startswith("augur_")}
    frames, collisions, path = [], {}, [d.qpos[robot.q0:robot.q0 + 2].copy()]
    fell_at = stopped = None  # stopped: why the run ended early ("diverged", "left_scene", "unscanned")

    qa, da = robot.qadr(policy.names), robot.dadr(policy.names)
    slides = [n for n in policy.names if m.jnt_type[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, n)] == mujoco.mjtJoint.mjJNT_SLIDE]  # S1's torso lift
    joints = {"q": [], "dq": [], "tau": [], "target": []}
    base_vel, commands, cmd_now = [], [], list(policy.cmd_used)
    gripped = {"open_target_0_1": [], "width_m": [], "force_n": [], "carry_pose": []}
    held_frames, gap = [], []
    wheels = {"setpoint": [], "force_torque": [], "saturated": []} if hasattr(policy, "brake") else None  # BasePolicy

    def record():
        if grippers.sides:
            now = grippers.state(d)
            gripped["open_target_0_1"].append([round(opening[s], 3) for s in grippers.sides])
            gripped["width_m"].append([round(now[s][0], 4) for s in grippers.sides])
            gripped["force_n"].append([round(now[s][1], 2) for s in grippers.sides])
            gripped["carry_pose"].append([bool(s in carry and opening[s] < 0.5) for s in grippers.sides])
        if hold is not None:
            held_frames.append(np.round(np.r_[to_augur(d.xpos[obj], floor_h), quat_to_augur_xyzw(d.xquat[obj])], 4).tolist())
            gap.append(float(np.linalg.norm(d.xpos[obj] - d.site_xpos[site])))
        p = to_augur(d.xpos[robot.bodies], floor_h)
        q = quat_to_augur_xyzw(d.xquat[robot.bodies])
        frames.append(np.round(np.concatenate([p, q], axis=1), 4).reshape(-1).tolist())
        target = np.asarray(policy.targets, float)
        assert target.shape == (len(policy.names),), (target.shape, len(policy.names))
        for name, value in (("q", d.qpos[qa]), ("dq", d.qvel[da]), ("tau", d.qfrc_actuator[da]), ("target", target)):
            joints[name].append(np.round(value, 4).tolist())
        v = d.qvel[robot.v0:robot.v0 + 6]  # free joint: linear in the MuJoCo world, angular in the root's own frame
        base_vel.append(np.round(np.r_[v[0], v[2], -v[1], v[3:]], 4).tolist())
        commands.append([round(float(cmd_now[0]), 4), round(float(cmd_now[2]), 4)])
        if wheels is not None:
            wheels["setpoint"].append(np.round(policy.setpoint, 4).tolist())
            wheels["force_torque"].append(np.round(policy.applied, 2).tolist())
            wheels["saturated"].append(bool(policy.saturated))

    def physics(policy_on: bool, t: float):
        nonlocal fell_at, stopped
        if grippers.sides:
            opening.update({side: next((v for ti, v in reversed(schedule) if ti <= t), 1.0) for side in grippers.sides})
            if hold is not None and t < 0:  # the hand-over: the gripper open until t = 0 ...
                opening[hold] = 1.0
            if hold is not None and t < handover:  # ... and the object at the grasp point until HANDOVER_S (NATIVE_HANDOVER_S)
                quat = np.zeros(4)
                mujoco.mju_mat2Quat(quat, d.site_xmat[site])
                d.qpos[oq:oq + 7] = [*d.site_xpos[site], *quat]
                d.qvel[ov:ov + 6] = 0
            grippers.set(d, opening, policy.physics_dt * policy.decimation)
            for side, idx in carry.items():
                if policy_on and opening[side] < 0.5:
                    swing = CARRY_SWING.get(key, 0.0)
                    policy.targets[idx] = policy.default[idx] + swing * (policy.targets[idx] - policy.default[idx])
        for _ in range(policy.decimation):
            if policy_on:
                policy.torque()
            else:  # settle: hold the default pose with the policy's gains; a wheeled base brakes
                robot.pd(policy.names, policy.default, policy.kp, policy.kd, getattr(policy, "effort", None))
                if wheels is not None:
                    policy.brake()
            mujoco.mj_step(m, d)
        # MuJoCo resets the data on a bad acceleration and carries on: the warning counter is the signal.
        if d.warning[mujoco.mjtWarning.mjWARN_BADQACC].number or not (np.isfinite(d.qpos).all() and np.isfinite(d.qvel).all()):
            stopped = "diverged"
            return
        for c in d.contact[:d.ncon]:
            for mine, other in ((c.geom1, c.geom2), (c.geom2, c.geom1)):
                b = m.geom_bodyid[mine]
                # A foot on the ground is walking; a foot touching where the terrain steps by more than
                # STEP_M within 5 cm is kicking a wall or a box. (Contact normals on a heightfield are
                # not reliable enough to tell: flat floor gives sideways normals at prism edges.)
                if other in scene_geoms and b in robot.bodies and (
                        b not in feet or relief(heights, x0, y0, c.pos[0], c.pos[1]) > STEP_M):
                    name = names[robot.bodies.index(b)]
                    entry = collisions.setdefault(name, {"body": name, "first_t": round(t, 2), "steps": 0})
                    entry["steps"] += 1
        root = d.qpos[robot.q0:robot.q0 + 7]
        under = terrain_z(heights, x0, y0, root[0], root[1], radius=0.0)  # right under the root, not the wall beside it
        upright = 1 - 2 * (root[4] ** 2 + root[5] ** 2)  # world-up component of the root's up axis
        # A wheeled base's root rides 3 cm over the floor, inside the floor's noise: only its tilt tells a fall, and it
        # is tipping over well before 60 deg (BasePolicy.TIP_DEG).
        tilted = upright < (0.5 if nominal > 0.2 else math.cos(math.radians(BasePolicy.TIP_DEG)))
        if fell_at is None and ((nominal > 0.2 and root[2] - under < 0.5 * nominal) or tilted):
            fell_at = round(t, 2)
        if heights is not None and not on_grid(heights, x0, y0, root[0], root[1]):
            stopped = "left_scene"
        elif known is not None and not _patch(known, x0, y0, root[0], root[1], CELL_M, 0.0).all():
            stopped = "unscanned"  # walked off the capture onto floor nobody scanned: the rest would be made up

    dt = policy.physics_dt * policy.decimation
    for i in range(int(round(settle_s / dt))):
        physics(False, -settle_s + i * dt)
        if stopped == "diverged":
            raise ValueError("the simulation diverged while the robot settled at the spawn; pick another spot")
        if fell_at is not None:  # could not even stand there: no policy run, one frame
            fell_at, stopped = 0.0, "fell_at_spawn"
            break
    record()
    path[0] = d.qpos[robot.q0:robot.q0 + 2].copy()  # after the settle, like frame 0
    ticks = 0
    route = planned = goal_mj = reached_at = None
    if goal is not None:
        goal_mj = to_mj(goal, floor_h)[:2]
        cruise = abs(policy.cmd_used[0]) or 0.5
        if stopped is None:
            plan = lambda a, b: plan_path(heights, x0, y0, a, b, seen, radius=half_width, known=known, ceiling=ceiling, height=height)
            if via is None:
                route = plan(path[0], goal_mj)
            else:  # leg by leg along the recorded route; a waypoint the robot can't reach (under a desk, too tight) is skipped
                route, skipped = [path[0]], 0
                for w in to_mj(via, floor_h)[:, :2]:
                    leg = plan(route[-1], w)
                    if leg is None:
                        skipped += 1
                    elif np.hypot(*(leg[-1] - route[-1])) > 0.05:
                        route += leg[1:]
                route = route if len(route) > 1 else None
            planned = None if route is None else list(route)
            stopped = None if route else "blocked"  # no way there: no policy run, one frame
    if stopped is None:
        policy.start()
        for i in range(int(round(seconds / dt))):
            if route:
                root = d.qpos[robot.q0:robot.q0 + 7]
                if reached_at is None and math.hypot(*(route[-1] - root[:2])) < GOAL_M:
                    reached_at = round(i * dt, 2)
                if reached_at is not None:
                    if i * dt >= reached_at + 1.0:  # stood 1 s at the goal
                        break
                    cmd_now = policy.set_cmd(0.0, 0.0)
                else:
                    while len(route) > 1 and math.hypot(*(route[0] - root[:2])) < LOOK_M:
                        route.pop(0)
                    cmd_now = policy.set_cmd(*steer(root[:2], root_yaw(root[3:7]), route[0], cruise))
            policy.step()
            physics(True, i * dt)
            if stopped == "diverged":  # the data is garbage from here: keep the frames before it
                break
            record()
            path.append(d.qpos[robot.q0:robot.q0 + 2].copy())
            ticks = i + 1
            if stopped or (fell_at is not None and i * dt >= fell_at + 1.0):  # 1 s of the fall is enough
                break
    path = np.array(path)
    ended = round(ticks * dt, 2)
    distance = float(np.linalg.norm(np.diff(path, axis=0), axis=1).sum())
    start_a = to_augur(np.r_[path[0], ground], floor_h)
    end_a = to_augur(np.r_[path[-1], terrain_z(heights, x0, y0, *path[-1], radius=0.0)], floor_h)
    unseen = filled_cells = None
    if heights is not None:
        rc = np.clip(((path - [x0, y0]) / CELL_M).round().astype(int), 0, np.array(heights.shape)[::-1] - 1)
        unseen = round(float(1 - seen[rc[:, 1], rc[:, 0]].mean()), 3)
        if filled is not None:
            filled_cells = len({(r, c) for c, r in rc if filled[r, c]})
    vx = policy.cmd_used[0]
    failure = (stopped or ("fell" if fell_at is not None else "timeout" if goal is not None and reached_at is None
                           else "collision" if collisions else "stalled" if goal is None and abs(vx) > 0.1 and ended
                           and distance / ended < 0.2 * abs(vx) else "none"))
    end_yaw = root_yaw(d.qpos[robot.q0 + 3:robot.q0 + 7])
    go = None
    if goal is not None:
        mj3 = lambda p: np.r_[p, terrain_z(heights, x0, y0, p[0], p[1], radius=0.0)]
        left = float(np.linalg.norm(path[-1] - goal_mj))
        # Following a recording: the route may end early where the robot does not fit (a gap the person slipped
        # through). That is "route_blocked", not "reached", even though the robot got to the end of what it could plan.
        cut_short = via is not None and reached_at is not None and left > 1.0
        if cut_short and failure == "none":
            failure = "route_blocked"
        go = {"goal_augur": list(map(float, goal)), "reached": reached_at is not None and not cut_short, "reached_at_s": None if cut_short else reached_at,
              "stopped_at_s": reached_at if cut_short else None,
              "distance_left_m": round(left, 3) if math.isfinite(left) else None, "reach_radius_m": GOAL_M,
              "followed_recording": via is not None, "waypoints": None if via is None else len(via),
              "waypoints_skipped": None if via is None else skipped if planned is not None else len(via),
              "cruise_mps": cruise, "controller": "A* on the heightfield + heading steer (scripted, not learned)",
              # every 4th waypoint is plenty to draw
              "path_augur": None if planned is None else [np.round(to_augur(mj3(p), floor_h), 3).tolist()
                                                          for p in [*planned[:-1:4], planned[-1]]]}
    held = None
    if hold is not None:
        times, gap_m = np.arange(len(gap)) * dt, np.array(gap)  # frame 0 is t = 0, after the settle
        close_t = next((max(t, 0.0) for t, v in schedule if v < 0.5), None)
        release_t = None if close_t is None else next((t for t, v in schedule if t > close_t and v >= 0.5), None)
        # measured once the object is free: 0.5 s after the close, and not while the hand-over still pins it
        window = (np.zeros(len(gap_m), bool) if close_t is None else
                  (times >= max(close_t + 0.5, handover)) & (times < (math.inf if release_t is None else release_t)))
        held = {"side": hold, "size_m": [2 * h for h in HOLD_SIZE], "mass_kg": hold_kg, "closed_at_s": close_t, "released_at_s": release_t,
                "pinned_until_s": handover,
                "held": bool(window.any() and gap_m[window].max() < 0.03),
                "max_gap_m_while_closed": round(float(gap_m[window].max()), 4) if window.any() else None,
                "gap_m_at_end": round(float(gap_m[-1]), 3),
                "fell_away_after_release": None if release_t is None or ended < release_t + 0.5 else bool(gap_m[-1] > 0.1),
                "rule": "held: the object's centre stays within 3 cm of the grasp point from 0.5 s after the close (and after the pin) until the release; "
                        "fell away: over 10 cm from it at the end, at least 0.5 s after the release"}
    outcome = {
        "schema": "augur.robot-outcome.v1",
        "robot": key, "robot_name": info["name"], "policy": policy.source, "licence": info["licence"],
        "command": {"vx_mps": policy.cmd_used[0], "wz_radps": policy.cmd_used[2], "requested": list(cmd)},
        "seconds": seconds, "settle_s": settle_s,
        "fell": fell_at is not None, "fell_at_s": fell_at,
        "fall_rule": "root height above the terrain under it < 0.5 x its standing height, or the root tilted > 60 deg "
                     f"(a wheeled base, root under 0.2 m: tilted > {BasePolicy.TIP_DEG:g} deg only)",
        # none | collision (stayed up, touched the scene) | stalled (< 20 % of the commanded speed) | fell |
        # fell_at_spawn | left_scene | unscanned (walked onto unscanned floor) | diverged. The run stops
        # 1 s after a fall, and at left_scene / unscanned / diverged.
        # With a goal: blocked (no path, nothing simulated) | timeout (budget ran out before the goal); no stalled.
        "failure_mode": failure, "ended_at_s": ended,
        "goal": go, "end_yaw_rad": round(end_yaw, 4) if math.isfinite(end_yaw) else yaw,
        "mean_speed_mps": round(distance / ended, 3) if ended else 0.0,
        "spawn_adjusted_m": round(float(np.linalg.norm(spawn_mj[:2] - asked)), 3),
        "spawn_clear_radius_m": round(radius, 3),  # floor flat and free of walls this far round the spawn
        "path_half_width_m": round(half_width, 3),  # the planner keeps walls this far from the path
        "standing_height_m": round(height, 3),  # overhangs lower than this block the robot
        "unobserved_path_fraction": unseen,  # share of the path over cells the capture never saw (assumed floor)
        "height_filled_path_cells": filled_cells,  # path cells (CELL_M) over capture holes given the captured floor's height
        "standing_root_height_m": round(nominal, 3),
        "collisions": sorted(collisions.values(), key=lambda e: e["first_t"]),
        "distance_m": round(distance, 3),
        "displacement_m": round(float(np.linalg.norm(path[-1] - path[0])), 3),
        "start_augur": np.round(start_a, 3).tolist(), "end_augur": np.round(end_a, 3).tolist(),
        "spawn_augur": None if spawn is None else list(map(float, spawn)), "yaw_rad": yaw,
        "scene": {**provenance, "floor_height_m": floor_h, "cell_m": CELL_M if heights is not None else None,
                  "top_m": round(height + HEADROOM_M, 3), "hfield_shape": None if heights is None else list(heights.shape),
                  "overhang_boxes": None if boxes is None else len(boxes),
                  "source_job": None if job is None else job.name, "mjcf": str(mjcf)},
        "gripper": None if not grippers.sides else {
            **gripper_info(key, grippers),
            # per frame: rollout gripper.carry_pose
            "carry_pose": None if not carry else {
                "rule": "while a gripper is closed, its arm's joints that the policy commands keep this fraction of the policy's swing about the default pose",
                "swing_kept": CARRY_SWING.get(key, 0.0), "joints": {side: [policy.names[i] for i in idx] for side, idx in carry.items()}},
            "schedule": schedule},
        "held_object": held,
        "base": None if wheels is None else {**policy.info(), "saturated_fraction": round(float(np.mean(wheels["saturated"])), 3) if wheels["saturated"] else 0.0},
        "synthetic": True,  # a simulated rollout, not captured data
        "simulator": f"MuJoCo {mujoco.__version__}",
        "runtime_s": None,
    }
    rollout = {"schema": SCHEMA, "fps": round(1 / dt), "frame": "augur world: metres, +Y up (same as the job's scene)",
               "pose": "[x, y, z, qx, qy, qz, qw] per body, world frame", "robot": key,
               "bodies": names, "frames": frames,
               # Robot state and action per frame, as a policy dataset wants them (LeRobot-style observation.state /
               # action): joint positions (rad), velocities (rad/s), applied joint torques (N m, PD after effort
               # limits), and the PD targets the controller tracked. policy_commanded: the joints the policy itself
               # outputs; the other joints in `names` are held at their default pose by PD.
               "joints": {"names": list(policy.names), "policy_commanded": list(policy.commanded),
                          "units": {"q": "rad", "dq": "rad/s", "tau": "N m", "target": "rad"},
                          "slide_joints": slides,  # these in m, m/s, N and m instead
                          **joints},
               "base_velocity": base_vel,  # [vx, vy, vz] m/s in the Augur world frame, [wx, wy, wz] rad/s in the root's frame
               "command": commands,  # [forward m/s, turn rad/s] given to the policy at that frame (a wheeled base: its velocity command)
               # A wheeled base (BasePolicy): per frame, its ramped velocity setpoint [forward, sideways m/s, turn rad/s] (the
               # base's frame), the force [x, y N] (MuJoCo world) and torque [about the root's z, N m] it applied at the root
               # in place of wheel traction, and whether they hit the traction cap (the wheels slip).
               "base_actuation": None if wheels is None else {**wheels, "frame": "setpoint: base frame; force: MuJoCo world x, y at the root",
                                                               "units": "setpoint m/s, m/s, rad/s; force N; torque N m"},
               # Per frame, per side in "sides": the commanded opening (gripper_open_0_1), the width between the
               # pads (claw_width_m) and the grip force (N, mean of the two fingers).
               "gripper": {"sides": list(grippers.sides), **gripped} if grippers.sides else None,
               "held_object": None if hold is None else {"size_m": [2 * h for h in HOLD_SIZE], "pose": "[x, y, z, qx, qy, qz, qw]",
                                                         "frames": held_frames},
               "outcome": outcome}
    outcome["runtime_s"] = round(time.time() - started, 1)
    (out / "rollout.json").write_text(json.dumps(rollout, separators=(",", ":"), allow_nan=False))  # never NaN into the viewer
    (out / "outcome.json").write_text(json.dumps(outcome, indent=2, allow_nan=False))
    return outcome


def grasp_check(key: str, seconds: float = 20.0, side: str = "right", kg: float = HOLD_KG) -> dict:
    """Does the gripper work? Flat floor: the test box is handed into the open gripper, which closes on it at
    t = 0; the robot walks at 0.5 m/s and opens it 1 s before the end. It passes when the box is held
    until the release and falls away after it, the robot stays up, and the same run with the gripper left
    open drops the box (so what held it was the grip, not a stuck contact). 20 s: a 4 s carry passed T2
    while its box was sliding out (lost at 11.4 s), and at 12 s Tien Kung's slower creep (lost at about 40 s) did
    not show."""
    import tempfile

    runs = {}
    for name, grip, length in (("closed", [(0.0, 0.0), (seconds - 1.0, 1.0)], seconds), ("open", [], 2.0)):
        with tempfile.TemporaryDirectory() as tmp:
            o = simulate(key, Path(tmp), cmd=(0.5, 0.0), seconds=length, grip=grip, hold=side, hold_kg=kg)
        runs[name] = {**{k: o["held_object"][k] for k in ("held", "max_gap_m_while_closed", "gap_m_at_end", "fell_away_after_release")},
                      "fell": o["fell"], "distance_m": o["distance_m"]}
    c, o = runs["closed"], runs["open"]
    passed = c["held"] and c["fell_away_after_release"] and not c["fell"] and not o["held"] and o["gap_m_at_end"] > 0.1
    return {"passed": bool(passed), "side": side, "object": {"size_m": [2 * h for h in HOLD_SIZE], "mass_kg": kg},
            "command": f"vx 0.5 m/s, {seconds} s, flat floor; closed at 0 s, opened at {seconds - 1.0} s; open control 2 s", **runs}


def payload_check(key: str, side: str = "right") -> dict:
    """PAYLOAD_KG's runs, reproducible: grasp_check's closed run with the box at 0.2 kg (also carried 20 s), 1 kg and 2 kg."""
    import tempfile

    rows = []
    for kg, seconds in ((0.2, 20.0), (1.0, 12.0), (2.0, 12.0)):
        with tempfile.TemporaryDirectory() as tmp:
            o = simulate(key, Path(tmp), cmd=(0.5, 0.0), seconds=seconds, grip=[(0.0, 0.0), (seconds - 1.0, 1.0)], hold=side, hold_kg=kg)
        rows.append({"kg": kg, "seconds": seconds, "held": o["held_object"]["held"], "max_gap_m": o["held_object"]["max_gap_m_while_closed"],
                     "robot_fell": o["fell"], "distance_m": o["distance_m"]})
    held = [r["kg"] for r in rows if r["held"] and not r["robot_fell"]]
    dropped = [r["kg"] for r in rows if not r["held"]]
    return {"held": max(held) if held else None, "dropped": min(dropped) if dropped else None, "runs": rows}


# ---- web models ------------------------------------------------------------------------------------
def web_glb(key: str, path: Path, budget_tris: int = 80_000) -> dict:
    """The robot's visual geoms as a glTF binary: one node per body, named like the body, mesh in the
    body's own frame, node transform = its standing pose in the Augur frame (+Y up, feet at y = 0).
    The viewer replays rollout.json by setting each node's world position/quaternion."""
    import mujoco
    import open3d as o3d
    import trimesh

    spec, _ = scene_spec(key)
    robot = Robot(spec.compile())
    policy = POLICIES[ROBOTS[key]["policy"]](key, robot, (0.0, 0.0))
    lift, _ = standing_offset(robot, policy.names, policy.default)
    m, d = robot.m, robot.d
    d.qpos[robot.q0 + 2] = lift
    mujoco.mj_forward(m, d)
    visual = [g for g in range(m.ngeom) if m.geom_bodyid[g] in robot.bodies and not (m.geom_contype[g] or m.geom_conaffinity[g])]
    if not visual:
        visual = [g for g in range(m.ngeom) if m.geom_bodyid[g] in robot.bodies]
    tri_count = {g: (m.mesh_facenum[m.geom_dataid[g]] if m.geom_type[g] == mujoco.mjtGeom.mjGEOM_MESH else 200) for g in visual}
    total = sum(tri_count.values())
    scene = trimesh.Scene()
    for b in robot.bodies:
        parts = []
        for g in (g for g in visual if m.geom_bodyid[g] == b):
            t = m.geom_type[g]
            if t == mujoco.mjtGeom.mjGEOM_MESH:
                mesh = m.geom_dataid[g]
                v = m.mesh_vert[m.mesh_vertadr[mesh]:m.mesh_vertadr[mesh] + m.mesh_vertnum[mesh]].astype(float)
                f = m.mesh_face[m.mesh_faceadr[mesh]:m.mesh_faceadr[mesh] + m.mesh_facenum[mesh]]
                target = max(int(budget_tris * len(f) / total), 60)
                if len(f) > target:
                    o = o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(v), o3d.utility.Vector3iVector(f))
                    o = o.simplify_quadric_decimation(target)
                    v, f = np.asarray(o.vertices), np.asarray(o.triangles)
                part = trimesh.Trimesh(v, f, process=False)
            elif t == mujoco.mjtGeom.mjGEOM_BOX:
                part = trimesh.creation.box(extents=2 * m.geom_size[g])
            elif t == mujoco.mjtGeom.mjGEOM_SPHERE:
                part = trimesh.creation.icosphere(2, radius=m.geom_size[g][0])
            elif t == mujoco.mjtGeom.mjGEOM_CAPSULE:
                part = trimesh.creation.capsule(height=2 * m.geom_size[g][1], radius=m.geom_size[g][0])
            elif t == mujoco.mjtGeom.mjGEOM_CYLINDER:
                part = trimesh.creation.cylinder(radius=m.geom_size[g][0], height=2 * m.geom_size[g][1])
            else:
                continue
            local = np.eye(4)  # geom in its body's frame
            local[:3, :3] = _rot(m.geom_quat[g])
            local[:3, 3] = m.geom_pos[g]
            part.apply_transform(local)
            rgba = m.mat_rgba[m.geom_matid[g]] if m.geom_matid[g] >= 0 else m.geom_rgba[g]
            part.visual = trimesh.visual.ColorVisuals(part, vertex_colors=np.tile((np.clip(rgba, 0, 1) * 255).astype(np.uint8), (len(part.vertices), 1)))
            parts.append(part)
        if not parts:
            continue
        name = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, b)
        pose = np.eye(4)
        pose[:3, :3] = _rot(qmul(Q_TO_AUGUR, d.xquat[b]))
        pose[:3, 3] = to_augur(d.xpos[b], 0.0)
        scene.add_geometry(trimesh.util.concatenate(parts), node_name=name, geom_name=f"{name}-mesh", transform=pose)
    path.parent.mkdir(parents=True, exist_ok=True)
    scene.export(path)
    tops = [d.geom_xpos[g][2] + m.geom_rbound[g] for g in visual]
    return {"glb": path.name, "bytes": path.stat().st_size, "standing_height_m": round(float(max(tops)), 3),
            "triangles": int(sum(len(geom.faces) for geom in scene.geometry.values()))}


def _rot(q) -> np.ndarray:
    w, x, y, z = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
                     [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
                     [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])


def build_web(keys=None, out: Path | None = None) -> dict:
    out = out or ROBOTS_DIR / "web"
    entries = []
    for key in keys or ROBOTS:
        info = ROBOTS[key]
        try:
            entry = web_glb(key, out / f"{key}.glb")
            import tempfile
            with tempfile.TemporaryDirectory() as tmp:  # measured, not assumed: does it stay up on flat ground?
                o = simulate(key, Path(tmp), cmd=(0.5, 0.0), seconds=6.0)
            entry["flat_check"] = {"command": "vx 0.5 m/s, 6 s, flat floor", "fell": o["fell"], "fell_at_s": o["fell_at_s"],
                                   "displacement_m": o["displacement_m"], "end_augur": o["end_augur"]}
            if key in GRIPPERS or key in NATIVE_GRIPPERS:
                entry["grasp_check"] = grasp_check(key)
        except Exception as error:  # a model that does not compile is listed without a GLB, with the reason
            entry = {"glb": None, "error": f"{type(error).__name__}: {error}"}
        entries.append({"id": key, "name": info["name"], "kind": info["kind"], "licence": info["licence"],
                        "has_policy": info["policy"] != "stand", "policy": info["policy"],  # has_policy: it can move on command
                        "locomotion": {"stand": "none (PD stand)", "base": "scripted wheeled base"}.get(info["policy"], "learned walking policy"), "grippers": sorted(GRIPPERS.get(key) or NATIVE_GRIPPERS.get(key, {})), **entry})
        print(json.dumps(entries[-1]), flush=True)
    index = {"schema": "augur.robots.v1", "frame": "glTF +Y up, metres; nodes named like the MuJoCo bodies",
             "robots": entries}
    (out / "robots.json").write_text(json.dumps(index, indent=2))
    return index


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("job", nargs="?", type=Path, help="spatial job folder (its collision geometry is the scene)")
    parser.add_argument("--flat", action="store_true", help="flat floor instead of a job's scene")
    parser.add_argument("--robot", default="k1", choices=sorted(ROBOTS))
    parser.add_argument("--spawn", type=float, nargs=3, metavar=("X", "Y", "Z"), help="Augur world point on the floor")
    parser.add_argument("--yaw", type=float, default=0.0, help="heading about world up, radians (0 = +X)")
    parser.add_argument("--vx", type=float, default=0.5, help="forward speed command, m/s")
    parser.add_argument("--wz", type=float, default=0.0, help="turn rate command, rad/s")
    parser.add_argument("--seconds", type=float, default=10.0)
    parser.add_argument("--goal", type=float, nargs=3, metavar=("X", "Y", "Z"),
                        help="walk to this Augur point (--vx is then the top speed, --seconds the time budget)")
    parser.add_argument("--follow", action="store_true", help="walk the recording's own route (the job's walk_path.json)")
    parser.add_argument("--grip", help="gripper schedule for both hands, T:OPENING,... (s from the start, 0 closed - 1 open), e.g. 0:0,3:1")
    parser.add_argument("--hold", choices=("left", "right"), help="hand the test box into this gripper at t = 0")
    parser.add_argument("--grasp-check", action="store_true", help="run grasp_check for --robot and print it")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--build-web", action="store_true", help="write <robots>/web/<robot>.glb and robots.json")
    parser.add_argument("--robots", help="comma-separated ids for --build-web (default: all)")
    a = parser.parse_args()
    if os.environ.get("CUDA_VISIBLE_DEVICES") != "":
        os.environ["CUDA_VISIBLE_DEVICES"] = ""  # CPU only: the GPU belongs to the fitting queue
    try:
        os.nice(10)
    except (AttributeError, OSError):
        pass
    if a.build_web:
        build_web(a.robots.split(",") if a.robots else None)
    elif a.grasp_check:
        print(json.dumps(grasp_check(a.robot), indent=2))
    else:
        if not a.out or (a.job is None and not a.flat):
            parser.error("give a job folder (or --flat) and --out")
        grip = [tuple(map(float, step.split(":"))) for step in a.grip.split(",")] if a.grip else None
        print(json.dumps(simulate(a.robot, a.out, None if a.flat else a.job, a.spawn, a.yaw, (a.vx, a.wz), a.seconds, goal=a.goal,
                                  follow=a.follow, grip=grip, hold=a.hold), indent=2))
        sys.stdout.flush()
        os._exit(0)  # the files are written: skip the interpreter's slow teardown (20 s of freeing MuJoCo and torch state)
