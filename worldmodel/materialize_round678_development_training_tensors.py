from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

from src.round678_comparison_providers import ComparisonRequest, TASKS
from src.round678_observation_encoding import encode_observation
from src.round678_task_utility import prospective_task_utility


ROOT = Path(__file__).resolve().parent
SPEC = ROOT / "specs/round678_development_training_tensorization.json"
OUT_DIR = ROOT / "data/round678-development-training"
NPZ = OUT_DIR / "training-tensors.npz"
MANIFEST = OUT_DIR / "manifest.json"


def canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


def array_hash(value: np.ndarray) -> str:
    x = np.ascontiguousarray(value)
    return hashlib.sha256(canonical({"dtype": x.dtype.str, "shape": list(x.shape)}) + b"\x00" + x.tobytes()).hexdigest()


def main() -> int:
    if OUT_DIR.exists():
        raise FileExistsError("Round 678 development training tensors are one-shot")
    spec = json.loads(SPEC.read_text(encoding="utf-8"))
    source_path = ROOT / spec["source_transition_artifact"]
    geometry_path = ROOT / spec["source_geometry_artifact"]
    if hashlib.sha256(source_path.read_bytes()).hexdigest() != spec["source_transition_sha256"] or hashlib.sha256(geometry_path.read_bytes()).hexdigest() != spec["source_geometry_sha256"]:
        raise ValueError("source artifact identity differs")
    with np.load(source_path, allow_pickle=False) as z:
        transition = {name: z[name].copy() for name in z.files}
    with np.load(geometry_path, allow_pickle=False) as z:
        geometry = {name: z[name].copy() for name in z.files}
    geometry_lookup = {(int(t), int(e)): (g, m) for t, e, g, m in zip(geometry["task_index"], geometry["episode_id"], geometry["task_geometry"], geometry["task_geometry_mask"])}
    count = len(transition["action"])
    previous = np.zeros_like(transition["action"])
    for start, stop in zip(transition["episode_offsets"][:-1], transition["episode_offsets"][1:]):
        previous[start + 1:stop] = transition["action"][start:stop - 1]
    observations = np.empty((count, 341), np.float32)
    next_observations = np.empty_like(observations)
    utility = np.empty((count, 1), np.float32)
    for i in range(count):
        task = int(transition["task_index"][i]); eid = int(transition["episode_id"][i]); g, gm = geometry_lookup[(task, eid)]
        request = ComparisonRequest(transition["state"][i], transition["node_feature_mask"], transition["edge_index"], transition["edge_features"][i], TASKS[task], 0, previous[i], np.repeat(transition["action"][i:i+1], 8, axis=0), g, gm)
        observations[i] = encode_observation(request)
        next_request = ComparisonRequest(transition["next_state"][i], transition["node_feature_mask"], transition["edge_index"], transition["next_edge_features"][i], TASKS[task], 0, transition["action"][i], request.candidate_actions, g, gm)
        next_observations[i] = encode_observation(next_request)
        successors = np.repeat(transition["next_state"][i][None, None], 8, axis=1)
        utility[i, 0] = prospective_task_utility(successors, request)[0, 0]
    means = np.zeros((3, 341), np.float32); scales = np.ones((3, 341), np.float32)
    continuous = np.zeros(341, bool); continuous[:124] = np.tile(transition["node_feature_mask"].reshape(-1), 1); continuous[248:326] = True; continuous[332:340] = True
    normalized_observation = np.empty_like(observations); normalized_next = np.empty_like(observations)
    action_center = np.empty((3, 8), np.float32); action_half_range = np.empty((3, 8), np.float32); variable_action_mask = np.empty((3, 8), np.bool_); normalized_action = np.empty_like(transition["action"])
    for task in range(3):
        rows = transition["task_index"] == task
        means[task, continuous] = observations[rows][:, continuous].mean(axis=0)
        std = observations[rows][:, continuous].std(axis=0)
        scales[task, continuous] = np.where(std > 1e-8, std, 1.0)
        normalized_observation[rows] = (observations[rows] - means[task]) / scales[task]
        normalized_next[rows] = (next_observations[rows] - means[task]) / scales[task]
        low = transition["action"][rows].min(axis=0); high = transition["action"][rows].max(axis=0)
        action_center[task] = (low + high) / 2
        raw_half_range = (high - low) / 2
        variable_action_mask[task] = raw_half_range > 1e-8
        action_half_range[task] = np.where(variable_action_mask[task], raw_half_range, 1.0)
        normalized_action[rows] = (transition["action"][rows] - action_center[task]) / action_half_range[task]
    arrays = {
        "observation": observations, "next_observation": next_observations,
        "normalized_observation": normalized_observation, "normalized_next_observation": normalized_next,
        "native_action": transition["action"].astype(np.float32), "normalized_action": normalized_action,
        "utility_target": utility, "terminated": transition["terminated"].astype(np.float32)[:, None],
        "task_index": transition["task_index"], "episode_id": transition["episode_id"], "step_index": transition["step_index"],
        "observation_mean": means, "observation_scale": scales, "action_center": action_center, "action_half_range": action_half_range, "variable_action_mask": variable_action_mask,
    }
    for name, shape in spec["output_arrays"].items():
        if list(arrays[name].shape) != shape: raise ValueError(f"{name} shape differs")
    if not all(np.isfinite(value).all() for value in arrays.values()): raise ValueError("nonfinite training tensor")
    if np.max(np.abs(normalized_action)) > 1.000001: raise ValueError("normalized action outside closed interval")
    OUT_DIR.mkdir(parents=True)
    np.savez_compressed(NPZ, **arrays)
    manifest = {
        "schema": "worldmodel.round678.development-training-manifest.v1", "round": 678, "role": "development_train",
        "episode_count": 120, "transition_count": count, "episode_start_previous_action_zero_count": int(sum(np.all(previous[start] == 0) for start in transition["episode_offsets"][:-1])),
        "maximum_abs_normalized_action": float(np.max(np.abs(normalized_action))),
        "utility_range": [float(utility.min()), float(utility.max())],
        "arrays": {name: {"shape": list(value.shape), "dtype": str(value.dtype), "sha256": array_hash(value)} for name, value in arrays.items()},
        "artifact_sha256": hashlib.sha256(NPZ.read_bytes()).hexdigest(), "training_executed": False, "optimizer_created": False,
        "calibration_or_protected_access": False, "hardware_dispatch_performed": False,
    }
    manifest["training_tensorization_id"] = hashlib.sha256(canonical(manifest)).hexdigest()
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
