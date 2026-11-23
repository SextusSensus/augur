"""Worker twin -> LeRobot v3.0 episode: a Mentra Live run's worker twin (local/worker_twin.py) and the run's own video
become one episode of humanoid robot training data, with the Booster T2 and its Wuji hands as the robot.

    python local/twin_dataset.py <worker_twin.json> <run dir> <out dataset dir> [--task "..."] [--fps 25] [--long-side 640]
                                 [--segments <augur.task-segments.v1 json>]

Prints a one-line JSON summary. Needs numpy, OpenCV, pyarrow, pandas and ffmpeg (lerobot_export.Encoder); MuJoCo and the
robot models only for the joint limits it records. Layout: lerobot_export.write_dataset (checked against lerobot 0.6.1,
codebase v3.0), plus meta/augur_provenance.json and GR00T's meta/modality.json. Self-check: local/test_twin_dataset.py.

Rows. LeRobot shows row k at k / fps and a policy steps row to row, so rows must be evenly spaced; the twin has one
sample per video picture (the glasses stream: ~29 a second, stalling ~5 s each time it reconnects). Unless its samples
already lie on t0 + k / fps (within GRID_TOL_S: then one row each), row k takes the sample nearest t0 + k / fps as it is
(never blended) with that sample's own picture (sample_t_s, sample_dt_s, stream_frame_id say which); samples between rows
are left out. A row with no sample within half a step (a stall) shows the latest picture before it and is NaN, masks 0.

Frames (the twin's "frame"): cam = the glasses camera, OpenCV optical (+X right, +Y down, +Z forward); worker = REP-103
(+X forward, +Y left, +Z up), origin on the floor under the neck pivot, body-centred (the head pitches and rolls, never
moves or turns). Metres, radians, seconds; quaternions [x, y, z, w]; rot6d = the first two rows of R, row-major, as GR00T's
gr00t/data/state_action/pose.py _matrix_to_rot6d.
- observation.images.ego: the run video's pictures, long side --long-side, H.264.
- observation.state (76, LAYOUT): the T2 posed by the twin's IK on the worker's hands (never run on a robot): arm joints
  left 7, right 7 (robot.joints), Wuji finger joints left 20, right 20 (robot.hand.joints; a finger the twin did not
  place is NaN), then each wrist in cam, 9: x y z + rot6d of R = cam <- palm frame (y wrist -> middle knuckle, z out of
  the palm), then the trunk (torso_yaw, torso_lean, rad) and the neck (aa_head_yaw_joint, head_pitch_joint) the arms were
  solved with (t2_head; how to pose the T2 from them: provenance robot_data). The wrist is the worker's: the pose the
  T2's palm was put on.
- action (76): row k + 1's observation.state, absolute; the last row holds its own. relative_wrist() gives GR00T N1.7's
  relative wrist action over a chunk.
- robot_axis_error_deg (4): the T2 palm's approach / closing axis error per side (mask.robot_pose_ok gates on it).
- next_source_dt_s: source time to the next row (rows are 1/fps apart, their samples 34 or 68 ms at 25 fps).
- observation.state.hand_left_cam / hand_right_cam (63): the worker's 21 joints in cam (frame.joint_order, x y z each).
- observation.state.camera_rotation (4) / camera_position (3): the camera in the worker frame (head.q, head.p).
- ys_gripper.state / ys_gripper.action (16), when the twin has t2_gripper: the same arm with Booster's YS gripper, arm
  joints left 7, right 7, then the left and right hinge angle (0 open). Not "observation." / "action." keys, so LeRobot
  policies keep the Wuji hand as the robot.
- mask.*: MASKS. NaN = not there at that row and the masks say why; meta/stats.json leaves NaN out (lerobot_export.stats).
- With --cleaned: cleaned.state / cleaned.action (76) and cleaned.action_valid, cleaned.flags (2): the same rows with the
  arm and finger joints replaced by local/twin_clean.py's transform (augur.twin-clean.v2: confidence-weighted RTS arm,
  human-hand finger prior; rows with no answer stay NaN), wrists, trunk and neck as observation.state. observation.state
  and action stay the raw answers; not "observation." / "action." keys, so a policy reads the cleaned ones only when told
  to. cleaned.flags: per side twin_clean.FLAGS bits; meta/augur_provenance.json cleaned_reference: knobs and counts.
- With --segments: annotation.human.action.task_description (the row's sub-task as an index into meta/tasks.parquet,
  "none" between sub-tasks; GR00T's annotation column) and segment_index (-1 between).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import shutil
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lerobot_export as le  # noqa: E402
import worker_twin as wt  # noqa: E402

KEY = "observation.images.ego"
SIDES = ("left", "right")
GRID_TOL_S = 0.001  # the twin keeps t to the millisecond
PICTURE_TOL_S = 0.002  # photo.t_s (4 decimals) against the decoder's own time of that picture
# observation.state / action columns [start, end), named as GR00T modality keys.
LAYOUT = {"left_arm": (0, 7), "right_arm": (7, 14), "left_hand_joints": (14, 34), "right_hand_joints": (34, 54),
          "left_wrist_eef": (54, 63), "right_wrist_eef": (63, 72), "torso": (72, 74), "head": (74, 76)}
WIDTH = 76
EEF = ["x", "y", "z", "r00", "r01", "r02", "r10", "r11", "r12"]
# The T2's trunk (the root, about robot.pivot_m) and neck, as worker_twin.T2Arms.posture / _lean pose them for every arm answer.
BODY = ["torso_yaw", "torso_lean", "aa_head_yaw_joint", "head_pitch_joint"]
POSE_OK_DEG = 15.0  # both palm axes within this (worker_twin's own full_pose_share uses 15)
NONE = "none"  # the sub-task text between segments
LANGUAGE = "annotation.human.action.task_description"
MASKS = {
    "mask.fresh": "a twin sample within half a step of the row's time; 0 inside a stream stall (values NaN, picture held)",
    "mask.head_estimated": "camera_rotation's pitch and roll read off that picture's vertical lines (head.kind estimated); "
                           "0 = assumed level",
    "mask.valid": "[left, right] the hand is in the twin at this row (fresh and placed)",
    "mask.observed": "[left, right] valid and its 2D joints measured on this picture (kind.joints_2d measured)",
    "mask.interpolated": "[left, right] valid but interpolated across a short gap (source interpolated: no 2D joints)",
    "mask.predicted": "[left, right] valid but predicted through a longer gap (source predicted: no 2D joints)",
    "mask.robot_reach_ok": "[left, right] the T2's palm reached its target: t2.reach_error_m <= robot.reach_ok_m",
    "mask.robot_pose_ok": f"[left, right] robot_reach_ok and both palm axes within {POSE_OK_DEG:.0f} deg of the worker's "
                          "(t2.approach_error_deg, t2.closing_error_deg: column robot_axis_error_deg)",
    "mask.wearer_reach_ok": "[left, right] the wearer's own canonical arm reaches that wrist (<side>.reach_ok); "
                            "0: the hand may be misplaced (kind estimated_invalid_reach)",
    "mask.action_valid": f"[left, right] the action is a real next step: that side's arm, finger and wrist values finite "
                         f"on rows k and k + 1 and no arm joint stepping more than {wt.ARM_BRANCH_RAD} rad between them "
                         "(an IK branch change, worker_twin.ARM_BRANCH_RAD); 0 on the last row",
    "mask.ys_reach_ok": "[left, right] the YS gripper's grasp point reached its target: t2_gripper.reach_error_m <= robot.reach_ok_m",
    "mask.ys_action_valid": "[left, right] mask.action_valid for ys_gripper.state / ys_gripper.action",
    "next_source_dt_s": "not a mask: source time from this row's sample to the next row's (sample_t_s[k+1] - sample_t_s[k]; "
                        "NaN on the last row). Nearest-sample rows are 1/fps apart in timestamp but 34 or 68 ms apart in "
                        "source time at 25 fps from the ~29 Hz stream: divide a step by this, not by 1/fps, for velocities",
}


def qmat(q) -> np.ndarray:
    """Rotation matrix of a quaternion [x, y, z, w]."""
    x, y, z, w = np.asarray(q, float) / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def rot6d(r) -> np.ndarray:
    """GR00T's 6D rotation (pose.py _matrix_to_rot6d): the first two rows of R, row-major."""
    return np.asarray(r, float)[:2].reshape(6)


