"""Typed safe-stop and hold analysis results with no command authority."""
from __future__ import annotations
import hashlib,json,shutil,tempfile
from pathlib import Path
from typing import Any,Mapping
from .body_conditioned_independent_supervisor import inspect_supervisor_package
from .contracts import ContractValidationError
def canonical(value:Any)->bytes:return (json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
def sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def reject(condition:bool,message:str)->None:
 if condition:raise ContractValidationError(message)
def load(path:Path)->dict[str,Any]:
 try:value=json.loads(path.read_text())
 except (OSError,json.JSONDecodeError) as exc:raise ContractValidationError("safe response JSON is unreadable") from exc
 reject(not isinstance(value,dict),"safe response JSON root differs");return value
def validate_policy(raw:Mapping[str,Any])->dict[str,Any]:
 fields={"schema","owner","veto_response","protective_stop_response","emergency_stop_response","continue_response","require_explicit_hazards","require_independent_revalidation_before_resume","actuator_payload_forbidden","command_passthrough_forbidden"};reject(not isinstance(raw,Mapping) or set(raw)!=fields or raw.get("schema")!="worldmodel.safe-response-policy.v1" or raw.get("owner")!="model-external-safety-supervisor","safe response policy differs");reject((raw["veto_response"],raw["protective_stop_response"],raw["emergency_stop_response"],raw["continue_response"])!=("hold_analysis","protective_stop_analysis","emergency_stop_analysis","continue_analysis"),"safe response mapping differs");reject(any(raw[name] is not True for name in ("require_explicit_hazards","require_independent_revalidation_before_resume","actuator_payload_forbidden","command_passthrough_forbidden")),"safe response boundary differs");return dict(raw)
def materialize_safe_response(verdict:Mapping[str,Any],policy_raw:Mapping[str,Any])->dict[str,Any]:
 policy=validate_policy(policy_raw);mapping={"veto_and_hold":policy["veto_response"],"protective_stop_latched":policy["protective_stop_response"],"emergency_stop_request":policy["emergency_stop_response"],"continue_safety_analysis":policy["continue_response"]};reject(verdict.get("verdict") not in mapping,"unknown supervisor verdict");response=mapping[verdict["verdict"]];hazards=sorted(set(verdict.get("verdict_reasons",[])));refusal=response!="continue_analysis";reject(refusal and not hazards,"refusal lacks explicit hazards")
 resume=[] if not refusal else ["fresh_state_revalidation","support_uncertainty_eligibility","physical_constraint_evidence","independent_supervisor_reassessment"]
 if verdict.get("protective_stop_latched"):resume.append("independent_operator_reset")
 effect={"hold_analysis":"maintain_no_new_motion","protective_stop_analysis":"request_external_protective_stop","emergency_stop_analysis":"request_external_emergency_stop","continue_analysis":"continue_analysis_only"}[response]
 result={"schema":"worldmodel.safe-stop-hold-analysis.v1","parent_verdict_id":verdict["verdict_id"],"state_id":verdict["state_id"],"action_receipt":verdict["action_receipt"],"response_type":response,"requested_external_effect":effect,"hazards":hazards,"resume_conditions":sorted(set(resume)),"operator_action_required":bool(verdict.get("protective_stop_latched")),"protective_stop_latched":bool(verdict.get("protective_stop_latched")),"analysis_only":True,"contains_actuator_payload":False,"contains_passthrough_command":False,"actuator_command_materialized":False,"dispatch_performed":False,"hardware_approved":False,"execution_authorized":False,"physical_execution_authorized":False,"next_required_gate":"embodiment_fault_matrix"};result["safe_response_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
def build_safe_response_package(supervisor_package:Path,supervisor_args:tuple[Any,...],policy_path:Path,output:Path)->dict[str,Any]:
 verdict=inspect_supervisor_package(supervisor_package,*supervisor_args)["verdict"];value=materialize_safe_response(verdict,load(policy_path))
 with tempfile.TemporaryDirectory(dir=output.parent,prefix=output.name+".tmp-") as directory:
  temp=Path(directory);(temp/"safe_response.json").write_bytes(canonical(value));status={"response_type":value["response_type"],"analysis_only":True,"contains_actuator_payload":False,"contains_passthrough_command":False,"dispatch_performed":False,"physical_execution_authorized":False};(temp/"status.json").write_bytes(canonical(status));manifest={"schema":"worldmodel.safe-response-manifest.v1","safe_response_id":value["safe_response_id"],"files":{name:sha(temp/name) for name in ("safe_response.json","status.json")}};(temp/"artifact_manifest.json").write_bytes(canonical(manifest));
  if output.exists():shutil.rmtree(output)
  shutil.copytree(temp,output)
 return inspect_safe_response_package(output,supervisor_package,supervisor_args,policy_path)
def inspect_safe_response_package(package:Path,supervisor_package:Path,supervisor_args:tuple[Any,...],policy_path:Path)->dict[str,Any]:
 manifest=load(package/"artifact_manifest.json");value=load(package/"safe_response.json");status=load(package/"status.json");names={"safe_response.json","status.json"};reject(manifest.get("schema")!="worldmodel.safe-response-manifest.v1" or set(manifest.get("files",{}))!=names or any(sha(package/name)!=manifest["files"][name] for name in names),"safe response package receipt differs");expected=materialize_safe_response(inspect_supervisor_package(supervisor_package,*supervisor_args)["verdict"],load(policy_path));expected_status={"response_type":expected["response_type"],"analysis_only":True,"contains_actuator_payload":False,"contains_passthrough_command":False,"dispatch_performed":False,"physical_execution_authorized":False};reject(value!=expected or status!=expected_status or manifest.get("safe_response_id")!=expected["safe_response_id"],"safe response package content differs");return {"manifest":manifest,"safe_response":value,"status":status}
__all__=["build_safe_response_package","inspect_safe_response_package","materialize_safe_response","validate_policy"]
