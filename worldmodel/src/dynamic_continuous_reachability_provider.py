from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Any
from src.nonlocal_tetrahedral_chain_contract import AUTHORITY,canonical
from src.validated_interval_dependency_kernel import Interval
GATE8_IDENTITY="6e7bb6d047319cd144ab9cec2d767bc3c4c9033d2a435670c56740994127ca74"
DOMAIN={"rigid_center_x_offset_m":[-2e-7,2e-7],"rigid_center_y_offset_m":[-2e-7,2e-7],"rigid_center_z_offset_m":[-5e-9,5e-9],"rigid_normal_velocity_offset_m_s":[-2e-4,2e-4],"actuator_gain":[.98,1.02]}
CONSTRAINT_KEYS={"absolute_contact_gap_max_m","stick_absolute_velocity_max_m_s","slide_velocity_lower_m_s","slide_velocity_upper_m_s","absolute_slip_distance_max_m","kinetic_energy_min_j"}
class DynamicContinuousReachabilityProviderError(ValueError):pass
def _load(p:Path)->dict[str,Any]:
 v=json.loads(p.read_text())
 if not isinstance(v,dict):raise DynamicContinuousReachabilityProviderError("JSON root differs")
 return v
def _verify(p:Path):
 v=_load(p);u=dict(v);stored=u.pop("evidence_identity",None)
 if v.get("schema")!="worldmodel.round653.multidepth-continuous-reachable-set-evidence.v1" or v.get("gate")!=8 or v.get("status")!="pass" or v.get("checks_passed")!=16 or stored!=GATE8_IDENTITY or stored!=hashlib.sha256(canonical(u)).hexdigest() or not v.get("terminal_constraints_certified") or v.get("physical_execution_authorized") is not False:raise DynamicContinuousReachabilityProviderError("Gate 8 evidence differs")
