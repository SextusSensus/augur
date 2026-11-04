from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
FAILED_PATH = ROOT / "build-round675-evaluation" / "protected-evaluator-preflight.json"
PREFLIGHT_PATH = ROOT / "build-round675-evaluation" / "protected-evaluator-preflight-attempt-2.json"
RUNNER_PATH = ROOT / "evaluate_round675_protected_once.py"
PROTOCOL_PATH = ROOT / "specs" / "round675_evaluation_protocol.json"
CUSTODY_PATH = ROOT / "build-round675-evaluation" / "evaluation-custody.json"
CALIBRATION_PATH = ROOT / "build-round675-evaluation" / "calibration-result.json"
CALIBRATION_VERIFY_PATH = ROOT / "build-round675-evaluation" / "calibration-result-verification.json"
AUTH_PATH = ROOT / "build-round675-evaluation" / "protected-authorization.json"
RECEIPT_PATH = ROOT / "build-round675-evaluation" / "protected-consumption-receipt.json"
RESULT_PATH = ROOT / "build-round675-evaluation" / "protected-result.json"
OUT_PATH = ROOT / "build-round675-evaluation" / "protected-evaluator-preflight-verification.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def main() -> None:
    if OUT_PATH.exists():
        raise FileExistsError("protected preflight verification is one-shot")
    failed = json.loads(FAILED_PATH.read_text(encoding="utf-8"))
    preflight = json.loads(PREFLIGHT_PATH.read_text(encoding="utf-8"))
    protocol = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))
    custody = json.loads(CUSTODY_PATH.read_text(encoding="utf-8"))
    calibration = json.loads(CALIBRATION_PATH.read_text(encoding="utf-8"))
    calibration_verify = json.loads(CALIBRATION_VERIFY_PATH.read_text(encoding="utf-8"))
    payload = {key: value for key, value in preflight.items() if key != "evidence_id"}
    protected_ids = [(role, task, episode) for role in protocol["evaluation_order"][1:] for task, rows in custody["role_episode_ids"].items() for episode in rows[role]]
    source = RUNNER_PATH.read_text(encoding="utf-8")
    checks = {
        "preflight_identity_exact": preflight["evidence_id"] == canonical(payload),
        "preflight_all_checks_pass": preflight["passed"] is True and preflight["checks_passed"] == preflight["checks_total"] == 24 and all(preflight["checks"].values()),
        "failed_attempt_preserved": failed["passed"] is False and preflight["supersedes_failed_preflight_evidence_id"] == failed["evidence_id"],
        "failed_attempt_single_binding_failure": [key for key, value in failed["checks"].items() if not value] == ["all_frozen_acceptance_limits_referenced"],
        "runner_hash_exact": preflight["runner_sha256"] == sha(RUNNER_PATH),
        "protocol_hash_exact": preflight["protocol_sha256"] == sha(PROTOCOL_PATH),
        "custody_exact": preflight["custody_id"] == custody["custody_id"],
        "calibration_exact_and_verified": preflight["calibration_id"] == calibration["calibration_id"] and preflight["calibration_verification_evidence_id"] == calibration_verify["evidence_id"] and calibration_verify["passed"] is True,
        "exact_role_order": preflight["expected_role_order"] == protocol["evaluation_order"][1:] == ["within_domain_test", "stress_test", "decision_test"],
        "exact_45_unique_protected_keys": preflight["expected_protected_episode_count"] == len(protected_ids) == len(set(protected_ids)) == 45,
        "all_boolean_policies_bound": all(f'limits["{key}"]' in source for key in ["all_outputs_finite", "action_identification_wilson_lower_strictly_above_chance", "action_identification_mean_true_advantage_strictly_positive", "conjunctive"]),
        "atomic_verdict_exact": "verdict_passed = all(gates.values())" in source and '"accepted" if verdict_passed else "rejected"' in source,
        "receipt_before_loader": source.index("receipt = consume_authorization") < source.index("episode = load_role_episode"),
        "thresholds_immutable": 'thresholds = calibration["rollout_conformal_thresholds"]' in source and '"threshold_refit_performed": False' in source,
        "model_selection_closed": '"model_or_checkpoint_selection_performed": False' in source,
        "zero_retry": '"retry_authorized": False' in source,
        "no_protected_artifacts": not AUTH_PATH.exists() and not RECEIPT_PATH.exists() and not RESULT_PATH.exists(),
        "protected_open_zero": preflight["protected_open_count"] == custody["protected_open_count"] == 0,
        "claim_boundary_nonphysical": "no protected value access" in preflight["claim_boundary"].lower() and "physical authority" in preflight["claim_boundary"].lower(),
    }
    passed = all(checks.values())
    result = {
        "schema_version": 1,
        "round": 675,
        "gate": "protected_evaluator_preflight_independent_verification",
        "passed": passed,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "preflight_evidence_id": preflight["evidence_id"],
        "runner_sha256": sha(RUNNER_PATH),
        "protocol_sha256": sha(PROTOCOL_PATH),
        "custody_id": custody["custody_id"],
        "calibration_id": calibration["calibration_id"],
        "protected_open_count": 0,
        "claim_boundary": "Protected evaluator mechanics are verified; value access, verdict, hardware, safety, deployment, and physical execution remain unopened.",
    }
    result["evidence_id"] = canonical(result)
    OUT_PATH.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: result[key] for key in ["passed", "checks_passed", "checks_total", "preflight_evidence_id", "evidence_id"]}, indent=2))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
