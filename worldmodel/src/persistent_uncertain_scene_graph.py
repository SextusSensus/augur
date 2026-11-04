from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Any
from src.nonlocal_tetrahedral_chain_contract import canonical
G1_ID="4a1822672185738ad8dc219a73cfb5172bca18f224071542580856e7b2283900";G1_RECEIPT="98c8e10507494d3298a0774e172feb3da07238c8c904f3593c6bd0a35aca6f40"
TYPES=["robot_body","rigid_object","support_surface","obstacle","articulated_fixture","agent"]
RELATIONS=["supports","contacts","contains","blocks","reachable_from","occludes","attached_to","depends_on"]
class PersistentUncertainSceneGraphError(ValueError):pass
def _load(p:Path)->dict[str,Any]:
 v=json.loads(p.read_text())
 if not isinstance(v,dict):raise PersistentUncertainSceneGraphError("JSON root differs")
 return v
def _evidence(p):
 v=_load(p);u=dict(v);stored=u.pop("evidence_identity",None)
 if v.get("schema")!="worldmodel.round655.environment-affordance-reasoning-contract-evidence.v1" or v.get("gate")!=1 or v.get("status")!="pass" or v.get("checks_passed")!=16 or stored!=G1_ID or stored!=hashlib.sha256(canonical(u)).hexdigest() or v.get("physical_execution_authorized") is not False:raise PersistentUncertainSceneGraphError("Gate 1 evidence differs")
 return v
def _expected_policy():return {"schema":"worldmodel.persistent-uncertain-scene-graph-policy.v1","policy_id":"round655-atomic-six-type-scene-reconciliation","round_655_gate1_evidence_identity":G1_ID,"round_655_gate1_contract_receipt_id":G1_RECEIPT,"required_entity_types":TYPES,"canonical_state":{"frame":"world","units":"SI","position_representation":"closed_axis_intervals_m","velocity_representation":"closed_axis_intervals_m_s","orientation_representation":"unit_quaternion_xyzw","geometry_representation":"local_axis_aligned_half_extent_m","uncertainty_must_not_collapse":True},"reconciliation":{"sequence_must_increase_by_one":True,"time_must_strictly_increase":True,"stable_entity_id_and_type":True,"observed_entity_replaces_kinematic_state":True,"occluded_entity_uses_bounded_constant_velocity":True,"occlusion_acceleration_bound_m_s2":1.,"deleted_entity_carries_no_state":True,"atomic_commit":True},"required_provenance":["provider_id","observation_receipt","calibration_receipt","source_frame","source_time_ns"],"limits":{"maximum_entities":32,"maximum_occlusion_ns":100000000,"maximum_position_interval_width_m":.05,"maximum_velocity_interval_width_m_s":.2},"failure_policy":{"unknown_or_duplicate_identity":"refuse","missingness_not_explicit":"refuse","invalid_uncertainty_or_geometry":"refuse","capacity_or_horizon_exceeded":"abstain"},"claim_policy":{"scene_graph_is_structured_state_not_raw_perception":True,"relation_candidates_are_not_physical_relation_certificates":True,"scene_graph_is_not_affordance_inference":True,"proposal_is_not_dispatch":True,"bounded_fixture_only":True}}
def _intervals(x,name,max_width):
 if not isinstance(x,list) or len(x)!=3:raise PersistentUncertainSceneGraphError(name+" axis count differs")
 for v in x:
  if not isinstance(v,list) or len(v)!=2 or not all(isinstance(y,(int,float)) and not isinstance(y,bool) and math.isfinite(y) for y in v) or v[0]>v[1] or v[1]-v[0]>max_width:raise PersistentUncertainSceneGraphError(name+" interval differs")
