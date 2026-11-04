from __future__ import annotations
import hashlib,itertools,json,math
from pathlib import Path
from typing import Any
from src.nonlocal_tetrahedral_chain_contract import canonical
G2_ID="138da9e09315b874a03a8dc5fbb410d37b31512bd6409a230cf2c7409e2129b3";G2_RECEIPT="a727fa3f9abf3d7c095d13f4659fbb754fd6317cf972ba62c8a75df9bf52142b"
RELATIONS=["supports","contacts","contains","blocks","reachable_from","occludes","attached_to","depends_on"]
class PhysicsGroundedSceneRelationsError(ValueError):pass
def _load(p:Path)->dict[str,Any]:
 v=json.loads(p.read_text())
 if not isinstance(v,dict):raise PhysicsGroundedSceneRelationsError("JSON root differs")
 return v
def _evidence(p):
 v=_load(p);u=dict(v);stored=u.pop("evidence_identity",None)
 if v.get("schema")!="worldmodel.round655.persistent-uncertain-scene-graph-evidence.v1" or v.get("gate")!=2 or v.get("status")!="pass" or v.get("checks_passed")!=16 or stored!=G2_ID or stored!=hashlib.sha256(canonical(u)).hexdigest() or v.get("physical_execution_authorized") is not False:raise PhysicsGroundedSceneRelationsError("Gate 2 evidence differs")
 return v
def _artifact(p):
 v=_load(p);u=dict(v);stored=u.pop("persistent_uncertain_scene_graph_receipt_id",None)
 if v.get("schema")!="worldmodel.persistent-uncertain-scene-graph.v1" or stored!=G2_RECEIPT or stored!=hashlib.sha256(canonical(u)).hexdigest() or not v.get("scene_graph_constructed") or v.get("physical_execution_authorized") is not False:raise PhysicsGroundedSceneRelationsError("scene graph artifact differs")
 return v
def _expected():return {"schema":"worldmodel.physics-grounded-scene-relation-policy.v1","policy_id":"round655-eight-relation-interval-certificates","round_655_gate2_evidence_identity":G2_ID,"round_655_gate2_scene_graph_receipt_id":G2_RECEIPT,"geometry":{"contact_gap_tolerance_m":.0020000001,"support_max_normal_relative_velocity_m_s":1e-12,"robot_reach_radius_m":.8,"ray_box_method":"all_endpoint_corners_intersect_obstacle_core","aabb_uncertainty_method":"outer_for_required_containment_inner_for_robust_intersection"},"physics":{"gravity_interval_m_s2":[9.8,9.82],"support_requires_projected_center_stability":True,"dependency_requires_removal_counterfactual":True},"queries":[{"relation":"supports","source_id":"table","target_id":"cube","expected_verdict":"certified_true"},{"relation":"contacts","source_id":"table","target_id":"cube","expected_verdict":"certified_true"},{"relation":"contains","source_id":"table","target_id":"cube","expected_verdict":"certified_false"},{"relation":"blocks","source_id":"barrier","target_id":"robot->person","expected_verdict":"certified_true"},{"relation":"reachable_from","source_id":"cube","target_id":"robot","expected_verdict":"certified_true"},{"relation":"occludes","source_id":"barrier","target_id":"robot->person","expected_verdict":"certified_true"},{"relation":"attached_to","source_id":"cube","target_id":"robot","expected_verdict":"certified_false"},{"relation":"depends_on","source_id":"cube","target_id":"table","expected_verdict":"certified_true"}],"completeness":{"one_certificate_per_query":True,"all_interval_endpoints_required":True,"estimated_entities_retain_estimate_status":True,"unresolved_is_not_false":True},"failure_policy":{"missing_entity_or_geometry":"refuse","stale_or_mismatched_scene":"refuse","incomplete_endpoint_proof":"unresolved","nonfinite_math":"refuse"},"claim_policy":{"relation_certificate_is_not_affordance":True,"relation_certificate_is_not_action_selection":True,"proposal_is_not_dispatch":True,"bounded_fixture_only":True}}
def _outer(node):
 s=node["state"];return [[p[0]-e,p[1]+e] for p,e in zip(s["position_intervals_m"],s["half_extent_m"])]
