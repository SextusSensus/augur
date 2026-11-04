from __future__ import annotations
import hashlib,json
from pathlib import Path
import numpy as np
from src.round678_comparison_providers import TASKS
from src.round678_round676_adapter import FrozenRound676EnsembleAdapter
from src.round679_closed_loop_decision import run_closed_loop_episode,write_report
from src.round680_decision_head import sha256
from src.round721_expanded_contact_planner import Round721ExpandedContactPlanner


def main()->None:
 root=Path(__file__).resolve().parent;planner=Round721ExpandedContactPlanner(root);adapter=FrozenRound676EnsembleAdapter(root);episodes=[]
 for ti,task in enumerate(TASKS):
  for ei in range(12):episodes.append(run_closed_loop_episode(root,adapter,task,724000+ti*10000+ei,8,ei,8,0,planner.score))
 traces=[x for e in episodes for x in e["trace"]];rg=np.asarray([x["selected_oracle_regret"] for x in traces]);av=np.asarray([x["selected_true_advantage"] for x in traces]);per={}
 for task in TASKS:
  task_episodes=[e for e in episodes if e["task"]==task];rows=[x for e in task_episodes for x in e["trace"]];rr=np.asarray([x["selected_oracle_regret"] for x in rows]);aa=np.asarray([x["selected_true_advantage"] for x in rows]);per[task]={"decision_count":len(rows),"epsilon_optimal_rate":float(np.mean(rr<=.005)),"mean_selected_true_advantage":float(np.mean(aa)),"mean_selected_oracle_regret":float(np.mean(rr)),"campaign_distinct_selected_action_count":len({x["selected_action_sha256"] for x in rows})}
 behavior=[{"task":e["task"],"seed":e["seed"],"distinct_selected_action_count":e["distinct_selected_action_count"],"maximum_selected_oracle_regret":float(max(x["selected_oracle_regret"] for x in e["trace"])),"passes_optimal_persistence_gate":e["distinct_selected_action_count"]>1 or max(x["selected_oracle_regret"] for x in e["trace"])<=.005} for e in episodes]
 report={"schema":"worldmodel.round724.optimal-persistence-development-report.v1","round":724,"status":"development_campaign_complete_pending_independent_verification","model_artifact_id":planner.artifact_id,"gate_preregistration_sha256":sha256(root/"specs/round724_optimal_persistence_gate_preregistration.json"),"base_seed":724000,"episode_count":36,"decision_count":len(traces),"epsilon_optimal_decision_rate":float(np.mean(rg<=.005)),"mean_selected_true_advantage":float(np.mean(av)),"mean_selected_oracle_regret":float(np.mean(rg)),"task_metrics":per,"episodes_with_multiple_selected_actions":sum(e["distinct_selected_action_count"]>1 for e in episodes),"episodes_passing_optimal_persistence_gate":sum(x["passes_optimal_persistence_gate"] for x in behavior),"behavioral_gate_records":behavior,"selection_rule":"unmodified_round721_expanded_contact_planner","round721_through_round723_records_used_for_model_training_or_numeric_tuning":False,"round684_access_count":0,"hardware_dispatch_count":0,"image_video_or_3d_generation_used":False,"episodes":episodes};report["report_id"]=hashlib.sha256(json.dumps(report,sort_keys=True,separators=(",", ":")).encode()).hexdigest();write_report(root/"build-round724-optimal-persistence-development/development-campaign.json",report);print(json.dumps({k:report[k] for k in ("status","episode_count","decision_count","epsilon_optimal_decision_rate","mean_selected_true_advantage","mean_selected_oracle_regret","episodes_with_multiple_selected_actions","episodes_passing_optimal_persistence_gate","task_metrics","report_id")},indent=2))


if __name__=="__main__":main()
