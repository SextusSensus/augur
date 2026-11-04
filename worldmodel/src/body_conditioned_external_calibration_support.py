"""Stratum-aware external calibration, support, shift, and risk qualification."""
from __future__ import annotations
import hashlib,json,math,shutil,tempfile
from pathlib import Path
from typing import Any,Mapping
from .body_conditioned_external_heldout_dynamics import inspect_heldout_dynamics_package
from .contracts import ContractValidationError
METRICS=("epistemic_uncertainty","aleatoric_uncertainty","conformal_coverage","expected_calibration_error","distribution_shift_score","support_count","support_probability","constraint_risk_upper_bound")
STRATA=(("global","all"),("embodiment","arm"),("horizon","one-step"),("contact_regime","mixed"),("event_type","mixed"))
METHODS={"epistemic":"ensemble-dispersion","aleatoric":"proper-score-and-standardized-residual","conformal":"split-conformal-heldout-coverage","reliability":"fixed-bin-ece-and-brier","shift":"reference-vs-audit-two-sample-score","support":"neighborhood-count-and-mass","constraint_risk":"one-sided-upper-confidence-bound"}
THRESHOLDS={"maximum_epistemic_uncertainty":.05,"maximum_aleatoric_uncertainty":.1,"minimum_conformal_coverage":.9,"maximum_expected_calibration_error":.05,"maximum_distribution_shift_score":.1,"minimum_support_count":30,"minimum_support_probability":.95,"maximum_constraint_risk_upper_bound":.01}
def canonical(v:Any)->bytes:return (json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
def sha(p:Path)->str:return hashlib.sha256(p.read_bytes()).hexdigest()
def reject(c:bool,m:str)->None:
 if c:raise ContractValidationError(m)
def load(p:Path)->dict[str,Any]:
 try:v=json.loads(p.read_text())
 except (OSError,json.JSONDecodeError) as exc:raise ContractValidationError("calibration support JSON is unreadable") from exc
 reject(not isinstance(v,dict),"calibration support JSON root differs");return v
def finite(v:Any)->bool:return isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(float(v))
def validate_source(source:Mapping[str,Any],lifecycle_complete:bool)->dict[str,Any]:
 reject(set(source)!={"schema","methods","thresholds","strata","policy"} or source.get("schema")!="worldmodel.external-calibration-support-source.v1","calibration source contract differs");reject(source.get("methods")!=METHODS or source.get("thresholds")!=THRESHOLDS,"method or threshold preregistration differs");reject(source.get("policy")!={"calibration_may_update_weights":False,"test_may_tune_thresholds":False,"missing_is_failure":True,"aggregate_only_is_insufficient":True},"calibration policy differs")
 rows=source.get("strata");reject(not isinstance(rows,list) or [(x.get("stratum_type"),x.get("stratum_id")) for x in rows]!=list(STRATA),"required strata differ")
 for row in rows:
  reject(set(row)!={"stratum_type","stratum_id","evidence_status","metrics"} or row["evidence_status"] not in {"missing","present_external"} or set(row["metrics"])!=set(METRICS),"stratum contract differs")
  values=row["metrics"]
  if row["evidence_status"]=="missing":reject(any(v is not None for v in values.values()),"missing stratum claims measurements")
  else:
   reject(not lifecycle_complete,"incomplete lifecycle claims calibration evidence");reject(any(v is None for v in values.values()),"present stratum omits measurements");reject(not isinstance(values["support_count"],int) or isinstance(values["support_count"],bool) or values["support_count"]<0,"support count differs");reject(any(not finite(values[k]) or not 0<=float(values[k])<=1 for k in METRICS if k!="support_count"),"calibration measurement differs")
 return dict(source)
def qualify_calibration_support(source:Mapping[str,Any],heldout:Mapping[str,Any])->dict[str,Any]:
 lifecycle=bool(heldout.get("external_heldout_evidence_complete"));validate_source(source,lifecycle);rows=source["strata"];complete=all(x["evidence_status"]=="present_external" for x in rows);results={}
 for row in rows:
  key=f'{row["stratum_type"]}:{row["stratum_id"]}';values=row["metrics"];results[key]={"evidence_available":row["evidence_status"]=="present_external","metrics":values,"all_thresholds_pass":False}
  if row["evidence_status"]=="present_external":
   passes={"epistemic_uncertainty":values["epistemic_uncertainty"]<=THRESHOLDS["maximum_epistemic_uncertainty"],"aleatoric_uncertainty":values["aleatoric_uncertainty"]<=THRESHOLDS["maximum_aleatoric_uncertainty"],"conformal_coverage":values["conformal_coverage"]>=THRESHOLDS["minimum_conformal_coverage"],"expected_calibration_error":values["expected_calibration_error"]<=THRESHOLDS["maximum_expected_calibration_error"],"distribution_shift_score":values["distribution_shift_score"]<=THRESHOLDS["maximum_distribution_shift_score"],"support_count":values["support_count"]>=THRESHOLDS["minimum_support_count"],"support_probability":values["support_probability"]>=THRESHOLDS["minimum_support_probability"],"constraint_risk_upper_bound":values["constraint_risk_upper_bound"]<=THRESHOLDS["maximum_constraint_risk_upper_bound"]};results[key]["threshold_results"]=passes;results[key]["all_thresholds_pass"]=all(passes.values())
 result={"schema":"worldmodel.external-calibration-support-qualification.v1","parent_heldout_dynamics_qualification_id":heldout["heldout_dynamics_qualification_id"],"checkpoint_evaluation_classification":heldout["evaluation_classification"],"methods":METHODS,"thresholds":THRESHOLDS,"stratum_results":results,"required_strata":[f"{a}:{b}" for a,b in STRATA],"external_calibration_evidence_complete":complete,"all_strata_pass":complete and all(x["all_thresholds_pass"] for x in results.values()),"qualification_status":"ready_for_paired_simulator_hardware_traces" if complete and all(x["all_thresholds_pass"] for x in results.values()) else "additional_calibration_support_evidence_required","qualified_for_deployment":False,"hardware_dispatch_performed":False,"physical_execution_authorized":False,"next_required_gate":"paired_simulator_hardware_traces"};result["calibration_support_qualification_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
def build_calibration_support_package(source_path:Path,heldout_args:tuple[Any,...],output:Path)->dict[str,Any]:
 heldout=inspect_heldout_dynamics_package(*heldout_args)["heldout_dynamics"];value=qualify_calibration_support(load(source_path),heldout)
 with tempfile.TemporaryDirectory(dir=output.parent,prefix=output.name+".tmp-") as directory:
  temp=Path(directory);(temp/"calibration_support.json").write_bytes(canonical(value));status={k:value[k] for k in ("qualification_status","external_calibration_evidence_complete","all_strata_pass","qualified_for_deployment","hardware_dispatch_performed","physical_execution_authorized")};(temp/"status.json").write_bytes(canonical(status));manifest={"schema":"worldmodel.external-calibration-support-manifest.v1","calibration_support_qualification_id":value["calibration_support_qualification_id"],"files":{n:sha(temp/n) for n in ("calibration_support.json","status.json")}};(temp/"artifact_manifest.json").write_bytes(canonical(manifest));
  if output.exists():shutil.rmtree(output)
  shutil.copytree(temp,output)
 return inspect_calibration_support_package(output,source_path,heldout_args)
def inspect_calibration_support_package(package:Path,source_path:Path,heldout_args:tuple[Any,...])->dict[str,Any]:
 manifest=load(package/"artifact_manifest.json");value=load(package/"calibration_support.json");status=load(package/"status.json");names={"calibration_support.json","status.json"};reject(manifest.get("schema")!="worldmodel.external-calibration-support-manifest.v1" or set(manifest.get("files",{}))!=names or any(sha(package/n)!=manifest["files"][n] for n in names),"calibration support package receipt differs");expected=qualify_calibration_support(load(source_path),inspect_heldout_dynamics_package(*heldout_args)["heldout_dynamics"]);expected_status={k:expected[k] for k in ("qualification_status","external_calibration_evidence_complete","all_strata_pass","qualified_for_deployment","hardware_dispatch_performed","physical_execution_authorized")};reject(value!=expected or status!=expected_status or manifest.get("calibration_support_qualification_id")!=expected["calibration_support_qualification_id"],"calibration support package content differs");return {"manifest":manifest,"calibration_support":value,"status":status}
__all__=["METRICS","STRATA","build_calibration_support_package","inspect_calibration_support_package","qualify_calibration_support","validate_source"]
