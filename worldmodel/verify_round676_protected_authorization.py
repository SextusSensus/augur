from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
AUTH_PATH = ROOT / "build-round676-evaluation" / "protected-authorization.json"
PREFLIGHT_PATH = ROOT / "build-round676-evaluation" / "protected-evaluator-preflight-attempt-2.json"
PREFLIGHT_VERIFY_PATH = ROOT / "build-round676-evaluation" / "protected-evaluator-preflight-verification.json"
CUSTODY_PATH = ROOT / "build-round676-evaluation" / "evaluation-custody.json"
CALIBRATION_PATH = ROOT / "build-round676-evaluation" / "calibration-result.json"
DECISION_RULE_PATH = ROOT / "build-round676-evaluation" / "decision-rule-seal.json"
PROTOCOL_PATH = ROOT / "specs" / "round676_evaluation_protocol.json"
RUNNER_PATH = ROOT / "evaluate_round676_protected_once.py"
RECEIPT_PATH = ROOT / "build-round676-evaluation" / "protected-consumption-receipt.json"
RESULT_PATH = ROOT / "build-round676-evaluation" / "protected-result.json"
OUT_PATH = ROOT / "build-round676-evaluation" / "protected-authorization-verification.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode()).hexdigest()


def main() -> None:
    auth = json.loads(AUTH_PATH.read_text(encoding="utf-8"))
    preflight = json.loads(PREFLIGHT_PATH.read_text(encoding="utf-8"))
    preflight_verify = json.loads(PREFLIGHT_VERIFY_PATH.read_text(encoding="utf-8"))
    custody = json.loads(CUSTODY_PATH.read_text(encoding="utf-8"))
    calibration = json.loads(CALIBRATION_PATH.read_text(encoding="utf-8"))
    decision_rule = json.loads(DECISION_RULE_PATH.read_text(encoding="utf-8"))
    protocol = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))
    expected = {role: {task: rows[role] for task, rows in custody["role_episode_ids"].items()} for role in protocol["evaluation_order"][1:]}
    checks = {
        "authorization_identity": auth["authorization_id"] == canonical({key: value for key, value in auth.items() if key != "authorization_id"}),
        "one_use_open": auth["authorized"] is True and auth["consumed"] is False and auth["retry_authorized"] is False,
        "runner_exact": auth["runner_sha256"] == preflight["runner_sha256"] == sha(RUNNER_PATH),
        "protocol_exact": auth["protocol_sha256"] == preflight["protocol_sha256"] == sha(PROTOCOL_PATH),
        "custody_exact": auth["custody_id"] == custody["custody_id"],
        "calibration_exact": auth["calibration_id"] == calibration["calibration_id"],
        "decision_rule_exact": auth["decision_rule_id"] == decision_rule["decision_rule_id"],
        "preflights_exact": preflight["passed"] and preflight_verify["passed"] and auth["protected_preflight_evidence_id"] == preflight["evidence_id"] and auth["protected_preflight_verification_evidence_id"] == preflight_verify["evidence_id"],
        "role_order_exact": auth["authorized_role_order"] == ["within_domain_test", "stress_test", "decision_test"],
        "episode_keys_exact": auth["authorized_episode_ids"] == expected and auth["authorized_episode_count"] == 90,
        "no_refit_or_selection": auth["threshold_refit_authorized"] is False and auth["model_or_checkpoint_selection_authorized"] is False,
        "atomic_and_receipt_required": auth["atomic_conjunctive_verdict_required"] is True and auth["receipt_required_before_hdf5_group_open"] is True,
        "zero_preopen": auth["protected_open_count_before_authorization"] == 0,
        "no_receipt_or_result": not RECEIPT_PATH.exists() and not RESULT_PATH.exists(),
    }
    passed = all(checks.values())
    evidence = {
        "schema_version": 1, "round": 676, "gate": "protected_authorization_verification",
        "passed": passed, "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks,
        "authorization_id": auth["authorization_id"], "protected_open_count": 0,
        "claim_boundary": "Protected execution may occur once; hardware, safety, deployment, and physical authority remain closed.",
    }
    evidence["evidence_id"] = canonical(evidence)
    OUT_PATH.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: evidence[key] for key in ("passed", "checks_passed", "checks_total", "authorization_id", "evidence_id")}, indent=2))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
