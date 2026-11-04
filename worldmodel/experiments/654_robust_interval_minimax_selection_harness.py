from __future__ import annotations
import copy,hashlib,json,math,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.robust_interval_minimax_selection import RobustIntervalMinimaxSelectionError,compile_robust_interval_minimax_selection
from src.nonlocal_tetrahedral_chain_contract import canonical
G6=ROOT/"data/round-654-interval-physical-action-objective-evidence.json";OBJ=ROOT/"data/round-654-interval-physical-action-objective-certificate.json";CON=ROOT/"data/round-654-terminal-reachable-cell-constraint-certificate.json";POL=ROOT/"specs/round654_gate7_robust_interval_minimax_selection_policy.json"
def build(g6=G6,obj=OBJ,con=CON,pol=POL):return compile_robust_interval_minimax_selection(g6,obj,con,pol)
def main()->int:
 inputs=(G6,OBJ,CON,POL);before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs};r=build();checks=[]
 def ck(n,v):checks.append({"name":n,"passed":bool(v)})
 ck("gate6_evidence_identity_and_receipt_are_self_verified",r["round_654_gate6_evidence_identity"]=="a93889ddaae0c0c339369ac7101e45d9075241c1fd787c9696da5d9584cdfa78" and r["round_654_gate6_objective_receipt_id"]=="10e17230038041ab0fac2f19ee9e108445271bc4d44711609bd907e955bfde17")
 ck("gate5_constraint_artifact_receipt_is_recomputed",r["round_654_gate5_constraint_receipt_id"]=="d78dbe20cfff3eead4232135f99b625748e8eb959d22a37111b2f348e2c4993f")
 ck("complete_three_action_and_435_path_objective_set_is_bound",r["eligible_action_ids"]==["reverse","hold","forward"] and r["eligible_action_count"]==3 and r["total_path_objective_count"]==435)
 scores={x["action_id"]:x["robust_worst_case_cost"] for x in r["robust_ranking"]};ck("decision_scores_equal_certified_action_upper_bounds",scores=={"forward":0.3704000000000025,"hold":0.4200000000000004,"reverse":0.6200000000000007})
 ck("robust_ranking_uses_worst_case_not_optimistic_lower_bound",[x["action_id"] for x in r["robust_ranking"]]==["forward","hold","reverse"] and r["decision_score_semantics"]=="singleton_robust_worst_case_cost")
 expected_gap=scores["hold"]-scores["forward"];ck("winner_runner_up_margin_is_recomputed",math.isclose(r["selection_margin"],expected_gap,rel_tol=0,abs_tol=1e-15) and r["selection_margin"]>=r["required_runner_up_margin"])
 ck("forward_is_selected_under_frozen_minimax_rule",r["selection_verdict"]=="select" and r["selected_action_id"]=="forward" and r["selection_reason"]=="robust_runner_up_margin_certified")
 ck("all_pairwise_robust_gaps_are_explicit",len(r["pairwise_robust_cost_gaps"])==3 and all(x["robust_cost_gap"]>0 for x in r["pairwise_robust_cost_gaps"]))
 ck("stricter_margin_control_abstains_without_fallback",r["insufficient_margin_control"]["verdict"]=="abstain" and r["insufficient_margin_control"]["selected_action_id"] is None)
 ck("exact_tie_control_abstains_without_lexical_tiebreak",r["exact_tie_control"]["verdict"]=="abstain" and r["exact_tie_control"]["selected_action_id"] is None)
 ck("selection_remains_advisory_and_emits_no_proposal",r["action_selection_executed"] and r["selection_advisory_only"] and not r["proposal_emitted"])
 with tempfile.TemporaryDirectory(prefix="wm654-g7-") as t:
  td=Path(t);out=td/"nested/selection.json";run=subprocess.run([sys.executable,str(ROOT/"build_robust_interval_minimax_selection.py"),"--gate6",str(G6),"--objectives",str(OBJ),"--constraints",str(CON),"--policy",str(POL),"--output",str(out)],cwd=ROOT,capture_output=True,text=True,timeout=60);cli=json.loads(out.read_text()) if out.is_file() else {};ck("cli_is_deterministic_and_inputs_are_immutable",run.returncode==0 and cli.get("robust_interval_minimax_selection_receipt_id")==r["robust_interval_minimax_selection_receipt_id"] and build()["robust_interval_minimax_selection_receipt_id"]==r["robust_interval_minimax_selection_receipt_id"] and before=={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs})
  refused=[]
  for name,mut in (("missing",lambda z:z["action_objectives"].pop()),("lower-winner",lambda z:z["action_objectives"][0]["action_total_cost_hull"].__setitem__(0,-99.)),("upper",lambda z:z["action_objectives"][2].__setitem__("robust_worst_case_cost",-1.)),("nan",lambda z:z["action_objectives"][0].__setitem__("robust_worst_case_cost",float("nan")))):
   z=json.loads(OBJ.read_text());mut(z);p=td/f"obj-{name}.json";p.write_text(json.dumps(z,separators=(",",":")))
   try:build(obj=p);refused.append(False)
   except (RobustIntervalMinimaxSelectionError,ValueError,OSError):refused.append(True)
  ck("missing_optimistic_mutated_and_nonfinite_objectives_fail_closed",all(refused))
  base=json.loads(POL.read_text());refused=[]
  muts=(lambda z:z["decision_rule"].__setitem__("required_runner_up_margin",0.),lambda z:z["decision_rule"].__setitem__("tie_or_insufficient_margin","select_first"),lambda z:z["decision_rule"].__setitem__("all_reachable_paths_required",False),lambda z:z["interpretation"].__setitem__("lower_bounds_must_not_determine_winner",False),lambda z:z["claim_policy"].__setitem__("selection_is_not_proposal",False))
  for i,mut in enumerate(muts):
   z=copy.deepcopy(base);mut(z);p=td/f"policy-{i}.json";p.write_bytes(canonical(z))
   try:build(pol=p);refused.append(False)
   except (RobustIntervalMinimaxSelectionError,ValueError,OSError):refused.append(True)
  ck("margin_completeness_interpretation_and_claim_attacks_fail_closed",all(refused))
  z=json.loads(CON.read_text());z["eligible_action_ids"]=[];p=td/"empty.json";p.write_bytes(canonical(z))
  try:build(con=p);empty_refused=False
  except (RobustIntervalMinimaxSelectionError,ValueError,OSError):empty_refused=True
  ck("stale_receipt_empty_eligibility_substitution_is_refused",empty_refused)
 ck("training_dispatch_safety_deployment_and_execution_authority_remain_false",not any(r[k] for k in ("proposal_emitted","visual_processing_performed","training_executed","hardware_dispatch_performed","safety_approval_received","deployment_approved","physical_execution_authorized")))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round654.robust-interval-minimax-selection-evidence.v1","round":654,"gate":7,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"round_654_gate6_evidence_identity":r["round_654_gate6_evidence_identity"],"round_654_gate6_objective_receipt_id":r["round_654_gate6_objective_receipt_id"],"round_654_gate5_constraint_receipt_id":r["round_654_gate5_constraint_receipt_id"],"robust_interval_minimax_selection_receipt_id":r["robust_interval_minimax_selection_receipt_id"],"selected_action_id":r["selected_action_id"],"selection_margin":r["selection_margin"],"action_selection_executed":True,"selection_advisory_only":True,"proposal_emitted":False,"repository_fixture_only":True,"visual_processing_performed":False,"training_executed":False,"hardware_dispatch_performed":False,"safety_approval_received":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-654-robust-interval-minimax-selection-evidence.json").write_bytes(canonical(e));assert passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
