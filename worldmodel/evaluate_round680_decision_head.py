from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch

from src.round680_decision_head import SharedDecisionValueHead, canonical_id, sha256


def main() -> None:
    root = Path(__file__).resolve().parent
    feature_dir = root / "data/round680-decision-head-training"
    training_dir = root / "build-round680-decision-head-training"
    evaluation_dir = root / "build-round680-decision-head-evaluation"
    evaluation_dir.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((feature_dir / "manifest.json").read_text(encoding="utf-8"))
    feature_verification = json.loads((feature_dir / "verification.json").read_text(encoding="utf-8"))
    training = json.loads((training_dir / "training-result.json").read_text(encoding="utf-8"))
    training_verification = json.loads((training_dir / "training-verification.json").read_text(encoding="utf-8"))
    if feature_verification.get("status") != "passed" or training_verification.get("status") != "passed": raise SystemExit("verified prerequisites differ")
    tensor_path = feature_dir / "decision-head-features.npz"
    if manifest.get("tensor_sha256") != sha256(tensor_path): raise SystemExit("feature tensor differs")
    with np.load(tensor_path, allow_pickle=False) as source:
        features = source["normalized_features"].copy(); targets = source["utility_target"].copy()
        roles = source["role"].copy(); tasks = source["task_index"].copy()
    x = torch.from_numpy(features)
    member_predictions = []
    permutation_errors = []
    reverse = np.arange(7, -1, -1)
    for row in training["runs"]:
        checkpoint = torch.load(root / row["checkpoint_path"], map_location="cpu", weights_only=False)
        model = SharedDecisionValueHead(); model.load_state_dict(checkpoint["model_state_dict"], strict=True); model.eval()
        means = checkpoint["utility_mean"].numpy(); scales = checkpoint["utility_scale"].numpy()
        with torch.inference_mode():
            normalized = model(x).numpy()
            reversed_prediction = model(x[:, reverse, :]).numpy()
        permutation_errors.append(float(np.max(np.abs(reversed_prediction - normalized[:, reverse]))))
        member_predictions.append(normalized * scales[tasks, None] + means[tasks, None])
    predictions = np.asarray(member_predictions, dtype=np.float64)
    mean = predictions.mean(axis=0); std = predictions.std(axis=0)
    calibration_mask = roles == "calibration"
    residual = targets[calibration_mask] - mean[calibration_mask]
    base_variance = std[calibration_mask] ** 2 + 1e-6
    temperature = float(np.clip(np.sqrt(np.mean(residual ** 2 / base_variance)), 0.1, 100.0))
    calibration = {
        "schema": "worldmodel.round680.decision-head-calibration.v1", "round": 680,
        "status": "calibration_complete_development_test_unopened", "training_result_id": training["result_id"],
        "calibration_state_count": int(calibration_mask.sum()), "calibration_candidate_count": int(calibration_mask.sum()) * 8,
        "ensemble_standard_deviation_temperature": temperature, "robust_penalty": 0.25,
        "development_test_access_count": 0, "fresh_g4_access_count": 0,
    }
    calibration["calibration_id"] = canonical_id(calibration)
    (evaluation_dir / "calibration.json").write_text(json.dumps(calibration, indent=2) + "\n", encoding="utf-8")

    test_mask = roles == "development_test"
    robust = mean[test_mask] - 0.25 * temperature * std[test_mask]
    selected = np.argmax(robust, axis=1)
    truth = targets[test_mask].astype(np.float64)
    chosen = truth[np.arange(len(truth)), selected]
    oracle = truth.max(axis=1)
    regret = oracle - chosen
    advantage = chosen - truth.mean(axis=1)
    test_tasks = tasks[test_mask]
    per_task = {}
    for task in range(3):
        mask = test_tasks == task
        per_task[str(task)] = {
            "state_count": int(mask.sum()),
            "epsilon_optimal_rate": float(np.mean(regret[mask] <= 0.005)),
            "mean_oracle_regret": float(np.mean(regret[mask])),
            "mean_selected_true_advantage": float(np.mean(advantage[mask])),
            "distinct_selected_action_count": int(len(set(selected[mask].tolist()))),
        }
    gates = {
        "epsilon_optimal_rate_at_least_0_95": float(np.mean(regret <= 0.005)) >= 0.95,
        "mean_selected_true_advantage_positive": float(np.mean(advantage)) > 0.0,
        "per_task_mean_regret_at_most_0_005": all(row["mean_oracle_regret"] <= 0.005 for row in per_task.values()),
        "all_tasks_nonconstant": all(row["distinct_selected_action_count"] > 1 for row in per_task.values()),
        "finite_outputs": bool(np.isfinite(predictions).all() and np.isfinite(robust).all()),
        "candidate_permutation_consistent": max(permutation_errors) <= 1e-6,
    }
    gates = {key: bool(value) for key, value in gates.items()}
    result = {
        "schema": "worldmodel.round680.decision-head-development-test-result.v1", "round": 680,
        "status": "accepted" if all(gates.values()) else "rejected",
        "training_result_id": training["result_id"], "training_verification_evidence_id": training_verification["evidence_id"],
        "calibration_id": calibration["calibration_id"], "development_test_state_count": int(test_mask.sum()),
        "development_test_candidate_count": int(test_mask.sum()) * 8, "development_test_access_count": 1,
        "epsilon_optimal_regret_threshold": 0.005, "epsilon_optimal_rate": float(np.mean(regret <= 0.005)),
        "mean_oracle_regret": float(np.mean(regret)), "maximum_oracle_regret": float(np.max(regret)),
        "mean_selected_true_advantage": float(np.mean(advantage)), "per_task": per_task,
        "uncertainty_temperature": temperature, "maximum_permutation_error": max(permutation_errors),
        "gates": gates, "gates_passed": sum(gates.values()), "gates_total": len(gates),
        "fresh_g4_access_count": 0, "hardware_dispatch_count": 0,
        "claim_boundary": "development-test result only; passing permits but does not satisfy fresh G4",
    }
    result["result_id"] = canonical_id(result)
    (evaluation_dir / "development-test-result.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__": main()
