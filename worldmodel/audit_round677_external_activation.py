from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SPEC_PATH = ROOT / "specs" / "round677_external_product_evidence_activation.json"
PROGRESS_PATH = ROOT / "data" / "round677-progress.json"
ROUND676_RESULT_PATH = ROOT / "build-round676-evaluation" / "protected-result.json"
ROUND676_VERIFY_PATH = ROOT / "build-round676-evaluation" / "protected-result-verification.json"
OUT_DIR = ROOT / "build-round677-activation"
FAILED_OUT_PATH = OUT_DIR / "activation-contract-audit.json"
OUT_PATH = OUT_DIR / "activation-contract-audit-attempt-2.json"


def canonical(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode()).hexdigest()


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    progress = json.loads(PROGRESS_PATH.read_text(encoding="utf-8"))
    predecessor = json.loads(ROUND676_RESULT_PATH.read_text(encoding="utf-8"))
    predecessor_verify = json.loads(ROUND676_VERIFY_PATH.read_text(encoding="utf-8"))
    required_round670 = [
        "specs/round670_gate2_hardware_telemetry_contract.json",
        "specs/round670_gate4_independent_shadow_supervisor_policy.json",
        "specs/round670_gate7_external_shadow_trace_intake_contract.json",
        "specs/round670_gate7_external_auditor_qualification_contract.json",
        "specs/round670_gate8_hil_branch_qualification_contract.json",
        "specs/round670_gate8_hil_candidate_outcome_custody_contract.json",
        "specs/round670_gate9_protected_hil_decision_evaluation_preregistration.json",
        "specs/round670_gate10_protected_evaluation_replay_seal_contract.json",
        "src/round670_campaign_operator.py",
        "manage_round670_external_hil_campaign.py",
        "replay_round670_full_external_hil_campaign.py",
    ]
    checks = {
        "round_exact": spec["round"] == progress["round"] == 677,
        "accepted_predecessor_exact": predecessor["verdict"] == "accepted" and predecessor["gates_passed"] == predecessor["gates_total"] == 12 and predecessor_verify["passed"] and spec["round676_protected_result_id"] == predecessor["result_id"] and spec["round676_protected_verification_evidence_id"] == predecessor_verify["evidence_id"],
        "entry_progress_exact": spec["entry_progress_percent"] == progress["entry_progress_percent"] == progress["current_progress_percent"] == 97.34 and progress["percentage_awarded"] == 0.0,
        "external_target_unclaimed": spec["external_target_declared"] is False and progress["external_target_declared"] is False,
        "external_submission_unclaimed": spec["external_submission_present"] is False and progress["external_submission_present"] is False,
        "evidence_tracks_unclaimed": all(spec[key] is False for key in ("perception_evidence_present", "hil_or_real_shadow_evidence_present", "independent_physical_safety_evidence_present")) and all(progress[key] is False for key in ("perception_evidence_present", "shadow_or_hil_evidence_present", "independent_physical_safety_evidence_present")),
        "external_authorities_unclaimed": progress["external_auditor_eligible"] is False and progress["outcome_custodian_eligible"] is False,
        "zero_dispatch": progress["hardware_dispatch_count"] == 0 and spec["dispatch_authorized"] is False,
        "deployment_closed": spec["deployment_approved"] is False and progress["deployment_approved"] is False,
        "physical_authority_closed": spec["physical_execution_authority"] is False and progress["physical_execution_authority"] is False,
        "no_progress_authority": spec["progress_change_authorized"] is False,
        "minimum_population_exact": spec["minimum_shadow_batches"] == 256 and spec["minimum_frames_per_batch"] == 4,
        "hil_schedule_exact": spec["hil_reset_scenes"] == 32 and spec["hil_reset_observations_per_scene"] == 4 and spec["hil_candidates_per_scene"] == 16 and spec["hil_horizon_steps"] == 80 and spec["hil_total_candidate_outcomes"] == 4096,
        "real_or_hil_only": set(spec["accepted_source_modes"]) == {"named real robot nondispatching shadow", "exact target-controller hardware in the loop"},
        "simulator_substitutes_forbidden": {"ManiSkill", "PyBullet", "Gazebo-only output"}.issubset(spec["forbidden_substitutes"]),
        "perception_provenance_required": all(any(token in field for field in spec["perception_output_required"]) for token in ("calibration identity", "occlusion", "covariance")),
        "independent_physical_safety_required": all(any(token in field for field in spec["independent_safety_required"]) for token in ("braking distance", "approving authority", "emergency")),
        "round670_dependencies_present": all((ROOT / path).is_file() for path in required_round670),
        "round670_dependencies_committed": all(len(sha(ROOT / path)) == 64 for path in required_round670),
    }
    passed = all(checks.values())
    evidence = {
        "schema_version": 1,
        "round": 677,
        "gate": "external_product_evidence_activation_contract_audit",
        "attempt": 2,
        "supersedes_failed_evidence_id": json.loads(FAILED_OUT_PATH.read_text(encoding="utf-8"))["evidence_id"],
        "passed": passed,
        "checks_passed": sum(checks.values()),
        "checks_total": len(checks),
        "checks": checks,
        "spec_sha256": sha(SPEC_PATH),
        "round670_dependency_sha256": {path: sha(ROOT / path) for path in required_round670},
        "external_target_declared": False,
        "external_submission_present": False,
        "hardware_dispatch_count": 0,
        "progress_change_authorized": False,
        "claim_boundary": "Activation readiness only; no external evidence, hardware result, safety validation, deployment approval, or physical execution authority.",
    }
    evidence["evidence_id"] = canonical(evidence)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: evidence[key] for key in ("passed", "checks_passed", "checks_total", "spec_sha256", "evidence_id")}, indent=2))
    if not passed:
        print(json.dumps({"failed_checks": [name for name, value in checks.items() if not value]}, indent=2))
        raise SystemExit(1)


if __name__ == "__main__":
    main()
