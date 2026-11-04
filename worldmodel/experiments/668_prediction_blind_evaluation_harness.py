from __future__ import annotations
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.variable_scene_reasoning_contract import canonical
RESULT=ROOT/"data/round-668-robust-prediction-blind-evaluation.json";RECEIPT="bcc4b2198b772dd03a4f1d298228625dd0cc5fa14de6f44d93dac458745d5e55"
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
 result=json.loads(RESULT.read_text());before=sha(RESULT);held=result["roles"]["prediction_heldout"];stress=result["roles"]["stress"];criteria=result["acceptance_criteria"];checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 check("evaluation_receipt_is_exact",result["prediction_evaluation_receipt_id"]==RECEIPT)
 body=dict(result);receipt=body.pop("prediction_evaluation_receipt_id");check("complete_result_is_content_addressed",receipt==hashlib.sha256(canonical(body)).hexdigest())
 check("protected_populations_are_exact",held["episode_count"]==96 and held["window_count"]==5856 and stress["episode_count"]==64 and stress["window_count"]==3904)
 check("ten_of_seventeen_result_is_preserved",result["criteria_passed"]==sum(criteria.values())==10 and result["criteria_total"]==17)
 check("vector_beats_analytic_at_all_nominal_horizons",all(criteria[f"vector_vs_analytic_h{horizon}"] for horizon in (1,5,10,20)))
 check("vector_beats_learned_only_at_h1_and_h20",criteria["vector_vs_learned_h1"] and criteria["vector_vs_learned_h20"])
 check("vector_loses_frozen_scalar_margin",not criteria["vector_vs_scalar_h1"] and held["metrics"]["vector_gated_hybrid"]["1"]["normalized_rmse"]>held["metrics"]["scalar_gated_hybrid"]["1"]["normalized_rmse"])
 check("vector_loses_frozen_ungated_margin",not criteria["vector_vs_ungated_h1"] and held["metrics"]["vector_gated_hybrid"]["1"]["normalized_rmse"]>held["metrics"]["ungated_hybrid"]["1"]["normalized_rmse"])
 check("stress_prediction_fails_analytic_comparisons",not criteria["stress_h1"] and not criteria["stress_h20"])
 check("action_dependence_and_contact_pass",criteria["action_dependence"] and criteria["contact"])
 check("heldout_coverage_and_retention_pass",criteria["heldout_coverage"] and criteria["abstention_retention"] and held["uncertainty"]["trajectory_coverage"]==.8854166666666666 and held["abstention"]["retention_fraction"]==.90625)
 check("stress_coverage_fails",not criteria["stress_coverage"] and stress["uncertainty"]["trajectory_coverage"]==.296875)
 check("uncertainty_error_separation_and_ordering_fail",not criteria["abstention_error_separation"] and not criteria["selective_risk_ordering"])
 check("conjunctive_prediction_verdict_is_negative",not result["accepted"] and result["status"]=="prediction_branch_negative")
 check("decision_outcomes_and_authority_remain_absent",not any(result[n] for n in ("decision_outcomes_materialized","decision_outcomes_opened","learned_claim_authorized","hardware_dispatch_performed","deployment_approved","physical_execution_authorized")))
 with tempfile.TemporaryDirectory(prefix="wm668-g13-") as directory:
  output=Path(directory)/RESULT.name;run=subprocess.run([sys.executable,str(ROOT/"evaluate_feasible_robust_prediction_blind.py"),"--output",str(output)],cwd=ROOT,capture_output=True,text=True,timeout=180);check("full_blind_evaluation_replay_is_byte_identical_and_source_result_immutable",run.returncode==0 and output.read_bytes()==RESULT.read_bytes() and before==sha(RESULT))
 passed=sum(row["passed"] for row in checks);e={"schema":"worldmodel.round668.prediction-blind-evaluation-evidence.v1","round":668,"gate":13,"status":"pass" if passed==16 else "fail","scientific_verdict":"prediction_branch_negative","checks":checks,"checks_passed":passed,"checks_total":16,"prediction_evaluation_receipt_id":RECEIPT,"criteria_passed":10,"criteria_total":17,"prediction_heldout_targets_opened":True,"stress_targets_opened":True,"decision_outcomes_materialized":False,"decision_outcomes_opened":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-668-prediction-blind-evaluation-evidence.json").write_bytes(canonical(e));assert len(checks)==passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
