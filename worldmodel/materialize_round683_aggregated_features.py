from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from src.round678_comparison_providers import ComparisonRequest, TASKS
from src.round678_round676_adapter import FrozenRound676EnsembleAdapter
from src.round678_task_utility import prospective_task_utility
from src.round680_decision_features import FEATURE_GROUPS, feature_slices
from src.round680_decision_head import canonical_id, sha256


def new_raw_features(root: Path, data: dict[str, np.ndarray]) -> np.ndarray:
    adapter = FrozenRound676EnsembleAdapter(root); rows = []
    for index in range(len(data["state"])):
        task = str(data["task_id"][index])
        request = ComparisonRequest(data["state"][index], data["node_feature_mask"][index], data["edge_index"][index],
            data["edge_features"][index], task, 0, data["previous_action"][index], data["candidate_actions"][index],
            data["task_geometry"][index], data["task_geometry_mask"][index])
        successors = adapter.predict_members(request); member_utilities = prospective_task_utility(successors, request)
        successor_mean, successor_std = successors.mean(axis=0), successors.std(axis=0)
        utility_mean, utility_std = member_utilities.mean(axis=0), member_utilities.std(axis=0)
        one_hot = np.eye(3, dtype=np.float32)[TASKS.index(task)]
        rows.append(np.asarray([np.concatenate([data["state"][index].reshape(-1), data["edge_features"][index].reshape(-1),
            data["previous_action"][index], data["candidate_actions"][index, candidate], data["task_geometry"][index],
            data["task_geometry_mask"][index].astype(np.float32), one_hot, successor_mean[candidate].reshape(-1),
            successor_std[candidate].reshape(-1), np.asarray([utility_mean[candidate], utility_std[candidate]], dtype=np.float32)])
            for candidate in range(8)], dtype=np.float32))
    return np.asarray(rows, dtype=np.float32)


def main() -> None:
    root = Path(__file__).resolve().parent
    old_dir = root / "data/round680-decision-head-training"; new_dir = root / "data/round683-on-policy-counterfactuals"
    new_manifest = json.loads((new_dir / "manifest.json").read_text(encoding="utf-8"))
    new_verification = json.loads((new_dir / "verification.json").read_text(encoding="utf-8"))
    if new_verification.get("status") != "passed" or new_manifest.get("tensor_sha256") != sha256(new_dir / "counterfactuals.npz"):
        raise SystemExit("Round 683 dataset is not verified")
    with np.load(old_dir / "decision-head-features.npz", allow_pickle=False) as source:
        old = {key: source[key].copy() for key in source.files}
    with np.load(new_dir / "counterfactuals.npz", allow_pickle=False) as source:
        new = {key: source[key].copy() for key in source.files}
    old_train = old["role"] == "train"
    raw_old = old["raw_features"][old_train]; raw_new = new_raw_features(root, new)
    raw = np.concatenate([raw_old, raw_new]); roles = np.concatenate([old["role"][old_train], new["role"]])
    tasks = np.concatenate([old["task_index"][old_train], new["task_index"]])
    utilities = np.concatenate([old["utility_target"][old_train], new["candidate_utilities"]])
    successes = np.concatenate([old["success_target"][old_train], new["candidate_successes"]])
    source_round = np.concatenate([np.full(int(old_train.sum()), 680), np.full(len(new["state"]), 683)]).astype(np.int64)
    width = sum(FEATURE_GROUPS.values()); train = roles == "train"
    fit = raw[train].reshape(-1, width).astype(np.float64); mean, scale = fit.mean(axis=0), fit.std(axis=0)
    constant = scale < 1e-8; scale[constant] = 1.0
    normalized = ((raw.astype(np.float64) - mean) / scale).astype(np.float32)
    arrays = {"raw_features": raw, "normalized_features": normalized, "feature_mean": mean,
        "feature_scale": scale, "constant_feature_mask": constant, "utility_target": utilities.astype(np.float32),
        "success_target": successes.astype(np.bool_), "role": roles, "task_index": tasks.astype(np.int64), "source_round": source_round}
    output = root / "data/round683-aggregated-decision-features"; output.mkdir(parents=True, exist_ok=True)
    tensor_path = output / "features.npz"; np.savez_compressed(tensor_path, **arrays)
    manifest = {"schema": "worldmodel.round683.aggregated-decision-features.v1", "round": 683,
        "status": "features_materialized_without_training", "state_count": len(raw), "old_train_state_count": int(old_train.sum()),
        "on_policy_state_count": len(new["state"]), "training_state_count": int(train.sum()), "candidate_count": 8,
        "feature_width": width, "feature_groups": FEATURE_GROUPS, "feature_slices": feature_slices(),
        "normalization_fit_role": "combined_training_only", "normalization_fit_candidate_rows": int(train.sum()) * 8,
        "round683_source_manifest_id": new_manifest["manifest_id"], "round683_verification_evidence_id": new_verification["evidence_id"],
        "round682_data_used": False, "round684_seeds_opened": False, "label_fields_forbidden_from_features": ["candidate_utilities", "candidate_successes", "candidate_successor_states"],
        "hardware_dispatch_count": 0}
    manifest["tensor_sha256"] = sha256(tensor_path); manifest["manifest_id"] = canonical_id(manifest)
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__": main()
