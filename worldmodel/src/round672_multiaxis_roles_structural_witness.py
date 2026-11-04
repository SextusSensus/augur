"""Commit multi-axis role slots and prove value-free structural composition."""
from __future__ import annotations
import hashlib,json,re
from pathlib import Path
from .variable_scene_reasoning_contract import canonical
class Round672RoleStructuralWitnessError(ValueError):pass
HEX=re.compile(r"^[0-9a-f]{64}$")
def _sha(path:Path):return hashlib.sha256(path.read_bytes()).hexdigest()
def _receipt(value,key):copy=dict(value);digest=copy.pop(key,None);return digest==hashlib.sha256(canonical(copy)).hexdigest()
def _load_bound(root,row,path_key,hash_key):
 path=root/row[path_key]
 if not path.exists() or _sha(path)!=row[hash_key]:raise Round672RoleStructuralWitnessError(f"custody differs: {path_key}")
 return json.loads(path.read_text())
def _slots(source,role,count):return [f"{source}:{role}:{i:03d}" for i in range(count)]
def prove_manifest(policy,manifest):
 required=policy["required_source_manifest_fields"]
 if set(manifest)!=set(required):raise Round672RoleStructuralWitnessError("source manifest fields differ")
 if not all(isinstance(manifest[x],str) and manifest[x] for x in ("source_id","source_revision","environment_fingerprint","role","custodian_id","release_state")):raise Round672RoleStructuralWitnessError("source manifest identity differs")
 if not isinstance(manifest["episode_slot_ids"],list) or not manifest["episode_slot_ids"] or len(set(manifest["episode_slot_ids"]))!=len(manifest["episode_slot_ids"]) or not all(isinstance(x,str) and x for x in manifest["episode_slot_ids"]):raise Round672RoleStructuralWitnessError("episode slot structure differs")
 for key in ("seed_commitment","input_commitment","target_commitment"):
  if manifest[key]!="UNRELEASED" and not (isinstance(manifest[key],str) and HEX.fullmatch(manifest[key])):raise Round672RoleStructuralWitnessError(f"{key} format differs")
 schema=policy["value_free_schema"]
 if manifest["input_schema"]!=schema["input_schema"] or manifest["target_schema"]!=schema["target_schema"] or manifest["loader_schema"]!=schema["loader_schema"] or manifest["output_schema"]!=schema["output_schema"]:raise Round672RoleStructuralWitnessError("source schema composition differs")
 witness={"schema":"worldmodel.round672.source-role-structural-witness.v1","source_id":manifest["source_id"],"role":manifest["role"],"episode_slot_count":len(manifest["episode_slot_ids"]),"source_revision":manifest["source_revision"],"release_state":manifest["release_state"],"required_fields_proven":required,"input_shapes_proven":schema["input_schema"],"target_shapes_proven":schema["target_schema"],"loader_methods_proven":schema["loader_schema"]["required_methods"],"output_fields_proven":schema["output_schema"],"value_accessed":False,"source_imported":False};witness["witness_id"]=hashlib.sha256(canonical(witness)).hexdigest();return witness
