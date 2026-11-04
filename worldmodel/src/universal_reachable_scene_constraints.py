from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Any
from src.nonlocal_tetrahedral_chain_contract import canonical
G6_ID="4f2bdbebd27f27c84efcc124652f5c0fb251b38b601f851fcf84fef427d84c80";G6_RECEIPT="04d24c82ee51363e3efa354de905f930568576f551cf1c6211d4b5d7896ba976";G4_RECEIPT="4c79e6d5084ee3c30a47518e252ba4b9921ba948f590d1ab68453d6a8aa633c1"
FAMILIES=["collision","support","stability","contact","capability"];FORBIDDEN=[["robot","barrier"],["robot","door"],["robot","person"],["cube","barrier"],["cube","door"],["cube","person"]]
class UniversalReachableSceneConstraintsError(ValueError):pass
def _load(p:Path)->dict[str,Any]:
 v=json.loads(p.read_text())
 if not isinstance(v,dict):raise UniversalReachableSceneConstraintsError("JSON root differs")
 return v
def _verified(p:Path,schema:str,key:str,identity:str,req:dict[str,Any])->dict[str,Any]:
 v=_load(p);u=dict(v);stored=u.pop(key,None)
 if v.get("schema")!=schema or stored!=identity or stored!=hashlib.sha256(canonical(u)).hexdigest() or any(v.get(k)!=x for k,x in req.items()) or v.get("physical_execution_authorized") is not False:raise UniversalReachableSceneConstraintsError("upstream evidence differs")
 return v
def _expected()->dict[str,Any]:
 return {"schema":"worldmodel.universal-reachable-scene-constraint-policy.v1","policy_id":"round655-five-families-over-all-slices-and-tubes","round_655_gate6_evidence_identity":G6_ID,"round_655_gate6_reachable_scene_receipt_id":G6_RECEIPT,"round_655_gate4_affordance_receipt_id":G4_RECEIPT,"constraint_families":FAMILIES,"forbidden_collision_pairs":FORBIDDEN,"allowed_or_structural_pairs":[["cube","robot"],["cube","table"],["robot","table"],["barrier","table"],["barrier","door"]],"geometry":{"contact_gap_tolerance_m":.0020000001,"strict_forbidden_pair_clearance_m":0.,"support_uses_inner_table_outer_cube":True,"tube_hull_must_pass":True},"universality":{"all_three_scenes":True,"all_fifteen_slices":True,"all_twelve_tubes":True,"five_family_verdicts_per_domain":True,"six_collision_pair_checks_per_domain":True,"unresolved_is_failure":True},"expected_counts":{"domain_count":27,"family_verdict_count":135,"collision_pair_check_count":162,"pass_count":135,"fail_count":0,"unresolved_count":0},"failure_policy":{"missing_domain":"refuse","missing_family":"refuse","forbidden_collision":"fail","unsupported_required_contact":"fail","unstable_support":"fail","contact_geometry_mismatch":"fail","capability_mismatch":"fail","unresolved":"fail"},"claim_policy":{"constraint_pass_is_not_independent_safety_approval":True,"constraint_pass_is_not_action_selection":True,"constraint_pass_is_not_dispatch":True,"bounded_fixture_only":True}}