def rot6d_matrix(v) -> np.ndarray:
    """R from a 6D rotation as GR00T's _rot6d_to_matrix: the two rows Gram-Schmidt'ed, the third their cross product."""
    a, b = np.asarray(v, float).reshape(2, 3)
    a = a / np.linalg.norm(a)
    b = b - (a @ b) * a
    b = b / np.linalg.norm(b)
    return np.vstack([a, b, np.cross(a, b)])


def pose(p, r) -> np.ndarray:
    m = np.eye(4)
    m[:3, :3], m[:3, 3] = r, p
    return m


def relative_wrist(chunk, cams=None) -> np.ndarray:
    """GR00T N1.7's relative wrist action over one chunk: inv(T_0) @ T_t (gr00t/data/state_action/pose.py
    relative_transformation; its T_0 is the state at the chunk start, state_action_processor's state[key][-1]).
    chunk: rows of x y z + rot6d (a LAYOUT wrist slice): observation.state at row k, then action rows k, k + 1, ...
    (= observation.state rows k + 1, ...). Each row is in its own picture's camera and the head turns between rows, so
    with cams (per row camera_position + camera_rotation, 7, the same rows) every pose is first taken into the worker
    frame; without cams the head counts as still, as GR00T's loader takes the stored poses. Rows of x y z + rot6d out;
    row 0 is the identity."""
    chunk = np.asarray(chunk, float)
    poses = [pose(row[:3], rot6d_matrix(row[3:])) for row in chunk]
    if cams is not None:
        poses = [pose(c[:3], qmat(c[3:])) @ m for c, m in zip(np.asarray(cams, float), poses)]
    inv = np.linalg.inv(poses[0])
    return np.array([np.r_[(inv @ m)[:3, 3], rot6d((inv @ m)[:3, :3])] for m in poses])


def joint_limits(names: list[str], model: str) -> dict:
    """{"model", "rad": {joint: [lower, upper]}} from the robot model the twin's IK used, or {"error": why}."""
    try:
        import mujoco
        if str(wt.SERVICE) not in sys.path:
            sys.path.insert(0, str(wt.SERVICE))
        import robot_sim as rs
        m = mujoco.MjModel.from_xml_path(str(rs.ROBOTS_DIR / model))
    except Exception as error:  # no MuJoCo or robot models here: the dataset is still written, without limits
        return {"model": model, "error": f"{type(error).__name__}: {error}"[:300]}
    ids = {n: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, n) for n in names}
    return {"model": model, "rad": {n: [round(float(x), 4) for x in m.jnt_range[j]] if j >= 0 and m.jnt_limited[j] else None
                                    for n, j in ids.items()}}


