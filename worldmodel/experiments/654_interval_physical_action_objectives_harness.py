from __future__ import annotations
import copy,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.interval_physical_action_objectives import IntervalPhysicalActionObjectivesError,compile_interval_physical_action_objectives
from src.nonlocal_tetrahedral_chain_contract import canonical
G5=ROOT/"data/round-654-terminal-reachable-cell-constraint-evidence.json";CONSTRAINTS=ROOT/"data/round-654-terminal-reachable-cell-constraint-certificate.json";REACH=ROOT/"data/round-654-per-action-continuous-reachable-sets.json";INTERVENTIONS=ROOT/"data/round-654-candidate-action-intervention-set.json";POLICY=ROOT/"specs/round654_gate6_interval_physical_objective_policy.json"
def build(policy=POLICY,g5=G5,constraints=CONSTRAINTS,reach=REACH,interventions=INTERVENTIONS):return compile_interval_physical_action_objectives(g5,constraints,reach,interventions,policy)
def main()->int:
 inputs=(G5,CONSTRAINTS,REACH,INTERVENTIONS,POLICY);before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs};r=build();checks=[]
 def ck(n,v):checks.append({"name":n,"passed":bool(v)})
 ck("gate5_eligibility_lineage_self_verified",r["round_654_gate5_evidence_identity"]=="66eb26079b0060ac0e15fc1ac33f97d635d4836af4d41c9ab02b4ac90b0fd107" and r["round_654_gate5_constraint_receipt_id"]=="d78dbe20cfff3eead4232135f99b625748e8eb959d22a37111b2f348e2c4993f")
 ck("reachable_and_intervention_artifact_receipts_recomputed",r["round_654_gate3_reachable_sets_receipt_id"]=="d1aac5d6a5431664b952ee1a60c5a8fc03fb8c305d968192059beb120d9b6ca1" and r["round_654_gate2_intervention_receipt_id"]=="477d24d87fa120c5acc52fa536048fad2437d89e997e45411af34ec62bbe94a8")
 ck("five_signed_objective_weights_have_unit_absolute_sum",list(r["objective_weights"])==["task_error","effort","contact_risk","uncertainty_width","information_gain_credit"] and r["sum_absolute_weights"]==1.0 and r["objective_weights"]=={"task_error":.4,"effort":.2,"contact_risk":.2,"uncertainty_width":.15,"information_gain_credit":-.05})
 ck("all_three_gate5_eligible_actions_evaluated",r["eligible_action_count"]==3 and [x["action_id"] for x in r["action_objectives"]]==["reverse","hold","forward"])
 ck("all_435_reachable_paths_receive_one_objective_record",r["total_path_objective_count"]==435 and [x["path_objective_count"] for x in r["action_objectives"]]==[191,243,1] and r["all_eligible_actions_and_paths_evaluated"])
 ck("all_five_term_intervals_are_dimensionless_and_normalized",all(set(x["term_intervals"])==set(r["objective_weights"]) and all(0<=v[0]<=v[1]<=1 for v in x["term_intervals"].values()) for a in r["action_objectives"] for x in a["path_objectives"]))
 reach=json.loads(REACH.read_text());paths={p["path_id"]:p for a in reach["action_certificates"] for p in a["reachable_paths"]};task_ok=True
 for a in r["action_objectives"]:
  for x in a["path_objectives"]:
   v=paths[x["path_id"]]["states"][-1]["tangential_velocity_interval_m_s"];term=x["term_intervals"]["task_error"]
   for y in v:task_ok &= term[0]<=min(1.,abs(y-.4)/.4)<=term[1]
 ck("task_error_intervals_enclose_terminal_velocity_endpoints",task_ok)
 expected_effort={"reverse":[.5,1.],"hold":[0.,0.],"forward":[.5,1.]};ck("effort_intervals_match_frozen_action_envelopes",all(x["term_global_hulls"]["effort"][0]<=expected_effort[x["action_id"]][0] and x["term_global_hulls"]["effort"][1]>=expected_effort[x["action_id"]][1] for x in r["action_objectives"]))
 ck("contact_risk_is_mode_specific",all(x["term_intervals"]["contact_risk"]==([.1,.1] if x["mode"]=="stick" else [.4,.4]) for a in r["action_objectives"] for x in a["path_objectives"]))
 width_ok=True
 for a in r["action_objectives"]:
  for x in a["path_objectives"]:
   v=paths[x["path_id"]]["states"][-1]["tangential_velocity_interval_m_s"];expected=min(1.,(v[1]-v[0])/.05);term=x["term_intervals"]["uncertainty_width"];width_ok &= term[0]<=expected<=term[1]
 ck("uncertainty_width_terms_match_terminal_interval_width",width_ok)
 cell_class={(a["action_id"],c["cell_id"]):c["classification"] for a in reach["action_certificates"] for c in a["terminal_cells"]};ck("information_credit_only_marks_boundary_both_mode_cells",all(x["term_intervals"]["information_gain_credit"]==([1.,1.] if cell_class[(a["action_id"],x["source_cell_id"])]=="boundary_both_modes_certified" else [0.,0.]) for a in r["action_objectives"] for x in a["path_objectives"]))
 weighted_ok=True
 for a in r["action_objectives"]:
  for x in a["path_objectives"]:
   lo=hi=0.
   for n,v in x["term_intervals"].items():
    w=r["objective_weights"][n];vals=(w*v[0],w*v[1]);lo+=min(vals);hi+=max(vals)
   cost=x["weighted_total_cost_interval"];weighted_ok &= cost[0]<=lo<=hi<=cost[1]
 ck("signed_weighted_path_cost_intervals_recomputed",weighted_ok)
 hull_ok=all(all(a["term_global_hulls"][n][0]<=x["term_intervals"][n][0]<=x["term_intervals"][n][1]<=a["term_global_hulls"][n][1] for n in r["objective_weights"]) and a["action_total_cost_hull"][0]<=x["weighted_total_cost_interval"][0]<=x["weighted_total_cost_interval"][1]<=a["action_total_cost_hull"][1] for a in r["action_objectives"] for x in a["path_objectives"]);ck("action_term_and_cost_hulls_cover_every_path",hull_ok)
 robust={x["action_id"]:x["robust_worst_case_cost"] for x in r["action_objectives"]};ck("robust_costs_are_distinct_but_no_selection_is_emitted",robust["forward"]<robust["hold"]<robust["reverse"] and not r["action_selection_executed"] and not r["proposal_emitted"])
 with tempfile.TemporaryDirectory(prefix="wm654-g6-") as t:
  td=Path(t);out=td/"nested/objectives.json";run=subprocess.run([sys.executable,str(ROOT/"build_interval_physical_action_objectives.py"),"--gate5",str(G5),"--constraints",str(CONSTRAINTS),"--reachable-sets",str(REACH),"--interventions",str(INTERVENTIONS),"--policy",str(POLICY),"--output",str(out)],cwd=ROOT,capture_output=True,text=True,timeout=180);cli=json.loads(out.read_text()) if out.is_file() else {};det=build()["interval_physical_action_objective_receipt_id"]==r["interval_physical_action_objective_receipt_id"];immutable=before=={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs};refused=[];bad=json.loads(REACH.read_text());bad["action_certificates"][0]["reachable_paths"][0]["states"][-1]["tangential_velocity_interval_m_s"]=[-99.,99.];bp=td/"tampered-reach.json";bp.write_bytes(canonical(bad))
  try:build(reach=bp);refused.append(False)
  except (IntervalPhysicalActionObjectivesError,ValueError,OSError):refused.append(True)
  ck("deterministic_cli_immutability_and_stale_receipt_tamper_refusal",run.returncode==0 and cli.get("interval_physical_action_objective_receipt_id")==r["interval_physical_action_objective_receipt_id"] and det and immutable and all(refused))
  base=json.loads(POLICY.read_text());refused=[];muts=(lambda x:x["objective_terms"].pop("contact_risk"),lambda x:x["objective_terms"]["task_error"].__setitem__("normalization_scale_m_s",0.),lambda x:x["objective_terms"]["information_gain_credit"].__setitem__("weight",.05),lambda x:x["normalization"].__setitem__("sum_absolute_weights",.9),lambda x:x["aggregation"].__setitem__("one_record_per_reachable_path",False),lambda x:x["aggregation"].__setitem__("only_gate5_eligible_actions_evaluated",False),lambda x:x["failure_policy"].__setitem__("missing_path_or_term","ignore"),lambda x:x["claim_policy"].__setitem__("objective_evaluation_is_not_action_selection",False))
  for i,mut in enumerate(muts):
   z=copy.deepcopy(base);mut(z);p=td/f"attack-{i}.json";p.write_bytes(canonical(z))
   try:build(p);refused.append(False)
   except (IntervalPhysicalActionObjectivesError,ValueError,OSError):refused.append(True)
  ck("term_weight_aggregation_failure_and_claim_attacks_fail_closed",all(refused) and r["objective_evaluation_executed"] and not any(r[k] for k in ("action_selection_executed","proposal_emitted","visual_processing_performed","training_executed","hardware_dispatch_performed","safety_approval_received","deployment_approved","physical_execution_authorized")))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round654.interval-physical-action-objective-evidence.v1","round":654,"gate":6,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"round_654_gate5_evidence_identity":r["round_654_gate5_evidence_identity"],"round_654_gate5_constraint_receipt_id":r["round_654_gate5_constraint_receipt_id"],"round_654_gate3_reachable_sets_receipt_id":r["round_654_gate3_reachable_sets_receipt_id"],"round_654_gate2_intervention_receipt_id":r["round_654_gate2_intervention_receipt_id"],"interval_physical_action_objective_receipt_id":r["interval_physical_action_objective_receipt_id"],"eligible_action_count":r["eligible_action_count"],"total_path_objective_count":r["total_path_objective_count"],"robust_worst_case_costs":robust,"objective_evaluation_executed":True,"action_selection_executed":False,"proposal_emitted":False,"repository_fixture_only":True,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-654-interval-physical-action-objective-evidence.json").write_bytes(canonical(e));assert passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
