from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
PREFLIGHT_PATH = ROOT / "build-round676-evaluation" / "calibration-runner-preflight.json"
EVALUATOR_VERIFY_PATH = ROOT / "build-round676-evaluation" / "evaluator-preflight-verification.json"
CUSTODY_PATH = ROOT / "build-round676-evaluation" / "evaluation-custody.json"
PROTOCOL_PATH = ROOT / "specs" / "round676_evaluation_protocol.json"
RUNNER_PATH = ROOT / "calibrate_round676_once.py"
AUTH_PATH = ROOT / "build-round676-evaluation" / "calibration-authorization.json"
RECEIPT_PATH = ROOT / "build-round676-evaluation" / "calibration-consumption-receipt.json"
RESULT_PATH = ROOT / "build-round676-evaluation" / "calibration-result.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode()).hexdigest()


def main() -> None:
    if AUTH_PATH.exists() or RECEIPT_PATH.exists() or RESULT_PATH.exists():
        raise FileExistsError("calibration authorization is one-shot and requires an empty consumption state")
    preflight = json.loads(PREFLIGHT_PATH.read_text(encoding="utf-8"))
    evaluator_verify = json.loads(EVALUATOR_VERIFY_PATH.read_text(encoding="utf-8"))
    custody = json.loads(CUSTODY_PATH.read_text(encoding="utf-8"))
    protocol = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))
    if not preflight["passed"] or preflight["runner_sha256"] != sha(RUNNER_PATH):
        raise ValueError("calibration runner preflight differs")
    if not evaluator_verify["passed"] or evaluator_verify["evidence_id"] != preflight["evaluator_preflight_verification_evidence_id"]:
        raise ValueError("evaluator verification differs")
    if preflight["protocol_sha256"] != sha(PROTOCOL_PATH) or preflight["custody_id"] != custody["custody_id"]:
        raise ValueError("protocol or custody differs")
    if protocol["calibration_open_authorized"] is not False or protocol["protected_open_authorized"] is not False:
        raise ValueError("frozen protocol authority state differs")
    role_ids = {task: rows["development_calibration"] for task, rows in custody["role_episode_ids"].items()}
    authorization = {
        "schema_version": 1,
        "round": 676,
        "gate": "one_use_calibration_authorization",
        "authorized": True,
        "consumed": False,
        "retry_authorized": False,
        "runner_path": "calibrate_round676_once.py",
        "runner_sha256": sha(RUNNER_PATH),
        "protocol_sha256": sha(PROTOCOL_PATH),
        "custody_id": custody["custody_id"],
        "calibration_runner_preflight_evidence_id": preflight["evidence_id"],
        "evaluator_preflight_verification_evidence_id": evaluator_verify["evidence_id"],
        "authorized_role": "development_calibration",
        "authorized_episode_ids": role_ids,
        "authorized_episode_count": sum(len(rows) for rows in role_ids.values()),
        "protected_roles_authorized": False,
        "model_selection_authorized": False,
        "checkpoint_selection": "frozen terminal ranked primary ensemble only",
        "receipt_required_before_hdf5_group_open": True,
        "calibration_open_count_before_authorization": 0,
        "protected_open_count_before_authorization": 0,
        "claim_boundary": "One-use calibration execution only; no protected evaluation, capability verdict, hardware competence, safety validation, deployment approval, or physical execution authority.",
    }
    authorization["authorization_id"] = canonical(authorization)
    AUTH_PATH.write_text(json.dumps(authorization, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: authorization[key] for key in ("authorized", "consumed", "authorized_episode_count", "authorization_id")}, indent=2))


if __name__ == "__main__":
    main()
