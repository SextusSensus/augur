"""Atomic fresh-head revalidation for independently resolved abstract actions."""
from __future__ import annotations
import hashlib,json,math,shutil,tempfile
from pathlib import Path
from typing import Any,Mapping
from .body_conditioned_environment_memory import validate_environment_memory
from .body_conditioned_trusted_action_registry import inspect_action_resolution_package
from .contracts import ContractValidationError
def canonical(value:Any)->bytes:return (json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
def sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def reject(condition:bool,message:str)->None:
 if condition:raise ContractValidationError(message)
def load(path:Path)->dict[str,Any]:
 try:value=json.loads(path.read_text())
 except (OSError,json.JSONDecodeError) as exc:raise ContractValidationError("state revalidation JSON is unreadable") from exc
 reject(not isinstance(value,dict),"state revalidation JSON root differs");return value
def validate_policy(raw:Mapping[str,Any])->dict[str,Any]:
 fields={"schema","evaluation_timestamp_ns","maximum_state_age_ns","require_exact_memory_head","require_same_robot","require_same_embodiment","require_same_environment","require_same_session","require_same_epoch","require_same_capability_manifest","changed_state_disposition"};reject(not isinstance(raw,Mapping) or set(raw)!=fields or raw.get("schema")!="worldmodel.independent-state-revalidation-policy.v1","state revalidation policy differs");reject(not isinstance(raw["evaluation_timestamp_ns"],int) or isinstance(raw["evaluation_timestamp_ns"],bool) or not isinstance(raw["maximum_state_age_ns"],int) or isinstance(raw["maximum_state_age_ns"],bool) or raw["maximum_state_age_ns"]<=0,"state revalidation time policy differs");reject(any(raw[name] is not True for name in fields if name.startswith("require_")) or raw["changed_state_disposition"]!="mandatory_abstention","state revalidation fail-closed policy differs");return dict(raw)
def revalidate_resolved_action(resolution_package:Mapping[str,Any],proposal_memory_raw:Mapping[str,Any],current_memory_raw:Mapping[str,Any],policy_raw:Mapping[str,Any])->dict[str,Any]:
 resolution=resolution_package["resolution"];proposal=validate_environment_memory(proposal_memory_raw);current=validate_environment_memory(current_memory_raw);policy=validate_policy(policy_raw);reject(resolution.get("parent_state_receipt")!=proposal["state_id"],"proposal memory receipt differs");age=policy["evaluation_timestamp_ns"]-current["head_timestamp_ns"];reasons=[]
 if age<0:reasons.append("current_state_from_future")
 if age>policy["maximum_state_age_ns"]:reasons.append("current_state_stale")
 identity_fields=("robot_id","embodiment_id","environment_id","session_id","epoch","capability_manifest_sha256")
 for field in identity_fields:
  if proposal["identity"][field]!=current["identity"][field]:reasons.append("identity_changed:"+field)
 exact=proposal["state_id"]==current["state_id"]
 if not exact:reasons.append("memory_head_changed")
 if current["head_sequence"]<proposal["head_sequence"] or current["head_timestamp_ns"]<proposal["head_timestamp_ns"]:reasons.append("memory_head_rollback")
 if resolution.get("inherited_disposition")!="mandatory_abstention":reasons.append("upstream_disposition_invalid")
 reasons.append("model_not_trained")
 scientific={"schema":"worldmodel.independent-state-revalidation.v1","resolution_id":resolution["resolution_id"],"action_receipt":resolution["action_receipt"],"proposal_state_id":proposal["state_id"],"current_state_id":current["state_id"],"proposal_head_sequence":proposal["head_sequence"],"current_head_sequence":current["head_sequence"],"proposal_timestamp_ns":proposal["head_timestamp_ns"],"current_timestamp_ns":current["head_timestamp_ns"],"evaluation_timestamp_ns":policy["evaluation_timestamp_ns"],"current_state_age_ns":age,"identity":current["identity"],"exact_memory_head_match":exact,"fresh":0<=age<=policy["maximum_state_age_ns"],"disposition":"mandatory_abstention","revalidation_reasons":sorted(set(reasons)),"next_required_gate":"support_uncertainty_eligibility","abstract_action_materialized":True,"actuator_command_materialized":False,"safety_evaluated":False,"decision_eligible":False,"dispatch_performed":False,"hardware_approved":False,"execution_authorized":False,"physical_execution_authorized":False};scientific["revalidation_id"]=hashlib.sha256(canonical(scientific)).hexdigest();return scientific
def build_state_revalidation_package(resolution_package:Path,resolution_args:tuple[Any,...],proposal_memory_path:Path,current_memory_path:Path,policy_path:Path,output:Path)->dict[str,Any]:
 resolution=inspect_action_resolution_package(resolution_package,*resolution_args);value=revalidate_resolved_action(resolution,load(proposal_memory_path),load(current_memory_path),load(policy_path))
 with tempfile.TemporaryDirectory(dir=output.parent,prefix=output.name+".tmp-") as directory:
  temp=Path(directory);(temp/"revalidation.json").write_bytes(canonical(value));status={"exact_memory_head_match":value["exact_memory_head_match"],"fresh":value["fresh"],"disposition":value["disposition"],"actuator_command_materialized":False,"safety_evaluated":False,"dispatch_performed":False,"physical_execution_authorized":False};(temp/"status.json").write_bytes(canonical(status));manifest={"schema":"worldmodel.independent-state-revalidation-manifest.v1","revalidation_id":value["revalidation_id"],"files":{name:sha(temp/name) for name in ("revalidation.json","status.json")}};(temp/"artifact_manifest.json").write_bytes(canonical(manifest));
  if output.exists():shutil.rmtree(output)
  shutil.copytree(temp,output)
 return inspect_state_revalidation_package(output,resolution_package,resolution_args,proposal_memory_path,current_memory_path,policy_path)
def inspect_state_revalidation_package(package:Path,resolution_package:Path,resolution_args:tuple[Any,...],proposal_memory_path:Path,current_memory_path:Path,policy_path:Path)->dict[str,Any]:
 manifest=load(package/"artifact_manifest.json");value=load(package/"revalidation.json");status=load(package/"status.json");names={"revalidation.json","status.json"};reject(manifest.get("schema")!="worldmodel.independent-state-revalidation-manifest.v1" or set(manifest.get("files",{}))!=names or any(sha(package/name)!=manifest["files"][name] for name in names),"state revalidation package receipt differs");expected=revalidate_resolved_action(inspect_action_resolution_package(resolution_package,*resolution_args),load(proposal_memory_path),load(current_memory_path),load(policy_path));reject(value!=expected or manifest.get("revalidation_id")!=expected["revalidation_id"] or status!={"exact_memory_head_match":value["exact_memory_head_match"],"fresh":value["fresh"],"disposition":value["disposition"],"actuator_command_materialized":False,"safety_evaluated":False,"dispatch_performed":False,"physical_execution_authorized":False},"state revalidation content differs");return {"manifest":manifest,"revalidation":value,"status":status}
__all__=["build_state_revalidation_package","inspect_state_revalidation_package","revalidate_resolved_action","validate_policy"]
