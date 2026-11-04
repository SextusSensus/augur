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
    root = Path(__file__).resolve().parent; build = root / "build-round730-probabilistic-ensemble"; directory = root / "data/round730-new-outer-dynamics-tensors"; report = json.loads((build / "outer-result.json").read_text()); stored_id = report.pop("result_id"); training = json.loads((build / "training-result.json").read_text()); calibration = json.loads((build / "calibration-freeze.json").read_text()); calibration_verification = json.loads((build / "calibration-verification.json").read_text()); tensor_manifest = json.loads((directory / "manifest.json").read_text()); tensor_verification = json.loads((directory / "verification.json").read_text()); path = directory / "outer.npz"; data = load(path); members = []
    for run in training["runs"]:
        checkpoint = torch.load(root / run["checkpoint_path"], map_location="cpu", weights_only=False); model = RecurrentStructuredResidualDynamics(); model.load_state_dict(checkpoint["model_state_dict"], strict=True); model.eval(); history = ((data["history"] - checkpoint["history_mean"].numpy()) / checkpoint["history_scale"].numpy()).astype(np.float32); query = ((data["query"] - checkpoint["query_mean"].numpy()) / checkpoint["query_scale"].numpy()).astype(np.float32)
        with torch.inference_mode(): prediction = model(torch.from_numpy(history), torch.from_numpy(data["history_length"]), torch.from_numpy(query)).numpy()
        members.append(data["base_successor"] + prediction * checkpoint["residual_scale"].numpy())
    members = np.asarray(members); mean_successor = members.mean(0); aggregate = mean_successor if calibration["chosen_aggregation"] == "mean" else np.median(members, axis=0); alpha = float(calibration["chosen_alpha"]); central_successor = data["base_successor"] + alpha * (aggregate - data["base_successor"]); central = utility(central_successor, data)
    member_utilities = np.stack([utility(data["base_successor"] + alpha * (member - data["base_successor"]), data) for member in members]); lower = central - float(calibration["chosen_beta"]) * member_utilities.std(0); residual_scale = torch.load(root / training["runs"][0]["checkpoint_path"], map_location="cpu", weights_only=False)["residual_scale"].numpy(); results = []
    for block in (0, 1):
        selected = data["seed_block"] == block; active = data["target_mask"][selected].astype(bool); scale = np.broadcast_to(residual_scale, data["target_successor"][selected].shape); analytic_rmse = float(np.sqrt(np.mean(((data["base_successor"][selected] - data["target_successor"][selected])[active] / scale[active]) ** 2))); mean_rmse = float(np.sqrt(np.mean(((mean_successor[selected] - data["target_successor"][selected])[active] / scale[active]) ** 2)))
        results.append({"seed_block": block, "state_count": int(selected.sum()), "analytic_normalized_rmse": analytic_rmse, "ensemble_mean_normalized_rmse": mean_rmse, "successor_error_improved": mean_rmse < analytic_rmse, "candidate_lower_bound_coverage": float(np.mean(lower[selected] <= data["candidate_utilities"][selected])), **metrics(lower[selected], data["candidate_utilities"][selected])})
    close = lambda a, b: abs(a - b) <= 2e-5; exact = all(all((actual[key] == saved[key] if isinstance(actual[key], (bool, int)) else close(actual[key], saved[key])) for key in actual) for actual, saved in zip(results, report["block_results"])); release = all(value["successor_error_improved"] and value["epsilon_optimal_rate"] >= .95 and value["mean_selected_oracle_regret"] <= .005 for value in results)
    checks = {"schema_status": report.get("schema") == "worldmodel.round730.probabilistic-outer-result.v1" and report.get("status") == "one_use_outer_evaluation_complete_pending_independent_verification", "result_identity": stored_id == canonical_id(report), "training_bound": report.get("training_result_id") == training.get("result_id"),
        "calibration_bound": report.get("calibration_freeze_id") == calibration.get("freeze_id") and report.get("calibration_verification_evidence_id") == calibration_verification.get("evidence_id") and calibration_verification.get("status") == "passed", "tensor_bound": report.get("tensor_manifest_id") == tensor_manifest.get("manifest_id") and report.get("tensor_verification_evidence_id") == tensor_verification.get("evidence_id") and tensor_verification.get("status") == "passed",
        "outer_hash": report.get("outer_tensor_sha256") == sha256(path) == tensor_manifest.get("tensor_sha256"), "checkpoint_hashes": report.get("member_checkpoint_hashes") == [run["checkpoint_sha256"] for run in training["runs"]], "frozen_choices": report.get("chosen_aggregation") == calibration.get("chosen_aggregation") and report.get("chosen_alpha") == calibration.get("chosen_alpha") and report.get("chosen_beta") == calibration.get("chosen_beta"),
        "metrics_recomputed": exact, "release_recomputed": report.get("all_outer_release_gates_passed") == release and release is False and report.get("fresh_closed_loop_permission") == "denied", "one_use": report.get("outer_validation_open_count") == 1,
        "post_open_firewall": report.get("training_after_outer_open") is False and report.get("calibration_after_outer_open") is False, "old_outer_firewall": report.get("round729_outer_blocks_reused") is False, "acceptance_hardware_firewall": report.get("round684_seeds_opened") is False and report.get("hardware_dispatch_count") == 0}
    checks = {key: bool(value) for key, value in checks.items()}; evidence = {"schema": "worldmodel.round730.probabilistic-outer-verification.v1", "round": 730, "status": "verified_rejected" if all(checks.values()) and not release else "verified_accepted" if all(checks.values()) else "verification_failed", "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks,
        "outer_result_id": stored_id, "block_results": results, "all_outer_release_gates_passed": release, "fresh_closed_loop_permission": "granted" if release else "denied", "round684_seeds_opened": False}
    evidence["evidence_id"] = canonical_id(evidence); (build / "outer-verification.json").write_text(json.dumps(evidence, indent=2) + "\n"); print(json.dumps(evidence, indent=2))
    if not all(checks.values()): raise SystemExit(1)


if __name__ == "__main__": main()
