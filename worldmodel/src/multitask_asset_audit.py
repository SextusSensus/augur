"""Round 671 structured multi-task/environment asset and eligibility audit."""
from __future__ import annotations
import hashlib,json
from pathlib import Path
from typing import Any
from .variable_scene_reasoning_contract import canonical

class MultitaskAssetAuditError(ValueError):pass
def _receipt(row,key):body=dict(row);stored=body.pop(key,None);return stored==hashlib.sha256(canonical(body)).hexdigest()
def audit(root:Path,policy:dict[str,Any])->dict[str,Any]:
 if policy.get("schema")!="worldmodel.round671.multitask-asset-audit-policy.v1" or policy.get("status")!="frozen-before-audit":raise MultitaskAssetAuditError("policy differs")
 predecessor_path=(root/policy["predecessor"]["path"]).resolve();predecessor_path.relative_to(root.resolve());predecessor=json.loads(predecessor_path.read_text())
 if not _receipt(predecessor,"evidence_identity") or predecessor.get("evidence_identity")!=policy["predecessor"]["evidence_identity"] or predecessor.get("status")!="pass":raise MultitaskAssetAuditError("predecessor differs")
 records=[];families=set();domains=set();episodes=0;transitions=0
 for candidate in policy["candidates"]:
  path=(root/candidate["path"]).resolve();path.relative_to(root.resolve());row=json.loads(path.read_text())
  if row.get("status") not in ("pass","deterministic_structured_collection_complete"):raise MultitaskAssetAuditError(f"candidate status differs: {candidate['id']}")
  expected=candidate.get("evidence_identity")
  if expected is not None and (row.get("evidence_identity")!=expected or not _receipt(row,"evidence_identity")):raise MultitaskAssetAuditError(f"candidate identity differs: {candidate['id']}")
  if candidate["id"] in ("aloha-transfer-cube","aloha-insertion") and (row.get("episode_count")!=candidate["episodes"] or row.get("transition_count")!=candidate["transitions"] or row.get("state_dimension")!=14 or row.get("action_dimension")!=14 or row.get("visual_processing_performed") is not False):raise MultitaskAssetAuditError("ALOHA semantic facts differ")
  if candidate["id"]=="xarm-pick-place" and (row.get("semantic_training_eligible") is not True or row.get("state_availability_mask")!=[True]*6+[False]*2 or row.get("transition_count")!=candidate["transitions"]):raise MultitaskAssetAuditError("xArm semantic facts differ")
  if candidate["id"]=="droid-multitask" and (row.get("semantic_training_eligible") is not True or row.get("task_count")!=47 or row.get("transition_count")!=candidate["transitions"]):raise MultitaskAssetAuditError("DROID semantic facts differ")
  if candidate["id"]=="panda-contact-push" and (row.get("array_certificates",{}).get("state",{}).get("shape")!=[320,65,13] or row.get("array_certificates",{}).get("action",{}).get("shape")!=[320,64,3] or row.get("visual_observations") is not False):raise MultitaskAssetAuditError("Panda structured facts differ")
  if candidate["id"]=="gazebo-reach-push" and (candidate["classification"]!="benchmark_only" or row.get("seal_gate_closed") is not True or row.get("direct_state_mutation_paths")!=0):raise MultitaskAssetAuditError("Gazebo benchmark boundary differs")
  families.add(candidate["task_family"]);domains.add(candidate["domain"])
  if candidate["classification"]!="benchmark_only":episodes+=candidate["episodes"];transitions+=candidate["transitions"]
  records.append({"id":candidate["id"],"task_family":candidate["task_family"],"domain":candidate["domain"],"classification":candidate["classification"],"artifact_sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"episodes":candidate["episodes"],"transitions":candidate["transitions"]})
 if len(families)<policy["minimum_distinct_task_families"] or len(domains)<policy["minimum_distinct_domains"] or episodes<policy["minimum_training_candidate_episodes"] or transitions<policy["minimum_training_candidate_transitions"]:raise MultitaskAssetAuditError("aggregate candidate coverage differs")
 result={"schema":"worldmodel.round671.multitask-asset-audit.v1","round":671,"gate":1,"status":"pass","predecessor_evidence_identity":predecessor["evidence_identity"],"candidates":records,"candidate_count":len(records),"distinct_task_family_count":len(families),"distinct_domain_count":len(domains),"training_candidate_episode_count":episodes,"training_candidate_transition_count":transitions,"unresolved_boundaries":policy["unresolved_boundaries"],"split_materialized":False,"targets_opened":False,"model_inference_performed":False,"training_executed":False,"visual_processing_performed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["multitask_asset_audit_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
def execute(root:Path,policy_path:Path,output_path:Path):result=audit(root,json.loads(policy_path.read_text()));output_path.write_bytes(canonical(result));return result
__all__=["MultitaskAssetAuditError","audit","execute"]
