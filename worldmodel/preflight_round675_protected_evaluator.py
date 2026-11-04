from __future__ import annotations

import ast
import hashlib
import json
import math
from pathlib import Path

from evaluate_round675_protected_once import finite_tree, physics_composite, wilson_lower


ROOT = Path(__file__).resolve().parent
RUNNER_PATH = ROOT / "evaluate_round675_protected_once.py"
PROTOCOL_PATH = ROOT / "specs" / "round675_evaluation_protocol.json"
CUSTODY_PATH = ROOT / "build-round675-evaluation" / "evaluation-custody.json"
CALIBRATION_PATH = ROOT / "build-round675-evaluation" / "calibration-result.json"
CALIBRATION_VERIFY_PATH = ROOT / "build-round675-evaluation" / "calibration-result-verification.json"
AUTH_PATH = ROOT / "build-round675-evaluation" / "protected-authorization.json"
RECEIPT_PATH = ROOT / "build-round675-evaluation" / "protected-consumption-receipt.json"
RESULT_PATH = ROOT / "build-round675-evaluation" / "protected-result.json"
OUT_PATH = ROOT / "build-round675-evaluation" / "protected-evaluator-preflight-attempt-2.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def main() -> None:
    if OUT_PATH.exists():
        raise FileExistsError("protected evaluator preflight is one-shot")
    protocol = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))
    custody = json.loads(CUSTODY_PATH.read_text(encoding="utf-8"))
    calibration = json.loads(CALIBRATION_PATH.read_text(encoding="utf-8"))
    calibration_verify = json.loads(CALIBRATION_VERIFY_PATH.read_text(encoding="utf-8"))
    source = RUNNER_PATH.read_text(encoding="utf-8")
    tree = ast.parse(source)
    calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)]
    loader_calls = [node for node in calls if isinstance(node.func, ast.Name) and node.func.id == "load_role_episode"]
    consume_line = next(node.lineno for node in calls if isinstance(node.func, ast.Name) and node.func.id == "consume_authorization")
    loader_line = loader_calls[0].lineno if len(loader_calls) == 1 else -1
    expected_roles = ["within_domain_test", "stress_test", "decision_test"]
    expected_keys = [(role, task, episode) for role in expected_roles for task, rows in custody["role_episode_ids"].items() for episode in rows[role]]
    acceptance_keys = {
        "all_outputs_finite",
        "within_episode_conformal_coverage",
        "one_step_primary_vs_persistence",
        "one_step_primary_vs_state_only",
        "one_step_primary_vs_permuted_action",
        "horizon8_primary_vs_one_step_only",
        "physics_composite_primary_vs_no_physics",
        "shared_vs_specialist_horizon8_each_task",
        "calibrated_interval_coverage",
        "stress_designated_median_vs_within",
        "action_identification_wilson_lower",
        "action_identification_mean_true_advantage",
    }
    synthetic_physics = physics_composite({"object_position_rmse_m": 0.01, "quaternion_angle_rad": math.pi, "static_drift_m": 0.01})
    synthetic_wilson = wilson_lower(80, 100)
    checks = {
        "calibration_verified_exact": calibration_verify["passed"] is True and calibration_verify["calibration_id"] == calibration["calibration_id"],
        "calibration_and_protocol_bound": calibration["protocol_sha256"] == sha(PROTOCOL_PATH) and calibration["custody_id"] == custody["custody_id"],
        "exact_45_protected_keys": len(expected_keys) == len(set(expected_keys)) == 45,
        "role_order_frozen": protocol["evaluation_order"][1:] == expected_roles and 'role_order = ["within_domain_test", "stress_test", "decision_test"]' in source,
        "no_protected_artifact_exists": not AUTH_PATH.exists() and not RECEIPT_PATH.exists() and not RESULT_PATH.exists(),
        "one_loader_call_role_guarded": len(loader_calls) == 1 and isinstance(loader_calls[0].args[3], ast.Name) and loader_calls[0].args[3].id == "role",
        "receipt_consumed_before_loader": consume_line < loader_line and "consumed_before_hdf5_group_open" in source,
        "native_arrays_committed": "array_commitment(value)" in source and "episode_commitments" in source,
        "within_mapping_complete": all(token in source for token in ["state_only_h1", "permuted_action_h1", "one_step_only_h8", "no_physics_h1", "specialist_h8", "calibrated_interval"]),
        "stress_mapping_exact": 'role == "stress_test"' in source and "stress_h8_median" in source,
        "decision_mapping_exact": "action_identification(primary" in source and "decision_correct" in source and "decision_advantage" in source,
        "calibration_thresholds_reused": 'thresholds = calibration["rollout_conformal_thresholds"]' in source and "threshold_refit_performed\": False" in source,
        "variance_temperature_reused": 'calibration["variance_temperature"][task]' in source,
        "all_frozen_acceptance_limits_referenced": all(key in source for key in protocol["acceptance"] if key != "all_outputs_finite" and key != "conjunctive"),
        "twelve_atomic_gates_declared": all(f'"{key}"' in source for key in acceptance_keys) and "verdict_passed = all(gates.values())" in source,
        "physics_formula_probe_exact": synthetic_physics == 1.0,
        "wilson_probe_valid": 0.7 < synthetic_wilson < 0.8,
        "finite_tree_rejects_nonfinite": finite_tree({"a": [1.0, float("inf")]}) is False,
        "no_optimizer_backward_or_training": all(token not in source for token in ["torch.optim", ".backward(", "optimizer.step", ".train()"]),
        "inference_only": "torch.inference_mode()" in source,
        "all_ten_custodied_models_loaded": 'for row in custody["models"]' in source,
        "model_selection_and_retry_closed": "model_or_checkpoint_selection_performed\": False" in source and "retry_authorized\": False" in source,
        "claim_ceiling_and_forbidden_claims_copied": "maximum_positive_claim_if_accepted" in source and 'protocol["claims_forbidden"]' in source,
        "protected_authority_preflight_closed": protocol["protected_open_authorized"] is False and custody["protected_open_count"] == 0,
    }
    passed = all(checks.values())
    result = {
        "schema_version": 1,
        "round": 675,
        "gate": "protected_evaluator_static_preflight",
        "attempt": 2,
        "supersedes_failed_preflight_evidence_id": "9ea3f6e4d29482ef1bf6886f91874cf6183845af84a025a8f7dcd7cbcaa07c3b",
        "passed": passed,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "runner_sha256": sha(RUNNER_PATH),
        "protocol_sha256": sha(PROTOCOL_PATH),
        "custody_id": custody["custody_id"],
        "calibration_id": calibration["calibration_id"],
        "calibration_verification_evidence_id": calibration_verify["evidence_id"],
        "expected_role_order": expected_roles,
        "expected_protected_episode_count": len(expected_keys),
        "authorization_present": False,
        "receipt_present": False,
        "protected_result_present": False,
        "protected_open_count": 0,
        "claim_boundary": "Static protected-evaluator mechanics only; no protected value access, verdict, capability claim, or physical authority.",
    }
    result["evidence_id"] = canonical(result)
    OUT_PATH.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: result[key] for key in ["passed", "checks_passed", "checks_total", "runner_sha256", "evidence_id"]}, indent=2))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
