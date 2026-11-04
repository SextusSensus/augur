from __future__ import annotations
import hashlib,json
from pathlib import Path
import numpy as np
from src.round678_comparison_providers import TASKS
from src.round678_round676_adapter import FrozenRound676EnsembleAdapter
from src.round679_closed_loop_decision import run_closed_loop_episode,write_report
from src.round714_corrected_two_step_planner import Round714CorrectedTwoStepPlanner
def main()->None:
 root=Path(__file__).resolve().parent;planner=Round714CorrectedTwoStepPlanner(root);adapter=FrozenRound676EnsembleAdapter(root);episodes=[]
 for ti,task in enumerate(TASKS):
  for ei in range(12):episodes.append(run_closed_loop_episode(root,adapter,task,714000+ti*10000+ei,8,ei,8,0,planner.score))
 traces=[r for e in episodes for r in e["trace"]];rg=np.asarray([r["selected_oracle_regret"] for r in traces]);av=np.asarray([r["selected_true_advantage"] for r in traces]);per={}
 for task in TASKS:
  rows=[r for e in episodes if e["task"]==task for r in e["trace"]];rr=np.asarray([r["selected_oracle_regret"] for r in rows]);aa=np.asarray([r["selected_true_advantage"] for r in rows]);per[task]={"decision_count":len(rows),"epsilon_optimal_rate":float(np.mean(rr<=.005)),"mean_selected_true_advantage":float(np.mean(aa)),"mean_selected_oracle_regret":float(np.mean(rr))}
 report={"schema":"worldmodel.round714.corrected-two-step-development-report.v1","round":714,"status":"development_campaign_complete_pending_independent_verification","model_artifact_id":planner.artifact_id,"base_model_artifact_id":planner.base_model_artifact_id,"corrector_artifact_id":planner.corrector.artifact_id,"preregistration_sha256":planner.preregistration_sha256,"base_seed":714000,"episode_count":36,"decision_count":len(traces),"task_count":3,"epsilon_optimal_decision_rate":float(np.mean(rg<=.005)),"mean_selected_true_advantage":float(np.mean(av)),"mean_selected_oracle_regret":float(np.mean(rg)),"task_metrics":per,"episodes_with_multiple_selected_actions":sum(e["distinct_selected_action_count"]>1 for e in episodes),"all_decisions_pre_outcome":all(e["all_decisions_pre_outcome"] for e in episodes),"all_permutation_checks_passed":all(e["all_permutation_checks_passed"] for e in episodes),"all_counterfactuals_postfreeze":all(e["all_counterfactuals_opened_after_decision_freeze"] for e in episodes),"selection_rule":"maximum_fieldwise_corrected_depth_two_terminal_utility","rollout_depth":2,"new_trainable_parameter_source":"Round713 verified safety ensemble","learned_policy_or_value_head_used":False,"round713_validation_used_for_training_or_tuning":False,"round684_access_count":0,"hardware_dispatch_count":0,"image_video_or_3d_generation_used":False,"episodes":episodes};report["report_id"]=hashlib.sha256(json.dumps(report,sort_keys=True,separators=(",",":")).encode()).hexdigest();path=root/"build-round714-corrected-two-step-development/development-campaign.json";write_report(path,report);print(json.dumps({k:report[k] for k in ("status","episode_count","decision_count","epsilon_optimal_decision_rate","mean_selected_true_advantage","mean_selected_oracle_regret","episodes_with_multiple_selected_actions","task_metrics","report_id")},indent=2))
if __name__=="__main__":main()
