"""Certified one-step counterfactual wrench-action ranking without execution authority."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError
from .temporal_contact_world import step_temporal_contact_world

def _authority():return{"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
def _contacts(sensor_world,confidence_sigma):
 observed=sensor_world["observed_world"];world=observed["temporal_world"];bodies=world["bodies"];contacts=[];gaps=[]
 for t in observed["tracker"]["tracks"]:
  if t["missed_steps"]!=0:continue
  a=t["body_a"];b=t["body_b"];pa=np.asarray(bodies[a]["pose"]["position"],float);ra=np.asarray(bodies[a]["pose"]["rotation"],float);point=pa+ra@np.asarray(t["anchor_a"],float);normal=(np.asarray(bodies[b]["pose"]["rotation"],float)@np.asarray(t["normal_coordinates"],float))if b>=0 else np.asarray(t["normal_coordinates"],float);normal/=np.linalg.norm(normal);contacts.append({"contact_id":t["track_id"],"body_a":a,"body_b":b,"point_world":point,"normal_b_to_a":normal});gaps.append(max(0.,float(t["gap_mean"])-confidence_sigma*np.sqrt(float(t["gap_var"]))))
 return contacts,np.asarray(gaps)

def rank_counterfactual_wrench_actions(sensor_world,masses,body_inertias,environment_forces_world,
        environment_torques_body,candidates,target_positions_world,target_velocities_world,dt,
        stiffness,friction,maximum_force_norm,maximum_torque_norm,position_weight=1.,velocity_weight=1.,
        action_weight=1e-3,contact_impulse_weight=1e-3,confidence_sigma=3.,router_policy=None):
 if sensor_world.get("schema_version")!="worldmodel-sensor-driven-physical-world/1.0"or not isinstance(candidates,list)or not candidates:raise ContractValidationError("counterfactual action population differs")
 world=sensor_world["observed_world"]["temporal_world"];nb=len(world["bodies"]);ef=np.asarray(environment_forces_world,float);et=np.asarray(environment_torques_body,float);tp=np.asarray(target_positions_world,float);tv=np.asarray(target_velocities_world,float)
 if ef.shape!=(nb,3)or et.shape!=(nb,3)or tp.shape!=(nb,3)or tv.shape!=(nb,3)or min(maximum_force_norm,maximum_torque_norm)<0:raise ContractValidationError("counterfactual objective differs")
 contacts,gaps=_contacts(sensor_world,confidence_sigma);k=np.full(len(contacts),float(stiffness));mu=np.full(len(contacts),float(friction));router_policy={}if router_policy is None else dict(router_policy);accepted=[];rejected=[]
 ids=[]
 for candidate in candidates:
  aid=candidate.get("action_id");force=np.asarray(candidate.get("force_world"),float);torque=np.asarray(candidate.get("torque_body"),float)
  if not isinstance(aid,str)or not aid or force.shape!=(nb,3)or torque.shape!=(nb,3)or not np.isfinite(force).all()or not np.isfinite(torque).all():rejected.append({"action_id":aid,"reason":"invalid_action_contract","predicted_temporal_world":None});continue
  ids.append(aid);mf=float(np.max(np.linalg.norm(force,axis=1)));mt=float(np.max(np.linalg.norm(torque,axis=1)))
  if mf>maximum_force_norm or mt>maximum_torque_norm:rejected.append({"action_id":aid,"reason":"wrench_limit","maximum_force_norm":mf,"maximum_torque_norm":mt,"predicted_temporal_world":None});continue
  transition=step_temporal_contact_world(world,masses,body_inertias,ef+force,et+torque,contacts,gaps,k,mu,dt,**router_policy)
  if transition["next_world"]is None:rejected.append({"action_id":aid,"reason":"physical_abstention","temporal_status":transition["status"],"predicted_temporal_world":None});continue
  predicted=transition["next_world"];positions=np.asarray([x["pose"]["position"]for x in predicted["bodies"]]);velocities=np.asarray([x["linear_velocity_world"]for x in predicted["bodies"]]);tracking=float(position_weight*np.sum((positions-tp)**2)+velocity_weight*np.sum((velocities-tv)**2));effort=float(action_weight*(np.sum(force*force)+np.sum(torque*torque)));impulse=float(contact_impulse_weight*np.sum(np.asarray(transition["route_result"]["normal_impulses"])**2));score=tracking+effort+impulse;accepted.append({"action_id":aid,"score":score,"tracking_cost":tracking,"effort_cost":effort,"contact_impulse_cost":impulse,"force_world":force,"torque_body":torque,"predicted_temporal_world":predicted,"temporal_transition":transition,"authority":_authority()})
 if len(set(ids))!=len(ids):raise ContractValidationError("counterfactual action identities differ")
 accepted.sort(key=lambda x:(x["score"],x["action_id"]));rejected.sort(key=lambda x:str(x["action_id"]));recommended=None if not accepted else{"action_id":accepted[0]["action_id"],"score":accepted[0]["score"],"proposal_only":True,"authority":_authority()}
 return{"schema_version":"worldmodel-counterfactual-wrench-action-reasoner/1.0","status":"ranked_counterfactual_actions"if accepted else"abstained_all_counterfactual_actions","recommended_proposal":recommended,"ranked_predictions":accepted,"rejected_candidates":rejected,"contact_count":len(contacts),"authority":_authority()}

__all__=["rank_counterfactual_wrench_actions"]
