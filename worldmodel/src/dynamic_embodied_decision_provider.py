from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Any
from src.nonlocal_tetrahedral_chain_contract import AUTHORITY,canonical
from src.validated_interval_dependency_kernel import Interval
from src.per_action_continuous_reachable_sets import _partition
G8_ID="8daba684c19c1a716ad9755c3f6c3582b3e791a6ce588a76bd4093d1b29e40cc"
DOMAIN={"rigid_center_x_offset_m":[-2e-7,2e-7],"rigid_center_y_offset_m":[-2e-7,2e-7],"rigid_center_z_offset_m":[-5e-9,5e-9],"rigid_normal_velocity_offset_m_s":[-2e-4,2e-4],"actuator_gain":[.975,1.025]}
ACTIONS=("reverse",-.02,-.01),("hold",0.,0.),("forward",.01,.02)
class DynamicEmbodiedDecisionProviderError(ValueError):pass
def _load(p:Path)->dict[str,Any]:
 v=json.loads(p.read_text())
 if not isinstance(v,dict):raise DynamicEmbodiedDecisionProviderError("JSON root differs")
 return v
def _verify(p):
 v=_load(p);u=dict(v);stored=u.pop("evidence_identity",None)
 if v.get("schema")!="worldmodel.round654.observation-receding-horizon-revalidation-evidence.v1" or v.get("gate")!=8 or v.get("status")!="pass" or v.get("checks_passed")!=16 or stored!=G8_ID or stored!=hashlib.sha256(canonical(u)).hexdigest() or v.get("physical_execution_authorized") is not False:raise DynamicEmbodiedDecisionProviderError("Gate 8 evidence differs")
def _base(q,status,reason=None):
 r={"schema":"worldmodel.dynamic-embodied-decision-result.v1","status":status,"request_id":q.get("request_id"),"round_654_gate8_evidence_identity":G8_ID,"state_sequence":q.get("state_sequence"),"abstention_reason":reason,"zero_code_request_executed":True,"dynamic_reachability_executed":False,"dynamic_constraint_evaluation_executed":False,"dynamic_objective_evaluation_executed":False,"dynamic_action_selection_executed":False,"proposal_emitted":False,"proposal":None,"repository_fixture_only":True,"visual_processing_performed":False,"network_access_performed":False,"callback_or_user_code_executed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};return r
def _finish(r):r["dynamic_embodied_decision_receipt_id"]=hashlib.sha256(canonical(r)).hexdigest();return r
def _abstain(q,reason):return _finish(_base(q,"abstain",reason))
def _validate(q):
 required={"schema","request_id","round_654_gate8_evidence_identity","state_sequence","previous_state_sequence","observed_at_ns","decision_at_ns","uncertainty_axes","horizon_steps","step_duration_s","kinetic_friction_deceleration_m_s2","maximum_subdivision_depth","maximum_cell_count_per_action","required_selection_margin","modalities","authority"}
 if set(q)!=required or q.get("schema")!="worldmodel.dynamic-embodied-decision-request.v1" or not isinstance(q.get("request_id"),str) or not q["request_id"] or q.get("round_654_gate8_evidence_identity")!=G8_ID or q.get("modalities")!={"image_input":False,"image_output":False,"video_input":False,"video_output":False} or q.get("authority")!=AUTHORITY:raise DynamicEmbodiedDecisionProviderError("request contract differs")
 if set(q["uncertainty_axes"])!=set(DOMAIN):raise DynamicEmbodiedDecisionProviderError("axis set differs")
 for v in q["uncertainty_axes"].values():
  if not isinstance(v,list) or len(v)!=2 or not all(isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x) for x in v) or v[0]>=v[1]:raise DynamicEmbodiedDecisionProviderError("invalid axis")
 if not all(isinstance(q[k],int) and not isinstance(q[k],bool) for k in ("state_sequence","previous_state_sequence","observed_at_ns","decision_at_ns","horizon_steps","maximum_subdivision_depth","maximum_cell_count_per_action")):raise DynamicEmbodiedDecisionProviderError("integer field differs")
 if not all(isinstance(q[k],(int,float)) and not isinstance(q[k],bool) and math.isfinite(q[k]) for k in ("step_duration_s","kinetic_friction_deceleration_m_s2","required_selection_margin")):raise DynamicEmbodiedDecisionProviderError("numeric field differs")
def _scale(x,s):return x.mul(Interval(s,s))
def _clip(x):return Interval(max(0.,x.lower),min(1.,x.upper))
def _abs_distance(x,target):
 if x.upper<target:return Interval(target-x.upper,target-x.lower)
 if x.lower>target:return Interval(x.lower-target,x.upper-target)
 return Interval(0.,max(target-x.lower,x.upper-target))
