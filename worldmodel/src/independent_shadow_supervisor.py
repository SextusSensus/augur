"""Model-external, fail-closed supervisor for nondispatching shadow proposals."""
from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Any
from .variable_scene_reasoning_contract import canonical

class IndependentShadowSupervisorError(ValueError):pass
def _receipt(row:dict[str,Any],key:str)->bool:
 body=dict(row);stored=body.pop(key,None);return stored==hashlib.sha256(canonical(body)).hexdigest()
def _finite_vector(value:Any,length:int)->bool:return isinstance(value,list) and len(value)==length and all(not isinstance(v,bool) and isinstance(v,(int,float)) and math.isfinite(v) for v in value)
def _inside(value:float,bounds:list[float])->bool:return bounds[0]<=value<=bounds[1]

def supervise(inp:Any,proposal:Any,policy:dict[str,Any])->dict[str,Any]:
 reasons=[]
 input_hash=hashlib.sha256(canonical(inp)).hexdigest() if isinstance(inp,dict) else hashlib.sha256(canonical({"malformed":True})).hexdigest();proposal_hash=hashlib.sha256(canonical(proposal)).hexdigest() if isinstance(proposal,dict) else hashlib.sha256(canonical({"malformed":True})).hexdigest()
 if not isinstance(inp,dict) or not _receipt(inp,"shadow_input_receipt_id"):reasons.append("invalid_shadow_input_receipt")
 if not isinstance(proposal,dict) or not _receipt(proposal,"hardware_shadow_proposal_receipt_id"):reasons.append("invalid_shadow_proposal_receipt")
 if reasons:return _result(inp,proposal,policy,reasons,input_hash,proposal_hash)
 if inp.get("schema")!="worldmodel.shared-hardware-shadow-input.v1" or proposal.get("schema")!="worldmodel.hardware-shadow-proposal.v1":reasons.append("unsupported_schema")
 if proposal.get("shadow_input_receipt_id")!=inp.get("shadow_input_receipt_id"):reasons.append("proposal_input_lineage_mismatch")
 if proposal.get("identity")!=inp.get("identity") or proposal.get("input_last_sequence")!=inp.get("last_sequence"):reasons.append("robot_or_sequence_mismatch")
 if proposal.get("decision_mode") not in policy["allowed_decision_modes"]:reasons.append("unsupported_decision_mode")
 if proposal.get("proposal_only") is not True or proposal.get("actuator_transport_present") is not False or proposal.get("command_executed") is not False:reasons.append("proposal_authority_exceeded")
 if proposal.get("hardware_dispatch_performed") is not False or proposal.get("deployment_approved") is not False or proposal.get("physical_execution_authorized") is not False:reasons.append("physical_authority_exceeded")
 mode=proposal.get("decision_mode");action=proposal.get("proposed_first_cartesian_delta_metres")
 if not _finite_vector(action,3):reasons.append("invalid_cartesian_delta")
 else:
  limits=policy["proposal_limits"];norm=math.sqrt(sum(float(v)*float(v) for v in action))
  if norm>limits["maximum_cartesian_delta_norm_metres"] or max(abs(float(v)) for v in action)>limits["maximum_cartesian_delta_component_metres"] or abs(float(action[2]))>limits["maximum_vertical_delta_abs_metres"]:reasons.append("cartesian_delta_out_of_bounds")
 if mode=="hold_required":
  if action!=[0.0,0.0,0.0] or proposal.get("selected_candidate_index")!=-1 or proposal.get("proposed_action_sequence_sha256") is not None:reasons.append("hold_is_not_zero_action")
 elif inp.get("authority")!="shadow_proposal_only":reasons.append("input_requires_hold")
 if mode=="learned_shadow_proposal":
  trust=policy["learned_trust"]
  if proposal.get("learned_eligible") is not True:reasons.append("learned_proposal_not_eligible")
  for key in ("selected_success_probability","selected_constraint_probability","selected_total_uncertainty","member_selection_agreement"):
   value=proposal.get(key)
   if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value):reasons.append("invalid_learned_trust_metrics");break
  else:
   if proposal["selected_success_probability"]<trust["minimum_success_probability"] or proposal["selected_constraint_probability"]>trust["maximum_constraint_probability"] or proposal["selected_total_uncertainty"]>trust["maximum_total_uncertainty"] or proposal["member_selection_agreement"]<trust["minimum_member_selection_agreement"]:reasons.append("learned_trust_threshold_failed")
 state=inp.get("decision_state");goal=inp.get("goal")
 if not _finite_vector(state,13) or not _finite_vector(goal,3):reasons.append("invalid_shared_state")
 else:
  bounds=policy["workspace"]
  if not (_inside(state[3],bounds["target_object_x_metres"]) and _inside(state[4],bounds["target_object_y_metres"]) and _inside(state[5],bounds["target_object_z_metres"])):reasons.append("target_object_outside_workspace")
  if not (_inside(goal[0],bounds["goal_x_metres"]) and _inside(goal[1],bounds["goal_y_metres"]) and _inside(goal[2],bounds["goal_z_metres"])):reasons.append("goal_outside_workspace")
 return _result(inp,proposal,policy,reasons,input_hash,proposal_hash)

def _result(inp,proposal,policy,reasons,input_hash,proposal_hash):
 mode=proposal.get("decision_mode") if isinstance(proposal,dict) else None
 if reasons:verdict="veto_hold"
 elif mode=="hold_required":verdict="hold_confirmed"
 else:verdict="shadow_accept"
 result={"schema":"worldmodel.independent-shadow-supervisor-verdict.v1","round":670,"gate":4,"verdict":verdict,"reason_codes":sorted(set(reasons)),"shadow_input_payload_sha256":input_hash,"shadow_proposal_payload_sha256":proposal_hash,"shadow_input_receipt_id":inp.get("shadow_input_receipt_id") if isinstance(inp,dict) else None,"shadow_proposal_receipt_id":proposal.get("hardware_shadow_proposal_receipt_id") if isinstance(proposal,dict) else None,"robot_identity":inp.get("identity") if isinstance(inp,dict) else None,"input_last_sequence":inp.get("last_sequence") if isinstance(inp,dict) else None,"decision_mode":mode,"supervisor_is_model_external":True,"accepted_for_shadow_analysis":verdict=="shadow_accept","command_executed":False,"actuator_transport_present":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["independent_supervisor_verdict_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();return result

def execute(gate3_path:Path,policy_path:Path,input_path:Path,proposal_path:Path,output_path:Path)->dict[str,Any]:
 evidence=json.loads(gate3_path.read_text());body=dict(evidence);identity=body.pop("evidence_identity",None);policy=json.loads(policy_path.read_text())
 if identity!=policy["gate3_evidence_identity"] or identity!=hashlib.sha256(canonical(body)).hexdigest() or evidence["status"]!="pass":raise IndependentShadowSupervisorError("Gate 3 evidence differs")
 try:inp=json.loads(input_path.read_text());proposal=json.loads(proposal_path.read_text())
 except (OSError,json.JSONDecodeError):inp={"malformed":True};proposal={"malformed":True}
 result=supervise(inp,proposal,policy);output_path.write_bytes(canonical(result));return result
__all__=["IndependentShadowSupervisorError","supervise","execute"]
