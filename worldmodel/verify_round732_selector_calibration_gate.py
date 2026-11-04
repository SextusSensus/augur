from __future__ import annotations

import json
from pathlib import Path

from calibrate_round729_analytic_fallback import load
from select_round732_latent_mode_rule import predictions
from src.round680_decision_head import canonical_id, sha256
from src.round732_latent_mode_selectors import selector_scores
from train_select_round729_nested_dynamics import metrics


def main() -> None:
    root = Path(__file__).resolve().parent; source_build = root / "build-round731-multimodal-hybrid"; build = root / "build-round732-latent-selector"; directory = root / "data/round729-role-separated-dynamics-tensors"; report = json.loads((build / "calibration-result.json").read_text()); stored_id = report.pop("result_id"); selection = json.loads((build / "selection-freeze.json").read_text()); selection_verification = json.loads((build / "selection-verification.json").read_text()); training = json.loads((source_build / "training-result.json").read_text()); manifest = json.loads((directory / "manifest.json").read_text()); path = directory / "calibration.npz"; data = load(path)
    utilities, probabilities = predictions(root, data, training["runs"]); scores = selector_scores(utilities, probabilities)[report["chosen_rule"]]; recomputed = metrics(scores, data["candidate_utilities"]); close = lambda a, b: abs(a - b) <= 2e-5; exact = all((recomputed[key] == report["calibration_metrics"][key] if isinstance(recomputed[key], int) else close(recomputed[key], report["calibration_metrics"][key])) for key in recomputed); epsilon = recomputed["epsilon_optimal_rate"] >= .97; regret = recomputed["mean_selected_oracle_regret"] <= .01; passed = epsilon and regret
    checks = {"schema_status": report.get("schema") == "worldmodel.round732.selector-calibration-gate.v1" and report.get("status") == "calibration_gate_complete_pending_independent_verification", "result_identity": stored_id == canonical_id(report), "selection_bound": report.get("selection_freeze_id") == selection.get("freeze_id") and report.get("selection_verification_evidence_id") == selection_verification.get("evidence_id") and selection_verification.get("status") == "passed",
        "training_bound": report.get("round731_training_result_id") == training.get("result_id"), "tensor_bound": report.get("tensor_manifest_id") == manifest.get("manifest_id") and report.get("calibration_artifact_sha256") == sha256(path) == manifest["artifacts"]["calibration"]["sha256"], "rule_frozen": report.get("chosen_rule") == selection.get("chosen_rule"),
        "metrics_recomputed": exact, "gates_recomputed": report.get("epsilon_gate_passed") == epsilon is False and report.get("regret_gate_passed") == regret is False and report.get("all_calibration_gates_passed") == passed is False and report.get("new_outer_collection_permission") == "denied",
        "role_firewall": report.get("accessed_role_files") == ["calibration.npz"] and report.get("forbidden_role_files_accessed") == [], "outer_firewall": report.get("previously_opened_outer_blocks_used") is False, "acceptance_hardware_firewall": report.get("round684_seeds_opened") is False and report.get("hardware_dispatch_count") == 0}
    checks = {key: bool(value) for key, value in checks.items()}; evidence = {"schema": "worldmodel.round732.selector-calibration-verification.v1", "round": 732, "status": "verified_rejected" if all(checks.values()) and not passed else "verified_accepted" if all(checks.values()) else "verification_failed", "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks,
        "calibration_result_id": stored_id, "calibration_metrics": recomputed, "all_calibration_gates_passed": passed, "new_outer_collection_permission": "granted" if passed else "denied", "round684_seeds_opened": False}
    evidence["evidence_id"] = canonical_id(evidence); (build / "calibration-verification.json").write_text(json.dumps(evidence, indent=2) + "\n"); print(json.dumps(evidence, indent=2))
    if not all(checks.values()): raise SystemExit(1)


if __name__ == "__main__": main()
