from __future__ import annotations
import hashlib,json
from pathlib import Path
import numpy as np
from src.round678_comparison_providers import TASKS
from src.round678_round676_adapter import FrozenRound676EnsembleAdapter
from src.round679_closed_loop_decision import run_closed_loop_episode,write_report
from src.round716_consensus_anchored_planner import Round716ConsensusAnchoredPlanner
def main()->None:
 root=Path(__file__).resolve().parent;planner=Round716ConsensusAnchoredPlanner(root);adapter=FrozenRound676EnsembleAdapter(root);episodes=[]
 for ti,task in enumerate(TASKS):
  for ei in range(12):episodes.append(run_closed_loop_episode(root,adapter,task,716000+ti*10000+ei,8,ei,8,0,planner.score))
 traces=[r for e in episodes for r in e["trace"]];rg=np.asarray([r["selected_oracle_regret"] for r in traces]);av=np.asarray([r["selected_true_advantage"] for r in traces]);per={}
 for task in TASKS:
  rows=[r for e in episodes if e["task"]==task for r in e["trace"]];rr=np.asarray([r["selected_oracle_regret"] for r in rows]);aa=np.asarray([r["selected_true_advantage"] for r in rows]);per[task]={"decision_count":len(rows),"epsilon_optimal_rate":float(np.mean(rr<=.005)),"mean_selected_true_advantage":float(np.mean(aa)),"mean_selected_oracle_regret":float(np.mean(rr))}
 report={"schema":"worldmodel.round716.consensus-anchored-development-report.v1","round":716,"status":"development_campaign_complete_pending_independent_verification","model_artifact_id":planner.artifact_id,"round715_artifact_id":planner.round715_artifact_id,"preregistration_sha256":planner.preregistration_sha256,"base_seed":716000,"episode_count":36,"decision_count":len(traces),"task_count":3,"epsilon_optimal_decision_rate":float(np.mean(rg<=.005)),"mean_selected_true_advantage":float(np.mean(av)),"mean_selected_oracle_regret":float(np.mean(rg)),"task_metrics":per,"episodes_with_multiple_selected_actions":sum(e["distinct_selected_action_count"]>1 for e in episodes),"all_decisions_pre_outcome":all(e["all_decisions_pre_outcome"] for e in episodes),"all_permutation_checks_passed":all(e["all_permutation_checks_passed"] for e in episodes),"all_counterfactuals_postfreeze":all(e["all_counterfactuals_opened_after_decision_freeze"] for e in episodes),"selection_rule":"unanimous_corrected_depth_two_winner_within_point005_one_step_band_else_one_step","rollout_depth":2,"one_step_epsilon_band":.005,"depth_consensus_required":True,"round715_records_used_for_training_or_numeric_tuning":False,"round684_access_count":0,"hardware_dispatch_count":0,"image_video_or_3d_generation_used":False,"episodes":episodes};report["report_id"]=hashlib.sha256(json.dumps(report,sort_keys=True,separators=(",",":")).encode()).hexdigest();path=root/"build-round716-consensus-anchored-development/development-campaign.json";write_report(path,report);print(json.dumps({k:report[k] for k in ("status","episode_count","decision_count","epsilon_optimal_decision_rate","mean_selected_true_advantage","mean_selected_oracle_regret","episodes_with_multiple_selected_actions","task_metrics","report_id")},indent=2))
if __name__=="__main__":main()
