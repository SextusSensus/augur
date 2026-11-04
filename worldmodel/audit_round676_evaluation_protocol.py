from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
PROTOCOL_PATH = ROOT / "specs" / "round676_evaluation_protocol.json"
PREDECESSOR_PATH = ROOT / "specs" / "round675_evaluation_protocol.json"
CUSTODY_PATH = ROOT / "build-round676-evaluation" / "evaluation-custody.json"
CUSTODY_VERIFY_PATH = ROOT / "build-round676-evaluation" / "evaluation-custody-verification.json"
OUT_PATH = ROOT / "build-round676-evaluation" / "evaluation-protocol-audit.json"


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode()).hexdigest()


def main() -> None:
    protocol = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))
    predecessor = json.loads(PREDECESSOR_PATH.read_text(encoding="utf-8"))
    custody = json.loads(CUSTODY_PATH.read_text(encoding="utf-8"))
    custody_verify = json.loads(CUSTODY_VERIFY_PATH.read_text(encoding="utf-8"))
    expected_runs = {row["run_id"] for row in custody["models"]}
    named_runs = set(protocol["primary_ensemble"]) | set(protocol["ablations"].values()) | set(protocol["specialists"].values())
    checks = {
        "round_exact": protocol["round"] == 676,
        "custody_bound": protocol["custody_id"] == custody["custody_id"],
        "custody_verification_bound": custody_verify["passed"] and protocol["custody_verification_evidence_id"] == custody_verify["evidence_id"],
        "evaluator_hash_exact": sha(ROOT / protocol["evaluator_implementation"]) == protocol["evaluator_implementation_sha256"],
        "all_models_named_once": named_runs == expected_runs and len(protocol["primary_ensemble"]) + len(protocol["ablations"]) + len(protocol["specialists"]) == len(expected_runs),
        "primary_is_ranked_ensemble": protocol["primary_ensemble"] == ["ranked_primary_member_1", "ranked_primary_member_2", "ranked_primary_member_3"],
        "evaluation_order_exact": protocol["evaluation_order"] == ["development_calibration", "within_domain_test", "stress_test", "decision_test"],
        "retained_acceptance_exact": protocol["acceptance"] == predecessor["acceptance"],
        "retained_rollout_exact": protocol["rollout"] == predecessor["rollout"],
        "retained_action_identification_exact": {key: protocol["action_identification"][key] for key in ("candidate_count", "candidate_rule", "stride", "correctness", "chance_rate", "confidence_bound")} == {key: predecessor["action_identification"][key] for key in ("candidate_count", "candidate_rule", "stride", "correctness", "chance_rate", "confidence_bound")},
        "calibration_math_exact": {key: protocol["calibration"][key] for key in ("episode_block_conformal_level", "upper_rank_formula", "variance_temperature", "variance_temperature_min", "variance_temperature_max", "model_or_checkpoint_selection_forbidden", "single_use")} == {key: predecessor["calibration"][key] for key in ("episode_block_conformal_level", "upper_rank_formula", "variance_temperature", "variance_temperature_min", "variance_temperature_max", "model_or_checkpoint_selection_forbidden", "single_use")},
        "new_attribution_threshold_forbidden": all("report only" in value and "no post-training threshold" in value for value in protocol["attribution_diagnostics"].values()),
        "zero_retry": protocol["zero_retry"] is True,
        "calibration_closed": protocol["calibration_open_authorized"] is False and protocol["calibration_open_count_at_freeze"] == custody["calibration_open_count"] == 0,
        "protected_closed": protocol["protected_open_authorized"] is False and protocol["protected_open_count_at_freeze"] == custody["protected_open_count"] == 0,
        "conjunctive_verdict": protocol["acceptance"]["conjunctive"] is True,
        "hardware_claim_forbidden": "real hardware competence" in protocol["claims_forbidden"] and "deployment approval" in protocol["claims_forbidden"],
    }
    passed = all(checks.values())
    evidence = {
        "schema_version": 1,
        "round": 676,
        "gate": "evaluation_protocol_freeze_audit",
        "passed": passed,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "protocol_sha256": sha(PROTOCOL_PATH),
        "custody_id": custody["custody_id"],
        "calibration_open_count": 0,
        "protected_open_count": 0,
        "claim_boundary": "Protocol identity and pre-access freeze only; no held-out value, capability, hardware, safety, or deployment claim.",
    }
    evidence["evidence_id"] = canonical(evidence)
    OUT_PATH.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: evidence[key] for key in ("passed", "checks_passed", "checks_total", "protocol_sha256", "evidence_id")}, indent=2))
    if not passed:
        print(json.dumps({"failed_checks": [name for name, value in checks.items() if not value]}, indent=2))
        raise SystemExit(1)


if __name__ == "__main__":
    main()
