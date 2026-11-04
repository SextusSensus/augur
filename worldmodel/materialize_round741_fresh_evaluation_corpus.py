from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from src.round680_decision_head import canonical_id,sha256
from src.round683_on_policy_dataset import collect_episode
from src.round721_expanded_contact_planner import Round721ExpandedContactPlanner

def main()->None:
 root=Path(__file__).resolve().parent;verification=json.loads((root/"build-round741-distributional-tail/training-verification.json").read_text())
 if verification.get("status")!="passed" or not verification.get("fresh_evaluation_collection_authorized"):raise SystemExit("Round741 evaluation collection is not authorized")
 planner=Round721ExpandedContactPlanner(root);rows=[]
 for block,(base,role) in enumerate(((741400,"selection"),(741500,"calibration"))):
  for episode_index in range(16):
   episode=collect_episode(root,planner,"PegInsertionSide-v1",2,episode_index,base+episode_index,8,role_override="train")
   for row in episode:row["seed_block"]=block;row["role"]=role
   rows.extend(episode)
 keys=("state","node_feature_mask","edge_index","edge_features","previous_action","candidate_actions","task_geometry","task_geometry_mask","candidate_successor_states","candidate_utilities","candidate_rewards","candidate_successes");a={k:np.asarray([r[k] for r in rows]) for k in keys}
 for k in ("task_index","episode_index","episode_seed","step_index","exploration_index","seed_block"):a[k]=np.asarray([r[k] for r in rows],dtype=np.int64)
 a["task_id"]=np.asarray([r["task_id"] for r in rows],dtype="U32");a["role"]=np.asarray([r["role"] for r in rows],dtype="U32")
 for k in ("maximum_reset_error","live_restore_error","live_branch_error"):a[k]=np.asarray([r[k] for r in rows],dtype=np.float64)
 a["decision_frozen_before_outcome"]=np.asarray([r["decision_frozen_before_outcome"] for r in rows],dtype=np.bool_);out=root/"data/round741-fresh-evaluation-corpus";out.mkdir(exist_ok=True);path=out/"counterfactuals.npz";np.savez_compressed(path,**a);m={"schema":"worldmodel.round741.fresh-evaluation-corpus.v1","round":741,"status":"complete_pending_independent_verification","training_verification_evidence_id":verification["evidence_id"],"seed_bases":[741400,741500],"roles_by_block":["selection","calibration"],"episodes_per_block":16,"episode_count":32,"state_count":256,"candidate_count":8,"counterfactual_transition_count":2048,"trajectory_policy_artifact_id":planner.artifact_id,"all_decisions_frozen_before_outcome":bool(a["decision_frozen_before_outcome"].all()),"maximum_reset_error":float(a["maximum_reset_error"].max()),"maximum_live_restore_error":float(a["live_restore_error"].max()),"maximum_live_branch_error":float(a["live_branch_error"].max()),"fit_records_used":False,"outer_collected":False,"round684_seeds_opened":False,"hardware_dispatch_count":0,"preregistration_sha256":sha256(root/"specs/round741_distributional_tail_regret_preregistration.json"),"tensor_sha256":sha256(path)};m["manifest_id"]=canonical_id(m);(out/"manifest.json").write_text(json.dumps(m,indent=2)+"\n");print(json.dumps(m,indent=2))
if __name__=="__main__":main()
