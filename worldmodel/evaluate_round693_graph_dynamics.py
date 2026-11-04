from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch

from materialize_round683_aggregated_features import new_raw_features
from src.round678_comparison_providers import TASKS
from src.round678_fresh_simulator_collector import EDGE_INDEX
from src.round680_decision_head import canonical_id, sha256
from src.round691_corrected_feature_builder import Round691CorrectedFeatureBuilder
from src.round693_graph_corrected_feature_builder import Round693GraphCorrectedFeatureBuilder


METRICS = ("masked_state_mae", "epsilon_optimal_rate", "mean_oracle_regret")


def ranking_metrics(scores: np.ndarray, truth: np.ndarray) -> dict[str, float]:
    selected = np.argmax(scores, axis=1)
    regret = truth.max(axis=1) - truth[np.arange(len(truth)), selected]
    return {
        "epsilon_optimal_rate": float(np.mean(regret <= 0.005)),
        "mean_oracle_regret": float(np.mean(regret)),
        "maximum_oracle_regret": float(np.max(regret)),
    }


def system_metrics(states, utilities, truth_states, truth_utilities, masks):
    expanded_mask = np.broadcast_to(masks[:, None, :, :], truth_states.shape)
    return {
        "masked_state_mae": float(np.mean(np.abs(states - truth_states)[expanded_mask])),
        **ranking_metrics(utilities, truth_utilities),
    }


def permutation_error(builder: Round693GraphCorrectedFeatureBuilder) -> float:
    """Test the shared graph network in normalized coordinates, independent of node-role data statistics."""
    generator = torch.Generator().manual_seed(693777)
    node = torch.randn(32, 4, 31, generator=generator)
    mask = torch.ones_like(node)
    edge = torch.randn(32, 12, 6, generator=generator)
    action = torch.randn(32, 8, generator=generator)
    goal = torch.randn(32, 6, generator=generator)
    task = torch.eye(3)[torch.arange(32) % 3]
    permutation = np.asarray([2, 0, 3, 1], dtype=np.int64)
    lookup = {(int(s), int(t)): i for i, (s, t) in enumerate(EDGE_INDEX.T)}
    remap = np.asarray([lookup[(int(permutation[s]), int(permutation[t]))] for s, t in EDGE_INDEX.T])
    maximum = 0.0
    with torch.inference_mode():
        for model, _ in builder.members:
            original = model(node, mask, edge, action, goal, task)
            permuted = model(node[:, permutation], mask[:, permutation], edge[:, remap], action, goal, task)
            maximum = max(maximum, float(torch.max(torch.abs(permuted - original[:, permutation])).item()))
    return maximum


