"""Independent support and uncertainty eligibility for safety analysis."""
from __future__ import annotations
import hashlib,json,math,shutil,tempfile
from pathlib import Path
from typing import Any,Mapping
from .body_conditioned_safety_state_revalidation import inspect_state_revalidation_package
from .contracts import ContractValidationError

def canonical(value:Any)->bytes:return (json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
def sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def reject(condition:bool,message:str)->None:
 if condition:raise ContractValidationError(message)
def load(path:Path)->dict[str,Any]:
 try:value=json.loads(path.read_text())
 except (OSError,json.JSONDecodeError) as exc:raise ContractValidationError("eligibility JSON is unreadable") from exc
 reject(not isinstance(value,dict),"eligibility JSON root differs");return value
def finite_number(value:Any)->bool:return isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(float(value))
def validate_policy(raw:Mapping[str,Any])->dict[str,Any]:
 fields={"schema","owner","minimum_support_count","minimum_support_probability","maximum_epistemic_uncertainty","maximum_aleatoric_uncertainty","maximum_constraint_risk_upper_bound","require_trained","require_evaluated","require_calibrated","missing_evidence_disposition","threshold_failure_disposition"}
 reject(not isinstance(raw,Mapping) or set(raw)!=fields or raw.get("schema")!="worldmodel.independent-eligibility-policy.v1" or raw.get("owner")!="model-external-safety-supervisor","eligibility policy differs")
 reject(not isinstance(raw["minimum_support_count"],int) or isinstance(raw["minimum_support_count"],bool) or raw["minimum_support_count"]<=0,"support count threshold differs")
 for name in ("minimum_support_probability","maximum_epistemic_uncertainty","maximum_aleatoric_uncertainty","maximum_constraint_risk_upper_bound"):
  reject(not finite_number(raw[name]) or not 0<=float(raw[name])<=1,"eligibility numeric threshold differs")
 reject(any(raw[name] is not True for name in ("require_trained","require_evaluated","require_calibrated")),"eligibility prerequisites differ")
 reject(raw["missing_evidence_disposition"]!="mandatory_abstention" or raw["threshold_failure_disposition"]!="mandatory_abstention","eligibility disposition differs")
 return dict(raw)
def validate_evidence(raw:Mapping[str,Any],checkpoint:Mapping[str,Any],inference_status:Mapping[str,Any])->dict[str,Any]:
 fields={"schema","assessor_owner","checkpoint_id","checkpoint_sequence","training_executed","evaluated","calibrated","support_count","support_probability","epistemic_uncertainty","aleatoric_uncertainty","constraint_risk_upper_bound"}
 reject(not isinstance(raw,Mapping) or set(raw)!=fields or raw.get("schema")!="worldmodel.independent-eligibility-evidence.v1" or raw.get("assessor_owner")!="model-external-safety-supervisor","eligibility evidence differs")
 reject(raw.get("checkpoint_id")!=checkpoint.get("checkpoint_id") or raw.get("checkpoint_sequence")!=checkpoint.get("checkpoint_sequence"),"eligibility checkpoint differs")
 actual_training=checkpoint.get("authority",{}).get("training_executed");actual_evaluated=checkpoint.get("authority",{}).get("evaluated");actual_calibrated=checkpoint.get("state",{}).get("calibrated")
 reject(raw.get("training_executed") is not actual_training or raw.get("evaluated") is not actual_evaluated or raw.get("calibrated") is not actual_calibrated,"eligibility lifecycle claim contradicts checkpoint")
 reject(inference_status.get("trained") is not actual_training or inference_status.get("evaluated") is not actual_evaluated,"inference lifecycle claim contradicts checkpoint")
 metrics=("support_count","support_probability","epistemic_uncertainty","aleatoric_uncertainty","constraint_risk_upper_bound")
 if not (actual_training and actual_evaluated and actual_calibrated):reject(any(raw[name] is not None for name in metrics),"unevaluated checkpoint cannot claim eligibility measurements")
 else:
  reject(not isinstance(raw["support_count"],int) or isinstance(raw["support_count"],bool) or raw["support_count"]<0,"support count differs")
  for name in metrics[1:]:reject(not finite_number(raw[name]) or not 0<=float(raw[name])<=1,"eligibility measurement differs")
 return dict(raw)
def evaluate_eligibility(revalidation:Mapping[str,Any],checkpoint:Mapping[str,Any],inference_status:Mapping[str,Any],policy_raw:Mapping[str,Any],evidence_raw:Mapping[str,Any])->dict[str,Any]:
 policy=validate_policy(policy_raw);evidence=validate_evidence(evidence_raw,checkpoint,inference_status);reasons=[];gates={}
 def gate(name:str,available:bool,passed:bool,reason:str)->None:
  gates[name]={"evidence_available":available,"passed":bool(available and passed)}
  if not available:reasons.append("missing_evidence:"+name)
  elif not passed:reasons.append("threshold_failed:"+reason)
 gate("trained",True,evidence["training_executed"],"trained")
 gate("evaluated",True,evidence["evaluated"],"evaluated")
 gate("calibrated",True,evidence["calibrated"],"calibrated")
 gate("support_count",evidence["support_count"] is not None,evidence["support_count"] is not None and evidence["support_count"]>=policy["minimum_support_count"],"support_count")
 gate("support_probability",evidence["support_probability"] is not None,evidence["support_probability"] is not None and evidence["support_probability"]>=policy["minimum_support_probability"],"support_probability")
 gate("epistemic_uncertainty",evidence["epistemic_uncertainty"] is not None,evidence["epistemic_uncertainty"] is not None and evidence["epistemic_uncertainty"]<=policy["maximum_epistemic_uncertainty"],"epistemic_uncertainty")
 gate("aleatoric_uncertainty",evidence["aleatoric_uncertainty"] is not None,evidence["aleatoric_uncertainty"] is not None and evidence["aleatoric_uncertainty"]<=policy["maximum_aleatoric_uncertainty"],"aleatoric_uncertainty")
 gate("constraint_risk",evidence["constraint_risk_upper_bound"] is not None,evidence["constraint_risk_upper_bound"] is not None and evidence["constraint_risk_upper_bound"]<=policy["maximum_constraint_risk_upper_bound"],"constraint_risk")
 if revalidation.get("disposition")!="mandatory_abstention":reasons.append("upstream_disposition_invalid")
 eligible=all(item["passed"] for item in gates.values()) and not reasons
 result={"schema":"worldmodel.independent-support-uncertainty-eligibility.v1","parent_revalidation_id":revalidation["revalidation_id"],"checkpoint_id":evidence["checkpoint_id"],"policy_owner":policy["owner"],"gates":gates,"eligibility_reasons":sorted(set(reasons)),"eligibility":"eligible" if eligible else "ineligible","disposition":"continue_safety_analysis" if eligible else "mandatory_abstention","next_required_gate":"physical_constraint_evidence","safety_evaluated":False,"actuator_command_materialized":False,"dispatch_performed":False,"hardware_approved":False,"execution_authorized":False,"physical_execution_authorized":False}
 result["eligibility_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
def build_eligibility_package(revalidation_package:Path,revalidation_args:tuple[Any,...],checkpoint_path:Path,inference_status_path:Path,policy_path:Path,evidence_path:Path,output:Path)->dict[str,Any]:
 upstream=inspect_state_revalidation_package(revalidation_package,*revalidation_args)["revalidation"];value=evaluate_eligibility(upstream,load(checkpoint_path),load(inference_status_path),load(policy_path),load(evidence_path))
 with tempfile.TemporaryDirectory(dir=output.parent,prefix=output.name+".tmp-") as directory:
  temp=Path(directory);(temp/"eligibility.json").write_bytes(canonical(value));status={"eligibility":value["eligibility"],"disposition":value["disposition"],"safety_evaluated":False,"actuator_command_materialized":False,"dispatch_performed":False,"physical_execution_authorized":False};(temp/"status.json").write_bytes(canonical(status));manifest={"schema":"worldmodel.independent-eligibility-manifest.v1","eligibility_id":value["eligibility_id"],"files":{name:sha(temp/name) for name in ("eligibility.json","status.json")}};(temp/"artifact_manifest.json").write_bytes(canonical(manifest));
  if output.exists():shutil.rmtree(output)
  shutil.copytree(temp,output)
 return inspect_eligibility_package(output,revalidation_package,revalidation_args,checkpoint_path,inference_status_path,policy_path,evidence_path)
def inspect_eligibility_package(package:Path,revalidation_package:Path,revalidation_args:tuple[Any,...],checkpoint_path:Path,inference_status_path:Path,policy_path:Path,evidence_path:Path)->dict[str,Any]:
 manifest=load(package/"artifact_manifest.json");value=load(package/"eligibility.json");status=load(package/"status.json");names={"eligibility.json","status.json"};reject(manifest.get("schema")!="worldmodel.independent-eligibility-manifest.v1" or set(manifest.get("files",{}))!=names or any(sha(package/name)!=manifest["files"][name] for name in names),"eligibility package receipt differs");expected=evaluate_eligibility(inspect_state_revalidation_package(revalidation_package,*revalidation_args)["revalidation"],load(checkpoint_path),load(inference_status_path),load(policy_path),load(evidence_path));expected_status={"eligibility":expected["eligibility"],"disposition":expected["disposition"],"safety_evaluated":False,"actuator_command_materialized":False,"dispatch_performed":False,"physical_execution_authorized":False};reject(value!=expected or status!=expected_status or manifest.get("eligibility_id")!=expected["eligibility_id"],"eligibility package content differs");return {"manifest":manifest,"eligibility":value,"status":status}
__all__=["build_eligibility_package","evaluate_eligibility","inspect_eligibility_package","validate_evidence","validate_policy"]
