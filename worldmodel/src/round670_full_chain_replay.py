"""Independent recomputation of the complete raw Round 670 external HIL evidence chain."""
from __future__ import annotations

import hashlib
import json
import tempfile
from pathlib import Path
from typing import Any

from .external_shadow_auditor_qualification import deterministic_role_assignment, qualify as qualify_auditor
from .external_shadow_trace_intake import inspect as inspect_intake
from .hardware_telemetry_contract import canonicalize
from .hil_branch_qualification import qualify as qualify_hil
from .hil_candidate_outcome_custody import authorize, verify_release
from .protected_hil_decision_evaluation import evaluate
from .protected_hil_decision_replay_seal import replay_and_seal
from .protected_shadow_choice_freezer import freeze
from .round670_campaign_operator import PATH_KEYS, Round670CampaignOperatorError, _load, _safe_paths
from .variable_scene_reasoning_contract import canonical


class Round670FullChainReplayError(ValueError):
    pass


def _exact(name: str, recomputed: dict[str, Any], recorded: dict[str, Any]) -> None:
    if canonical(recomputed) != canonical(recorded):
        raise Round670FullChainReplayError(f"{name} replay differs")


def replay(
    campaign_path: Path,
    *,
    telemetry_policy_path: Path,
    intake_contract_path: Path,
    auditor_contract_path: Path,
    auditor_registry_path: Path,
    hil_contract_path: Path,
    custody_contract_path: Path,
    custodian_registry_path: Path,
    evaluation_preregistration_path: Path,
    evaluation_policy_path: Path,
    replay_contract_path: Path,
    gate2_path: Path,
    proposal_policy_path: Path,
    calibration_path: Path,
    decision_preregistration_path: Path,
    constraints_path: Path,
    checkpoint_dir: Path,
    gate3_path: Path,
    supervisor_policy_path: Path,
) -> dict[str, Any]:
    try:
        config = _load(campaign_path)
        paths = _safe_paths(campaign_path, config)
    except Round670CampaignOperatorError as error:
        raise Round670FullChainReplayError(str(error)) from error
    missing = [key for key in PATH_KEYS if not paths[key].is_file()]
    if missing:
        raise Round670FullChainReplayError(f"campaign artifacts missing: {','.join(missing)}")

    manifest = _load(paths["submission_manifest"])
    telemetry_policy = _load(telemetry_policy_path)
    intake_contract = _load(intake_contract_path)
    auditor_contract = _load(auditor_contract_path)
    auditor_registry = _load(auditor_registry_path)
    hil_contract = _load(hil_contract_path)
    custody_contract = _load(custody_contract_path)
    custodian_registry = _load(custodian_registry_path)
    evaluation_preregistration = _load(evaluation_preregistration_path)
    evaluation_policy = _load(evaluation_policy_path)
    replay_contract = _load(replay_contract_path)

    recomputed_intake = inspect_intake(intake_contract_path.parents[1], paths["submission_manifest"], intake_contract, telemetry_policy)
    recorded_intake = _load(paths["intake_result"])
    _exact("external intake", recomputed_intake, recorded_intake)
    approval = _load(paths["auditor_approval"])
    recomputed_qualification = qualify_auditor(recomputed_intake, manifest, approval, auditor_registry, auditor_contract)
    recorded_qualification = _load(paths["external_qualification"])
    _exact("external qualification", recomputed_qualification, recorded_qualification)

    input_row = manifest["artifacts"]["input_batches"]
    input_batches_path = (paths["submission_manifest"].parent / input_row["path"]).resolve()
    try:
        input_batches_path.relative_to(paths["submission_manifest"].parent.resolve())
    except ValueError as error:
        raise Round670FullChainReplayError("input batches escape submission root") from error
    receipts = [canonicalize(json.loads(line), telemetry_policy)["shadow_input_receipt_id"] for line in input_batches_path.read_text().splitlines()]
    recomputed_roles = deterministic_role_assignment(recomputed_qualification, receipts, auditor_contract)
    recorded_roles = _load(paths["protected_roles"])
    _exact("protected roles", recomputed_roles, recorded_roles)

    hil_manifest = _load(paths["hil_manifest"])
    recomputed_hil = qualify_hil(recomputed_qualification, manifest, hil_manifest, paths["hil_manifest"], hil_contract)
    recorded_hil = _load(paths["hil_qualification"])
    _exact("HIL qualification", recomputed_hil, recorded_hil)
    execution_request = _load(paths["execution_request"])
    recomputed_authorization = authorize(recomputed_hil, recomputed_roles, execution_request, custody_contract)
    recorded_authorization = _load(paths["execution_authorization"])
    _exact("execution authorization", recomputed_authorization, recorded_authorization)

    recorded_choice_manifest = _load(paths["frozen_choice_manifest"])
    with tempfile.TemporaryDirectory(prefix="worldmodel-round670-full-replay-") as directory:
        replay_choices_path = Path(directory) / "frozen-choices.jsonl"
        recomputed_choice_manifest, _ = freeze(
            recomputed_roles,input_batches_path,telemetry_policy,gate2_path,proposal_policy_path,
            calibration_path,decision_preregistration_path,constraints_path,checkpoint_dir,
            _load(gate3_path),_load(supervisor_policy_path),replay_choices_path,
            generated_at_utc=recorded_choice_manifest["generated_at_utc"],
        )
        _exact("choice manifest", recomputed_choice_manifest, recorded_choice_manifest)
        if replay_choices_path.read_bytes() != paths["frozen_choices"].read_bytes():
            raise Round670FullChainReplayError("frozen choice rows replay differs")

    release = _load(paths["custodian_release"])
    recomputed_verification = verify_release(recomputed_authorization,recomputed_roles,release,paths["outcomes"],custodian_registry,custody_contract)
    recorded_verification = _load(paths["outcome_verification"])
    _exact("outcome release",recomputed_verification,recorded_verification)
    recomputed_evaluation = evaluate(evaluation_preregistration,evaluation_policy,recomputed_roles,recomputed_choice_manifest,paths["frozen_choices"],recomputed_verification,paths["outcomes"])
    recorded_evaluation = _load(paths["protected_evaluation"])
    _exact("protected evaluation",recomputed_evaluation,recorded_evaluation)
    recomputed_seal = replay_and_seal(evaluation_preregistration,evaluation_policy,recomputed_roles,recomputed_choice_manifest,paths["frozen_choices"],recomputed_verification,paths["outcomes"],recomputed_evaluation,replay_contract,evidence_mode="protected_external",external_qualification=recomputed_qualification,hil_qualification=recomputed_hil,execution_authorization=recomputed_authorization)
    recorded_seal = _load(paths["replay_seal"])
    _exact("external replay seal",recomputed_seal,recorded_seal)

    stages = {"external_intake":recomputed_intake["external_trace_intake_receipt_id"],"external_qualification":recomputed_qualification["external_auditor_qualification_receipt_id"],"protected_roles":recomputed_roles["protected_role_commitment_id"],"hil_qualification":recomputed_hil["hil_branch_qualification_receipt_id"],"execution_authorization":recomputed_authorization["hil_candidate_execution_authorization_receipt_id"],"frozen_choices":recomputed_choice_manifest["frozen_choices_receipt_id"],"outcome_release":recomputed_verification["outcome_release_verification_receipt_id"],"protected_evaluation":recomputed_evaluation["protected_hil_decision_evaluation_receipt_id"],"external_seal":recomputed_seal["round670_replay_seal_identity"]}
    result={"schema":"worldmodel.round670.full-external-chain-replay.v1","round":670,"gate":10,"status":"full_external_chain_replay_pass","campaign_id":config["campaign_id"],"replayed_stages":stages,"replayed_stage_count":len(stages),"all_stages_byte_exact":True,"external_hil_evidence_sealed":True,"round_completed":True,"same_submission_retry_allowed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["full_chain_replay_identity"]=hashlib.sha256(canonical(result)).hexdigest();return result


__all__=["Round670FullChainReplayError","replay"]