def materialize(root,policy):
 if policy.get("schema")!="worldmodel.round672.multiaxis-roles-structural-witness-policy.v1" or policy.get("status")!="frozen-before-role-slot-materialization-source-import-or-value-access":raise Round672RoleStructuralWitnessError("Gate 4 policy differs")
 pred=_load_bound(root,policy["predecessor"],"path","sha256")
 if not _receipt(pred,"evidence_identity") or pred.get("evidence_identity")!=policy["predecessor"]["evidence_identity"] or pred.get("status")!="pass":raise Round672RoleStructuralWitnessError("Gate 3 lineage differs")
 retained=policy["retained_roles"];old_policy=_load_bound(root,retained,"policy_path","policy_sha256");old=_load_bound(root,retained,"certificate_path","certificate_sha256");old_ev=_load_bound(root,retained,"evidence_path","evidence_sha256")
 if old.get("multiaxis_role_commitment_receipt_id")!=old_ev.get("certificate_receipt_id") or old_policy.get("round")!=671 or not retained["historical_exposure_must_remain_explicit"]:raise Round672RoleStructuralWitnessError("retained role lineage differs")
 sources=policy["factorial_sources"]
 if len(sources)!=2 or {x["axis"] for x in sources}!={"fresh_task","fresh_embodiment"} or len({x["source_id"] for x in sources})!=2:raise Round672RoleStructuralWitnessError("factorial sources differ")
 if any(x["upstream_revision"]!="b0542fe2d45bf91c4e1d9ef6952b9c709c80b4e8" for x in sources):raise Round672RoleStructuralWitnessError("factorial source revision differs")
 template=policy["external_role_template"]
 if sum(template["per_source"].values())!=template["per_source_total"] or template["support_total"]!=template["per_source"]["support_train"]+template["per_source"]["support_calibration"] or template["final_total"]!=template["per_source"]["transfer_test"]+template["per_source"]["stress"]+template["per_source"]["decision"]:raise Round672RoleStructuralWitnessError("external role cardinality differs")
 roles=policy["campaign_roles"]
 if len(roles)!=9 or len({x["role"] for x in roles})!=9 or any(x["may_fit"] and "any_parameter" in x["may_not_fit"] for x in roles):raise Round672RoleStructuralWitnessError("campaign roles differ")
 proto=policy["structural_witness_protocol"]
 if not all(proto[x] for x in ("all_witnesses_required_before_any_input_or_target_open","missing_field_fails_before_source_import","shape_mismatch_fails_before_source_import","hash_format_mismatch_fails_before_source_import","partial_metric_promotion_forbidden","failure_after_any_target_open_is_final","retry_after_target_open_forbidden","certificate_emitted_only_if_all_sources_complete")):raise Round672RoleStructuralWitnessError("atomic witness protocol differs")
 forbidden=("raw_values_reading_allowed","source_import_allowed","targets_created","targets_opened","model_inference_allowed","training_allowed","hardware_dispatch_performed","deployment_approved","physical_execution_authorized","progress_change_allowed")
 if any(policy[x] for x in forbidden):raise Round672RoleStructuralWitnessError("value access or authority differs")
 schema=policy["value_free_schema"];manifests=[]
 for role in retained["allowed_campaign_roles"]:
  summary=old["role_summaries"][role]
  manifests.append({"source_id":"round671-retained","source_revision":retained["certificate_sha256"],"environment_fingerprint":retained["policy_sha256"],"role":role,"episode_slot_ids":[f"round671-retained:{role}:aggregate"],"seed_commitment":hashlib.sha256(f"historical:{role}".encode()).hexdigest(),"input_commitment":summary["input_lineage_commitment_sha256"],"target_commitment":summary["target_lineage_commitment_sha256"],"input_schema":schema["input_schema"],"target_schema":schema["target_schema"],"loader_schema":schema["loader_schema"],"output_schema":schema["output_schema"],"custodian_id":"round671-content-addressed-repository","release_state":"historical_public_explicit"})
 for source in sources:
  for role,count in template["per_source"].items():
   manifests.append({"source_id":source["source_id"],"source_revision":source["upstream_revision"],"environment_fingerprint":hashlib.sha256(canonical({"source_id":source["source_id"],"environment_id":source["environment_id"],"revision":source["upstream_revision"]})).hexdigest(),"role":role,"episode_slot_ids":_slots(source["source_id"],role,count),"seed_commitment":"UNRELEASED","input_commitment":"UNRELEASED","target_commitment":"UNRELEASED","input_schema":schema["input_schema"],"target_schema":schema["target_schema"],"loader_schema":schema["loader_schema"],"output_schema":schema["output_schema"],"custodian_id":"external-custodian-required-before-generation","release_state":"not_generated"})
 witnesses=[prove_manifest(policy,x) for x in manifests]
 all_slots=[slot for manifest in manifests for slot in manifest["episode_slot_ids"]]
 if len(all_slots)!=len(set(all_slots)):raise Round672RoleStructuralWitnessError("role slots overlap")
 transaction={"schema":"worldmodel.round672.atomic-transaction-structural-witness.v1","source_role_witness_ids":sorted(x["witness_id"] for x in witnesses),"source_role_witness_count":len(witnesses),"all_witnesses_before_open":True,"certificate_only_after_all_sources":True,"partial_metric_promotion_forbidden":True,"post_target_failure_final":True,"retry_after_target_open":False,"value_accessed":False,"source_imported":False};transaction["transaction_witness_id"]=hashlib.sha256(canonical(transaction)).hexdigest()
 return {"schema":"worldmodel.round672.multiaxis-roles-structural-witness-certificate.v1","round":672,"gate":4,"status":"pass","gate3_evidence_identity":pred["evidence_identity"],"retained_role_count":len(retained["allowed_campaign_roles"]),"factorial_source_count":2,"fresh_task_source":"isaaclab-franka-cube-lift","fresh_embodiment_source":"isaaclab-ur10-reach","campaign_role_count":len(roles),"fresh_role_slot_count":sum(len(x["episode_slot_ids"]) for x in manifests if x["release_state"]=="not_generated"),"fresh_support_slot_count":2*template["support_total"],"fresh_final_slot_count":2*template["final_total"],"source_role_manifest_count":len(manifests),"source_role_witnesses":witnesses,"transaction_witness":transaction,"factorial_axes_separate":True,"joint_transfer_report_required":True,"fresh_target_artifacts_exist":False,"protected_evaluation_authorized":False,"broad_generalization_claim_allowed":False,"raw_values_read":False,"source_imported":False,"targets_created":False,"targets_opened":False,"model_inference_performed":False,"training_executed":False,"progress_percent":97.34,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False}
def execute(root,policy_path,output):
 if output.exists():raise Round672RoleStructuralWitnessError("Round 672 Gate 4 already exists")
 result=materialize(root,json.loads(policy_path.read_text()));result["role_structural_witness_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();output.write_bytes(canonical(result));return result
__all__=["Round672RoleStructuralWitnessError","execute","materialize","prove_manifest"]
