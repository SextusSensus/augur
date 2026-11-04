from __future__ import annotations
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.environment_affordance_reasoning_contract import EnvironmentAffordanceReasoningContractError,compile_environment_affordance_reasoning_contract
from src.nonlocal_tetrahedral_chain_contract import canonical
R654=ROOT/"data/round-654-packaging-regression-seal-evidence.json";R634=ROOT/"data/round-634-packaging-regression-seal-evidence.json";CON=ROOT/"specs/round655_gate1_environment_affordance_reasoning_contract.json"
def build(con=CON,r654=R654,r634=R634):return compile_environment_affordance_reasoning_contract(r654,r634,con)
def main()->int:
 inputs=(R654,R634,CON);before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs};r=build();checks=[]
 def ck(n,v):checks.append({"name":n,"passed":bool(v)})
 ck("round654_embodied_decision_seal_is_self_verified",r["round_654_seal_evidence_identity"]=="2bd8ce3cf469fed1b40060405e9f6078463f62cdf216fb86de055552cca94ecf")
 ck("round634_environment_bridge_seal_is_self_verified",r["round_634_environment_bridge_seal_evidence_identity"]=="039383721b5ffb4b1b4700759e06859866d811e4f4c8f5cadcd178caf81d2280")
 ck("six_typed_scene_entity_classes_are_required",r["scene_entity_type_count"]==6 and r["scene_entity_types"]==["robot_body","rigid_object","support_surface","obstacle","articulated_fixture","agent"])
 ck("eight_physical_and_epistemic_relations_are_required",r["relation_type_count"]==8 and set(r["relation_types"])=={"supports","contacts","contains","blocks","reachable_from","occludes","attached_to","depends_on"})
 ck("five_embodied_affordance_families_are_required",r["affordance_family_count"]==5 and r["affordance_families"]==["push","grasp","place","traverse","open"])
 ck("each_affordance_requires_twelve_grounding_fields",r["required_affordance_field_count"]==12 and {"actor_id","target_id","required_capability","uncertainty","causal_evidence","predicted_consequence","constraint_verdict","failure_reason"}<=set(r["required_affordance_fields"]))
 ck("each_family_has_four_named_physical_evidence_requirements",r["physical_evidence_requirement_count"]==20 and all(len(x)==4 for x in r["physical_evidence_requirements"].values()))
 ck("support_collision_capability_and_articulation_evidence_are_explicit","support_geometry" in r["physical_evidence_requirements"]["place"] and "collision_clearance" in r["physical_evidence_requirements"]["grasp"] and "kinematic_capability" in r["physical_evidence_requirements"]["traverse"] and "articulation_axis" in r["physical_evidence_requirements"]["open"])
 ck("joint_scene_complete_constraint_and_freshness_obligations_are_frozen",r["decision_obligations"]=={"matched_initial_scene_required":True,"joint_scene_reachable_consequences_required":True,"every_reachable_scene_requires_constraint_verdict":True,"robust_selection_margin":.01,"fresh_state_sequence_required":True})
 ck("eight_mandatory_abstention_reasons_are_explicit",r["mandatory_abstention_count"]==8 and set(r["mandatory_abstention"])=={"unknown_geometry","unresolved_identity","missing_capability","stale_observation","incomplete_reachable_scene","constraint_failure","insufficient_selection_margin","resource_budget_exhausted"})
 ck("affordance_is_conditional_and_not_an_object_label",r["claim_policy"]["affordance_is_conditional_not_object_label"])
 ck("contract_materialization_performs_no_scene_or_affordance_inference",r["contract_materialization_executed"] and not r["scene_graph_constructed"] and not r["affordance_inference_executed"])
 ck("contract_performs_no_reachability_selection_or_proposal",not r["joint_scene_reachability_executed"] and not r["action_selection_executed"] and not r["proposal_emitted"])
 with tempfile.TemporaryDirectory(prefix="wm655-g1-") as t:
  td=Path(t);out=td/"nested/result.json";run=subprocess.run([sys.executable,str(ROOT/"build_environment_affordance_reasoning_contract.py"),"--round654-seal",str(R654),"--round634-seal",str(R634),"--contract",str(CON),"--output",str(out)],cwd=ROOT,capture_output=True,text=True,timeout=60);cli=json.loads(out.read_text()) if out.is_file() else {};ck("deterministic_cli_and_input_immutability",run.returncode==0 and cli.get("environment_affordance_reasoning_contract_receipt_id")==r["environment_affordance_reasoning_contract_receipt_id"]==build()["environment_affordance_reasoning_contract_receipt_id"] and before=={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs})
  base=json.loads(CON.read_text());refused=[];muts=(lambda z:z["scene_entity_types"].pop(),lambda z:z["relation_types"].remove("blocks"),lambda z:z["affordance_families"].remove("open"),lambda z:z["required_affordance_fields"].remove("causal_evidence"),lambda z:z["physical_evidence_requirements"]["grasp"].remove("collision_clearance"),lambda z:z["decision_obligations"].__setitem__("robust_selection_margin",0.),lambda z:z["mandatory_abstention"].remove("unknown_geometry"),lambda z:z["claim_policy"].__setitem__("affordance_is_conditional_not_object_label",False),lambda z:z["modalities"].__setitem__("image_input",True),lambda z:z["authority"].__setitem__("physical_execution_authorized",True))
  for i,mut in enumerate(muts):
   z=copy.deepcopy(base);mut(z);p=td/f"attack-{i}.json";p.write_bytes(canonical(z))
   try:build(con=p);refused.append(False)
   except (EnvironmentAffordanceReasoningContractError,ValueError,OSError):refused.append(True)
  bad=json.loads(R654.read_text());bad["evidence_identity"]="0"*64;p=td/"bad-seal.json";p.write_bytes(canonical(bad))
  try:build(r654=p);refused.append(False)
  except (EnvironmentAffordanceReasoningContractError,ValueError,OSError):refused.append(True)
  ck("entity_relation_affordance_evidence_margin_claim_and_lineage_attacks_fail_closed",all(refused))
 ck("nonvisual_untrained_nondispatching_authority_boundary",not any(r[k] for k in ("visual_processing_performed","training_executed","hardware_dispatch_performed","safety_approval_received","deployment_approved","physical_execution_authorized")))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round655.environment-affordance-reasoning-contract-evidence.v1","round":655,"gate":1,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"round_654_seal_evidence_identity":r["round_654_seal_evidence_identity"],"round_634_environment_bridge_seal_evidence_identity":r["round_634_environment_bridge_seal_evidence_identity"],"environment_affordance_reasoning_contract_receipt_id":r["environment_affordance_reasoning_contract_receipt_id"],"scene_entity_type_count":r["scene_entity_type_count"],"relation_type_count":r["relation_type_count"],"affordance_family_count":r["affordance_family_count"],"physical_evidence_requirement_count":r["physical_evidence_requirement_count"],"contract_materialization_executed":True,"scene_graph_constructed":False,"affordance_inference_executed":False,"joint_scene_reachability_executed":False,"proposal_emitted":False,"repository_fixture_only":True,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-655-environment-affordance-reasoning-contract-evidence.json").write_bytes(canonical(e));assert len(checks)==16,len(checks);assert passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
