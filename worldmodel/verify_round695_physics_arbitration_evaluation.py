from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from evaluate_round693_graph_dynamics import permutation_error, ranking_metrics
from src.round678_comparison_providers import TASKS
from src.round680_decision_head import canonical_id, sha256
from src.round693_graph_corrected_feature_builder import Round693GraphCorrectedFeatureBuilder


METRICS = ("masked_state_mae", "epsilon_optimal_rate", "mean_oracle_regret")


def metrics(states, utilities, truth_states, truth_utilities, masks):
    expanded = np.broadcast_to(masks[:, None, :, :], truth_states.shape)
    return {"masked_state_mae": float(np.mean(np.abs(states - truth_states)[expanded])), **ranking_metrics(utilities, truth_utilities)}


def close(left, right): return abs(float(left) - float(right)) <= 1e-12


def main() -> None:
    root = Path(__file__).resolve().parent; directory = root / "data/round695-physics-arbitration-evaluation"
    manifest = json.loads((directory / "manifest.json").read_text()); result = json.loads((directory / "evaluation-result.json").read_text()); flat_training = json.loads((root / "build-round691-aggregated-residual-training/training-result.json").read_text()); arbitration_training = json.loads((root / "build-round695-physics-arbitration-training/training-result.json").read_text())
    prediction_path = directory / "evaluation-predictions.npz"
    with np.load(prediction_path, allow_pickle=False) as source: arrays = {key: source[key].copy() for key in source.files}
    systems = {"flat": (arrays["flat_member_successor"].mean(0), arrays["flat_member_utility"].mean(0)), "arbitrated": (arrays["arbitrated_member_successor"].mean(0), arrays["arbitrated_member_utility"].mean(0))}; truth_states = arrays["true_successor"]; truth_utilities = arrays["true_utility"]; masks = arrays["node_feature_mask"].astype(bool)
    overall = {name: metrics(states, utilities, truth_states, truth_utilities, masks) for name, (states, utilities) in systems.items()}; per_task = {}; counts = {}
    for task_index, task in enumerate(TASKS):
        selected = arrays["task_index"] == task_index; per_task[task] = {name: metrics(states[selected], utilities[selected], truth_states[selected], truth_utilities[selected], masks[selected]) for name, (states, utilities) in systems.items()}; counts[task] = sum(per_task[task]["arbitrated"][metric] > per_task[task]["flat"][metric] if metric == "epsilon_optimal_rate" else per_task[task]["arbitrated"][metric] < per_task[task]["flat"][metric] for metric in METRICS)
    permutation = permutation_error(Round693GraphCorrectedFeatureBuilder(root)); gates = {"overall_state_mae": overall["arbitrated"]["masked_state_mae"] < overall["flat"]["masked_state_mae"], "overall_epsilon_optimal_rate": overall["arbitrated"]["epsilon_optimal_rate"] > overall["flat"]["epsilon_optimal_rate"], "overall_mean_regret": overall["arbitrated"]["mean_oracle_regret"] < overall["flat"]["mean_oracle_regret"], "every_task_improves_two_of_three": all(value >= 2 for value in counts.values()), "all_outputs_finite": all(np.isfinite(value).all() for value in arrays.values()), "normalized_graph_core_permutation": permutation <= 1e-5}; accepted = all(gates.values())
    metric_match = all(close(result["overall"][name][metric], overall[name][metric]) for name in systems for metric in overall[name]) and all(close(result["per_task"][task][name][metric], per_task[task][name][metric]) for task in TASKS for name in systems for metric in per_task[task][name])
    with np.load(directory / "evaluation-transitions.npz", allow_pickle=False) as source: seeds = set(map(int, np.unique(source["episode_seed"])))
    expected = {*(695500 + index for index in range(12)), *(705500 + index for index in range(12)), *(715500 + index for index in range(12))}
    checks = {"collection_identity": manifest.get("manifest_id") == canonical_id({key: value for key, value in manifest.items() if key != "manifest_id"}), "collection_tensor_identity": manifest.get("tensor_sha256") == sha256(directory / "evaluation-transitions.npz"), "collection_inventory": manifest.get("episode_count") == 36 and manifest.get("state_count") == 288 and manifest.get("candidate_transition_count") == 2304, "seed_inventory": seeds == expected, "replay_exact": manifest.get("maximum_reset_error") == manifest.get("maximum_live_restore_error") == manifest.get("maximum_live_branch_error") == 0, "result_identity": result.get("result_id") == canonical_id({key: value for key, value in result.items() if key != "result_id"}), "prediction_identity": result.get("prediction_tensor_sha256") == sha256(prediction_path), "artifact_bindings": result.get("evaluation_manifest_id") == manifest["manifest_id"] and result.get("flat_training_result_id") == flat_training["result_id"] and result.get("arbitration_training_result_id") == arbitration_training["result_id"], "preregistration_binding": result.get("preregistration_sha256") == manifest.get("preregistration_sha256") == sha256(root / "specs/round695_physics_arbitration_preregistration.json"), "metrics_recomputed": metric_match, "improvements_recomputed": result.get("task_improvement_counts") == counts, "gates_recomputed": result.get("gates") == {key: bool(value) for key, value in gates.items()} and result.get("gates_passed") == sum(gates.values()) and result.get("gates_total") == len(gates), "verdict_consistent": result.get("status") == ("accepted_for_round696_closed_loop" if accepted else "rejected_no_closed_loop"), "firewall": manifest.get("evaluation_data_for_training") is False and result.get("evaluation_data_used_for_training") is False and manifest.get("round684_or_694_or_696_seeds_opened") is False and result.get("round684_access_count") == result.get("round694_access_count") == result.get("round696_access_count") == 0, "no_hardware": manifest.get("hardware_dispatch_count") == result.get("hardware_dispatch_count") == 0}; checks = {key: bool(value) for key, value in checks.items()}
    evidence = {"schema": "worldmodel.round695.physics-arbitration-evaluation-verification.v1", "round": 695, "status": "passed" if all(checks.values()) else "failed", "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks, "evaluation_result_id": result["result_id"], "round696_closed_loop_authorized": all(checks.values()) and accepted, "round684_seeds_opened": False, "hardware_dispatch_count": 0}; evidence["evidence_id"] = canonical_id(evidence); (directory / "evaluation-verification.json").write_text(json.dumps(evidence, indent=2) + "\n"); print(json.dumps(evidence, indent=2));
    if not all(checks.values()): raise SystemExit(1)


if __name__ == "__main__": main()
