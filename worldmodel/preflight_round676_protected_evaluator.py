from __future__ import annotations

import ast
import hashlib
import json
import math
from pathlib import Path

from evaluate_round675_protected_once import finite_tree, physics_composite, wilson_lower


ROOT = Path(__file__).resolve().parent
RUNNER_PATH = ROOT / "evaluate_round676_protected_once.py"
PROTOCOL_PATH = ROOT / "specs" / "round676_evaluation_protocol.json"
CUSTODY_PATH = ROOT / "build-round676-evaluation" / "evaluation-custody.json"
CALIBRATION_PATH = ROOT / "build-round676-evaluation" / "calibration-result.json"
CALIBRATION_VERIFY_PATH = ROOT / "build-round676-evaluation" / "calibration-result-verification.json"
DECISION_RULE_PATH = ROOT / "build-round676-evaluation" / "decision-rule-seal.json"
DECISION_VERIFY_PATH = ROOT / "build-round676-evaluation" / "decision-rule-verification.json"
AUTH_PATH = ROOT / "build-round676-evaluation" / "protected-authorization.json"
RECEIPT_PATH = ROOT / "build-round676-evaluation" / "protected-consumption-receipt.json"
RESULT_PATH = ROOT / "build-round676-evaluation" / "protected-result.json"
FAILED_OUT_PATH = ROOT / "build-round676-evaluation" / "protected-evaluator-preflight.json"
OUT_PATH = ROOT / "build-round676-evaluation" / "protected-evaluator-preflight-attempt-2.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode()).hexdigest()


