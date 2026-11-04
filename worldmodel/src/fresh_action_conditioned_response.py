from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Any
import numpy as np
from src.action_conditioned_coupled_transition import _solve
from src.fresh_multibody_contact_geometry import compile_fresh_contact_geometry
from src.fresh_multibody_contact_jacobian import compile_fresh_contact_jacobian
from src.fresh_multibody_coupled_operator import compile_fresh_coupled_operator
from src.fresh_multibody_state_reconciliation import compile_fresh_multibody_state
from src.multibody_actuator_action_injection import compile_multibody_actuator_action
from src.nonlocal_tetrahedral_chain_contract import AUTHORITY,canonical

GATE4="b0b8a18b840527afbfe429d4a0ea76c35742513e6fa86c9aeec307770c7cf960"
class FreshActionResponseError(ValueError):pass
def _verified(path:Path)->dict[str,Any]:
 v=json.loads(path.read_text());u=dict(v);stored=u.pop("evidence_identity",None)
 if v.get("schema")!="worldmodel.round651.fresh-multibody-coupled-operator-evidence.v1" or v.get("round")!=651 or v.get("gate")!=4 or v.get("status")!="pass" or stored!=GATE4 or stored!=hashlib.sha256(canonical(u)).hexdigest() or v.get("physical_execution_authorized") is not False:raise FreshActionResponseError("Gate 4 evidence differs")
 return v
def _positive_root(g:float,v:float,a:float,h:float)->float|None:
 roots=[]
 if abs(a)<=1e-15:
  if v<0:roots=[-g/v]
 else:
  d=v*v-2*a*g
  if d>=0:
   roots=[(-v-math.sqrt(d))/a,(-v+math.sqrt(d))/a]
 valid=[float(x) for x in roots if x>1e-12 and x<=h+1e-15];return min(valid) if valid else None
