"""Qualification of resettable HIL branching before any candidate outcome execution."""
from __future__ import annotations
import hashlib,json,math,re
from pathlib import Path
from typing import Any
from .variable_scene_reasoning_contract import canonical
HEX=re.compile(r"^[0-9a-f]{64}$")
FIELDS={"schema","hil_submission_id","trace_submission_id","external_qualification_receipt_id","controller","reset_qualification","candidate_schedule_commitment","authority"}
def _placeholder(v):return isinstance(v,str) and v.startswith("REPLACE_")
def _finite_state(v):return isinstance(v,list) and len(v)==13 and all(not isinstance(x,bool) and isinstance(x,(int,float)) and math.isfinite(x) for x in v)
def qualify(external_qualification:dict[str,Any],trace_manifest:dict[str,Any],hil_manifest:dict[str,Any],manifest_path:Path,contract:dict[str,Any])->dict[str,Any]:
 failures=[]
 if not isinstance(hil_manifest,dict) or set(hil_manifest)!=FIELDS or hil_manifest.get("schema")!=contract["manifest_schema"]:failures.append("hil_manifest_fields_or_schema_differ")
 if trace_manifest.get("source_mode")!=contract["source_mode_required"]:failures.append("trace_is_not_hardware_in_the_loop")
 external_ok=external_qualification.get("status")=="externally_qualified" and external_qualification.get("external_authenticity_proven") is True
 if not external_ok:failures.append("trusted_external_qualification_absent")
 if hil_manifest.get("trace_submission_id")!=trace_manifest.get("submission_id") or hil_manifest.get("external_qualification_receipt_id")!=external_qualification.get("external_auditor_qualification_receipt_id"):failures.append("trace_or_qualification_lineage_mismatch")
 controller=hil_manifest.get("controller",{});required_controller={"controller_id","hil_plant_id","reset_authority_id","independent_observer_id"}
 if not isinstance(controller,dict) or set(controller)!=required_controller or any(_placeholder(v) or not isinstance(v,str) or not v for v in controller.values()) or controller.get("controller_id")!=trace_manifest.get("robot",{}).get("controller_id") or controller.get("reset_authority_id")==controller.get("independent_observer_id"):failures.append("controller_or_independent_observer_differs")
 reset=hil_manifest.get("reset_qualification",{});reset_path=None;artifact_ok=isinstance(reset,dict) and set(reset)=={"path","bytes","sha256","scene_count","repetitions_per_scene","candidate_outcomes_executed"}
 if artifact_ok:
  reset_path=(manifest_path.parent/reset["path"]).resolve()
  try:reset_path.relative_to(manifest_path.parent.resolve())
  except ValueError:artifact_ok=False
  if not reset_path.is_file() or reset["bytes"]!=reset_path.stat().st_size or not HEX.fullmatch(str(reset["sha256"])) or hashlib.sha256(reset_path.read_bytes()).hexdigest()!=reset["sha256"] or reset["scene_count"]!=contract["reset_qualification"]["scene_count"] or reset["repetitions_per_scene"]!=contract["reset_qualification"]["repetitions_per_scene"] or reset["candidate_outcomes_executed"] is not False:artifact_ok=False
 if not artifact_ok:failures.append("reset_artifact_or_population_differs")
 rows_valid=0;scene_repetitions={};maximum_normalized_error=0.0
 if artifact_ok:
  for line in reset_path.read_text().splitlines():
   try:row=json.loads(line)
   except json.JSONDecodeError:failures.append("reset_row_invalid");break
   if set(row)!={"scene_receipt","repetition","reference_state","restored_state","controller_reset_sequence","observer_id","candidate_outcomes_executed"} or not HEX.fullmatch(str(row.get("scene_receipt",""))) or not isinstance(row.get("repetition"),int) or isinstance(row.get("repetition"),bool) or row["repetition"] not in range(contract["reset_qualification"]["repetitions_per_scene"]) or not _finite_state(row.get("reference_state")) or not _finite_state(row.get("restored_state")) or row.get("observer_id")!=controller.get("independent_observer_id") or row.get("candidate_outcomes_executed") is not False:failures.append("reset_row_invalid");break
   key=(row["scene_receipt"],row["repetition"])
   if key in scene_repetitions:failures.append("duplicate_reset_repetition");break
   tolerances=[contract["reset_qualification"]["position_tolerance_metres"]]*6+[contract["reset_qualification"]["linear_velocity_tolerance_metres_per_second"]]*3+[contract["reset_qualification"]["goal_tolerance_metres"]]*3+[0.0];errors=[]
   for index,(a,b,tolerance) in enumerate(zip(row["reference_state"],row["restored_state"],tolerances)):
    error=abs(float(a)-float(b));errors.append(0.0 if tolerance==0 and error==0 else (float("inf") if tolerance==0 else error/tolerance))
   if max(errors)>1.0:failures.append("reset_tolerance_exceeded");break
   maximum_normalized_error=max(maximum_normalized_error,max(errors));scene_repetitions[key]=True;rows_valid+=1
  scenes={key[0] for key in scene_repetitions}
  if len(scenes)!=contract["reset_qualification"]["scene_count"] or rows_valid!=contract["reset_qualification"]["scene_count"]*contract["reset_qualification"]["repetitions_per_scene"]:failures.append("reset_scene_repetition_coverage_differs")
 schedule=hil_manifest.get("candidate_schedule_commitment",{});expected=contract["candidate_schedule"];schedule_ok=isinstance(schedule,dict) and set(schedule)=={"sha256","scene_count","candidate_count","horizon_steps","executed"} and HEX.fullmatch(str(schedule.get("sha256",""))) and schedule.get("scene_count")==expected["scene_count"] and schedule.get("candidate_count")==expected["candidate_count"] and schedule.get("horizon_steps")==expected["horizon_steps"] and schedule.get("executed") is False
 if not schedule_ok:failures.append("candidate_schedule_commitment_differs_or_executed")
 authority=hil_manifest.get("authority",{});expected_authority={"hil_only":True,"real_robot_execution":False,"outcomes_opened":False,"hardware_dispatch_approved":False,"deployment_approved":False,"physical_execution_authorized":False}
 if authority!=expected_authority:failures.append("hil_authority_boundary_differs")
 structurally_qualified=not [x for x in failures if x!="trusted_external_qualification_absent"];branch_eligible=not failures
 status="hil_branch_execution_qualified" if branch_eligible else ("structurally_qualified_test_only" if structurally_qualified else "rejected")
 result={"schema":"worldmodel.round670.hil-branch-qualification.v1","round":670,"gate":8,"status":status,"hil_submission_id":hil_manifest.get("hil_submission_id"),"trace_submission_id":hil_manifest.get("trace_submission_id"),"external_qualification_receipt_id":hil_manifest.get("external_qualification_receipt_id"),"reset_rows_validated":rows_valid,"reset_scene_count":len({key[0] for key in scene_repetitions}),"maximum_normalized_reset_error":maximum_normalized_error,"candidate_schedule_committed":bool(schedule_ok),"candidate_schedule_sha256":schedule.get("sha256") if isinstance(schedule,dict) else None,"candidate_outcomes_executed":False,"outcomes_opened":False,"structurally_qualified":structurally_qualified,"external_authenticity_proven":external_ok,"hil_branch_execution_eligible":branch_eligible,"real_robot_execution_authorized":False,"failure_reasons":sorted(set(failures)),"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["hil_branch_qualification_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
__all__=["qualify"]
