from __future__ import annotations
import hashlib,json,tempfile
from pathlib import Path
from src.round672_multiaxis_roles_structural_witness import Round672RoleStructuralWitnessError,execute,prove_manifest
from src.variable_scene_reasoning_contract import canonical
ROOT=Path(__file__).resolve().parent;POLICY=ROOT/"specs/round672_gate4_multiaxis_roles_structural_witness.json";RESULT=ROOT/"data/round-672-multiaxis-roles-structural-witness.json";EVIDENCE=ROOT/"data/round-672-multiaxis-roles-structural-witness-evidence.json"
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def valid(value,key):copy=dict(value);digest=copy.pop(key,None);return digest==hashlib.sha256(canonical(copy)).hexdigest()
def main():
 p=json.loads(POLICY.read_text());r=json.loads(RESULT.read_text());original=sha(RESULT);checks=[]
 def c(name,value):checks.append({"name":name,"passed":bool(value)})
 c("certificate_is_content_addressed",valid(r,"role_structural_witness_receipt_id"))
 c("gate3_lineage_is_exact",r["gate3_evidence_identity"]==p["predecessor"]["evidence_identity"] and sha(ROOT/p["predecessor"]["path"])==p["predecessor"]["sha256"])
 old=p["retained_roles"]
 c("retained_roles_are_exact_and_not_fresh",sha(ROOT/old["policy_path"])==old["policy_sha256"] and sha(ROOT/old["certificate_path"])==old["certificate_sha256"] and sha(ROOT/old["evidence_path"])==old["evidence_sha256"] and old["historical_exposure_must_remain_explicit"] and len(old["forbidden_campaign_roles"])==3)
 src=p["factorial_sources"]
 c("factorial_sources_separate_task_and_body",len(src)==2 and {x["axis"] for x in src}=={"fresh_task","fresh_embodiment"} and r["factorial_axes_separate"] and r["joint_transfer_report_required"])
 c("franka_lift_source_is_pinned_and_typed",src[0]["environment_id"]=="Isaac-Lift-Cube-Franka-v0" and len(src[0]["source_files"])==3 and all(len(x["sha256"])==64 for x in src[0]["source_files"]) and len(src[0]["qualified_terms"])==5)
 c("ur10_reach_source_matches_gate3_adapter",src[1]["environment_id"]=="Isaac-Reach-UR10-v0" and src[1]["gate3_adapter_id"]=="isaaclab-ur10-joint-position-v1" and len(src[1]["qualified_terms"])==4)
 template=p["external_role_template"]
 c("external_role_slots_have_fixed_cardinality",template["per_source"]=={"support_train":32,"support_calibration":16,"transfer_test":48,"stress":8,"decision":8} and r["fresh_role_slot_count"]==224 and r["fresh_support_slot_count"]==96 and r["fresh_final_slot_count"]==128)
 c("seed_and_target_custody_order_is_frozen",template["role_slots_fixed_before_model_training"] and template["actual_seed_commitment_after_complete_model_policy_freeze"] and template["support_targets_release_before_adapter_calibration_freeze"] and template["final_targets_release_once_after_support_freeze"])
 roles=p["campaign_roles"]
 c("nine_campaign_roles_are_unique",len(roles)==r["campaign_role_count"]==9 and len({x["role"] for x in roles})==9)
 c("shared_core_fit_is_development_only",next(x for x in roles if x["role"]=="development_train")["may_fit"][0]=="shared_core" and all("shared_core" not in x["may_fit"] for x in roles if x["role"]!="development_train"))
 c("test_stress_decision_roles_fit_nothing",all(not x["may_fit"] and x["may_not_fit"]==["any_parameter"] for x in roles if x["role"] in {"within_domain_replay_test","task_transfer_test","embodiment_transfer_test","stress","decision"}))
 schema=p["value_free_schema"]
 c("input_target_shapes_cover_horizons_and_masks",schema["input_schema"]["state_shape"]==[32] and schema["input_schema"]["action_shape"]==[16] and schema["target_schema"]["horizons"]==[1,2,5,10,25] and schema["target_schema"]["validity_shape"]==[32])
 c("loader_requires_target_commitment_and_one_open",schema["loader_schema"]["target_commitment_required_before_open"] and {"prove_structure","open_targets_once","open_count","failure_receipt"}.issubset(schema["loader_schema"]["required_methods"]))
 witnesses=r["source_role_witnesses"]
 c("all_fourteen_source_role_witnesses_are_valid",len(witnesses)==r["source_role_manifest_count"]==14 and all(valid(x,"witness_id") for x in witnesses) and not any(x["value_accessed"] or x["source_imported"] for x in witnesses))
 tx=r["transaction_witness"]
 c("atomic_transaction_witness_is_complete",valid(tx,"transaction_witness_id") and tx["source_role_witness_count"]==14 and tx["source_role_witness_ids"]==sorted(x["witness_id"] for x in witnesses) and tx["all_witnesses_before_open"] and tx["certificate_only_after_all_sources"] and tx["partial_metric_promotion_forbidden"] and tx["post_target_failure_final"] and tx["retry_after_target_open"] is False)
 base={"source_id":"test","source_revision":"0"*64,"environment_fingerprint":"1"*64,"role":"test","episode_slot_ids":["test:0"],"seed_commitment":"UNRELEASED","input_commitment":"UNRELEASED","target_commitment":"UNRELEASED","input_schema":schema["input_schema"],"target_schema":schema["target_schema"],"loader_schema":schema["loader_schema"],"output_schema":schema["output_schema"],"custodian_id":"test","release_state":"not_generated"}
 missing=False
 bad=dict(base);bad.pop("target_commitment")
 try:prove_manifest(p,bad)
 except Round672RoleStructuralWitnessError:missing=True
 c("missing_target_commitment_fails_before_import",missing)
 shape=False
 bad=dict(base);bad["input_schema"]=dict(bad["input_schema"]);bad["input_schema"]["state_shape"]=[31]
 try:prove_manifest(p,bad)
 except Round672RoleStructuralWitnessError:shape=True
 c("shape_mutation_fails_before_import",shape)
 digest=False
 bad=dict(base);bad["input_commitment"]="not-a-hash"
 try:prove_manifest(p,bad)
 except Round672RoleStructuralWitnessError:digest=True
 c("commitment_format_mutation_fails_before_import",digest)
 c("no_values_targets_inference_training_or_authority",all(r[x] is False for x in ("fresh_target_artifacts_exist","protected_evaluation_authorized","broad_generalization_claim_allowed","raw_values_read","source_imported","targets_created","targets_opened","model_inference_performed","training_executed","hardware_dispatch_performed","deployment_approved","physical_execution_authorized")) and r["progress_percent"]==97.34)
 second=False
 try:execute(ROOT,POLICY,RESULT)
 except Round672RoleStructuralWitnessError as exc:second=str(exc)=="Round 672 Gate 4 already exists"
 c("second_execution_fails_without_mutation",second and sha(RESULT)==original)
 mutation=False
 with tempfile.TemporaryDirectory() as td:
  bad=json.loads(json.dumps(p));bad["structural_witness_protocol"]["partial_metric_promotion_forbidden"]=False;bp=Path(td)/"policy.json";bo=Path(td)/"result.json";bp.write_text(json.dumps(bad))
  try:execute(ROOT,bp,bo)
  except Round672RoleStructuralWitnessError:mutation=not bo.exists()
 c("partial_metric_promotion_mutation_fails_before_output",mutation)
 evidence={"schema":"worldmodel.round672.multiaxis-roles-structural-witness-evidence.v1","round":672,"gate":4,"status":"pass" if all(x["passed"] for x in checks) else "fail","gate3_evidence_identity":r["gate3_evidence_identity"],"certificate_receipt_id":r["role_structural_witness_receipt_id"],"transaction_witness_id":tx["transaction_witness_id"],"result_sha256":original,"policy_sha256":sha(POLICY),"implementation_sha256":sha(ROOT/"src/round672_multiaxis_roles_structural_witness.py"),"cli_sha256":sha(ROOT/"build_round672_multiaxis_roles_structural_witness.py"),"checks":checks,"checks_passed":sum(x["passed"] for x in checks),"checks_total":len(checks),"progress_percent":97.34,"targets_created":False,"targets_opened":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();EVIDENCE.write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2));return 0 if evidence["status"]=="pass" else 1
if __name__=="__main__":raise SystemExit(main())
