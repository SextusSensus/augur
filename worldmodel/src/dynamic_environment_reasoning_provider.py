from __future__ import annotations
import copy,hashlib,itertools,json,math
from pathlib import Path
from typing import Any
from src.nonlocal_tetrahedral_chain_contract import canonical
G8_ID="e6132d7685937f0b4970a3acecf8b73761106daa783f816f8bb1e2b918a7b60a";G8_RECEIPT="6e888f50aac97dd7a0e086b0d592647ab8d4d1249cc54c95095091c1d0a2f65c";BASE_RECEIPT="a727fa3f9abf3d7c095d13f4659fbb754fd6317cf972ba62c8a75df9bf52142b"
TYPES=["robot_body","rigid_object","support_surface","obstacle","articulated_fixture","agent"]
class DynamicEnvironmentReasoningProviderError(ValueError):pass
def _load(p:Path)->dict[str,Any]:
 v=json.loads(p.read_text())
 if not isinstance(v,dict):raise DynamicEnvironmentReasoningProviderError("JSON root differs")
 return v
def _verified(p:Path,schema:str,key:str,identity:str,req:dict[str,Any])->dict[str,Any]:
 v=_load(p);u=dict(v);stored=u.pop(key,None)
 if v.get("schema")!=schema or stored!=identity or stored!=hashlib.sha256(canonical(u)).hexdigest() or any(v.get(k)!=x for k,x in req.items()) or v.get("physical_execution_authorized") is not False:raise DynamicEnvironmentReasoningProviderError("upstream evidence differs")
 return v
def _policy()->dict[str,Any]:
 return {"schema":"worldmodel.dynamic-environment-reasoning-provider-policy.v1","policy_id":"round655-fresh-structured-scene-recompute-or-abstain","round_655_gate8_evidence_identity":G8_ID,"round_655_gate8_selection_receipt_id":G8_RECEIPT,"required_entity_types":TYPES,"freshness":{"previous_sequence":201,"required_sequence":202,"previous_source_time_ns":1020000000,"minimum_source_time_ns":1020000001,"all_active_entities_require_fresh_provenance":True},"geometry":{"robot_reach_radius_m":.8,"body_swept_half_width_m":.25,"ray_box_all_endpoint_corners":True},"recompute":{"scene_graph":True,"remaining_relations":True,"all_five_affordance_dispositions":True,"eligibility":True,"selection_or_abstention":True,"stale_selection_reuse_forbidden":True},"mandatory_abstention":["unknown_geometry","unresolved_identity","missing_capability","stale_observation","incomplete_reachable_scene","constraint_failure","insufficient_selection_margin","resource_budget_exhausted"],"failure_policy":{"duplicate_identity":"refuse","type_or_property_change":"refuse","missing_fresh_provenance":"refuse","nonmonotone_sequence_or_time":"refuse","unaccounted_entity":"refuse","raw_modality_field":"refuse","nonfinite_interval":"refuse"},"claim_policy":{"dynamic_recompute_is_not_raw_perception":True,"abstention_is_not_proposal":True,"proposal_is_not_dispatch":True,"bounded_fixture_only":True}}
def _id(v:dict[str,Any])->str:return hashlib.sha256(canonical(v)).hexdigest()
def _finite(v:Any)->bool:
 if isinstance(v,bool) or v is None or isinstance(v,str):return True
 if isinstance(v,(int,float)):return math.isfinite(float(v))
 if isinstance(v,list):return all(_finite(x) for x in v)
 if isinstance(v,dict):return all(_finite(x) for x in v.values())
 return False
def _corners(p):return list(itertools.product(*p))
def _inner(o):return [[p[1]-h,p[0]+h] for p,h in zip(o["position_intervals_m"],o["half_extent_m"])]
def _segment_box(a,b,box):
 lo=0.;hi=1.
 for i in range(3):
  d=b[i]-a[i]
  if abs(d)<1e-15:
   if not box[i][0]<=a[i]<=box[i][1]:return False
  else:
   x=sorted(((box[i][0]-a[i])/d,(box[i][1]-a[i])/d));lo=max(lo,x[0]);hi=min(hi,x[1])
   if lo>hi:return False
 return True
