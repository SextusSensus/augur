from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch

from src.round680_decision_head import SharedDecisionValueHead, canonical_id


def main() -> None:
    root = Path(__file__).resolve().parent
    feature_dir = root / "data/round680-decision-head-training"
    training_dir = root / "build-round680-decision-head-training"
    evaluation_dir = root / "build-round680-decision-head-evaluation"
    training = json.loads((training_dir / "training-result.json").read_text(encoding="utf-8"))
    calibration = json.loads((evaluation_dir / "calibration.json").read_text(encoding="utf-8"))
    result = json.loads((evaluation_dir / "development-test-result.json").read_text(encoding="utf-8"))
    result_unsigned = {key: value for key, value in result.items() if key != "result_id"}
    calibration_unsigned = {key: value for key, value in calibration.items() if key != "calibration_id"}
    with np.load(feature_dir / "decision-head-features.npz", allow_pickle=False) as source:
        features = source["normalized_features"].copy(); targets = source["utility_target"].copy(); roles = source["role"].copy(); tasks = source["task_index"].copy()
    x = torch.from_numpy(features)
    members, permutation_errors = [], []
    reverse = np.arange(7, -1, -1)
    for row in training["runs"]:
        checkpoint = torch.load(root / row["checkpoint_path"], map_location="cpu", weights_only=False)
        model = SharedDecisionValueHead(); model.load_state_dict(checkpoint["model_state_dict"], strict=True); model.eval()
        with torch.inference_mode():
            p = model(x).numpy(); q = model(x[:, reverse]).numpy()
        permutation_errors.append(float(np.max(np.abs(q - p[:, reverse]))))
        mean = checkpoint["utility_mean"].numpy(); scale = checkpoint["utility_scale"].numpy()
        members.append(p * scale[tasks, None] + mean[tasks, None])
    predictions = np.asarray(members, dtype=np.float64); mean = predictions.mean(0); std = predictions.std(0)
    calibration_mask = roles == "calibration"; residual = targets[calibration_mask] - mean[calibration_mask]
    temperature = float(np.clip(np.sqrt(np.mean(residual ** 2 / (std[calibration_mask] ** 2 + 1e-6))), 0.1, 100.0))
    test = roles == "development_test"; robust = mean[test] - 0.25 * temperature * std[test]
    selected = np.argmax(robust, axis=1); truth = targets[test].astype(np.float64)
    chosen = truth[np.arange(len(truth)), selected]; regret = truth.max(1) - chosen; advantage = chosen - truth.mean(1); test_tasks = tasks[test]
    per_task = {}
    for task in range(3):
        mask = test_tasks == task
        per_task[str(task)] = {"state_count": int(mask.sum()), "epsilon_optimal_rate": float(np.mean(regret[mask] <= 0.005)), "mean_oracle_regret": float(np.mean(regret[mask])), "mean_selected_true_advantage": float(np.mean(advantage[mask])), "distinct_selected_action_count": int(len(set(selected[mask].tolist())))}
    checks = {
        "calibration_identity": calibration.get("calibration_id") == canonical_id(calibration_unsigned),
        "result_identity": result.get("result_id") == canonical_id(result_unsigned),
        "training_binding": result.get("training_result_id") == training.get("result_id") == calibration.get("training_result_id"),
        "calibration_role_count": calibration.get("calibration_state_count") == int(calibration_mask.sum()) == 48,
        "temperature_recomputed": abs(result.get("uncertainty_temperature") - temperature) <= 1e-12 and abs(calibration.get("ensemble_standard_deviation_temperature") - temperature) <= 1e-12,
        "test_role_count": result.get("development_test_state_count") == int(test.sum()) == 48,
        "epsilon_rate_recomputed": abs(result.get("epsilon_optimal_rate") - float(np.mean(regret <= 0.005))) <= 1e-15,
        "mean_regret_recomputed": abs(result.get("mean_oracle_regret") - float(np.mean(regret))) <= 1e-15,
        "maximum_regret_recomputed": abs(result.get("maximum_oracle_regret") - float(np.max(regret))) <= 1e-15,
        "advantage_recomputed": abs(result.get("mean_selected_true_advantage") - float(np.mean(advantage))) <= 1e-15,
        "per_task_recomputed": result.get("per_task") == per_task,
        "permutation_recomputed": result.get("maximum_permutation_error") == max(permutation_errors) == 0.0,
        "all_frozen_gates_pass": result.get("gates_passed") == result.get("gates_total") == 6 and all(result.get("gates", {}).values()),
        "accepted_development_only": result.get("status") == "accepted" and result.get("claim_boundary") == "development-test result only; passing permits but does not satisfy fresh G4",
        "fresh_and_hardware_unopened": result.get("fresh_g4_access_count") == 0 and result.get("hardware_dispatch_count") == 0,
    }
    checks = {key: bool(value) for key, value in checks.items()}
    evidence = {"schema": "worldmodel.round680.decision-head-evaluation-verification.v1", "round": 680, "status": "passed" if all(checks.values()) else "failed", "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks, "development_test_result_id": result.get("result_id"), "claim_boundary": "independent development-result recomputation; fresh G4 remains unopened"}
    evidence["evidence_id"] = canonical_id(evidence)
    (evaluation_dir / "development-test-verification.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: evidence[key] for key in ("status", "checks_passed", "checks_total", "evidence_id")}, indent=2))
    if evidence["status"] != "passed": raise SystemExit(1)


if __name__ == "__main__": main()
