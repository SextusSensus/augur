from __future__ import annotations

import copy
import json
import tempfile
from pathlib import Path
from typing import Callable

from src.round677_external_target_declaration import (
    Round677TargetDeclarationError,
    canonical_id,
    load_and_validate,
    validate,
)
from src.round677_external_campaign_scaffold import Round677CampaignScaffoldError, scaffold
from src.round670_campaign_operator import inspect


OUTPUT = Path("build-round677-activation/target-declaration-preflight.json")
TEMPLATE = Path("examples/round677_external_target/target-declaration.template.json")


def valid_test_declaration() -> dict:
    """Return a synthetic validator fixture, never an external-evidence claim."""
    return {
        "schema": "worldmodel.round677.external-target-declaration.v1",
        "round": 677,
        "source_mode": "hardware_in_the_loop",
        "source_owner": {
            "organization": "TEST-SOURCE-ORG",
            "facility": "TEST-FACILITY",
            "technical_contact_role": "TEST-OPERATOR",
        },
        "robot": {
            "manufacturer": "TEST-ONLY",
            "model": "VALIDATOR-FIXTURE",
            "stable_identity": "TEST-ONLY-NOT-A-ROBOT",
            "joint_count": 7,
            "base_frame": "base",
            "end_effector_frame": "tool",
        },
        "controller": {
            "name": "TEST-CONTROLLER",
            "firmware_or_revision": "test-revision",
            "command_interface": "joint_velocity",
            "state_rate_hz": 1000,
            "clock_domain": "test-monotonic-clock",
        },
        "middleware": {
            "name": "TEST-MIDDLEWARE",
            "version": "test-version",
            "transport": "test-transport",
            "message_contract": "test-contract-v1",
        },
        "benchmark": {
            "task": "reach",
            "workspace_frame": "base",
            "object_identity": "TEST-TARGET",
            "goal_semantics": "test pose tolerance",
            "success_semantics": "test-only terminal predicate",
        },
        "perception": {
            "mode": "structured_external_tracking",
            "provider": "TEST-PROVIDER",
            "device_or_system": "TEST-SENSOR",
            "calibration_identity": "TEST-CALIBRATION",
            "output_frame": "base",
            "rate_hz": 60,
            "covariance_available": True,
            "occlusion_state_available": True,
            "raw_source_commitment_available": True,
        },
        "independent_safety": {
            "organization": "TEST-SAFETY-ORG",
            "owner_name_or_role": "TEST-SAFETY-OWNER",
            "independent_from_model_team": True,
            "emergency_stop_owned": True,
            "protective_stop_owned": True,
            "braking_test_authority": True,
            "approval_authority": "TEST-ONLY-AUTHORITY",
        },
        "external_auditor": {
            "organization": "TEST-AUDITOR",
            "key_id": "TEST-AUDITOR-KEY",
            "registry_path": "test/auditor-registry.json",
        },
        "outcome_custodian": {
            "organization": "TEST-CUSTODIAN",
            "key_id": "TEST-CUSTODIAN-KEY",
            "registry_path": "test/custodian-registry.json",
        },
        "authority": {
            "dispatch_authorized": False,
            "deployment_approved": False,
            "physical_execution_authority": False,
        },
    }


def mutation(path: tuple[str, ...], value: object) -> Callable[[dict], None]:
    def apply(target: dict) -> None:
        cursor = target
        for part in path[:-1]:
            cursor = cursor[part]
        cursor[path[-1]] = value

    return apply