def _id(v:dict[str,Any])->str:return hashlib.sha256(canonical(v)).hexdigest()
def _aabb(position:list[list[float]],half:list[float])->list[list[float]]:return [[p[0]-h,p[1]+h] for p,h in zip(position,half)]
def _inner(position:list[list[float]],half:list[float])->list[list[float]]:return [[p[1]-h,p[0]+h] for p,h in zip(position,half)]
def _clearance(a:list[list[float]],b:list[list[float]])->float:return max(max(b[i][0]-a[i][1],a[i][0]-b[i][1],0.) for i in range(3))
def compile_universal_reachable_scene_constraints(gate6_evidence_path:Path,reachable_path:Path,affordance_path:Path,scene_path:Path,policy_path:Path)->dict[str,Any]:
 ev=_verified(gate6_evidence_path,"worldmodel.round655.joint-continuous-reachable-scenes-evidence.v1","evidence_identity",G6_ID,{"gate":6,"status":"pass","checks_passed":16})
 reach=_verified(reachable_path,"worldmodel.joint-continuous-reachable-scene-set.v1","joint_continuous_reachable_scene_receipt_id",G6_RECEIPT,{"status":"three_complete_joint_reachable_scenes","all_reachable_scenes_complete":True})
 aff=_load(affordance_path);u=dict(aff);ar=u.pop("capability_conditioned_affordance_receipt_id",None)
 if ar!=G4_RECEIPT or ar!=hashlib.sha256(canonical(u)).hexdigest() or aff.get("status")!="five_affordance_families_certified" or aff.get("physical_execution_authorized") is not False:raise UniversalReachableSceneConstraintsError("affordance evidence differs")
 scene=_load(scene_path);u=dict(scene);sr=u.pop("persistent_uncertain_scene_graph_receipt_id",None)
 if sr!=hashlib.sha256(canonical(u)).hexdigest() or scene.get("head",{}).get("scene_state_identity")!=reach["scene_state_identity"] or scene.get("physical_execution_authorized") is not False:raise UniversalReachableSceneConstraintsError("scene lineage differs")
 q=_load(policy_path)
 if q!=_expected():raise UniversalReachableSceneConstraintsError("constraint policy differs")
 half={x["entity_id"]:x["state"]["half_extent_m"] for x in scene["head"]["nodes"]};caps={x["action_family"]:x for x in aff["affordance_certificates"]};domains=[]
 def evaluate(family:str,domain_id:str,kind:str,time_value:Any,positions:dict[str,list[list[float]]],relations:dict[str,bool],source_identity:str)->dict[str,Any]:
  boxes={k:_aabb(v,half[k]) for k,v in positions.items()};inner_table=_inner(positions["table"],half["table"]);cube=boxes["cube"]
  pair_checks=[]
  for a,b in FORBIDDEN:
   clearance=_clearance(boxes[a],boxes[b]);row={"pair":[a,b],"minimum_axis_clearance_m":clearance,"verdict":"pass" if clearance>q["geometry"]["strict_forbidden_pair_clearance_m"] else "fail"};row["pair_check_identity"]=_id(row);pair_checks.append(row)
  cube_bottom=[positions["cube"][2][0]-half["cube"][2],positions["cube"][2][1]-half["cube"][2]];table_top=[positions["table"][2][0]+half["table"][2],positions["table"][2][1]+half["table"][2]];gap=[cube_bottom[0]-table_top[1],cube_bottom[1]-table_top[0]];margins=[inner_table[i][1]-cube[i][1] for i in (0,1)]+[cube[i][0]-inner_table[i][0] for i in (0,1)];support_required=relations["cube_supported_by_table"];contact_required=relations["cube_contacts_table"]
  support_ok=(not support_required) or (max(map(abs,gap))<=q["geometry"]["contact_gap_tolerance_m"] and min(margins)>=0);stability_ok=(not support_required) or min(margins)>=0;contact_ok=(not contact_required) or (gap[0]<=q["geometry"]["contact_gap_tolerance_m"] and gap[1]>=-q["geometry"]["contact_gap_tolerance_m"] and min(margins)>=0);cap=caps[family]
  if family=="push":cap_ok=cap["validity"]=="valid" and cap["required_capability"]["maximum_push_force_n"]>=cap["causal_evidence"]["resistance_force_interval_n"][1] and min(cap["physical_evidence"]["free_motion_or_blocking"]["post_motion_clearance_interval_m"])>q["geometry"]["contact_gap_tolerance_m"]
  elif family=="grasp":cap_ok=cap["validity"]=="valid" and cap["required_capability"]["maximum_gripper_aperture_m"]>=cap["causal_evidence"]["object_width_m"] and cap["required_capability"]["maximum_payload_kg"]>=cap["physical_evidence"]["payload_capability"]["object_mass_kg"] and cap["physical_evidence"]["collision_clearance"]["minimum_obstacle_clearance_m"]>q["geometry"]["contact_gap_tolerance_m"]
  else:cap_ok=cap["validity"]=="valid" and cap["required_capability"]["release_supported"] and max(map(abs,cap["physical_evidence"]["support_geometry"]["prospective_vertical_gap_interval_m"]))<=q["geometry"]["contact_gap_tolerance_m"] and cap["physical_evidence"]["release_clearance"]["minimum_obstacle_clearance_m"]>q["geometry"]["contact_gap_tolerance_m"]
  values={"collision":(all(x["verdict"]=="pass" for x in pair_checks),{"pair_checks":pair_checks}),"support":(support_ok,{"required":support_required,"vertical_gap_interval_m":gap}),"stability":(stability_ok,{"required":support_required,"projected_margin_intervals_m":margins}),"contact":(contact_ok,{"required":contact_required,"vertical_gap_interval_m":gap,"projected_overlap_margins_m":margins}),"capability":(cap_ok,{"capability_receipt":cap["required_capability"]["receipt"],"affordance_certificate_identity":cap["affordance_certificate_identity"]})}
  verdicts=[]
  for name in FAMILIES:
   ok,witness=values[name];v={"constraint_family":name,"verdict":"pass" if ok else "fail","witness":witness};v["constraint_verdict_identity"]=_id(v);verdicts.append(v)
  row={"domain_id":domain_id,"domain_kind":kind,"time":time_value,"action_family":family,"source_identity":source_identity,"constraint_verdicts":verdicts,"all_five_pass":all(x["verdict"]=="pass" for x in verdicts)};row["domain_constraint_identity"]=_id(row);return row
 for rs in reach["reachable_scenes"]:
  family=rs["action_family"]
  for i,s in enumerate(rs["time_slices"]):domains.append(evaluate(family,f"{family}:slice:{i}","slice",s["time_s"],{x["entity_id"]:x["position_intervals_m"] for x in s["entities"]},s["relations"],s["slice_identity"]))
  for i,t in enumerate(rs["tube_segments"]):
   left=rs["time_slices"][i]["relations"];right=rs["time_slices"][i+1]["relations"];relations={k:left[k] or right[k] for k in left};domains.append(evaluate(family,f"{family}:tube:{i}","tube",t["time_interval_s"],t["entity_position_hulls_m"],relations,t["tube_identity"]))
 family_verdicts=[v for d in domains for v in d["constraint_verdicts"]];pair_checks=[p for d in domains for p in d["constraint_verdicts"][0]["witness"]["pair_checks"]];counts={"domain_count":len(domains),"family_verdict_count":len(family_verdicts),"collision_pair_check_count":len(pair_checks),"pass_count":sum(x["verdict"]=="pass" for x in family_verdicts),"fail_count":sum(x["verdict"]=="fail" for x in family_verdicts),"unresolved_count":sum(x["verdict"]=="unresolved" for x in family_verdicts)};complete=counts==q["expected_counts"] and all(x["all_five_pass"] for x in domains)
 out={"schema":"worldmodel.universal-reachable-scene-constraint-verdict-set.v1","status":"all_five_constraints_pass_all_twenty_seven_domains" if complete else "constraint_failure","round_655_gate6_evidence_identity":ev["evidence_identity"],"round_655_gate6_reachable_scene_receipt_id":reach["joint_continuous_reachable_scene_receipt_id"],"round_655_gate4_affordance_receipt_id":aff["capability_conditioned_affordance_receipt_id"],"scene_state_identity":reach["scene_state_identity"],"policy_id":q["policy_id"],"domains":domains,"counts":counts,"all_universal_constraints_pass":complete,"constraint_evaluation_executed":True,"independent_safety_approval_received":False,"action_selection_executed":False,"proposal_emitted":False,"repository_fixture_only":True,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};out["universal_reachable_scene_constraint_receipt_id"]=_id(out);return out
