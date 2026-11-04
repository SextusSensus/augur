from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from select_round733_calibrator_aggregation import load, member_scores
from src.round680_decision_head import canonical_id, sha256
from train_select_round729_nested_dynamics import metrics


def main() -> None:
    root = Path(__file__).resolve().parent; build = root / "build-round733-pairwise-calibrators"; directory = root / "data/round733-preference-features"; training = json.loads((build / "training-result.json").read_text()); selection = json.loads((build / "selection-freeze.json").read_text()); verification = json.loads((build / "selection-verification.json").read_text()); manifest = json.loads((directory / "manifest.json").read_text()); path = directory / "calibration.npz"
    if verification.get("status") != "passed" or not verification.get("calibration_authorized") or sha256(path) != manifest["artifacts"]["calibration"]["sha256"]: raise SystemExit("Round733 calibration is not authorized")
    data = load(path); member = member_scores(root, data, training["runs"]); scores = member.mean(0) if selection["chosen_aggregation"] == "mean" else np.median(member, axis=0); value = metrics(scores, data["utility_target"]); passed = value["epsilon_optimal_rate"] >= .97 and value["mean_selected_oracle_regret"] <= .01
    report = {"schema": "worldmodel.round733.calibrator-calibration-gate.v1", "round": 733, "status": "calibration_complete_pending_independent_verification", "training_result_id": training["result_id"], "selection_freeze_id": selection["freeze_id"], "selection_verification_evidence_id": verification["evidence_id"], "feature_manifest_id": manifest["manifest_id"], "calibration_artifact_sha256": sha256(path),
        "chosen_aggregation": selection["chosen_aggregation"], "calibration_metrics": value, "epsilon_gate_passed": value["epsilon_optimal_rate"] >= .97, "regret_gate_passed": value["mean_selected_oracle_regret"] <= .01, "all_calibration_gates_passed": passed, "new_outer_collection_permission": "pending_independent_verification" if passed else "denied", "accessed_role_files": ["calibration.npz"], "forbidden_role_files_accessed": [], "previously_opened_outer_blocks_used": False, "round684_seeds_opened": False, "hardware_dispatch_count": 0}; report["result_id"] = canonical_id(report); (build / "calibration-result.json").write_text(json.dumps(report, indent=2) + "\n"); print(json.dumps(report, indent=2))


if __name__ == "__main__": main()