def main() -> None:
    protocol = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))
    custody = json.loads(CUSTODY_PATH.read_text(encoding="utf-8"))
    calibration = json.loads(CALIBRATION_PATH.read_text(encoding="utf-8"))
    calibration_verify = json.loads(CALIBRATION_VERIFY_PATH.read_text(encoding="utf-8"))
    decision_rule = json.loads(DECISION_RULE_PATH.read_text(encoding="utf-8"))
    decision_verify = json.loads(DECISION_VERIFY_PATH.read_text(encoding="utf-8"))
    source = RUNNER_PATH.read_text(encoding="utf-8")
    tree = ast.parse(source)
    calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)]
    loader_calls = [node for node in calls if isinstance(node.func, ast.Name) and node.func.id == "load_role_episode"]
    consume_line = next(node.lineno for node in calls if isinstance(node.func, ast.Name) and node.func.id == "consume_authorization")
    loader_line = loader_calls[0].lineno if len(loader_calls) == 1 else -1
    expected_roles = ["within_domain_test", "stress_test", "decision_test"]
    expected_keys = [(role, task, episode) for role in expected_roles for task, rows in custody["role_episode_ids"].items() for episode in rows[role]]
    gate_keys = {
        "all_outputs_finite", "within_episode_conformal_coverage", "one_step_primary_vs_persistence",
        "one_step_primary_vs_state_only", "one_step_primary_vs_permuted_action", "horizon8_primary_vs_one_step_only",
        "physics_composite_primary_vs_no_physics", "shared_vs_specialist_horizon8_each_task",
        "calibrated_interval_coverage", "stress_designated_median_vs_within",
        "action_identification_wilson_lower", "action_identification_mean_true_advantage",
    }
    checks = {
        "calibration_verified_exact": calibration_verify["passed"] and calibration_verify["calibration_id"] == calibration["calibration_id"],
        "decision_rule_verified_exact": decision_verify["passed"] and decision_verify["decision_rule_id"] == decision_rule["decision_rule_id"],
        "calibration_protocol_custody_bound": calibration["protocol_sha256"] == sha(PROTOCOL_PATH) and calibration["custody_id"] == custody["custody_id"],
        "exact_ninety_protected_keys": len(expected_keys) == len(set(expected_keys)) == 90,
        "role_order_frozen": protocol["evaluation_order"][1:] == expected_roles and 'role_order = ["within_domain_test", "stress_test", "decision_test"]' in source,
        "no_protected_artifact_exists": not AUTH_PATH.exists() and not RECEIPT_PATH.exists() and not RESULT_PATH.exists(),
        "one_loader_call_role_guarded": len(loader_calls) == 1 and isinstance(loader_calls[0].args[3], ast.Name) and loader_calls[0].args[3].id == "role",
        "receipt_consumed_before_loader": consume_line < loader_line and "consumed_before_hdf5_group_open" in source,
        "native_arrays_committed": "array_commitment(value)" in source and "commitments.append" in source,
        "within_mapping_complete": all(token in source for token in ("base_no_ranking_h1", "state_only_h1", "permuted_action_h1", "one_step_only_h8", "no_physics_h1", "specialist_h8", "calibrated_interval")),
        "stress_mapping_exact": 'role == "stress_test"' in source and "stress_designated_median_vs_within_ratio" in source,
        "decision_mapping_exact": "ranked_action = action_identification(primary" in source and "base_action = action_identification(base_no_ranking" in source,
        "calibration_thresholds_reused": 'thresholds = calibration["rollout_conformal_thresholds"]' in source and "threshold_refit_performed\": False" in source,
        "variance_temperature_reused": 'calibration["variance_temperature"][task]' in source,
        "decision_rule_authorization_guard": 'authorization["decision_rule_id"]' in source and 'decision_rule["decision_rule_id"]' in source,
        "all_numeric_acceptance_limits_referenced": all(key in source for key, value in protocol["acceptance"].items() if isinstance(value, (int, float)) and not isinstance(value, bool)),
        "boolean_acceptance_semantics_exact": 'statistics["action_identification_wilson_lower"] > protocol["action_identification"]["chance_rate"]' in source and 'statistics["action_identification_mean_true_advantage"] > 0.0' in source and "verdict_passed = all(gates.values())" in source,
        "twelve_atomic_gates_declared": all(f'"{key}"' in source for key in gate_keys) and "verdict_passed = all(gates.values())" in source,
        "attribution_diagnostics_report_only": set(protocol["attribution_diagnostics"]) == {"ranked_primary_vs_base_no_ranking_one_step_ratio", "ranked_primary_vs_base_no_ranking_action_accuracy_difference", "ranked_primary_vs_base_no_ranking_mean_true_advantage_difference"} and "attribution_diagnostics" in source and all(key not in source[source.index("gates = {"):source.index("verdict_passed =")] for key in protocol["attribution_diagnostics"]),
        "physics_formula_probe_exact": physics_composite({"object_position_rmse_m": 0.01, "quaternion_angle_rad": math.pi, "static_drift_m": 0.01}) == 1.0,
        "wilson_probe_valid": 0.7 < wilson_lower(80, 100) < 0.8,
        "finite_tree_rejects_nonfinite": finite_tree({"a": [1.0, float("inf")]}) is False,
        "no_optimizer_backward_or_training": all(token not in source for token in ("torch.optim", ".backward(", "optimizer.step", ".train()")),
        "inference_only": "torch.inference_mode()" in source,
        "all_eleven_custodied_models_loaded": 'for row in custody["models"]' in source and len(custody["models"]) == 11,
        "model_selection_and_retry_closed": "model_or_checkpoint_selection_performed\": False" in source and "retry_authorized\": False" in source,
        "claim_ceiling_and_forbidden_claims_copied": "maximum_positive_claim_if_accepted" in source and 'protocol["claims_forbidden"]' in source,
        "protected_authority_preflight_closed": protocol["protected_open_authorized"] is False and custody["protected_open_count"] == 0 and decision_rule["protected_open_authorized"] is False,
    }
    passed = all(checks.values())
    result = {
        "schema_version": 1, "round": 676, "gate": "protected_evaluator_static_preflight", "attempt": 2,
        "supersedes_failed_preflight_evidence_id": json.loads(FAILED_OUT_PATH.read_text(encoding="utf-8"))["evidence_id"],
        "passed": passed, "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks,
        "runner_sha256": sha(RUNNER_PATH), "protocol_sha256": sha(PROTOCOL_PATH), "custody_id": custody["custody_id"],
        "calibration_id": calibration["calibration_id"], "calibration_verification_evidence_id": calibration_verify["evidence_id"],
        "decision_rule_id": decision_rule["decision_rule_id"], "decision_rule_verification_evidence_id": decision_verify["evidence_id"],
        "expected_role_order": expected_roles, "expected_protected_episode_count": len(expected_keys),
        "authorization_present": False, "receipt_present": False, "protected_result_present": False, "protected_open_count": 0,
        "claim_boundary": "Static protected-evaluator mechanics only; no protected value access, verdict, capability claim, or physical authority.",
    }
    result["evidence_id"] = canonical(result)
    OUT_PATH.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: result[key] for key in ("passed", "checks_passed", "checks_total", "runner_sha256", "evidence_id")}, indent=2))
    if not passed:
        print(json.dumps({"failed_checks": [name for name, value in checks.items() if not value]}, indent=2))
        raise SystemExit(1)


if __name__ == "__main__":
    main()
