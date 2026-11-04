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
    root = Path(__file__).resolve().parent; build = root / "build-round729-nested-selection"; directory = root / "data/round729-role-separated-dynamics-tensors"
    calibration = json.loads((build / "calibration-freeze.json").read_text()); verification = json.loads((build / "calibration-verification.json").read_text()); manifest = json.loads((directory / "manifest.json").read_text())
    output_path = build / "outer-validation-result.json"
    if output_path.exists(): raise SystemExit("Round729 outer validation is one-use and already exists")
    if verification.get("status") != "passed" or verification.get("outer_validation_permission") != "one_use_granted": raise SystemExit("Round729 outer validation is not authorized")
    path = directory / "outer_validation.npz"
    if sha256(path) != manifest["artifacts"]["outer_validation"]["sha256"]: raise SystemExit("Round729 outer artifact hash differs")
    data = load(path); checkpoint_path = root / calibration["chosen_checkpoint_path"]
    if sha256(checkpoint_path) != calibration["chosen_checkpoint_sha256"]: raise SystemExit("Round729 checkpoint hash differs")
    checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=False); model = RecurrentStructuredResidualDynamics(); model.load_state_dict(checkpoint["model_state_dict"], strict=True); model.eval()
    history = ((data["history"] - checkpoint["history_mean"].numpy()) / checkpoint["history_scale"].numpy()).astype(np.float32); query = ((data["query"] - checkpoint["query_mean"].numpy()) / checkpoint["query_scale"].numpy()).astype(np.float32)
    with torch.inference_mode(): prediction = model(torch.from_numpy(history), torch.from_numpy(data["history_length"]), torch.from_numpy(query)).numpy()
    learned = data["base_successor"] + prediction * checkpoint["residual_scale"].numpy(); alpha = float(calibration["chosen_alpha"]); blended = data["base_successor"] + alpha * (learned - data["base_successor"])
    learned_scores = utility(blended, data); analytic_scores = utility(data["base_successor"], data); disagreement = np.max(np.abs(learned_scores - analytic_scores), axis=1); use_learned = disagreement <= float(calibration["chosen_threshold"]); final_scores = np.where(use_learned[:, None], learned_scores, analytic_scores)
    blocks = []
    for block in (5, 6):
        selected = data["seed_block"] == block; active = data["target_mask"][selected].astype(bool); scale = np.broadcast_to(checkpoint["residual_scale"].numpy(), data["target_successor"][selected].shape)
        analytic_rmse = float(np.sqrt(np.mean(((data["base_successor"][selected] - data["target_successor"][selected])[active] / scale[active]) ** 2)))
        learned_rmse = float(np.sqrt(np.mean(((blended[selected] - data["target_successor"][selected])[active] / scale[active]) ** 2)))
        block_metrics = metrics(final_scores[selected], data["candidate_utilities"][selected]); blocks.append({"seed_block": block, "state_count": int(selected.sum()), "analytic_normalized_rmse": analytic_rmse,
            "selected_blend_normalized_rmse": learned_rmse, "successor_error_improved": learned_rmse < analytic_rmse, "learned_state_count": int(use_learned[selected].sum()),
            "analytic_fallback_state_count": int((~use_learned[selected]).sum()), **block_metrics})
    release = all(block["successor_error_improved"] and block["epsilon_optimal_rate"] >= .95 and block["mean_selected_oracle_regret"] <= .005 for block in blocks)
    result = {"schema": "worldmodel.round729.outer-validation-result.v1", "round": 729, "status": "one_use_outer_evaluation_complete_pending_independent_verification",
        "calibration_freeze_id": calibration["freeze_id"], "calibration_verification_evidence_id": verification["evidence_id"], "outer_artifact_sha256": sha256(path),
        "checkpoint_sha256": sha256(checkpoint_path), "chosen_config_id": calibration["chosen_config_id"], "chosen_alpha": alpha, "chosen_threshold": calibration["chosen_threshold"],
        "block_results": blocks, "all_outer_release_gates_passed": release, "fresh_closed_loop_permission": "pending_independent_verification" if release else "denied",
        "outer_validation_open_count": 1, "training_after_outer_open": False, "calibration_after_outer_open": False, "round684_seeds_opened": False, "hardware_dispatch_count": 0}
    result["result_id"] = canonical_id(result); output_path.write_text(json.dumps(result, indent=2) + "\n"); print(json.dumps(result, indent=2))


if __name__ == "__main__": main()
