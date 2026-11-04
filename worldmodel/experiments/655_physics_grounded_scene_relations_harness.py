from __future__ import annotations
import copy,hashlib,itertools,json,math,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.physics_grounded_scene_relations import PhysicsGroundedSceneRelationsError,compile_physics_grounded_scene_relations
from src.nonlocal_tetrahedral_chain_contract import canonical
G2=ROOT/"data/round-655-persistent-uncertain-scene-graph-evidence.json";SCENE=ROOT/"data/round-655-persistent-uncertain-scene-graph.json";POL=ROOT/"specs/round655_gate3_physics_grounded_scene_relation_policy.json"
def build(g2=G2,scene=SCENE,pol=POL):return compile_physics_grounded_scene_relations(g2,scene,pol)
def segment_box(a,b,box):
 lo=0.;hi=1.
 for i in range(3):
  d=b[i]-a[i]
  if abs(d)<1e-15:
   if not box[i][0]<=a[i]<=box[i][1]:return False
  else:
   u=sorted(((box[i][0]-a[i])/d,(box[i][1]-a[i])/d));lo=max(lo,u[0]);hi=min(hi,u[1])
   if lo>hi:return False
 return True
def main()->int:
 inputs=(G2,SCENE,POL);before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs};r=build();checks=[]
 def ck(name,value):checks.append({"name":name,"passed":bool(value)})
 cert={x["relation"]:x for x in r["relation_certificates"]}
 ck("gate2_evidence_and_scene_receipts_are_self_verified",r["round_655_gate2_evidence_identity"]=="138da9e09315b874a03a8dc5fbb410d37b31512bd6409a230cf2c7409e2129b3" and r["round_655_gate2_scene_graph_receipt_id"]=="a727fa3f9abf3d7c095d13f4659fbb754fd6317cf972ba62c8a75df9bf52142b")
 ck("all_eight_frozen_queries_are_complete",r["status"]=="all_eight_relation_queries_certified" and r["relation_certificate_count"]==8 and r["all_queries_complete"])
 ck("six_true_two_false_and_zero_unresolved_are_preserved",r["certified_true_count"]==6 and r["certified_false_count"]==2 and r["unresolved_count"]==0)
 support=cert["supports"];ck("support_uses_surface_gap_stability_velocity_and_load_intervals",support["verdict"]=="certified_true" and max(map(abs,support["witness"]["vertical_gap_interval_m"]))<=.0020000001 and min(support["witness"]["projected_stability_margins_m"])>=0 and support["witness"]["normal_relative_velocity_interval_m_s"]==[0,0] and support["witness"]["gravity_load_interval_n"]==[11.76,11.784])
 ck("contact_is_certified_from_closed_surface_gap_and_projection",cert["contacts"]["verdict"]=="certified_true" and cert["contacts"]["witness"]["vertical_gap_interval_m"]==support["witness"]["vertical_gap_interval_m"])
 ck("noncontainment_has_positive_vertical_counterexample",cert["contains"]["verdict"]=="certified_false" and cert["contains"]["witness"]["cube_above_table_outer_max_z_m"]>0 and not cert["contains"]["witness"]["all_axes_contained"])
 scene=json.loads(SCENE.read_text());nodes={x["entity_id"]:x for x in scene["head"]["nodes"]};corn=lambda p:list(itertools.product(*p));box=cert["blocks"]["witness"]["obstacle_core_aabb_m"];pairs=list(itertools.product(corn(nodes["robot"]["state"]["position_intervals_m"]),corn(nodes["person"]["state"]["position_intervals_m"])))
 ck("blocking_recomputes_all_64_uncertain_endpoint_segments",cert["blocks"]["verdict"]=="certified_true" and len(pairs)==64 and all(segment_box(a,b,box) for a,b in pairs))
 reach=cert["reachable_from"];d=[math.dist(a,b) for a,b in itertools.product(corn(nodes["robot"]["state"]["position_intervals_m"]),corn(nodes["cube"]["state"]["position_intervals_m"]))];ck("reachability_bounds_every_endpoint_and_binds_capability",reach["verdict"]=="certified_true" and reach["witness"]["distance_interval_m"]==[min(d),max(d)] and max(d)<=reach["witness"]["reach_radius_m"]==.8 and reach["witness"]["capability_receipt"]=="robot-cap-655")
 ck("occlusion_reuses_the_complete_robust_line_of_sight_proof",cert["occludes"]["verdict"]=="certified_true" and cert["occludes"]["witness"]==cert["blocks"]["witness"])
 ck("nonattachment_requires_positive_separation_and_absent_receipt",cert["attached_to"]["verdict"]=="certified_false" and cert["attached_to"]["witness"]["minimum_axis_separation_m"]>0 and cert["attached_to"]["witness"]["attachment_receipt"] is None)
 dep=cert["depends_on"];ck("dependency_is_a_support_removal_gravity_counterfactual",dep["verdict"]=="certified_true" and dep["witness"]["factual_vertical_acceleration_interval_m_s2"]==[0.,0.] and dep["witness"]["remove_table_vertical_acceleration_interval_m_s2"]==[-9.82,-9.8] and dep["witness"]["support_certificate_identity"]==support["relation_certificate_identity"])
 ck("estimated_person_status_survives_relation_certification",r["estimated_entity_status_preserved"] and cert["blocks"]["source_lifecycle"]=="observed")
 ck("certificate_and_set_identities_are_canonical",all(x["relation_certificate_identity"]==hashlib.sha256(canonical({k:v for k,v in x.items() if k!="relation_certificate_identity"})).hexdigest() for x in r["relation_certificates"]) and r["physics_grounded_scene_relation_receipt_id"]==hashlib.sha256(canonical({k:v for k,v in r.items() if k!="physics_grounded_scene_relation_receipt_id"})).hexdigest())
 with tempfile.TemporaryDirectory(prefix="wm655-g3-") as t:
  td=Path(t);out=td/"nested/result.json";run=subprocess.run([sys.executable,str(ROOT/"build_physics_grounded_scene_relations.py"),"--gate2",str(G2),"--scene",str(SCENE),"--policy",str(POL),"--output",str(out)],cwd=ROOT,capture_output=True,text=True,timeout=60);cli=json.loads(out.read_text()) if out.is_file() else {};ck("cli_is_deterministic_and_inputs_are_immutable",run.returncode==0 and cli.get("physics_grounded_scene_relation_receipt_id")==r["physics_grounded_scene_relation_receipt_id"]==build()["physics_grounded_scene_relation_receipt_id"] and before=={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs})
  base=json.loads(SCENE.read_text());refused=[]
  for i,mut in enumerate((lambda z:z["head"]["nodes"][1]["state"]["position_intervals_m"][2].__setitem__(0,-10),lambda z:z["head"].__setitem__("scene_state_identity","stale"),lambda z:z["head"]["nodes"].pop(),lambda z:z.__setitem__("physical_execution_authorized",True))):
   z=copy.deepcopy(base);mut(z);p=td/f"scene-{i}.json";p.write_bytes(canonical(z))
   try:build(scene=p);refused.append(False)
   except (PhysicsGroundedSceneRelationsError,ValueError,OSError):refused.append(True)
  pol=json.loads(POL.read_text())
  for i,mut in enumerate((lambda z:z["geometry"].__setitem__("contact_gap_tolerance_m",1.),lambda z:z["queries"][0].__setitem__("expected_verdict","unresolved"),lambda z:z["claim_policy"].__setitem__("relation_certificate_is_not_affordance",False))):
   z=copy.deepcopy(pol);mut(z);p=td/f"policy-{i}.json";p.write_bytes(canonical(z))
   try:build(pol=p);refused.append(False)
   except (PhysicsGroundedSceneRelationsError,ValueError,OSError):refused.append(True)
  ck("stale_geometry_lineage_completeness_authority_and_policy_attacks_fail_closed",all(refused))
 ck("relations_remain_nonvisual_untrained_advisory_and_nonaffordance",r["relation_certification_executed"] and not r["affordance_inference_executed"] and not r["joint_scene_reachability_executed"] and not any(r[k] for k in ("proposal_emitted","visual_processing_performed","training_executed","hardware_dispatch_performed","safety_approval_received","deployment_approved","physical_execution_authorized")))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round655.physics-grounded-scene-relations-evidence.v1","round":655,"gate":3,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"round_655_gate2_evidence_identity":r["round_655_gate2_evidence_identity"],"round_655_gate2_scene_graph_receipt_id":r["round_655_gate2_scene_graph_receipt_id"],"scene_state_identity":r["scene_state_identity"],"physics_grounded_scene_relation_receipt_id":r["physics_grounded_scene_relation_receipt_id"],"relation_certificate_count":8,"certified_true_count":r["certified_true_count"],"certified_false_count":r["certified_false_count"],"unresolved_count":r["unresolved_count"],"affordance_inference_executed":False,"proposal_emitted":False,"repository_fixture_only":True,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-655-physics-grounded-scene-relations-evidence.json").write_bytes(canonical(e));assert len(checks)==16,len(checks);assert passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
