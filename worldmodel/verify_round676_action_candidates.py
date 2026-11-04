from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parent
SPEC_PATH = ROOT / "specs" / "round676_action_candidate_construction.json"
BUILDER_PATH = ROOT / "construct_round676_action_candidates.py"
TENSOR_PATH = ROOT / "data" / "round676-development-train" / "structured-transitions.npz"
NORM_PATH = ROOT / "data" / "round676-development-train-normalization" / "normalization.npz"
CANDIDATE_PATH = ROOT / "data" / "round676-development-train-action-candidates" / "action-candidates.npz"
MANIFEST_PATH = ROOT / "data" / "round676-development-train-action-candidates" / "action-candidate-manifest.json"
OUT_PATH = ROOT / "build-round676-source" / "round676-action-candidate-verification.json"


def canonical(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def commitment(array: np.ndarray) -> str:
    value = np.ascontiguousarray(array)
    header = json.dumps({"dtype": value.dtype.str, "shape": list(value.shape)}, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(header + b"\x00" + value.tobytes()).hexdigest()


def tie_hash(task: int, true_index: int, candidate_index: int) -> str:
    return hashlib.sha256(str(task).encode() + b"\x00" + str(true_index).encode() + b"\x00" + str(candidate_index).encode()).hexdigest()


def exact_median(action: np.ndarray) -> tuple[float, int]:
    norms = np.einsum("ij,ij->i", action, action)
    squared = np.maximum(norms[:, None] + norms[None, :] - 2.0 * (action @ action.T), 0.0)
    upper = np.sqrt(squared[np.triu_indices(len(action), 1)])
    positive = upper[upper > 0.0]
    return float(np.median(positive)), int(positive.size)


def main() -> None:
    if OUT_PATH.exists():
        raise FileExistsError("Round 676 candidate verification is one-shot")
    spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    builder_source = BUILDER_PATH.read_text(encoding="utf-8")
    with np.load(TENSOR_PATH, allow_pickle=False) as source:
        state = source["state"]
        action = source["action"]
        task_index = source["task_index"]
        episode_id = source["episode_id"]
        mask = source["node_feature_mask"]
    with np.load(NORM_PATH, allow_pickle=False) as source:
        state_mean, state_scale = source["state_mean"], source["state_scale"]
        action_mean, action_scale = source["action_mean"], source["action_scale"]
    with np.load(CANDIDATE_PATH, allow_pickle=False) as source:
        names = source.files
        candidates = source["candidate_transition_index"]
    normalized_state = (state - state_mean) / state_scale
    normalized_action = (action - action_mean) / action_scale
    quaternion_mask = np.zeros_like(mask)
    quaternion_mask[:, 3:7] = True
    feature = normalized_state[:, mask & ~quaternion_mask].astype(np.float32, copy=False)
    quaternion = state[:, :, 3:7].astype(np.float32, copy=False)
    threshold_checks, pair_count_checks, nearest_checks = [], [], []
    for task in sorted(map(int, np.unique(task_index))):
        globals_for_task = np.flatnonzero(task_index == task)
        task_action = normalized_action[globals_for_task].astype(np.float32, copy=False)
        threshold, pair_count = exact_median(task_action)
        threshold_checks.append(threshold == manifest["normalized_action_median_threshold_by_task_index"][str(task)])
        pair_count_checks.append(pair_count == manifest["positive_action_pair_count_by_task_index"][str(task)])
        task_feature = feature[globals_for_task]
        norms = np.einsum("ij,ij->i", task_feature, task_feature)
        task_quaternion = quaternion[globals_for_task]
        for local_true, global_true in enumerate(globals_for_task):
            nonquat = np.maximum(norms + norms[local_true] - 2.0 * (task_feature @ task_feature[local_true]), 0.0)
            minus = ((task_quaternion - task_quaternion[local_true][None, :, :]) ** 2).sum(axis=(1, 2))
            plus = ((task_quaternion + task_quaternion[local_true][None, :, :]) ** 2).sum(axis=(1, 2))
            distance = nonquat + np.minimum(minus, plus)
            action_distance = np.linalg.vector_norm(task_action - task_action[local_true], axis=1)
            eligible = (episode_id[globals_for_task] != episode_id[global_true]) & (action_distance >= threshold)
            local_eligible = np.flatnonzero(eligible)
            seventh = float(np.partition(distance[local_eligible], 6)[6])
            boundary = local_eligible[distance[local_eligible] <= seventh]
            ordered = sorted(boundary.tolist(), key=lambda local: (float(distance[local]), tie_hash(task, int(global_true), int(globals_for_task[local]))))
            expected = globals_for_task[np.asarray(ordered[:7], dtype=np.int64)]
            nearest_checks.append(np.array_equal(candidates[global_true, 1:], expected))
    negatives = candidates[:, 1:]
    row = np.arange(len(candidates))[:, None]
    checks = {
        "artifact_byte_commitment": hashlib.sha256(CANDIDATE_PATH.read_bytes()).hexdigest() == manifest["npz_sha256"],
        "array_name_exact": names == ["candidate_transition_index"],
        "shape_dtype_commitment_exact": list(candidates.shape) == spec["output_arrays"]["candidate_transition_index"] and candidates.dtype == np.int32 and commitment(candidates) == manifest["output_arrays"]["candidate_transition_index"]["commitment"],
        "true_column_exact": np.array_equal(candidates[:, 0], np.arange(len(candidates), dtype=np.int32)),
        "indices_in_bounds": bool(np.all(candidates >= 0) and np.all(candidates < len(candidates))),
        "eight_distinct_candidates_each": all(len(set(map(int, values))) == 8 for values in candidates),
        "same_task_negatives": bool(np.all(task_index[negatives] == task_index[row])),
        "different_episode_negatives": bool(np.all(episode_id[negatives] != episode_id[row])),
        "thresholds_recomputed_exact": all(threshold_checks),
        "positive_pair_counts_exact": all(pair_count_checks),
        "action_threshold_constraints_exact": bool(np.all(np.linalg.vector_norm(normalized_action[negatives] - normalized_action[row], axis=2) >= np.asarray([manifest["normalized_action_median_threshold_by_task_index"][str(int(task))] for task in task_index])[:, None])),
        "nearest_and_tie_break_recomputed_exact": all(nearest_checks),
        "source_evidence_bound": manifest["tensorization_id"] == spec["tensorization_id"] and manifest["normalization_id"] == spec["normalization_id"],
        "no_candidate_actions_or_targets_materialized": manifest["candidate_actions_materialized"] is False and manifest["candidate_next_states_materialized"] is False and 'source["next_state"]' not in builder_source,
        "protected_closed": manifest["protected_open_count"] == 0,
        "training_closed": manifest["training_started"] is False,
    }
    payload = {key: value for key, value in manifest.items() if key != "candidate_construction_id"}
    checks["candidate_identity_exact"] = manifest["candidate_construction_id"] == canonical(payload)
    passed = all(checks.values())
    result = {
        "schema_version": 1,
        "round": 676,
        "gate": "action_candidate_independent_verification",
        "passed": passed,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "candidate_construction_id": manifest["candidate_construction_id"],
        "transition_count": len(candidates),
        "candidate_count": candidates.shape[1],
        "protected_open_count": 0,
        "claim_boundary": "Train-only matched-action candidate identities are verified; no model initialization, optimizer, calibration, protected evaluation, capability, or product progress claim is authorized.",
    }
    result["evidence_id"] = canonical(result)
    OUT_PATH.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: result[key] for key in ["passed", "checks_passed", "checks_total", "candidate_construction_id", "transition_count", "candidate_count", "evidence_id"]}, indent=2))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
