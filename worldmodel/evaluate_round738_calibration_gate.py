from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch

from evaluate_round736_calibration_gate import predictions
from select_round734_bayesian_filter import load
from select_round736_aggregation import committed_metrics
from src.round680_decision_head import canonical_id, sha256


def calibration_metrics(root: Path, data: dict[str, np.ndarray], runs: list[dict]) -> dict:
    member, success, successors = predictions(root, data, runs); score = member.mean(0); value = committed_metrics(score, data["target_utility"]); chosen = np.argmax(score, axis=1); row = np.arange(len(chosen)); confidence = success.mean(0)[row, chosen]; truth = data["target_success"][row, chosen]; ece = 0.0
    for lower in np.linspace(0, .9, 10):
        selected = (confidence >= lower) & (confidence < lower + .1 if lower < .9 else confidence <= 1); ece += float(selected.mean()) * abs(float(confidence[selected].mean()) - float(truth[selected].mean())) if selected.any() else 0
    scale = np.mean([torch.load(root / run["checkpoint_path"], map_location="cpu", weights_only=False)["normalization"]["residual_scale"].numpy() for run in runs], axis=0); mask = data["target_mask"]; target = data["target_successor"]; learned_rmse = float(np.sqrt(np.mean((((successors.mean(0) - target) / scale)[mask]) ** 2))); base_rmse = float(np.sqrt(np.mean((((data["base_successor"] - target) / scale)[mask]) ** 2))); value.update({"transition_posterior_rmse": learned_rmse, "analytic_base_rmse": base_rmse, "transition_posterior_error_ratio": learned_rmse / base_rmse, "expected_calibration_error": ece}); return value


def main() -> None:
    root = Path(__file__).resolve().parent; directory = root / "data/round738-calibration-tensors"; build = root / "build-round738-near-tie-repair"; manifest = json.loads((directory / "manifest.json").read_text()); verification = json.loads((directory / "verification.json").read_text()); training = json.loads((build / "training-result.json").read_text()); selection = json.loads((build / "selection-freeze.json").read_text()); selection_verification = json.loads((build / "selection-verification.json").read_text()); path = directory / "calibration.npz"
    if verification.get("status") != "passed" or not verification.get("calibration_authorized") or sha256(path) != manifest.get("calibration_artifact_sha256"): raise SystemExit("Round738 calibration is not authorized")
    value = calibration_metrics(root, load(path), training["runs"]); gates = {"epsilon": value["epsilon_optimal_rate"] >= .97, "regret": value["mean_selected_oracle_regret"] <= .01, "transition": value["transition_posterior_error_ratio"] <= .9, "success_calibration": value["expected_calibration_error"] <= .1}; passed = all(gates.values()); report = {"schema": "worldmodel.round738.near-tie-calibration-gate.v1", "round": 738, "status": "calibration_complete_pending_independent_verification", "training_result_id": training["result_id"], "selection_freeze_id": selection["freeze_id"], "selection_verification_evidence_id": selection_verification["evidence_id"], "calibration_tensor_manifest_id": manifest["manifest_id"], "calibration_tensor_verification_evidence_id": verification["evidence_id"], "calibration_artifact_sha256": sha256(path), "chosen_aggregation": selection["chosen_aggregation"], "epsilon_tolerance": .01, "calibration_metrics": value, "gates": gates, "all_calibration_gates_passed": passed, "outer_collection_permission": "pending_independent_verification" if passed else "denied", "accessed_role_files": ["calibration.npz"], "outer_collected": False, "round684_seeds_opened": False, "hardware_dispatch_count": 0}; report["result_id"] = canonical_id(report); (build / "calibration-result.json").write_text(json.dumps(report, indent=2) + "\n"); print(json.dumps(report, indent=2))


if __name__ == "__main__": main()
