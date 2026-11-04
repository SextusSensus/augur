from __future__ import annotations
import copy,hashlib,itertools,json,math,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.dynamic_environment_reasoning_provider import DynamicEnvironmentReasoningProviderError,compile_dynamic_environment_reasoning
from src.nonlocal_tetrahedral_chain_contract import canonical
G8=ROOT/"data/round-655-robust-scene-action-selection-evidence.json";SEL=ROOT/"data/round-655-robust-scene-action-selection.json";BASE=ROOT/"data/round-655-persistent-uncertain-scene-graph.json";POL=ROOT/"specs/round655_gate9_dynamic_environment_reasoning_policy.json";REQ=ROOT/"examples/round655_environment_affordance_reasoning/dynamic-sequence-202-cube-deletion.json"
def build(g8=G8,selection=SEL,base=BASE,pol=POL,request=REQ):return compile_dynamic_environment_reasoning(g8,selection,base,pol,request)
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
 inputs=(G8,SEL,BASE,POL,REQ);before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs};r=build();checks=[]
 def ck(n,v):checks.append({"name":n,"passed":bool(v)})
 nodes={x["entity_id"]:x for x in r["fresh_scene"]["nodes"]};relations={x["relation"]:x for x in r["remaining_relation_certificates"]}
 ck("gate8_selection_and_base_scene_lineage_are_self_verified",r["round_655_gate8_evidence_identity"]=="e6132d7685937f0b4970a3acecf8b73761106daa783f816f8bb1e2b918a7b60a" and r["invalidated_selection_receipt_id"]=="6e888f50aac97dd7a0e086b0d592647ab8d4d1249cc54c95095091c1d0a2f65c" and r["invalidated_selected_action_family"]=="grasp")
 ck("fresh_sequence_and_source_time_strictly_advance",r["fresh_scene"]["state_sequence"]==202 and r["fresh_scene"]["source_time_ns"]==1040000000 and r["fresh_scene"]["state_sequence"]>201 and r["fresh_scene"]["source_time_ns"]>1020000000)
 ck("five_active_entities_and_one_explicit_deletion_are_accounted",r["active_entity_count"]==5 and r["deleted_entity_count"]==1 and len(nodes)==6 and nodes["cube"]["lifecycle"]=="deleted" and nodes["cube"]["state"] is None and nodes["cube"]["deletion"]["reason"]=="explicit_upstream_deletion")
 ck("all_active_entities_bind_fresh_complete_structured_provenance",all(x["lifecycle"]=="observed" and x["provenance"]["source_time_ns"]==1040000000 and set(x["provenance"])=={"provider_id","observation_receipt","calibration_receipt","source_frame","source_time_ns"} for k,x in nodes.items() if k!="cube"))
 ck("formerly_occluded_person_is_freshly_observed_not_carried_as_estimate",nodes["person"]["lifecycle"]=="observed" and nodes["person"]["estimate_model"] is None and nodes["person"]["provenance"]["observation_receipt"]=="obs-person-202")
 ck("active_graph_recomputes_exactly_160_ordered_relation_slots",r["ordered_relation_candidate_slot_count"]==5*4*8==160)
 active={k:v["state"] for k,v in nodes.items() if v["state"]};corn=lambda p:list(itertools.product(*p));box=[[p[1]-h,p[0]+h] for p,h in zip(active["barrier"]["position_intervals_m"],active["barrier"]["half_extent_m"])];pairs=list(itertools.product(corn(active["robot"]["position_intervals_m"]),corn(active["person"]["position_intervals_m"])));ck("blocking_recomputes_all_64_fresh_endpoint_rays",len(pairs)==64 and all(segment_box(a,b,box) for a,b in pairs) and relations["blocks"]["verdict"]=="certified_true" and relations["blocks"]["endpoint_pair_count"]==64)
 ck("occlusion_and_door_handle_reach_are_recomputed_from_fresh_geometry",relations["occludes"]["verdict"]=="certified_true" and relations["reachable_from"]["verdict"]=="certified_false" and relations["reachable_from"]["distance_interval_m"][0]>.8)
 expected={"push":{"disposition":"unavailable","reason":"unknown_geometry"},"grasp":{"disposition":"unavailable","reason":"unknown_geometry"},"place":{"disposition":"context_ineligible","reason":"unresolved_identity"},"traverse":{"disposition":"constraint_invalid","reason":"constraint_failure"},"open":{"disposition":"constraint_invalid","reason":"constraint_failure"}};ck("all_five_affordance_dispositions_recompute_without_missing_target_invention",r["affordance_dispositions"]==expected)
 ck("stale_grasp_selection_is_invalidated_and_provider_abstains",r["status"]=="fresh_scene_recomputed_and_abstained" and r["eligible_candidate_count"]==0 and r["selected_action_family"] is None and r["abstention_reason"]=="unknown_geometry" and not r["stale_selection_reused"] and not r["proposal_emitted"])
 ck("node_scene_and_result_identities_are_canonical",all(x["node_identity"]==hashlib.sha256(canonical({k:v for k,v in x.items() if k!="node_identity"})).hexdigest() for x in nodes.values()) and r["fresh_scene"]["scene_state_identity"]==hashlib.sha256(canonical({k:v for k,v in r["fresh_scene"].items() if k!="scene_state_identity"})).hexdigest() and r["dynamic_environment_reasoning_receipt_id"]==hashlib.sha256(canonical({k:v for k,v in r.items() if k!="dynamic_environment_reasoning_receipt_id"})).hexdigest())
 with tempfile.TemporaryDirectory(prefix="wm655-g9-") as t:
  td=Path(t);out=td/"nested/result.json";run=subprocess.run([sys.executable,str(ROOT/"run_dynamic_environment_reasoning_provider.py"),"--gate8",str(G8),"--selection",str(SEL),"--base-scene",str(BASE),"--policy",str(POL),"--request",str(REQ),"--output",str(out)],cwd=ROOT,capture_output=True,text=True,timeout=60);cli=json.loads(out.read_text()) if out.is_file() else {};ck("zero_code_cli_is_deterministic_and_inputs_are_immutable",run.returncode==0 and cli.get("dynamic_environment_reasoning_receipt_id")==r["dynamic_environment_reasoning_receipt_id"]==build()["dynamic_environment_reasoning_receipt_id"] and before=={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs})
  base=json.loads(REQ.read_text());reordered=copy.deepcopy(base);reordered["observations"].reverse();p=td/"reordered.json";p.write_bytes(canonical(reordered));rr=build(request=p);ck("observation_enumeration_order_preserves_fresh_scene_and_result_identity",rr["fresh_scene"]["scene_state_identity"]==r["fresh_scene"]["scene_state_identity"] and rr["dynamic_environment_reasoning_receipt_id"]==r["dynamic_environment_reasoning_receipt_id"])
  moved=copy.deepcopy(base);person=next(x for x in moved["observations"] if x["id"]=="person");person["position_intervals_m"][1]=[.998,1.002];p=td/"moved-person.json";p.write_bytes(canonical(moved));mr=build(request=p);ck("changed_fresh_geometry_changes_relation_and_traverse_disposition",mr["fresh_scene"]["scene_state_identity"]!=r["fresh_scene"]["scene_state_identity"] and next(x for x in mr["remaining_relation_certificates"] if x["relation"]=="blocks")["verdict"]=="unresolved" and mr["affordance_dispositions"]["traverse"]=={"disposition":"goal_ineligible","reason":"goal_irrelevant"} and mr["dynamic_environment_reasoning_receipt_id"]!=r["dynamic_environment_reasoning_receipt_id"])
  refused=[]
  muts=(lambda z:z.__setitem__("state_sequence",201),lambda z:z.__setitem__("source_time_ns",1020000000),lambda z:z["observations"].append(copy.deepcopy(z["observations"][0])),lambda z:z["observations"][0].__setitem__("type","agent"),lambda z:z["observations"][0]["physical"].__setitem__("mass_kg",41),lambda z:z["observations"][0]["provenance"].pop("calibration_receipt"),lambda z:z["observations"][0]["position_intervals_m"][0].__setitem__(1,-1),lambda z:z["observations"][0].__setitem__("image","forbidden"),lambda z:z.__setitem__("missingness",[]))
  for i,mut in enumerate(muts):
   z=copy.deepcopy(base);mut(z);p=td/f"attack-{i}.json";p.write_bytes(canonical(z))
   try:build(request=p);refused.append(False)
   except (DynamicEnvironmentReasoningProviderError,ValueError,OSError):refused.append(True)
  pol=json.loads(POL.read_text())
  for i,mut in enumerate((lambda z:z["freshness"].__setitem__("required_sequence",201),lambda z:z["recompute"].__setitem__("stale_selection_reuse_forbidden",False),lambda z:z["claim_policy"].__setitem__("abstention_is_not_proposal",False))):
   z=copy.deepcopy(pol);mut(z);p=td/f"policy-{i}.json";p.write_bytes(canonical(z))
   try:build(pol=p);refused.append(False)
   except (DynamicEnvironmentReasoningProviderError,ValueError,OSError):refused.append(True)
  ck("sequence_time_identity_type_property_provenance_interval_raw_missingness_and_policy_attacks_fail_closed",all(refused))
 ck("dynamic_provider_remains_structured_nonvisual_untrained_nonsafety_and_nondispatching",r["dynamic_recompute_executed"] and not r["raw_perception_executed"] and not any(r[k] for k in ("proposal_emitted","visual_processing_performed","training_executed","hardware_dispatch_performed","independent_safety_approval_received","deployment_approved","physical_execution_authorized")))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round655.dynamic-environment-reasoning-provider-evidence.v1","round":655,"gate":9,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"round_655_gate8_evidence_identity":r["round_655_gate8_evidence_identity"],"invalidated_selection_receipt_id":r["invalidated_selection_receipt_id"],"previous_scene_state_identity":r["previous_scene_state_identity"],"fresh_scene_state_identity":r["fresh_scene"]["scene_state_identity"],"dynamic_environment_reasoning_receipt_id":r["dynamic_environment_reasoning_receipt_id"],"active_entity_count":5,"deleted_entity_count":1,"eligible_candidate_count":0,"selected_action_family":None,"abstention_reason":"unknown_geometry","stale_selection_reused":False,"dynamic_recompute_executed":True,"proposal_emitted":False,"raw_perception_executed":False,"repository_fixture_only":True,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"independent_safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-655-dynamic-environment-reasoning-evidence.json").write_bytes(canonical(e));assert len(checks)==16,len(checks);assert passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
