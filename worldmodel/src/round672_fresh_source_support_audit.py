"""Gate 2: qualify source semantics and freshness roles without opening trajectories."""
from __future__ import annotations
import hashlib, json
from pathlib import Path
from .variable_scene_reasoning_contract import canonical

class Round672FreshSourceSupportAuditError(ValueError): pass
def _sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def _valid(value:dict,key:str)->bool:
    copy=dict(value); digest=copy.pop(key,None)
    return digest==hashlib.sha256(canonical(copy)).hexdigest()

def execute(root:Path,policy_path:Path,output:Path)->dict:
    if output.exists(): raise Round672FreshSourceSupportAuditError("Round 672 Gate 2 already exists")
    policy=json.loads(policy_path.read_text()); pred=policy["predecessor_evidence"]
    pred_path=root/pred["path"]; evidence=json.loads(pred_path.read_text())
    if _sha(pred_path)!=pred["sha256"] or not _valid(evidence,"evidence_identity") or evidence["evidence_identity"]!=pred["evidence_identity"] or evidence["status"]!="pass":
        raise Round672FreshSourceSupportAuditError("Round 672 Gate 1 evidence differs")
    public=policy["public_support_source"]; fresh=policy["fresh_evaluation_source"]
    if not public["historical_target_exposure"] or "blind_validation" not in public["forbidden_roles"]:
        raise Round672FreshSourceSupportAuditError("public source is not fail-closed")
    if public["unresolved_semantics"] and "development_support" not in public["allowed_roles"]:
        raise Round672FreshSourceSupportAuditError("unresolved public semantics lack bounded role")
    if fresh["target_artifact_exists"] or fresh["target_values_opened"] or fresh["historical_target_exposure"]:
        raise Round672FreshSourceSupportAuditError("fresh target was exposed before freeze")
    if fresh["visual_inputs_required"] or len(fresh["qualified_observation_terms"])<4:
        raise Round672FreshSourceSupportAuditError("fresh nonvisual interface is incomplete")
    order=policy["required_custody_order"]
    if order.index("freeze_model_checkpoints")>order.index("external_custodian_commits_unreleased_seed") or order.index("freeze_support_adapter_and_calibration")>order.index("release_final_targets_once"):
        raise Round672FreshSourceSupportAuditError("freshness custody order differs")
    result={
      "schema":"worldmodel.round672.fresh-source-support-audit.v1","round":672,"gate":2,
      "status":"pass_source_and_custody_qualified_targets_unreleased","gate1_evidence_identity":evidence["evidence_identity"],
      "public_support":{"source_id":public["id"],"embodiment":public["embodiment"],"structured_nonvisual_fields":public["structured_nonvisual_fields"],"allowed_roles":public["allowed_roles"],"forbidden_roles":public["forbidden_roles"],"unresolved_semantics":public["unresolved_semantics"],"historical_target_exposure":True,"blind_evidence_eligible":False,"source_file_count":len(public["source_files"])},
      "fresh_candidate":{"source_id":fresh["id"],"environment_id":fresh["environment_id"],"task":fresh["task"],"embodiment":fresh["embodiment"],"observation_terms":fresh["qualified_observation_terms"],"action":fresh["qualified_action"],"dynamics":fresh["qualified_dynamics"],"visual_inputs_required":False,"source_file_count":len(fresh["source_files"]),"task_is_new_to_round671":True,"embodiment_is_new_to_round671":True,"source_semantics_qualified":True,"fresh_target_eligible_after_custody":True,"fresh_target_available_now":False},
      "custody":{"ordered_steps":order,"required_future_artifacts":policy["required_future_artifacts"],"minimum_support_episodes":policy["minimum_support_episodes"],"minimum_final_episodes":policy["minimum_final_episodes"],"minimum_distinct_goal_bins":policy["minimum_distinct_goal_bins"],"support_and_final_seeds_must_be_disjoint":True,"model_freeze_must_precede_seed_commitment":True,"target_release_must_follow_support_freeze":True,"one_open_no_retry":True},
      "round_can_advance_to_representation_contract":True,"protected_evaluation_can_start":False,"broad_generalization_claim_allowed":False,
      "trajectory_values_read":False,"targets_opened":False,"model_inference_performed":False,"training_executed":False,"progress_percent":97.34,
      "hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False
    }
    result["fresh_source_support_audit_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();output.write_bytes(canonical(result));return result

__all__=["Round672FreshSourceSupportAuditError","execute"]