def main() -> None:
    root = Path(__file__).resolve().parent
    data_dir = root / "data/round693-graph-dynamics-evaluation"
    manifest = json.loads((data_dir / "manifest.json").read_text())
    metric_freeze = root / "specs/round693_graph_evaluation_metric_freeze.json"
    if manifest.get("status") != "evaluation_collection_complete_models_unopened":
        raise SystemExit("Round693 evaluation collection is not sealed")
    with np.load(data_dir / "evaluation-transitions.npz", allow_pickle=False) as source:
        data = {key: source[key].copy() for key in source.files}
    raw = new_raw_features(root, data)
    flat_builder = Round691CorrectedFeatureBuilder(root)
    graph_builder = Round693GraphCorrectedFeatureBuilder(root)
    flat_states, flat_utilities, graph_states, graph_utilities = [], [], [], []
    for index in range(len(raw)):
        _, fs, fu = flat_builder.transform(raw[index])
        _, gs, gu = graph_builder.transform(raw[index], data["node_feature_mask"][index])
        flat_states.append(fs)
        flat_utilities.append(fu)
        graph_states.append(gs)
        graph_utilities.append(gu)
    flat_member_states = np.asarray(flat_states, dtype=np.float32).transpose(1, 0, 2, 3, 4)
    flat_member_utilities = np.asarray(flat_utilities, dtype=np.float32).transpose(1, 0, 2)
    graph_member_states = np.asarray(graph_states, dtype=np.float32).transpose(1, 0, 2, 3, 4)
    graph_member_utilities = np.asarray(graph_utilities, dtype=np.float32).transpose(1, 0, 2)
    truth_states = data["candidate_successor_states"].astype(np.float32)
    truth_utilities = data["candidate_utilities"].astype(np.float32)
    masks = data["node_feature_mask"].astype(bool)
    systems = {
        "flat": (flat_member_states.mean(0), flat_member_utilities.mean(0)),
        "graph": (graph_member_states.mean(0), graph_member_utilities.mean(0)),
    }
    overall = {name: system_metrics(s, u, truth_states, truth_utilities, masks) for name, (s, u) in systems.items()}
    per_task = {}
    improvement_counts = {}
    for task_index, task in enumerate(TASKS):
        selected = data["task_index"] == task_index
        per_task[task] = {
            name: system_metrics(s[selected], u[selected], truth_states[selected], truth_utilities[selected], masks[selected])
            for name, (s, u) in systems.items()
        }
        improvement_counts[task] = sum(
            per_task[task]["graph"][metric] > per_task[task]["flat"][metric]
            if metric == "epsilon_optimal_rate"
            else per_task[task]["graph"][metric] < per_task[task]["flat"][metric]
            for metric in METRICS
        )
    maximum_permutation_error = permutation_error(graph_builder)
    finite = all(np.isfinite(array).all() for array in (
        flat_member_states, flat_member_utilities, graph_member_states, graph_member_utilities
    ))
    gates = {
        "overall_state_mae": overall["graph"]["masked_state_mae"] < overall["flat"]["masked_state_mae"],
        "overall_epsilon_optimal_rate": overall["graph"]["epsilon_optimal_rate"] > overall["flat"]["epsilon_optimal_rate"],
        "overall_mean_regret": overall["graph"]["mean_oracle_regret"] < overall["flat"]["mean_oracle_regret"],
        "every_task_improves_two_of_three": all(value >= 2 for value in improvement_counts.values()),
        "all_outputs_finite": finite,
        "permutation_equivariance": maximum_permutation_error <= 1e-6,
    }
    prediction_path = data_dir / "evaluation-predictions.npz"
    np.savez_compressed(
        prediction_path,
        task_index=data["task_index"],
        node_feature_mask=data["node_feature_mask"],
        true_successor=truth_states,
        true_utility=truth_utilities,
        flat_member_successor=flat_member_states,
        flat_member_utility=flat_member_utilities,
        graph_member_successor=graph_member_states,
        graph_member_utility=graph_member_utilities,
    )
    accepted = all(gates.values())
    result = {
        "schema": "worldmodel.round693.graph-dynamics-evaluation-result.v1",
        "round": 693,
        "status": "accepted_for_round694_integration" if accepted else "rejected_no_integration",
        "evaluation_manifest_id": manifest["manifest_id"],
        "metric_freeze_sha256": sha256(metric_freeze),
        "flat_training_result_id": flat_builder.artifact_id,
        "graph_training_result_id": graph_builder.artifact_id,
        "state_count": len(raw),
        "candidate_transition_count": len(raw) * 8,
        "overall": overall,
        "per_task": per_task,
        "task_improvement_counts": improvement_counts,
        "maximum_permutation_error": maximum_permutation_error,
        "gates": {key: bool(value) for key, value in gates.items()},
        "gates_passed": sum(gates.values()),
        "gates_total": len(gates),
        "prediction_tensor_sha256": sha256(prediction_path),
        "evaluation_data_used_for_training": False,
        "round684_access_count": 0,
        "round694_access_count": 0,
        "hardware_dispatch_count": 0,
    }
    result["result_id"] = canonical_id(result)
    (data_dir / "evaluation-result.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
