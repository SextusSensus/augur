from __future__ import annotations
import copy,hashlib,json,math
from pathlib import Path
from typing import Any
from src.nonlocal_tetrahedral_chain_contract import canonical
G5_ID="c8d6621f914059309c04f550988fdcb7351823b9d71e7c752553038c257b99a1";G5_RECEIPT="0d7c95b15efd5fc3bc9d8b6e12ff32d9032768c05fad3dfd504c2637879401c9"
class JointContinuousReachableScenesError(ValueError):pass
def _load(p:Path)->dict[str,Any]:
 v=json.loads(p.read_text())
 if not isinstance(v,dict):raise JointContinuousReachableScenesError("JSON root differs")
 return v
def _verified(p:Path,schema:str,key:str,identity:str,req:dict[str,Any])->dict[str,Any]:
 v=_load(p);u=dict(v);stored=u.pop(key,None)
 if v.get("schema")!=schema or stored!=identity or stored!=hashlib.sha256(canonical(u)).hexdigest() or any(v.get(k)!=x for k,x in req.items()) or v.get("physical_execution_authorized") is not False:raise JointContinuousReachableScenesError("upstream evidence differs")
 return v
def _expected()->dict[str,Any]:
 return {"schema":"worldmodel.joint-continuous-reachable-scene-policy.v1","policy_id":"round655-three-six-entity-hybrid-reachable-scenes","round_655_gate5_evidence_identity":G5_ID,"round_655_gate5_intervention_receipt_id":G5_RECEIPT,"time_grid_s":[0.,.05,.1,.15,.2],"active_families":["push","grasp","place"],"excluded_invalid_families":["traverse","open"],"hybrid_events":{"grasp":{"event_time_s":.1,"reset":"attach_cube_to_robot","post_mode":"attached"},"place":{"event_time_s":.1,"reset":"release_cube_onto_table","post_mode":"supported_contact"}},"continuous_models":{"unactuated_entities":"constant_velocity_with_occluded_agent_bounded_acceleration","push":"shared_constant_displacement_parameter_with_linear_time_ramp","grasp_post_event":"robot_marginal_plus_event_relative_pose_interval","place":"conditional_zero_velocity_placement_pose"},"soundness":{"closed_interval_arithmetic":True,"shared_action_latent_across_time":True,"all_six_entities_at_every_slice":True,"tube_hull_covers_adjacent_slices":True,"hybrid_event_pre_and_post_modes_explicit":True,"invalid_affordances_have_no_reachable_scene":True},"resource_limits":{"maximum_scene_count":3,"maximum_time_slice_count":15,"maximum_entity_state_count":90,"maximum_tube_segment_count":12},"failure_policy":{"missing_matched_effect":"refuse","incomplete_entity_slice":"refuse","nonmonotone_time":"refuse","invalid_affordance_rollout":"refuse","nonfinite_interval":"refuse","resource_limit_exceeded":"refuse"},"claim_policy":{"bounded_reachable_scene_is_not_arbitrary_world_prediction":True,"reachable_scene_is_not_constraint_approval":True,"reachable_scene_is_not_action_selection":True,"proposal_is_not_dispatch":True,"bounded_fixture_only":True}}
def _id(v:dict[str,Any])->str:return hashlib.sha256(canonical(v)).hexdigest()
def _prop(state:dict[str,Any],t:float,acceleration_bound:float=0.)->dict[str,Any]:
 pos=[];vel=[];dp=.5*acceleration_bound*t*t;dv=acceleration_bound*t
 for p,v in zip(state["position_intervals_m"],state["velocity_intervals_m_s"]):pos.append([p[0]+t*v[0]-dp,p[1]+t*v[1]+dp]);vel.append([v[0]-dv,v[1]+dv])
 return {"entity_id":state["id"],"type":state["type"],"position_intervals_m":pos,"velocity_intervals_m_s":vel}
