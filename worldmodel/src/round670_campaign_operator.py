"""Read-only, fail-closed state machine for the external Round 670 HIL campaign."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from .variable_scene_reasoning_contract import canonical


class Round670CampaignOperatorError(ValueError):
    pass


PATH_KEYS = (
    "submission_manifest",
    "intake_result",
    "auditor_approval",
    "external_qualification",
    "protected_roles",
    "hil_manifest",
    "hil_qualification",
    "execution_request",
    "execution_authorization",
    "frozen_choice_manifest",
    "frozen_choices",
    "custodian_release",
    "outcomes",
    "outcome_verification",
    "protected_evaluation",
    "replay_seal",
)


def _receipt(row: dict[str, Any], key: str) -> bool:
    body = dict(row)
    stored = body.pop(key, None)
    return stored == hashlib.sha256(canonical(body)).hexdigest()


def _safe_paths(config_path: Path, config: dict[str, Any]) -> dict[str, Path]:
    if set(config) != {"schema", "campaign_id", "paths"} or config.get("schema") != "worldmodel.round670.external-hil-campaign.v1":
        raise Round670CampaignOperatorError("campaign manifest differs")
    if not isinstance(config.get("campaign_id"), str) or not config["campaign_id"] or config["campaign_id"].startswith("REPLACE_"):
        raise Round670CampaignOperatorError("campaign identity is incomplete")
    rows = config.get("paths")
    if not isinstance(rows, dict) or set(rows) != set(PATH_KEYS):
        raise Round670CampaignOperatorError("campaign paths differ")
    root = config_path.parent.resolve()
    resolved = {}
    for key, value in rows.items():
        if not isinstance(value, str) or not value or Path(value).is_absolute():
            raise Round670CampaignOperatorError("campaign path is invalid")
        path = (root / value).resolve()
        try:
            path.relative_to(root)
        except ValueError as error:
            raise Round670CampaignOperatorError("campaign path escapes campaign root") from error
        resolved[key] = path
    return resolved


def _load(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as error:
        raise Round670CampaignOperatorError(f"artifact is unreadable: {path.name}") from error
    if not isinstance(value, dict):
        raise Round670CampaignOperatorError(f"artifact is not an object: {path.name}")
    return value


def inspect(config_path: Path) -> dict[str, Any]:
    config = _load(config_path)
    paths = _safe_paths(config_path, config)
    completed: list[str] = []

    def waiting(stage: str, key: str, command: str) -> dict[str, Any]:
        return _result(config["campaign_id"], "awaiting_external_artifact", stage, completed, key, command, None)

    try:
        if not paths["submission_manifest"].is_file():
            return waiting("external_submission", "submission_manifest", "complete submission.json and its five content-addressed artifacts")
        completed.append("external_submission_present")
        if not paths["intake_result"].is_file():
            return waiting("trace_intake", "intake_result", "python inspect_round670_external_shadow_trace.py <submission_manifest> --output <intake_result>")
        intake = _load(paths["intake_result"])
        if not _receipt(intake, "external_trace_intake_receipt_id") or intake.get("status") != "awaiting_external_auditor" or intake.get("structurally_complete") is not True:
            raise Round670CampaignOperatorError("external trace intake is not eligible")
        completed.append("trace_intake_valid")
        if not paths["auditor_approval"].is_file() or not paths["external_qualification"].is_file():
            return waiting("external_auditor_qualification", "external_qualification", "python qualify_round670_external_shadow_auditor.py --intake <intake_result> --manifest <submission_manifest> --approval <auditor_approval> --output <external_qualification>")
        qualification = _load(paths["external_qualification"])
        if not _receipt(qualification, "external_auditor_qualification_receipt_id") or qualification.get("status") != "externally_qualified" or qualification.get("external_authenticity_proven") is not True:
            raise Round670CampaignOperatorError("external auditor qualification is not eligible")
        completed.append("external_qualification_valid")
        if not paths["protected_roles"].is_file():
            return waiting("protected_role_commitment", "protected_roles", "python commit_round670_external_shadow_roles.py --intake <intake_result> --manifest <submission_manifest> --approval <auditor_approval> --output <protected_roles>")
        roles = _load(paths["protected_roles"])
        if not _receipt(roles, "protected_role_commitment_id") or roles.get("qualification_receipt_id") != qualification.get("external_auditor_qualification_receipt_id") or roles.get("protected_roles_assigned") is not True or roles.get("outcomes_opened") is not False:
            raise Round670CampaignOperatorError("protected role commitment differs")
        completed.append("protected_roles_valid")
        if not paths["hil_manifest"].is_file() or not paths["hil_qualification"].is_file():
            return waiting("hil_branch_qualification", "hil_qualification", "python qualify_round670_hil_branching.py --external-qualification <external_qualification> --trace-manifest <submission_manifest> --hil-manifest <hil_manifest> --output <hil_qualification>")
        hil = _load(paths["hil_qualification"])
        if not _receipt(hil, "hil_branch_qualification_receipt_id") or hil.get("status") != "hil_branch_execution_qualified" or hil.get("hil_branch_execution_eligible") is not True or hil.get("external_qualification_receipt_id") != qualification.get("external_auditor_qualification_receipt_id"):
            raise Round670CampaignOperatorError("HIL branch qualification differs")
        completed.append("hil_branch_qualification_valid")
        if not paths["execution_request"].is_file() or not paths["execution_authorization"].is_file():
            return waiting("candidate_execution_authorization", "execution_authorization", "python authorize_round670_hil_candidate_execution.py --hil-qualification <hil_qualification> --roles <protected_roles> --request <execution_request> --output <execution_authorization>")
        authorization = _load(paths["execution_authorization"])
        if not _receipt(authorization, "hil_candidate_execution_authorization_receipt_id") or authorization.get("status") != "hil_candidate_execution_authorized" or authorization.get("hil_candidate_execution_authorized") is not True or authorization.get("hil_branch_qualification_receipt_id") != hil.get("hil_branch_qualification_receipt_id") or authorization.get("protected_role_commitment_id") != roles.get("protected_role_commitment_id"):
            raise Round670CampaignOperatorError("candidate execution authorization differs")
        completed.append("candidate_execution_authorization_valid")
        if not paths["frozen_choice_manifest"].is_file() or not paths["frozen_choices"].is_file():
            return waiting("frozen_shadow_choices", "frozen_choice_manifest", "python freeze_round670_protected_shadow_choices.py <input_batches> --roles <protected_roles> --generated-at-utc <ISO_8601_UTC> --choices <frozen_choices> --manifest <frozen_choice_manifest>")
        choice_manifest = _load(paths["frozen_choice_manifest"])
        if not _receipt(choice_manifest, "frozen_choices_receipt_id") or choice_manifest.get("protected_role_commitment_id") != roles.get("protected_role_commitment_id") or choice_manifest.get("choices_frozen") is not True or choice_manifest.get("outcomes_released") is not False or choice_manifest.get("row_count") != 256 or choice_manifest.get("artifact_bytes") != paths["frozen_choices"].stat().st_size or choice_manifest.get("artifact_sha256") != hashlib.sha256(paths["frozen_choices"].read_bytes()).hexdigest():
            raise Round670CampaignOperatorError("frozen choice artifact differs")
        completed.append("frozen_choices_valid")
        if not paths["custodian_release"].is_file() or not paths["outcomes"].is_file() or not paths["outcome_verification"].is_file():
            return waiting("custodian_outcome_release", "outcome_verification", "python verify_round670_hil_outcome_release.py <outcomes> --authorization <execution_authorization> --roles <protected_roles> --release <custodian_release> --output <outcome_verification>")
        outcome_verification = _load(paths["outcome_verification"])
        if not _receipt(outcome_verification, "outcome_release_verification_receipt_id") or outcome_verification.get("protected_evaluation_authorized") is not True or outcome_verification.get("custodian_key_eligible") is not True or outcome_verification.get("execution_authorization_receipt_id") != authorization.get("hil_candidate_execution_authorization_receipt_id") or outcome_verification.get("frozen_choices_receipt_id") != choice_manifest.get("frozen_choices_receipt_id") or outcome_verification.get("outcome_artifact_sha256") != hashlib.sha256(paths["outcomes"].read_bytes()).hexdigest():
            raise Round670CampaignOperatorError("outcome release verification differs")
        completed.append("outcome_release_valid")
        if not paths["protected_evaluation"].is_file():
            return waiting("protected_decision_evaluation", "protected_evaluation", "python evaluate_round670_protected_hil_decisions.py --roles <protected_roles> --choice-manifest <frozen_choice_manifest> --choices <frozen_choices> --outcome-verification <outcome_verification> --outcomes <outcomes> --output <protected_evaluation>")
        evaluation = _load(paths["protected_evaluation"])
        if not _receipt(evaluation, "protected_hil_decision_evaluation_receipt_id") or evaluation.get("status") not in ("accepted", "rejected_preserved") or evaluation.get("protected_role_commitment_id") != roles.get("protected_role_commitment_id") or evaluation.get("frozen_choices_receipt_id") != choice_manifest.get("frozen_choices_receipt_id") or evaluation.get("outcome_release_verification_receipt_id") != outcome_verification.get("outcome_release_verification_receipt_id"):
            raise Round670CampaignOperatorError("protected evaluation differs")
        completed.append("protected_evaluation_valid")
        if not paths["replay_seal"].is_file():
            return waiting("independent_replay_and_seal", "replay_seal", "python seal_round670_protected_hil_evaluation.py --evidence-mode protected_external <all protected artifacts and authorization chain>")
        seal = _load(paths["replay_seal"])
        if not _receipt(seal, "round670_replay_seal_identity") or seal.get("status") != "sealed_external_result" or seal.get("external_hil_evidence_sealed") is not True or seal.get("round_completed") is not True or seal.get("recorded_evaluation_receipt_id") != evaluation.get("protected_hil_decision_evaluation_receipt_id"):
            raise Round670CampaignOperatorError("external replay seal differs")
        completed.append("external_replay_seal_valid")
        return _result(config["campaign_id"], "sealed_external_result_present", "complete", completed, None, None, seal.get("round670_replay_seal_identity"))
    except Round670CampaignOperatorError as error:
        return _result(config["campaign_id"], "rejected_preserved", "invalid_artifact", completed, None, None, str(error))


def _result(campaign_id: str, status: str, stage: str, completed: list[str], required_artifact: str | None, next_action: str | None, detail: str | None) -> dict[str, Any]:
    result = {"schema":"worldmodel.round670.external-hil-campaign-status.v1","round":670,"campaign_id":campaign_id,"status":status,"stage":stage,"completed_stages":completed,"completed_stage_count":len(completed),"required_artifact":required_artifact,"next_action":next_action,"detail":detail,"operator_is_evidence_authority":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False}
    result["campaign_status_receipt_id"] = hashlib.sha256(canonical(result)).hexdigest()
    return result


__all__ = ["PATH_KEYS", "Round670CampaignOperatorError", "inspect"]
