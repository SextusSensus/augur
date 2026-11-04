from __future__ import annotations

import json
from pathlib import Path

from calibrate_round729_analytic_fallback import load
from select_round732_latent_mode_rule import predictions
from src.round680_decision_head import canonical_id, sha256
from src.round732_latent_mode_selectors import selector_scores
from train_select_round729_nested_dynamics import metrics


def main() -> None:
    root = Path(__file__).resolve().parent; source_build = root / "build-round731-multimodal-hybrid"; build = root / "build-round732-latent-selector"; directory = root / "data/round729-role-separated-dynamics-tensors"; selection = json.loads((build / "selection-freeze.json").read_text()); verification = json.loads((build / "selection-verification.json").read_text()); training = json.loads((source_build / "training-result.json").read_text()); manifest = json.loads((directory / "manifest.json").read_text()); path = directory / "calibration.npz"
    if verification.get("status") != "passed" or not verification.get("calibration_authorized") or sha256(path) != manifest["artifacts"]["calibration"]["sha256"]: raise SystemExit("Round732 calibration is not authorized")
    data = load(path); utilities, probabilities = predictions(root, data, training["runs"]); scores = selector_scores(utilities, probabilities)[selection["chosen_rule"]]; result_metrics = metrics(scores, data["candidate_utilities"]); passed = result_metrics["epsilon_optimal_rate"] >= .97 and result_metrics["mean_selected_oracle_regret"] <= .01
    result = {"schema": "worldmodel.round732.selector-calibration-gate.v1", "round": 732, "status": "calibration_gate_complete_pending_independent_verification", "selection_freeze_id": selection["freeze_id"], "selection_verification_evidence_id": verification["evidence_id"], "round731_training_result_id": training["result_id"], "tensor_manifest_id": manifest["manifest_id"],
        "calibration_artifact_sha256": sha256(path), "chosen_rule": selection["chosen_rule"], "calibration_metrics": result_metrics, "epsilon_gate_passed": result_metrics["epsilon_optimal_rate"] >= .97, "regret_gate_passed": result_metrics["mean_selected_oracle_regret"] <= .01, "all_calibration_gates_passed": passed,
        "new_outer_collection_permission": "pending_independent_verification" if passed else "denied", "accessed_role_files": ["calibration.npz"], "forbidden_role_files_accessed": [], "previously_opened_outer_blocks_used": False, "round684_seeds_opened": False, "hardware_dispatch_count": 0}
    result["result_id"] = canonical_id(result); (build / "calibration-result.json").write_text(json.dumps(result, indent=2) + "\n"); print(json.dumps(result, indent=2))


if __name__ == "__main__": main()
