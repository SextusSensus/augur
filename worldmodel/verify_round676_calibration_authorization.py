from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
AUTH_PATH = ROOT / "build-round676-evaluation" / "calibration-authorization.json"
PREFLIGHT_PATH = ROOT / "build-round676-evaluation" / "calibration-runner-preflight.json"
CUSTODY_PATH = ROOT / "build-round676-evaluation" / "evaluation-custody.json"
PROTOCOL_PATH = ROOT / "specs" / "round676_evaluation_protocol.json"
RUNNER_PATH = ROOT / "calibrate_round676_once.py"
RECEIPT_PATH = ROOT / "build-round676-evaluation" / "calibration-consumption-receipt.json"
RESULT_PATH = ROOT / "build-round676-evaluation" / "calibration-result.json"
OUT_PATH = ROOT / "build-round676-evaluation" / "calibration-authorization-verification.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode()).hexdigest()


def main() -> None:
    authorization = json.loads(AUTH_PATH.read_text(encoding="utf-8"))
    preflight = json.loads(PREFLIGHT_PATH.read_text(encoding="utf-8"))
    custody = json.loads(CUSTODY_PATH.read_text(encoding="utf-8"))
    protocol = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))
    protected = {role for rows in custody["role_episode_ids"].values() for role in rows if role != "development_calibration"}
    authorized_flat = [(task, episode) for task, rows in authorization["authorized_episode_ids"].items() for episode in rows]
    expected_flat = [(task, episode) for task, rows in custody["role_episode_ids"].items() for episode in rows["development_calibration"]]
    checks = {
        "authorization_identity_exact": authorization["authorization_id"] == canonical({key: value for key, value in authorization.items() if key != "authorization_id"}),
        "runner_exact": authorization["runner_sha256"] == preflight["runner_sha256"] == sha(RUNNER_PATH),
        "protocol_exact": authorization["protocol_sha256"] == preflight["protocol_sha256"] == sha(PROTOCOL_PATH),
        "custody_exact": authorization["custody_id"] == preflight["custody_id"] == custody["custody_id"],
        "preflight_exact_and_passed": preflight["passed"] and authorization["calibration_runner_preflight_evidence_id"] == preflight["evidence_id"],
        "one_use_open": authorization["authorized"] is True and authorization["consumed"] is False and authorization["retry_authorized"] is False,
        "exact_thirty_episode_keys": authorization["authorized_episode_count"] == len(authorized_flat) == 30 and authorized_flat == expected_flat,
        "authorized_role_exact": authorization["authorized_role"] == "development_calibration",
        "protected_roles_known_and_closed": protected == {"within_domain_test", "stress_test", "decision_test"} and authorization["protected_roles_authorized"] is False,
        "model_selection_closed": authorization["model_selection_authorized"] is False and authorization["checkpoint_selection"] == "frozen terminal ranked primary ensemble only",
        "receipt_precedes_open": authorization["receipt_required_before_hdf5_group_open"] is True,
        "zero_pre_authorization_opens": authorization["calibration_open_count_before_authorization"] == authorization["protected_open_count_before_authorization"] == 0,
        "no_receipt_or_result_yet": not RECEIPT_PATH.exists() and not RESULT_PATH.exists(),
        "protocol_authorities_false": protocol["calibration_open_authorized"] is False and protocol["protected_open_authorized"] is False,
        "claim_boundary_noncapability": "no protected evaluation" in authorization["claim_boundary"].lower() and "physical execution authority" in authorization["claim_boundary"].lower(),
    }
    passed = all(checks.values())
    result = {
        "schema_version": 1,
        "round": 676,
        "gate": "calibration_authorization_verification",
        "passed": passed,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "authorization_id": authorization["authorization_id"],
        "calibration_open_count": 0,
        "protected_open_count": 0,
        "claim_boundary": "Calibration may execute once; protected evaluation, capability, hardware, safety, deployment, and physical authority remain closed.",
    }
    result["evidence_id"] = canonical(result)
    OUT_PATH.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: result[key] for key in ("passed", "checks_passed", "checks_total", "authorization_id", "evidence_id")}, indent=2))
    if not passed:
        print(json.dumps({"failed_checks": [name for name, value in checks.items() if not value]}, indent=2))
        raise SystemExit(1)


if __name__ == "__main__":
    main()