def _hull(a:list[list[float]],b:list[list[float]])->list[list[float]]:return [[min(x[0],y[0]),max(x[1],y[1])] for x,y in zip(a,b)]
def compile_joint_continuous_reachable_scenes(gate5_evidence_path:Path,intervention_path:Path,scene_path:Path,policy_path:Path)->dict[str,Any]:
 ev=_verified(gate5_evidence_path,"worldmodel.round655.matched-scene-affordance-interventions-evidence.v1","evidence_identity",G5_ID,{"gate":5,"status":"pass","checks_passed":16})
 interventions=_verified(intervention_path,"worldmodel.matched-scene-affordance-intervention-set.v1","matched_scene_affordance_intervention_receipt_id",G5_RECEIPT,{"status":"three_effects_attributed_two_invalid_refused","all_effects_attributed":True})
 scene=_load(scene_path);u=dict(scene);sr=u.pop("persistent_uncertain_scene_graph_receipt_id",None)
 if sr!=hashlib.sha256(canonical(u)).hexdigest() or scene.get("head",{}).get("scene_state_identity")!=interventions["scene_state_identity"] or scene.get("head",{}).get("state_sequence")!=interventions["state_sequence"] or scene.get("physical_execution_authorized") is not False:raise JointContinuousReachableScenesError("scene lineage differs")
 q=_load(policy_path)
 if q!=_expected():raise JointContinuousReachableScenesError("reachable-scene policy differs")
 source={x["entity_id"]:x for x in scene["head"]["nodes"]};effects={x["action_family"]:x for x in interventions["records"]};ids=sorted(source);reachable=[]
 def prop(entity_id:str,t:float):
  node=source[entity_id];model=node.get("estimate_model") or {};return _prop(node["state"],t,float(model.get("acceleration_bound_m_s2",0.)))
 if any(effects[x]["status"]!="matched_intervention_attributed" for x in q["active_families"]) or any(effects[x]["status"]!="intervention_refused" for x in q["excluded_invalid_families"]):raise JointContinuousReachableScenesError("intervention eligibility differs")
 for family in q["active_families"]:
  slices=[];event=q["hybrid_events"].get(family);place_pose=None
  if family=="place":place_pose=next(x for x in effects[family]["active_consequence"] if x["entity_id"]=="cube")["position_intervals_m"]
  relative=None
  for t in q["time_grid_s"]:
   entities={k:prop(k,t) for k in ids};relations={"cube_attached_to_robot":False,"cube_supported_by_table":True,"cube_contacts_table":True}
   if family=="push":
    d=effects[family]["causal_effect"]["active_minus_control_interval_m"];f=t/q["time_grid_s"][-1];entities["cube"]["position_intervals_m"][1]=[entities["cube"]["position_intervals_m"][1][0]+f*d[0],entities["cube"]["position_intervals_m"][1][1]+f*d[1]]
   elif family=="grasp" and t>=event["event_time_s"]:
    robot=entities["robot"]
    if relative is None:
     pre_cube=prop("cube",event["event_time_s"]);pre_robot=prop("robot",event["event_time_s"]);relative=[[c[0]-r[1],c[1]-r[0]] for c,r in zip(pre_cube["position_intervals_m"],pre_robot["position_intervals_m"])]
    event_cube=prop("cube",event["event_time_s"]);dt=t-event["event_time_s"]
    entities["cube"]["position_intervals_m"]=[[p[0]+dt*v[0],p[1]+dt*v[1]] for p,v in zip(event_cube["position_intervals_m"],robot["velocity_intervals_m_s"])];entities["cube"]["velocity_intervals_m_s"]=copy.deepcopy(robot["velocity_intervals_m_s"]);relations["cube_attached_to_robot"]=True
   elif family=="place":
    entities["cube"]["position_intervals_m"]=copy.deepcopy(place_pose);entities["cube"]["velocity_intervals_m_s"]=[[0.,0.],[0.,0.],[0.,0.]]
    if t<event["event_time_s"]:relations={"cube_attached_to_robot":True,"cube_supported_by_table":False,"cube_contacts_table":True}
   row={"time_s":t,"mode":("pre_event" if event and t<event["event_time_s"] else event["post_mode"] if event else "continuous_push"),"entities":[entities[k] for k in ids],"relations":relations};row["slice_identity"]=_id(row);slices.append(row)
  tubes=[]
  for a,b in zip(slices,slices[1:]):
   aa={x["entity_id"]:x for x in a["entities"]};bb={x["entity_id"]:x for x in b["entities"]};tube={"time_interval_s":[a["time_s"],b["time_s"]],"entity_position_hulls_m":{k:_hull(aa[k]["position_intervals_m"],bb[k]["position_intervals_m"]) for k in ids},"left_mode":a["mode"],"right_mode":b["mode"],"contains_hybrid_event":bool(event and a["time_s"]<event["event_time_s"]<=b["time_s"])};tube["tube_identity"]=_id(tube);tubes.append(tube)
  rs={"action_family":family,"status":"joint_reachable_scene_constructed","scene_state_identity":scene["head"]["scene_state_identity"],"state_sequence":scene["head"]["state_sequence"],"time_slices":slices,"tube_segments":tubes,"time_slice_count":len(slices),"entity_state_count":sum(len(x["entities"]) for x in slices),"tube_segment_count":len(tubes),"hybrid_event":event,"shared_action_latent":effects[family]["intervention"],"joint_invariants":{"attachment_relative_pose_interval_m":relative,"shared_post_attachment_velocity":relative is not None} if family=="grasp" else {},"all_six_entities_jointly_present":all(len(x["entities"])==6 for x in slices),"physical_execution_performed":False};rs["reachable_scene_identity"]=_id(rs);reachable.append(rs)
 excluded=[{"action_family":x,"status":"no_reachable_scene_invalid_affordance","source_refusal_identity":effects[x]["refusal_control_identity"]} for x in q["excluded_invalid_families"]]
 totals={"scene_count":len(reachable),"time_slice_count":sum(x["time_slice_count"] for x in reachable),"entity_state_count":sum(x["entity_state_count"] for x in reachable),"tube_segment_count":sum(x["tube_segment_count"] for x in reachable),"hybrid_event_count":sum(x["hybrid_event"] is not None for x in reachable)};limits=q["resource_limits"];complete=totals=={"scene_count":3,"time_slice_count":15,"entity_state_count":90,"tube_segment_count":12,"hybrid_event_count":2} and all(x["all_six_entities_jointly_present"] for x in reachable) and all(totals[k]<=limits["maximum_"+k] for k in ("scene_count","time_slice_count","entity_state_count","tube_segment_count"))
 out={"schema":"worldmodel.joint-continuous-reachable-scene-set.v1","status":"three_complete_joint_reachable_scenes" if complete else "incomplete","round_655_gate5_evidence_identity":ev["evidence_identity"],"round_655_gate5_intervention_receipt_id":interventions["matched_scene_affordance_intervention_receipt_id"],"scene_state_identity":scene["head"]["scene_state_identity"],"state_sequence":scene["head"]["state_sequence"],"policy_id":q["policy_id"],"reachable_scenes":reachable,"excluded_invalid_affordances":excluded,"totals":totals,"all_reachable_scenes_complete":complete,"joint_scene_reachability_executed":True,"constraint_evaluation_executed":False,"action_selection_executed":False,"proposal_emitted":False,"repository_fixture_only":True,"arbitrary_world_prediction_claimed":False,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};out["joint_continuous_reachable_scene_receipt_id"]=_id(out);return out
