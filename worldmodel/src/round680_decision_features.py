"""Leakage-auditable feature materialization for the integrated decision head."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np

from .round678_comparison_providers import ComparisonRequest, TASKS
from .round678_round676_adapter import FrozenRound676EnsembleAdapter
from .round678_task_utility import prospective_task_utility


class Round680FeatureError(ValueError):
    pass


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical_id(value: dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


FEATURE_GROUPS = {
    "current_state": 124,
    "current_edges": 72,
    "previous_action": 8,
    "candidate_action": 8,
    "goal_geometry": 6,
    "goal_geometry_mask": 6,
    "task_one_hot": 3,
    "predicted_successor_mean": 124,
    "predicted_successor_std": 124,
    "predicted_utility_mean": 1,
    "predicted_utility_std": 1,
}


def feature_slices() -> dict[str, list[int]]:
    result, start = {}, 0
    for name, width in FEATURE_GROUPS.items():
        result[name] = [start, start + width]
        start += width
    return result


def materialize(root: Path, dataset_dir: Path) -> tuple[dict[str, np.ndarray], dict[str, Any]]:
    dataset_dir = Path(dataset_dir)
    source_path = dataset_dir / "counterfactual-decision-data.npz"
    source_manifest_path = dataset_dir / "manifest.json"
    verification_path = dataset_dir / "verification.json"
    source_manifest = json.loads(source_manifest_path.read_text(encoding="utf-8"))
    verification = json.loads(verification_path.read_text(encoding="utf-8"))
    if verification.get("status") != "passed" or verification.get("checks_passed") != verification.get("checks_total"):
        raise Round680FeatureError("source dataset is not independently verified")
    if source_manifest.get("tensor_sha256") != sha256(source_path):
        raise Round680FeatureError("source dataset hash differs")
    with np.load(source_path, allow_pickle=False) as source:
        data = {key: source[key].copy() for key in source.files}
    adapter = FrozenRound676EnsembleAdapter(root)
    feature_rows = []
    predicted_utility_mean, predicted_utility_std = [], []
    for row in range(len(data["state"])):
        task = str(data["task_id"][row])
        request = ComparisonRequest(
            data["state"][row], data["node_feature_mask"][row], data["edge_index"][row],
            data["edge_features"][row], task, 0, data["previous_action"][row],
            data["candidate_actions"][row], data["task_geometry"][row], data["task_geometry_mask"][row],
        )
        successors = adapter.predict_members(request)
        member_utilities = prospective_task_utility(successors, request)
        successor_mean = successors.mean(axis=0)
        successor_std = successors.std(axis=0)
        utility_mean = member_utilities.mean(axis=0)
        utility_std = member_utilities.std(axis=0)
        task_one_hot = np.eye(len(TASKS), dtype=np.float32)[TASKS.index(task)]
        candidates = []
        for candidate in range(8):
            candidates.append(np.concatenate([
                data["state"][row].reshape(-1),
                data["edge_features"][row].reshape(-1),
                data["previous_action"][row],
                data["candidate_actions"][row, candidate],
                data["task_geometry"][row],
                data["task_geometry_mask"][row].astype(np.float32),
                task_one_hot,
                successor_mean[candidate].reshape(-1),
                successor_std[candidate].reshape(-1),
                np.asarray([utility_mean[candidate], utility_std[candidate]], dtype=np.float32),
            ]).astype(np.float32))
        feature_rows.append(np.asarray(candidates, dtype=np.float32))
        predicted_utility_mean.append(utility_mean)
        predicted_utility_std.append(utility_std)
    raw = np.asarray(feature_rows, dtype=np.float32)
    expected_width = sum(FEATURE_GROUPS.values())
    if raw.shape != (384, 8, expected_width) or not np.isfinite(raw).all():
        raise Round680FeatureError("feature tensor shape or finiteness differs")
    train = data["role"] == "train"
    if int(train.sum()) != 288:
        raise Round680FeatureError("training role state count differs")
    train_rows = raw[train].reshape(-1, expected_width).astype(np.float64)
    mean = train_rows.mean(axis=0)
    scale = train_rows.std(axis=0)
    constant = scale < 1e-8
    scale[constant] = 1.0
    normalized = ((raw.astype(np.float64) - mean) / scale).astype(np.float32)
    arrays = {
        "raw_features": raw,
        "normalized_features": normalized,
        "feature_mean": mean.astype(np.float32),
        "feature_scale": scale.astype(np.float32),
        "constant_feature_mask": constant,
        "utility_target": data["candidate_utilities"].astype(np.float32),
        "success_target": data["candidate_successes"].astype(np.bool_),
        "reward_target": data["candidate_rewards"].astype(np.float32),
        "predicted_utility_mean": np.asarray(predicted_utility_mean, dtype=np.float32),
        "predicted_utility_std": np.asarray(predicted_utility_std, dtype=np.float32),
        "role": data["role"],
        "task_index": data["task_index"],
        "episode_index": data["episode_index"],
        "episode_seed": data["episode_seed"],
        "step_index": data["step_index"],
    }
    manifest = {
        "schema": "worldmodel.round680.integrated-decision-head-features.v1",
        "round": 680,
        "status": "features_materialized_without_training",
        "source_manifest_id": source_manifest["manifest_id"],
        "source_tensor_sha256": source_manifest["tensor_sha256"],
        "source_verification_evidence_id": verification["evidence_id"],
        "state_count": raw.shape[0],
        "candidate_count": raw.shape[1],
        "feature_width": raw.shape[2],
        "feature_groups": FEATURE_GROUPS,
        "feature_slices": feature_slices(),
        "normalization_fit_role": "train_only",
        "normalization_fit_candidate_rows": int(train.sum()) * 8,
        "label_fields_forbidden_from_features": ["candidate_utilities", "candidate_rewards", "candidate_successes", "candidate_successor_states"],
        "frozen_dynamics_member_count": 3,
        "model_horizon": 1,
        "training_executed": False,
        "fresh_g4_roles_opened": False,
        "hardware_dispatch_count": 0,
    }
    return arrays, manifest


__all__ = ["FEATURE_GROUPS", "Round680FeatureError", "canonical_id", "feature_slices", "materialize", "sha256"]
