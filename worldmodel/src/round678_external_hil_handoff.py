"""Bind an accepted Round 678 simulator result to the external HIL campaign path."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from src.round677_external_target_declaration import load_and_validate
from src.round678_protected_comparison_custody import canonical_id, sha256


class Round678ExternalHandoffError(ValueError):
    """Raised when product-evidence handoff prerequisites differ."""


ROUND670_DEPENDENCIES = [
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


def validate_simulator_result(result_path: Path, verification_path: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    result = json.loads(result_path.read_text(encoding="utf-8")); verification = json.loads(verification_path.read_text(encoding="utf-8"))
    if result.get("schema") != "worldmodel.round678.protected-comparison-result.v1" or result.get("round") != 678 or result.get("result_id") != canonical_id({key: value for key, value in result.items() if key != "result_id"}):
        raise Round678ExternalHandoffError("Round 678 protected result identity differs")
    if result.get("episode_count") != 90 or result.get("all_four_systems_reported") is not True or result.get("protected_outcome_open_count") != 1 or result.get("retry_authorized") is not False or result.get("single_aggregate_winner_score_reported") is not False:
        raise Round678ExternalHandoffError("Round 678 protected result population or boundary differs")
    if verification.get("schema") != "worldmodel.round678.protected-comparison-result-verification.v1" or verification.get("round") != 678 or verification.get("verification_id") != canonical_id({key: value for key, value in verification.items() if key != "verification_id"}):
        raise Round678ExternalHandoffError("Round 678 result verification identity differs")
    if verification.get("passed") is not True or verification.get("protected_result_id") != result["result_id"] or verification.get("episode_count") != 90 or verification.get("choice_count") != 360 or verification.get("protected_outcome_open_count") != 1 or verification.get("additional_outcome_file_read_count") != 0 or verification.get("retry_authorized") is not False:
        raise Round678ExternalHandoffError("Round 678 independent verification gates differ")
    return result, verification


def build_handoff(root: Path, declaration_path: Path, result_path: Path, verification_path: Path) -> dict[str, Any]:
    declaration = load_and_validate(declaration_path); result, verification = validate_simulator_result(result_path, verification_path)
    dependencies = {path: sha256(root / path) for path in ROUND670_DEPENDENCIES}
    record = {
        "schema": "worldmodel.round678.external-hil-product-evidence-handoff.v1", "round": 678,
        "target_declaration_id": declaration["declaration_id"], "target_source_mode": declaration["source_mode"],
        "robot_stable_identity": declaration["robot"]["stable_identity"], "controller_identity": f'{declaration["controller"]["name"]}:{declaration["controller"]["firmware_or_revision"]}',
        "protected_result_id": result["result_id"], "protected_verification_id": verification["verification_id"],
        "protected_result_sha256": sha256(result_path), "protected_verification_sha256": sha256(verification_path),
        "round677_target_validator_sha256": sha256(root / "src/round677_external_target_declaration.py"),
        "round677_campaign_scaffold_sha256": sha256(root / "src/round677_external_campaign_scaffold.py"),
        "round670_dependency_sha256": dependencies,
        "required_external_evidence": {"minimum_shadow_batches": 256, "minimum_frames_per_batch": 4, "hil_reset_scenes": 32, "hil_candidates_per_scene": 16, "hil_horizon_steps": 80, "hil_total_candidate_outcomes": 4096, "perception_provenance_required": True, "independent_safety_timing_and_fault_injection_required": True, "independent_external_audit_required": True, "separate_outcome_custody_required": True},
        "accepted_source_modes": ["real_robot_shadow", "hardware_in_the_loop"],
        "forbidden_substitutes": ["ManiSkill", "PyBullet", "Gazebo-only output", "repository-generated telemetry", "self-signed development evidence"],
        "external_evidence_accepted": False, "hardware_dispatch_authorized": False, "hardware_dispatch_count": 0, "deployment_approved": False, "physical_execution_authorized": False, "progress_change_authorized": False,
        "claim_boundary": "Round 678 result-to-external-campaign handoff only; no external evidence, hardware safety, deployment, or physical execution claim.",
    }
    record["handoff_id"] = canonical_id(record)
    return record


def verify_handoff(root: Path, declaration_path: Path, result_path: Path, verification_path: Path, handoff: dict[str, Any]) -> dict[str, Any]:
    expected = build_handoff(root, declaration_path, result_path, verification_path)
    if handoff != expected:
        raise Round678ExternalHandoffError("external HIL handoff differs from current prerequisites")
    return {"schema": "worldmodel.round678.external-hil-product-evidence-handoff-verification.v1", "round": 678, "handoff_id": handoff["handoff_id"], "target_declaration_id": handoff["target_declaration_id"], "protected_result_id": handoff["protected_result_id"], "verified": True, "external_evidence_accepted": False, "hardware_dispatch_count": 0, "deployment_approved": False, "physical_execution_authorized": False, "progress_change_authorized": False}


__all__ = ["ROUND670_DEPENDENCIES", "Round678ExternalHandoffError", "build_handoff", "validate_simulator_result", "verify_handoff"]
