from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch

from calibrate_round729_analytic_fallback import load, utility
from src.round680_decision_head import canonical_id, sha256
from src.round727_recurrent_structured_dynamics import RecurrentStructuredResidualDynamics
from train_select_round729_nested_dynamics import metrics


def main() -> None:
    root = Path(__file__).resolve().parent; build = root / "build-round730-probabilistic-ensemble"; directory = root / "data/round729-role-separated-dynamics-tensors"
    training = json.loads((build / "training-result.json").read_text()); selection = json.loads((build / "selection-freeze.json").read_text()); verification = json.loads((build / "selection-verification.json").read_text()); manifest = json.loads((directory / "manifest.json").read_text()); path = directory / "calibration.npz"
    if verification.get("status") != "passed" or not verification.get("risk_calibration_authorized") or sha256(path) != manifest["artifacts"]["calibration"]["sha256"]: raise SystemExit("Round730 calibration is not authorized")
    data = load(path); member_successors = []
    for run in training["runs"]:
        checkpoint = torch.load(root / run["checkpoint_path"], map_location="cpu", weights_only=False); model = RecurrentStructuredResidualDynamics(); model.load_state_dict(checkpoint["model_state_dict"], strict=True); model.eval(); history = ((data["history"] - checkpoint["history_mean"].numpy()) / checkpoint["history_scale"].numpy()).astype(np.float32); query = ((data["query"] - checkpoint["query_mean"].numpy()) / checkpoint["query_scale"].numpy()).astype(np.float32)
        with torch.inference_mode(): prediction = model(torch.from_numpy(history), torch.from_numpy(data["history_length"]), torch.from_numpy(query)).numpy()
        member_successors.append(data["base_successor"] + prediction * checkpoint["residual_scale"].numpy())
    members = np.asarray(member_successors); aggregate = members.mean(0) if selection["chosen_aggregation"] == "mean" else np.median(members, axis=0); alpha = float(selection["chosen_alpha"])
    central_successor = data["base_successor"] + alpha * (aggregate - data["base_successor"]); central_utility = utility(central_successor, data)
    member_utilities = np.stack([utility(data["base_successor"] + alpha * (member - data["base_successor"]), data) for member in members]); utility_std = member_utilities.std(axis=0); truth = data["candidate_utilities"]; results = []
    for beta_index, beta in enumerate((0.5, 1.0, 2.0, 4.0, 8.0)):
        lower = central_utility - beta * utility_std; coverage = float(np.mean(lower <= truth)); results.append({"beta_index": beta_index, "beta": beta, "candidate_lower_bound_coverage": coverage, "coverage_passed": coverage >= .9, **metrics(lower, truth)})
    passing = [value for value in results if value["coverage_passed"]]
    if passing: chosen = min(passing, key=lambda value: (-value["epsilon_optimal_rate"], value["mean_selected_oracle_regret"], value["beta"]))
    else: chosen = min(results, key=lambda value: (-value["candidate_lower_bound_coverage"], -value["epsilon_optimal_rate"], value["mean_selected_oracle_regret"], value["beta"]))
    freeze = {"schema": "worldmodel.round730.risk-multiplier-calibration-freeze.v1", "round": 730, "status": "calibration_complete_pending_independent_verification", "training_result_id": training["result_id"], "selection_freeze_id": selection["freeze_id"], "selection_verification_evidence_id": verification["evidence_id"],
        "tensor_manifest_id": manifest["manifest_id"], "calibration_artifact_sha256": sha256(path), "preregistration_sha256": sha256(root / "specs/round730_probabilistic_risk_sensitive_dynamics_preregistration.json"), "chosen_aggregation": selection["chosen_aggregation"], "chosen_alpha": alpha,
        "calibration_results": results, "chosen_beta_index": chosen["beta_index"], "chosen_beta": chosen["beta"], "chosen_calibration_metrics": chosen, "coverage_requirement_met": bool(chosen["coverage_passed"]), "member_checkpoint_hashes": [run["checkpoint_sha256"] for run in training["runs"]],
        "accessed_role_files": ["calibration.npz"], "forbidden_role_files_accessed": [], "round729_opened_outer_blocks_used": False, "new_outer_collected": False, "round684_seeds_opened": False, "hardware_dispatch_count": 0}
    freeze["freeze_id"] = canonical_id(freeze); (build / "calibration-freeze.json").write_text(json.dumps(freeze, indent=2) + "\n"); print(json.dumps({"chosen_beta": chosen["beta"], "coverage_requirement_met": chosen["coverage_passed"], "calibration_metrics": chosen, "freeze_id": freeze["freeze_id"]}, indent=2))


if __name__ == "__main__": main()
