"""Scenario-robust synchronized beam planning through certified physical worlds."""
from __future__ import annotations
import numpy as np
from .certified_beam_wrench_planner import _geometry,_tracking
from .contracts import ContractValidationError
from .temporal_contact_world import step_temporal_contact_world

def _authority():return{"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
def plan_scenario_robust_wrench_sequences(sensor_world,scenarios,action_library,target_positions_world,
        target_velocities_world,dt,horizon,beam_width,maximum_force_norm,maximum_torque_norm,
        position_weight=1.,velocity_weight=1.,action_weight=1e-3,contact_impulse_weight=1e-3,
        terminal_weight=1.,mean_risk_weight=.25,confidence_sigma=3.,router_policy=None):
 if sensor_world.get("schema_version")!="worldmodel-sensor-driven-physical-world/1.0"or not isinstance(scenarios,list)or not scenarios or horizon<=0 or beam_width<=0 or mean_risk_weight<0:raise ContractValidationError("robust planner population differs")
 observed=sensor_world["observed_world"];initial=observed["temporal_world"];nb=len(initial["bodies"]);tp=np.asarray(target_positions_world,float);tv=np.asarray(target_velocities_world,float);tracks=sorted((t for t in observed["tracker"]["tracks"]if t["missed_steps"]==0),key=lambda x:x["track_id"]);base_gaps=np.asarray([max(0.,float(t["gap_mean"])-confidence_sigma*np.sqrt(float(t["gap_var"])))for t in tracks]);ss=[]
 for s in scenarios:
  sid=s.get("scenario_id");m=np.asarray(s.get("masses"),float);i=np.asarray(s.get("body_inertias"),float);f=np.asarray(s.get("environment_forces_world"),float);t=np.asarray(s.get("environment_torques_body"),float);weight=float(s.get("weight",np.nan));k=float(s.get("stiffness",np.nan));mu=float(s.get("friction",np.nan));offset=np.asarray(s.get("gap_offset",0.),float)
  if not isinstance(sid,str)or not sid or m.shape!=(nb,)or i.shape!=(nb,3,3)or f.shape!=(nb,3)or t.shape!=(nb,3)or not np.isfinite(weight)or weight<=0 or k<=0 or mu<0 or offset.shape not in((),(len(tracks),)):raise ContractValidationError("robust physical scenario differs")
  gaps=np.maximum(0.,base_gaps+offset);ss.append({"scenario_id":sid,"masses":m,"inertias":i,"forces":f,"torques":t,"weight":weight,"stiffness":k,"friction":mu,"gaps":gaps})
 if len({s["scenario_id"]for s in ss})!=len(ss):raise ContractValidationError("robust scenario identities differ")
 ss.sort(key=lambda s:s["scenario_id"]);weights=np.asarray([s["weight"]for s in ss]);weights/=sum(weights);actions=[];rejected=[];ids=[]
 for a in action_library:
  aid=a.get("action_id");force=np.asarray(a.get("force_world"),float);torque=np.asarray(a.get("torque_body"),float);ids.append(aid)
  if not isinstance(aid,str)or not aid or force.shape!=(nb,3)or torque.shape!=(nb,3)or not np.isfinite(force).all()or not np.isfinite(torque).all():rejected.append({"action_id":aid,"reason":"invalid_action_contract"});continue
  if np.max(np.linalg.norm(force,axis=1))>maximum_force_norm or np.max(np.linalg.norm(torque,axis=1))>maximum_torque_norm:rejected.append({"action_id":aid,"reason":"wrench_limit"});continue
  actions.append((aid,force,torque))
 if len(set(ids))!=len(ids):raise ContractValidationError("robust action identities differ")
 actions.sort(key=lambda x:x[0]);router_policy={}if router_policy is None else dict(router_policy);nodes=[{"sequence":(),"worlds":[initial for _ in ss],"gaps":[s["gaps"]for s in ss],"costs":np.zeros(len(ss)),"stages":[]}];edges=0;simulations=0;pruned=0
 def risk(costs):return float(np.max(costs)+mean_risk_weight*(weights@costs))
 for depth in range(horizon):
  children=[]
  for node in nodes:
   for aid,af,at in actions:
    edges+=1;next_worlds=[];next_gaps=[];stage_costs=[];records=[];failed=False
    for index,s in enumerate(ss):
     simulations+=1;contacts=_geometry(tracks,node["worlds"][index]["bodies"]);transition=step_temporal_contact_world(node["worlds"][index],s["masses"],s["inertias"],s["forces"]+af,s["torques"]+at,contacts,node["gaps"][index],np.full(len(contacts),s["stiffness"]),np.full(len(contacts),s["friction"]),dt,**router_policy)
     if transition["next_world"]is None:failed=True;break
     nw=transition["next_world"];tracking=_tracking(nw,tp,tv,position_weight,velocity_weight);effort=float(action_weight*(np.sum(af*af)+np.sum(at*at)));impulse=float(contact_impulse_weight*np.sum(np.asarray(transition["route_result"]["normal_impulses"])**2));stage=tracking+effort+impulse;next_worlds.append(nw);next_gaps.append(np.asarray(transition["route_result"].get("next_gaps",np.zeros(len(contacts)))));stage_costs.append(stage);records.append({"scenario_id":s["scenario_id"],"stage_cost":stage,"tracking_cost":tracking,"effort_cost":effort,"contact_impulse_cost":impulse})
    if failed:pruned+=1;continue
    costs=node["costs"]+np.asarray(stage_costs);children.append({"sequence":node["sequence"]+(aid,),"worlds":next_worlds,"gaps":next_gaps,"costs":costs,"risk":risk(costs),"stages":node["stages"]+[{"action_id":aid,"scenarios":records}]})
  children.sort(key=lambda x:(x["risk"],x["sequence"]));nodes=children[:beam_width]
  if not nodes:break
 plans=[]
 for node in nodes:
  totals=node["costs"].copy()
  for i,w in enumerate(node["worlds"]):totals[i]+=terminal_weight*_tracking(w,tp,tv,position_weight,velocity_weight)
  plans.append({"action_sequence":node["sequence"],"robust_score":risk(totals),"worst_case_score":float(np.max(totals)),"weighted_mean_score":float(weights@totals),"scenario_scores":{s["scenario_id"]:float(totals[i])for i,s in enumerate(ss)},"predicted_terminal_worlds":{s["scenario_id"]:node["worlds"][i]for i,s in enumerate(ss)},"predicted_terminal_gaps":{s["scenario_id"]:node["gaps"][i]for i,s in enumerate(ss)},"stages":node["stages"],"proposal_only":True,"authority":_authority()})
 plans.sort(key=lambda x:(x["robust_score"],x["action_sequence"]));recommended=None if not plans else{"action_sequence":plans[0]["action_sequence"],"robust_score":plans[0]["robust_score"],"proposal_only":True,"authority":_authority()}
 return{"schema_version":"worldmodel-scenario-robust-wrench-planner/1.0","status":"planned_scenario_robust_sequences"if plans else"abstained_all_robust_branches","recommended_plan":recommended,"ranked_plans":plans,"rejected_actions":sorted(rejected,key=lambda x:str(x["action_id"])),"scenario_ids":tuple(s["scenario_id"]for s in ss),"normalized_scenario_weights":weights,"horizon":horizon,"beam_width":beam_width,"action_count":len(actions),"edges_simulated":edges,"scenario_simulations":simulations,"branches_pruned_by_scenario_failure":pruned,"full_tree_leaf_count":len(actions)**horizon,"authority":_authority()}

__all__=["plan_scenario_robust_wrench_sequences"]