def next_valid(values: np.ndarray, cols: list, arms: list) -> np.ndarray:
    """[left, right]: rows k and k + 1 both finite on that side's columns, no arm joint stepping over ARM_BRANCH_RAD."""
    out = np.zeros((len(values), 2))
    for s in range(2):
        here = np.isfinite(values[:, cols[s]]).all(1)
        with np.errstate(invalid="ignore"):
            out[:-1, s] = here[:-1] & here[1:] & (np.abs(np.diff(values[:, arms[s]], axis=0)).max(1) <= wt.ARM_BRANCH_RAD)
    return out


def runs(flags) -> list[list[int]]:
    """[first, last] row of each run of true flags."""
    edges = np.flatnonzero(np.diff(np.r_[0, np.asarray(flags, int), 0]))
    return [[int(a), int(b) - 1] for a, b in zip(edges[::2], edges[1::2])]


def capture_task(run: Path, capture_id: str | None) -> str | None:
    """The capture's label (capture.json "label".task, set by POST /captures/<id>/label) above the run folder."""
    for folder in run.resolve().parents:
        if (folder / "capture.json").is_file():
            record = json.loads((folder / "capture.json").read_text())
            return ((record.get("label") or {}).get("task") or "").strip() or None if record.get("capture_id") == capture_id else None
    return None


def load_segments(path: Path, twin: dict) -> dict:
    """An augur.task-segments.v1 file (times in seconds of the run's video, as samples[].photo.t_s), checked against the twin."""
    doc = json.loads(path.read_text())
    src = twin.get("source") or {}
    if doc.get("schema") != "augur.task-segments.v1":
        raise SystemExit(f"{path}: schema {doc.get('schema')!r}, not augur.task-segments.v1")
    for key in ("capture_id", "run"):
        if doc.get(key) and src.get(key) and doc[key] != src[key]:
            raise SystemExit(f"{path}: {key} {doc[key]} is not the twin's {src[key]}")
    number = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)  # noqa: E731
    if not all(isinstance(s.get("action"), str) and s["action"].strip() and number(s.get("start_s")) and number(s.get("end_s"))
               and 0 <= s["start_s"] <= s["end_s"] for s in doc.get("segments") or []):
        raise SystemExit(f"{path}: every segment needs an action and 0 <= start_s <= end_s")
    if len(src.get("video") or []) > 1:
        raise SystemExit(f"{path}: segment times are seconds of one video file; this twin's run has {len(src['video'])}")
    return doc


