from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
FAILED_PATH = ROOT / "build-round676-evaluation" / "protected-evaluator-preflight.json"
PREFLIGHT_PATH = ROOT / "build-round676-evaluation" / "protected-evaluator-preflight-attempt-2.json"
RUNNER_PATH = ROOT / "evaluate_round676_protected_once.py"
PROTOCOL_PATH = ROOT / "specs" / "round676_evaluation_protocol.json"
CUSTODY_PATH = ROOT / "build-round676-evaluation" / "evaluation-custody.json"
CALIBRATION_PATH = ROOT / "build-round676-evaluation" / "calibration-result.json"
DECISION_RULE_PATH = ROOT / "build-round676-evaluation" / "decision-rule-seal.json"
OUT_PATH = ROOT / "build-round676-evaluation" / "protected-evaluator-preflight-verification.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode()).hexdigest()


def main() -> None:
    failed = json.loads(FAILED_PATH.read_text(encoding="utf-8"))
    preflight = json.loads(PREFLIGHT_PATH.read_text(encoding="utf-8"))
    protocol = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))
    custody = json.loads(CUSTODY_PATH.read_text(encoding="utf-8"))
    calibration = json.loads(CALIBRATION_PATH.read_text(encoding="utf-8"))
    decision_rule = json.loads(DECISION_RULE_PATH.read_text(encoding="utf-8"))
    expected_count = sum(len(rows[role]) for role in protocol["evaluation_order"][1:] for rows in custody["role_episode_ids"].values())
    checks = {
        "failed_attempt_preserved": failed["passed"] is False and preflight["supersedes_failed_preflight_evidence_id"] == failed["evidence_id"],
        "preflight_passed_all_checks": preflight["passed"] and preflight["checks_passed"] == preflight["checks_total"] == 28 and all(preflight["checks"].values()),
        "preflight_identity": preflight["evidence_id"] == canonical({key: value for key, value in preflight.items() if key != "evidence_id"}),
        "runner_exact": preflight["runner_sha256"] == sha(RUNNER_PATH),
        "protocol_exact": preflight["protocol_sha256"] == sha(PROTOCOL_PATH),
        "custody_exact": preflight["custody_id"] == custody["custody_id"],
        "calibration_exact": preflight["calibration_id"] == calibration["calibration_id"],
        "decision_rule_exact": preflight["decision_rule_id"] == decision_rule["decision_rule_id"],
        "role_order_exact": preflight["expected_role_order"] == protocol["evaluation_order"][1:] == ["within_domain_test", "stress_test", "decision_test"],
        "episode_count_exact": preflight["expected_protected_episode_count"] == expected_count == 90,
        "no_artifacts_at_preflight": preflight["authorization_present"] is False and preflight["receipt_present"] is False and preflight["protected_result_present"] is False,
        "protected_closed": preflight["protected_open_count"] == custody["protected_open_count"] == decision_rule["protected_open_count"] == 0,
    }
    passed = all(checks.values())
    evidence = {
        "schema_version": 1, "round": 676, "gate": "protected_evaluator_preflight_verification",
        "passed": passed, "checks_passed": sum(checks.values()), "checks_total": len(checks), "checks": checks,
        "preflight_evidence_id": preflight["evidence_id"], "protected_open_count": 0,
        "claim_boundary": "Static preflight integrity only; protected values, verdict, hardware, safety, deployment, and physical execution remain unopened.",
    }
    evidence["evidence_id"] = canonical(evidence)
    OUT_PATH.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: evidence[key] for key in ("passed", "checks_passed", "checks_total", "preflight_evidence_id", "evidence_id")}, indent=2))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
