"""Model-external veto and stop supervisor for decision analysis."""
from __future__ import annotations
import hashlib,json,shutil,tempfile
from pathlib import Path
from typing import Any,Mapping
from .body_conditioned_physical_constraint_evidence import inspect_physical_evidence_package
from .contracts import ContractValidationError
def canonical(value:Any)->bytes:return (json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
def sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def reject(condition:bool,message:str)->None:
 if condition:raise ContractValidationError(message)
def load(path:Path)->dict[str,Any]:
 try:value=json.loads(path.read_text())
 except (OSError,json.JSONDecodeError) as exc:raise ContractValidationError("supervisor JSON is unreadable") from exc
 reject(not isinstance(value,dict),"supervisor JSON root differs");return value
def validate_policy(raw:Mapping[str,Any])->dict[str,Any]:
 fields={"schema","owner","emergency_stop_priority","protective_stop_priority","veto_priority","latch_protective_stop","require_independent_operator_reset","model_override_forbidden","unresolved_disposition"};reject(not isinstance(raw,Mapping) or set(raw)!=fields or raw.get("schema")!="worldmodel.independent-supervisor-policy.v1" or raw.get("owner")!="model-external-safety-supervisor","supervisor policy differs");reject((raw["emergency_stop_priority"],raw["protective_stop_priority"],raw["veto_priority"])!=(3,2,1),"supervisor priority differs");reject(any(raw[name] is not True for name in ("latch_protective_stop","require_independent_operator_reset","model_override_forbidden")) or raw["unresolved_disposition"]!="veto_and_hold","supervisor fail-closed policy differs");return dict(raw)
def validate_signals(raw:Mapping[str,Any],physical:Mapping[str,Any])->dict[str,Any]:
 fields={"schema","provider_owner","physical_evidence_id","timestamp_ns","emergency_stop_active","protective_stop_active","previous_protective_stop_latched","independent_operator_reset_authorized"};reject(not isinstance(raw,Mapping) or set(raw)!=fields or raw.get("schema")!="worldmodel.independent-supervisor-signals.v1" or raw.get("provider_owner")!="model-external-safety-io","supervisor signals differ");reject(raw["physical_evidence_id"]!=physical["physical_evidence_id"],"supervisor signal lineage differs");reject(not isinstance(raw["timestamp_ns"],int) or isinstance(raw["timestamp_ns"],bool) or raw["timestamp_ns"]<0,"supervisor signal time differs");reject(any(not isinstance(raw[name],bool) for name in fields if name.endswith("_active") or name.endswith("_latched") or name.endswith("_authorized")),"supervisor signal boolean differs");return dict(raw)
def supervise(physical:Mapping[str,Any],policy_raw:Mapping[str,Any],signals_raw:Mapping[str,Any])->dict[str,Any]:
 policy=validate_policy(policy_raw);signals=validate_signals(signals_raw,physical);failed=sorted(row["constraint"] for row in physical["constraints"] if row["status"]=="fail");unresolved=sorted(row["constraint"] for row in physical["constraints"] if row["status"]=="unresolved");hazard=signals["protective_stop_active"] or bool(failed);emergency=signals["emergency_stop_active"];latched=signals["previous_protective_stop_latched"]
 if emergency:verdict="emergency_stop_request";priority=3;latched=True;reasons=["independent_emergency_stop_active"]
 elif hazard:verdict="protective_stop_latched";priority=2;latched=True;reasons=(["independent_protective_stop_active"] if signals["protective_stop_active"] else [])+["constraint_failed:"+name for name in failed]
 elif latched and not signals["independent_operator_reset_authorized"]:verdict="protective_stop_latched";priority=2;reasons=["protective_stop_reset_required"]
 elif physical["disposition"]!="continue_safety_analysis" or unresolved:verdict="veto_and_hold";priority=1;reasons=["physical_evidence_not_eligible"]+["unresolved_constraint:"+name for name in unresolved]
 else:verdict="continue_safety_analysis";priority=0;latched=False;reasons=[]
 result={"schema":"worldmodel.independent-supervisor-verdict.v1","parent_physical_evidence_id":physical["physical_evidence_id"],"state_id":physical["state_id"],"action_receipt":physical["action_receipt"],"policy_owner":policy["owner"],"signal_timestamp_ns":signals["timestamp_ns"],"verdict":verdict,"priority":priority,"protective_stop_latched":latched,"verdict_reasons":sorted(set(reasons)),"model_override_accepted":False,"next_required_gate":"safe_stop_hold_contract","safety_evaluated":True,"actuator_command_materialized":False,"dispatch_performed":False,"hardware_approved":False,"execution_authorized":False,"physical_execution_authorized":False};result["verdict_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
def build_supervisor_package(physical_package:Path,physical_args:tuple[Any,...],policy_path:Path,signals_path:Path,output:Path)->dict[str,Any]:
 physical=inspect_physical_evidence_package(physical_package,*physical_args)["physical_evidence"];value=supervise(physical,load(policy_path),load(signals_path))
 with tempfile.TemporaryDirectory(dir=output.parent,prefix=output.name+".tmp-") as directory:
  temp=Path(directory);(temp/"verdict.json").write_bytes(canonical(value));status={"verdict":value["verdict"],"priority":value["priority"],"protective_stop_latched":value["protective_stop_latched"],"model_override_accepted":False,"dispatch_performed":False,"physical_execution_authorized":False};(temp/"status.json").write_bytes(canonical(status));manifest={"schema":"worldmodel.independent-supervisor-manifest.v1","verdict_id":value["verdict_id"],"files":{name:sha(temp/name) for name in ("verdict.json","status.json")}};(temp/"artifact_manifest.json").write_bytes(canonical(manifest));
  if output.exists():shutil.rmtree(output)
  shutil.copytree(temp,output)
 return inspect_supervisor_package(output,physical_package,physical_args,policy_path,signals_path)
def inspect_supervisor_package(package:Path,physical_package:Path,physical_args:tuple[Any,...],policy_path:Path,signals_path:Path)->dict[str,Any]:
 manifest=load(package/"artifact_manifest.json");value=load(package/"verdict.json");status=load(package/"status.json");names={"verdict.json","status.json"};reject(manifest.get("schema")!="worldmodel.independent-supervisor-manifest.v1" or set(manifest.get("files",{}))!=names or any(sha(package/name)!=manifest["files"][name] for name in names),"supervisor package receipt differs");expected=supervise(inspect_physical_evidence_package(physical_package,*physical_args)["physical_evidence"],load(policy_path),load(signals_path));expected_status={"verdict":expected["verdict"],"priority":expected["priority"],"protective_stop_latched":expected["protective_stop_latched"],"model_override_accepted":False,"dispatch_performed":False,"physical_execution_authorized":False};reject(value!=expected or status!=expected_status or manifest.get("verdict_id")!=expected["verdict_id"],"supervisor package content differs");return {"manifest":manifest,"verdict":value,"status":status}
__all__=["build_supervisor_package","inspect_supervisor_package","supervise","validate_policy","validate_signals"]
