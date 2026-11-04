from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parent
SPEC_PATH = ROOT / "specs" / "round676_action_candidate_construction.json"
TENSOR_PATH = ROOT / "data" / "round676-development-train" / "structured-transitions.npz"
TENSOR_MANIFEST_PATH = ROOT / "data" / "round676-development-train" / "tensorization-manifest.json"
TENSOR_VERIFY_PATH = ROOT / "build-round676-source" / "round676-development-tensorization-verification.json"
NORM_PATH = ROOT / "data" / "round676-development-train-normalization" / "normalization.npz"
NORM_MANIFEST_PATH = ROOT / "data" / "round676-development-train-normalization" / "normalization-manifest.json"
NORM_VERIFY_PATH = ROOT / "build-round676-source" / "round676-train-normalization-verification.json"
OUT_DIR = ROOT / "data" / "round676-development-train-action-candidates"
OUT_PATH = OUT_DIR / "action-candidates.npz"
MANIFEST_PATH = OUT_DIR / "action-candidate-manifest.json"


def canonical(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def commitment(array: np.ndarray) -> str:
    value = np.ascontiguousarray(array)
    header = json.dumps({"dtype": value.dtype.str, "shape": list(value.shape)}, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(header + b"\x00" + value.tobytes()).hexdigest()


def tie_hash(task: int, true_index: int, candidate_index: int) -> str:
    return hashlib.sha256(str(task).encode() + b"\x00" + str(true_index).encode() + b"\x00" + str(candidate_index).encode()).hexdigest()


def pairwise_action_threshold(action: np.ndarray) -> tuple[float, int]:
    norms = np.einsum("ij,ij->i", action, action)
    squared = np.maximum(norms[:, None] + norms[None, :] - 2.0 * (action @ action.T), 0.0)
    upper = np.sqrt(squared[np.triu_indices(len(action), 1)])
    positive = upper[upper > 0.0]
    if positive.size == 0:
        raise ValueError("task has no non-identical actions")
    return float(np.median(positive)), int(positive.size)


def main() -> None:
    if OUT_DIR.exists():
        raise FileExistsError("Round 676 action candidates are one-shot")
    spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    tensor_manifest = json.loads(TENSOR_MANIFEST_PATH.read_text(encoding="utf-8"))
    tensor_verify = json.loads(TENSOR_VERIFY_PATH.read_text(encoding="utf-8"))
    norm_manifest = json.loads(NORM_MANIFEST_PATH.read_text(encoding="utf-8"))
    norm_verify = json.loads(NORM_VERIFY_PATH.read_text(encoding="utf-8"))
    if tensor_manifest["tensorization_id"] != spec["tensorization_id"] or tensor_verify["evidence_id"] != spec["tensorization_evidence_id"] or not tensor_verify["passed"]:
        raise ValueError("tensor evidence differs")
    if norm_manifest["normalization_id"] != spec["normalization_id"] or norm_verify["evidence_id"] != spec["normalization_evidence_id"] or not norm_verify["passed"]:
        raise ValueError("normalization evidence differs")
    with np.load(TENSOR_PATH, allow_pickle=False) as source:
        state = source["state"].astype(np.float32, copy=False)
        action = source["action"].astype(np.float32, copy=False)
        task_index = source["task_index"]
        episode_id = source["episode_id"]
        mask = source["node_feature_mask"]
    with np.load(NORM_PATH, allow_pickle=False) as source:
        state_mean, state_scale = source["state_mean"], source["state_scale"]
        action_mean, action_scale = source["action_mean"], source["action_scale"]
    normalized_state = (state - state_mean) / state_scale
    normalized_action = (action - action_mean) / action_scale
    quaternion_mask = np.zeros_like(mask)
    quaternion_mask[:, 3:7] = True
    nonquaternion_mask = mask & ~quaternion_mask
    state_flat = normalized_state[:, nonquaternion_mask].astype(np.float32, copy=False)
    quaternion = state[:, :, 3:7].astype(np.float32, copy=False)
    candidates = np.empty((len(state), spec["candidate_count"]), dtype=np.int32)
    candidates[:, 0] = np.arange(len(state), dtype=np.int32)
    thresholds, positive_pair_counts, eligible_minimums = {}, {}, {}
    for task in sorted(map(int, np.unique(task_index))):
        globals_for_task = np.flatnonzero(task_index == task)
        task_action = normalized_action[globals_for_task].astype(np.float32, copy=False)
        threshold, positive_count = pairwise_action_threshold(task_action)
        thresholds[str(task)] = threshold
        positive_pair_counts[str(task)] = positive_count
        feature = state_flat[globals_for_task]
        feature_norm = np.einsum("ij,ij->i", feature, feature)
        task_quaternion = quaternion[globals_for_task]
        minimum_eligible = len(globals_for_task)
        for local_true, global_true in enumerate(globals_for_task):
            nonquat_distance = np.maximum(feature_norm + feature_norm[local_true] - 2.0 * (feature @ feature[local_true]), 0.0)
            q_true = task_quaternion[local_true]
            minus = ((task_quaternion - q_true[None, :, :]) ** 2).sum(axis=(1, 2))
            plus = ((task_quaternion + q_true[None, :, :]) ** 2).sum(axis=(1, 2))
            state_distance = nonquat_distance + np.minimum(minus, plus)
            action_distance = np.linalg.vector_norm(task_action - task_action[local_true], axis=1)
            eligible = (episode_id[globals_for_task] != episode_id[global_true]) & (action_distance >= threshold)
            eligible_indices = np.flatnonzero(eligible)
            minimum_eligible = min(minimum_eligible, len(eligible_indices))
            if len(eligible_indices) < spec["candidate_count"] - 1:
                raise ValueError("insufficient hard negatives")
            eligible_distance = state_distance[eligible_indices]
            seventh = float(np.partition(eligible_distance, spec["candidate_count"] - 2)[spec["candidate_count"] - 2])
            boundary = eligible_indices[eligible_distance <= seventh]
            ordered = sorted(boundary.tolist(), key=lambda local: (float(state_distance[local]), tie_hash(task, int(global_true), int(globals_for_task[local]))))
            selected = globals_for_task[np.asarray(ordered[: spec["candidate_count"] - 1], dtype=np.int64)]
            candidates[global_true, 1:] = selected.astype(np.int32)
        eligible_minimums[str(task)] = minimum_eligible
    if not np.array_equal(candidates[:, 0], np.arange(len(state), dtype=np.int32)):
        raise ValueError("true candidate column differs")
    OUT_DIR.mkdir(parents=True)
    np.savez_compressed(OUT_PATH, candidate_transition_index=candidates)
    manifest = {
        "schema_version": 1,
        "round": 676,
        "fit_role": "development_train",
        "tensorization_id": tensor_manifest["tensorization_id"],
        "normalization_id": norm_manifest["normalization_id"],
        "source_transition_count": len(state),
        "candidate_count": candidates.shape[1],
        "normalized_action_median_threshold_by_task_index": thresholds,
        "positive_action_pair_count_by_task_index": positive_pair_counts,
        "minimum_eligible_negative_count_by_task_index": eligible_minimums,
        "output_arrays": {
            "candidate_transition_index": {"shape": list(candidates.shape), "dtype": candidates.dtype.str, "commitment": commitment(candidates)}
        },
        "npz_sha256": hashlib.sha256(OUT_PATH.read_bytes()).hexdigest(),
        "candidate_actions_materialized": False,
        "candidate_next_states_materialized": False,
        "protected_open_count": 0,
        "training_started": False,
    }
    manifest["candidate_construction_id"] = canonical(manifest)
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: manifest[key] for key in ["candidate_construction_id", "source_transition_count", "candidate_count", "normalized_action_median_threshold_by_task_index", "minimum_eligible_negative_count_by_task_index", "protected_open_count"]}, indent=2))


if __name__ == "__main__":
    main()