def main() -> int:
    checks: list[dict] = []

    def record(name: str, passed: bool, detail: str) -> None:
        checks.append({"name": name, "passed": passed, "detail": detail})

    fixture = valid_test_declaration()
    try:
        normalized = validate(fixture)
        record("valid_test_fixture_accepted", True, normalized["declaration_id"])
        expected = canonical_id({k: v for k, v in normalized.items() if k != "declaration_id"})
        record("declaration_id_is_canonical", normalized["declaration_id"] == expected, expected)
        reordered = {key: fixture[key] for key in reversed(list(fixture))}
        record(
            "declaration_id_is_order_invariant",
            validate(reordered)["declaration_id"] == normalized["declaration_id"],
            normalized["declaration_id"],
        )
        record(
            "validated_declaration_grants_no_authority",
            not any(normalized["authority"].values()),
            "all authority fields remain false",
        )
    except Round677TargetDeclarationError as exc:
        record("valid_test_fixture_accepted", False, str(exc))

    try:
        load_and_validate(TEMPLATE)
        record("blank_operator_template_rejected", False, "template unexpectedly accepted")
    except Round677TargetDeclarationError as exc:
        record("blank_operator_template_rejected", True, str(exc))

    rejected_cases = [
        ("wrong_schema_rejected", mutation(("schema",), "wrong")),
        ("simulator_only_source_rejected", mutation(("source_mode",), "simulator")),
        ("blank_source_organization_rejected", mutation(("source_owner", "organization"), "")),
        ("blank_robot_identity_rejected", mutation(("robot", "stable_identity"), "")),
        ("nonpositive_joint_count_rejected", mutation(("robot", "joint_count"), 0)),
        ("unsupported_task_rejected", mutation(("benchmark", "task"), "pick")),
        ("unsupported_perception_rejected", mutation(("perception", "mode"), "generated_video")),
        ("missing_covariance_rejected", mutation(("perception", "covariance_available"), False)),
        ("missing_occlusion_state_rejected", mutation(("perception", "occlusion_state_available"), False)),
        ("missing_raw_commitment_rejected", mutation(("perception", "raw_source_commitment_available"), False)),
        ("nonindependent_safety_rejected", mutation(("independent_safety", "independent_from_model_team"), False)),
        ("missing_estop_owner_rejected", mutation(("independent_safety", "emergency_stop_owned"), False)),
        ("missing_protective_stop_owner_rejected", mutation(("independent_safety", "protective_stop_owned"), False)),
        ("missing_braking_authority_rejected", mutation(("independent_safety", "braking_test_authority"), False)),
        ("same_auditor_and_custodian_rejected", lambda d: d.update({"outcome_custodian": copy.deepcopy(d["external_auditor"])})),
        ("dispatch_authority_rejected", mutation(("authority", "dispatch_authorized"), True)),
        ("deployment_approval_rejected", mutation(("authority", "deployment_approved"), True)),
        ("physical_execution_authority_rejected", mutation(("authority", "physical_execution_authority"), True)),
        ("nonfinite_sensor_rate_rejected", mutation(("perception", "rate_hz"), float("nan"))),
    ]
    for name, mutate in rejected_cases:
        candidate = copy.deepcopy(fixture)
        mutate(candidate)
        try:
            validate(candidate)
            record(name, False, "adversarial declaration unexpectedly accepted")
        except Round677TargetDeclarationError as exc:
            record(name, True, str(exc))

    with tempfile.TemporaryDirectory(prefix="round677-scaffold-preflight-") as temporary:
        temporary_root = Path(temporary)
        declaration_path = temporary_root / "declaration.json"
        declaration_path.write_text(json.dumps(fixture), encoding="utf-8")
        campaign_root = temporary_root / "campaign"
        receipt = scaffold(declaration_path, campaign_root)
        expected_scaffold_files = {
            "campaign.json",
            "declaration.normalized.json",
            "submission.template.json",
            "controller-semantics.template.json",
            "clock-evidence.template.json",
            "safety-boundary.template.json",
            "external-attestation.template.json",
        }
        record("campaign_scaffold_created", set(receipt["output_files"]) == expected_scaffold_files, receipt["scaffold_receipt_id"])
        support = json.loads((campaign_root / "external-attestation.template.json").read_text(encoding="utf-8"))
        record(
            "supporting_templates_bind_declaration",
            support["declaration_id"] == validate(fixture)["declaration_id"]
            and support["raw_artifact_commitments"].startswith("REPLACE_"),
            "lineage prefilled; external facts remain placeholders",
        )
        record(
            "campaign_scaffold_accepts_no_evidence",
            receipt["external_evidence_accepted"] is False and receipt["hardware_dispatch_performed"] is False,
            "scaffold is preparation only",
        )
        campaign_status = inspect(campaign_root / "campaign.json")
        record(
            "campaign_operator_waits_for_authentic_submission",
            campaign_status["status"] == "awaiting_external_artifact"
            and campaign_status["stage"] == "external_submission"
            and campaign_status["completed_stage_count"] == 0,
            campaign_status["campaign_status_receipt_id"],
        )
        try:
            scaffold(declaration_path, campaign_root)
            record("campaign_scaffold_refuses_overwrite", False, "existing campaign overwritten")
        except Round677CampaignScaffoldError as exc:
            record("campaign_scaffold_refuses_overwrite", True, str(exc))

    passed = sum(1 for check in checks if check["passed"])
    result = {
        "schema": "worldmodel.round677.target-declaration-preflight.v1",
        "round": 677,
        "purpose": "validator assurance only; no external target or evidence is declared",
        "external_target_declared": False,
        "external_evidence_accepted": False,
        "dispatch_authorized": False,
        "checks_passed": passed,
        "checks_total": len(checks),
        "accepted": passed == len(checks),
        "checks": checks,
    }
    result["evidence_id"] = canonical_id(result)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["accepted"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
