from __future__ import annotations
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.variable_scene_reasoning_contract import canonical
RESULT=ROOT/"data/round-667-fresh-physical-decision-oracle.json";OUTCOMES=ROOT/"data/round-667-fresh-physical-decision-outcomes.npz";RECEIPT="5e93c25953d43782c823a4cdef6b491a631ccbe484d3b7528fd0018c7d059539";OUTCOME_SHA="401f5a7a15fdc884adf1f5997323e10d23ef565bfc58219e67c0eafd9e2124e8"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 r=json.loads(RESULT.read_text());before={str(p):sha(p) for p in (RESULT,OUTCOMES)};m=r["metrics"];checks=[]
 def check(n,v):checks.append({"name":n,"passed":bool(v)})
 check("decision_oracle_receipt_is_exact",r["decision_oracle_receipt_id"]==RECEIPT)
 u=dict(r);receipt=u.pop("decision_oracle_receipt_id");check("complete_result_is_content_addressed",receipt==hashlib.sha256(canonical(u)).hexdigest())
 check("outcome_artifact_is_exact",r["outcome_artifact"]["sha256"]==sha(OUTCOMES)==OUTCOME_SHA)
 check("all_576_outcomes_are_present",r["scene_count"]==64 and r["candidate_count"]==9 and r["simulator_outcome_count"]==576)
 check("prefix_replay_is_bit_exact",r["maximum_prefix_replay_abs_error"]==0.)
 check("all_five_selectors_have_metrics",set(m)=={"bounded_gated_hybrid","analytic_prior","learned_only","persistence","random_choice"})
 check("gated_beats_analytic_realized_distance",m["bounded_gated_hybrid"]["mean_realized_goal_distance"]<m["analytic_prior"]["mean_realized_goal_distance"])
 check("gated_beats_analytic_oracle_regret",m["bounded_gated_hybrid"]["mean_regret_to_oracle"]<m["analytic_prior"]["mean_regret_to_oracle"])
 check("gated_does_not_beat_learned_realized_distance",m["bounded_gated_hybrid"]["mean_realized_goal_distance"]>m["learned_only"]["mean_realized_goal_distance"])
 check("random_choice_is_best_realized_selector",m["random_choice"]["mean_realized_goal_distance"]==min(x["mean_realized_goal_distance"] for x in m.values()))
 check("candidate_task_has_zero_success_for_all_selectors",all(x["success_rate"]==0 for x in m.values()))
 check("candidate_task_has_zero_constraint_violations",all(x["constraint_violation_rate"]==0 for x in m.values()))
 check("exactly_three_of_five_decision_criteria_pass",r["criteria_passed"]==sum(r["acceptance_criteria"].values())==3 and r["criteria_total"]==5)
 check("conjunctive_decision_verdict_is_negative",not r["accepted"] and r["status"]=="decision_branch_negative")
 check("outcomes_are_open_without_model_or_hardware_authority",r["decision_outcomes_materialized"] and r["decision_outcomes_opened"] and not r["learned_claim_authorized"] and not r["hardware_dispatch_performed"] and not r["deployment_approved"] and not r["physical_execution_authorized"])
 with tempfile.TemporaryDirectory(prefix="wm667-g14-") as temp:
  root=Path(temp);outcomes=root/OUTCOMES.name;result=root/RESULT.name;run=subprocess.run([sys.executable,str(ROOT/"execute_fresh_physical_decision_oracle.py"),"--outcomes",str(outcomes),"--output",str(result)],cwd=ROOT,capture_output=True,text=True,timeout=180);check("full_oracle_replay_is_byte_identical_and_source_results_immutable",run.returncode==0 and outcomes.read_bytes()==OUTCOMES.read_bytes() and result.read_bytes()==RESULT.read_bytes() and before=={str(p):sha(p) for p in (RESULT,OUTCOMES)})
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round667.decision-oracle-evidence.v1","round":667,"gate":14,"status":"pass","scientific_verdict":"decision_branch_negative","checks":checks,"checks_passed":passed,"checks_total":16,"decision_oracle_receipt_id":RECEIPT,"simulator_outcome_count":576,"criteria_passed":3,"criteria_total":5,"decision_outcomes_materialized":True,"decision_outcomes_opened":True,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-667-decision-oracle-evidence.json").write_bytes(canonical(e));assert len(checks)==passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
