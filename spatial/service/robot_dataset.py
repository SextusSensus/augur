"""Prompted robot episodes -> one LeRobot v3.0 dataset per robot. Synthetic data: every episode is simulated
(robot_task.py on robot_sim) in a scanned world, with props and objects that were not in the capture.

  robot_dataset.py add <dataset dir> --prompt "carry the box to the door" --plan plan.json [--labelled-by "..."]
                       [--video now|later|none]
  robot_dataset.py render <dataset dir> <episode>     (the robot's-eye video, then a rebuild; waits for the GPU)
  robot_dataset.py build <dataset dir>

<dataset>/raw/<episode>/: task.json (prompt, plan, who wrote the plan), rollout.json, outcome.json, scene.xml,
head.mp4 + head.json (robot_camera). <dataset>/lerobot/: the dataset, rebuilt from every raw episode by add,
render and build. Layout as local/lerobot_export.py (verified against lerobot 0.6.1), with several episodes:

- fps 10: every 5th 50 Hz simulation frame, the same instants as the head video's frames.
- observation.state: the root body's pose in the scan's world (Augur: metres, +Y up; [x, y, z, qx, qy, qz, qw]),
  every joint the robot's policy drives (rad, robot_sim's order), then each gripper's width between the pads (m).
- observation.base_velocity: root linear velocity (m/s, world) and angular velocity (rad/s, root frame).
- observation.images.head: the robot's-eye camera, rendered from the scan's Gaussian splat (robot_camera.py);
  it is left out of the dataset when any episode has no video yet (those wait for `render`).
- action: what the task controller commanded: walking velocity [forward m/s, turn rad/s, sideways m/s (+ left)],
  then each gripper's opening (0 closed - 1 open, MENTRA_CLAW.md's gripper_open_0_1).
- action.joint_targets: the PD targets every joint tracked (rad), walking policy and arm IK together.
- phase_index: the controller phase of each frame (walk, turn, reach, close, lift, place, open, ...; names in
  meta/augur_provenance.json).
- task: the prompt. Who turned the prompt into the plan, the plan itself, the step results, objects and props,
  scan, robot model and policy licences are in meta/augur_provenance.json (synthetic: true).

One dataset holds one robot (the state and action sizes differ between robots).
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "local"))
FPS = 10
VIDEO_KEY = "observation.images.head"


def episodes(dataset: Path) -> list[Path]:
    raw = dataset / "raw"
    return sorted(p for p in raw.iterdir() if (p / "outcome.json").is_file() and (p / "task.json").is_file()) if raw.is_dir() else []


def add(dataset: Path, prompt: str, plan: dict, labelled_by: str, video: str = "later") -> dict:
    """Simulate `plan` as a new episode of `dataset`, then rebuild it. video: "now" renders before
    returning (waits for the GPU), "later" starts `render` in the background, "none" skips it."""
    import robot_task

    raw = dataset / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    for ep in episodes(dataset):
        robot = json.loads((ep / "task.json").read_text())["plan"]["robot"]
        if robot != plan["robot"]:
            raise ValueError(f"{dataset} holds {robot} episodes; put {plan['robot']} in its own dataset")
    n = max([int(p.name) for p in raw.iterdir() if p.name.isdigit()] + [-1]) + 1
    ep = raw / f"{n:06d}"
    ep.mkdir()
    (ep / "task.json").write_text(json.dumps({"prompt": prompt, "plan": plan, "labelled_by": labelled_by,
                                              "created": time.strftime("%Y-%m-%dT%H:%M:%S%z")}, indent=2))
    outcome = robot_task.run(plan, ep)
    if not outcome["success"]:
        video = "none"  # a failed episode stays in raw/ for the record but never enters the dataset (build)
    if video != "none" and plan.get("job"):
        # The render needs the GPU (this CLI may run with it hidden) and waits for its lock: its own process.
        argv = [sys.executable, str(Path(__file__).resolve()), "render", str(dataset), ep.name]
        env = {**os.environ, "CUDA_VISIBLE_DEVICES": "0"}
        with open(ep / "render.log", "ab") as log:
            if video == "now":
                subprocess.run(argv, stdout=log, stderr=subprocess.STDOUT, env=env, check=True)
            else:  # the GPU belongs to the fit queue: the render waits for its lock in the background
                subprocess.Popen(argv, stdout=log, stderr=subprocess.STDOUT, start_new_session=True, env=env)
    build(dataset)
    return {"episode": ep.name, "success": outcome["success"], "steps": outcome["steps"], "video": video}


def render(dataset: Path, episode: str) -> dict:
    import robot_camera

    ep = dataset / "raw" / episode
    plan = json.loads((ep / "task.json").read_text())["plan"]
    meta = robot_camera.head_video(Path(plan["job"]), ep / "rollout.json", ep / "head.mp4", fps=FPS)  # also writes head.json
    build(dataset)
    return meta


def decode(movie: Path, size: tuple[int, int]) -> np.ndarray:
    """Every frame of an mp4 as uint8 (n, h, w, 3)."""
    w, h = size
    raw = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", str(movie), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)


def episode_arrays(ep: Path) -> dict:
    """The dataset columns of one raw episode at FPS."""
    r = json.loads((ep / "rollout.json").read_text())
    step = max(1, round(r["fps"] / FPS))
    pick = np.arange(0, len(r["frames"]), step)
    nb = len(r["bodies"])
    root = np.asarray(r["frames"], float).reshape(len(r["frames"]), nb, 7)[pick, 0]
    j = r["joints"]
    g = r["gripper"]
    state = np.concatenate([root, np.asarray(j["q"], float)[pick], np.asarray(g["width_m"], float)[pick]], axis=1)
    command = np.asarray(r["command"], float)
    command = np.c_[command, np.zeros(len(command))] if command.shape[1] == 2 else command  # rollouts before side-steps: no sideways command
    action = np.concatenate([command[pick], np.asarray(g["open_target_0_1"], float)[pick]], axis=1)
    return {"state": state, "base_velocity": np.asarray(r["base_velocity"], float)[pick], "action": action,
            "joint_targets": np.asarray(j["target"], float)[pick], "phase": [r["phase"][i] for i in pick],
            "joint_names": j["names"], "sides": g["sides"], "robot": r["robot"]}


def build(dataset: Path) -> dict:
    """(Re)write <dataset>/lerobot from the raw episodes that succeeded, one build at a time (an add and a
    background render can finish together). Failed episodes stay in raw/ and are listed in the provenance."""
    import fcntl

    dataset.mkdir(parents=True, exist_ok=True)
    with open(dataset / ".build.lock", "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        return _build(dataset)


def _build(dataset: Path) -> dict:
    import shutil

    import pandas as pd
    import pyarrow as pa
    import pyarrow.parquet as pq

    import lerobot_export as le

    excluded = []
    eps = []
    for ep in episodes(dataset):
        outcome = json.loads((ep / "outcome.json").read_text())
        if not outcome.get("success"):
            failed = next((s for s in outcome.get("steps", []) if not s.get("ok")), None)
            excluded.append({"raw": ep.name, "why": f"failed: {failed['reason']}" if failed else
                             "failed: " + ("fell" if outcome.get("fell") else outcome.get("stopped") or "goal not met")})
        elif (ep / "head.mp4").is_file() and (ep / "head.json").is_file() and \
                json.loads((ep / "head.json").read_text())["frames"] < len(episode_arrays(ep)["state"]):
            excluded.append({"raw": ep.name, "why": "its head video has fewer frames than its states (rendered from an older rollout?)"})
        else:
            eps.append(ep)
    if not eps:
        shutil.rmtree(dataset / "lerobot", ignore_errors=True)  # no successful episode: no dataset
        return {"dataset": None, "episodes": 0, "excluded": excluded}
    tasks = [json.loads((ep / "task.json").read_text()) for ep in eps]
    with_video = [ep for ep, t in zip(eps, tasks) if (ep / "head.mp4").is_file()]
    use_video = len(with_video) == len(eps)
    pending = [ep.name for ep, t in zip(eps, tasks) if t["plan"].get("job") and not (ep / "head.mp4").is_file()]
    arrays = [episode_arrays(ep) for ep in eps]
    robots = {a["robot"] for a in arrays}
    if len(robots) != 1:
        raise ValueError(f"one robot per dataset; found {sorted(robots)}")
    joint_sets = {tuple(a["joint_names"]) for a in arrays}
    if len(joint_sets) != 1:  # e.g. G1 and H1-2 episodes from before and after their arms joined the model (2026-11-12)
        raise ValueError(f"{dataset}: its episodes record different joint sets ({sorted(len(j) for j in joint_sets)} joints); "
                         "put the newer model's episodes in a dataset of their own")
    first = arrays[0]
    phases = sorted({p for a in arrays for p in a["phase"]})
    prompts = list(dict.fromkeys(t["prompt"] for t in tasks))

    out = dataset / "lerobot"
    staging = dataset / "lerobot.new"
    shutil.rmtree(staging, ignore_errors=True)
    staging.mkdir(parents=True)
    root_names = ["root_x", "root_y", "root_z", "root_qx", "root_qy", "root_qz", "root_qw"]
    features = {
        "observation.state": le.feature("float32", root_names + first["joint_names"] + [f"{s}_gripper_width_m" for s in first["sides"]]),
        "observation.base_velocity": le.feature("float32", ["vx", "vy", "vz", "wx", "wy", "wz"]),
        "action": le.feature("float32", ["cmd_forward_mps", "cmd_turn_radps", "cmd_left_mps"] + [f"{s}_gripper_open_0_1" for s in first["sides"]]),
        "action.joint_targets": le.feature("float32", first["joint_names"]),
        "phase_index": {"dtype": "int64", "shape": [1], "names": None},
    }
    cols = {k: [] for k in ("observation.state", "observation.base_velocity", "action", "action.joint_targets", "phase_index",
                            "timestamp", "frame_index", "episode_index", "index", "task_index")}
    ep_rows, image_stats, total, video_t = [], {}, 0, 0.0
    encoder = None
    if use_video:
        size = tuple(json.loads((eps[0] / "head.json").read_text())["size"])
        sizes = {ep.name: tuple(json.loads((ep / "head.json").read_text())["size"]) for ep in eps}
        if any(s != size for s in sizes.values()):
            raise ValueError(f"head videos of different sizes in one dataset: {sizes}")
        features[VIDEO_KEY] = le.video_feature(size, FPS)
        encoder = le.Encoder(staging / "videos" / VIDEO_KEY / f"{le.FILE}.mp4", size, FPS)
    for k, (ep, a, t) in enumerate(zip(eps, arrays, tasks)):
        n = len(a["state"])
        if use_video:
            frames = decode(ep / "head.mp4", size)
            n = min(n, len(frames))
            for frame in frames[:n]:
                encoder.write(frame)
        values = {"observation.state": a["state"][:n], "observation.base_velocity": a["base_velocity"][:n], "action": a["action"][:n],
                  "action.joint_targets": a["joint_targets"][:n], "phase_index": np.array([phases.index(p) for p in a["phase"][:n]])}
        for key, v in values.items():
            cols[key].append(v)
        cols["timestamp"].append(np.arange(n) / FPS)
        cols["frame_index"].append(np.arange(n))
        cols["episode_index"].append(np.full(n, k))
        cols["index"].append(np.arange(total, total + n))
        cols["task_index"].append(np.full(n, prompts.index(t["prompt"])))
        row = {"episode_index": k, "tasks": [t["prompt"]], "length": n, "data/chunk_index": 0, "data/file_index": 0,
               "dataset_from_index": total, "dataset_to_index": total + n}
        if use_video:
            row.update({f"videos/{VIDEO_KEY}/chunk_index": 0, f"videos/{VIDEO_KEY}/file_index": 0,
                        f"videos/{VIDEO_KEY}/from_timestamp": video_t, f"videos/{VIDEO_KEY}/to_timestamp": video_t + n / FPS})
        for key, v in values.items():
            row.update({f"stats/{key}/{s}": value for s, value in le.stats(np.asarray(v, float).reshape(n, -1)).items()})
        row.update({"meta/episodes/chunk_index": 0, "meta/episodes/file_index": 0})
        ep_rows.append(row)
        total += n
        video_t += n / FPS
    if use_video:
        image_stats[VIDEO_KEY] = encoder.close()
    cols = {k: np.concatenate(v) for k, v in cols.items()}
    for key in ("timestamp",):
        features[key] = {"dtype": "float32", "shape": [1], "names": None}
    for key in ("frame_index", "episode_index", "index", "task_index"):
        features[key] = {"dtype": "int64", "shape": [1], "names": None}
    table = pa.table({key: le.column(pa, np.asarray(cols[key], np.float32 if features[key]["dtype"] == "float32" else np.int64),
                                     pa.float32() if features[key]["dtype"] == "float32" else pa.int64())
                      for key in features if features[key]["dtype"] != "video"})
    (staging / "data" / "chunk-000").mkdir(parents=True)
    pq.write_table(table, staging / "data" / f"{le.FILE}.parquet")
    meta = staging / "meta"
    (meta / "episodes" / "chunk-000").mkdir(parents=True)
    all_stats = {**image_stats, **{key: le.stats(np.asarray(cols[key], float).reshape(total, -1))
                                   for key in features if features[key]["dtype"] != "video" and key not in
                                   ("timestamp", "frame_index", "episode_index", "index", "task_index")}}
    (meta / "stats.json").write_text(json.dumps(all_stats, indent=2))
    pd.DataFrame({"task_index": range(len(prompts))}, index=pd.Index(prompts, name="task")).to_parquet(meta / "tasks.parquet")
    pq.write_table(pa.Table.from_pylist(ep_rows), meta / "episodes" / f"{le.FILE}.parquet")
    info = {"codebase_version": "v3.0", "fps": FPS, "features": features, "total_episodes": len(eps), "total_frames": total,
            "total_tasks": len(prompts), "chunks_size": 1000, "data_files_size_in_mb": 100, "video_files_size_in_mb": 200,
            "data_path": "data/chunk-{chunk_index:03d}/file-{file_index:03d}.parquet",
            "video_path": "videos/{video_key}/chunk-{chunk_index:03d}/file-{file_index:03d}.mp4",
            "robot_type": f"{first['robot']}_augur_sim", "splits": {"train": f"0:{len(eps)}"}}
    (meta / "info.json").write_text(json.dumps(info, indent=4))
    provenance = {
        "schema": "augur.robot-dataset.v1", "synthetic": True,
        "what": "robot episodes simulated in scanned worlds from prompted plans; not captured robot data",
        "frames": {"world": "each episode's scan: Augur world, metres, +Y up", "camera": "robot_camera.py head mount"},
        "conventions": {
            "frame_pairing": "each frame is the state before a 20 ms policy tick and the action that tick applied (robot_task)",
            "observation.state": "root position (m, Augur world) and orientation [qx, qy, qz, qw] (the root body's MJCF axes "
                                 "in the Augur world), then joint positions (rad, the policy's joint order), then each gripper's "
                                 "width between the pads (m)",
            "observation.base_velocity": "root linear velocity [vx, vy, vz] in m/s in the Augur world; angular velocity "
                                         "[wx, wy, wz] in rad/s in the root body's own frame (MuJoCo's free-joint convention)",
            "action": "walking command [forward m/s, turn rad/s, left m/s] as the policy received it (clamped to its limits), "
                      "then each gripper's opening target (0 closed, 1 open)",
            "action.joint_targets": "PD joint targets (rad): the walking policy's, overridden on an arm by IK or the carry "
                                    "pose (each episode's outcome.sim explains the sim aids)"},
        "excluded_episodes": excluded,
        "phases": phases, "pending_video": pending,
        "episodes": [{"episode_index": k, "raw": ep.name, "prompt": t["prompt"], "labelled_by": t.get("labelled_by"),
                      "plan": t["plan"], "outcome": json.loads((ep / "outcome.json").read_text()),
                      "camera": json.loads((ep / "head.json").read_text()) if (ep / "head.json").is_file() else None}
                     for k, (ep, t) in enumerate(zip(eps, tasks))],
    }
    (meta / "augur_provenance.json").write_text(json.dumps(provenance, indent=1, default=lambda o: np.asarray(o).tolist()))
    shutil.rmtree(out, ignore_errors=True)
    staging.replace(out)
    return {"dataset": str(out), "episodes": len(eps), "frames": total, "tasks": len(prompts), "video": use_video, "pending_video": pending,
            "excluded": excluded}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("add")
    p.add_argument("dataset", type=Path)
    p.add_argument("--prompt", required=True)
    p.add_argument("--plan", type=Path, required=True, help="plan JSON (robot_task.py)")
    p.add_argument("--labelled-by", default="plan written by Claude from the prompt")
    p.add_argument("--video", choices=("now", "later", "none"), default="later")
    p = sub.add_parser("render")
    p.add_argument("dataset", type=Path)
    p.add_argument("episode")
    p = sub.add_parser("build")
    p.add_argument("dataset", type=Path)
    a = parser.parse_args()
    if a.cmd == "add":
        os.environ["CUDA_VISIBLE_DEVICES"] = ""  # the simulation is CPU only; render (its own process) uses the GPU
        result = add(a.dataset, a.prompt, json.loads(a.plan.read_text()), a.labelled_by, a.video)
    elif a.cmd == "render":
        result = render(a.dataset, a.episode)
    else:
        result = build(a.dataset)
    print(json.dumps(result, indent=2, default=str))
    sys.stdout.flush()
    os._exit(0)