def _entity(x,policy,provenance):
 required={"id","type","position_intervals_m","velocity_intervals_m_s","orientation_xyzw","half_extent_m","physical"};allowed=required|{"capability_receipt","articulation","provenance"}
 if not isinstance(x,dict) or not required<=set(x) or not set(x)<=allowed or not isinstance(x["id"],str) or not x["id"] or x["type"] not in TYPES:raise PersistentUncertainSceneGraphError("entity contract differs")
 _intervals(x["position_intervals_m"],"position",policy["limits"]["maximum_position_interval_width_m"]);_intervals(x["velocity_intervals_m_s"],"velocity",policy["limits"]["maximum_velocity_interval_width_m_s"])
 q=x["orientation_xyzw"]
 if not isinstance(q,list) or len(q)!=4 or not all(isinstance(v,(int,float)) and math.isfinite(v) for v in q) or abs(sum(v*v for v in q)-1)>1e-12:raise PersistentUncertainSceneGraphError("orientation differs")
 if not isinstance(x["half_extent_m"],list) or len(x["half_extent_m"])!=3 or not all(isinstance(v,(int,float)) and math.isfinite(v) and v>0 for v in x["half_extent_m"]):raise PersistentUncertainSceneGraphError("geometry differs")
 ph=x["physical"]
 if set(ph)!={"mass_kg","friction_interval"} or not isinstance(ph["mass_kg"],(int,float)) or ph["mass_kg"]<=0 or not isinstance(ph["friction_interval"],list) or len(ph["friction_interval"])!=2 or not 0<=ph["friction_interval"][0]<=ph["friction_interval"][1]:raise PersistentUncertainSceneGraphError("physical property differs")
 if x["type"]=="robot_body" and not isinstance(x.get("capability_receipt"),str):raise PersistentUncertainSceneGraphError("robot capability differs")
 if x["type"]=="articulated_fixture" and set(x.get("articulation",{}))!={"joint_type","axis_world","position_interval_rad","limit_interval_rad"}:raise PersistentUncertainSceneGraphError("articulation differs")
 if provenance:
  p=x.get("provenance")
  if not isinstance(p,dict) or set(p)!=set(policy["required_provenance"]) or p["source_frame"]!="world" or not all(p[k] for k in ("provider_id","observation_receipt","calibration_receipt")):raise PersistentUncertainSceneGraphError("provenance differs")
