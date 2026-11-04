from __future__ import annotations
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.nonlocal_tetrahedral_chain_contract import canonical
from src.per_action_continuous_reachable_sets import PerActionContinuousReachableSetsError,_expected_policy,_partition,compile_per_action_continuous_reachable_sets
G2=ROOT/"data/round-654-candidate-action-intervention-set-evidence.json";INTERVENTIONS=ROOT/"data/round-654-candidate-action-intervention-set.json";G8=ROOT/"data/round-653-multidepth-continuous-reachable-set-evidence.json";POLICY=ROOT/"specs/round654_gate3_per_action_continuous_reachable_set_policy.json"
def build(policy=POLICY,g2=G2,interventions=INTERVENTIONS,g8=G8):return compile_per_action_continuous_reachable_sets(g2,interventions,g8,policy)
def _inside(bounds,point):return all(v[0]-1e-18<=point[n]<=v[1]+1e-18 for n,v in bounds.items())
def main()->int:
 inputs=(G2,INTERVENTIONS,G8,POLICY);before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs};r=build();checks=[]
 def ck(n,v):checks.append({"name":n,"passed":bool(v)})
 ck("gate2_intervention_and_round653_kernel_lineage_verified",r["round_654_gate2_evidence_identity"]=="d2d716aecb4e046554c5859a582e965c9723df507c1f2eff0b41060a8611b2a6" and r["round_654_gate2_intervention_receipt_id"]=="477d24d87fa120c5acc52fa536048fad2437d89e997e45411af34ec62bbe94a8" and r["round_653_gate8_evidence_identity"]=="6e7bb6d047319cd144ab9cec2d767bc3c4c9033d2a435670c56740994127ca74")
 ck("three_candidate_reachable_sets_freshly_constructed",r["candidate_action_count"]==3 and [x["action_id"] for x in r["action_certificates"]]==["reverse","hold","forward"] and r["every_action_has_fresh_partition_and_propagation"])
 ck("expanded_gain_domain_not_clamped_or_inherited",not r["expanded_domain_clamping_performed"] and not r["round_653_containment_claim_inherited"] and min(x["root_bounds"]["actuator_gain"][0] for x in r["action_certificates"])<.98 and max(x["root_bounds"]["actuator_gain"][1] for x in r["action_certificates"])>1.02)
 inter=json.loads(INTERVENTIONS.read_text());ck("action_roots_cover_exact_outward_intervention_images",all(a["root_bounds"]["actuator_gain"]==[i["applied_actuator_gain"]["lower"],i["applied_actuator_gain"]["upper"]] for a,i in zip(r["action_certificates"],inter["interventions"])))
 ck("shared_initial_world_identity_preserved",len({x["shared_initial_uncertainty_identity"] for x in r["action_certificates"]})==1 and r["action_certificates"][0]["shared_initial_uncertainty_identity"]==inter["shared_initial_uncertainty_identity"])
 ck("every_closed_split_union_covers_parent",all(s["closed_boundary_shared"] and s["child_union_covers_parent"] for a in r["action_certificates"] for s in a["split_certificates"]))
 ck("all_terminal_cells_certified_with_all_boundary_modes",all(c["certified"] and (c["admissible_modes"]==["stick","slide_contact_0"] if c["classification"]=="boundary_both_modes_certified" else len(c["admissible_modes"])==1) for a in r["action_certificates"] for c in a["terminal_cells"]))
 ck("every_terminal_cell_mode_has_exactly_one_path",all(a["every_terminal_cell_mode_has_path"] and a["reachable_path_count"]==sum(len(c["admissible_modes"]) for c in a["terminal_cells"]) and len({p["path_id"] for p in a["reachable_paths"]})==a["reachable_path_count"] for a in r["action_certificates"]))
 ck("every_path_has_complete_three_step_horizon",all(a["every_path_has_complete_horizon"] and all([s["depth"] for s in p["states"]]==[1,2,3] for p in a["reachable_paths"]) for a in r["action_certificates"]))
 ck("all_terminal_physical_constraints_certified",r["all_candidate_actions_certified"] and all(a["terminal_constraints_certified"] and all(p["terminal_constraints_satisfied"] for p in a["reachable_paths"]) for a in r["action_certificates"]))
 ck("frozen_partition_path_state_accounting_exact",(r["total_created_cell_count"],r["total_leaf_count"],r["total_reachable_path_count"],r["total_propagated_state_count"])==(609,306,435,1305))
 mode_ok=flow_ok=True;sample_count=0;threshold=.9824227496641291;h=.01;decel=2.
 for ai,a in enumerate(r["action_certificates"]):
  paths={(p["source_cell_id"],p["mode"]):p for p in a["reachable_paths"]};root=a["root_bounds"]
  for j in range(4096):
   point={n:b[0]+(b[1]-b[0])*(((j*(2654435761+104729*(ai+1))+k*2246822519)%4096)/4095) for k,(n,b) in enumerate(root.items())};matches=[c for c in a["terminal_cells"] if _inside(c["bounds"],point)]
   if not matches:mode_ok=False;flow_ok=False;continue
   true="stick" if point["actuator_gain"]<=threshold*(1+point["rigid_normal_velocity_offset_m_s"]) else "slide_contact_0";mode_ok &= any(true in c["admissible_modes"] for c in matches);cell=next((c for c in matches if true in c["admissible_modes"]),None)
   if cell is None:flow_ok=False;continue
   path=paths[(cell["cell_id"],true)];v0=.44*point["actuator_gain"]
   for state in path["states"]:
    d=state["depth"];v=0. if true=="stick" else v0-decel*h*d;slip=0. if true=="stick" else v0*h*d-.5*decel*(h*d)**2;energy=.6*v*v
    flow_ok &= state["tangential_velocity_interval_m_s"][0]<=v<=state["tangential_velocity_interval_m_s"][1] and state["slip_distance_interval_m"][0]<=slip<=state["slip_distance_interval_m"][1] and state["kinetic_energy_interval_j"][0]<=energy<=state["kinetic_energy_interval_j"][1]
   sample_count+=1
 ck("twelve_thousand_pointwise_modes_retained",mode_ok and sample_count==12288)
 ck("thirty_six_thousand_pointwise_flow_states_enclosed",flow_ok and sample_count*3==36864)
 q=_expected_policy();q["partition"]["maximum_cell_count_per_action"]=1;root=r["action_certificates"][1]["root_bounds"];leaves,splits,created,budget=_partition(root,q);ck("forced_partition_budget_exhaustion_abstains",budget and created==1 and not leaves and not splits)
 with tempfile.TemporaryDirectory(prefix="wm654-g3-") as t:
  td=Path(t);out=td/"nested/reachable.json";run=subprocess.run([sys.executable,str(ROOT/"build_per_action_continuous_reachable_sets.py"),"--gate2",str(G2),"--interventions",str(INTERVENTIONS),"--gate8",str(G8),"--policy",str(POLICY),"--output",str(out)],cwd=ROOT,capture_output=True,text=True,timeout=180);cli=json.loads(out.read_text()) if out.is_file() else {};det=build()["per_action_continuous_reachable_sets_receipt_id"]==r["per_action_continuous_reachable_sets_receipt_id"];immutable=before=={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs};ck("deterministic_zero_code_cli_and_source_immutability",run.returncode==0 and cli.get("per_action_continuous_reachable_sets_receipt_id")==r["per_action_continuous_reachable_sets_receipt_id"] and det and immutable)
  base=json.loads(POLICY.read_text());refused=[];muts=(lambda x:x["domain_extension"].__setitem__("clamping_forbidden",False),lambda x:x["domain_extension"].__setitem__("required_applied_actuator_gain_cover",[.98,1.02]),lambda x:x["partition"].__setitem__("maximum_subdivision_depth",0),lambda x:x["partition"]["boundary_modes"].pop(),lambda x:x["flow"].__setitem__("horizon_steps",1),lambda x:x["terminal_constraints"].__setitem__("slide_velocity_lower_m_s",0.),lambda x:x["completeness"].__setitem__("every_terminal_cell_mode_requires_path",False),lambda x:x["claim_policy"].__setitem__("per_action_reachable_sets_are_not_action_selection",False))
  for i,mut in enumerate(muts):
   z=copy.deepcopy(base);mut(z);p=td/f"attack-{i}.json";p.write_bytes(canonical(z))
   try:build(p);refused.append(False)
   except (PerActionContinuousReachableSetsError,ValueError,OSError):refused.append(True)
  ck("domain_completeness_constraint_and_claim_attacks_fail_closed",all(refused) and r["reachable_set_evaluation_executed"] and not any(r[k] for k in ("action_selection_executed","proposal_emitted","continuous_containment_claimed","visual_processing_performed","training_executed","hardware_dispatch_performed","safety_approval_received","deployment_approved","physical_execution_authorized")))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round654.per-action-continuous-reachable-sets-evidence.v1","round":654,"gate":3,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"round_654_gate2_evidence_identity":r["round_654_gate2_evidence_identity"],"round_654_gate2_intervention_receipt_id":r["round_654_gate2_intervention_receipt_id"],"round_653_gate8_evidence_identity":r["round_653_gate8_evidence_identity"],"per_action_continuous_reachable_sets_receipt_id":r["per_action_continuous_reachable_sets_receipt_id"],"candidate_action_count":r["candidate_action_count"],"total_created_cell_count":r["total_created_cell_count"],"total_leaf_count":r["total_leaf_count"],"total_reachable_path_count":r["total_reachable_path_count"],"total_propagated_state_count":r["total_propagated_state_count"],"deterministic_continuum_sample_count":sample_count,"all_candidate_actions_certified":r["all_candidate_actions_certified"],"expanded_domain_clamping_performed":False,"reachable_set_evaluation_executed":True,"action_selection_executed":False,"proposal_emitted":False,"continuous_containment_claimed":False,"repository_fixture_only":True,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-654-per-action-continuous-reachable-sets-evidence.json").write_bytes(canonical(e));assert passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