def compile_dynamic_embodied_decision(gate8_path:Path,request_path:Path)->dict[str,Any]:
 _verify(gate8_path);q=_load(request_path);_validate(q)
 if q["state_sequence"]<=q["previous_state_sequence"]:return _abstain(q,"duplicate_or_regressed_sequence")
 age=q["decision_at_ns"]-q["observed_at_ns"]
 if age<0:return _abstain(q,"future_timestamp")
 if age>100000000:return _abstain(q,"stale_observation")
 if any(q["uncertainty_axes"][n][0]<v[0] or q["uncertainty_axes"][n][1]>v[1] for n,v in DOMAIN.items()):return _abstain(q,"request_outside_certified_uncertainty_domain")
 if q["horizon_steps"]!=3 or q["step_duration_s"]!=.01 or not 1<=q["kinetic_friction_deceleration_m_s2"]<=3 or not 1<=q["maximum_subdivision_depth"]<=12 or not 1<=q["maximum_cell_count_per_action"]<=4096 or q["required_selection_margin"]<.01:return _abstain(q,"request_outside_certified_execution_envelope")
 cfg={"partition":{"stick_slide_threshold_nominal_gain":.9824227496641291,"maximum_subdivision_depth":q["maximum_subdivision_depth"],"maximum_cell_count_per_action":q["maximum_cell_count_per_action"],"minimum_axis_width_fraction":2**-12,"boundary_modes":["stick","slide_contact_0"]}};actions=[];total_paths=0
 for aid,alo,ahi in ACTIONS:
  root={n:list(v) for n,v in q["uncertainty_axes"].items()};root["actuator_gain"]=[math.nextafter(root["actuator_gain"][0]+alo,-math.inf),math.nextafter(root["actuator_gain"][1]+ahi,math.inf)];leaves,splits,created,budget=_partition(root,cfg)
  if budget:return _abstain(q,"subdivision_budget_exhausted")
  rows=[];cost_hull=None;velocity_hull=None
  effort=max(abs(alo),abs(ahi))/.02
  for cell in leaves:
   initial=_scale(Interval(*cell["bounds"]["actuator_gain"]),.44)
   for mode in cell["admissible_modes"]:
    velocity=initial;slip=Interval(0.,0.);states=[]
    for depth in range(1,4):
     if mode=="stick":velocity=Interval(0.,0.);inc=Interval(0.,0.)
     else:inc=_scale(velocity,.01).sub(Interval(.0001,.0001));velocity=velocity.sub(Interval(.02,.02))
     slip=slip.add(inc);energy=_scale(velocity.square(),.6);energy=Interval(max(0.,energy.lower),energy.upper);states.append({"depth":depth,"tangential_velocity_interval_m_s":velocity.as_list(),"slip_distance_interval_m":slip.as_list(),"kinetic_energy_interval_j":energy.as_list()})
    terminal=states[-1];constraint_ok=max(abs(x) for x in terminal["slip_distance_interval_m"])<=.02 and terminal["kinetic_energy_interval_j"][0]>=0 and (max(abs(x) for x in terminal["tangential_velocity_interval_m_s"])<=1e-12 if mode=="stick" else terminal["tangential_velocity_interval_m_s"][0]>=.35 and terminal["tangential_velocity_interval_m_s"][1]<=.5)
    if not constraint_ok:return _abstain(q,"terminal_constraint_not_certified")
    task=_clip(_scale(_abs_distance(velocity,.4),2.5));risk=Interval(.1,.1) if mode=="stick" else Interval(.4,.4);width=_clip(Interval((velocity.upper-velocity.lower)/.05,(velocity.upper-velocity.lower)/.05));info=Interval(1.,1.) if cell["classification"]=="boundary_both_modes_certified" else Interval(0.,0.);cost=_scale(task,.4).add(Interval(.2*effort,.2*effort)).add(_scale(risk,.2)).add(_scale(width,.15)).add(_scale(info,-.05));row={"path_id":aid+":"+cell["cell_id"]+":"+mode,"source_bounds":cell["bounds"],"mode":mode,"states":states,"constraint_certified":True,"objective_cost_interval":cost.as_list()};rows.append(row);cost_hull=cost if cost_hull is None else cost_hull.hull(cost);velocity_hull=velocity if velocity_hull is None else velocity_hull.hull(velocity)
  actions.append({"action_id":aid,"applied_gain_interval":root["actuator_gain"],"created_cell_count":created,"leaf_count":len(leaves),"path_count":len(rows),"paths":rows,"all_constraints_certified":True,"cost_hull":cost_hull.as_list(),"robust_worst_case_cost":cost_hull.upper,"terminal_velocity_hull_m_s":velocity_hull.as_list()});total_paths+=len(rows)
 ranking=sorted(actions,key=lambda x:(x["robust_worst_case_cost"],x["action_id"]));margin=ranking[1]["robust_worst_case_cost"]-ranking[0]["robust_worst_case_cost"]
 if margin<q["required_selection_margin"]:return _abstain(q,"insufficient_robust_selection_margin")
 hold=next(x for x in actions if x["action_id"]=="hold");causal=[{"action_id":x["action_id"],"reference_action_id":"hold","terminal_velocity_effect_hull_m_s":[x["terminal_velocity_hull_m_s"][0]-hold["terminal_velocity_hull_m_s"][1],x["terminal_velocity_hull_m_s"][1]-hold["terminal_velocity_hull_m_s"][0]]} for x in actions if x["action_id"]!="hold"]
 r=_base(q,"proposal_only");r.update({"request_identity":hashlib.sha256(canonical(q)).hexdigest(),"observation_age_ns":age,"action_certificates":actions,"candidate_action_count":3,"total_reachable_path_count":total_paths,"causal_consequences":causal,"robust_ranking":[{"action_id":x["action_id"],"robust_worst_case_cost":x["robust_worst_case_cost"]} for x in ranking],"selected_action_id":ranking[0]["action_id"],"selection_margin":margin,"dynamic_reachability_executed":True,"dynamic_constraint_evaluation_executed":True,"dynamic_objective_evaluation_executed":True,"dynamic_action_selection_executed":True,"proposal_emitted":True,"proposal":{"state_sequence":q["state_sequence"],"request_identity":hashlib.sha256(canonical(q)).hexdigest(),"selected_action_id":ranking[0]["action_id"],"action_envelope":{"lower":next(x[1] for x in ACTIONS if x[0]==ranking[0]["action_id"]),"upper":next(x[2] for x in ACTIONS if x[0]==ranking[0]["action_id"]),"unit":"1"},"dispatch_authorized":False}});return _finish(r)
