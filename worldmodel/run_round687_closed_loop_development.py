from __future__ import annotations
import hashlib,json
from pathlib import Path
import numpy as np
from src.round678_comparison_providers import TASKS
from src.round678_round676_adapter import FrozenRound676EnsembleAdapter
from src.round679_closed_loop_decision import run_closed_loop_episode,write_report
from src.round686_integrated_set_scorer import Round686IntegratedSetScorer
def main()->None:
 root=Path(__file__).resolve().parent;scorer=Round686IntegratedSetScorer(root);adapter=FrozenRound676EnsembleAdapter(root);episodes=[]
 for ti,task in enumerate(TASKS):
  for ei in range(12):episodes.append(run_closed_loop_episode(root,adapter,task,687000+ti*10000+ei,8,ei,8,0,scorer.score))
 traces=[r for e in episodes for r in e["trace"]];rg=np.asarray([r["selected_oracle_regret"] for r in traces]);av=np.asarray([r["selected_true_advantage"] for r in traces]);per={}
 for task in TASKS:
  rows=[r for e in episodes if e["task"]==task for r in e["trace"]];r=np.asarray([x["selected_oracle_regret"] for x in rows]);a=np.asarray([x["selected_true_advantage"] for x in rows]);per[task]={"decision_count":len(rows),"epsilon_optimal_rate":float(np.mean(r<=.005)),"mean_selected_true_advantage":float(np.mean(a)),"mean_selected_oracle_regret":float(np.mean(r))}
 report={"schema":"worldmodel.round687.closed-loop-development-report.v1","round":687,"status":"development_campaign_complete_pending_independent_verification","model_artifact_id":scorer.artifact_id,"base_seed":687000,"episode_count":36,"decision_count":len(traces),"task_count":3,"epsilon_optimal_decision_rate":float(np.mean(rg<=.005)),"mean_selected_true_advantage":float(np.mean(av)),"mean_selected_oracle_regret":float(np.mean(rg)),"task_metrics":per,"episodes_with_multiple_selected_actions":sum(e["distinct_selected_action_count"]>1 for e in episodes),"all_decisions_pre_outcome":all(e["all_decisions_pre_outcome"] for e in episodes),"all_permutation_checks_passed":all(e["all_permutation_checks_passed"] for e in episodes),"all_counterfactuals_postfreeze":all(e["all_counterfactuals_opened_after_decision_freeze"] for e in episodes),"round682_683_685_evaluation_access_count":0,"round684_access_count":0,"hardware_dispatch_count":0,"image_video_or_3d_generation_used":False,"episodes":episodes};report["report_id"]=hashlib.sha256(json.dumps(report,sort_keys=True,separators=(",",":")).encode()).hexdigest();path=root/"build-round687-regret-development/development-campaign.json";write_report(path,report);print(json.dumps({k:report[k] for k in ("status","episode_count","decision_count","epsilon_optimal_decision_rate","mean_selected_true_advantage","mean_selected_oracle_regret","episodes_with_multiple_selected_actions","task_metrics","report_id")},indent=2))
if __name__=="__main__":main()
