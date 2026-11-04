from __future__ import annotations
from pathlib import Path
import numpy as np
from materialize_round700_multistep_consistency_targets import raw_feature_set
from .round678_comparison_providers import ComparisonRequest,TASKS
from .round678_fresh_simulator_collector import EDGE_INDEX,edge_features
from .round678_round676_adapter import FrozenRound676EnsembleAdapter
from .round679_closed_loop_decision import local_candidate_actions
from .round680_decision_head import canonical_id,sha256
from .round696_arbitrated_planner import Round696ArbitratedPlanner
from .round713_fieldwise_corrector import Round713FieldwiseCorrector
class Round714CorrectedTwoStepPlanner(Round696ArbitratedPlanner):
 def __init__(self,root:Path):
  super().__init__(root);self.corrector=Round713FieldwiseCorrector(root);self.adapter=FrozenRound676EnsembleAdapter(root);self.training_tensor=self.root/"data/round678-development-training/training-tensors.npz";self.base_model_artifact_id=self.artifact_id;self.preregistration_sha256=sha256(self.root/"specs/round714_corrected_depth_two_closed_loop_preregistration.json");self.artifact_id=canonical_id({"schema":"worldmodel.round714.corrected-two-step-planner.v1","base_model_artifact_id":self.base_model_artifact_id,"corrector_artifact_id":self.corrector.artifact_id,"preregistration_sha256":self.preregistration_sha256})
 def score(self,request:ComparisonRequest)->dict:
  first=super().score(request);root_scores=[];root_uncertainty=[];root_member_values=[];terminal_best=[];ti=TASKS.index(request.task_id)
  for i in range(8):
   predicted=first["candidate_predicted_successors"][i].astype(np.float32);action1=request.candidate_actions[i].astype(np.float32);next_actions=local_candidate_actions(self.training_tensor,ti,action1,1);next_request=ComparisonRequest(predicted,request.node_feature_mask,EDGE_INDEX.copy(),edge_features(predicted),request.task_id,request.embodiment_id,action1,next_actions,request.task_geometry,request.task_geometry_mask);raw=raw_feature_set(self.adapter,next_request);second_scores=[];second_members=[]
   for j in range(8):
    isolated=np.repeat(raw[j:j+1],8,axis=0);_,states,utilities,_=self.builder.transform(isolated,next_request.node_feature_mask);recursive=states.mean(0)[0];ru=float(utilities.mean(0)[0]);corrected,cu=self.corrector.correct(request.state,request.node_feature_mask,request.edge_features,action1,next_actions[j],request.task_geometry,request.task_geometry_mask,ti,recursive,ru);second_scores.append(float(cu.mean()));second_members.append(cu)
   best=int(np.argmax(second_scores));root_scores.append(second_scores[best]);root_uncertainty.append(float(np.std(second_members[best])));root_member_values.append(np.asarray(second_members[best],np.float64));terminal_best.append(best)
  scores=np.asarray(root_scores,np.float64);selected=int(np.argmax(scores));member_scores=np.asarray(root_member_values,np.float64).T;return {"selected_index":selected,"scores":scores,"mean_scores":scores.copy(),"uncertainty":np.asarray(root_uncertainty,np.float64),"predicted_successor":first["candidate_predicted_successors"][selected],"candidate_predicted_successors":first["candidate_predicted_successors"],"member_scores":member_scores,"first_step_scores":first["scores"],"terminal_best_indices":np.asarray(terminal_best,np.int64)}
__all__=["Round714CorrectedTwoStepPlanner"]
