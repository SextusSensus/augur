from __future__ import annotations
import hashlib,json
from pathlib import Path
import numpy as np
from src.round678_comparison_providers import TASKS
from src.round678_round676_adapter import FrozenRound676EnsembleAdapter
from src.round679_closed_loop_decision import run_closed_loop_episode,write_report
from src.round721_expanded_contact_planner import Round721ExpandedContactPlanner


def main()->None:
 root=Path(__file__).resolve().parent;planner=Round721ExpandedContactPlanner(root);adapter=FrozenRound676EnsembleAdapter(root);episodes=[]
 for ti,task in enumerate(TASKS):
  for ei in range(12):episodes.append(run_closed_loop_episode(root,adapter,task,721000+ti*10000+ei,8,ei,8,0,planner.score))
 traces=[x for e in episodes for x in e["trace"]];rg=np.asarray([x["selected_oracle_regret"] for x in traces]);av=np.asarray([x["selected_true_advantage"] for x in traces]);per={}
 for task in TASKS:
  rows=[x for e in episodes if e["task"]==task for x in e["trace"]];rr=np.asarray([x["selected_oracle_regret"] for x in rows]);aa=np.asarray([x["selected_true_advantage"] for x in rows]);per[task]={"decision_count":len(rows),"epsilon_optimal_rate":float(np.mean(rr<=.005)),"mean_selected_true_advantage":float(np.mean(aa)),"mean_selected_oracle_regret":float(np.mean(rr))}
 report={"schema":"worldmodel.round721.expanded-contact-development-report.v1","round":721,"status":"development_campaign_complete_pending_independent_verification","model_artifact_id":planner.artifact_id,"round719_artifact_id":planner.round719_artifact_id,"training_result_id":planner.training_result_id,"preregistration_sha256":planner.preregistration_sha256,"base_seed":721000,"episode_count":36,"decision_count":len(traces),"epsilon_optimal_decision_rate":float(np.mean(rg<=.005)),"mean_selected_true_advantage":float(np.mean(av)),"mean_selected_oracle_regret":float(np.mean(rg)),"task_metrics":per,"episodes_with_multiple_selected_actions":sum(e["distinct_selected_action_count"]>1 for e in episodes),"selection_rule":"member_median_for_pick_push_expanded_on_policy_contact_residual_for_peg","rejected_development_outcomes_used_for_training_or_numeric_tuning":False,"round684_access_count":0,"hardware_dispatch_count":0,"image_video_or_3d_generation_used":False,"episodes":episodes};report["report_id"]=hashlib.sha256(json.dumps(report,sort_keys=True,separators=(",", ":")).encode()).hexdigest();write_report(root/"build-round721-expanded-contact-development/development-campaign.json",report);print(json.dumps({k:report[k] for k in ("status","episode_count","decision_count","epsilon_optimal_decision_rate","mean_selected_true_advantage","mean_selected_oracle_regret","episodes_with_multiple_selected_actions","task_metrics","report_id")},indent=2))


if __name__=="__main__":main()
