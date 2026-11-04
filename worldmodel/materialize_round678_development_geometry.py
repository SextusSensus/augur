from __future__ import annotations

import hashlib
import json
from pathlib import Path

import gymnasium as gym
import h5py
import mani_skill.envs  # noqa: F401 - registers environments
import numpy as np


ROOT = Path(__file__).resolve().parent
ROLES = ROOT / "build-round676-source/round676-fresh-role-commitment.json"
OUT_DIR = ROOT / "data/round678-development-geometry"
NPZ = OUT_DIR / "episode-geometry.npz"
MANIFEST = OUT_DIR / "manifest.json"
TASKS = ("PickCube-v1", "PushCube-v1", "PegInsertionSide-v1")


def canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


def array_hash(value: np.ndarray) -> str:
    x = np.ascontiguousarray(value)
    header = canonical({"dtype": x.dtype.str, "shape": list(x.shape)})
    return hashlib.sha256(header + b"\x00" + x.tobytes()).hexdigest()


def seed_map() -> dict[int, int]:
    path = ROOT / "data/round675-maniskill/PegInsertionSide-v1/PegInsertionSide-v1/motionplanning/trajectory.json"
    metadata = json.loads(path.read_text(encoding="utf-8"))
    # Deliberately retain only identity/reset seed; success and elapsed fields never enter output or model input.
    return {int(row["episode_id"]): int(row["reset_kwargs"]["seed"]) for row in metadata["episodes"]}


def main() -> int:
    if OUT_DIR.exists():
        raise FileExistsError("Round 678 development geometry is one-shot")
    roles = json.loads(ROLES.read_text(encoding="utf-8"))
    seeds = seed_map()
    task_index, episode_id, geometry, geometry_mask, reset_seed = [], [], [], [], []
    replay_max_abs_error = []
    env = gym.make("PegInsertionSide-v1", obs_mode="none", control_mode="pd_joint_pos", num_envs=1, reconfiguration_freq=1)
    h5_path = ROOT / "data/round675-maniskill/PegInsertionSide-v1/PegInsertionSide-v1/motionplanning/trajectory.h5"
    try:
        with h5py.File(h5_path, "r") as source:
            for task_id, task in enumerate(TASKS):
                rows = roles["assignments"][task]["development_train"]
                for row in rows:
                    eid = int(row["episode_id"])
                    if task == "PickCube-v1":
                        values, mask, seed = [0.025, 0.2, 0.02, 0, 0, 0], [1, 1, 1, 0, 0, 0], -1
                    elif task == "PushCube-v1":
                        values, mask, seed = [0.1, 0.025, 0.02, 0, 0, 0], [1, 1, 1, 0, 0, 0], -1
                    else:
                        seed = seeds[eid]
                        env.reset(seed=seed)
                        unwrapped = env.unwrapped
                        half = unwrapped.peg_half_sizes.detach().cpu().numpy()[0]
                        offset = unwrapped.box_hole_offsets.p.detach().cpu().numpy()[0]
                        radius = float(unwrapped.box_hole_radii.detach().cpu().numpy()[0])
                        values, mask = [float(half[0]), float(half[1]), float(offset[1]), float(offset[2]), radius, -0.015], [1] * 6
                        peg = unwrapped.peg.pose.raw_pose.detach().cpu().numpy()[0]
                        box = unwrapped.box.pose.raw_pose.detach().cpu().numpy()[0]
                        recorded_peg = source[f"traj_{eid}/env_states/actors/peg"][0, :7]
                        recorded_box = source[f"traj_{eid}/env_states/actors/box_with_hole"][0, :7]
                        replay_max_abs_error.append(float(max(np.max(np.abs(peg - recorded_peg)), np.max(np.abs(box - recorded_box)))))
                    task_index.append(task_id); episode_id.append(eid); geometry.append(values); geometry_mask.append(mask); reset_seed.append(seed)
    finally:
        env.close()
    arrays = {
        "task_index": np.asarray(task_index, dtype=np.int32),
        "episode_id": np.asarray(episode_id, dtype=np.int32),
        "task_geometry": np.asarray(geometry, dtype=np.float32),
        "task_geometry_mask": np.asarray(geometry_mask, dtype=np.bool_),
        "reset_seed": np.asarray(reset_seed, dtype=np.int64),
    }
    if any(value.shape[0] != 120 for value in arrays.values()) or arrays["task_geometry"].shape != (120, 6):
        raise ValueError("development geometry population differs")
    maximum_error = max(replay_max_abs_error)
    if maximum_error != 0.0:
        raise ValueError(f"seed replay differs from recorded initial states: {maximum_error}")
    OUT_DIR.mkdir(parents=True)
    np.savez_compressed(NPZ, **arrays)
    manifest = {
        "schema": "worldmodel.round678.development-geometry-manifest.v1", "round": 678, "role": "development_train",
        "episode_count": 120, "per_task_episode_count": {task: 40 for task in TASKS}, "peg_seed_replay_count": 40,
        "peg_seed_replay_maximum_initial_actor_abs_error": maximum_error,
        "arrays": {name: {"shape": list(value.shape), "dtype": str(value.dtype), "sha256": array_hash(value)} for name, value in arrays.items()},
        "artifact_sha256": hashlib.sha256(NPZ.read_bytes()).hexdigest(),
        "metadata_fields_retained": ["episode_id", "reset_kwargs.seed"], "outcome_fields_retained": [],
        "calibration_episode_count": 0, "protected_episode_count": 0, "training_executed": False,
        "hardware_dispatch_performed": False, "deployment_approved": False, "physical_execution_authorized": False,
    }
    manifest["geometry_manifest_id"] = hashlib.sha256(canonical(manifest)).hexdigest()
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
