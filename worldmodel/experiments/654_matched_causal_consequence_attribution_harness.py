from __future__ import annotations
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.matched_causal_consequence_attribution import MatchedCausalConsequenceAttributionError,_expected,_partition,compile_matched_causal_consequence_attribution
from src.nonlocal_tetrahedral_chain_contract import canonical
G3=ROOT/"data/round-654-per-action-continuous-reachable-sets-evidence.json";REACH=ROOT/"data/round-654-per-action-continuous-reachable-sets.json";POLICY=ROOT/"specs/round654_gate4_matched_causal_consequence_policy.json"
def build(policy=POLICY,g3=G3,reach=REACH):return compile_matched_causal_consequence_attribution(g3,reach,policy)
def _leaf(c,point):
 splits={x["parent_cell_id"]:x for x in c["split_certificates"]};leaves={x["cell_id"]:x for x in c["causal_cells"]};node="root"
 while node in splits:
  s=splits[node];node=s["left_child_id"] if point[s["split_axis"]]<=s["split_value"] else s["right_child_id"]
 return leaves[node]
def _out(mode,g):
 if mode=="stick":return (0.,0.,0.)
 v=.44*g-.06;slip=.44*g*.03-.0009;return v,slip,.6*v*v
def main()->int:
 inputs=(G3,REACH,POLICY);before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs};r=build();checks=[]
 def ck(n,v):checks.append({"name":n,"passed":bool(v)})
 ck("gate3_reachable_set_lineage_self_verified",r["round_654_gate3_evidence_identity"]=="f23f079c2aed103568aece93922878b11bdd3f3d410066b3376e1329d8e69b73" and r["round_654_gate3_reachable_sets_receipt_id"]=="d1aac5d6a5431664b952ee1a60c5a8fc03fb8c305d968192059beb120d9b6ca1")
 ck("reverse_and_forward_matched_hold_contrasts_complete",r["contrast_count"]==2 and [x["contrast_id"] for x in r["contrasts"]]==["reverse_minus_hold","forward_minus_hold"] and all(x["reference_action_id"]=="hold" for x in r["contrasts"]))
 ck("same_initial_world_identity_bound_to_every_contrast",len({x["shared_initial_uncertainty_identity"] for x in r["contrasts"]})==1 and all(x["same_initial_state_certified"] for x in r["contrasts"]))
 reach=json.loads(REACH.read_text());certs={x["action_id"]:x["action_reachable_set_identity"] for x in reach["action_certificates"]};ck("action_and_reference_reachable_set_identities_joined",all(x["action_reachable_set_identity"]==certs[x["action_id"]] and x["reference_reachable_set_identity"]==certs["hold"] for x in r["contrasts"]))
 ck("frozen_causal_cell_leaf_mode_pair_accounting_exact",(r["total_created_cell_count"],r["total_leaf_count"],r["total_mode_pair_effect_count"])==(7770,3886,6601))
 ck("every_closed_causal_split_union_covers_parent",all(s["closed_boundary_shared"] and s["child_union_covers_parent"] for c in r["contrasts"] for s in c["split_certificates"]))
 ck("all_boundary_mode_pairs_retained",all(x["all_admissible_mode_pairs_retained"] and len(x["mode_pair_effects"])==len(x["action_modes"])*len(x["reference_modes"]) for c in r["contrasts"] for x in c["causal_cells"]))
 ck("both_causal_contrasts_certified_without_abstention",r["all_contrasts_certified"] and all(c["causal_attribution_certified"] and not c["abstention_required"] for c in r["contrasts"]))
 ck("hybrid_transition_sets_physically_complete",r["contrasts"][0]["terminal_contact_mode_transitions"]==["slide_contact_0->slide_contact_0","slide_contact_0->stick","stick->stick"] and r["contrasts"][1]["terminal_contact_mode_transitions"]==["slide_contact_0->slide_contact_0","stick->slide_contact_0"])
 rev=r["contrasts"][0]["global_effect_hulls"];fwd=r["contrasts"][1]["global_effect_hulls"];ck("global_effect_signs_match_intervention_direction",all(rev[k][1]<=1e-300 for k in rev) and all(fwd[k][0]>0 for k in fwd))
 hull_cover=True
 for c in r["contrasts"]:
  for cell in c["causal_cells"]:
   for effect in cell["mode_pair_effects"]:
    for name,hull in c["global_effect_hulls"].items():
     interval=effect[name];hull_cover &= hull[0]<=interval[0]<=interval[1]<=hull[1]
 ck("global_contrast_hulls_cover_every_cell_mode_effect",hull_cover)
 cancellation=True
 for c in r["contrasts"]:
  for cell in c["causal_cells"]:
   for e in cell["mode_pair_effects"]:
    if e["action_mode"]==e["reference_mode"]=="slide_contact_0":
     u=cell["bounds"]["action_delta"];v=e["terminal_tangential_velocity_effect_m_s"];s=e["terminal_slip_distance_effect_m"];cancellation &= v[0]<=.44*u[0]<=v[1] and v[0]<=.44*u[1]<=v[1] and s[0]<=.44*.03*u[0]<=s[1] and s[0]<=.44*.03*u[1]<=s[1]
 ck("shared_initial_dependency_cancels_in_slide_slide_effects",cancellation and all(c["shared_initial_dependency_cancellation_executed"] for c in r["contrasts"]))
 point_ok=True;sample_count=0;t=.9824227496641291
 for ci,c in enumerate(r["contrasts"]):
  root=c["root_bounds"]
  for j in range(4096):
   point={n:b[0]+(b[1]-b[0])*(((j*(2654435761+104729*(ci+1))+k*2246822519)%4096)/4095) for k,(n,b) in enumerate(root.items())};g=point["initial_actuator_gain"];u=point["action_delta"];dv=point["rigid_normal_velocity_offset_m_s"];am="stick" if g+u<=t*(1+dv) else "slide_contact_0";hm="stick" if g<=t*(1+dv) else "slide_contact_0";leaf=_leaf(c,point);row=next((x for x in leaf["mode_pair_effects"] if x["action_mode"]==am and x["reference_mode"]==hm),None)
   if row is None:point_ok=False;continue
   av=_out(am,g+u);hv=_out(hm,g);vals=(av[0]-hv[0],av[1]-hv[1],av[2]-hv[2]);names=("terminal_tangential_velocity_effect_m_s","terminal_slip_distance_effect_m","terminal_kinetic_energy_effect_j");point_ok &= all(row[n][0]<=v<=row[n][1] for n,v in zip(names,vals));sample_count+=1
 ck("eight_thousand_matched_pointwise_hybrid_effects_enclosed",point_ok and sample_count==8192)
 q=_expected();q["hybrid_partition"]["maximum_cell_count_per_contrast"]=1;root,leaves,splits,created,budget=_partition(q["contrasts"][0],q);ck("forced_causal_partition_budget_exhaustion_abstains",budget and created==1 and not leaves and not splits)
 with tempfile.TemporaryDirectory(prefix="wm654-g4-") as tdir:
  td=Path(tdir);out=td/"nested/causal.json";run=subprocess.run([sys.executable,str(ROOT/"build_matched_causal_consequence_attribution.py"),"--gate3",str(G3),"--reachable-sets",str(REACH),"--policy",str(POLICY),"--output",str(out)],cwd=ROOT,capture_output=True,text=True,timeout=180);cli=json.loads(out.read_text()) if out.is_file() else {};det=build()["matched_causal_consequence_receipt_id"]==r["matched_causal_consequence_receipt_id"];immutable=before=={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs};ck("deterministic_zero_code_cli_and_source_immutability",run.returncode==0 and cli.get("matched_causal_consequence_receipt_id")==r["matched_causal_consequence_receipt_id"] and det and immutable)
  base=json.loads(POLICY.read_text());refused=[];muts=(lambda x:x["contrasts"].pop(),lambda x:x["shared_initial_domain"].__setitem__("only_action_delta_differs",False),lambda x:x["hybrid_partition"].__setitem__("maximum_subdivision_depth",0),lambda x:x["hybrid_partition"].__setitem__("ambiguous_action_or_reference_retains_all_mode_pairs",False),lambda x:x["causal_quantities"].pop(),lambda x:x["causal_policy"].__setitem__("shared_initial_dependency_cancellation_required",False),lambda x:x["causal_policy"].__setitem__("unresolved_or_budget_exhausted","select"),lambda x:x["claim_policy"].__setitem__("causal_attribution_is_not_action_selection",False))
  for i,mut in enumerate(muts):
   z=copy.deepcopy(base);mut(z);p=td/f"attack-{i}.json";p.write_bytes(canonical(z))
   try:build(p);refused.append(False)
   except (MatchedCausalConsequenceAttributionError,ValueError,OSError):refused.append(True)
  ck("matching_mode_quantity_budget_and_claim_attacks_fail_closed",all(refused) and r["causal_attribution_executed"] and not any(r[k] for k in ("objective_evaluation_executed","action_selection_executed","proposal_emitted","visual_processing_performed","training_executed","hardware_dispatch_performed","safety_approval_received","deployment_approved","physical_execution_authorized")))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round654.matched-causal-consequence-attribution-evidence.v1","round":654,"gate":4,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"round_654_gate3_evidence_identity":r["round_654_gate3_evidence_identity"],"round_654_gate3_reachable_sets_receipt_id":r["round_654_gate3_reachable_sets_receipt_id"],"matched_causal_consequence_receipt_id":r["matched_causal_consequence_receipt_id"],"contrast_count":r["contrast_count"],"total_created_cell_count":r["total_created_cell_count"],"total_leaf_count":r["total_leaf_count"],"total_mode_pair_effect_count":r["total_mode_pair_effect_count"],"deterministic_matched_point_sample_count":sample_count,"all_contrasts_certified":r["all_contrasts_certified"],"causal_attribution_executed":True,"objective_evaluation_executed":False,"action_selection_executed":False,"proposal_emitted":False,"repository_fixture_only":True,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-654-matched-causal-consequence-attribution-evidence.json").write_bytes(canonical(e));assert passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
