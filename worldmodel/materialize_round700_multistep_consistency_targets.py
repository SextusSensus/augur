from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from materialize_round683_aggregated_features import new_raw_features
from src.round678_comparison_providers import ComparisonRequest, TASKS
from src.round678_fresh_simulator_collector import EDGE_INDEX, edge_features
from src.round678_task_utility import prospective_task_utility
from src.round678_round676_adapter import FrozenRound676EnsembleAdapter
from src.round680_decision_head import canonical_id, sha256
from src.round695_arbitrated_feature_builder import Round695ArbitratedFeatureBuilder


def raw_feature_set(adapter: FrozenRound676EnsembleAdapter, request: ComparisonRequest) -> np.ndarray:
    predicted = adapter.predict_members(request); utilities = prospective_task_utility(predicted, request)
    mean, std = predicted.mean(0), predicted.std(0); utility_mean, utility_std = utilities.mean(0), utilities.std(0); one_hot = np.eye(3, dtype=np.float32)[TASKS.index(request.task_id)]
    return np.asarray([np.concatenate([request.state.reshape(-1), request.edge_features.reshape(-1), request.previous_action, request.candidate_actions[index], request.task_geometry, request.task_geometry_mask.astype(np.float32), one_hot, mean[index].reshape(-1), std[index].reshape(-1), np.asarray([utility_mean[index], utility_std[index]], dtype=np.float32)]) for index in range(8)], dtype=np.float32)


def main() -> None:
    root = Path(__file__).resolve().parent; source_dir = root / "data/round691-direct-planner-training-counterfactuals"
    manifest = json.loads((source_dir / "manifest.json").read_text()); verification = json.loads((source_dir / "verification.json").read_text())
    if manifest.get("manifest_id") != "eebeb20f3c5efe436dced511fa5239b60a92ac71c93dd353ba0bfbdaa0a0e96f" or verification.get("status") != "passed": raise SystemExit("Round700 source differs")
    with np.load(source_dir / "counterfactuals.npz", allow_pickle=False) as source: data = {key: source[key].copy() for key in source.files}
    if not np.all(data["role"] == "train"): raise SystemExit("nontraining role entered Round700")
    raw = new_raw_features(root, data); builder = Round695ArbitratedFeatureBuilder(root); adapter = FrozenRound676EnsembleAdapter(root); rows = []; maximum_adjacency_error = 0.0
    index_by_key = {(int(data["task_index"][index]), int(data["episode_index"][index]), int(data["step_index"][index])): index for index in range(len(data["state"]))}
    for task_index in range(3):
        for episode_index in range(24):
            for step in range(7):
                first_index = index_by_key[(task_index, episode_index, step)]; second_index = index_by_key[(task_index, episode_index, step + 1)]; selected_first = int(data["exploration_index"][first_index]); selected_second = int(data["exploration_index"][second_index]); true_first = data["candidate_successor_states"][first_index, selected_first]; adjacency_error = float(np.max(np.abs(true_first - data["state"][second_index]))); maximum_adjacency_error = max(maximum_adjacency_error, adjacency_error)
                if adjacency_error > 1e-5: raise SystemExit("Round700 adjacent causal state differs")
                _, first_members, _, _ = builder.transform(raw[first_index], data["node_feature_mask"][first_index]); predicted_first = first_members.mean(0)[selected_first].astype(np.float32); action_first = data["candidate_actions"][first_index, selected_first].astype(np.float32); action_second = data["candidate_actions"][second_index, selected_second].astype(np.float32); repeated_second = np.repeat(action_second[None, :], 8, axis=0)
                request = ComparisonRequest(predicted_first, data["node_feature_mask"][first_index], EDGE_INDEX.copy(), edge_features(predicted_first), str(data["task_id"][first_index]), 0, action_first, repeated_second, data["task_geometry"][first_index], data["task_geometry_mask"][first_index]); second_raw = raw_feature_set(adapter, request); _, terminal_members, terminal_utilities, _ = builder.transform(second_raw, request.node_feature_mask); recursive_terminal = terminal_members.mean(0)[0].astype(np.float32); recursive_utility = float(terminal_utilities.mean(0)[0]); true_terminal = data["candidate_successor_states"][second_index, selected_second].astype(np.float32); true_utility = float(data["candidate_utilities"][second_index, selected_second])
                rows.append({"state": data["state"][first_index], "node_feature_mask": data["node_feature_mask"][first_index], "edge_features": data["edge_features"][first_index], "action_first": action_first, "action_second": action_second, "task_geometry": data["task_geometry"][first_index], "task_geometry_mask": data["task_geometry_mask"][first_index], "task_index": task_index, "task_one_hot": np.eye(3, dtype=np.float32)[task_index], "recursive_terminal": recursive_terminal, "true_terminal": true_terminal, "residual_target": true_terminal - recursive_terminal, "recursive_utility": recursive_utility, "true_utility": true_utility, "episode_index": episode_index, "episode_seed": int(data["episode_seed"][first_index]), "step_index": step, "source_first_index": first_index, "source_second_index": second_index})
    keys = ("state", "node_feature_mask", "edge_features", "action_first", "action_second", "task_geometry", "task_geometry_mask", "task_index", "task_one_hot", "recursive_terminal", "true_terminal", "residual_target", "recursive_utility", "true_utility", "episode_index", "episode_seed", "step_index", "source_first_index", "source_second_index"); arrays = {key: np.asarray([row[key] for row in rows]) for key in keys}
    output = root / "data/round700-multistep-consistency-targets"; output.mkdir(parents=True, exist_ok=True); tensor_path = output / "targets.npz"; np.savez_compressed(tensor_path, **arrays)
    target_manifest = {"schema": "worldmodel.round700.multistep-consistency-targets.v1", "round": 700, "status": "training_targets_complete", "source_manifest_id": manifest["manifest_id"], "source_verification_evidence_id": verification["evidence_id"], "base_model_artifact_id": builder.artifact_id, "episode_count": 72, "sequence_count": len(rows), "transitions_per_sequence": 2, "maximum_adjacency_error": maximum_adjacency_error, "all_source_roles_training": True, "prior_evaluation_records_used": False, "round684_seeds_opened": False, "hardware_dispatch_count": 0, "preregistration_sha256": sha256(root / "specs/round700_multistep_consistency_preregistration.json")}; target_manifest["tensor_sha256"] = sha256(tensor_path); target_manifest["manifest_id"] = canonical_id(target_manifest); (output / "manifest.json").write_text(json.dumps(target_manifest, indent=2) + "\n"); print(json.dumps(target_manifest, indent=2))


if __name__ == "__main__": main()
