from __future__ import annotations

import copy
import hashlib
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.round670_campaign_operator import PATH_KEYS, Round670CampaignOperatorError, inspect  # noqa: E402
from src.variable_scene_reasoning_contract import canonical  # noqa: E402


def signed(body: dict, key: str) -> dict:
    result = copy.deepcopy(body)
    result[key] = hashlib.sha256(canonical(result)).hexdigest()
    return result


def write(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(canonical(value))


def main() -> int:
    checks = []
    def check(name: str, condition: bool) -> None: checks.append({"name":name,"passed":bool(condition)})
    with tempfile.TemporaryDirectory(prefix="worldmodel-round670-operator-") as directory:
        root=Path(directory);paths={key:f"artifacts/{key}.json" for key in PATH_KEYS};paths["frozen_choices"]="artifacts/frozen-choices.jsonl";paths["outcomes"]="artifacts/outcomes.jsonl"
        config={"schema":"worldmodel.round670.external-hil-campaign.v1","campaign_id":"external-lab-campaign-001","paths":paths};config_path=root/"campaign.json";write(config_path,config)
        artifact={key:root/value for key,value in paths.items()}
        result=inspect(config_path);check("missing_submission_reports_first_action",result["stage"]=="external_submission" and result["required_artifact"]=="submission_manifest")
        write(artifact["submission_manifest"],{});result=inspect(config_path);check("submission_advances_to_intake",result["stage"]=="trace_intake")
        intake=signed({"status":"awaiting_external_auditor","structurally_complete":True},"external_trace_intake_receipt_id");write(artifact["intake_result"],intake);result=inspect(config_path);check("valid_intake_advances_to_auditor",result["stage"]=="external_auditor_qualification")
        write(artifact["auditor_approval"],{});qualification=signed({"status":"externally_qualified","external_authenticity_proven":True},"external_auditor_qualification_receipt_id");write(artifact["external_qualification"],qualification);result=inspect(config_path);check("qualified_auditor_advances_to_roles",result["stage"]=="protected_role_commitment")
        roles=signed({"qualification_receipt_id":qualification["external_auditor_qualification_receipt_id"],"protected_roles_assigned":True,"outcomes_opened":False},"protected_role_commitment_id");write(artifact["protected_roles"],roles);write(artifact["hil_manifest"],{});result=inspect(config_path);check("roles_advance_to_hil_qualification",result["stage"]=="hil_branch_qualification")
        hil=signed({"status":"hil_branch_execution_qualified","hil_branch_execution_eligible":True,"external_qualification_receipt_id":qualification["external_auditor_qualification_receipt_id"]},"hil_branch_qualification_receipt_id");write(artifact["hil_qualification"],hil);write(artifact["execution_request"],{});result=inspect(config_path);check("hil_qualification_advances_to_execution_authority",result["stage"]=="candidate_execution_authorization")
        authorization=signed({"status":"hil_candidate_execution_authorized","hil_candidate_execution_authorized":True,"hil_branch_qualification_receipt_id":hil["hil_branch_qualification_receipt_id"],"protected_role_commitment_id":roles["protected_role_commitment_id"]},"hil_candidate_execution_authorization_receipt_id");write(artifact["execution_authorization"],authorization);result=inspect(config_path);check("execution_authority_advances_to_frozen_choices",result["stage"]=="frozen_shadow_choices")
        artifact["frozen_choices"].parent.mkdir(parents=True,exist_ok=True);artifact["frozen_choices"].write_text("{}\n"*256);choice_manifest=signed({"protected_role_commitment_id":roles["protected_role_commitment_id"],"choices_frozen":True,"outcomes_released":False,"row_count":256,"artifact_bytes":artifact["frozen_choices"].stat().st_size,"artifact_sha256":hashlib.sha256(artifact["frozen_choices"].read_bytes()).hexdigest()},"frozen_choices_receipt_id");write(artifact["frozen_choice_manifest"],choice_manifest);result=inspect(config_path);check("frozen_choices_advance_to_custody",result["stage"]=="custodian_outcome_release")
        write(artifact["custodian_release"],{});artifact["outcomes"].parent.mkdir(parents=True,exist_ok=True);artifact["outcomes"].write_text("{}\n");verification=signed({"protected_evaluation_authorized":True,"custodian_key_eligible":True,"execution_authorization_receipt_id":authorization["hil_candidate_execution_authorization_receipt_id"],"frozen_choices_receipt_id":choice_manifest["frozen_choices_receipt_id"],"outcome_artifact_sha256":hashlib.sha256(artifact["outcomes"].read_bytes()).hexdigest()},"outcome_release_verification_receipt_id");write(artifact["outcome_verification"],verification);result=inspect(config_path);check("custody_advances_to_protected_evaluation",result["stage"]=="protected_decision_evaluation")
        evaluation=signed({"status":"accepted","protected_role_commitment_id":roles["protected_role_commitment_id"],"frozen_choices_receipt_id":choice_manifest["frozen_choices_receipt_id"],"outcome_release_verification_receipt_id":verification["outcome_release_verification_receipt_id"]},"protected_hil_decision_evaluation_receipt_id");write(artifact["protected_evaluation"],evaluation);result=inspect(config_path);check("evaluation_advances_to_independent_seal",result["stage"]=="independent_replay_and_seal")
        seal=signed({"status":"sealed_external_result","external_hil_evidence_sealed":True,"round_completed":True,"recorded_evaluation_receipt_id":evaluation["protected_hil_decision_evaluation_receipt_id"]},"round670_replay_seal_identity");write(artifact["replay_seal"],seal);result=inspect(config_path);check("valid_external_seal_is_terminal",result["status"]=="sealed_external_result_present" and result["stage"]=="complete" and result["completed_stage_count"]==10)
        stable=inspect(config_path);check("terminal_status_receipt_is_deterministic",stable["campaign_status_receipt_id"]==result["campaign_status_receipt_id"])

        bad=copy.deepcopy(intake);bad["structurally_complete"]=False;write(artifact["intake_result"],bad);check("tampered_intake_is_rejected",inspect(config_path)["status"]=="rejected_preserved");write(artifact["intake_result"],intake)
        bad=copy.deepcopy(roles);bad["qualification_receipt_id"]="0"*64;bad=signed({k:v for k,v in bad.items() if k!="protected_role_commitment_id"},"protected_role_commitment_id");write(artifact["protected_roles"],bad);check("role_lineage_attack_is_rejected",inspect(config_path)["status"]=="rejected_preserved");write(artifact["protected_roles"],roles)
        original=artifact["frozen_choices"].read_bytes();artifact["frozen_choices"].write_bytes(original+b"\n");check("choice_artifact_tamper_is_rejected",inspect(config_path)["status"]=="rejected_preserved");artifact["frozen_choices"].write_bytes(original)
        escaped=copy.deepcopy(config);escaped["paths"]["outcomes"]="../outside.json";write(config_path,escaped)
        try:inspect(config_path);path_rejected=False
        except Round670CampaignOperatorError:path_rejected=True
        check("campaign_path_escape_is_rejected",path_rejected)

    passed=sum(item["passed"] for item in checks);e={"schema":"worldmodel.round670.external-hil-campaign-operator-readiness-evidence.v1","round":670,"gate":10,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"operator_sha256":hashlib.sha256((ROOT/"src/round670_campaign_operator.py").read_bytes()).hexdigest(),"cli_sha256":hashlib.sha256((ROOT/"manage_round670_external_hil_campaign.py").read_bytes()).hexdigest(),"template_sha256":hashlib.sha256((ROOT/"examples/round670_hardware_shadow/external_submission/campaign.json").read_bytes()).hexdigest(),"operator_is_evidence_authority":False,"external_campaign_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-670-external-hil-campaign-operator-readiness-evidence.json").write_bytes(canonical(e));assert passed==len(checks)==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0


if __name__ == "__main__": raise SystemExit(main())
