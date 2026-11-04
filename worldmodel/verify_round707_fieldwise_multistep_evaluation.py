from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from evaluate_round700_multistep_consistency import metrics
from src.round678_comparison_providers import TASKS
from src.round680_decision_head import canonical_id, sha256


def close(a, b):
    return abs(float(a) - float(b)) <= 1e-12


def main() -> None:
    root = Path(__file__).resolve().parent
    directory = root / "data/round707-disjoint-sequence-evaluation"
    manifest = json.loads((directory / "manifest.json").read_text())
    result = json.loads((directory / "evaluation-result.json").read_text())
    training = json.loads((root / "build-round707-fieldwise-shrinkage-training/training-result.json").read_text())
    prediction_path = directory / "evaluation-predictions.npz"
    with np.load(prediction_path, allow_pickle=False) as source:
        arrays = {key: source[key].copy() for key in source.files}

    systems = {
        "recursive": (arrays["recursive_terminal"], arrays["recursive_utility"]),
        "corrected": (arrays["corrected_member_terminal"].mean(0), arrays["corrected_member_utility"].mean(0)),
    }
    overall = {
        key: metrics(states, utilities, arrays["true_terminal"], arrays["true_utility"], arrays["node_feature_mask"])
        for key, (states, utilities) in systems.items()
    }
    per_task = {}
    counts = {}
    names = ("masked_terminal_state_mae", "absolute_terminal_utility_error", "actor_quaternion_geodesic_error")
    for task_index, task in enumerate(TASKS):
        selected = arrays["task_index"] == task_index
        per_task[task] = {
            key: metrics(states[selected], utilities[selected], arrays["true_terminal"][selected], arrays["true_utility"][selected], arrays["node_feature_mask"][selected])
            for key, (states, utilities) in systems.items()
        }
        counts[task] = sum(per_task[task]["corrected"][name] < per_task[task]["recursive"][name] for name in names)
    gates = {
        "overall_state_mae": overall["corrected"][names[0]] < overall["recursive"][names[0]],
        "overall_utility_error": overall["corrected"][names[1]] < overall["recursive"][names[1]],
        "overall_quaternion_error": overall["corrected"][names[2]] < overall["recursive"][names[2]],
        "each_task_improves_two_of_three": all(value >= 2 for value in counts.values()),
        "finite": all(np.isfinite(value).all() for value in arrays.values()),
    }
    metric_match = all(close(result["overall"][system][name], overall[system][name]) for system in systems for name in names)
    metric_match = metric_match and all(close(result["per_task"][task][system][name], per_task[task][system][name]) for task in TASKS for system in systems for name in names)
    with np.load(directory / "evaluation-episodes.npz", allow_pickle=False) as source:
        seeds = set(map(int, np.unique(source["episode_seed"])))
    expected = {*range(707500, 707512), *range(717500, 717512), *range(727500, 727512)}
    accepted = all(gates.values())
    checks = {
        "collection_identity": manifest.get("manifest_id") == canonical_id({k: v for k, v in manifest.items() if k != "manifest_id"}),
        "collection_tensor": manifest.get("tensor_sha256") == sha256(directory / "evaluation-episodes.npz"),
        "seed_inventory": seeds == expected,
        "collection_inventory": manifest.get("episode_count") == 36 and manifest.get("state_count") == 288 and manifest.get("sequence_count") == 252,
        "replay_exact": manifest.get("maximum_reset_error") == manifest.get("maximum_live_restore_error") == manifest.get("maximum_live_branch_error") == 0,
        "result_identity": result.get("result_id") == canonical_id({k: v for k, v in result.items() if k != "result_id"}),
        "prediction_identity": result.get("prediction_tensor_sha256") == sha256(prediction_path),
        "artifact_bindings": result.get("evaluation_manifest_id") == manifest["manifest_id"] and result.get("training_result_id") == training["result_id"],
        "metric_freeze": result.get("metric_freeze_sha256") == manifest.get("metric_freeze_sha256") == sha256(root / "specs/round707_fieldwise_evaluation_metric_freeze.json"),
        "metrics_recomputed": metric_match,
        "improvements_recomputed": result.get("task_improvement_counts") == counts,
        "gates_recomputed": result.get("gates") == {k: bool(v) for k, v in gates.items()} and result.get("gates_passed") == sum(gates.values()) and result.get("gates_total") == len(gates),
        "verdict_consistent": result.get("status") == ("accepted_for_round708_closed_loop" if accepted else "rejected_no_closed_loop"),
        "firewall": manifest.get("evaluation_data_for_training") is False and result.get("evaluation_data_used_for_training") is False and manifest.get("round684_seeds_opened") is False and result.get("round684_access_count") == result.get("next_closed_loop_access_count") == 0,
        "no_hardware": manifest.get("hardware_dispatch_count") == result.get("hardware_dispatch_count") == 0,
    }
    checks = {key: bool(value) for key, value in checks.items()}
    evidence = {
        "schema": "worldmodel.round707.fieldwise-multistep-evaluation-verification.v1",
        "round": 707,
        "status": "passed" if all(checks.values()) else "failed",
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "evaluation_result_id": result["result_id"],
        "round708_closed_loop_authorized": all(checks.values()) and accepted,
        "round684_seeds_opened": False,
        "hardware_dispatch_count": 0,
    }
    evidence["evidence_id"] = canonical_id(evidence)
    (directory / "evaluation-verification.json").write_text(json.dumps(evidence, indent=2) + "\n")
    print(json.dumps(evidence, indent=2))
    if not all(checks.values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
