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
    root = Path(__file__).resolve().parent; build = root / "build-round730-probabilistic-ensemble"; directory = root / "data/round730-new-outer-dynamics-tensors"; output = build / "outer-result.json"
    if output.exists(): raise SystemExit("Round730 outer evaluation already exists")
    training = json.loads((build / "training-result.json").read_text()); calibration = json.loads((build / "calibration-freeze.json").read_text()); calibration_verification = json.loads((build / "calibration-verification.json").read_text()); tensor_manifest = json.loads((directory / "manifest.json").read_text()); tensor_verification = json.loads((directory / "verification.json").read_text()); path = directory / "outer.npz"
    if tensor_verification.get("status") != "passed" or not tensor_verification.get("one_use_outer_evaluation_authorized") or calibration_verification.get("status") != "passed": raise SystemExit("Round730 outer evaluation is not authorized")
    data = load(path); members = []
    for run in training["runs"]:
        checkpoint = torch.load(root / run["checkpoint_path"], map_location="cpu", weights_only=False); model = RecurrentStructuredResidualDynamics(); model.load_state_dict(checkpoint["model_state_dict"], strict=True); model.eval(); history = ((data["history"] - checkpoint["history_mean"].numpy()) / checkpoint["history_scale"].numpy()).astype(np.float32); query = ((data["query"] - checkpoint["query_mean"].numpy()) / checkpoint["query_scale"].numpy()).astype(np.float32)
        with torch.inference_mode(): prediction = model(torch.from_numpy(history), torch.from_numpy(data["history_length"]), torch.from_numpy(query)).numpy()
        members.append(data["base_successor"] + prediction * checkpoint["residual_scale"].numpy())
    members = np.asarray(members); mean_successor = members.mean(0); aggregate = mean_successor if calibration["chosen_aggregation"] == "mean" else np.median(members, axis=0); alpha = float(calibration["chosen_alpha"]); central_successor = data["base_successor"] + alpha * (aggregate - data["base_successor"])
    central_utility = utility(central_successor, data); member_utilities = np.stack([utility(data["base_successor"] + alpha * (member - data["base_successor"]), data) for member in members]); utility_std = member_utilities.std(0); lower = central_utility - float(calibration["chosen_beta"]) * utility_std; results = []
    residual_scale = torch.load(root / training["runs"][0]["checkpoint_path"], map_location="cpu", weights_only=False)["residual_scale"].numpy()
    for block in (0, 1):
        selected = data["seed_block"] == block; active = data["target_mask"][selected].astype(bool); scale = np.broadcast_to(residual_scale, data["target_successor"][selected].shape); analytic_rmse = float(np.sqrt(np.mean(((data["base_successor"][selected] - data["target_successor"][selected])[active] / scale[active]) ** 2))); mean_rmse = float(np.sqrt(np.mean(((mean_successor[selected] - data["target_successor"][selected])[active] / scale[active]) ** 2)))
        coverage = float(np.mean(lower[selected] <= data["candidate_utilities"][selected])); results.append({"seed_block": block, "state_count": int(selected.sum()), "analytic_normalized_rmse": analytic_rmse, "ensemble_mean_normalized_rmse": mean_rmse, "successor_error_improved": mean_rmse < analytic_rmse,
            "candidate_lower_bound_coverage": coverage, **metrics(lower[selected], data["candidate_utilities"][selected])})
    release = all(value["successor_error_improved"] and value["epsilon_optimal_rate"] >= .95 and value["mean_selected_oracle_regret"] <= .005 for value in results)
    report = {"schema": "worldmodel.round730.probabilistic-outer-result.v1", "round": 730, "status": "one_use_outer_evaluation_complete_pending_independent_verification", "training_result_id": training["result_id"], "calibration_freeze_id": calibration["freeze_id"], "calibration_verification_evidence_id": calibration_verification["evidence_id"],
        "tensor_manifest_id": tensor_manifest["manifest_id"], "tensor_verification_evidence_id": tensor_verification["evidence_id"], "outer_tensor_sha256": sha256(path), "member_checkpoint_hashes": [run["checkpoint_sha256"] for run in training["runs"]], "chosen_aggregation": calibration["chosen_aggregation"], "chosen_alpha": alpha, "chosen_beta": calibration["chosen_beta"],
        "block_results": results, "all_outer_release_gates_passed": release, "fresh_closed_loop_permission": "pending_independent_verification" if release else "denied", "outer_validation_open_count": 1, "training_after_outer_open": False, "calibration_after_outer_open": False, "round729_outer_blocks_reused": False, "round684_seeds_opened": False, "hardware_dispatch_count": 0}
    report["result_id"] = canonical_id(report); output.write_text(json.dumps(report, indent=2) + "\n"); print(json.dumps(report, indent=2))


if __name__ == "__main__": main()
