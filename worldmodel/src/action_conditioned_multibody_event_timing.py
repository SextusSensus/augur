from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Any
import numpy as np
from scipy.optimize import brentq
from src.multibody_actuator_action_injection import compile_multibody_actuator_action
from src.nonlocal_tetrahedral_chain_contract import AUTHORITY,canonical
from src.nonlocal_vertex_triangle_closest_point import closest_point_triangle,_norm,_sub

GATE1="62a70837ec80ca03d1860997c8d1a51d94ab8df33333c3f082560744b251a813"
class ActionConditionedEventError(ValueError):pass
def _verified(path:Path)->dict[str,Any]:
 v=json.loads(path.read_text(encoding="utf-8"));u=dict(v);stored=u.pop("evidence_identity",None)
 if v.get("schema")!="worldmodel.round650.multibody-actuator-action-injection-evidence.v1" or v.get("round")!=650 or v.get("gate")!=1 or v.get("status")!="pass" or stored!=GATE1 or stored!=hashlib.sha256(canonical(u)).hexdigest() or v.get("physical_execution_authorized") is not False:raise ActionConditionedEventError("Gate 1 evidence differs")
 return v
def _root(gap,h,tol):
 g0,g1=gap(0.0),gap(h)
 if not g0>0>g1:raise ActionConditionedEventError("gap does not cross horizon")
 t=float(brentq(gap,0.0,h,xtol=tol/4,rtol=4*np.finfo(float).eps));w=tol
 lo=max(0.0,t-w);hi=min(h,t+w)
 if not gap(lo)>=0>=gap(hi):raise ActionConditionedEventError("root bracket differs")
 return t,[lo,hi],g0,g1
def compile_action_conditioned_events(gate1_path:Path,predecessor_path:Path,mesh_path:Path,scene_path:Path,action_path:Path,query_path:Path)->dict[str,Any]:
 g1=_verified(gate1_path);action=compile_multibody_actuator_action(predecessor_path,scene_path,action_path)
 if action["multibody_action_receipt_id"]!=g1["multibody_action_receipt_id"]:raise ActionConditionedEventError("Gate 1 receipt differs")
 q=json.loads(query_path.read_text(encoding="utf-8"));fields={"schema","query_id","gate_1_evidence_identity","action_branches","duration_s","root_time_tolerance_s","minimum_strict_event_separation_s","authority"}
 expected=[{"branch_id":"reverse","command_scale":-1.0},{"branch_id":"hold","command_scale":0.0},{"branch_id":"forward","command_scale":1.0}]
 if not isinstance(q,dict) or set(q)!=fields or q["schema"]!="worldmodel.action-conditioned-multibody-event-query.v1" or q["query_id"]!="round650-matched-action-event-branches" or q["gate_1_evidence_identity"]!=GATE1 or q["action_branches"]!=expected or q["duration_s"]!=0.01 or q["root_time_tolerance_s"]!=1e-11 or q["minimum_strict_event_separation_s"]!=0.002 or q["authority"]!=AUTHORITY:raise ActionConditionedEventError("query differs")
 scene=json.loads(scene_path.read_text());mesh=json.loads(mesh_path.read_text());rigid=scene["bodies"][1];nodes={n["node_id"]:np.array(n["current_position_m"],float) for n in mesh["nodes"]};face=scene["contacts"][0]["face_node_ids"];env=scene["environment"];tau=np.array(action["generalized_force_n_and_n_m"],float);base_v=np.array(rigid["start_linear_velocity_m_s"],float);base_x=np.array(rigid["start_center_m"],float);mass=float(rigid["mass_kg"]);h=q["duration_s"];tol=q["root_time_tolerance_s"];branches=[]
 for item in q["action_branches"]:
  scale=item["command_scale"];acc=scale*tau[21:24]/mass
  def center(t):return base_x+base_v*t+0.5*acc*t*t
  def inter_gap(t):
   c=center(t);w,b,r=closest_point_triangle(c,*(nodes[n].tolist() for n in face))
   if r!="face" or min(b)<=0:raise ActionConditionedEventError("contact feature changes")
   return _norm(_sub(c,w))-rigid["radius_m"]
  def env_gap(t):
   c=center(t);offset=env["start_offset_m"]+(env["end_offset_m"]-env["start_offset_m"])*t/h
   return -float(c[2])-offset-rigid["radius_m"]
  ti,bi,si,ei=_root(inter_gap,h,tol);te,be,se,ee=_root(env_gap,h,tol);sep=ti-te
  if sep<q["minimum_strict_event_separation_s"]:raise ActionConditionedEventError("event order margin differs")
  branches.append({"branch_id":item["branch_id"],"command_scale":scale,"rigid_linear_acceleration_m_s2":acc.tolist(),"candidate_contact_ids":["interbody:sphere--chain-face","environment:sphere--moving-ceiling"],"environment_event_time_s":te,"environment_root_bracket_s":be,"environment_start_gap_m":se,"environment_end_gap_m":ee,"interbody_event_time_s":ti,"interbody_root_bracket_s":bi,"interbody_start_gap_m":si,"interbody_end_gap_m":ei,"event_order":["environment:sphere--moving-ceiling","interbody:sphere--chain-face"],"strict_event_separation_s":sep})
 env_times=[b["environment_event_time_s"] for b in branches];inter_times=[b["interbody_event_time_s"] for b in branches]
 if not env_times[0]>env_times[1]>env_times[2] or not inter_times[0]<inter_times[1]<inter_times[2]:raise ActionConditionedEventError("action timing monotonicity differs")
 receipt={"schema":"worldmodel.action-conditioned-multibody-event-timing.v1","status":"matched_action_event_branches_verified","gate_1_evidence_identity":GATE1,"multibody_action_receipt_id":action["multibody_action_receipt_id"],"query_id":q["query_id"],"branch_count":3,"branches":branches,"environment_event_time_span_s":max(env_times)-min(env_times),"interbody_event_time_span_s":max(inter_times)-min(inter_times),"all_candidates_retained":True,"all_branches_environment_first":True,"action_conditioned_acceleration_computed":True,"contact_response_computed":False,"state_transition_computed":False,"repository_fixture_only":True,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,"authority":AUTHORITY};receipt["action_conditioned_event_receipt_id"]=hashlib.sha256(canonical(receipt)).hexdigest();return receipt
