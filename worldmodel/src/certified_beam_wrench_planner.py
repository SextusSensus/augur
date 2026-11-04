"""Bounded multi-step beam planning through certified temporal contact dynamics."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError
from .temporal_contact_world import step_temporal_contact_world

def _authority():return{"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
def _geometry(tracks,bodies):
 contacts=[]
 for t in tracks:
  a=t["body_a"];b=t["body_b"];pa=np.asarray(bodies[a]["pose"]["position"],float);ra=np.asarray(bodies[a]["pose"]["rotation"],float);point=pa+ra@np.asarray(t["anchor_a"],float);normal=np.asarray(t["normal_coordinates"],float)if b<0 else np.asarray(bodies[b]["pose"]["rotation"],float)@np.asarray(t["normal_coordinates"],float);normal/=np.linalg.norm(normal);contacts.append({"contact_id":t["track_id"],"body_a":a,"body_b":b,"point_world":point,"normal_b_to_a":normal})
 return contacts
def _tracking(world,tp,tv,pw,vw):
 p=np.asarray([x["pose"]["position"]for x in world["bodies"]]);v=np.asarray([x["linear_velocity_world"]for x in world["bodies"]]);return float(pw*np.sum((p-tp)**2)+vw*np.sum((v-tv)**2))

def plan_certified_wrench_sequences(sensor_world,masses,body_inertias,environment_forces_world,
        environment_torques_body,action_library,target_positions_world,target_velocities_world,dt,
        stiffness,friction,horizon,beam_width,maximum_force_norm,maximum_torque_norm,
        position_weight=1.,velocity_weight=1.,action_weight=1e-3,contact_impulse_weight=1e-3,
        terminal_weight=1.,confidence_sigma=3.,router_policy=None):
 if sensor_world.get("schema_version")!="worldmodel-sensor-driven-physical-world/1.0"or not isinstance(horizon,int)or isinstance(horizon,bool)or horizon<=0 or not isinstance(beam_width,int)or isinstance(beam_width,bool)or beam_width<=0:raise ContractValidationError("beam planner population differs")
 observed=sensor_world["observed_world"];initial=observed["temporal_world"];nb=len(initial["bodies"]);tp=np.asarray(target_positions_world,float);tv=np.asarray(target_velocities_world,float);ef=np.asarray(environment_forces_world,float);et=np.asarray(environment_torques_body,float)
 if tp.shape!=(nb,3)or tv.shape!=(nb,3)or ef.shape!=(nb,3)or et.shape!=(nb,3):raise ContractValidationError("beam planner objective differs")
 actions=[];rejected_actions=[];all_ids=[]
 for a in action_library:
  aid=a.get("action_id");force=np.asarray(a.get("force_world"),float);torque=np.asarray(a.get("torque_body"),float);all_ids.append(aid)
  if not isinstance(aid,str)or not aid or force.shape!=(nb,3)or torque.shape!=(nb,3)or not np.isfinite(force).all()or not np.isfinite(torque).all():rejected_actions.append({"action_id":aid,"reason":"invalid_action_contract"});continue
  if np.max(np.linalg.norm(force,axis=1))>maximum_force_norm or np.max(np.linalg.norm(torque,axis=1))>maximum_torque_norm:rejected_actions.append({"action_id":aid,"reason":"wrench_limit"});continue
  actions.append((aid,force,torque))
 if len(set(all_ids))!=len(all_ids):raise ContractValidationError("beam planner action identities differ")
 actions.sort(key=lambda x:x[0]);tracks=sorted((t for t in observed["tracker"]["tracks"]if t["missed_steps"]==0),key=lambda x:x["track_id"]);initial_gaps=np.asarray([max(0.,float(t["gap_mean"])-confidence_sigma*np.sqrt(float(t["gap_var"])))for t in tracks]);router_policy={}if router_policy is None else dict(router_policy);nodes=[{"sequence":(),"world":initial,"gaps":initial_gaps,"cost":0.,"stages":[]}];expanded=0;pruned_physics=0
 for depth in range(horizon):
  children=[]
  for node in nodes:
   contacts=_geometry(tracks,node["world"]["bodies"]);k=np.full(len(contacts),float(stiffness));mu=np.full(len(contacts),float(friction))
   for aid,force,torque in actions:
    expanded+=1;transition=step_temporal_contact_world(node["world"],masses,body_inertias,ef+force,et+torque,contacts,node["gaps"],k,mu,dt,**router_policy)
    if transition["next_world"]is None:pruned_physics+=1;continue
    next_world=transition["next_world"];tracking=_tracking(next_world,tp,tv,position_weight,velocity_weight);effort=float(action_weight*(np.sum(force*force)+np.sum(torque*torque)));impulse=float(contact_impulse_weight*np.sum(np.asarray(transition["route_result"]["normal_impulses"])**2));stage=tracking+effort+impulse;next_gaps=np.asarray(transition["route_result"].get("next_gaps",np.zeros(len(contacts))));children.append({"sequence":node["sequence"]+(aid,),"world":next_world,"gaps":next_gaps,"cost":node["cost"]+stage,"stages":node["stages"]+[{"action_id":aid,"tracking_cost":tracking,"effort_cost":effort,"contact_impulse_cost":impulse,"stage_cost":stage,"temporal_status":transition["status"]}]})
  children.sort(key=lambda x:(x["cost"],x["sequence"]));nodes=children[:beam_width]
  if not nodes:break
 plans=[]
 for node in nodes:
  terminal=float(terminal_weight*_tracking(node["world"],tp,tv,position_weight,velocity_weight));plans.append({"action_sequence":node["sequence"],"score":node["cost"]+terminal,"accumulated_stage_cost":node["cost"],"terminal_cost":terminal,"stages":node["stages"],"predicted_terminal_world":node["world"],"proposal_only":True,"authority":_authority()})
 plans.sort(key=lambda x:(x["score"],x["action_sequence"]));recommended=None if not plans else{"action_sequence":plans[0]["action_sequence"],"score":plans[0]["score"],"proposal_only":True,"authority":_authority()}
 return{"schema_version":"worldmodel-certified-beam-wrench-planner/1.0","status":"planned_certified_wrench_sequences"if plans else"abstained_all_plan_branches","recommended_plan":recommended,"ranked_plans":plans,"rejected_actions":sorted(rejected_actions,key=lambda x:str(x["action_id"])),"horizon":horizon,"beam_width":beam_width,"action_count":len(actions),"edges_simulated":expanded,"physics_branches_pruned":pruned_physics,"full_tree_leaf_count":len(actions)**horizon,"authority":_authority()}

__all__=["plan_certified_wrench_sequences"]
