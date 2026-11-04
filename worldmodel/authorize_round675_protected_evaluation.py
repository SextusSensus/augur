from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
PREFLIGHT_PATH = ROOT / "build-round675-evaluation" / "protected-evaluator-preflight-attempt-2.json"
PREFLIGHT_VERIFY_PATH = ROOT / "build-round675-evaluation" / "protected-evaluator-preflight-verification.json"
CUSTODY_PATH = ROOT / "build-round675-evaluation" / "evaluation-custody.json"
CALIBRATION_PATH = ROOT / "build-round675-evaluation" / "calibration-result.json"
CALIBRATION_VERIFY_PATH = ROOT / "build-round675-evaluation" / "calibration-result-verification.json"
PROTOCOL_PATH = ROOT / "specs" / "round675_evaluation_protocol.json"
RUNNER_PATH = ROOT / "evaluate_round675_protected_once.py"
AUTH_PATH = ROOT / "build-round675-evaluation" / "protected-authorization.json"
RECEIPT_PATH = ROOT / "build-round675-evaluation" / "protected-consumption-receipt.json"
RESULT_PATH = ROOT / "build-round675-evaluation" / "protected-result.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def main() -> None:
    if AUTH_PATH.exists() or RECEIPT_PATH.exists() or RESULT_PATH.exists():
        raise FileExistsError("protected authorization requires empty one-use state")
    preflight = json.loads(PREFLIGHT_PATH.read_text(encoding="utf-8"))
    preflight_verify = json.loads(PREFLIGHT_VERIFY_PATH.read_text(encoding="utf-8"))
    custody = json.loads(CUSTODY_PATH.read_text(encoding="utf-8"))
    calibration = json.loads(CALIBRATION_PATH.read_text(encoding="utf-8"))
    calibration_verify = json.loads(CALIBRATION_VERIFY_PATH.read_text(encoding="utf-8"))
    protocol = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))
    if not preflight["passed"] or not preflight_verify["passed"] or preflight_verify["preflight_evidence_id"] != preflight["evidence_id"]:
        raise ValueError("protected evaluator preflight differs")
    if preflight["runner_sha256"] != sha(RUNNER_PATH) or preflight["protocol_sha256"] != sha(PROTOCOL_PATH):
        raise ValueError("runner or protocol differs")
    if preflight["custody_id"] != custody["custody_id"] or preflight["calibration_id"] != calibration["calibration_id"] or calibration_verify["calibration_id"] != calibration["calibration_id"]:
        raise ValueError("custody or calibration differs")
    role_order = protocol["evaluation_order"][1:]
    episode_ids = {role: {task: rows[role] for task, rows in custody["role_episode_ids"].items()} for role in role_order}
    authorization = {
        "schema_version": 1,
        "round": 675,
        "gate": "zero_retry_protected_evaluation_authorization",
        "authorized": True,
        "consumed": False,
        "retry_authorized": False,
        "runner_path": "evaluate_round675_protected_once.py",
        "runner_sha256": sha(RUNNER_PATH),
        "protocol_sha256": sha(PROTOCOL_PATH),
        "custody_id": custody["custody_id"],
        "calibration_id": calibration["calibration_id"],
        "calibration_verification_evidence_id": calibration_verify["evidence_id"],
        "protected_preflight_evidence_id": preflight["evidence_id"],
        "protected_preflight_verification_evidence_id": preflight_verify["evidence_id"],
        "authorized_role_order": role_order,
        "authorized_episode_ids": episode_ids,
        "authorized_episode_count": sum(len(rows) for role in episode_ids.values() for rows in role.values()),
        "threshold_refit_authorized": False,
        "model_or_checkpoint_selection_authorized": False,
        "atomic_conjunctive_verdict_required": True,
        "receipt_required_before_hdf5_group_open": True,
        "protected_open_count_before_authorization": 0,
        "claim_boundary": "One zero-retry protected simulator evaluation only; no hardware competence, safety validation, deployment approval, or physical execution authority.",
    }
    authorization["authorization_id"] = canonical(authorization)
    AUTH_PATH.write_text(json.dumps(authorization, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: authorization[key] for key in ["authorized", "consumed", "authorized_episode_count", "authorization_id"]}, indent=2))


if __name__ == "__main__":
    main()
