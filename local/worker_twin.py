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
  posture is ASSUMED (no IMU, no room): the neck takes the head's downward pitch up to --neck-max (30 deg), and
  the trunk leans forward about the hips (0.53 x stature) by the rest, at most 50 deg; the trunk's yaw is the
  head's. Head translation is unknown (body-centred). p_worker = R_cam p_cam + eye, both per sample in
  samples[].head; the lean is samples[].torso.

Head pitch and roll: gravity read off each photo, the vertical vanishing point of its line segments (LSD,
RANSAC over the segments' planes through the camera, refit by SVD). A photo is kept only when that vertical
is plausible for a worker's head and agrees with its neighbours' (VP_* below); hand samples slerp between
kept photos on the frameId clock (mentra_retarget.head_at). Elsewhere the head is assumed level, and says so.
Wrists are never clamped to the arm: samples beyond the canonical arm's reach are counted (summary.reach).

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
import mentra_arm as ma  # noqa: E402

mr, le = ma.mr, ma.mr.le
SCHEMA = "augur.worker-twin.v1"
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
TO_WORLD = np.array([[1.0, 0, 0], [0, 0, 1], [0, -1, 0]])  # torso (REP-103) -> a +Y-up world, as head_at's poses use
# Posture (assumed). Hip joint height from the same Drillis & Contini model (greater trochanter, 0.530 H). A standing
# worker looking down at a counter bends the neck first and then leans the trunk; ponytail: one split rule, a
# calibration knob (--neck-max) rather than a measured posture, which needs a body-facing camera.
HIP_H, NECK_MAX_DEG, TRUNK_MAX_DEG = 0.530, 30.0, 50.0
# The robot claw each hand drives: mentra_retarget.gripper's pose (grasp point midway between thumb and index tips,
# +Y closing thumb -> index, +Z approach), opened by the thumb-index aperture over a full human opening (mentra_retarget's
# max_human_aperture_m) times Augur's gripper stroke (robot_sim.GRIP_OPEN_M: 12 cm since 2026-11-12, 8 cm before).
CLAW_HUMAN_MAX_M, CLAW_OPEN_M = 0.10, 0.12
# The robot each hand's claw belongs to: a Booster T2, its own arm links posed by its own joints (IK on
# spatial/service/robot_sim.py's T2, as robot_task.py drives it), holding Booster's YS gripper (booster_assets
# T2_31dof_YSgripper, BSD-3-Clause), whose arm is the same (every shared body and joint matches T2_31dof, checked
# 2026-11-12). The YS gripper is a parallelogram linkage: per side six hinges (driving, follower and finger links) at one
# angle, 0 = open (pads 9.1 cm apart) to 1.155 rad = shut; the MJCF ties them by no equality, so the twin sets all six.
# Its pads are the fingers' force-sensor meshes; the grasp point is midway between them, ~23 cm out from the wrist roll
# joint. T2_BODIES: the links drawn, per side (the YS ones come from YS_GLB, written beside worker_twin.json).
SERVICE = HERE.parent / "spatial" / "service"
YS_MJCF = "booster_assets/robots/T2/T2_31dof_YSgripper/T2_31dof_YSgripper.xml"
YS_GLB = "t2_ys_gripper.glb"
T2_ARM = ["shoulder_pitch_link", "shoulder_roll_link", "elbow_pitch_link", "elbow_yaw_link", "wrist_pitch_link", "wrist_yaw_link"]
YS_BODIES = ["wrist_roll_link", "right_driving_link", "right_finger", "left_driving_link", "left_finger", "right_follower_link",
             "left_follower_link"]
T2_BODIES = T2_ARM + YS_BODIES
T2_REACH_OK_M = 0.02
# IK continuity: the previous sample's answer (up to T2_PREV_S before) is one more start, and among answers that reach,
# the least claw-axis error plus T2_STEP_DEG_PER_RAD per rad of joint step wins (ponytail: a tuning knob, not a
# trajectory optimiser; summary.t2 reports the joint steps left).
T2_PREV_S, T2_STEP_DEG_PER_RAD = 0.5, 10.0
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


def photo_down(image, k, dist, seed: int) -> tuple[np.ndarray | None, str | None, int]:
    """(unit gravity in the cam frame, rejection reason, inlier segments) from one grey picture's vertical
    vanishing point. Each segment spans a plane through the camera; the vertical direction lies in the planes
    of all vertical edges. RANSAC tries only plausible verticals, so a dominant horizontal direction is not taken."""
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
    best, score = None, 0.0
    for _ in range(VP_ITERATIONS):
        i, j = rng.choice(len(n), 2, replace=False)
        v = np.cross(n[i], n[j])
        if np.linalg.norm(v) < 1e-6:
            continue
        v = v / np.linalg.norm(v) * (1 if v[1] >= 0 else -1)  # down is image-down (+Y) for a head not upside down
        if plausible(v) and length[np.abs(n @ v) < band].sum() > score:
            best, score = v, length[np.abs(n @ v) < band].sum()
    inliers = np.abs(n @ best) < band if best is not None else np.zeros(len(n), bool)
    if inliers.sum() < VP_MIN_INLIERS:
        return None, "no_plausible_vertical", int(inliers.sum())
    v = np.linalg.svd(n[inliers] * length[inliers, None])[2][-1]
    v = v if v[1] >= 0 else -v
    return (v, None, int(inliers.sum())) if plausible(v) else (None, "no_plausible_vertical", int(inliers.sum()))


def photo_row(frame_id: int, image, k, dist, source: str) -> dict:
    """One picture's gravity, pitch, roll and inliers, or why it gave none."""
    down, reason, count = photo_down(image, k, dist, frame_id)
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


def load_video(root: Path) -> list[dict]:
    """video.jsonl segments whose file exists inside the run folder, in frameId order."""
    path, out = root / "video.jsonl", []
    if path.is_file():
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                seg = json.loads(line)
            except ValueError:
                continue
            file = root / str(seg.get("file", ""))
            if isinstance(seg.get("frameId"), int) and file.is_file() and file.resolve().is_relative_to(root.resolve()):
                out.append({"file": Path(seg["file"]).as_posix(), "frame_id": seg["frameId"], "path": file})
    return sorted(out, key=lambda seg: seg["frame_id"])


def video_frames(segments: list[dict], wanted: set):
    """(frameId, grey picture, picture time s in its file, segment index) for every wanted frameId in the video,
    in order; sets each segment's "frames" to the pictures it holds."""
    for si, seg in enumerate(segments):
        cap, n = cv2.VideoCapture(str(seg["path"])), 0
        while cap.grab():
            if seg["frame_id"] + n in wanted:
                ok, picture = cap.retrieve()
                if ok:
                    yield seg["frame_id"] + n, cv2.cvtColor(picture, cv2.COLOR_BGR2GRAY), cap.get(cv2.CAP_PROP_POS_MSEC) / 1000, si
            n += 1
        cap.release()
        seg["frames"] = n


def trunk_pose(up, neck_max_deg: float = NECK_MAX_DEG) -> tuple[float, np.ndarray]:
    """(forward lean of the trunk about the hips, rad; the trunk's up axis in the cam frame) for a cam-frame gravity
    "up": the neck takes the head's downward pitch up to neck_max_deg, the trunk leans by the rest (<= TRUNK_MAX_DEG)."""
    lean = math.radians(min(max(angles(-np.asarray(up, float))[0] - neck_max_deg, 0.0), TRUNK_MAX_DEG))
    return lean, ma.torso_axes(np.asarray(up, float)) @ np.array([math.sin(lean), 0.0, math.cos(lean)])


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
    """A standing Booster T2 with YS grippers reaching for each claw target with its own 7-joint arms:
    robot_task.Task.solve_arm (damped least squares on the grasp point, approach and closing axes, within the joint
    limits) on robot_sim's T2 with a site at the YS grasp point. The robot is the worker's size (lengths divide by `scale`,
    the worker's shoulder height over the T2's), its shoulder joints above the worker frame's origin, and its trunk leans
    about its own hip-pitch axis. Kinematic only: balance on the standing legs is not checked. Needs MuJoCo and the robot
    models (robot_sim.ROBOTS_DIR)."""

    def __init__(self, shoulder_z: float):
        if str(SERVICE) not in sys.path:
            sys.path.insert(0, str(SERVICE))
        import types

        import mujoco
        import robot_sim as rs
        import robot_task as rt

        sides = {"left": 1.0, "right": -1.0}
        spec, _ = rs.scene_spec("t2")
        # The YS grasp frame on each wrist roll link: +Y closing (the link's Z), +Z approach along the fingers (its +Y on
        # the left, -Y on the right). Bodies found by walking the tree: spec.body() can return the wrong one once bodies
        # were added (robot_sim.add_grippers).
        wrists = {b.name: b for b in spec.worldbody.find_all(mujoco.mjtObj.mjOBJ_BODY)}
        for side, s in sides.items():
            y, z, quat = np.array([0.0, 0.0, 1.0]), np.array([0.0, s, 0.0]), np.zeros(4)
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
        self.site = {side: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_SITE, f"{side}_ys_grip") for side in sides}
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
        self.mid = {side: m.jnt_range[[joint(n) for n in arm[side][1]]].mean(axis=1) for side in sides}
        # Neck: yaw then pitch (+ down), the T2's own joints; its pitch range is narrower than a person's neck.
        self.neck = [rt.HEAD["yaw"], rt.HEAD["pitch"]]
        self.neck_range = m.jnt_range[joint(rt.HEAD["pitch"])].copy()
        self.head_bodies = [body("head_yaw_link"), body("head_pitch_link")]
        # The YS model: its root and every joint it shares with the IK model copied by name, its gripper hinges set together.
        ys = self.ys = mujoco.MjModel.from_xml_path(str(rs.ROBOTS_DIR / YS_MJCF))
        self.ys_d = mujoco.MjData(ys)
        name = lambda j: mujoco.mj_id2name(ys, mujoco.mjtObj.mjOBJ_JOINT, j)  # noqa: E731
        free = next(j for j in range(ys.njnt) if ys.jnt_type[j] == mujoco.mjtJoint.mjJNT_FREE)
        pairs = [(ys.jnt_qposadr[free] + i, robot.q0 + i) for i in range(7)]
        pairs += [(ys.jnt_qposadr[j], m.jnt_qposadr[joint(name(j))]) for j in range(ys.njnt) if j != free and joint(name(j)) >= 0]
        self.copy = np.array(pairs).T
        self.bodies = {side: [mujoco.mj_name2id(ys, mujoco.mjtObj.mjOBJ_BODY, f"{side}_{n}") for n in T2_BODIES] for side in sides}
        moving = {side: self.bodies[side][len(T2_ARM) + 1:] for side in sides}  # below the wrist roll link
        self.hinges = {side: ys.jnt_qposadr[[j for j in range(ys.njnt) if ys.jnt_bodyid[j] in moving[side]]] for side in sides}
        self.shut = float(ys.jnt_range[mujoco.mj_name2id(ys, mujoco.mjtObj.mjOBJ_JOINT, "left_gripper_joint")][1])
        self.q_grid = np.linspace(0.0, self.shut, 48)
        self.table = {side: self._table(side) for side in sides}
        self.max_gap = float(self.table["left"][0][0])

    def _table(self, side: str) -> tuple[np.ndarray, np.ndarray]:
        """(pad gap m, grasp point in the wrist roll link) at each q_grid angle: the gap between the pads' inner faces
        along the closing axis, the point midway between the pads' boxes."""
        mj, ys, d = self.mj, self.ys, self.ys_d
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

    def grasp_site(self, side: str, open_0_1: float) -> tuple[float, float]:
        """Open `side`'s YS gripper to open_0_1 of its stroke (pad gap = open_0_1 x max_gap) and move its grasp site to the
        pads' midpoint there: (hinge angle rad, pad gap m)."""
        gaps, points = self.table[side]
        gap = float(np.clip(open_0_1, 0.0, 1.0)) * self.max_gap
        q = float(np.interp(gap, gaps[::-1], self.q_grid[::-1]))
        self.task.m.site_pos[self.site[side]] = [np.interp(q, self.q_grid, points[:, i]) for i in range(3)]
        return q, gap

    def _lean(self, lean: float) -> None:
        """The standing pose with the trunk (the root) turned forward by `lean` rad about the hip-pitch axis."""
        robot, d = self.robot, self.task.d
        d.qpos[:] = self.stand
        turn = np.array([[math.cos(lean), 0.0, math.sin(lean)], [0.0, 1.0, 0.0], [-math.sin(lean), 0.0, math.cos(lean)]])
        d.qpos[robot.q0:robot.q0 + 3] = self.pivot + turn @ (self.stand[robot.q0:robot.q0 + 3] - self.pivot)
        d.qpos[robot.q0 + 3:robot.q0 + 7] = [math.cos(lean / 2), 0.0, math.sin(lean / 2), 0.0]

    def _poses(self, data, bodies) -> list:
        return [r4(np.r_[self.rs.to_augur(data.xpos[b], 0.0), self.rs.quat_to_augur_xyzw(data.xquat[b])]) for b in bodies]

    def posture(self, lean: float, pitch_deg: float, roll_deg: float) -> tuple[float, dict]:
        """The T2's trunk lean (rad) and its head on its own neck, for the worker's head pitch (deg down) and lean (rad):
        the neck takes the worker's neck bend within the T2's range and the trunk leans by the rest (0 to TRUNK_MAX_DEG),
        so the T2's head points down as far as the glasses did. What still differs is reported (deg), roll too: the T2's
        neck has none. Head links' poses as reach's bodies."""
        neck = math.radians(pitch_deg) - lean
        pitch = float(np.clip(neck, *self.neck_range))
        t2_lean = float(np.clip(lean + neck - pitch, 0.0, math.radians(TRUNK_MAX_DEG)))
        self._lean(t2_lean)
        ik = self.task.ik_data
        ik.qpos[:] = self.task.d.qpos
        ik.qpos[self.robot.qadr(self.neck)] = [0.0, pitch]
        self.mj.mj_kinematics(self.task.m, ik)
        return t2_lean, {"lean_deg": round(math.degrees(t2_lean), 1), "q": [0.0, round(pitch, 4)],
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

    def _solve(self, side: str, seed, target, axes_w) -> tuple[np.ndarray, float]:
        """robot_task.Task.solve_arm from one start: it tries d's arm, the policy default and ik_last, all `seed` here."""
        task = self.task
        task.d.qpos[self.robot.qadr(self.joint_names[side])] = seed
        task.policy.default[task.arm[side][0]] = seed
        task.ik_last = {side: np.asarray(seed, float)}
        return self.solve(task, side, target, axes_w[:, 2], closing=axes_w[:, 1])

    def reach(self, side: str, lean: float, grip_w, axes_w, open_0_1: float, prev=None) -> dict:
        """The T2's `side` arm with its grasp point at grip_w (worker metres) and its claw axes axes_w (columns X, Y closing,
        Z approach; worker frame), its trunk leaned by `lean` rad, its YS gripper opened to open_0_1 of its stroke.
        Position first, from each start (standing, mid-range, `prev`: the previous sample's joint angles): solve_arm's
        answer for the grasp point with the claw's axes (pose_error_m: its position miss), then the least change that
        puts the grasp point on the target or nearest it (reach_error_m: that miss, worker metres), the claw's axes as
        close as that leaves them (approach and closing errors, deg; closing either way round, 0-90). An answer that
        reaches wins, the least axis error plus T2_STEP_DEG_PER_RAD per rad of step from `prev` first; else the least
        miss. Also the hinge angle and pad gap, the arm's joint angles, the grasp point and each T2_BODIES link's pose
        (Augur frame, as the dashboard's /robots GLB nodes: +X forward, +Y up, +Z right; robot metres, before the scale)."""
        robot, task, m, site = self.robot, self.task, self.task.m, self.site[side]
        q_grip, gap = self.grasp_site(side, open_0_1)
        self._lean(lean)
        axes_w = np.asarray(axes_w, float)
        target = np.asarray(grip_w, float) / self.scale
        ik, qadr = task.ik_data, robot.qadr(self.joint_names[side])
        deg = lambda c: math.degrees(math.acos(float(np.clip(c, -1, 1))))  # noqa: E731
        best = None
        for seed in [s for s in (prev, self.rest[side], self.mid[side]) if s is not None]:
            q, residual = self._solve(side, np.asarray(seed, float), target, axes_w)
            ik.qpos[:] = task.d.qpos
            ik.qpos[qadr] = q
            miss = self._point(side, target)
            frame = ik.site_xmat[site].reshape(3, 3)
            errors = (deg(frame[:, 2] @ axes_w[:, 2]), deg(abs(frame[:, 1] @ axes_w[:, 1])))
            q = ik.qpos[qadr].copy()
            step = 0.0 if prev is None else T2_STEP_DEG_PER_RAD * float(np.linalg.norm(q - np.asarray(prev, float)))
            key = (0, 0.0, max(errors) + step) if miss * self.scale <= T2_REACH_OK_M else (1, miss, 0.0)
            if best is None or key < best[0]:
                best = (key, q, residual, miss, errors)
        _, q, residual, miss, errors = best
        ik.qpos[:] = task.d.qpos
        ik.qpos[qadr] = q
        self.mj.mj_kinematics(m, ik)
        grasp = ik.site_xpos[site].copy()
        self.ys_d.qpos[self.copy[0]] = ik.qpos[self.copy[1]]
        self.ys_d.qpos[self.hinges[side]] = q_grip
        self.mj.mj_kinematics(self.ys, self.ys_d)
        return {"q": r4(q), "grip_q": round(q_grip, 4), "gap_m": round(gap, 4), "reach_error_m": round(miss * self.scale, 4),
                "pose_error_m": round(residual * self.scale, 4), "approach_error_deg": round(errors[0], 1),
                "closing_error_deg": round(errors[1], 1), "grasp": r4(self.rs.to_augur(grasp, 0.0)),
                "bodies": self._poses(self.ys_d, self.bodies[side]), "kind": "estimated"}

    def write_glb(self, path: Path, budget: int = 30_000) -> None:
        """The YS gripper's links (YS_BODIES, both sides) as a glTF binary for the dashboard: one node per body, named like
        it, its meshes in the body's own frame (as robot_sim.web_glb's nodes), decimated to about `budget` triangles."""
        import open3d as o3d
        import trimesh

        mj, ys = self.mj, self.ys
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


def head_pose(up, body: dict) -> tuple[np.ndarray, np.ndarray]:
    """(torso -> cam axes, eye in the torso frame) for a cam-frame "up", as mentra_arm.solve places the head."""
    a = ma.torso_axes(np.asarray(up, float))
    return a, ma.scaled_rotation(a.T @ mr.CAM_TO_ROS.T, 1.0) @ body["eye_upright"]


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
            hand_scale: float = 1.0, hand_scale_source: str = "default 1.0 (canonical adult hand; no hand_landmarker.task)",
            capture_id: str | None = None, photo_root: str | None = None, level_head: bool = False,
            neck_max_deg: float = NECK_MAX_DEG, robot: bool = True) -> dict:
    manifest = json.loads((root / "manifest.json").read_text()) if (root / "manifest.json").is_file() else {}
    frames, records, size, sides, side_evidence = ma.load_run(root)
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
    if t2:
        try:  # the gripper's meshes for the dashboard; without them it still draws the T2's arms
            t2.write_glb(out / YS_GLB)
            glb = YS_GLB
        except Exception as error:
            glb_note = f"{type(error).__name__}: {error}"[:300]
    # Pictures to read gravity from: the video's picture of every hand sample when the run has video, plus the JPEGs
    # outside it; the JPEGs alone otherwise. video_at keeps where each sample's picture is, for the viewer.
    video, video_at, gravity = load_video(root), {}, []
    for fid, grey, pts, si in video_frames(video, {r["frameId"] for r in records}):
        video_at[fid] = (si, pts)
        if not level_head:
            gravity.append(photo_row(fid, grey, k, dist, "video"))
    if not level_head:
        in_video = lambda fid: any(seg["frame_id"] <= fid < seg["frame_id"] + seg["frames"] for seg in video)  # noqa: E731
        gravity += [photo_row(f["frameId"], cv2.imread(str(f["path"]), cv2.IMREAD_GRAYSCALE), k, dist, "jpeg")
                    for f in frames if not in_video(f["frameId"])]
        gravity = neighbour_check(sorted(gravity, key=lambda g: g["frame_id"]))
    kept = [g for g in gravity if g["accepted"]]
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
    t2_prev, t2_steps = {}, []  # per side (t, joint angles) of the last T2 arm; max joint step between samples <= 0.25 s apart
    for i, record in enumerate(records):
        up, head = head_for(record["frameId"])
        lean, trunk_up = trunk_pose(up, neck_max_deg)
        a, eye = head_pose(trunk_up, body)  # trunk -> cam axes; eye in the trunk frame (mentra_arm's torso frame, leaned)
        bend = np.array([[math.cos(lean), 0.0, math.sin(lean)], [0.0, 1.0, 0.0], [-math.sin(lean), 0.0, math.cos(lean)]])
        place = lambda p, bend=bend: hip + bend @ (np.asarray(p, float) + [0.0, 0.0, neck_len])  # trunk frame -> worker  # noqa: E731
        r_cam, eye = bend @ a.T, place(eye)  # cam -> worker
        head.update(p=r4(eye), q=r4(le.quat_xyzw(r_cam)))
        to_w = lambda p, r_cam=r_cam, eye=eye: r_cam @ p + eye  # noqa: E731
        torso = {"lean_deg": round(math.degrees(lean), 1), "neck_deg": round(head["pitch_deg"] - math.degrees(lean), 1), "kind": "assumed"}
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
            t2_lean, sample["t2_head"] = t2.posture(lean, head["pitch_deg"], head["roll_deg"])
        hands = record.get("hands") or []
        named = [sides.get((i, j)) for j in range(len(hands))]
        dup = Counter(x["side"] for x in named if x)
        for j, (hand, ns) in enumerate(zip(hands, named)):
            side = ns and ns["side"]
            if side is None or dup[side] > 1:
                rejections["no_joints" if side is None else "duplicate_side"] += 1
                continue
            mirror = side == "left"
            fit = ma.wrist_fit(hand, k, hand_scale, mirror)
            if not fit["valid"]:
                rejections[fit["reason"]] += 1
                continue
            elbow_px, _ = ma.arm_elbow(record, hand)
            sol = ma.solve(fit["t"], side, trunk_up, body, k, elbow_px)
            reach[sol["reach"]] += 1
            uv, conf = mr.joints(hand)
            p3, missing = fingers(uv, conf, k, fit["rot"], fit["t"], mirror, hand_scale)
            missing_fingers.update(missing.values())
            names = [n for n in le.HAND_JOINTS if n in p3]
            raw_uv, raw_conf = raw[i][j]
            proj = project(np.array([p3[n] for n in names]), k, dist)
            seen = [m for m, n in enumerate(names) if raw_conf[J[n]] >= mr.MIN_JOINT_CONF]
            for m in seen:
                reproj[names[m] in mr.PALM].append(float(np.linalg.norm(proj[m] - raw_uv[J[names[m]]])))
            palm_rms.append(fit["reproj_px"])
            conf2d += [float(c) for c in raw_conf if c > 0]
            placed_t[side].append(record["t"] - t0)
            claw = claw_of(p3, fit["rot"], r_cam, to_w)
            t2_arm = None
            if t2:  # the claw target, or without the thumb and index tips one posed from the palm, half open
                if claw:
                    grip, axes, _ = mr.gripper(p3, fit["rot"])
                    grip, axes, opening = to_w(grip), r_cam @ axes, claw["open_0_1"]
                else:
                    palm = r_cam @ fit["rot"]
                    y, z = -palm[:, 2], palm[:, 1]
                    grip, axes, opening = to_w(p3["middleMCP"]) + 0.03 * z, np.column_stack([np.cross(y, z), y, z]), 0.5
                # A target from a wrist beyond the wearer's own arm is marked: it may be a misplaced hand, not a far one.
                last = t2_prev.get(side)
                near = last is not None and record["t"] - last[0] <= T2_PREV_S
                t2_arm = t2.reach(side, t2_lean, grip, axes, opening, prev=last[1] if near else None)
                if last is not None and record["t"] - last[0] <= 0.25:
                    t2_steps.append(float(np.abs(np.subtract(t2_arm["q"], last[1])).max()))
                t2_prev[side] = (record["t"], t2_arm["q"])
                t2_arm = {**t2_arm, "target": "claw" if claw else "palm",
                          "kind": "estimated" if sol["reach_ok"] else "estimated_invalid_reach"}
            sample[side] = {
                "shoulder": r4(place(sol["torso"]["shoulder"])), "elbow": r4(place(sol["torso"]["elbow"])),
                "wrist": r4(to_w(fit["t"])), "wrist_q": r4(le.quat_xyzw(r_cam @ fit["rot"])),
                "joints": [r4(to_w(p3[n])) if n in p3 else None for n in le.HAND_JOINTS],
                "joints_2d": [None if np.isnan(raw_uv[m]).any() else [round(float(raw_uv[m, 0]), 1), round(float(raw_uv[m, 1]), 1),
                                                                    round(float(raw_conf[m]), 2)] for m in range(21)],
                "confidence": fit["confidence"], "palm_reproj_px": fit["reproj_px"], "track": ns["track"],
                "elbow_source": sol["elbow_source"], "reach_ok": sol["reach_ok"], "fingers_missing": missing or None, "claw": claw, "t2": t2_arm,
                "kind": {"joints_2d": "measured", "confidence": "measured", "wrist": "estimated", "wrist_q": "estimated",
                         "joints": "estimated", "elbow": "estimated" if sol["reach_ok"] else "estimated_invalid_reach",
                         "shoulder": "assumed"},
            }
        samples.append(sample)

    def longest(ts):
        if len(ts) < 2:
            return None
        g = np.diff(ts)
        m = int(np.argmax(g))
        return {"s": round(float(g[m]), 3), "from_t": round(ts[m], 3)}
    n = len(samples)
    placed = [s[side] for s in samples for side in ("left", "right") if s[side]]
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
                "pose_within_reach_share": share(lambda a: a["pose_error_m"] <= T2_REACH_OK_M),
                "axes_within_15_deg_share": share(axes_ok),
                "approach_error_deg_p50": round(float(np.median([a["approach_error_deg"] for a in arms])), 1),
                "closing_error_deg_p50": round(float(np.median([a["closing_error_deg"] for a in arms])), 1)}
    summary = {
        "samples": n, "records_with_hands": sum(bool(r.get("hands")) for r in records), "duration_s": round(samples[-1]["t"], 1) if samples else 0, "photos": len(frames),
        "left_placed": sum(s["left"] is not None for s in samples), "right_placed": sum(s["right"] is not None for s in samples),
        "left_share": round(sum(s["left"] is not None for s in samples) / n, 3) if n else None,
        "right_share": round(sum(s["right"] is not None for s in samples) / n, 3) if n else None,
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
        # Split by target (claw: from the thumb and index tips; palm: axes posed from the palm, half open) and by whether the
        # wearer's own arm reaches the wrist (else the target may be a misplaced hand). full_pose_share: grasp point within
        # reach_ok_m and both claw axes within 15 deg.
        "t2": ({**{group: t2_stats([d["t2"] for d in placed if keep(d)]) for group, keep in (
                    ("claw_targets", lambda d: d["t2"]["target"] == "claw"), ("wearer_reach_ok", lambda d: d["reach_ok"]),
                    ("all", lambda d: True), ("wearer_reach_invalid", lambda d: not d["reach_ok"]),
                    ("palm_targets", lambda d: d["t2"]["target"] == "palm"))},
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
                  "rule": "wrists are never clamped to the arm; an out-of-reach elbow sits on the straight line, kind "
                          "estimated_invalid_reach"},
    }
    twin = {
        "schema": SCHEMA, "synthetic": False,
        "frame": {"name": "worker", "axes": "REP-103: +X forward, +Y left, +Z up", "units": "metres; t in seconds from the first record",
                  "origin": "floor under the neck pivot (midway between the shoulder joints) of the upright torso",
                  "assumed": "posture (neck bend, then a lean at the hips: body.posture), torso yaw = head yaw, head level "
                             "where no photo gave gravity; no head translation (body-centred)",
                  "joint_order": le.HAND_JOINTS,
                  "quaternions": "[x, y, z, w]. head.q turns cam (OpenCV optical) axes into the worker frame; wrist_q turns "
                                 "the palm frame (mentra_retarget: y wrist -> middle knuckle, z out of the palm) into it"},
        "room": None,  # a later step (mentra_align.py) may give a worker -> room transform; nothing here assumes one
        "source": {"capture_id": capture_id, "run": manifest.get("session") or root.name, "device": device,
                   "app": manifest.get("source", "mentra-live"), "phone": manifest.get("phone"),
                   "photo_root": photo_root,  # samples[].photo.file and video[].file are relative to this (storage path for /files/)
                   "video": [{"file": seg["file"], "frame_id": seg["frame_id"], "frames": seg["frames"]} for seg in video] or None,
                   "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "tool": "local/worker_twin.py"},
        "lens": lens,
        "body": {"height_m": height, "kind": "assumed", "source": "Drillis & Contini 1966 proportions (Winter 2009, Fig. 4.1)",
                 "upper_arm_m": round(body["upper_arm_m"], 4), "forearm_m": round(body["forearm_m"], 4),
                 "shoulder_width_m": round(ma.SHOULDER_W * height, 4), "neck_height_m": round(float(lift[2]), 4),
                 "eye_level_head": r4(body["eye_upright"] + lift), "hip_height_m": round(float(hip[2]), 4),
                 "posture": {"kind": "assumed", "neck_max_deg": neck_max_deg, "trunk_max_deg": TRUNK_MAX_DEG,
                             "rule": "the neck takes the head's downward pitch up to neck_max_deg; the trunk leans forward "
                                     "about the hips by the rest; standing legs; trunk yaw = head yaw"}, "finger_bones_m": {k_: v for k_, (_, v) in FINGERS.items()}},
        "head": {"kind": "estimated where a kept photo is near, else assumed level (samples[].head.kind)",
                 "method": "vertical vanishing point: LSD segments, RANSAC over their planes through the camera, SVD refit",
                 "params": {"min_segment_px": VP_MIN_SEGMENT_PX, "inlier_band_deg": VP_BAND_DEG, "ransac_iterations": VP_ITERATIONS,
                            "min_inliers": VP_MIN_INLIERS, "plausible_pitch_down_deg": list(VP_PITCH_DEG), "max_abs_roll_deg": VP_ROLL_DEG,
                            "neighbour_agreement_deg": VP_NEIGHBOUR_DEG, "neighbour_window_frames": mr.HEAD_MAX_SPAN_FRAMES,
                            "interpolation": f"slerp between kept photos up to {mr.HEAD_MAX_SPAN_FRAMES} stream frames apart "
                                             f"(mentra_retarget.head_at), else the nearest within {mr.WORLD_MAX_FRAMES} frames, else level"},
                 "photos": [{**{key: g[key] for key in g if key != "down"}, "down": r4(g.get("down"))} for g in gravity]},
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
                   "assumed": "head level where no photo gave gravity, head yaw (= torso yaw), eye position, torso, shoulders "
                              "(canonical body), body proportions, lens when not solved for the device"},
        "robot": ({"model": "Booster T2 (booster_assets T2_31dof, as spatial/service/robot_sim.py 't2' builds it) at its standing "
                            "pose, with Booster's YS grippers (booster_assets T2_31dof_YSgripper: the same arm)",
                   "scale": round(t2.scale, 4), "offset_m": r4(t2.rs.to_augur(t2.offset, 0.0)), "pivot_m": r4(t2.rs.to_augur(t2.pivot, 0.0)),
                   "frame": "Augur (+X forward, +Y up, +Z right), robot metres before the scale. offset_m: the root's shift from the "
                            "/robots/t2.glb standing pose, putting the shoulder joints above the worker frame's origin; pivot_m: "
                            "the hip-pitch axis the trunk leans about",
                   "joints": t2.joint_names, "bodies": T2_BODIES,
                   "proportions": {"note": "the T2 scaled to the worker's shoulder height (worker: Drillis & Contini, assumed)",
                                   "shoulder_half_width_m": {"t2": round(t2.shoulder_half_width * t2.scale, 3), "worker": round(ma.SHOULDER_W * height / 2, 3)},
                                   "hip_height_m": {"t2": round(float(t2.pivot[2]) * t2.scale, 3), "worker": round(float(hip[2]), 3)}},
                   "gripper": {"model": "T2_31dof_YSgripper", "glb": glb, "glb_error": glb_note, "max_gap_m": round(t2.max_gap, 4),
                               "shut_rad": round(t2.shut, 4),
                               "opening": "pad gap (t2.gap_m) = the claw's open_0_1 x max_gap_m (palm targets: half open); all six "
                                          "linkage hinges of a side at grip_q, 0 open to shut_rad. claw.width_m stays Augur's 12 cm "
                                          "gripper (rules.claw)",
                               "grasp": "midway between the pads (the fingers' force-sensor meshes); +Z approach along the "
                                        "fingers, +Y closing"},
                   "posture": "the T2's neck takes the worker's neck bend within its range "
                              f"({math.degrees(t2.neck_range[0]):.0f} to {math.degrees(t2.neck_range[1]):.0f} deg), its trunk leans "
                              f"about its hip-pitch axis by the worker's lean plus the rest (0 to {TRUNK_MAX_DEG:.0f} deg), so its head "
                              "points down as far as the glasses did (samples[].t2_head: lean_deg, pitch_short_deg; its neck has no "
                              "roll: roll_short_deg). Where the worker's neck bends past the T2's, the T2 leans more than the "
                              "worker and its shoulders come a few cm further forward. Kinematic only: balance on the standing legs "
                              "and the arms' collisions with the body are not checked",
                   "poses": "samples[].<side>.t2.bodies and .grasp: [x, y, z, qx, qy, qz, qw] per body in the frame above; "
                            "samples[].t2_head.bodies: head_yaw_link and head_pitch_link the same way",
                   "ik": "position first, per sample from three starts: the standing pose, mid-range and the previous sample's "
                         f"answer (<= {T2_PREV_S} s before). From each, robot_task.Task.solve_arm (damped least squares on the grasp "
                         "point, approach and closing axes, within the joint limits; pose_error_m: the position miss of its "
                         "answer), then the least change that puts the grasp point on the target (reach_error_m: its miss, "
                         "worker metres), the claw's axes as close as that leaves them (approach_error_deg; closing_error_deg "
                         "either way round, 0-90). An answer that reaches wins, the least axis error plus "
                         f"{T2_STEP_DEG_PER_RAD:.0f} deg per rad of joint step from the previous answer first; else the least "
                         "miss. q is per sample, not an action trajectory: joints can still jump between samples "
                         "(summary.t2.joint_step_rad), mostly where a hand's target switches between claw and palm (different "
                         "axes); mask those pairs before using q as actions. kind estimated_invalid_reach: the "
                         "wearer's own arm does not reach that wrist, so the target itself may be off",
                   "reach_ok_m": T2_REACH_OK_M, "licence": "BSD-3-Clause models (BoosterRobotics/booster_assets)"}
                  if t2 else {"model": None, "reason": t2_note}),
        "licences": {"detector": f"{manifest.get('detector', 'YOLO11')} (Ultralytics, AGPL-3.0); detections not used in this file",
                     "hands_2d": "Apple Vision (on the phone)"},
        "limits": ("a picture for every hand sample, from the full video" if video_at else "about one photo per second") + "; hands at 5-8 Hz in 2D lifted to 3D by estimate; head pitch and roll from the "
                  "photos' vertical lines, no head position or turning",
        "summary": summary, "samples": samples,
    }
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
    p.add_argument("--no-robot", action="store_true", help="skip the Booster T2 arms (MuJoCo IK)")
    a = p.parse_args(argv)
    extra = {"hand_scale": a.hand_scale, "hand_scale_source": "--hand-scale"} if a.hand_scale else {}
    with tempfile.TemporaryDirectory(prefix="worker-twin-") as temp:
        twin = process(mr.find_root(a.run, Path(temp)), a.out, a.height, a.hfov, capture_id=a.capture_id, photo_root=a.photo_root,
                       level_head=a.level_head, neck_max_deg=a.neck_max, robot=not a.no_robot, **extra)
    print(json.dumps(twin["summary"]))


if __name__ == "__main__":
    main()