def _inner(node):
 s=node["state"];return [[p[1]-e,p[0]+e] for p,e in zip(s["position_intervals_m"],s["half_extent_m"])]
def _corners(pos):return list(itertools.product(*pos))
def _segment_box(a,b,box):
 lo=0.;hi=1.
 for i in range(3):
  d=b[i]-a[i]
  if abs(d)<1e-15:
   if a[i]<box[i][0] or a[i]>box[i][1]:return False
  else:
   x=(box[i][0]-a[i])/d;y=(box[i][1]-a[i])/d;l=min(x,y);h=max(x,y);lo=max(lo,l);hi=min(hi,h)
   if lo>hi:return False
 return True
def compile_physics_grounded_scene_relations(gate2_path:Path,scene_path:Path,policy_path:Path)->dict[str,Any]:
 ev=_evidence(gate2_path);scene=_artifact(scene_path);q=_load(policy_path)
 if q!=_expected():raise PhysicsGroundedSceneRelationsError("relation policy differs")
 if scene.get("head",{}).get("scene_state_identity")!=ev.get("scene_state_identity") or scene.get("ordered_relation_candidate_slot_count")!=240:raise PhysicsGroundedSceneRelationsError("scene lineage differs")
 nodes={x["entity_id"]:x for x in scene["head"]["nodes"]}
 if set(nodes)!={"robot","cube","table","barrier","door","person"} or any(x["state"] is None for x in nodes.values()):raise PhysicsGroundedSceneRelationsError("required scene differs")
 outer={k:_outer(v) for k,v in nodes.items()};inner={k:_inner(v) for k,v in nodes.items()};records=[];support=None
 table=nodes["table"];cube=nodes["cube"]
 # A support gap is the interval between two uncertain *surfaces*, not the
 # difference between the objects' complete outer AABBs.  Preserve the shared
 # centre uncertainty while translating each centre interval by its fixed
 # half-extent: cube bottom minus table top.
 cube_z=cube["state"]["position_intervals_m"][2];table_z=table["state"]["position_intervals_m"][2]
 cube_hz=cube["state"]["half_extent_m"][2];table_hz=table["state"]["half_extent_m"][2]
 cube_bottom=[cube_z[0]-cube_hz,cube_z[1]-cube_hz];table_top=[table_z[0]+table_hz,table_z[1]+table_hz]
 gap=[cube_bottom[0]-table_top[1],cube_bottom[1]-table_top[0]]
 xy_margin=[inner["table"][i][1]-outer["cube"][i][1] for i in (0,1)]+[outer["cube"][i][0]-inner["table"][i][0] for i in (0,1)];relative_vz=[cube["state"]["velocity_intervals_m_s"][2][0]-table["state"]["velocity_intervals_m_s"][2][1],cube["state"]["velocity_intervals_m_s"][2][1]-table["state"]["velocity_intervals_m_s"][2][0]];load=[cube["state"]["physical"]["mass_kg"]*x for x in q["physics"]["gravity_interval_m_s2"]];support_ok=max(abs(x) for x in gap)<=q["geometry"]["contact_gap_tolerance_m"] and min(xy_margin)>=0 and max(abs(x) for x in relative_vz)<=q["geometry"]["support_max_normal_relative_velocity_m_s"]
 def add(rel,src,tgt,verdict,method,witness):
  row={"relation":rel,"source_id":src,"target_id":tgt,"verdict":verdict,"method":method,"witness":witness,"source_lifecycle":nodes[src]["lifecycle"] if src in nodes else None,"target_lifecycle":nodes[tgt]["lifecycle"] if tgt in nodes else None};row["relation_certificate_identity"]=hashlib.sha256(canonical(row)).hexdigest();records.append(row);return row
 support=add("supports","table","cube","certified_true" if support_ok else "unresolved","interval_contact_stability_and_load",{"vertical_gap_interval_m":gap,"projected_stability_margins_m":xy_margin,"normal_relative_velocity_interval_m_s":relative_vz,"gravity_load_interval_n":load})
 add("contacts","table","cube","certified_true" if max(abs(x) for x in gap)<=q["geometry"]["contact_gap_tolerance_m"] and min(xy_margin)>=0 else "unresolved","closed_aabb_contact",{"vertical_gap_interval_m":gap,"projected_overlap_margins_m":xy_margin})
 contains=all(outer["table"][i][0]<=outer["cube"][i][0] and outer["cube"][i][1]<=outer["table"][i][1] for i in range(3));z_witness=outer["cube"][2][1]-outer["table"][2][1];add("contains","table","cube","certified_true" if contains else "certified_false","outer_volume_containment",{"cube_above_table_outer_max_z_m":z_witness,"all_axes_contained":contains})
 pairs=list(itertools.product(_corners(nodes["robot"]["state"]["position_intervals_m"]),_corners(nodes["person"]["state"]["position_intervals_m"])));hits=[_segment_box(a,b,inner["barrier"]) for a,b in pairs];ray_w={"endpoint_pair_count":len(pairs),"all_endpoint_segments_intersect_obstacle_core":all(hits),"obstacle_core_aabb_m":inner["barrier"]};add("blocks","barrier","robot->person","certified_true" if all(hits) else "unresolved","robust_all_corner_segment_aabb",ray_w);add("occludes","barrier","robot->person","certified_true" if all(hits) else "unresolved","robust_line_of_sight_occlusion",ray_w)
 dists=[math.dist(a,b) for a,b in itertools.product(_corners(nodes["robot"]["state"]["position_intervals_m"]),_corners(nodes["cube"]["state"]["position_intervals_m"]))];reach=max(dists)<=q["geometry"]["robot_reach_radius_m"];add("reachable_from","cube","robot","certified_true" if reach else "certified_false", "all_corner_center_distance",{"distance_interval_m":[min(dists),max(dists)],"reach_radius_m":q["geometry"]["robot_reach_radius_m"],"capability_receipt":nodes["robot"]["state"]["capability_receipt"]})
 sep=max(max(outer["cube"][i][0]-outer["robot"][i][1],outer["robot"][i][0]-outer["cube"][i][1],0.) for i in range(3));add("attached_to","cube","robot","certified_false" if sep>0 else "unresolved","positive_aabb_separation_and_no_attachment_receipt",{"minimum_axis_separation_m":sep,"attachment_receipt":None})
 removal_acc=[-q["physics"]["gravity_interval_m_s2"][1],-q["physics"]["gravity_interval_m_s2"][0]];depends=support["verdict"]=="certified_true" and removal_acc[1]<0;add("depends_on","cube","table","certified_true" if depends else "unresolved","support_removal_gravity_counterfactual",{"factual_vertical_acceleration_interval_m_s2":[0.,0.],"remove_table_vertical_acceleration_interval_m_s2":removal_acc,"support_certificate_identity":support["relation_certificate_identity"]})
 order={x["relation"]:x for x in records};records=[order[x["relation"]] for x in q["queries"]]
 expected={x["relation"]:x["expected_verdict"] for x in q["queries"]};complete=len(records)==8 and all(x["verdict"]==expected[x["relation"]] for x in records)
 out={"schema":"worldmodel.physics-grounded-scene-relation-certificate-set.v1","status":"all_eight_relation_queries_certified" if complete else "unresolved","round_655_gate2_evidence_identity":ev["evidence_identity"],"round_655_gate2_scene_graph_receipt_id":scene["persistent_uncertain_scene_graph_receipt_id"],"scene_state_identity":scene["head"]["scene_state_identity"],"policy_id":q["policy_id"],"relation_certificate_count":len(records),"relation_certificates":records,"certified_true_count":sum(x["verdict"]=="certified_true" for x in records),"certified_false_count":sum(x["verdict"]=="certified_false" for x in records),"unresolved_count":sum(x["verdict"]=="unresolved" for x in records),"all_queries_complete":complete,"estimated_entity_status_preserved":nodes["person"]["lifecycle"]=="occluded_estimate","relation_certification_executed":True,"affordance_inference_executed":False,"joint_scene_reachability_executed":False,"proposal_emitted":False,"repository_fixture_only":True,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};out["physics_grounded_scene_relation_receipt_id"]=hashlib.sha256(canonical(out)).hexdigest();return out
