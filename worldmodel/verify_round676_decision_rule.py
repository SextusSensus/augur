from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SEAL_PATH = ROOT / "build-round676-evaluation" / "decision-rule-seal.json"
PROTOCOL_PATH = ROOT / "specs" / "round676_evaluation_protocol.json"
CALIBRATION_PATH = ROOT / "build-round676-evaluation" / "calibration-result.json"
CALIBRATION_VERIFY_PATH = ROOT / "build-round676-evaluation" / "calibration-result-verification.json"
OUT_PATH = ROOT / "build-round676-evaluation" / "decision-rule-verification.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode()).hexdigest()


def main() -> None:
    seal = json.loads(SEAL_PATH.read_text(encoding="utf-8"))
    protocol = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))
    calibration = json.loads(CALIBRATION_PATH.read_text(encoding="utf-8"))
    calibration_verify = json.loads(CALIBRATION_VERIFY_PATH.read_text(encoding="utf-8"))
    checks = {
        "seal_identity": seal["decision_rule_id"] == canonical({key: value for key, value in seal.items() if key != "decision_rule_id"}),
        "protocol_exact": seal["protocol_sha256"] == sha(PROTOCOL_PATH),
        "calibration_exact": seal["calibration_id"] == calibration["calibration_id"] and seal["calibration_result_sha256"] == sha(CALIBRATION_PATH),
        "calibration_verification_exact": calibration_verify["passed"] and seal["calibration_verification_evidence_id"] == calibration_verify["evidence_id"] and seal["calibration_verification_sha256"] == sha(CALIBRATION_VERIFY_PATH),
        "models_exact": seal["primary_ensemble"] == protocol["primary_ensemble"] and seal["ablations"] == protocol["ablations"] and seal["specialists"] == protocol["specialists"],
        "thresholds_exact": seal["rollout_conformal_thresholds"] == calibration["rollout_conformal_thresholds"] and seal["variance_temperature"] == calibration["variance_temperature"],
        "acceptance_exact": seal["acceptance"] == protocol["acceptance"],
        "protected_order_exact": seal["evaluation_order"] == ["within_domain_test", "stress_test", "decision_test"],
        "conjunctive_fail_closed": seal["conjunctive"] is True and seal["single_failed_gate_rejects"] is True,
        "no_refit_or_selection": seal["threshold_refit_allowed"] is False and seal["model_or_checkpoint_selection_allowed"] is False,
        "zero_retry": seal["retry_authorized"] is False,
        "open_counts_exact": seal["calibration_open_count"] == 30 and seal["protected_open_count"] == 0,
        "protected_still_unauthorized": seal["protected_open_authorized"] is False,
    }
    passed = all(checks.values())
    evidence = {
        "schema_version": 1,
        "round": 676,
        "gate": "frozen_protected_decision_rule_verification",
        "passed": passed,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "decision_rule_id": seal["decision_rule_id"],
        "calibration_open_count": 30,
        "protected_open_count": 0,
        "claim_boundary": "Decision rule integrity only; protected verdict, hardware, safety, deployment, and physical execution remain unopened.",
    }
    evidence["evidence_id"] = canonical(evidence)
    OUT_PATH.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: evidence[key] for key in ("passed", "checks_passed", "checks_total", "decision_rule_id", "evidence_id")}, indent=2))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
