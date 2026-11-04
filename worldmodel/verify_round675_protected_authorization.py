from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
AUTH_PATH = ROOT / "build-round675-evaluation" / "protected-authorization.json"
PREFLIGHT_PATH = ROOT / "build-round675-evaluation" / "protected-evaluator-preflight-attempt-2.json"
PREFLIGHT_VERIFY_PATH = ROOT / "build-round675-evaluation" / "protected-evaluator-preflight-verification.json"
CUSTODY_PATH = ROOT / "build-round675-evaluation" / "evaluation-custody.json"
CALIBRATION_PATH = ROOT / "build-round675-evaluation" / "calibration-result.json"
PROTOCOL_PATH = ROOT / "specs" / "round675_evaluation_protocol.json"
RUNNER_PATH = ROOT / "evaluate_round675_protected_once.py"
RECEIPT_PATH = ROOT / "build-round675-evaluation" / "protected-consumption-receipt.json"
RESULT_PATH = ROOT / "build-round675-evaluation" / "protected-result.json"
OUT_PATH = ROOT / "build-round675-evaluation" / "protected-authorization-verification.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def main() -> None:
    if OUT_PATH.exists():
        raise FileExistsError("protected authorization verification is one-shot")
    authorization = json.loads(AUTH_PATH.read_text(encoding="utf-8"))
    preflight = json.loads(PREFLIGHT_PATH.read_text(encoding="utf-8"))
    preflight_verify = json.loads(PREFLIGHT_VERIFY_PATH.read_text(encoding="utf-8"))
    custody = json.loads(CUSTODY_PATH.read_text(encoding="utf-8"))
    calibration = json.loads(CALIBRATION_PATH.read_text(encoding="utf-8"))
    protocol = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))
    payload = {key: value for key, value in authorization.items() if key != "authorization_id"}
    expected = {role: {task: rows[role] for task, rows in custody["role_episode_ids"].items()} for role in protocol["evaluation_order"][1:]}
    flattened = [(role, task, episode) for role, tasks in authorization["authorized_episode_ids"].items() for task, rows in tasks.items() for episode in rows]
    checks = {
        "authorization_identity_exact": authorization["authorization_id"] == canonical(payload),
        "runner_exact": authorization["runner_sha256"] == preflight["runner_sha256"] == sha(RUNNER_PATH),
        "protocol_exact": authorization["protocol_sha256"] == preflight["protocol_sha256"] == sha(PROTOCOL_PATH),
        "custody_exact": authorization["custody_id"] == custody["custody_id"],
        "calibration_exact": authorization["calibration_id"] == calibration["calibration_id"],
        "preflight_chain_exact": authorization["protected_preflight_evidence_id"] == preflight["evidence_id"] and authorization["protected_preflight_verification_evidence_id"] == preflight_verify["evidence_id"] and preflight_verify["passed"] is True,
        "one_use_open": authorization["authorized"] is True and authorization["consumed"] is False and authorization["retry_authorized"] is False,
        "role_order_exact": authorization["authorized_role_order"] == ["within_domain_test", "stress_test", "decision_test"],
        "episode_mapping_exact": authorization["authorized_episode_ids"] == expected,
        "exact_45_unique_keys": authorization["authorized_episode_count"] == len(flattened) == len(set(flattened)) == 45,
        "threshold_refit_closed": authorization["threshold_refit_authorized"] is False,
        "model_selection_closed": authorization["model_or_checkpoint_selection_authorized"] is False,
        "atomic_verdict_required": authorization["atomic_conjunctive_verdict_required"] is True,
        "receipt_precedes_open": authorization["receipt_required_before_hdf5_group_open"] is True,
        "zero_pre_authorization_open": authorization["protected_open_count_before_authorization"] == 0,
        "no_receipt_or_result": not RECEIPT_PATH.exists() and not RESULT_PATH.exists(),
        "claim_boundary_nonphysical": "no hardware competence" in authorization["claim_boundary"].lower() and "physical execution authority" in authorization["claim_boundary"].lower(),
    }
    passed = all(checks.values())
    result = {
        "schema_version": 1,
        "round": 675,
        "gate": "protected_authorization_independent_verification",
        "passed": passed,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "authorization_id": authorization["authorization_id"],
        "protected_open_count": 0,
        "claim_boundary": "Exactly 45 protected episodes may be opened once; hardware, safety, deployment, and physical execution authority remain absent.",
    }
    result["evidence_id"] = canonical(result)
    OUT_PATH.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: result[key] for key in ["passed", "checks_passed", "checks_total", "authorization_id", "evidence_id"]}, indent=2))
    if not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