def _abstain(q,reason):
 r={"schema":"worldmodel.dynamic-continuous-reachability-result.v1","status":"abstain","request_id":q.get("request_id"),"gate_8_evidence_identity":GATE8_IDENTITY,"abstention_reason":reason,"zero_code_request_executed":True,"dynamic_partition_executed":False,"dynamic_reachability_executed":False,"terminal_constraints_certified":False,"continuous_containment_claimed":False,"visual_processing_performed":False,"network_access_performed":False,"callback_or_user_code_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};r["dynamic_continuous_reachability_receipt_id"]=hashlib.sha256(canonical(r)).hexdigest();return r
def _validate(q):
 required={"schema","request_id","gate_8_evidence_identity","uncertainty_axes","horizon_steps","step_duration_s","kinetic_friction_deceleration_m_s2","maximum_subdivision_depth","maximum_cell_count","terminal_constraints","modalities","authority"}
 if set(q)!=required or q.get("schema")!="worldmodel.dynamic-continuous-reachability-request.v1" or not isinstance(q.get("request_id"),str) or not q["request_id"] or q.get("gate_8_evidence_identity")!=GATE8_IDENTITY or q.get("modalities")!={"image_input":False,"image_output":False,"video_input":False,"video_output":False} or q.get("authority")!=AUTHORITY:raise DynamicContinuousReachabilityProviderError("request contract differs")
 if set(q["uncertainty_axes"])!=set(DOMAIN) or set(q["terminal_constraints"])!=CONSTRAINT_KEYS:raise DynamicContinuousReachabilityProviderError("request fields differ")
 for v in list(q["uncertainty_axes"].values()):
  if not isinstance(v,list) or len(v)!=2 or not all(isinstance(x,(int,float)) and math.isfinite(x) for x in v) or v[0]>=v[1]:raise DynamicContinuousReachabilityProviderError("invalid axis")
 vals=list(q["terminal_constraints"].values())+[q["step_duration_s"],q["kinetic_friction_deceleration_m_s2"]]
 if not all(isinstance(x,(int,float)) and math.isfinite(x) for x in vals) or not isinstance(q["horizon_steps"],int) or not isinstance(q["maximum_subdivision_depth"],int) or not isinstance(q["maximum_cell_count"],int):raise DynamicContinuousReachabilityProviderError("invalid finite request")
def _scale(x,s):return x.mul(Interval(s,s))
def compile_dynamic_continuous_reachability(gate8_path:Path,request_path:Path)->dict[str,Any]:
 _verify(gate8_path);q=_load(request_path);_validate(q)
 if any(q["uncertainty_axes"][n][0]<DOMAIN[n][0] or q["uncertainty_axes"][n][1]>DOMAIN[n][1] for n in DOMAIN):return _abstain(q,"request_outside_certified_uncertainty_domain")
 if not 1<=q["horizon_steps"]<=3 or q["step_duration_s"]!=.01 or not 1.<=q["kinetic_friction_deceleration_m_s2"]<=3. or not 1<=q["maximum_subdivision_depth"]<=12 or not 1<=q["maximum_cell_count"]<=4096:return _abstain(q,"request_outside_certified_execution_envelope")
 c=q["terminal_constraints"]
 if c["absolute_contact_gap_max_m"]>1e-12 or c["stick_absolute_velocity_max_m_s"]>1e-12 or c["slide_velocity_lower_m_s"]<.35 or c["slide_velocity_upper_m_s"]>.5 or c["absolute_slip_distance_max_m"]>.02 or c["kinetic_energy_min_j"]<0:return _abstain(q,"request_weakens_certified_terminal_constraints")
 root={n:list(v) for n,v in q["uncertainty_axes"].items()};width={n:v[1]-v[0] for n,v in root.items()};threshold=.9824227496641291;stack=[("root",0,root)];leaves=[];created=1;budget=False
 while stack:
  node,d,cell=stack.pop();dv=cell["rigid_normal_velocity_offset_m_s"];g=cell["actuator_gain"];tl=threshold*(1+dv[0]);th=threshold*(1+dv[1])
  if g[1]<=tl:modes=["stick"]
  elif g[0]>=th:modes=["slide_contact_0"]
  elif d>=q["maximum_subdivision_depth"]:modes=["stick","slide_contact_0"]
  else:
   if created+2>q["maximum_cell_count"]:budget=True;break
   dg=g[1]-g[0];dd=dv[1]-dv[0];axis="actuator_gain" if dg/width["actuator_gain"]>=dd/width["rigid_normal_velocity_offset_m_s"] else "rigid_normal_velocity_offset_m_s";mid=sum(cell[axis])/2;left={n:list(v) for n,v in cell.items()};right={n:list(v) for n,v in cell.items()};left[axis][1]=mid;right[axis][0]=mid;created+=2;stack.extend(((node+"R",d+1,right),(node+"L",d+1,left)));continue
  leaves.append({"cell_id":node,"depth":d,"bounds":cell,"admissible_modes":modes})
 if budget:return _abstain(q,"subdivision_budget_exhausted")
 paths=[];h=q["step_duration_s"];decel=q["kinetic_friction_deceleration_m_s2"]
 for cell in leaves:
  initial=_scale(Interval(*cell["bounds"]["actuator_gain"]),.44)
  for mode in cell["admissible_modes"]:
   v=initial;slip=Interval(0.,0.);states=[]
   for depth in range(1,q["horizon_steps"]+1):
    if mode=="stick":v=Interval(0.,0.);inc=Interval(0.,0.)
    else:inc=_scale(v,h).sub(Interval(.5*decel*h*h,.5*decel*h*h));v=v.sub(Interval(decel*h,decel*h))
    slip=slip.add(inc);energy=_scale(v.square(),.6);energy=Interval(max(0.,energy.lower),energy.upper);states.append({"depth":depth,"gap_interval_m":[0.,0.],"velocity_interval_m_s":v.as_list(),"slip_interval_m":slip.as_list(),"energy_interval_j":energy.as_list()})
   t=states[-1];ok=max(abs(x) for x in t["gap_interval_m"])<=c["absolute_contact_gap_max_m"] and max(abs(x) for x in t["slip_interval_m"])<=c["absolute_slip_distance_max_m"] and t["energy_interval_j"][0]>=c["kinetic_energy_min_j"]
   ok=ok and (max(abs(x) for x in t["velocity_interval_m_s"])<=c["stick_absolute_velocity_max_m_s"] if mode=="stick" else t["velocity_interval_m_s"][0]>=c["slide_velocity_lower_m_s"] and t["velocity_interval_m_s"][1]<=c["slide_velocity_upper_m_s"])
   paths.append({"path_id":cell["cell_id"]+":"+mode,"source_cell_id":cell["cell_id"],"mode":mode,"source_bounds":cell["bounds"],"states":states,"terminal_constraints_satisfied":ok})
 all_ok=all(x["terminal_constraints_satisfied"] for x in paths)
 if not all_ok:return _abstain(q,"terminal_constraint_not_certified")
 result={"schema":"worldmodel.dynamic-continuous-reachability-result.v1","status":"certified","request_id":q["request_id"],"gate_8_evidence_identity":GATE8_IDENTITY,"request_identity":hashlib.sha256(canonical(q)).hexdigest(),"created_cell_count":created,"leaf_count":len(leaves),"reachable_path_count":len(paths),"horizon_steps":q["horizon_steps"],"reachable_paths":paths,"terminal_constraints_certified":True,"zero_code_request_executed":True,"dynamic_partition_executed":True,"dynamic_reachability_executed":True,"bounded_fixture_continuous_hybrid_reachability_executed":True,"continuous_containment_claimed":False,"visual_processing_performed":False,"network_access_performed":False,"callback_or_user_code_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};result["dynamic_continuous_reachability_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
