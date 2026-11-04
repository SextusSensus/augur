from __future__ import annotations
import json,time
from pathlib import Path
import numpy as np
from src.round678_round676_adapter import FrozenRound676EnsembleAdapter
from src.round679_closed_loop_decision import run_closed_loop_episode,write_report
from src.software_autonomy_scorer import SoftwareAutonomyScorer
from src.round680_decision_head import canonical_id

def main()->None:
 root=Path(__file__).resolve().parent;episodes=[];started=time.perf_counter();base_seed=742000
 for episode_index in range(16):
  scorer=SoftwareAutonomyScorer(root);adapter=FrozenRound676EnsembleAdapter(root);episode=run_closed_loop_episode(root,adapter,"PegInsertionSide-v1",base_seed+episode_index,8,episode_index,decision_scorer=scorer.score);episode["learned_call_count_including_permutation_checks"]=scorer.learned_count;episode["fallback_call_count_including_permutation_checks"]=scorer.fallback_count;episodes.append(episode);print(f"episode {episode_index+1}/16 complete",flush=True)
 trace=[x for e in episodes for x in e["trace"]];reg=np.asarray([x["selected_oracle_regret"] for x in trace]);report={"schema":"worldmodel.experimental-software-autonomy-audit.v1","status":"experimental_simulation_complete_pending_verification","task":"PegInsertionSide-v1","base_seed":base_seed,"episode_count":len(episodes),"decision_count":len(trace),"epsilon_tolerance":.01,"epsilon_optimal_rate":float(np.mean(reg<=.01)),"mean_selected_oracle_regret":float(reg.mean()),"maximum_selected_oracle_regret":float(reg.max()),"catastrophic_decision_count":int(np.sum(reg>.1)),"all_decisions_pre_outcome":all(e["all_decisions_pre_outcome"] for e in episodes),"all_permutation_checks_passed":all(e["all_permutation_checks_passed"] for e in episodes),"all_counterfactuals_opened_after_decision_freeze":all(e["all_counterfactuals_opened_after_decision_freeze"] for e in episodes),"experimental_simulation_enabled":True,"validated_simulation_autonomy":False,"hardware_execution_enabled":False,"wall_time_seconds":time.perf_counter()-started,"episodes":episodes};report["report_id"]=canonical_id(report);write_report(root/"build-software-autonomy-audit/report.json",report);print(json.dumps({k:report[k] for k in report if k not in {"episodes"}},indent=2))
if __name__=="__main__":main()
