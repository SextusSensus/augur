from __future__ import annotations

import json
from pathlib import Path

from .round677_external_target_declaration import canonical_id, load_and_validate


class Round677CampaignScaffoldError(ValueError):
    pass


CAMPAIGN_PATHS = {
    "submission_manifest": "submission.json",
    "intake_result": "results/external-trace-intake.json",
    "auditor_approval": "external-auditor-approval.json",
    "external_qualification": "results/external-auditor-qualification.json",
    "protected_roles": "results/protected-role-commitment.json",
    "hil_manifest": "hil-branch-qualification.json",
    "hil_qualification": "results/hil-branch-qualification.json",
    "execution_request": "hil-candidate-execution-request.json",
    "execution_authorization": "results/hil-candidate-execution-authorization.json",
    "frozen_choice_manifest": "results/frozen-choice-manifest.json",
    "frozen_choices": "results/frozen-choices.jsonl",
    "custodian_release": "hil-outcome-custodian-release.json",
    "outcomes": "private-release/hil-candidate-outcomes.jsonl",
    "outcome_verification": "results/hil-outcome-release-verification.json",
    "protected_evaluation": "results/protected-hil-decision-evaluation.json",
    "replay_seal": "results/protected-evaluation-replay-seal.json",
}


def _placeholder() -> str:
    return "REPLACE_WITH_EXTERNALLY_PRODUCED_VALUE"


def scaffold(declaration_path: str | Path, output_root: str | Path) -> dict:
    declaration = load_and_validate(declaration_path)
    root = Path(output_root)
    if root.exists():
        raise Round677CampaignScaffoldError("output directory already exists; refusing to overwrite")
    campaign_id = f'round677-{declaration["declaration_id"][:20]}'
    source_mode = "live_robot" if declaration["source_mode"] == "real_robot_shadow" else "hardware_in_the_loop"
    campaign = {
        "schema": "worldmodel.round670.external-hil-campaign.v1",
        "campaign_id": campaign_id,
        "paths": CAMPAIGN_PATHS,
    }
    submission = {
        "schema": "worldmodel.external-shadow-trace-submission.v1",
        "submission_id": f'{campaign_id}-submission',
        "organization_id": declaration["source_owner"]["organization"],
        "source_mode": source_mode,
        "robot": {
            "robot_id": declaration["robot"]["stable_identity"],
            "embodiment_id": f'{declaration["robot"]["manufacturer"]}-{declaration["robot"]["model"]}-{declaration["robot"]["joint_count"]}dof',
            "controller_id": f'{declaration["controller"]["name"]}:{declaration["controller"]["firmware_or_revision"]}',
            "manufacturer": declaration["robot"]["manufacturer"],
            "model": declaration["robot"]["model"],
            "serial_number_sha256": _placeholder(),
        },
        "task": {
            "task_id": declaration["benchmark"]["task"],
            "goal_semantics": declaration["benchmark"]["goal_semantics"],
            "target_object_semantics": declaration["benchmark"]["object_identity"],
            "action_semantics": declaration["controller"]["command_interface"],
        },
        "capture": {
            "started_at_utc": _placeholder(),
            "ended_at_utc": _placeholder(),
            "input_batch_count": 0,
            "visual_modalities_included": False,
        },
        "artifacts": {
            name: {"path": path, "bytes": 0, "sha256": _placeholder()}
            for name, path in {
                "input_batches": "input-batches.jsonl",
                "controller_semantics": "controller-semantics.json",
                "clock_evidence": "clock-evidence.json",
                "safety_boundary": "safety-boundary.json",
                "external_attestation": "external-attestation.json",
            }.items()
        },
        "outcome_commitment": {
            "sha256": _placeholder(),
            "custodian_id": declaration["outcome_custodian"]["key_id"],
            "opened": False,
            "repository_has_outcomes": False,
        },
        "authority": {
            "shadow_only": True,
            "command_executed": False,
            "hardware_dispatch_approved": False,
            "deployment_approved": False,
            "physical_execution_authorized": False,
        },
    }
    supporting_templates = {
        "controller-semantics.template.json": {
            "schema": "worldmodel.round677.controller-semantics-document.v1",
            "declaration_id": declaration["declaration_id"],
            "robot_stable_identity": declaration["robot"]["stable_identity"],
            "controller": declaration["controller"],
            "middleware": declaration["middleware"],
            "base_frame": declaration["robot"]["base_frame"],
            "end_effector_frame": declaration["robot"]["end_effector_frame"],
            "measured_command_latency_summary": _placeholder(),
            "external_author_signature": _placeholder(),
        },
        "clock-evidence.template.json": {
            "schema": "worldmodel.round677.clock-evidence-document.v1",
            "declaration_id": declaration["declaration_id"],
            "clock_domain": declaration["controller"]["clock_domain"],
            "controller_state_rate_hz": declaration["controller"]["state_rate_hz"],
            "perception_rate_hz": declaration["perception"]["rate_hz"],
            "measurement_method": _placeholder(),
            "observed_skew_and_jitter": _placeholder(),
            "capture_time_window_utc": _placeholder(),
            "external_author_signature": _placeholder(),
        },
        "safety-boundary.template.json": {
            "schema": "worldmodel.round677.safety-boundary-document.v1",
            "declaration_id": declaration["declaration_id"],
            "independent_safety": declaration["independent_safety"],
            "workspace_frame": declaration["benchmark"]["workspace_frame"],
            "emergency_stop_test_receipt": _placeholder(),
            "protective_stop_test_receipt": _placeholder(),
            "braking_test_receipt": _placeholder(),
            "approved_shadow_envelope": _placeholder(),
            "external_safety_signature": _placeholder(),
            "authority": {
                "shadow_only": True,
                "hardware_dispatch_approved": False,
                "deployment_approved": False,
                "physical_execution_authorized": False,
            },
        },
        "external-attestation.template.json": {
            "schema": "worldmodel.round677.external-source-attestation.v1",
            "declaration_id": declaration["declaration_id"],
            "source_owner": declaration["source_owner"],
            "source_mode": source_mode,
            "robot_stable_identity": declaration["robot"]["stable_identity"],
            "perception": declaration["perception"],
            "auditor": declaration["external_auditor"],
            "raw_artifact_commitments": _placeholder(),
            "collection_witness_statement": _placeholder(),
            "checked_at_utc": _placeholder(),
            "auditor_signature": _placeholder(),
        },
    }
    root.mkdir(parents=True)
    (root / "campaign.json").write_text(json.dumps(campaign, indent=2) + "\n", encoding="utf-8")
    (root / "declaration.normalized.json").write_text(json.dumps(declaration, indent=2) + "\n", encoding="utf-8")
    (root / "submission.template.json").write_text(json.dumps(submission, indent=2) + "\n", encoding="utf-8")
    for name, value in supporting_templates.items():
        (root / name).write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    output_files = ["campaign.json", "declaration.normalized.json", "submission.template.json", *supporting_templates]
    receipt = {
        "schema": "worldmodel.round677.external-campaign-scaffold-receipt.v1",
        "campaign_id": campaign_id,
        "declaration_id": declaration["declaration_id"],
        "output_files": output_files,
        "external_evidence_accepted": False,
        "hardware_dispatch_performed": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
        "next_action": "copy submission.template.json to submission.json only after replacing every placeholder and attaching authentic artifacts",
    }
    receipt["scaffold_receipt_id"] = canonical_id(receipt)
    (root / "scaffold-receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    return receipt
