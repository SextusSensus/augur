"""Strict nondispatching telemetry-to-shared-state contract for hardware shadowing."""
from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Any
from .variable_scene_reasoning_contract import canonical

class HardwareTelemetryContractError(ValueError):pass

def _finite_vector(value:Any,length:int,label:str)->list[float]:
 if not isinstance(value,list) or len(value)!=length:raise HardwareTelemetryContractError(f"{label} shape differs")
 result=[]
 for item in value:
  if isinstance(item,bool) or not isinstance(item,(int,float)) or not math.isfinite(item):raise HardwareTelemetryContractError(f"{label} must be finite")
  result.append(float(item))
 return result
def _exact(value:Any,keys:set[str],label:str)->dict[str,Any]:
 if not isinstance(value,dict) or set(value)!=keys:raise HardwareTelemetryContractError(f"{label} fields differ")
 return value
def _quaternion(value:Any,tolerance:float,label:str)->list[float]:
 q=_finite_vector(value,4,label);norm=math.sqrt(sum(v*v for v in q))
 if abs(norm-1.0)>tolerance:raise HardwareTelemetryContractError(f"{label} norm differs")
 return q

def canonicalize(batch:dict[str,Any],policy:dict[str,Any])->dict[str,Any]:
 _exact(batch,{"schema","source_mode","identity","frame","units","goal_position","frames"},"batch")
 if batch["schema"]!=policy["batch_schema"] or batch["source_mode"] not in policy["source_modes"]:raise HardwareTelemetryContractError("schema or source mode differs")
 identity=_exact(batch["identity"],{"robot_id","embodiment_id","controller_id"},"identity")
 if not all(isinstance(identity[k],str) and identity[k] for k in identity):raise HardwareTelemetryContractError("identity differs")
 if batch["frame"]!=policy["required_frame"] or batch["units"]!=policy["units"]:raise HardwareTelemetryContractError("frame or units differ")
 goal=_finite_vector(batch["goal_position"],3,"goal")
 frames=batch["frames"]
 if not isinstance(frames,list) or len(frames)!=policy["history_frames"]:raise HardwareTelemetryContractError("history length differs")
 history=[];previous_sequence=None;previous_time=None;last_state=None
 for frame in frames:
  _exact(frame,{"sequence","controller_time_ns","receive_time_ns","joint","end_effector","target_object","contact","applied_cartesian_delta","protective_stop","emergency_stop"},"telemetry frame")
  sequence=frame["sequence"];controller_time=frame["controller_time_ns"];receive_time=frame["receive_time_ns"]
  if isinstance(sequence,bool) or not isinstance(sequence,int) or sequence<0:raise HardwareTelemetryContractError("sequence differs")
  if any(isinstance(x,bool) or not isinstance(x,int) or x<0 for x in (controller_time,receive_time)):raise HardwareTelemetryContractError("timestamp differs")
  if receive_time<controller_time or receive_time-controller_time>policy["maximum_age_ns"]:raise HardwareTelemetryContractError("telemetry is stale or future-dated")
  if previous_sequence is not None and sequence!=previous_sequence+1:raise HardwareTelemetryContractError("sequence is missing, duplicated, or reordered")
  if previous_time is not None and (controller_time<=previous_time or controller_time-previous_time>policy["maximum_interframe_gap_ns"]):raise HardwareTelemetryContractError("controller timing differs")
  joint=_exact(frame["joint"],{"position","velocity","effort"},"joint");q=_finite_vector(joint["position"],policy["joint_count"],"joint position");qd=_finite_vector(joint["velocity"],policy["joint_count"],"joint velocity");_finite_vector(joint["effort"],policy["joint_count"],"joint effort")
  eef=_exact(frame["end_effector"],{"position","orientation_xyzw"},"end effector");eef_position=_finite_vector(eef["position"],3,"end effector position");_quaternion(eef["orientation_xyzw"],policy["quaternion_norm_tolerance"],"end effector quaternion")
  obj=_exact(frame["target_object"],{"object_id","observed","position","orientation_xyzw","linear_velocity"},"target object")
  if not isinstance(obj["object_id"],str) or not obj["object_id"] or obj["observed"] is not True:raise HardwareTelemetryContractError("target object is absent or unobserved")
  object_position=_finite_vector(obj["position"],3,"target object position");object_velocity=_finite_vector(obj["linear_velocity"],3,"target object velocity");_quaternion(obj["orientation_xyzw"],policy["quaternion_norm_tolerance"],"target object quaternion")
  contact=_exact(frame["contact"],{"in_contact","normal_force"},"contact")
  if not isinstance(contact["in_contact"],bool) or isinstance(contact["normal_force"],bool) or not isinstance(contact["normal_force"],(int,float)) or not math.isfinite(contact["normal_force"]) or contact["normal_force"]<0:raise HardwareTelemetryContractError("contact differs")
  if not contact["in_contact"] and float(contact["normal_force"])!=0.0:raise HardwareTelemetryContractError("noncontact force must be zero")
  action=_finite_vector(frame["applied_cartesian_delta"],3,"applied action")
  if not isinstance(frame["protective_stop"],bool) or not isinstance(frame["emergency_stop"],bool):raise HardwareTelemetryContractError("stop signal differs")
  contact_value=1.0 if contact["in_contact"] else 0.0
  history.append([*q,*qd,*eef_position,*object_position,*object_velocity,contact_value,float(contact["normal_force"]),*action])
  last_state=[*eef_position,*object_position,*object_velocity,*goal,contact_value]
  previous_sequence=sequence;previous_time=controller_time
 if any(frame["protective_stop"] or frame["emergency_stop"] for frame in frames):authority="hold_required"
 else:authority="shadow_proposal_only"
 result={"schema":"worldmodel.shared-hardware-shadow-input.v1","source_mode":batch["source_mode"],"identity":identity,"first_sequence":frames[0]["sequence"],"last_sequence":frames[-1]["sequence"],"last_controller_time_ns":frames[-1]["controller_time_ns"],"decision_state":last_state,"history":history,"goal":goal,"decision_state_dimension":len(last_state),"history_shape":[len(history),len(history[0])],"authority":authority,"external_evidence_eligible":batch["source_mode"] in ("hardware_in_the_loop","live_robot"),"command_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False}
 result["shadow_input_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();return result

def execute(gate1_path:Path,policy_path:Path,input_path:Path,output_path:Path)->dict[str,Any]:
 evidence=json.loads(gate1_path.read_text());body=dict(evidence);identity=body.pop("evidence_identity",None);policy=json.loads(policy_path.read_text())
 if identity!=policy["gate1_evidence_identity"] or identity!=hashlib.sha256(canonical(body)).hexdigest() or evidence["status"]!="pass":raise HardwareTelemetryContractError("Gate 1 evidence differs")
 result=canonicalize(json.loads(input_path.read_text()),policy);output_path.write_bytes(canonical(result));return result
__all__=["HardwareTelemetryContractError","canonicalize","execute"]
