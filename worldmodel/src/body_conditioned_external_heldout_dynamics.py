"""Independent target-hidden dynamics evaluation qualification."""
from __future__ import annotations
import hashlib,json,math,shutil,tempfile
from pathlib import Path
from typing import Any,Mapping
from .body_conditioned_external_role_isolation import inspect_role_isolation_package
from .body_conditioned_heldout_evaluation import evaluate_submission,inspect_metric_report,inspect_prediction_request,inspect_prediction_submission
from .contracts import ContractValidationError

FAMILIES={"state":("position_rmse_m","orientation_geodesic_mean_rad","linear_velocity_rmse_m_per_s","angular_velocity_rmse_rad_per_s"),"event":("body_contact_accuracy","contact_mode_accuracy"),"constraint":("constraint_violation_binary_accuracy","feasibility_binary_accuracy"),"counterfactual":("branch_state_delta_rmse","causal_event_accuracy"),"long_horizon":("terminal_state_rmse","event_time_mae_s","rollout_survival_fraction")}
THRESHOLDS={"position_rmse_m_max":.05,"orientation_geodesic_mean_rad_max":.1,"linear_velocity_rmse_m_per_s_max":.1,"angular_velocity_rmse_rad_per_s_max":.2,"body_contact_accuracy_min":.9,"contact_mode_accuracy_min":.9,"constraint_violation_binary_accuracy_min":.95,"feasibility_binary_accuracy_min":.95,"branch_state_delta_rmse_max":.1,"causal_event_accuracy_min":.9,"terminal_state_rmse_max":.2,"event_time_mae_s_max":.1,"rollout_survival_fraction_min":.95}
def canonical(v:Any)->bytes:return (json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
def sha(p:Path)->str:return hashlib.sha256(p.read_bytes()).hexdigest()
def reject(c:bool,m:str)->None:
 if c:raise ContractValidationError(m)
def load(p:Path)->dict[str,Any]:
 try:v=json.loads(p.read_text())
 except (OSError,json.JSONDecodeError) as exc:raise ContractValidationError("heldout dynamics JSON is unreadable") from exc
 reject(not isinstance(v,dict),"heldout dynamics JSON root differs");return v
def validate_source(source:Mapping[str,Any])->dict[str,Any]:
 reject(set(source)!={"schema","role","prediction_artifacts","metric_families","acceptance_thresholds","policy"} or source.get("schema")!="worldmodel.external-heldout-dynamics-source.v1" or source.get("role")!="test","heldout source contract differs")
 reject(source.get("prediction_artifacts")!={"one_step":"present_fixture","counterfactual":"missing","long_horizon":"missing"},"heldout artifact truth differs")
 reject(source.get("metric_families")!={k:list(v) for k,v in FAMILIES.items()},"preregistered metric families differ")
 reject(source.get("acceptance_thresholds")!=THRESHOLDS,"preregistered thresholds differ")
 policy={"targets_hidden_from_submitter":True,"raw_targets_returned":False,"raw_predictions_returned":False,"aggregate_only_claims_accepted":False,"test_may_update_weights":False,"test_may_select_checkpoint":False};reject(source.get("policy")!=policy,"heldout policy differs");return dict(source)
def recompute_one_step(request:Path,submission:Path,batch:Path)->dict[str,Any]:
 req=inspect_prediction_request(request);sub=inspect_prediction_submission(submission);reject(req["role"]!="test" or sub["role"]!="test","final test role differs")
 with tempfile.TemporaryDirectory(dir=request.parents[3],prefix="round636-heldout-recompute-") as directory:report=evaluate_submission(request,submission,batch,Path(directory)/"report.json")
 reject(report["access"]!={"raw_targets_returned":False,"raw_predictions_returned":False,"fit_allowed":False,"checkpoint_selection_allowed":False,"calibration_allowed":False,"hyperparameter_selection_allowed":False,"final_reporting_only":True},"target-hidden access differs")
 return report
def qualify_heldout_dynamics(source:Mapping[str,Any],role_isolation:Mapping[str,Any],recomputed:Mapping[str,Any],authoritative_report:Mapping[str,Any])->dict[str,Any]:
 validate_source(source);reject(role_isolation.get("heldout_isolation_verified_for_fixture") is not True,"role isolation prerequisite differs");reject(recomputed!=authoritative_report,"published one-step metrics differ from independent recomputation")
 metrics=recomputed["metrics"];available={family:{name:metrics[name] for name in names} for family,names in FAMILIES.items() if all(name in metrics for name in names)};reject(set(available)!={"state","event","constraint"},"available metric families differ")
 reject(any(not isinstance(v,(int,float)) or isinstance(v,bool) or not math.isfinite(v) for values in available.values() for v in values.values()),"metric value differs")
 missing=[x for x in FAMILIES if x not in available];threshold_results={}
 for name,value in {k:v for family in available.values() for k,v in family.items()}.items():
  key=name+("_min" if name.endswith("accuracy") else "_max");threshold=THRESHOLDS[key];threshold_results[name]=value>=threshold if key.endswith("_min") else value<=threshold
 result={"schema":"worldmodel.external-heldout-dynamics-qualification.v1","parent_role_isolation_qualification_id":role_isolation["role_isolation_qualification_id"],"request_id":recomputed["request_id"],"submission_id":recomputed["submission_id"],"batch_id":recomputed["batch_id"],"source_report_id":recomputed["report_id"],"role":"test","evaluation_classification":"initialized_analytic_fixture","preregistered_metric_families":list(FAMILIES),"recomputed_metric_families":available,"missing_metric_families":missing,"threshold_results":threshold_results,"all_available_thresholds_pass":all(threshold_results.values()),"target_hidden":True,"raw_targets_returned":False,"raw_predictions_returned":False,"aggregate_only_claim_accepted":False,"external_heldout_evidence_complete":False,"qualification_status":"additional_counterfactual_and_long_horizon_evidence_required","qualified_for_deployment":False,"hardware_dispatch_performed":False,"physical_execution_authorized":False,"next_required_gate":"calibration_support_evidence"};result["heldout_dynamics_qualification_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
def build_heldout_dynamics_package(source_path:Path,role_args:tuple[Any,...],request:Path,submission:Path,batch:Path,authoritative_report_path:Path,output:Path)->dict[str,Any]:
 role=inspect_role_isolation_package(*role_args)["role_isolation"];report=recompute_one_step(request,submission,batch);authoritative=inspect_metric_report(authoritative_report_path);value=qualify_heldout_dynamics(load(source_path),role,report,authoritative)
 with tempfile.TemporaryDirectory(dir=output.parent,prefix=output.name+".tmp-") as directory:
  temp=Path(directory);(temp/"heldout_dynamics.json").write_bytes(canonical(value));status={k:value[k] for k in ("evaluation_classification","qualification_status","external_heldout_evidence_complete","qualified_for_deployment","hardware_dispatch_performed","physical_execution_authorized")};(temp/"status.json").write_bytes(canonical(status));manifest={"schema":"worldmodel.external-heldout-dynamics-manifest.v1","heldout_dynamics_qualification_id":value["heldout_dynamics_qualification_id"],"files":{n:sha(temp/n) for n in ("heldout_dynamics.json","status.json")}};(temp/"artifact_manifest.json").write_bytes(canonical(manifest));
  if output.exists():shutil.rmtree(output)
  shutil.copytree(temp,output)
 return inspect_heldout_dynamics_package(output,source_path,role_args,request,submission,batch,authoritative_report_path)
def inspect_heldout_dynamics_package(package:Path,source_path:Path,role_args:tuple[Any,...],request:Path,submission:Path,batch:Path,authoritative_report_path:Path)->dict[str,Any]:
 manifest=load(package/"artifact_manifest.json");value=load(package/"heldout_dynamics.json");status=load(package/"status.json");names={"heldout_dynamics.json","status.json"};reject(manifest.get("schema")!="worldmodel.external-heldout-dynamics-manifest.v1" or set(manifest.get("files",{}))!=names or any(sha(package/n)!=manifest["files"][n] for n in names),"heldout dynamics package receipt differs")
 role=inspect_role_isolation_package(*role_args)["role_isolation"];expected=qualify_heldout_dynamics(load(source_path),role,recompute_one_step(request,submission,batch),inspect_metric_report(authoritative_report_path));expected_status={k:expected[k] for k in ("evaluation_classification","qualification_status","external_heldout_evidence_complete","qualified_for_deployment","hardware_dispatch_performed","physical_execution_authorized")};reject(value!=expected or status!=expected_status or manifest.get("heldout_dynamics_qualification_id")!=expected["heldout_dynamics_qualification_id"],"heldout dynamics package content differs");return {"manifest":manifest,"heldout_dynamics":value,"status":status}
__all__=["FAMILIES","THRESHOLDS","build_heldout_dynamics_package","inspect_heldout_dynamics_package","qualify_heldout_dynamics","recompute_one_step","validate_source"]
