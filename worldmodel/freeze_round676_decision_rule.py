from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
PROTOCOL_PATH = ROOT / "specs" / "round676_evaluation_protocol.json"
CALIBRATION_PATH = ROOT / "build-round676-evaluation" / "calibration-result.json"
CALIBRATION_VERIFY_PATH = ROOT / "build-round676-evaluation" / "calibration-result-verification.json"
CUSTODY_PATH = ROOT / "build-round676-evaluation" / "evaluation-custody.json"
OUT_PATH = ROOT / "build-round676-evaluation" / "decision-rule-seal.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode()).hexdigest()


def main() -> None:
    if OUT_PATH.exists():
        raise FileExistsError("decision rule is one-shot")
    protocol = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))
    calibration = json.loads(CALIBRATION_PATH.read_text(encoding="utf-8"))
    verification = json.loads(CALIBRATION_VERIFY_PATH.read_text(encoding="utf-8"))
    custody = json.loads(CUSTODY_PATH.read_text(encoding="utf-8"))
    if not calibration["passed"] or not verification["passed"] or verification["calibration_id"] != calibration["calibration_id"]:
        raise ValueError("calibration evidence differs")
    seal = {
        "schema_version": 1,
        "round": 676,
        "gate": "frozen_protected_decision_rule",
        "protocol_sha256": sha(PROTOCOL_PATH),
        "custody_id": custody["custody_id"],
        "calibration_id": calibration["calibration_id"],
        "calibration_result_sha256": sha(CALIBRATION_PATH),
        "calibration_verification_evidence_id": verification["evidence_id"],
        "calibration_verification_sha256": sha(CALIBRATION_VERIFY_PATH),
        "primary_ensemble": protocol["primary_ensemble"],
        "ablations": protocol["ablations"],
        "specialists": protocol["specialists"],
        "rollout_conformal_thresholds": calibration["rollout_conformal_thresholds"],
        "variance_temperature": calibration["variance_temperature"],
        "acceptance": protocol["acceptance"],
        "evaluation_order": protocol["evaluation_order"][1:],
        "conjunctive": True,
        "single_failed_gate_rejects": True,
        "threshold_refit_allowed": False,
        "model_or_checkpoint_selection_allowed": False,
        "retry_authorized": False,
        "calibration_open_count": 30,
        "protected_open_count": 0,
        "protected_open_authorized": False,
        "claim_boundary": "Final decision rule is frozen; no protected value, scientific verdict, hardware, safety, deployment, or physical execution authority yet.",
    }
    seal["decision_rule_id"] = canonical(seal)
    OUT_PATH.write_text(json.dumps(seal, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: seal[key] for key in ("decision_rule_id", "calibration_id", "calibration_open_count", "protected_open_count")}, indent=2))


if __name__ == "__main__":
    main()
