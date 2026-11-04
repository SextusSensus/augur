from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from evaluate_round693_graph_dynamics import permutation_error, ranking_metrics
from materialize_round683_aggregated_features import new_raw_features
from src.round678_comparison_providers import TASKS
from src.round680_decision_head import canonical_id, sha256
from src.round691_corrected_feature_builder import Round691CorrectedFeatureBuilder
from src.round693_graph_corrected_feature_builder import Round693GraphCorrectedFeatureBuilder
from src.round695_arbitrated_feature_builder import Round695ArbitratedFeatureBuilder


METRICS = ("masked_state_mae", "epsilon_optimal_rate", "mean_oracle_regret")


def metrics(states, utilities, truth_states, truth_utilities, masks):
    expanded = np.broadcast_to(masks[:, None, :, :], truth_states.shape)
    return {"masked_state_mae": float(np.mean(np.abs(states - truth_states)[expanded])), **ranking_metrics(utilities, truth_utilities)}


def main() -> None:
    root = Path(__file__).resolve().parent; directory = root / "data/round695-physics-arbitration-evaluation"
    manifest = json.loads((directory / "manifest.json").read_text())
    if manifest.get("status") != "evaluation_collection_complete_models_unopened": raise SystemExit("Round695 collection is not sealed")
    with np.load(directory / "evaluation-transitions.npz", allow_pickle=False) as source: data = {key: source[key].copy() for key in source.files}
    raw = new_raw_features(root, data); flat_builder = Round691CorrectedFeatureBuilder(root); arbitrated_builder = Round695ArbitratedFeatureBuilder(root)
    flat_states, flat_utilities, arbitrated_states, arbitrated_utilities, graph_weights = [], [], [], [], []
    for index in range(len(raw)):
        _, fs, fu = flat_builder.transform(raw[index]); _, ars, aru, weights = arbitrated_builder.transform(raw[index], data["node_feature_mask"][index])
        flat_states.append(fs); flat_utilities.append(fu); arbitrated_states.append(ars); arbitrated_utilities.append(aru); graph_weights.append(weights)
    flat_member_states = np.asarray(flat_states, dtype=np.float32).transpose(1, 0, 2, 3, 4); flat_member_utilities = np.asarray(flat_utilities, dtype=np.float32).transpose(1, 0, 2)
    arbitrated_member_states = np.asarray(arbitrated_states, dtype=np.float32).transpose(1, 0, 2, 3, 4); arbitrated_member_utilities = np.asarray(arbitrated_utilities, dtype=np.float32).transpose(1, 0, 2); graph_weights = np.asarray(graph_weights, dtype=np.float32).transpose(1, 0, 2, 3)
    truth_states = data["candidate_successor_states"].astype(np.float32); truth_utilities = data["candidate_utilities"].astype(np.float32); masks = data["node_feature_mask"].astype(bool)
    systems = {"flat": (flat_member_states.mean(0), flat_member_utilities.mean(0)), "arbitrated": (arbitrated_member_states.mean(0), arbitrated_member_utilities.mean(0))}
    overall = {name: metrics(states, utilities, truth_states, truth_utilities, masks) for name, (states, utilities) in systems.items()}; per_task = {}; counts = {}
    for task_index, task in enumerate(TASKS):
        selected = data["task_index"] == task_index; per_task[task] = {name: metrics(states[selected], utilities[selected], truth_states[selected], truth_utilities[selected], masks[selected]) for name, (states, utilities) in systems.items()}
        counts[task] = sum(per_task[task]["arbitrated"][metric] > per_task[task]["flat"][metric] if metric == "epsilon_optimal_rate" else per_task[task]["arbitrated"][metric] < per_task[task]["flat"][metric] for metric in METRICS)
    maximum_permutation_error = permutation_error(Round693GraphCorrectedFeatureBuilder(root)); finite = all(np.isfinite(value).all() for value in (flat_member_states, flat_member_utilities, arbitrated_member_states, arbitrated_member_utilities, graph_weights))
    gates = {"overall_state_mae": overall["arbitrated"]["masked_state_mae"] < overall["flat"]["masked_state_mae"], "overall_epsilon_optimal_rate": overall["arbitrated"]["epsilon_optimal_rate"] > overall["flat"]["epsilon_optimal_rate"], "overall_mean_regret": overall["arbitrated"]["mean_oracle_regret"] < overall["flat"]["mean_oracle_regret"], "every_task_improves_two_of_three": all(value >= 2 for value in counts.values()), "all_outputs_finite": finite, "normalized_graph_core_permutation": maximum_permutation_error <= 1e-5}
    prediction_path = directory / "evaluation-predictions.npz"; np.savez_compressed(prediction_path, task_index=data["task_index"], node_feature_mask=data["node_feature_mask"], true_successor=truth_states, true_utility=truth_utilities, flat_member_successor=flat_member_states, flat_member_utility=flat_member_utilities, arbitrated_member_successor=arbitrated_member_states, arbitrated_member_utility=arbitrated_member_utilities, graph_weights=graph_weights)
    accepted = all(gates.values()); result = {"schema": "worldmodel.round695.physics-arbitration-evaluation-result.v1", "round": 695, "status": "accepted_for_round696_closed_loop" if accepted else "rejected_no_closed_loop", "evaluation_manifest_id": manifest["manifest_id"], "preregistration_sha256": sha256(root / "specs/round695_physics_arbitration_preregistration.json"), "flat_training_result_id": flat_builder.artifact_id, "arbitration_training_result_id": arbitrated_builder.artifact_id, "state_count": len(raw), "candidate_transition_count": len(raw) * 8, "overall": overall, "per_task": per_task, "task_improvement_counts": counts, "graph_weight_summary": {"mean": float(graph_weights.mean()), "minimum": float(graph_weights.min()), "maximum": float(graph_weights.max()), "per_task_mean": {task: float(graph_weights[:, data["task_index"] == task_index].mean()) for task_index, task in enumerate(TASKS)}}, "maximum_permutation_error": maximum_permutation_error, "gates": {key: bool(value) for key, value in gates.items()}, "gates_passed": sum(gates.values()), "gates_total": len(gates), "prediction_tensor_sha256": sha256(prediction_path), "evaluation_data_used_for_training": False, "round684_access_count": 0, "round694_access_count": 0, "round696_access_count": 0, "hardware_dispatch_count": 0}; result["result_id"] = canonical_id(result); (directory / "evaluation-result.json").write_text(json.dumps(result, indent=2) + "\n"); print(json.dumps(result, indent=2))


if __name__ == "__main__": main()
