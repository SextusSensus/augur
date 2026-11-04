from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from src.round678_comparison_providers import TASKS
from src.round680_decision_head import canonical_id,sha256
from src.round683_on_policy_dataset import collect_episode
from src.round692_direct_planner import Round692DirectPlanner
def main()->None:
 root=Path(__file__).resolve().parent;planner=Round692DirectPlanner(root);rows=[]
 for ti,task in enumerate(TASKS):
  for ei in range(12):rows.extend(collect_episode(root,planner,task,ti,ei,693500+ti*10000+ei,8))
 keys=("state","node_feature_mask","edge_index","edge_features","previous_action","candidate_actions","task_geometry","task_geometry_mask","candidate_successor_states","candidate_utilities");a={k:np.asarray([r[k] for r in rows]) for k in keys}
 for k in ("task_index","episode_index","episode_seed","step_index","exploration_index"):a[k]=np.asarray([r[k] for r in rows],dtype=np.int64)
 a["task_id"]=np.asarray([r["task_id"] for r in rows],dtype="U32")
 for k in ("maximum_reset_error","live_restore_error","live_branch_error"):a[k]=np.asarray([r[k] for r in rows],dtype=np.float64)
 a["decision_frozen_before_outcome"]=np.asarray([r["decision_frozen_before_outcome"] for r in rows],dtype=np.bool_);out=root/"data/round693-graph-dynamics-evaluation";out.mkdir(parents=True,exist_ok=True);tp=out/"evaluation-transitions.npz";np.savez_compressed(tp,**a);m={"schema":"worldmodel.round693.graph-dynamics-evaluation-data.v1","round":693,"status":"evaluation_collection_complete_models_unopened","episode_count":36,"state_count":len(rows),"candidate_transition_count":len(rows)*8,"seed_base":693500,"trajectory_policy_artifact_id":planner.artifact_id,"maximum_reset_error":float(a["maximum_reset_error"].max()),"maximum_live_restore_error":float(a["live_restore_error"].max()),"maximum_live_branch_error":float(a["live_branch_error"].max()),"evaluation_data_for_training":False,"round684_or_694_seeds_opened":False,"hardware_dispatch_count":0,"preregistration_sha256":sha256(root/"specs/round693_graph_physical_dynamics_preregistration.json")};m["tensor_sha256"]=sha256(tp);m["manifest_id"]=canonical_id(m);(out/"manifest.json").write_text(json.dumps(m,indent=2)+"\n");print(json.dumps(m,indent=2))
if __name__=="__main__":main()
