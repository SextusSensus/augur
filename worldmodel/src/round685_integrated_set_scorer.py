from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import torch
from .round678_comparison_providers import ComparisonRequest,TASKS
from .round678_round676_adapter import FrozenRound676EnsembleAdapter
from .round678_task_utility import prospective_task_utility
from .round680_decision_head import sha256
from .round685_set_ranker import SharedCandidateSetRanker

class IntegratedSetScorer:
 def __init__(self,root:Path):
  self.root=Path(root); fd=self.root/"data/round683-aggregated-decision-features"; td=self.root/"build-round685-set-ranker-training"; ed=self.root/"build-round685-set-ranker-evaluation"; m=json.loads((fd/"manifest.json").read_text()); v=json.loads((fd/"verification.json").read_text()); tr=json.loads((td/"training-result.json").read_text()); tv=json.loads((td/"training-verification.json").read_text()); cal=json.loads((ed/"calibration.json").read_text()); tp=fd/"features.npz"
  if v.get("status")!="passed" or tv.get("status")!="passed" or cal.get("status")!="calibration_frozen_new_development_unopened" or m.get("tensor_sha256")!=sha256(tp): raise ValueError("scorer prerequisite differs")
  with np.load(tp,allow_pickle=False) as s: self.mean=s["feature_mean"].astype(np.float64); self.scale=s["feature_scale"].astype(np.float64)
  self.dynamics=FrozenRound676EnsembleAdapter(self.root); self.models=[]; self.means=[]; self.scales=[]
  for row in tr["runs"]:
   c=torch.load(self.root/row["checkpoint_path"],map_location="cpu",weights_only=False); model=SharedCandidateSetRanker(); model.load_state_dict(c["model_state_dict"],strict=True); model.eval(); self.models.append(model); self.means.append(c["utility_mean"].numpy()); self.scales.append(c["utility_scale"].numpy())
  self.temperature=float(cal["ensemble_standard_deviation_temperature"]); self.penalty=float(cal["robust_penalty"]); self.artifact_id=cal["calibration_id"]
 def score(self,request:ComparisonRequest)->dict:
  candidate_successors=[]
  for i in range(8):
   a=request.candidate_actions[i]; isolated=ComparisonRequest(request.state,request.node_feature_mask,request.edge_index,request.edge_features,request.task_id,request.embodiment_id,request.previous_action,np.repeat(a[None,:],8,axis=0),request.task_geometry,request.task_geometry_mask); candidate_successors.append(self.dynamics.predict_members(isolated)[:,0])
  successors=np.stack(candidate_successors,axis=1); utilities=prospective_task_utility(successors,request); sm,ss=successors.mean(0),successors.std(0); um,us=utilities.mean(0),utilities.std(0); one=np.eye(3,dtype=np.float32)[TASKS.index(request.task_id)]; raw=np.asarray([np.concatenate([request.state.reshape(-1),request.edge_features.reshape(-1),request.previous_action,request.candidate_actions[i],request.task_geometry,request.task_geometry_mask.astype(np.float32),one,sm[i].reshape(-1),ss[i].reshape(-1),np.asarray([um[i],us[i]],dtype=np.float32)]) for i in range(8)],dtype=np.float64); x=torch.from_numpy(((raw-self.mean)/self.scale).astype(np.float32))[None,:,:]; task=TASKS.index(request.task_id); values=[]
  with torch.inference_mode():
   for model,means,scales in zip(self.models,self.means,self.scales): values.append(model.forward_exact(x).numpy()*scales[task]+means[task])
  members=np.asarray(values,dtype=np.float64); mean=members.mean(0); uncertainty=self.temperature*members.std(0); scores=mean-self.penalty*uncertainty; selected=int(np.argmax(scores)); return {"selected_index":selected,"scores":scores,"mean_scores":mean,"uncertainty":uncertainty,"predicted_successor":successors.mean(0)[selected],"member_scores":members}

__all__=["IntegratedSetScorer"]
