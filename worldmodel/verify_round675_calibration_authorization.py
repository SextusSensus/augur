from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
AUTH_PATH = ROOT / "build-round675-evaluation" / "calibration-authorization.json"
PREFLIGHT_PATH = ROOT / "build-round675-evaluation" / "calibration-runner-preflight.json"
CUSTODY_PATH = ROOT / "build-round675-evaluation" / "evaluation-custody.json"
PROTOCOL_PATH = ROOT / "specs" / "round675_evaluation_protocol.json"
RUNNER_PATH = ROOT / "calibrate_round675_once.py"
RECEIPT_PATH = ROOT / "build-round675-evaluation" / "calibration-consumption-receipt.json"
RESULT_PATH = ROOT / "build-round675-evaluation" / "calibration-result.json"
OUT_PATH = ROOT / "build-round675-evaluation" / "calibration-authorization-verification-attempt-2.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def main() -> None:
    if OUT_PATH.exists():
        raise FileExistsError("calibration authorization verification is one-shot")
    authorization = json.loads(AUTH_PATH.read_text(encoding="utf-8"))
    preflight = json.loads(PREFLIGHT_PATH.read_text(encoding="utf-8"))
    custody = json.loads(CUSTODY_PATH.read_text(encoding="utf-8"))
    protocol = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))
    identity_payload = {key: value for key, value in authorization.items() if key != "authorization_id"}
    protected = {role for rows in custody["role_episode_ids"].values() for role in rows if role != "development_calibration"}
    authorized_flat = [(task, episode) for task, rows in authorization["authorized_episode_ids"].items() for episode in rows]
    expected_flat = [(task, episode) for task, rows in custody["role_episode_ids"].items() for episode in rows["development_calibration"]]
    checks = {
        "authorization_identity_exact": authorization["authorization_id"] == canonical(identity_payload),
        "runner_exact": authorization["runner_sha256"] == preflight["runner_sha256"] == sha(RUNNER_PATH),
        "protocol_exact": authorization["protocol_sha256"] == preflight["protocol_sha256"] == sha(PROTOCOL_PATH),
        "custody_exact": authorization["custody_id"] == preflight["custody_id"] == custody["custody_id"],
        "preflight_exact_and_passed": preflight["passed"] is True and authorization["calibration_runner_preflight_evidence_id"] == preflight["evidence_id"],
        "one_use_open": authorization["authorized"] is True and authorization["consumed"] is False and authorization["retry_authorized"] is False,
        "exact_fifteen_episode_keys": authorization["authorized_episode_count"] == len(authorized_flat) == 15 and authorized_flat == expected_flat,
        "authorized_role_exact": authorization["authorized_role"] == "development_calibration",
        "protected_roles_known_and_closed": protected == {"within_domain_test", "stress_test", "decision_test"} and authorization["protected_roles_authorized"] is False,
        "model_selection_closed": authorization["model_selection_authorized"] is False and authorization["checkpoint_selection"] == "frozen terminal primary ensemble only",
        "receipt_precedes_open": authorization["receipt_required_before_hdf5_group_open"] is True,
        "zero_pre_authorization_opens": authorization["calibration_open_count_before_authorization"] == authorization["protected_open_count_before_authorization"] == 0,
        "no_receipt_or_result_yet": not RECEIPT_PATH.exists() and not RESULT_PATH.exists(),
        "protocol_protected_authority_false": protocol["protected_open_authorized"] is False,
        "claim_boundary_noncapability": "no protected evaluation" in authorization["claim_boundary"].lower() and "physical execution authority" in authorization["claim_boundary"].lower(),
    }
    passed = all(checks.values())
    result = {
        "schema_version": 1,
        "round": 675,
        "gate": "calibration_authorization_verification",
        "attempt": 2,
        "supersedes_failed_verification_evidence_id": "0628723e9b20376a3327add703ce458afbe7a40f8d40d119b9aa1d7d8724da92",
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
    print(json.dumps({key: result[key] for key in ["passed", "checks_passed", "checks_total", "authorization_id", "evidence_id"]}, indent=2))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
