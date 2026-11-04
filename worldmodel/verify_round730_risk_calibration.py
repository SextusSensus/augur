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
    freeze = json.loads((build / "calibration-freeze.json").read_text()); stored_id = freeze.pop("freeze_id"); training = json.loads((build / "training-result.json").read_text()); selection = json.loads((build / "selection-freeze.json").read_text()); selection_verification = json.loads((build / "selection-verification.json").read_text()); manifest = json.loads((directory / "manifest.json").read_text()); path = directory / "calibration.npz"; data = load(path); members = []
    for run in training["runs"]:
        checkpoint = torch.load(root / run["checkpoint_path"], map_location="cpu", weights_only=False); model = RecurrentStructuredResidualDynamics(); model.load_state_dict(checkpoint["model_state_dict"], strict=True); model.eval(); history = ((data["history"] - checkpoint["history_mean"].numpy()) / checkpoint["history_scale"].numpy()).astype(np.float32); query = ((data["query"] - checkpoint["query_mean"].numpy()) / checkpoint["query_scale"].numpy()).astype(np.float32)
        with torch.inference_mode(): prediction = model(torch.from_numpy(history), torch.from_numpy(data["history_length"]), torch.from_numpy(query)).numpy()
        members.append(data["base_successor"] + prediction * checkpoint["residual_scale"].numpy())
    members = np.asarray(members); aggregate = members.mean(0) if freeze["chosen_aggregation"] == "mean" else np.median(members, axis=0); alpha = float(freeze["chosen_alpha"]); central = utility(data["base_successor"] + alpha * (aggregate - data["base_successor"]), data)
    member_utilities = np.stack([utility(data["base_successor"] + alpha * (member - data["base_successor"]), data) for member in members]); std = member_utilities.std(0); truth = data["candidate_utilities"]; results = []
    for index, beta in enumerate((0.5, 1.0, 2.0, 4.0, 8.0)):
        lower = central - beta * std; coverage = float(np.mean(lower <= truth)); results.append({"beta_index": index, "beta": beta, "candidate_lower_bound_coverage": coverage, "coverage_passed": coverage >= .9, **metrics(lower, truth)})
    passing = [value for value in results if value["coverage_passed"]]; chosen = min(passing, key=lambda value: (-value["epsilon_optimal_rate"], value["mean_selected_oracle_regret"], value["beta"])) if passing else min(results, key=lambda value: (-value["candidate_lower_bound_coverage"], -value["epsilon_optimal_rate"], value["mean_selected_oracle_regret"], value["beta"])); close = lambda a, b: abs(a - b) <= 2e-5
    grid = all(all((actual[key] == saved[key] if isinstance(actual[key], (bool, int)) else close(actual[key], saved[key])) for key in actual) for actual, saved in zip(results, freeze["calibration_results"]))
    checks = {"schema_status": freeze.get("schema") == "worldmodel.round730.risk-multiplier-calibration-freeze.v1" and freeze.get("status") == "calibration_complete_pending_independent_verification", "freeze_identity": stored_id == canonical_id(freeze),
        "training_bound": freeze.get("training_result_id") == training.get("result_id"), "selection_bound": freeze.get("selection_freeze_id") == selection.get("freeze_id") and freeze.get("selection_verification_evidence_id") == selection_verification.get("evidence_id") and selection_verification.get("status") == "passed",
        "tensor_bound": freeze.get("tensor_manifest_id") == manifest.get("manifest_id") and freeze.get("calibration_artifact_sha256") == sha256(path) == manifest["artifacts"]["calibration"]["sha256"], "preregistration": freeze.get("preregistration_sha256") == sha256(root / "specs/round730_probabilistic_risk_sensitive_dynamics_preregistration.json"),
        "frozen_selection": freeze.get("chosen_aggregation") == selection.get("chosen_aggregation") and freeze.get("chosen_alpha") == selection.get("chosen_alpha"), "grid_recomputed": grid,
        "choice_recomputed": freeze.get("chosen_beta_index") == chosen["beta_index"] and freeze.get("chosen_beta") == chosen["beta"] and freeze.get("coverage_requirement_met") == chosen["coverage_passed"],
        "role_firewall": freeze.get("accessed_role_files") == ["calibration.npz"] and freeze.get("forbidden_role_files_accessed") == [], "outer_firewall": freeze.get("round729_opened_outer_blocks_used") is False and freeze.get("new_outer_collected") is False,
        "acceptance_hardware_firewall": freeze.get("round684_seeds_opened") is False and freeze.get("hardware_dispatch_count") == 0}
    checks = {key: bool(value) for key, value in checks.items()}; evidence = {"schema": "worldmodel.round730.risk-calibration-verification.v1", "round": 730, "status": "passed" if all(checks.values()) else "failed", "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks,
        "calibration_freeze_id": stored_id, "new_outer_collection_permission": "granted" if all(checks.values()) else "forbidden", "round729_outer_reuse_permission": "forbidden", "round684_seeds_opened": False}
    evidence["evidence_id"] = canonical_id(evidence); (build / "calibration-verification.json").write_text(json.dumps(evidence, indent=2) + "\n"); print(json.dumps(evidence, indent=2))
    if not all(checks.values()): raise SystemExit(1)


if __name__ == "__main__": main()
