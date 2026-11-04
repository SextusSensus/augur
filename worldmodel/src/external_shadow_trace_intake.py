"""Fail-closed external real/HIL trace intake; authenticity remains externally audited."""
from __future__ import annotations
import hashlib,json,re
from pathlib import Path
from typing import Any
from .hardware_telemetry_contract import HardwareTelemetryContractError,canonicalize
from .variable_scene_reasoning_contract import canonical

HEX=re.compile(r"^[0-9a-f]{64}$")
FIELDS={"schema","submission_id","organization_id","source_mode","robot","task","capture","artifacts","outcome_commitment","authority"}
def _safe(root:Path,relative:Any)->Path|None:
 if not isinstance(relative,str) or not relative:return None
 path=(root/relative).resolve()
 try:path.relative_to(root.resolve())
 except ValueError:return None
 return path
def _placeholder(value:Any)->bool:return isinstance(value,str) and value.startswith("REPLACE_")
def inspect(root:Path,manifest_path:Path,contract:dict[str,Any],telemetry_policy:dict[str,Any])->dict[str,Any]:
 failures=[];manifest=json.loads(manifest_path.read_text());submission_root=manifest_path.parent
 if not isinstance(manifest,dict) or set(manifest)!=FIELDS:failures.append("manifest_fields_differ")
 if manifest.get("schema")!=contract["submission_schema"]:failures.append("manifest_schema_differs")
 if any(_placeholder(manifest.get(k)) or not isinstance(manifest.get(k),str) or not manifest.get(k) for k in ("submission_id","organization_id")):failures.append("external_identity_incomplete")
 source=manifest.get("source_mode");source_eligible=source in contract["eligible_source_modes"]
 if not source_eligible:failures.append("source_mode_not_external_real_or_hil")
 robot=manifest.get("robot",{});robot_keys={"robot_id","embodiment_id","controller_id","manufacturer","model","serial_number_sha256"}
 if not isinstance(robot,dict) or set(robot)!=robot_keys or any(_placeholder(v) or not isinstance(v,str) or not v for v in robot.values()) or not HEX.fullmatch(str(robot.get("serial_number_sha256",""))):failures.append("robot_identity_incomplete")
 task=manifest.get("task",{});task_keys={"task_id","goal_semantics","target_object_semantics","action_semantics"}
 if not isinstance(task,dict) or set(task)!=task_keys or any(_placeholder(v) or not isinstance(v,str) or not v for v in task.values()):failures.append("task_semantics_incomplete")
 capture=manifest.get("capture",{});count=capture.get("input_batch_count",0) if isinstance(capture,dict) else 0
 if not isinstance(capture,dict) or set(capture)!={"started_at_utc","ended_at_utc","input_batch_count","visual_modalities_included"} or capture.get("visual_modalities_included") is not False or not isinstance(count,int) or isinstance(count,bool) or count<contract["minimum_input_batches"]:failures.append("capture_population_or_visual_boundary_differs")
 artifacts=manifest.get("artifacts",{});artifact_valid=True;input_path=None
 if not isinstance(artifacts,dict) or set(artifacts)!=set(contract["required_artifacts"]):artifact_valid=False
 else:
  for name,row in artifacts.items():
   if not isinstance(row,dict) or set(row)!={"path","bytes","sha256"}:artifact_valid=False;continue
   path=_safe(submission_root,row.get("path"));suffix=Path(str(row.get("path",""))).suffix.lower()
   if path is None or suffix in contract["forbidden_artifact_extensions"] or not path.is_file() or not isinstance(row.get("bytes"),int) or row["bytes"]!=path.stat().st_size or not HEX.fullmatch(str(row.get("sha256",""))) or hashlib.sha256(path.read_bytes()).hexdigest()!=row["sha256"]:artifact_valid=False
   if name=="input_batches":input_path=path
 if not artifact_valid:failures.append("artifact_integrity_incomplete")
 validated_batches=0;seen_receipts=set();expected_identity=None;previous_last_sequence=None;previous_last_time=None
 if artifact_valid and input_path is not None:
  for line in input_path.read_text().splitlines():
   if not line.strip():failures.append("empty_input_batch_line");break
   try:
    batch=json.loads(line);shared=canonicalize(batch,telemetry_policy)
    if shared["shadow_input_receipt_id"] in seen_receipts:failures.append("duplicate_input_batch");break
    if expected_identity is not None and shared["identity"]!=expected_identity:failures.append("robot_identity_changes_within_trace");break
    if previous_last_sequence is not None and shared["first_sequence"]!=previous_last_sequence+1:failures.append("cross_batch_sequence_gap");break
    if previous_last_time is not None and shared["last_controller_time_ns"]<=previous_last_time:failures.append("cross_batch_controller_time_regression");break
    seen_receipts.add(shared["shadow_input_receipt_id"]);expected_identity=shared["identity"];previous_last_sequence=shared["last_sequence"];previous_last_time=shared["last_controller_time_ns"];validated_batches+=1
   except (json.JSONDecodeError,HardwareTelemetryContractError):failures.append("telemetry_batch_invalid");break
  if validated_batches!=count:failures.append("input_batch_count_differs")
 commitment=manifest.get("outcome_commitment",{});commitment_ok=isinstance(commitment,dict) and set(commitment)=={"sha256","custodian_id","opened","repository_has_outcomes"} and HEX.fullmatch(str(commitment.get("sha256",""))) and isinstance(commitment.get("custodian_id"),str) and bool(commitment.get("custodian_id")) and not _placeholder(commitment.get("custodian_id")) and commitment.get("opened") is False and commitment.get("repository_has_outcomes") is False
 if not commitment_ok:failures.append("outcome_commitment_incomplete_or_opened")
 authority=manifest.get("authority",{});expected={"shadow_only":True,"command_executed":False,"hardware_dispatch_approved":False,"deployment_approved":False,"physical_execution_authorized":False}
 if authority!=expected:failures.append("authority_exceeds_shadow_intake")
 structurally_complete=not failures;result={"schema":"worldmodel.round670.external-shadow-trace-intake.v1","round":670,"gate":7,"status":"awaiting_external_auditor" if structurally_complete else "rejected_incomplete_or_ineligible","submission_id":manifest.get("submission_id"),"source_mode":source,"source_mode_eligible":source_eligible,"validated_input_batch_count":validated_batches,"minimum_input_batches":contract["minimum_input_batches"],"outcome_commitment_present":bool(commitment_ok),"structurally_complete":structurally_complete,"external_authenticity_proven":False,"independent_external_auditor_approval_present":False,"protected_roles_assigned":False,"protected_real_or_hil_evaluation_ready":False,"failure_reasons":sorted(set(failures)),"command_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["external_trace_intake_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();return result

def execute(gate6_path:Path,contract_path:Path,manifest_path:Path,output_path:Path)->dict[str,Any]:
 evidence=json.loads(gate6_path.read_text());body=dict(evidence);identity=body.pop("evidence_identity",None);contract=json.loads(contract_path.read_text())
 if identity!=contract["gate6_evidence_identity"] or identity!=hashlib.sha256(canonical(body)).hexdigest() or evidence["status"]!="pass":raise ValueError("Gate 6 evidence differs")
 result=inspect(contract_path.parents[1],manifest_path,contract,json.loads((contract_path.parent/"round670_gate2_hardware_telemetry_contract.json").read_text()));output_path.write_bytes(canonical(result));return result
__all__=["inspect","execute"]