def compile_fresh_action_response(gate4_fresh_path:Path,gate3_fresh_path:Path,gate2_fresh_path:Path,gate1_fresh_path:Path,seal_path:Path,round650_gate3_path:Path,round650_gate2_path:Path,round650_gate1_path:Path,round649_seal_path:Path,request_path:Path,examples_root:Path,evidence_root:Path,action_path:Path,event_query_path:Path,transition_query_path:Path,reconciliation_query_path:Path,geometry_query_path:Path,jacobian_query_path:Path,mesh_path:Path,scene_path:Path,operator_query_path:Path,response_query_path:Path)->dict[str,Any]:
 ev=_verified(gate4_fresh_path);op=compile_fresh_coupled_operator(gate3_fresh_path,gate2_fresh_path,gate1_fresh_path,seal_path,round650_gate3_path,round650_gate2_path,round650_gate1_path,request_path,examples_root,evidence_root,action_path,event_query_path,transition_query_path,reconciliation_query_path,geometry_query_path,jacobian_query_path,mesh_path,scene_path,operator_query_path)
 if op["fresh_coupled_operator_receipt_id"]!=ev["fresh_coupled_operator_receipt_id"]:raise FreshActionResponseError("Gate 4 receipt differs")
 q=json.loads(response_query_path.read_text());expected={"schema":"worldmodel.fresh-action-conditioned-event-response-query.v1","query_id":"round651-sequence-41-action-event-response","gate_4_evidence_identity":GATE4,"action_branches":[{"branch_id":"reverse","command_scale":-1.},{"branch_id":"hold","command_scale":0.},{"branch_id":"forward","command_scale":1.}],"event_horizon_s":.01,"response_evaluation_step_s":.001,"event_model":"fresh_local_quadratic_gap_under_effective_generalized_acceleration","environment_contact_law":{"restitution":0.,"friction_coefficient":.3},"contact_solver":"active_environment_circular_coulomb_maximum_dissipation","expected_environment_classifications":{"reverse":"separating_from_contact","hold":"sustained_grazing_contact","forward":"immediate_active_contact"},"expected_interbody_classification":"no_event_within_horizon","maximum_normal_complementarity_residual_n_m":1e-10,"maximum_coulomb_residual_n_s":1e-10,"maximum_sliding_alignment_residual":1e-5,"maximum_nonactive_impulse_n_s":1e-15,"authority":AUTHORITY}
 if q!=expected:raise FreshActionResponseError("response query differs")
 kin=compile_fresh_contact_jacobian(gate2_fresh_path,gate1_fresh_path,seal_path,round650_gate3_path,round650_gate2_path,round650_gate1_path,request_path,examples_root,evidence_root,action_path,event_query_path,transition_query_path,reconciliation_query_path,geometry_query_path,jacobian_query_path);geom=compile_fresh_contact_geometry(gate1_fresh_path,seal_path,round650_gate3_path,round650_gate2_path,round650_gate1_path,request_path,examples_root,evidence_root,action_path,event_query_path,transition_query_path,reconciliation_query_path,geometry_query_path);state=compile_fresh_multibody_state(seal_path,round650_gate3_path,round650_gate2_path,round650_gate1_path,request_path,examples_root,evidence_root,action_path,event_query_path,transition_query_path,reconciliation_query_path)["complete_state"];action=compile_multibody_actuator_action(round649_seal_path,scene_path,action_path)
 J=np.array(kin["stacked_jacobian"],float);bias=np.array(kin["affine_environment_velocity_bias_m_s"],float);C=np.array(op["compliance_operator"],float);tau=np.array(action["generalized_force_n_and_n_m"],float);qdot=np.concatenate([np.array(state["deformable_velocity_m_s"][x],float) for x in sorted(state["deformable_velocity_m_s"])]+[np.array(state["rigid_linear_velocity_m_s"],float),np.array(state["rigid_angular_velocity_rad_s"],float)]);u0=J@qdot+bias;gaps=np.array([geom["environment_candidate"]["signed_gap_m"],geom["interbody_candidate"]["signed_gap_m"]]);branches=[]
 for item in q["action_branches"]:
  scale=item["command_scale"];acc=C@(scale*tau);contact_acc=J@acc;env_a=float(contact_acc[0]);inter_a=float(contact_acc[3]);env_v=float(u0[0]);inter_v=float(u0[3]);env_root=_positive_root(float(gaps[0]),env_v,env_a,q["event_horizon_s"]);inter_root=_positive_root(float(gaps[1]),inter_v,inter_a,q["event_horizon_s"])
  if abs(gaps[0])<=1e-12 and env_v>1e-12:env_class="separating_from_contact"
  elif abs(gaps[0])<=1e-12 and abs(env_v)<=1e-12 and env_a>1e-12:env_class="separating_from_contact"
  elif abs(gaps[0])<=1e-12 and abs(env_v)<=1e-12 and abs(env_a)<=1e-12:env_class="sustained_grazing_contact"
  elif abs(gaps[0])<=1e-12 and (env_v< -1e-12 or env_a< -1e-12):env_class="immediate_active_contact"
  else:env_class="future_contact_within_horizon" if env_root is not None else "no_event_within_horizon"
  inter_class="future_contact_within_horizon" if inter_root is not None else "no_event_within_horizon";trial=qdot+q["response_evaluation_step_s"]*acc;trial_u=J@trial+bias;impulse=np.zeros(6);post=trial_u.copy();delta=np.zeros(27);regime="inactive";normal=cone=alignment=friction=0.
  if env_class=="immediate_active_contact":
   solved=_solve(J[:3],bias[:3],trial,C,np.array([q["environment_contact_law"]["friction_coefficient"]]));impulse[:3]=solved["impulse"];post[:3]=solved["post"];delta=solved["delta"];regime=solved["regime"][0];normal=solved["normal"];cone=solved["cone"];alignment=solved["alignment"];friction=solved["friction_work"]
  reported_env_time=0. if env_class=="immediate_active_contact" else (env_root if env_class=="future_contact_within_horizon" else None)
  branches.append({"branch_id":item["branch_id"],"command_scale":scale,"generalized_acceleration":acc.tolist(),"contact_normal_acceleration_m_s2":{"environment":env_a,"interbody":inter_a},"environment_event_classification":env_class,"environment_event_time_s":reported_env_time,"interbody_event_classification":inter_class,"interbody_event_time_s":inter_root,"trial_contact_velocity_frame_m_s":trial_u.tolist(),"active_contact_ids":["environment:sphere--moving-ceiling"] if env_class=="immediate_active_contact" else [],"selected_environment_regime":regime,"contact_impulse_frame_n_s":impulse.tolist(),"post_contact_velocity_frame_m_s":post.tolist(),"generalized_velocity_change":delta.tolist(),"normal_complementarity_residual_n_m":normal,"coulomb_residual_n_s":cone,"sliding_alignment_residual":alignment,"frictional_work_j":friction})
 expected_classes=q["expected_environment_classifications"]
 for b in branches:
  if b["environment_event_classification"]!=expected_classes[b["branch_id"]] or b["interbody_event_classification"]!=q["expected_interbody_classification"]:raise FreshActionResponseError("fresh event classification differs")
 active=next(x for x in branches if x["branch_id"]=="forward");inactive=[x for x in branches if x["branch_id"]!="forward"]
 if active["contact_impulse_frame_n_s"][0]<=0 or active["normal_complementarity_residual_n_m"]>q["maximum_normal_complementarity_residual_n_m"] or active["coulomb_residual_n_s"]>q["maximum_coulomb_residual_n_s"] or active["sliding_alignment_residual"]>q["maximum_sliding_alignment_residual"] or active["frictional_work_j"]>1e-12 or max(abs(v) for b in inactive for v in b["contact_impulse_frame_n_s"])>q["maximum_nonactive_impulse_n_s"]:raise FreshActionResponseError("fresh contact response differs")
 out={"schema":"worldmodel.fresh-action-conditioned-event-response.v1","status":"fresh_action_events_and_contact_response_verified","gate_4_evidence_identity":GATE4,"fresh_coupled_operator_receipt_id":op["fresh_coupled_operator_receipt_id"],"fresh_contact_jacobian_receipt_id":kin["fresh_contact_jacobian_receipt_id"],"query_id":q["query_id"],"state_sequence":state["state_sequence"],"branch_count":3,"fresh_initial_contact_velocity_frame_m_s":u0.tolist(),"fresh_initial_signed_gaps_m":{"environment":float(gaps[0]),"interbody":float(gaps[1])},"branches":branches,"environment_classification_count":3,"interbody_events_within_horizon":0,"active_response_branch_count":1,"sequential_contact_overwrite_used":False,"terminal_states_computed":False,"repository_fixture_only":True,"physical_dynamics_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,"authority":AUTHORITY};out["fresh_action_response_receipt_id"]=hashlib.sha256(canonical(out)).hexdigest();return out
