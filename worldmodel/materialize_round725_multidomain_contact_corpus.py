from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from src.round680_decision_head import canonical_id,sha256
from src.round683_on_policy_dataset import collect_episode
from src.round721_expanded_contact_planner import Round721ExpandedContactPlanner


def main()->None:
 root=Path(__file__).resolve().parent;planner=Round721ExpandedContactPlanner(root);rows=[]
 for domain_id,seed_base in enumerate((725000,725100,725200)):
  for episode_index in range(24):
   episode_rows=collect_episode(root,planner,"PegInsertionSide-v1",2,episode_index,seed_base+episode_index,8,role_override="train")
   for row in episode_rows:row["domain_id"]=domain_id
   rows.extend(episode_rows)
 if len(rows)!=576 or any(row["role"]!="train" for row in rows):raise SystemExit("Round725 collection inventory differs")
 array_keys=("state","node_feature_mask","edge_index","edge_features","previous_action","candidate_actions","task_geometry","task_geometry_mask","candidate_successor_states","candidate_utilities","candidate_rewards","candidate_successes");arrays={k:np.asarray([r[k] for r in rows]) for k in array_keys}
 for k in ("task_index","episode_index","episode_seed","step_index","exploration_index","domain_id"):arrays[k]=np.asarray([r[k] for r in rows],dtype=np.int64)
 arrays["task_id"]=np.asarray([r["task_id"] for r in rows],dtype="U32");arrays["role"]=np.asarray([r["role"] for r in rows],dtype="U32")
 for k in ("maximum_reset_error","live_restore_error","live_branch_error"):arrays[k]=np.asarray([r[k] for r in rows],dtype=np.float64)
 arrays["decision_frozen_before_outcome"]=np.asarray([r["decision_frozen_before_outcome"] for r in rows],dtype=np.bool_);out=root/"data/round725-multidomain-contact-corpus";out.mkdir(parents=True,exist_ok=True);tp=out/"counterfactuals.npz";np.savez_compressed(tp,**arrays)
 manifest={"schema":"worldmodel.round725.multidomain-contact-corpus.v1","round":725,"status":"training_only_complete_pending_independent_verification","task":"PegInsertionSide-v1","domain_count":3,"domain_seed_bases":[725000,725100,725200],"episodes_per_domain":24,"episode_count":72,"state_count":576,"candidate_count":8,"candidate_outcome_count":4608,"control_ticks_per_candidate":8,"role":"train","trajectory_policy_artifact_id":planner.artifact_id,"all_decisions_frozen_before_outcome":bool(arrays["decision_frozen_before_outcome"].all()),"maximum_reset_error":float(arrays["maximum_reset_error"].max()),"maximum_live_restore_error":float(arrays["live_restore_error"].max()),"maximum_live_branch_error":float(arrays["live_branch_error"].max()),"round721_through_round724_development_records_used":False,"round684_seeds_opened":False,"hardware_dispatch_count":0,"image_video_or_3d_generation_used":False,"preregistration_sha256":sha256(root/"specs/round725_multidomain_contact_generalization_preregistration.json")};manifest["tensor_sha256"]=sha256(tp);manifest["manifest_id"]=canonical_id(manifest);(out/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n");print(json.dumps(manifest,indent=2))


if __name__=="__main__":main()
