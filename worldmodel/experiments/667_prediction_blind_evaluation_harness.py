from __future__ import annotations
import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.variable_scene_reasoning_contract import canonical
RESULT=ROOT/"data/round-667-fresh-physical-prediction-blind-evaluation.json";RECEIPT="0644391594388beb70fac4a65abef78bb522c937137325c55c78099d88891d2b"
def main():
 r=json.loads(RESULT.read_text());h=r["roles"]["prediction_heldout"];s=r["roles"]["stress"];hm=h["metrics"];sm=s["metrics"];checks=[]
 def check(n,v):checks.append({"name":n,"passed":bool(v)})
 check("prediction_receipt_is_exact",r["prediction_evaluation_receipt_id"]==RECEIPT)
 u=dict(r);receipt=u.pop("prediction_evaluation_receipt_id");check("complete_result_is_content_addressed",receipt==hashlib.sha256(canonical(u)).hexdigest())
 check("heldout_and_stress_populations_are_exact",h["episode_count"]==64 and h["window_count"]==3520 and s["episode_count"]==32 and s["window_count"]==1760)
 check("all_eight_models_have_all_horizons",all(set(role["metrics"])=={"bounded_gated_hybrid","ungated_hybrid","learned_only","state_only","analytic_prior","persistence","train_only_linear_residual","action_permutation"} and all(set(v)=={"1","5","10"} for v in role["metrics"].values()) for role in (h,s)))
 check("gated_beats_analytic_all_nominal_horizons",all(hm["bounded_gated_hybrid"][x]["normalized_rmse"]<hm["analytic_prior"][x]["normalized_rmse"] for x in ("1","5","10")))
 check("gated_beats_learned_at_h1_and_h10",hm["bounded_gated_hybrid"]["1"]["normalized_rmse"]<hm["learned_only"]["1"]["normalized_rmse"] and hm["bounded_gated_hybrid"]["10"]["normalized_rmse"]<hm["learned_only"]["10"]["normalized_rmse"])
 check("round666_one_step_failure_is_resolved",hm["bounded_gated_hybrid"]["1"]["normalized_rmse"]/hm["learned_only"]["1"]["normalized_rmse"]<=.98)
 check("gated_does_not_meet_ungated_margin",not r["acceptance_criteria"]["gated_vs_ungated_h1"])
 check("action_dependence_and_contact_pass",r["acceptance_criteria"]["action_dependence"] and r["acceptance_criteria"]["contact"])
 check("nominal_uncertainty_coverage_passes",r["acceptance_criteria"]["uncertainty_coverage"] and h["uncertainty"]["empirical_episode_coverage"]>=.85)
 check("abstention_proxy_fails_retention_and_separation",not r["acceptance_criteria"]["abstention_retention"] and not r["acceptance_criteria"]["abstention_error_separation"])
 check("stress_hybrid_does_not_beat_analytic",not r["acceptance_criteria"]["stress"] and sm["bounded_gated_hybrid"]["1"]["normalized_rmse"]>sm["analytic_prior"]["1"]["normalized_rmse"])
 check("exactly_eight_of_twelve_criteria_pass",r["criteria_passed"]==sum(r["acceptance_criteria"].values())==8 and r["criteria_total"]==12)
 check("conjunctive_prediction_verdict_is_negative",not r["accepted"] and r["status"]=="prediction_branch_negative")
 check("targets_are_open_but_decision_outcomes_remain_closed",r["prediction_heldout_targets_opened"] and r["stress_targets_opened"] and not r["decision_outcomes_materialized"] and not r["decision_outcomes_opened"])
 check("no_learned_hardware_or_deployment_authority_exists",not r["learned_claim_authorized"] and not r["hardware_dispatch_performed"] and not r["deployment_approved"] and not r["physical_execution_authorized"])
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round667.prediction-blind-evaluation-evidence.v1","round":667,"gate":12,"status":"pass","scientific_verdict":"prediction_branch_negative","checks":checks,"checks_passed":passed,"checks_total":16,"prediction_evaluation_receipt_id":RECEIPT,"criteria_passed":8,"criteria_total":12,"prediction_heldout_targets_opened":True,"stress_targets_opened":True,"decision_outcomes_materialized":False,"decision_outcomes_opened":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-667-prediction-blind-evaluation-evidence.json").write_bytes(canonical(e));assert len(checks)==passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
