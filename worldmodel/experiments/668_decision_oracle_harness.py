from __future__ import annotations
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.variable_scene_reasoning_contract import canonical
RESULT=ROOT/"data/round-668-feasible-robust-decision-oracle.json";OUTCOMES=ROOT/"data/round-668-feasible-robust-decision-outcomes.npz";RECEIPT="8b3571526bbe6ce5ba03db6b609f4af948fb5a1911db48355142f3124c4efafa";OUTCOME_SHA="f47f88f3166b082fe583f3688389b644ddc3dba437131effc7270bcfaa7deec7"
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
 result=json.loads(RESULT.read_text());before={str(path):sha(path) for path in (RESULT,OUTCOMES)};metrics=result["metrics"];checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 check("oracle_receipt_is_exact",result["decision_oracle_receipt_id"]==RECEIPT)
 body=dict(result);receipt=body.pop("decision_oracle_receipt_id");check("complete_result_is_content_addressed",receipt==hashlib.sha256(canonical(body)).hexdigest())
 check("outcome_artifact_is_exact",result["outcome_artifact"]["sha256"]==sha(OUTCOMES)==OUTCOME_SHA)
 check("all_1536_outcomes_are_present",result["scene_count"]==96 and result["candidate_count"]==16 and result["candidate_horizon"]==80 and result["simulator_outcome_count"]==1536)
 check("prefix_replay_is_bit_exact",result["maximum_prefix_replay_abs_error"]==0.)
 check("all_seven_selectors_have_metrics",set(metrics)=={"vector_gated_hybrid","scalar_gated_hybrid","ungated_hybrid","analytic_prior","learned_only","persistence","random_choice"})
 check("analytic_and_persistence_success_are_substantial",metrics["analytic_prior"]["success_rate"]==metrics["persistence"]["success_rate"]==.6041666666666666)
 check("vector_selector_has_zero_success",metrics["vector_gated_hybrid"]["success_rate"]==0.)
 check("vector_loses_to_analytic_distance",metrics["vector_gated_hybrid"]["mean_realized_goal_distance"]>metrics["analytic_prior"]["mean_realized_goal_distance"])
 check("vector_loses_to_learned_distance",metrics["vector_gated_hybrid"]["mean_realized_goal_distance"]>metrics["learned_only"]["mean_realized_goal_distance"])
 check("vector_loses_to_random_distance",metrics["vector_gated_hybrid"]["mean_realized_goal_distance"]>metrics["random_choice"]["mean_realized_goal_distance"])
 check("all_selectors_have_zero_constraint_violations",all(row["constraint_violation_rate"]==0 for row in metrics.values()))
 check("exactly_one_of_six_decision_criteria_passes",result["criteria_passed"]==sum(result["acceptance_criteria"].values())==1 and result["criteria_total"]==6)
 check("conjunctive_decision_verdict_is_negative",not result["accepted"] and result["status"]=="decision_branch_negative")
 check("outcomes_are_open_without_model_or_hardware_authority",result["decision_outcomes_materialized"] and result["decision_outcomes_opened"] and not any(result[n] for n in ("learned_claim_authorized","hardware_dispatch_performed","deployment_approved","physical_execution_authorized")))
 with tempfile.TemporaryDirectory(prefix="wm668-g15-") as directory:
  root=Path(directory);outcomes=root/OUTCOMES.name;output=root/RESULT.name;run=subprocess.run([sys.executable,str(ROOT/"execute_feasible_robust_decision_oracle.py"),"--outcomes",str(outcomes),"--output",str(output)],cwd=ROOT,capture_output=True,text=True,timeout=600);check("full_oracle_replay_is_byte_identical_and_source_results_immutable",run.returncode==0 and outcomes.read_bytes()==OUTCOMES.read_bytes() and output.read_bytes()==RESULT.read_bytes() and before=={str(path):sha(path) for path in (RESULT,OUTCOMES)})
 passed=sum(row["passed"] for row in checks);e={"schema":"worldmodel.round668.decision-oracle-evidence.v1","round":668,"gate":15,"status":"pass" if passed==16 else "fail","scientific_verdict":"decision_branch_negative","checks":checks,"checks_passed":passed,"checks_total":16,"decision_oracle_receipt_id":RECEIPT,"simulator_outcome_count":1536,"criteria_passed":1,"criteria_total":6,"decision_outcomes_materialized":True,"decision_outcomes_opened":True,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-668-decision-oracle-evidence.json").write_bytes(canonical(e));assert len(checks)==passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
