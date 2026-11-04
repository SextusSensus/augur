from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from select_round733_calibrator_aggregation import load, member_scores
from src.round680_decision_head import canonical_id, sha256
from train_select_round729_nested_dynamics import metrics


def main() -> None:
    root = Path(__file__).resolve().parent; build = root / "build-round733-pairwise-calibrators"; directory = root / "data/round733-preference-features"; report = json.loads((build / "calibration-result.json").read_text()); stored_id = report.pop("result_id"); training = json.loads((build / "training-result.json").read_text()); selection = json.loads((build / "selection-freeze.json").read_text()); verification = json.loads((build / "selection-verification.json").read_text()); manifest = json.loads((directory / "manifest.json").read_text()); path = directory / "calibration.npz"; data = load(path); member = member_scores(root, data, training["runs"]); scores = member.mean(0) if report["chosen_aggregation"] == "mean" else np.median(member, axis=0); value = metrics(scores, data["utility_target"]); close = lambda a, b: abs(a - b) <= 2e-5; exact = all((value[key] == report["calibration_metrics"][key] if isinstance(value[key], int) else close(value[key], report["calibration_metrics"][key])) for key in value); epsilon = value["epsilon_optimal_rate"] >= .97; regret = value["mean_selected_oracle_regret"] <= .01; passed = epsilon and regret
    checks = {"schema_status": report.get("schema") == "worldmodel.round733.calibrator-calibration-gate.v1" and report.get("status") == "calibration_complete_pending_independent_verification", "result_identity": stored_id == canonical_id(report), "training_bound": report.get("training_result_id") == training.get("result_id"), "selection_bound": report.get("selection_freeze_id") == selection.get("freeze_id") and report.get("selection_verification_evidence_id") == verification.get("evidence_id") and verification.get("status") == "passed",
        "feature_bound": report.get("feature_manifest_id") == manifest.get("manifest_id") and report.get("calibration_artifact_sha256") == sha256(path), "aggregation_frozen": report.get("chosen_aggregation") == selection.get("chosen_aggregation"), "metrics_recomputed": exact, "gates_recomputed": report.get("epsilon_gate_passed") == epsilon is False and report.get("regret_gate_passed") == regret is False and report.get("all_calibration_gates_passed") == passed is False and report.get("new_outer_collection_permission") == "denied",
        "role_firewall": report.get("accessed_role_files") == ["calibration.npz"] and report.get("forbidden_role_files_accessed") == [], "outer_firewall": report.get("previously_opened_outer_blocks_used") is False, "acceptance_hardware_firewall": report.get("round684_seeds_opened") is False and report.get("hardware_dispatch_count") == 0}
    checks = {key: bool(value) for key, value in checks.items()}; evidence = {"schema": "worldmodel.round733.calibrator-calibration-verification.v1", "round": 733, "status": "verified_rejected" if all(checks.values()) and not passed else "verified_accepted" if all(checks.values()) else "verification_failed", "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks, "calibration_result_id": stored_id, "calibration_metrics": value, "all_calibration_gates_passed": passed, "new_outer_collection_permission": "granted" if passed else "denied", "round684_seeds_opened": False}; evidence["evidence_id"] = canonical_id(evidence); (build / "calibration-verification.json").write_text(json.dumps(evidence, indent=2) + "\n"); print(json.dumps(evidence, indent=2))
    if not all(checks.values()): raise SystemExit(1)


if __name__ == "__main__": main()