def compile_persistent_uncertain_scene_graph(gate1_path:Path,policy_path:Path,observations_path:Path)->dict[str,Any]:
 ev=_evidence(gate1_path);policy=_load(policy_path);scene=_load(observations_path)
 if policy!=_expected_policy():raise PersistentUncertainSceneGraphError("scene graph policy differs")
 if scene.get("schema")!="worldmodel.six-type-structured-scene-observation-pair.v1" or set(scene)!={"schema","environment_id","session_id","previous","fresh"}:raise PersistentUncertainSceneGraphError("observation pair differs")
 prev=scene["previous"];fresh=scene["fresh"]
 if set(prev)!={"state_sequence","time_ns","entities"} or set(fresh)!={"state_sequence","time_ns","observations","missingness"} or fresh["state_sequence"]!=prev["state_sequence"]+1 or fresh["time_ns"]<=prev["time_ns"]:raise PersistentUncertainSceneGraphError("sequence or time differs")
 if len(prev["entities"])>policy["limits"]["maximum_entities"]:raise PersistentUncertainSceneGraphError("capacity exceeded")
 for x in prev["entities"]:_entity(x,policy,False)
 for x in fresh["observations"]:_entity(x,policy,True)
 prior={x["id"]:x for x in prev["entities"]};observed={x["id"]:x for x in fresh["observations"]}
 if len(prior)!=len(prev["entities"]) or len(observed)!=len(fresh["observations"]):raise PersistentUncertainSceneGraphError("duplicate identity")
 if sorted(x["type"] for x in prior.values())!=sorted(TYPES):raise PersistentUncertainSceneGraphError("required entity types differ")
 missing=fresh["missingness"]
 if not isinstance(missing,list) or any(set(x)!={"id","status","reason"} or x["status"] not in ("occluded","deleted") for x in missing):raise PersistentUncertainSceneGraphError("missingness differs")
 missing_by={x["id"]:x for x in missing}
 if len(missing_by)!=len(missing) or set(observed)&set(missing_by) or set(observed)|set(missing_by)!=set(prior):raise PersistentUncertainSceneGraphError("observation/missingness partition differs")
 dt_ns=fresh["time_ns"]-prev["time_ns"]
 if dt_ns>policy["limits"]["maximum_occlusion_ns"]:raise PersistentUncertainSceneGraphError("occlusion horizon exceeded")
 dt=dt_ns*1e-9;acc=policy["reconciliation"]["occlusion_acceleration_bound_m_s2"];nodes=[];counts={"observed":0,"occluded_estimate":0,"deleted":0}
 for eid in sorted(prior):
  old=prior[eid]
  if eid in observed:
   x=observed[eid]
   if x["type"]!=old["type"] or x["half_extent_m"]!=old["half_extent_m"] or x["physical"]!=old["physical"] or x.get("capability_receipt")!=old.get("capability_receipt"):raise PersistentUncertainSceneGraphError("stable property differs")
   state={k:x[k] for k in x if k!="provenance"};node={"entity_id":eid,"entity_type":x["type"],"lifecycle":"observed","state":state,"provenance":x["provenance"],"estimate_model":None};counts["observed"]+=1
  elif missing_by[eid]["status"]=="deleted":node={"entity_id":eid,"entity_type":old["type"],"lifecycle":"deleted","state":None,"provenance":None,"estimate_model":None};counts["deleted"]+=1
  else:
   pos=[];vel=[]
   for p,v in zip(old["position_intervals_m"],old["velocity_intervals_m_s"]):pos.append([p[0]+v[0]*dt-.5*acc*dt*dt,p[1]+v[1]*dt+.5*acc*dt*dt]);vel.append([v[0]-acc*dt,v[1]+acc*dt])
   state={k:old[k] for k in old};state["position_intervals_m"]=pos;state["velocity_intervals_m_s"]=vel;node={"entity_id":eid,"entity_type":old["type"],"lifecycle":"occluded_estimate","state":state,"provenance":None,"estimate_model":{"name":"bounded_constant_velocity","elapsed_ns":dt_ns,"acceleration_bound_m_s2":acc,"missing_reason":missing_by[eid]["reason"]}};counts["occluded_estimate"]+=1
  node["node_identity"]=hashlib.sha256(canonical(node)).hexdigest();nodes.append(node)
 continuity=[{"entity_id":x["entity_id"],"previous_sequence":prev["state_sequence"],"current_sequence":fresh["state_sequence"],"stable_type":True,"current_node_identity":x["node_identity"]} for x in nodes]
 prior_canonical={"state_sequence":prev["state_sequence"],"time_ns":prev["time_ns"],"entities":sorted(prev["entities"],key=lambda x:x["id"])};head={"environment_id":scene["environment_id"],"session_id":scene["session_id"],"state_sequence":fresh["state_sequence"],"time_ns":fresh["time_ns"],"previous_state_identity":hashlib.sha256(canonical(prior_canonical)).hexdigest(),"nodes":nodes,"identity_continuity_edges":continuity};head["scene_state_identity"]=hashlib.sha256(canonical(head)).hexdigest();active=sum(x["lifecycle"]!="deleted" for x in nodes);slots=active*(active-1)*len(RELATIONS)
 out={"schema":"worldmodel.persistent-uncertain-scene-graph.v1","status":"atomic_scene_state_committed","round_655_gate1_evidence_identity":ev["evidence_identity"],"round_655_gate1_contract_receipt_id":G1_RECEIPT,"policy_id":policy["policy_id"],"head":head,"entity_count":len(nodes),"active_entity_count":active,"lifecycle_counts":counts,"required_entity_types_present":sorted(x["entity_type"] for x in nodes)==sorted(TYPES),"relation_candidate_types":RELATIONS,"ordered_relation_candidate_slot_count":slots,"relation_candidates_certified":False,"atomic_commit":True,"scene_graph_constructed":True,"affordance_inference_executed":False,"joint_scene_reachability_executed":False,"proposal_emitted":False,"repository_fixture_only":True,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};out["persistent_uncertain_scene_graph_receipt_id"]=hashlib.sha256(canonical(out)).hexdigest();return out
