from __future__ import annotations
import hashlib, json
from pathlib import Path
import numpy as np
from src.round678_comparison_providers import TASKS
from src.round678_round676_adapter import FrozenRound676EnsembleAdapter
from src.round679_closed_loop_decision import run_closed_loop_episode, write_report
from src.round719_contact_hybrid_planner import Round719ContactHybridPlanner


def main() -> None:
    root=Path(__file__).resolve().parent; planner=Round719ContactHybridPlanner(root); adapter=FrozenRound676EnsembleAdapter(root); episodes=[]
    for ti,task in enumerate(TASKS):
        for ei in range(12): episodes.append(run_closed_loop_episode(root,adapter,task,719000+ti*10000+ei,8,ei,8,0,planner.score))
    traces=[row for episode in episodes for row in episode["trace"]]; regrets=np.asarray([row["selected_oracle_regret"] for row in traces]); advantages=np.asarray([row["selected_true_advantage"] for row in traces]); per={}
    for task in TASKS:
        rows=[row for episode in episodes if episode["task"]==task for row in episode["trace"]]; rr=np.asarray([row["selected_oracle_regret"] for row in rows]); aa=np.asarray([row["selected_true_advantage"] for row in rows]); per[task]={"decision_count":len(rows),"epsilon_optimal_rate":float(np.mean(rr<=.005)),"mean_selected_true_advantage":float(np.mean(aa)),"mean_selected_oracle_regret":float(np.mean(rr))}
    report={"schema":"worldmodel.round719.contact-hybrid-development-report.v1","round":719,"status":"development_campaign_complete_pending_independent_verification","model_artifact_id":planner.artifact_id,"round696_artifact_id":planner.round696_artifact_id,"training_result_id":planner.training_result_id,"preregistration_sha256":planner.preregistration_sha256,"base_seed":719000,"episode_count":36,"decision_count":len(traces),"epsilon_optimal_decision_rate":float(np.mean(regrets<=.005)),"mean_selected_true_advantage":float(np.mean(advantages)),"mean_selected_oracle_regret":float(np.mean(regrets)),"task_metrics":per,"episodes_with_multiple_selected_actions":sum(e["distinct_selected_action_count"]>1 for e in episodes),"selection_rule":"member_median_for_pick_push_physical_mean_plus_contact_residual_median_for_peg","rejected_development_outcomes_used_for_training_or_numeric_tuning":False,"round684_access_count":0,"hardware_dispatch_count":0,"image_video_or_3d_generation_used":False,"episodes":episodes}
    report["report_id"]=hashlib.sha256(json.dumps(report,sort_keys=True,separators=(",", ":")).encode()).hexdigest(); write_report(root/"build-round719-contact-hybrid-development/development-campaign.json",report); print(json.dumps({k:report[k] for k in ("status","episode_count","decision_count","epsilon_optimal_decision_rate","mean_selected_true_advantage","mean_selected_oracle_regret","episodes_with_multiple_selected_actions","task_metrics","report_id")},indent=2))


if __name__=="__main__": main()

