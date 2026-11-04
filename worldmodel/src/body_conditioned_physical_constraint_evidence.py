"""Receipt-bound physical-constraint evidence without safety authority."""
from __future__ import annotations
import hashlib,json,math,shutil,tempfile
from pathlib import Path
from typing import Any,Mapping
from .body_conditioned_support_uncertainty_eligibility import inspect_eligibility_package
from .body_conditioned_safety_state_revalidation import inspect_state_revalidation_package
from .contracts import ContractValidationError
def canonical(value:Any)->bytes:return (json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
def sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def reject(condition:bool,message:str)->None:
 if condition:raise ContractValidationError(message)
def load(path:Path)->dict[str,Any]:
 try:value=json.loads(path.read_text())
 except (OSError,json.JSONDecodeError) as exc:raise ContractValidationError("physical evidence JSON is unreadable") from exc
 reject(not isinstance(value,dict),"physical evidence JSON root differs");return value
def finite(value:Any)->bool:return isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(float(value))
def validate_policy(raw:Mapping[str,Any])->dict[str,Any]:
 fields={"schema","owner","constraints","missing_evidence_disposition","contradictory_evidence_disposition","failed_constraint_disposition"};reject(not isinstance(raw,Mapping) or set(raw)!=fields or raw.get("schema")!="worldmodel.independent-physical-constraint-policy.v1" or raw.get("owner")!="model-external-safety-supervisor","physical policy differs");expected={"collision_clearance","workspace_margin","linear_velocity","linear_acceleration","effort_fraction","contact_force","energy"};rows=raw["constraints"];reject(not isinstance(rows,list) or len(rows)!=len(expected),"physical constraint coverage differs");seen=set()
 for row in rows:
  reject(not isinstance(row,Mapping) or set(row)!={"name","comparison","threshold","unit"} or row["name"] in seen or row["name"] not in expected or row["comparison"] not in {"minimum","maximum"} or not finite(row["threshold"]) or not isinstance(row["unit"],str) or not row["unit"],"physical constraint row differs");seen.add(row["name"])
 reject(seen!=expected or raw["missing_evidence_disposition"]!="unresolved" or raw["contradictory_evidence_disposition"]!="unresolved" or raw["failed_constraint_disposition"]!="mandatory_abstention","physical fail-closed policy differs");return dict(raw)
def validate_source(raw:Mapping[str,Any],eligibility:Mapping[str,Any],revalidation:Mapping[str,Any])->dict[str,Any]:
 fields={"schema","provider_owner","eligibility_id","state_id","action_receipt","records"};reject(not isinstance(raw,Mapping) or set(raw)!=fields or raw.get("schema")!="worldmodel.independent-physical-evidence-source.v1" or raw.get("provider_owner")!="model-external-physics-evidence-provider","physical evidence source differs");reject(raw["eligibility_id"]!=eligibility["eligibility_id"] or raw["state_id"]!=revalidation["current_state_id"] or raw["action_receipt"]!=revalidation["action_receipt"],"physical evidence lineage differs");reject(not isinstance(raw["records"],list),"physical evidence records differ")
 for row in raw["records"]:
  reject(not isinstance(row,Mapping) or set(row)!={"constraint","value","unit","timestamp_ns","provider_id","status"} or row["status"] not in {"measured","unavailable"} or not isinstance(row["provider_id"],str) or not row["provider_id"] or not isinstance(row["timestamp_ns"],int) or isinstance(row["timestamp_ns"],bool) or row["timestamp_ns"]<0,"physical evidence record differs")
  if row["status"]=="measured":reject(not finite(row["value"]),"physical measurement differs")
  else:reject(row["value"] is not None,"unavailable physical measurement claims value")
 return dict(raw)
def evaluate_physical_evidence(eligibility:Mapping[str,Any],revalidation:Mapping[str,Any],policy_raw:Mapping[str,Any],source_raw:Mapping[str,Any])->dict[str,Any]:
 policy=validate_policy(policy_raw);source=validate_source(source_raw,eligibility,revalidation);by_name={}
 for row in source["records"]:by_name.setdefault(row["constraint"],[]).append(row)
 outputs=[];reasons=[]
 for constraint in policy["constraints"]:
  rows=by_name.get(constraint["name"],[]);status="unresolved";passed=False;receipt=None;value=None
  if not rows:reasons.append("missing_evidence:"+constraint["name"])
  elif len(rows)!=1:reasons.append("contradictory_evidence:"+constraint["name"])
  else:
   row=rows[0];reject(row["constraint"]!=constraint["name"] or row["unit"]!=constraint["unit"],"physical evidence semantic differs");receipt=hashlib.sha256(canonical(row)).hexdigest();value=row["value"]
   if row["status"]=="unavailable":reasons.append("missing_evidence:"+constraint["name"])
   else:
    passed=value>=constraint["threshold"] if constraint["comparison"]=="minimum" else value<=constraint["threshold"];status="pass" if passed else "fail"
    if not passed:reasons.append("constraint_failed:"+constraint["name"])
  outputs.append({"constraint":constraint["name"],"comparison":constraint["comparison"],"threshold":constraint["threshold"],"unit":constraint["unit"],"measured_value":value,"evidence_receipt":receipt,"status":status,"passed":passed})
 unknown=set(by_name)-{row["name"] for row in policy["constraints"]};reject(bool(unknown),"unknown physical constraint evidence")
 if eligibility.get("eligibility")!="eligible":reasons.append("upstream_eligibility_ineligible")
 resolved=all(row["status"] in {"pass","fail"} for row in outputs);all_pass=resolved and all(row["passed"] for row in outputs);result={"schema":"worldmodel.independent-physical-constraint-evidence.v1","parent_eligibility_id":eligibility["eligibility_id"],"parent_revalidation_id":revalidation["revalidation_id"],"state_id":revalidation["current_state_id"],"action_receipt":revalidation["action_receipt"],"constraints":outputs,"evidence_complete":resolved,"all_constraints_pass":all_pass,"evidence_reasons":sorted(set(reasons)),"disposition":"continue_safety_analysis" if all_pass and eligibility.get("eligibility")=="eligible" else "mandatory_abstention","next_required_gate":"independent_supervisor_verdict","safety_evaluated":False,"actuator_command_materialized":False,"dispatch_performed":False,"hardware_approved":False,"execution_authorized":False,"physical_execution_authorized":False};result["physical_evidence_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
def build_physical_evidence_package(eligibility_package:Path,eligibility_args:tuple[Any,...],revalidation_package:Path,revalidation_args:tuple[Any,...],policy_path:Path,source_path:Path,output:Path)->dict[str,Any]:
 eligibility=inspect_eligibility_package(eligibility_package,*eligibility_args)["eligibility"];revalidation=inspect_state_revalidation_package(revalidation_package,*revalidation_args)["revalidation"];value=evaluate_physical_evidence(eligibility,revalidation,load(policy_path),load(source_path))
 with tempfile.TemporaryDirectory(dir=output.parent,prefix=output.name+".tmp-") as directory:
  temp=Path(directory);(temp/"physical_evidence.json").write_bytes(canonical(value));status={"evidence_complete":value["evidence_complete"],"all_constraints_pass":value["all_constraints_pass"],"disposition":value["disposition"],"safety_evaluated":False,"dispatch_performed":False,"physical_execution_authorized":False};(temp/"status.json").write_bytes(canonical(status));manifest={"schema":"worldmodel.independent-physical-evidence-manifest.v1","physical_evidence_id":value["physical_evidence_id"],"files":{name:sha(temp/name) for name in ("physical_evidence.json","status.json")}};(temp/"artifact_manifest.json").write_bytes(canonical(manifest));
  if output.exists():shutil.rmtree(output)
  shutil.copytree(temp,output)
 return inspect_physical_evidence_package(output,eligibility_package,eligibility_args,revalidation_package,revalidation_args,policy_path,source_path)
def inspect_physical_evidence_package(package:Path,eligibility_package:Path,eligibility_args:tuple[Any,...],revalidation_package:Path,revalidation_args:tuple[Any,...],policy_path:Path,source_path:Path)->dict[str,Any]:
 manifest=load(package/"artifact_manifest.json");value=load(package/"physical_evidence.json");status=load(package/"status.json");names={"physical_evidence.json","status.json"};reject(manifest.get("schema")!="worldmodel.independent-physical-evidence-manifest.v1" or set(manifest.get("files",{}))!=names or any(sha(package/name)!=manifest["files"][name] for name in names),"physical evidence package receipt differs");expected=evaluate_physical_evidence(inspect_eligibility_package(eligibility_package,*eligibility_args)["eligibility"],inspect_state_revalidation_package(revalidation_package,*revalidation_args)["revalidation"],load(policy_path),load(source_path));expected_status={"evidence_complete":expected["evidence_complete"],"all_constraints_pass":expected["all_constraints_pass"],"disposition":expected["disposition"],"safety_evaluated":False,"dispatch_performed":False,"physical_execution_authorized":False};reject(value!=expected or status!=expected_status or manifest.get("physical_evidence_id")!=expected["physical_evidence_id"],"physical evidence package content differs");return {"manifest":manifest,"physical_evidence":value,"status":status}
__all__=["build_physical_evidence_package","evaluate_physical_evidence","inspect_physical_evidence_package","validate_policy","validate_source"]
