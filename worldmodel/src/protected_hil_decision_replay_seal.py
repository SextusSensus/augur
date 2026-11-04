"""Independent, simulator-free replay and fail-preserving seal for Round 670."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from .protected_hil_decision_evaluation import evaluate
from .variable_scene_reasoning_contract import canonical


class ProtectedHilDecisionReplaySealError(ValueError):
    pass


def _receipt(row: dict[str, Any], key: str) -> bool:
    body = dict(row)
    stored = body.pop(key, None)
    return stored == hashlib.sha256(canonical(body)).hexdigest()


def replay_and_seal(
    preregistration_evidence: dict[str, Any],
    policy: dict[str, Any],
    roles: dict[str, Any],
    choice_manifest: dict[str, Any],
    choice_path: Path,
    outcome_verification: dict[str, Any],
    outcome_path: Path,
    recorded_evaluation: dict[str, Any],
    contract: dict[str, Any],
    *,
    evidence_mode: str,
    external_qualification: dict[str, Any] | None = None,
    hil_qualification: dict[str, Any] | None = None,
    execution_authorization: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if contract.get("status") != "frozen-before-replay-implementation-or-external-outcomes":
        raise ProtectedHilDecisionReplaySealError("replay contract differs")
    if evidence_mode not in ("readiness_fixture", "protected_external"):
        raise ProtectedHilDecisionReplaySealError("evidence mode differs")
    if not _receipt(recorded_evaluation, "protected_hil_decision_evaluation_receipt_id"):
        raise ProtectedHilDecisionReplaySealError("recorded evaluation receipt differs")
    if recorded_evaluation.get("status") not in contract["result_statuses_preserved"]:
        raise ProtectedHilDecisionReplaySealError("recorded evaluation status differs")

    replay = evaluate(
        preregistration_evidence,
        policy,
        roles,
        choice_manifest,
        choice_path,
        outcome_verification,
        outcome_path,
    )
    exact = canonical(replay) == canonical(recorded_evaluation)
    if not exact:
        raise ProtectedHilDecisionReplaySealError("protected evaluation replay differs")

    external_mode = evidence_mode == "protected_external"
    submission_id = str(roles.get("submission_id", ""))
    if external_mode:
        chain = (external_qualification, hil_qualification, execution_authorization)
        if any(item is None for item in chain):
            raise ProtectedHilDecisionReplaySealError("external authorization chain is incomplete")
        assert external_qualification is not None and hil_qualification is not None and execution_authorization is not None
        chain_valid = (
            _receipt(external_qualification, "external_auditor_qualification_receipt_id")
            and external_qualification.get("status") == "externally_qualified"
            and external_qualification.get("external_authenticity_proven") is True
            and roles.get("qualification_receipt_id") == external_qualification.get("external_auditor_qualification_receipt_id")
            and _receipt(hil_qualification, "hil_branch_qualification_receipt_id")
            and hil_qualification.get("status") == "hil_branch_execution_qualified"
            and hil_qualification.get("hil_branch_execution_eligible") is True
            and hil_qualification.get("external_qualification_receipt_id") == external_qualification.get("external_auditor_qualification_receipt_id")
            and _receipt(execution_authorization, "hil_candidate_execution_authorization_receipt_id")
            and execution_authorization.get("status") == "hil_candidate_execution_authorized"
            and execution_authorization.get("hil_candidate_execution_authorized") is True
            and execution_authorization.get("hil_branch_qualification_receipt_id") == hil_qualification.get("hil_branch_qualification_receipt_id")
            and execution_authorization.get("protected_role_commitment_id") == roles.get("protected_role_commitment_id")
            and outcome_verification.get("execution_authorization_receipt_id") == execution_authorization.get("hil_candidate_execution_authorization_receipt_id")
        )
        if (
            not chain_valid
            or not submission_id
            or submission_id.startswith("synthetic")
            or outcome_verification.get("custodian_key_eligible") is not True
            or outcome_verification.get("protected_outcomes_verified") is not True
            or outcome_verification.get("real_robot_outcomes_claimed") is not False
        ):
            raise ProtectedHilDecisionReplaySealError("external evidence qualification differs")

    artifacts = {
        "preregistration_evidence_sha256": hashlib.sha256(canonical(preregistration_evidence)).hexdigest(),
        "policy_sha256": hashlib.sha256(canonical(policy)).hexdigest(),
        "roles_sha256": hashlib.sha256(canonical(roles)).hexdigest(),
        "choice_manifest_sha256": hashlib.sha256(canonical(choice_manifest)).hexdigest(),
        "choice_rows_sha256": hashlib.sha256(choice_path.read_bytes()).hexdigest(),
        "outcome_verification_sha256": hashlib.sha256(canonical(outcome_verification)).hexdigest(),
        "outcome_rows_sha256": hashlib.sha256(outcome_path.read_bytes()).hexdigest(),
        "recorded_evaluation_sha256": hashlib.sha256(canonical(recorded_evaluation)).hexdigest(),
    }
    if external_mode:
        assert external_qualification is not None and hil_qualification is not None and execution_authorization is not None
        artifacts.update({
            "external_qualification_sha256": hashlib.sha256(canonical(external_qualification)).hexdigest(),
            "hil_qualification_sha256": hashlib.sha256(canonical(hil_qualification)).hexdigest(),
            "execution_authorization_sha256": hashlib.sha256(canonical(execution_authorization)).hexdigest(),
        })
    result = {
        "schema": "worldmodel.round670.protected-evaluation-replay-seal.v1",
        "round": 670,
        "gate": 10,
        "status": "sealed_external_result" if external_mode else "readiness_replay_pass",
        "evidence_mode": evidence_mode,
        "recorded_evaluation_status": recorded_evaluation["status"],
        "recorded_evaluation_receipt_id": recorded_evaluation["protected_hil_decision_evaluation_receipt_id"],
        "replayed_evaluation_receipt_id": replay["protected_hil_decision_evaluation_receipt_id"],
        "byte_exact_canonical_replay": exact,
        "artifacts": artifacts,
        "artifact_count": len(artifacts),
        "failure_preserved_without_retry": recorded_evaluation["status"] == "rejected_preserved",
        "same_submission_retry_allowed": False,
        "external_hil_evidence_sealed": external_mode,
        "round_completed": external_mode,
        "authorized_claim": contract["passing_claim"] if external_mode and recorded_evaluation["status"] == "accepted" else None,
        "real_robot_control_claimed": False,
        "hardware_dispatch_performed": False,
        "deployment_approved": False,
        "physical_execution_authorized": False,
    }
    result["round670_replay_seal_identity"] = hashlib.sha256(canonical(result)).hexdigest()
    return result


def execute(
    preregistration_path: Path,
    policy_path: Path,
    roles_path: Path,
    choice_manifest_path: Path,
    choice_path: Path,
    outcome_verification_path: Path,
    outcome_path: Path,
    recorded_evaluation_path: Path,
    contract_path: Path,
    output_path: Path,
    *,
    evidence_mode: str,
    external_qualification_path: Path | None = None,
    hil_qualification_path: Path | None = None,
    execution_authorization_path: Path | None = None,
) -> dict[str, Any]:
    result = replay_and_seal(
        json.loads(preregistration_path.read_text()),
        json.loads(policy_path.read_text()),
        json.loads(roles_path.read_text()),
        json.loads(choice_manifest_path.read_text()),
        choice_path,
        json.loads(outcome_verification_path.read_text()),
        outcome_path,
        json.loads(recorded_evaluation_path.read_text()),
        json.loads(contract_path.read_text()),
        evidence_mode=evidence_mode,
        external_qualification=json.loads(external_qualification_path.read_text()) if external_qualification_path else None,
        hil_qualification=json.loads(hil_qualification_path.read_text()) if hil_qualification_path else None,
        execution_authorization=json.loads(execution_authorization_path.read_text()) if execution_authorization_path else None,
    )
    output_path.write_bytes(canonical(result))
    return result


__all__ = ["ProtectedHilDecisionReplaySealError", "execute", "replay_and_seal"]
