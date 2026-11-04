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
    result = json.loads((build / "outer-validation-result.json").read_text()); stored_id = result.pop("result_id"); calibration = json.loads((build / "calibration-freeze.json").read_text()); calibration_verification = json.loads((build / "calibration-verification.json").read_text()); manifest = json.loads((directory / "manifest.json").read_text())
    path = directory / "outer_validation.npz"; data = load(path); checkpoint_path = root / calibration["chosen_checkpoint_path"]; checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=False); model = RecurrentStructuredResidualDynamics(); model.load_state_dict(checkpoint["model_state_dict"], strict=True); model.eval()
    history = ((data["history"] - checkpoint["history_mean"].numpy()) / checkpoint["history_scale"].numpy()).astype(np.float32); query = ((data["query"] - checkpoint["query_mean"].numpy()) / checkpoint["query_scale"].numpy()).astype(np.float32)
    with torch.inference_mode(): prediction = model(torch.from_numpy(history), torch.from_numpy(data["history_length"]), torch.from_numpy(query)).numpy()
    learned = data["base_successor"] + prediction * checkpoint["residual_scale"].numpy(); blended = data["base_successor"] + float(calibration["chosen_alpha"]) * (learned - data["base_successor"])
    learned_scores = utility(blended, data); analytic_scores = utility(data["base_successor"], data); disagreement = np.max(np.abs(learned_scores - analytic_scores), axis=1); use_learned = disagreement <= float(calibration["chosen_threshold"]); final_scores = np.where(use_learned[:, None], learned_scores, analytic_scores); recomputed = []
    for block in (5, 6):
        selected = data["seed_block"] == block; active = data["target_mask"][selected].astype(bool); scale = np.broadcast_to(checkpoint["residual_scale"].numpy(), data["target_successor"][selected].shape)
        analytic_rmse = float(np.sqrt(np.mean(((data["base_successor"][selected] - data["target_successor"][selected])[active] / scale[active]) ** 2))); learned_rmse = float(np.sqrt(np.mean(((blended[selected] - data["target_successor"][selected])[active] / scale[active]) ** 2)))
        recomputed.append({"seed_block": block, "state_count": int(selected.sum()), "analytic_normalized_rmse": analytic_rmse, "selected_blend_normalized_rmse": learned_rmse,
            "successor_error_improved": learned_rmse < analytic_rmse, "learned_state_count": int(use_learned[selected].sum()), "analytic_fallback_state_count": int((~use_learned[selected]).sum()), **metrics(final_scores[selected], data["candidate_utilities"][selected])})
    close = lambda a, b: abs(a - b) <= 2e-5; metrics_exact = all(all((actual[key] == saved[key] if isinstance(actual[key], (bool, int)) else close(actual[key], saved[key])) for key in actual) for actual, saved in zip(recomputed, result["block_results"])); release = all(block["successor_error_improved"] and block["epsilon_optimal_rate"] >= .95 and block["mean_selected_oracle_regret"] <= .005 for block in recomputed)
    checks = {"schema_status": result.get("schema") == "worldmodel.round729.outer-validation-result.v1" and result.get("status") == "one_use_outer_evaluation_complete_pending_independent_verification", "result_identity": stored_id == canonical_id(result),
        "calibration_bound": result.get("calibration_freeze_id") == calibration.get("freeze_id") and result.get("calibration_verification_evidence_id") == calibration_verification.get("evidence_id") and calibration_verification.get("status") == "passed",
        "outer_hash": result.get("outer_artifact_sha256") == sha256(path) == manifest["artifacts"]["outer_validation"]["sha256"], "checkpoint_hash": result.get("checkpoint_sha256") == sha256(checkpoint_path),
        "frozen_choices": result.get("chosen_config_id") == calibration.get("chosen_config_id") and result.get("chosen_alpha") == calibration.get("chosen_alpha") and result.get("chosen_threshold") == calibration.get("chosen_threshold"),
        "metrics_recomputed": metrics_exact, "release_recomputed": result.get("all_outer_release_gates_passed") == release and release is False and result.get("fresh_closed_loop_permission") == "denied",
        "one_use": result.get("outer_validation_open_count") == 1, "post_open_firewall": result.get("training_after_outer_open") is False and result.get("calibration_after_outer_open") is False,
        "acceptance_hardware_firewall": result.get("round684_seeds_opened") is False and result.get("hardware_dispatch_count") == 0}
    checks = {key: bool(value) for key, value in checks.items()}; evidence = {"schema": "worldmodel.round729.outer-validation-verification.v1", "round": 729,
        "status": "verified_rejected" if all(checks.values()) and not release else "verified_accepted" if all(checks.values()) else "verification_failed", "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks,
        "outer_result_id": stored_id, "block_results": recomputed, "all_outer_release_gates_passed": release, "fresh_closed_loop_permission": "granted" if release else "denied", "round684_seeds_opened": False}
    evidence["evidence_id"] = canonical_id(evidence); (build / "outer-validation-verification.json").write_text(json.dumps(evidence, indent=2) + "\n"); print(json.dumps(evidence, indent=2))
    if not all(checks.values()): raise SystemExit(1)


if __name__ == "__main__": main()
