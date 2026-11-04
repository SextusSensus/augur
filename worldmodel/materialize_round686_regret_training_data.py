from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from src.round678_comparison_providers import TASKS
from src.round680_decision_head import canonical_id,sha256
from src.round683_on_policy_dataset import collect_episode
from src.round685_integrated_set_scorer import IntegratedSetScorer

def main()->None:
 root=Path(__file__).resolve().parent; scorer=IntegratedSetScorer(root); rows=[]
 for task_index,task in enumerate(TASKS):
  for episode_index in range(24): rows.extend(collect_episode(root,scorer,task,task_index,episode_index,686000+task_index*10000+episode_index,8))
 if any(r["role"]!="train" for r in rows): raise SystemExit("Round 686 permits training role only")
 array_keys=("state","node_feature_mask","edge_index","edge_features","previous_action","candidate_actions","task_geometry","task_geometry_mask","candidate_successor_states","candidate_utilities","candidate_rewards","candidate_successes")
 arrays={k:np.asarray([r[k] for r in rows]) for k in array_keys}
 for k in ("task_index","episode_index","episode_seed","step_index","exploration_index"): arrays[k]=np.asarray([r[k] for r in rows],dtype=np.int64)
 arrays["task_id"]=np.asarray([r["task_id"] for r in rows],dtype="U32"); arrays["role"]=np.asarray([r["role"] for r in rows],dtype="U32")
 for k in ("maximum_reset_error","live_restore_error","live_branch_error"): arrays[k]=np.asarray([r[k] for r in rows],dtype=np.float64)
 arrays["decision_frozen_before_outcome"]=np.asarray([r["decision_frozen_before_outcome"] for r in rows],dtype=np.bool_)
 out=root/"data/round686-regret-training-counterfactuals"; out.mkdir(parents=True,exist_ok=True); tp=out/"counterfactuals.npz"; np.savez_compressed(tp,**arrays)
 manifest={"schema":"worldmodel.round686.regret-training-counterfactuals.v1","round":686,"status":"training_only_complete","task_count":3,"episode_count":72,"state_count":len(rows),"candidate_count":8,"candidate_outcome_count":len(rows)*8,"control_ticks_per_candidate":8,"base_seed":686000,"role":"train","trajectory_policy_artifact_id":scorer.artifact_id,"all_decisions_frozen_before_outcome":True,"maximum_reset_error":float(arrays["maximum_reset_error"].max()),"maximum_live_restore_error":float(arrays["live_restore_error"].max()),"maximum_live_branch_error":float(arrays["live_branch_error"].max()),"round682_data_used":False,"round683_development_test_used":False,"round685_development_used":False,"round684_seeds_opened":False,"round687_seeds_opened":False,"hardware_dispatch_count":0,"preregistration_sha256":sha256(root/"specs/round686_regret_sensitive_aggregation_preregistration.json")}; manifest["tensor_sha256"]=sha256(tp); manifest["manifest_id"]=canonical_id(manifest); (out/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n"); print(json.dumps(manifest,indent=2))
if __name__=="__main__":main()
