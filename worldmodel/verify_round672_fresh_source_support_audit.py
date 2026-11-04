from __future__ import annotations
import hashlib,json,tempfile
from pathlib import Path
from src.round672_fresh_source_support_audit import Round672FreshSourceSupportAuditError,execute
from src.variable_scene_reasoning_contract import canonical
ROOT=Path(__file__).resolve().parent; POLICY=ROOT/"specs/round672_gate2_fresh_source_support_audit_policy.json"; RESULT=ROOT/"data/round-672-fresh-source-support-audit.json"; EVIDENCE=ROOT/"data/round-672-fresh-source-support-audit-evidence.json"
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def valid(value,key):copy=dict(value);digest=copy.pop(key,None);return digest==hashlib.sha256(canonical(copy)).hexdigest()
def main():
 p=json.loads(POLICY.read_text());r=json.loads(RESULT.read_text());original=sha(RESULT);checks=[]
 def c(name,value):checks.append({"name":name,"passed":bool(value)})
 c("audit_is_content_addressed",valid(r,"fresh_source_support_audit_receipt_id"))
 c("gate1_predecessor_is_exact",r["gate1_evidence_identity"]==p["predecessor_evidence"]["evidence_identity"] and sha(ROOT/p["predecessor_evidence"]["path"])==p["predecessor_evidence"]["sha256"])
 public=r["public_support"];fresh=r["fresh_candidate"];custody=r["custody"]
 c("public_widowx_source_is_revision_pinned",len(p["public_support_source"]["dataset_revision"])==40 and public["source_file_count"]==5 and all(len(x["sha256"])==64 and x["bytes"]>0 for x in p["public_support_source"]["source_files"]))
 c("public_source_has_structured_nonvisual_interface",set(["observation.state","action","timestamp","episode_index"]).issubset(public["structured_nonvisual_fields"]))
 c("public_source_is_support_only",public["historical_target_exposure"] is True and public["blind_evidence_eligible"] is False and {"blind_validation","final_task_transfer","final_embodiment_transfer"}.issubset(public["forbidden_roles"]))
 c("unresolved_public_semantics_are_preserved",len(public["unresolved_semantics"])==3 and "converted seven-state coordinate ordering" in public["unresolved_semantics"])
 c("fresh_ur10_environment_is_revision_pinned",p["fresh_evaluation_source"]["upstream_revision"]=="b0542fe2d45bf91c4e1d9ef6952b9c709c80b4e8" and fresh["environment_id"]=="Isaac-Reach-UR10-v0" and fresh["source_file_count"]==3)
 c("fresh_task_and_body_are_distinct",fresh["task_is_new_to_round671"] is True and fresh["embodiment_is_new_to_round671"] is True)
 c("fresh_interface_is_nonvisual_and_action_typed",fresh["visual_inputs_required"] is False and len(fresh["observation_terms"])==4 and fresh["action"]["type"]=="joint_position_setpoint")
 c("fresh_targets_do_not_exist_or_leak",fresh["fresh_target_available_now"] is False and r["targets_opened"] is False and p["fresh_evaluation_source"]["target_artifact_exists"] is False and p["fresh_evaluation_source"]["historical_target_exposure"] is False)
 order=custody["ordered_steps"]
 c("model_and_policy_freeze_precede_external_seed",order.index("freeze_model_checkpoints")<order.index("external_custodian_commits_unreleased_seed") and order.index("freeze_uncertainty_and_decision_policy")<order.index("external_custodian_commits_unreleased_seed"))
 c("support_freeze_precedes_single_target_release",order.index("freeze_support_adapter_and_calibration")<order.index("release_final_targets_once")<order.index("atomic_evaluation_and_no_retry") and custody["one_open_no_retry"] is True)
 c("future_roles_have_minimum_power_and_disjointness",custody["minimum_support_episodes"]>=32 and custody["minimum_final_episodes"]>=64 and custody["minimum_distinct_goal_bins"]>=8 and custody["support_and_final_seeds_must_be_disjoint"] is True)
 c("no_values_inference_training_or_authority",r["trajectory_values_read"] is False and r["model_inference_performed"] is False and r["training_executed"] is False and r["hardware_dispatch_performed"] is False and r["deployment_approved"] is False and r["physical_execution_authorized"] is False)
 c("gate_advances_only_to_contract_design",r["round_can_advance_to_representation_contract"] is True and r["protected_evaluation_can_start"] is False and r["broad_generalization_claim_allowed"] is False and r["progress_percent"]==97.34)
 second=False
 try:execute(ROOT,POLICY,RESULT)
 except Round672FreshSourceSupportAuditError as exc:second=str(exc)=="Round 672 Gate 2 already exists"
 c("second_execution_fails_without_mutation",second and sha(RESULT)==original)
 mutation=False
 with tempfile.TemporaryDirectory() as td:
  bad=dict(p);bad["fresh_evaluation_source"]=dict(bad["fresh_evaluation_source"]);bad["fresh_evaluation_source"]["historical_target_exposure"]=True;bp=Path(td)/"policy.json";bo=Path(td)/"result.json";bp.write_text(json.dumps(bad))
  try:execute(ROOT,bp,bo)
  except Round672FreshSourceSupportAuditError:mutation=not bo.exists()
 c("historical_exposure_mutation_fails_before_output",mutation)
 evidence={"schema":"worldmodel.round672.fresh-source-support-audit-evidence.v1","round":672,"gate":2,"status":"pass" if all(x["passed"] for x in checks) else "fail","gate1_evidence_identity":r["gate1_evidence_identity"],"audit_receipt_id":r["fresh_source_support_audit_receipt_id"],"result_sha256":original,"policy_sha256":sha(POLICY),"implementation_sha256":sha(ROOT/"src/round672_fresh_source_support_audit.py"),"cli_sha256":sha(ROOT/"build_round672_fresh_source_support_audit.py"),"checks":checks,"checks_passed":sum(x["passed"] for x in checks),"checks_total":len(checks),"fresh_target_available_now":False,"progress_percent":97.34,"targets_opened":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();EVIDENCE.write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2));return 0 if evidence["status"]=="pass" else 1
if __name__=="__main__":raise SystemExit(main())
