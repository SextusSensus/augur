from __future__ import annotations
import json
from pathlib import Path
import gymnasium as gym
import mani_skill.envs  # noqa: F401
import numpy as np
import torch
from src.round678_comparison_providers import ComparisonRequest,TASKS
from src.round678_fresh_simulator_collector import EDGE_INDEX,NODE_MASK,edge_features,structured_state,task_geometry
from src.round678_task_utility import prospective_task_utility
from src.round679_closed_loop_decision import local_candidate_actions
from src.round680_decision_head import canonical_id,sha256
def main()->None:
 root=Path(__file__).resolve().parent;training_tensor=root/"data/round678-development-training/training-tensors.npz";rows=[];maximum_reset_error=0.;maximum_first_replay_error=0.
 for ti,task in enumerate(TASKS):
  for ei in range(12):
   seed=702500+ti*10000+ei;env=gym.make(task,obs_mode="none",control_mode="pd_joint_pos",num_envs=1,reconfiguration_freq=1)
   try:
    env.reset(seed=seed);complete_initial=env.unwrapped.get_state().detach().cpu().clone();initial=structured_state(env,task);geometry,geometry_mask=task_geometry(env,task);first_actions=local_candidate_actions(training_tensor,ti,np.zeros(8,np.float32),0)
    for fi,action_first in enumerate(first_actions):
     env.reset(seed=seed);reset=env.unwrapped.get_state().detach().cpu();maximum_reset_error=max(maximum_reset_error,float(torch.max(torch.abs(reset-complete_initial)).item()))
     for _ in range(8):env.unwrapped.step(action_first[None,:])
     first_successor=structured_state(env,task);second_actions=local_candidate_actions(training_tensor,ti,action_first,1);terminals=[]
     for si,action_second in enumerate(second_actions):
      env.reset(seed=seed);reset=env.unwrapped.get_state().detach().cpu();maximum_reset_error=max(maximum_reset_error,float(torch.max(torch.abs(reset-complete_initial)).item()))
      for _ in range(8):env.unwrapped.step(action_first[None,:])
      replay=float(np.max(np.abs(structured_state(env,task)-first_successor)));maximum_first_replay_error=max(maximum_first_replay_error,replay)
      for _ in range(8):env.unwrapped.step(action_second[None,:])
      terminals.append(structured_state(env,task))
     terminal_array=np.asarray(terminals,np.float32);request=ComparisonRequest(initial,NODE_MASK.copy(),EDGE_INDEX.copy(),edge_features(initial),task,0,np.zeros(8,np.float32),second_actions,geometry,geometry_mask);utilities=prospective_task_utility(terminal_array[None],request)[0]
     for si,action_second in enumerate(second_actions):rows.append({"state":initial,"node_feature_mask":NODE_MASK.copy(),"edge_features":edge_features(initial),"action_first":action_first,"action_second":action_second,"first_successor":first_successor,"true_terminal":terminal_array[si],"true_utility":utilities[si],"task_geometry":geometry,"task_geometry_mask":geometry_mask,"task_index":ti,"task_one_hot":np.eye(3,dtype=np.float32)[ti],"episode_index":ei,"episode_seed":seed,"first_action_index":fi,"second_action_index":si})
   finally:env.close()
 if maximum_reset_error!=0 or maximum_first_replay_error>1e-5:raise SystemExit("Round702 replay differs")
 keys=("state","node_feature_mask","edge_features","action_first","action_second","first_successor","true_terminal","true_utility","task_geometry","task_geometry_mask","task_index","task_one_hot","episode_index","episode_seed","first_action_index","second_action_index");arrays={k:np.asarray([r[k] for r in rows]) for k in keys};out=root/"data/round702-counterfactual-action-pairs";out.mkdir(parents=True,exist_ok=True);tp=out/"action-pairs.npz";np.savez_compressed(tp,**arrays);m={"schema":"worldmodel.round702.counterfactual-action-pair-data.v1","round":702,"status":"training_only_collection_complete","task_count":3,"initial_state_count":36,"first_branch_count":288,"action_pair_count":len(rows),"first_actions_per_state":8,"second_actions_per_first_successor":8,"control_ticks_per_action":8,"seed_base":702500,"maximum_reset_error":maximum_reset_error,"maximum_first_successor_replay_error":maximum_first_replay_error,"prior_evaluation_data_used":False,"round684_seeds_opened":False,"hardware_dispatch_count":0,"preregistration_sha256":sha256(root/"specs/round702_counterfactual_action_pair_collection_preregistration.json")};m["tensor_sha256"]=sha256(tp);m["manifest_id"]=canonical_id(m);(out/"manifest.json").write_text(json.dumps(m,indent=2)+"\n");print(json.dumps(m,indent=2))
if __name__=="__main__":main()
