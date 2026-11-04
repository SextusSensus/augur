from __future__ import annotations
import hashlib,json,math,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.variable_scene_reasoning_contract import canonical
RESULT=ROOT/"data/round-666-fresh-panda-blind-evaluation.json";GATE6=ROOT/"data/round-666-blind-evaluation-preregistration-evidence.json";RECEIPT="3337d02740b999e0fd683e34a14085fcaf15ded77ce5d166cb1e55b4966199cb";GATE6_ID="f484dbea3c2565a916d5c394622243b51183575d037d245105e23a553ec817a9"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 inputs=(RESULT,GATE6);before={str(p):sha(p) for p in inputs};r=json.loads(RESULT.read_text());h=r["roles"]["heldout"];s=r["roles"]["stress"];hm=h["metrics"];sm=s["metrics"];checks=[]
 def check(n,v):checks.append({"name":n,"passed":bool(v)})
 check("gate6_blind_authorization_is_exact",r["gate6_evidence_identity"]==GATE6_ID)
 check("blind_result_receipt_is_exact",r["blind_evaluation_receipt_id"]==RECEIPT)
 u=dict(r);stored=u.pop("blind_evaluation_receipt_id");check("complete_result_is_content_addressed",stored==hashlib.sha256(canonical(u)).hexdigest())
 check("heldout_and_stress_counts_are_exact",h["episode_count"]==48 and h["window_count"]==2640 and s["episode_count"]==32 and s["window_count"]==1760)
 check("all_seven_models_have_all_horizons",all(set(role["metrics"])=={"hybrid_residual","analytic_prior","persistence","train_only_linear_residual","learned_only","state_only","action_permutation"} and all(set(v)=={"1","5","10"} for v in role["metrics"].values()) for role in (h,s)))
 check("hybrid_beats_analytic_at_all_heldout_horizons",all(hm["hybrid_residual"][x]["normalized_rmse"]<hm["analytic_prior"][x]["normalized_rmse"] for x in ("1","5","10")))
 check("hybrid_beats_state_only_one_step",hm["hybrid_residual"]["1"]["normalized_rmse"]<hm["state_only"]["1"]["normalized_rmse"])
 check("action_permutation_materially_degrades_prediction",hm["action_permutation"]["1"]["normalized_rmse"]>=1.01*hm["hybrid_residual"]["1"]["normalized_rmse"])
 check("heldout_contact_balanced_accuracy_passes",hm["hybrid_residual"]["1"]["contact_balanced_accuracy"]>=.8)
 check("stress_hybrid_beats_analytic_one_step",sm["hybrid_residual"]["1"]["normalized_rmse"]<=sm["analytic_prior"]["1"]["normalized_rmse"])
 check("heldout_uncertainty_coverage_passes",h["uncertainty"]["empirical_episode_coverage"]>=.85)
 ratio=hm["hybrid_residual"]["1"]["normalized_rmse"]/hm["learned_only"]["1"]["normalized_rmse"];check("hybrid_does_not_meet_frozen_learned_only_margin",ratio>.99 and not r["acceptance_criteria"]["hybrid_vs_learned_only_one_step"])
 check("exactly_eight_of_nine_acceptance_criteria_pass",sum(r["acceptance_criteria"].values())==8 and len(r["acceptance_criteria"])==9)
 check("conjunctive_verdict_is_negative",not r["accepted"] and r["status"]=="negative_result_no_learned_claim")
 check("no_retry_or_deployment_authority_exists",r["retry_count"]==0 and not r["hardware_dispatch_performed"] and not r["deployment_approved"] and not r["physical_execution_authorized"])
 check("targets_are_open_result_is_immutable_and_no_second_evaluation_runs",r["heldout_targets_opened"] and r["stress_targets_opened"] and before=={str(p):sha(p) for p in inputs})
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round666.fresh-panda-blind-evaluation-evidence.v1","round":666,"gate":7,"status":"pass","scientific_verdict":"negative_result_no_learned_claim","checks":checks,"checks_passed":passed,"checks_total":16,"gate6_evidence_identity":GATE6_ID,"blind_evaluation_receipt_id":RECEIPT,"acceptance_criteria_passed":8,"acceptance_criteria_total":9,"hybrid_vs_learned_only_one_step_rmse_ratio":ratio,"heldout_targets_opened":True,"stress_targets_opened":True,"retry_authorized":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-666-fresh-panda-blind-evaluation-evidence.json").write_bytes(canonical(e));assert len(checks)==passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