def export(twin_path: Path, run: Path, out: Path, task: str | None = None, fps: int = 25, long_side: int = 640,
           segments: Path | None = None, cleaned: bool = False) -> dict:
    twin = json.loads(twin_path.read_text())
    robot, src = twin.get("robot") or {}, twin.get("source") or {}
    if not robot.get("model"):
        raise SystemExit(f"{twin_path}: the twin has no robot answers ({robot.get('reason')}): make it with MuJoCo and the robot models")
    videos = src.get("video") or []
    if not videos:
        raise SystemExit(f"{twin_path}: the twin was not made from the run's video (source.video is empty)")
    for seg in videos:
        file = run / seg["file"]
        if not (file.is_file() and file.resolve().is_relative_to(run.resolve())):
            raise SystemExit(f"{run}: no {seg['file']} inside the run folder")
    manifest = run / "manifest.json"
    session = json.loads(manifest.read_text()).get("session") if manifest.is_file() else None
    if session and src.get("run") and session != src["run"]:
        raise SystemExit(f"{run} holds run {session}; the twin was made from {src['run']}")
    if fps < 1 or long_side < 2:
        raise SystemExit("--fps and --long-side must be positive")
    task_source = "--task" if task else None
    if not task:
        task = capture_task(run, src.get("capture_id"))
        task_source = "capture.json label" if task else "default (no --task, no capture label)"
    task = task or "unlabeled"
    doc = load_segments(segments, twin) if segments else None

    everything = sorted(twin["samples"], key=lambda s: s["t"])
    samples = [s for s in everything if (s.get("photo") or {}).get("video") is not None]  # a picture in the video
    if len(samples) < 2:
        raise SystemExit(f"{twin_path}: fewer than 2 samples with a picture in the run's video")
    if any(x[side] and "wrist_cam" not in x[side] for x in samples for side in SIDES):
        raise SystemExit(f"{twin_path}: made before worker_twin.py wrote wrist_cam / joints_cam: make the twin again")
    t = np.array([s["t"] for s in samples], float)
    n = int(math.floor((t[-1] - t[0]) * fps + 1e-9)) + 1
    grid = t[0] + np.arange(n) / fps
    resampled = not (len(t) == n and np.abs(t - grid).max() <= GRID_TOL_S)
    if resampled:
        before = np.clip(np.searchsorted(t, grid + 1e-9, "right") - 1, 0, len(t) - 1)  # latest sample at or before the row
        after = np.minimum(before + 1, len(t) - 1)
        pick = np.where(np.abs(t[after] - grid) < np.abs(t[before] - grid), after, before)
    else:
        before = pick = np.arange(n)
    fresh = np.abs(t[pick] - grid) <= 0.5 / fps + 1e-9
    shown = np.where(fresh, pick, before)  # the picture each row shows

    # ---- per row values ----------------------------------------------------------------------------------------------
    state = np.full((n, WIDTH), np.nan)
    hands = {side: np.full((n, 63), np.nan) for side in SIDES}
    cam_q, cam_p, head_estimated = np.full((n, 4), np.nan), np.full((n, 3), np.nan), np.zeros(n)
    axis_error = np.full((n, 4), np.nan)  # left approach, left closing, right approach, right closing (deg)
    masks = {key: np.zeros((n, 2)) for key in ("valid", "observed", "interpolated", "predicted", "robot_reach_ok", "robot_pose_ok",
                                               "wearer_reach_ok")}
    no_yaw = 0  # samples whose t2_head predates the torso yaw (taken as 0, as worker_twin then solved them)
    gripper = any(x[side] and x[side].get("t2_gripper") for x in samples for side in SIDES)
    ys, ys_ok = np.full((n, 16), np.nan), np.zeros((n, 2))
    reach_ok_m = robot["reach_ok_m"]
    conf, offpic = np.zeros((n, 2)), np.zeros((n, 2), bool)  # --cleaned: the transform's anchor weights, off-picture wrists
    if cleaned:
        if "WujiHand" not in str(robot.get("model")):
            raise SystemExit(f"{twin_path}: --cleaned needs the T2 with Wuji hands (the twin's robot is {robot.get('model')})")
        import twin_clean
    for k, j in enumerate(pick):
        if not fresh[k]:
            continue
        x = samples[j]
        r_cam = qmat(x["head"]["q"])
        cam_q[k], cam_p[k], head_estimated[k] = x["head"]["q"], x["head"]["p"], x["head"].get("kind") == "estimated"
        body = x.get("t2_head")
        if body:
            no_yaw += "yaw_deg" not in body
            state[k, 72:76] = [math.radians(body.get("yaw_deg", 0.0)), math.radians(body["lean_deg"]), *body["q"]]
        for s, side in enumerate(SIDES):
            h = x[side]
            if not h:
                continue
            masks["valid"][k, s] = 1
            masks["observed"][k, s] = (h.get("kind") or {}).get("joints_2d") == "measured"
            masks["interpolated"][k, s] = h.get("source") == "interpolated"
            masks["predicted"][k, s] = h.get("source") == "predicted"
            masks["wearer_reach_ok"][k, s] = bool(h.get("reach_ok"))
            hands[side][k] = [v for p in h["joints_cam"] for v in (p or (np.nan,) * 3)]
            state[k, 54 + 9 * s:63 + 9 * s] = [*h["wrist_cam"], *rot6d(r_cam.T @ qmat(h["wrist_q"]))]  # palm frame in cam
            a = h.get("t2")
            if a:
                fingers = np.array(a["hand_q"], float)
                for f, miss in a["finger_tip_miss_m"].items():
                    if miss is None:  # the worker's finger was not all placed: hand_q holds the previous answer or the open hand
                        fingers[4 * (int(f) - 1):4 * int(f)] = np.nan
                state[k, 7 * s:7 * s + 7], state[k, 14 + 20 * s:34 + 20 * s] = a["q"], fingers
                if cleaned:
                    offpic[k, s] = twin_clean.offpicture(h, (twin.get("lens") or {}).get("image_size"))
                    conf[k, s] = twin_clean.anchor_weight(a, offpic[k, s])
                masks["robot_reach_ok"][k, s] = a["reach_error_m"] <= reach_ok_m
                axis_error[k, 2 * s:2 * s + 2] = a.get("approach_error_deg", np.nan), a.get("closing_error_deg", np.nan)  # older twins: unknown
                masks["robot_pose_ok"][k, s] = masks["robot_reach_ok"][k, s] and max(axis_error[k, 2 * s:2 * s + 2]) <= POSE_OK_DEG
            g = h.get("t2_gripper")
            if g:
                ys[k, 7 * s:7 * s + 7], ys[k, 14 + s] = g["q"], g["grip_q"]
                ys_ok[k, s] = g["reach_error_m"] <= reach_ok_m
    side_cols = [[*range(7 * s, 7 * s + 7), *range(14 + 20 * s, 34 + 20 * s), *range(54 + 9 * s, 63 + 9 * s), *range(72, 76)]
                 for s in (0, 1)]  # the arm's answer only holds with the trunk and neck it was solved with
    arm_cols = [list(range(7 * s, 7 * s + 7)) for s in (0, 1)]
    masks["action_valid"] = next_valid(state, side_cols, arm_cols)
    hold = lambda v: np.vstack([v[1:], v[-1:]])  # noqa: E731  row k + 1; the last row holds its own

    # ---- video ------------------------------------------------------------------------------------------------------
    cap = cv2.VideoCapture(str(run / videos[0]["file"]))
    source_size = (int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)))
    cap.release()
    if not source_size[0]:
        raise SystemExit(f"{run / videos[0]['file']}: OpenCV cannot read it")
    scale = long_side / max(source_size)
    size = (le.even(source_size[0] * scale), le.even(source_size[1] * scale))
    out.mkdir(parents=True, exist_ok=True)
    for stale in ("data", "videos", "meta"):
        shutil.rmtree(out / stale, ignore_errors=True)
    wanted = [(samples[j]["photo"]["video"], samples[j]["frame_id"] - videos[samples[j]["photo"]["video"]]["frame_id"],
               samples[j]["photo"]["t_s"]) for j in shown]
    enc, k, worst = le.Encoder(out / "videos" / KEY / f"{le.FILE}.mp4", size, fps), 0, 0.0
    for si, seg in enumerate(videos):  # one pass per file: rows only move forward through the pictures
        cap, pos, picture = cv2.VideoCapture(str(run / seg["file"])), -1, None
        while k < n and wanted[k][0] == si:
            _, want, t_s = wanted[k]
            while pos < want:
                if not cap.grab():
                    raise SystemExit(f"{seg['file']}: ends after picture {pos}; the twin's frame_id {seg['frame_id'] + want} is picture {want}")
                pos += 1
                if pos == want:
                    ok, bgr = cap.retrieve()
                    if not ok:
                        raise SystemExit(f"{seg['file']}: picture {want} does not decode")
                    worst = max(worst, abs(cap.get(cv2.CAP_PROP_POS_MSEC) / 1000 - t_s))
                    if worst > PICTURE_TOL_S:
                        raise SystemExit(f"{seg['file']}: picture {want} is at {cap.get(cv2.CAP_PROP_POS_MSEC) / 1000:.4f} s, "
                                         f"the twin says {t_s} s: this is not the video the twin was made from")
                    picture = cv2.resize(bgr, size, interpolation=cv2.INTER_AREA)[:, :, ::-1]
            if pos != want:
                raise SystemExit(f"{seg['file']}: rows went back to picture {want} after {pos}")
            enc.write(picture)
            k += 1
        cap.release()
    if k != n:
        raise SystemExit(f"rows {k}..{n - 1} want pictures out of the video files' order")
    image_stats = {KEY: enc.close()}

    # ---- columns, features ------------------------------------------------------------------------------------------
    names = [*robot["joints"]["left"], *robot["joints"]["right"], *robot["hand"]["joints"]["left"], *robot["hand"]["joints"]["right"],
             *(f"{side}_wrist.{c}" for side in SIDES for c in EEF), *BODY]
    if len(names) != WIDTH:
        raise SystemExit(f"{twin_path}: robot.joints / robot.hand.joints are not 7 + 20 a side")
    joint_xyz = [f"{j}.{a}" for j in twin["frame"]["joint_order"] for a in "xyz"]
    pair = ["left", "right"]
    columns = {"observation.state": state, "action": hold(state),
               "observation.state.hand_left_cam": hands["left"], "observation.state.hand_right_cam": hands["right"],
               "observation.state.camera_rotation": cam_q, "observation.state.camera_position": cam_p,
               **{f"mask.{key}": value for key, value in masks.items()},
               "mask.fresh": fresh.astype(float), "mask.head_estimated": head_estimated,
               "robot_axis_error_deg": axis_error,
               "sample_t_s": t[shown], "sample_dt_s": t[shown] - grid, "next_source_dt_s": np.r_[np.diff(t[shown]), np.nan],
               "stream_frame_id": [samples[j]["frame_id"] for j in shown]}
    features = {KEY: le.video_feature(size, fps), "observation.state": le.feature("float32", names),
                "action": le.feature("float32", names), "observation.state.hand_left_cam": le.feature("float32", joint_xyz),
                "observation.state.hand_right_cam": le.feature("float32", joint_xyz),
                "observation.state.camera_rotation": le.feature("float32", ["qx", "qy", "qz", "qw"]),
                "observation.state.camera_position": le.feature("float32", ["x", "y", "z"]),
                **{f"mask.{key}": le.feature("float32", pair) for key in masks},
                "mask.fresh": le.feature("float32", ["fresh"]), "mask.head_estimated": le.feature("float32", ["estimated"]),
                "robot_axis_error_deg": le.feature("float32", ["left_approach", "left_closing", "right_approach", "right_closing"]),
                "sample_t_s": le.feature("float32", ["s"]), "sample_dt_s": le.feature("float32", ["s"]),
                "next_source_dt_s": le.feature("float32", ["s"]),
                "stream_frame_id": le.feature("int64", ["frame_id"])}
    ys_names = [*robot["joints"]["left"], *robot["joints"]["right"], "left_gripper_joint", "right_gripper_joint"]
    cleaned_note = None
    if cleaned:  # the same rows, arm and finger joints through twin_clean; the raw stay in observation.state / action
        arm = np.stack([state[:, 0:7], state[:, 7:14]], axis=1)
        fing = np.stack([state[:, 14:34], state[:, 34:54]], axis=1)
        ca, cf, cflags, cstats = twin_clean.clean(grid, arm, fing, conf, offpic, twin_clean.geometry())
        cstate = state.copy()
        cstate[:, 0:7], cstate[:, 7:14], cstate[:, 14:34], cstate[:, 34:54] = ca[:, 0], ca[:, 1], cf[:, 0], cf[:, 1]
        columns.update({"cleaned.state": cstate, "cleaned.action": hold(cstate), "cleaned.flags": cflags.astype(float),
                        "cleaned.action_valid": next_valid(cstate, side_cols, arm_cols)})
        features.update({"cleaned.state": le.feature("float32", names), "cleaned.action": le.feature("float32", names),
                         "cleaned.flags": le.feature("float32", pair), "cleaned.action_valid": le.feature("float32", pair)})
        cleaned_note = {**twin_clean.provenance(cstats), "columns": {
            "cleaned.state / cleaned.action": "observation.state / action with columns 0-53 (arm and finger joints) from the "
                                              "transform; NaN where the raw is NaN",
            "cleaned.flags": f"per side, bits {twin_clean.FLAGS}", "cleaned.action_valid": "mask.action_valid's rule on cleaned.state"}}
    if gripper:
        ys_cols = [[*range(7 * s, 7 * s + 7), 14 + s] for s in (0, 1)]
        columns.update({"ys_gripper.state": ys, "ys_gripper.action": hold(ys), "mask.ys_reach_ok": ys_ok,
                        "mask.ys_action_valid": next_valid(ys, ys_cols, arm_cols)})
        features.update({"ys_gripper.state": le.feature("float32", ys_names), "ys_gripper.action": le.feature("float32", ys_names),
                         "mask.ys_reach_ok": le.feature("float32", pair), "mask.ys_action_valid": le.feature("float32", pair)})
    tasks, labels = [task], None
    if doc:
        segs = doc.get("segments") or []
        video_t = grid + (np.array([samples[j]["photo"]["t_s"] for j in shown]) - t[shown])  # each row's time on the video clock
        segment_index = np.full(n, -1)
        for i, seg in reversed(list(enumerate(segs))):  # the first segment in the file wins where two overlap
            segment_index[(video_t >= seg["start_s"]) & (video_t <= seg["end_s"])] = i
        tasks = list(dict.fromkeys([task, *(seg["action"].strip() for seg in segs), NONE]))
        labels = [tasks.index(segs[i]["action"].strip()) if i >= 0 else tasks.index(NONE) for i in segment_index]
        columns.update({LANGUAGE: labels, "segment_index": segment_index})
        features.update({LANGUAGE: le.feature("int64", ["task_index"]), "segment_index": le.feature("int64", ["segment"])})

    meta = le.write_dataset(out, fps, task, features, columns, image_stats, [KEY], n, robot_type="booster_t2_wuji")
    if len(tasks) > 1:  # the sub-task texts the annotation column points at, after the episode's own task (index 0)
        import pandas as pd
        pd.DataFrame({"task_index": range(len(tasks))}, index=pd.Index(tasks, name="task")).to_parquet(meta / "tasks.parquet")
        info = json.loads((meta / "info.json").read_text())
        info["total_tasks"] = len(tasks)
        (meta / "info.json").write_text(json.dumps(info, indent=4))
    ranges = {key: {"start": a, "end": b} for key, (a, b) in LAYOUT.items()}
    modality = {"state": ranges, "action": ranges, "video": {"ego_view": {"original_key": KEY}},
                **({"annotation": {"human.action.task_description": {}}} if doc else {})}
    (meta / "modality.json").write_text(json.dumps(modality, indent=2))

    # ---- summary, provenance ----------------------------------------------------------------------------------------
    share = lambda v: [round(float(c), 3) for c in np.asarray(v, float).reshape(n, -1).mean(0)]  # noqa: E731
    summary = {"frames": n, "fps": fps, "duration_s": round(n / fps, 3), "resampled": bool(resampled), "samples": len(samples),
               "samples_used": int(len(np.unique(pick[fresh]))), "task": task,
               "mask_share": {key[5:]: share(columns[key]) if features[key]["shape"] == [2] else share(columns[key])[0]
                              for key in features if key.startswith("mask.")},
               **({"segments": len(doc.get("segments") or []),
                   "labelled_share": round(float(np.mean(np.asarray(columns["segment_index"]) >= 0)), 3)} if doc else {}),
               "out": str(out)}
    job = twin_path.parent / "request.json"
    head = {key: value for key, value in (twin.get("head") or {}).items() if key != "photos"}  # photos: per picture, in the twin
    stale = fresh == 0
    # The head estimate's own steadiness: how far the camera turns between rows, and each wrist's step in the camera and
    # in the worker frame (the T2's IK target), which adds the camera's turning (real or noise) to the hand's own motion.
    pct = lambda v: [round(float(x), 4) for x in np.percentile(v, [50, 90, 99])] if len(v) else None  # noqa: E731
    both = fresh[:-1] & fresh[1:]
    rots = np.array([qmat(q) if f else np.full((3, 3), np.nan) for q, f in zip(cam_q, fresh)])
    steps = {}
    for s, side in enumerate(SIDES):
        cam = state[:, 54 + 9 * s:57 + 9 * s]
        ok = np.isfinite(cam).all(1)
        ok = ok[:-1] & ok[1:]
        step = lambda p, ok=ok: pct(np.linalg.norm(np.diff(p, axis=0), axis=1)[ok])  # noqa: E731
        steps[side] = {"cam": step(cam), "worker": step(np.einsum("kij,kj->ki", rots, cam) + cam_p)}
    steadiness = {"camera_turn_deg_per_row_p50_p90_p99": pct(np.degrees(2 * np.arccos(np.clip(np.abs((cam_q[:-1] * cam_q[1:]).sum(1)), 0, 1)))[both]),
                  "wrist_step_m_per_row_p50_p90_p99": steps,
                  "note": "a head turns a few degrees at most in one row; more is noise in the twin's per-picture gravity, and "
                          "the worker-frame hand (the T2's IK target, so its joints) carries it: compare the two wrist steps"}
    provenance = {
        "synthetic": twin.get("synthetic", False),
        "what": "One Mentra Live run as a humanoid training episode: the glasses' video, a Booster T2 with Wuji hands posed "
                "on the worker's hands (joint state and next-step joint targets), GR00T N1.7-style wrist poses in the camera, "
                "and the worker's own 3D hand joints in the camera.",
        "robot_data": "RETARGETED, not recorded: the twin's kinematic IK put a Booster T2 (Wuji hands), scaled to the worker "
                      f"by robot.scale ({robot.get('scale')}), on the worker's estimated hands. Never run on a robot or in a "
                      "physics simulator: balance, collisions and contacts are unchecked. Joint angles are the scaled T2's; "
                      "on a real T2 the same angles put the hands proportionally closer to the shoulders. The arm angles hold "
                      "only with the trunk and neck they were solved with (state 'torso' and 'head'): pose the T2 standing "
                      "(robot_sim 't2' default joints, root shifted by robot.offset_m), turn its root (the trunk) by "
                      "R = Rz(torso_yaw) @ Ry(torso_lean) in the robot's MuJoCo frame (x forward, z up; +lean tips the "
                      "trunk forward) about the hip-pitch axis (robot.pivot_m, given in the Augur frame), set the "
                      "waist to waist_yaw = -torso_yaw and waist_pitch = -torso_lean (clipped to its range) so the legs stay "
                      "planted, the neck to aa_head_yaw_joint / head_pitch_joint, then the arm and finger joints "
                      "(worker_twin.T2Arms._lean / posture). On an upright T2 the same arm angles miss by tens of cm.",
        "ik_note": f"worker_twin keeps the nudged previous IK answer when both palm axes are within {wt.T2_KEEP_DEG:.0f} deg "
                   "(T2_KEEP_DEG; was 25): measured on 40 s of run 20261113-230535, arm steps over 1 rad fell from 8.7 % to "
                   "2.0 % and answers with both axes within 15 deg from 44 % to 32 %, so mask.robot_pose_ok matters more. "
                   + ("This twin's t2_head has no yaw_deg (made before the torso yaw): torso_yaw is 0 on those rows, as its "
                      f"IK assumed ({no_yaw} samples). Its arms were solved with T2_KEEP_DEG as of its creation date."
                      if no_yaw else ""),
        "capture_id": src.get("capture_id"), "twin_job_id": json.loads(job.read_text()).get("job_id") if job.is_file() else twin_path.parent.name,
        "twin_file": str(twin_path), "twin_sha256": hashlib.sha256(twin_path.read_bytes()).hexdigest(), "run": src.get("run"),
        "run_dir": str(run), "device": src.get("device"), "source_app": src.get("app"), "phone": src.get("phone"),
        "task": task, "task_source": task_source,
        "frames": {"worker": twin.get("frame"),
                   "cam": "the glasses camera, OpenCV optical: +X right, +Y down, +Z forward, origin at the camera; "
                          "camera_rotation / camera_position place it in the worker frame (p_worker = R p_cam + position)",
                   "up": [0, 0, 1], "up_frame": "worker",
                   "up_source": "gravity per picture from its vertical vanishing point (head pitch and roll, where "
                                "mask.head_estimated); the trunk is assumed upright (twin body.posture)",
                   "units": "metres, radians, seconds; quaternions [x, y, z, w]",
                   "rot6d": "the first two rows of R, row-major (GR00T pose.py _matrix_to_rot6d); back with Gram-Schmidt "
                            "(_rot6d_to_matrix, twin_dataset.rot6d_matrix)",
                   "wrist_rotation": "R = cam <- palm frame (twin wrist_q: y wrist -> middle knuckle, z out of the palm), "
                                     "i.e. R(head.q)^T R(wrist_q)"},
        "features": {
            KEY: "measured: the glasses' pictures as streamed, resized (INTER_AREA) and re-encoded (libx264 crf "
                 f"{le.CRF}, GOP {le.GOP}); size {list(size)} from {list(source_size)}",
            "observation.state": {"layout": {key: list(r) for key, r in LAYOUT.items()}, "names": "info.json features",
                                  "joints": "estimated (retargeted, see robot_data): rad, robot.joints / robot.hand.joints order",
                                  "wrists": "estimated: the twin's wrist_cam and palm rotation (one camera, assumed palm size)"},
            "action": "observation.state of row k + 1 (absolute joint targets and wrist poses, each wrist in its own row's "
                      "camera); the last row holds its own state. Relative wrist actions: twin_dataset.relative_wrist",
            "observation.state.hand_left_cam / hand_right_cam": "estimated: the twin's joints_cam (21 x 3 flattened, joint "
                                                                "then x y z; the hand model's shape at an assumed or measured hand size)",
            "observation.state.camera_rotation": "head.q: pitch and roll estimated where mask.head_estimated, else assumed "
                                                 "level; yaw assumed (= torso yaw: the worker frame turns with the head)",
            "observation.state.camera_position": "head.p: assumed (the canonical body's eye on the assumed posture)",
            "ys_gripper.state / ys_gripper.action": ("present: the YS gripper arm (t2_gripper q 7 a side) and hinge angles "
                                                     "(grip_q), same row rules as observation.state / action") if gripper
                                                    else "absent: the twin has no t2_gripper answers",
            "sample_t_s / sample_dt_s / stream_frame_id": "the twin sample (time from its first record, s) and stream picture "
                                                           "each row shows; dt = sample time minus row time",
            "kinds": "per hand: measured 2D where mask.observed, interpolated / predicted where those masks say (no 2D: "
                     "the twin filled them); everything 3D is an estimate (twin fields)"},
        "masks": MASKS,
        "time": {"fps": fps, "rows": n, "resampled": bool(resampled),
                 "rule": f"row k is twin time t0 + k / {fps} (t0 = the first sample's t), timestamp = k / {fps}; "
                         + ("row k takes the nearest twin sample, as it is, and its picture; a row with none within half a "
                            "step is NaN (mask.fresh 0) and shows the latest picture before it" if resampled
                            else "the twin's samples already lie on that grid: one row per sample"),
                 "twin_clock": (twin.get("rules") or {}).get("clock"),
                 "samples": len(samples), "samples_without_a_video_picture": len(everything) - len(samples),
                 "samples_used": summary["samples_used"],
                 "max_abs_sample_dt_s_fresh": round(float(np.abs(t[pick] - grid)[fresh].max()), 4) if fresh.any() else None,
                 "rows_not_fresh": runs(stale), "seconds_not_fresh": round(float(stale.sum()) / fps, 2),
                 "picture_time_check_max_s": round(worst, 5),
                 "absolute_time": "not available: the twin keeps t from its first record and not that record's wall-clock time"},
        "video": {"source": videos, "picture": "stream picture stream_frame_id is picture (frame_id - the file's frame_id) "
                                               "of its video file; checked against photo.t_s"},
        "joint_limits": joint_limits([*names[:54], *BODY[2:], "waist_yaw_joint", "waist_pitch_joint"], wt.HAND_MJCF),
        **({"ys_gripper_joint_limits": joint_limits(ys_names, wt.YS_MJCF)} if gripper else {}),
        "segments": ({"file": str(segments), "sha256": hashlib.sha256(segments.read_bytes()).hexdigest(),
                      "rule": "a row's sub-task is the first segment whose [start_s, end_s] holds the row's time on the video "
                              f"clock (its picture's photo.t_s plus the row's offset from it); '{NONE}' elsewhere. "
                              f"{LANGUAGE} = its index in meta/tasks.parquet (0 is the episode task), segment_index = its "
                              "place in the file (-1 between)",
                      "annotator_note": "the file's own 'how' says who labelled it and how; labels from a model watching "
                                        "pictures are a model's, whatever the file calls them",
                      "content": doc} if doc else None),
        "gr00t": {"modality_json": "meta/modality.json: state / action ranges (LAYOUT), video ego_view"
                                   + (", annotation human.action.task_description" if doc else ""),
                  "lerobot_version": "GR00T reads LeRobot v2 datasets: convert this v3.0 one with Isaac-GR00T's "
                                     "scripts/lerobot_conversion/convert_v3_to_v2.py (getting_started/data_preparation.md)",
                  "relative_wrist": "GR00T N1.7 computes relative EEF actions itself: inv(T_ref) @ T_t with T_ref the "
                                    "state's wrist at the chunk start. Here each wrist is in its own row's camera, so on "
                                    "the stored poses that also counts the head's turning since the chunk start as hand "
                                    "motion. twin_dataset.relative_wrist(chunk, cams) takes the head's turning out but "
                                    "brings in the noise of the twin's head estimate (quality.head_steadiness)",
                  "nan": "rows with NaN (masks 0) must be dropped or filled before GR00T computes its statistics"},
        "quality": {"dataset": summary, "head_steadiness": steadiness, "twin_summary": twin.get("summary")},
        "twin": {**{key: twin.get(key) for key in ("schema", "frame", "room", "source", "lens", "body", "rules", "fields",
                                                    "robot", "licences", "limits")}, "head": head},
        "exporter": "augur local/twin_dataset.py (lerobot_export.write_dataset / Encoder / stats), lerobot v3.0 layout",
    }
    if cleaned_note:
        provenance["cleaned_reference"] = cleaned_note
    (meta / "augur_provenance.json").write_text(json.dumps(provenance, indent=1))
    return summary


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("twin", type=Path, help="worker_twin.json (local/worker_twin.py, made from the run's video)")
    p.add_argument("run", type=Path, help="the unpacked Mentra run folder the twin was made from (video files inside)")
    p.add_argument("out", type=Path, help="dataset folder; its data/, meta/ and videos/ are replaced")
    p.add_argument("--task", help="episode task text (default: the capture's label in capture.json, else 'unlabeled')")
    p.add_argument("--fps", type=int, default=25, help="rows per second (default 25)")
    p.add_argument("--long-side", type=int, default=640, help="video long side, pixels (default 640)")
    p.add_argument("--segments", type=Path, help="augur.task-segments.v1 JSON: per-row sub-task text (times in video seconds)")
    p.add_argument("--cleaned", action="store_true", help="also write cleaned.state / cleaned.action (local/twin_clean.py's "
                   "transform of the arm and finger answers; needs MuJoCo and the robot models)")
    a = p.parse_args(argv)
    print(json.dumps(export(a.twin, a.run, a.out, a.task, a.fps, a.long_side, a.segments, a.cleaned)))


if __name__ == "__main__":
    main()
