from __future__ import annotations
from pathlib import Path
import numpy as np
from .round678_comparison_providers import ComparisonRequest,TASKS
from .round678_fresh_simulator_collector import EDGE_INDEX,edge_features
from .round678_task_utility import prospective_task_utility
from .round679_closed_loop_decision import local_candidate_actions
from .round680_decision_head import canonical_id,sha256
from .round696_arbitrated_planner import Round696ArbitratedPlanner
class Round699TwoStepPlanner(Round696ArbitratedPlanner):
 def __init__(self,root:Path):
  super().__init__(root);self.base_model_artifact_id=self.artifact_id;self.preregistration_sha256=sha256(self.root/"specs/round699_two_step_causal_rollout_preregistration.json");self.artifact_id=canonical_id({"schema":"worldmodel.round699.two-step-causal-planner.v1","base_model_artifact_id":self.base_model_artifact_id,"preregistration_sha256":self.preregistration_sha256});self.training_tensor=self.root/"data/round678-development-training/training-tensors.npz"
 def _batched_second_scores(self,request:ComparisonRequest)->np.ndarray:
  branches=[]
  for i in range(8):
   action=request.candidate_actions[i];isolated=ComparisonRequest(request.state,request.node_feature_mask,request.edge_index,request.edge_features,request.task_id,request.embodiment_id,request.previous_action,np.repeat(action[None,:],8,axis=0),request.task_geometry,request.task_geometry_mask);branches.append(self.dynamics.predict_members(isolated)[:,0])
  successors=np.stack(branches,axis=1);utility=prospective_task_utility(successors,request);sm,ss=successors.mean(0),successors.std(0);um,us=utility.mean(0),utility.std(0);one=np.eye(3,dtype=np.float32)[TASKS.index(request.task_id)];raw=np.asarray([np.concatenate([request.state.reshape(-1),request.edge_features.reshape(-1),request.previous_action,request.candidate_actions[i],request.task_geometry,request.task_geometry_mask.astype(np.float32),one,sm[i].reshape(-1),ss[i].reshape(-1),np.asarray([um[i],us[i]],dtype=np.float32)]) for i in range(8)],dtype=np.float32);_,_,utilities,_=self.builder.transform(raw,request.node_feature_mask);return utilities.mean(0).astype(np.float64)
 def score(self,request:ComparisonRequest)->dict:
  first=super().score(request);terminal=[]
  for i in range(8):
   predicted=first["candidate_predicted_successors"][i].astype(np.float32);next_actions=local_candidate_actions(self.training_tensor,TASKS.index(request.task_id),request.candidate_actions[i],1);next_request=ComparisonRequest(predicted,request.node_feature_mask,EDGE_INDEX.copy(),edge_features(predicted),request.task_id,request.embodiment_id,request.candidate_actions[i],next_actions,request.task_geometry,request.task_geometry_mask);terminal.append(float(np.max(self._batched_second_scores(next_request))))
  scores=np.asarray(terminal,dtype=np.float64);selected=int(np.argmax(scores));spread=np.abs(scores-first["scores"]);return {"selected_index":selected,"scores":scores,"mean_scores":scores.copy(),"uncertainty":spread,"predicted_successor":first["candidate_predicted_successors"][selected],"member_scores":scores[None,:],"first_step_scores":first["scores"]}
__all__=["Round699TwoStepPlanner"]
