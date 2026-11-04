from __future__ import annotations

import json
from pathlib import Path

from select_round734_bayesian_filter import load
from src.round680_decision_head import canonical_id, sha256
from src.round734_bayesian_contact_mode_filter import evaluate_filter


def main() -> None:
    root = Path(__file__).resolve().parent
    directory = root / "data/round734-latent-rollout-tensors"
    build = root / "build-round734-bayesian-filter"
    report = json.loads((build / "calibration-result.json").read_text())
    stored_id = report.pop("result_id")
    freeze = json.loads((build / "selection-freeze.json").read_text())
    selection_verification = json.loads((build / "selection-verification.json").read_text())
    manifest = json.loads((directory / "manifest.json").read_text())
    tensor_verification = json.loads((directory / "verification.json").read_text())
    path = directory / "calibration.npz"
    value = evaluate_filter(load(path), freeze["chosen_temperature"], freeze["chosen_persistence"])
    close = lambda a, b: abs(a - b) <= 2e-5
    exact = all(
        (value[key] == report["calibration_metrics"][key] if isinstance(value[key], int) else close(value[key], report["calibration_metrics"][key]))
        for key in value
    )
    epsilon = value["epsilon_optimal_rate"] >= 0.97
    regret = value["mean_selected_oracle_regret"] <= 0.01
    entropy = value["mean_entropy_decrease"] > 0.0
    passed = epsilon and regret and entropy
    expected_permission = "pending_independent_verification" if passed else "denied"
    checks = {
        "schema_status": report.get("schema") == "worldmodel.round734.bayesian-filter-calibration-gate.v1" and report.get("status") == "calibration_complete_pending_independent_verification",
        "result_identity": stored_id == canonical_id(report),
        "selection_bound": report.get("selection_freeze_id") == freeze.get("freeze_id") and report.get("selection_verification_evidence_id") == selection_verification.get("evidence_id") and selection_verification.get("status") == "passed",
        "tensor_bound": report.get("tensor_manifest_id") == manifest.get("manifest_id") and tensor_verification.get("status") == "passed" and report.get("calibration_artifact_sha256") == sha256(path) == manifest["artifacts"]["calibration"]["sha256"],
        "hyperparameters_frozen": report.get("chosen_temperature") == freeze.get("chosen_temperature") and report.get("chosen_persistence") == freeze.get("chosen_persistence"),
        "metrics_recomputed": exact,
        "gates_recomputed": report.get("epsilon_gate_passed") == epsilon and report.get("regret_gate_passed") == regret and report.get("entropy_gate_passed") == entropy and report.get("all_calibration_gates_passed") == passed and report.get("new_outer_collection_permission") == expected_permission,
        "causal_action_matching": value["maximum_executed_action_match_error"] == 0,
        "role_firewall": report.get("accessed_role_files") == ["calibration.npz"] and report.get("forbidden_role_files_accessed") == [],
        "outer_firewall": report.get("previously_opened_outer_blocks_used") is False,
        "acceptance_hardware_firewall": report.get("round684_seeds_opened") is False and report.get("hardware_dispatch_count") == 0,
    }
    checks = {key: bool(item) for key, item in checks.items()}
    evidence = {
        "schema": "worldmodel.round734.bayesian-filter-calibration-verification.v1",
        "round": 734,
        "status": "verified_accepted" if all(checks.values()) and passed else "verified_rejected" if all(checks.values()) else "verification_failed",
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "calibration_result_id": stored_id,
        "calibration_metrics": value,
        "all_calibration_gates_passed": passed,
        "new_outer_collection_permission": "granted" if passed else "denied",
        "fresh_closed_loop_permission": "granted" if passed else "denied",
        "round684_seeds_opened": False,
    }
    evidence["evidence_id"] = canonical_id(evidence)
    (build / "calibration-verification.json").write_text(json.dumps(evidence, indent=2) + "\n")
    print(json.dumps(evidence, indent=2))
    if not all(checks.values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