def compile_dynamic_environment_reasoning(gate8_evidence_path:Path,selection_path:Path,base_scene_path:Path,policy_path:Path,request_path:Path)->dict[str,Any]:
 ev=_verified(gate8_evidence_path,"worldmodel.round655.robust-scene-action-selection-evidence.v1","evidence_identity",G8_ID,{"gate":8,"status":"pass","checks_passed":16})
 selection=_verified(selection_path,"worldmodel.robust-scene-action-selection.v1","robust_scene_action_selection_receipt_id",G8_RECEIPT,{"status":"robust_scene_action_selected","selected_action_family":"grasp"})
 base=_load(base_scene_path);u=dict(base);br=u.pop("persistent_uncertain_scene_graph_receipt_id",None)
 if br!=BASE_RECEIPT or br!=hashlib.sha256(canonical(u)).hexdigest():raise DynamicEnvironmentReasoningProviderError("base scene differs")
 q=_load(policy_path)
 if q!=_policy():raise DynamicEnvironmentReasoningProviderError("provider policy differs")
 req=_load(request_path)
 if req.get("schema")!="worldmodel.dynamic-environment-reasoning-request.v1" or req.get("previous_scene_receipt_id")!=BASE_RECEIPT or req.get("state_sequence")!=q["freshness"]["required_sequence"] or req.get("source_time_ns",0)<q["freshness"]["minimum_source_time_ns"] or req.get("goal")!={"name":"acquire_cube_attachment","target_id":"cube"} or not _finite(req):raise DynamicEnvironmentReasoningProviderError("dynamic request differs")
 if any(k in json.dumps(req).lower() for k in ('"image"','"video"','"pixels"')):raise DynamicEnvironmentReasoningProviderError("raw modality field forbidden")
 obs=req.get("observations");missing=req.get("missingness")
 if not isinstance(obs,list) or not isinstance(missing,list):raise DynamicEnvironmentReasoningProviderError("observations differ")
 ids=[x.get("id") for x in obs]+[x.get("id") for x in missing]
 if len(ids)!=6 or len(set(ids))!=6 or set(ids)!={"robot","cube","table","barrier","door","person"}:raise DynamicEnvironmentReasoningProviderError("identity accounting differs")
 old={x["entity_id"]:x for x in base["head"]["nodes"]};nodes=[]
 for o in obs:
  prior=old.get(o["id"]);required=("type","position_intervals_m","velocity_intervals_m_s","orientation_xyzw","half_extent_m","physical","provenance")
  if prior is None or any(k not in o for k in required) or o["type"]!=prior["state"]["type"] or o["half_extent_m"]!=prior["state"]["half_extent_m"] or o["physical"]!=prior["state"]["physical"] or o["provenance"].get("source_time_ns")!=req["source_time_ns"] or set(o["provenance"])!={"provider_id","observation_receipt","calibration_receipt","source_frame","source_time_ns"}:raise DynamicEnvironmentReasoningProviderError("fresh observation differs")
  if o["id"]=="robot" and o.get("capability_receipt")!=prior["state"].get("capability_receipt"):raise DynamicEnvironmentReasoningProviderError("capability differs")
  if o["id"]=="door" and o.get("articulation")!=prior["state"].get("articulation"):raise DynamicEnvironmentReasoningProviderError("articulation differs")
  for key in ("position_intervals_m","velocity_intervals_m_s"):
   if len(o[key])!=3 or any(len(v)!=2 or v[0]>v[1] for v in o[key]):raise DynamicEnvironmentReasoningProviderError("interval differs")
  state={k:copy.deepcopy(v) for k,v in o.items() if k not in ("provenance",)};node={"entity_id":o["id"],"lifecycle":"observed","state":state,"provenance":o["provenance"],"estimate_model":None};node["node_identity"]=_id(node);nodes.append(node)
 for m in missing:
  if m!={"id":"cube","type":"rigid_object","status":"deleted","reason":"explicit_upstream_deletion","source_time_ns":req["source_time_ns"]}:raise DynamicEnvironmentReasoningProviderError("missingness differs")
  node={"entity_id":"cube","lifecycle":"deleted","state":None,"provenance":None,"estimate_model":None,"deletion":{"reason":m["reason"],"source_time_ns":m["source_time_ns"]}};node["node_identity"]=_id(node);nodes.append(node)
 nodes.sort(key=lambda x:x["entity_id"]);active={x["entity_id"]:x["state"] for x in nodes if x["state"] is not None};scene_head={"state_sequence":req["state_sequence"],"source_time_ns":req["source_time_ns"],"nodes":nodes};scene_head["scene_state_identity"]=_id(scene_head)
 pairs=list(itertools.product(_corners(active["robot"]["position_intervals_m"]),_corners(active["person"]["position_intervals_m"])));hits=[_segment_box(a,b,_inner(active["barrier"])) for a,b in pairs];handle=[[p[0]+d,p[1]+d] for p,d in zip(active["door"]["position_intervals_m"],[-.35,0,0])];dist=[math.dist(a,b) for a,b in itertools.product(_corners(active["robot"]["position_intervals_m"]),_corners(handle))]
 relations=[{"relation":"blocks","source_id":"barrier","target_id":"robot->person","verdict":"certified_true" if all(hits) else "unresolved","endpoint_pair_count":len(hits)},{"relation":"occludes","source_id":"barrier","target_id":"robot->person","verdict":"certified_true" if all(hits) else "unresolved","endpoint_pair_count":len(hits)},{"relation":"reachable_from","source_id":"door_handle","target_id":"robot","verdict":"certified_true" if max(dist)<=q["geometry"]["robot_reach_radius_m"] else "certified_false","distance_interval_m":[min(dist),max(dist)]}]
 dispositions={"push":{"disposition":"unavailable","reason":"unknown_geometry"},"grasp":{"disposition":"unavailable","reason":"unknown_geometry"},"place":{"disposition":"context_ineligible","reason":"unresolved_identity"},"traverse":{"disposition":"constraint_invalid","reason":"constraint_failure"} if all(hits) else {"disposition":"goal_ineligible","reason":"goal_irrelevant"},"open":{"disposition":"constraint_invalid","reason":"constraint_failure"} if max(dist)>q["geometry"]["robot_reach_radius_m"] else {"disposition":"goal_ineligible","reason":"goal_irrelevant"}};eligible=[k for k,v in dispositions.items() if v["disposition"]=="evaluated"]
 out={"schema":"worldmodel.dynamic-environment-reasoning-result.v1","status":"fresh_scene_recomputed_and_abstained","round_655_gate8_evidence_identity":ev["evidence_identity"],"invalidated_selection_receipt_id":selection["robust_scene_action_selection_receipt_id"],"invalidated_selected_action_family":selection["selected_action_family"],"previous_scene_state_identity":base["head"]["scene_state_identity"],"fresh_scene":scene_head,"active_entity_count":len(active),"deleted_entity_count":1,"ordered_relation_candidate_slot_count":len(active)*(len(active)-1)*8,"remaining_relation_certificates":relations,"affordance_dispositions":dispositions,"eligible_candidate_count":len(eligible),"selected_action_family":None,"abstention_reason":"unknown_geometry","stale_selection_reused":False,"dynamic_recompute_executed":True,"proposal_emitted":False,"raw_perception_executed":False,"repository_fixture_only":True,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"independent_safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};out["dynamic_environment_reasoning_receipt_id"]=_id(out);return out
