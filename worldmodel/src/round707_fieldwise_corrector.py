from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import torch
from .round688_residual_dynamics import normalize_actor_quaternions,task_utility
from .round702_multistep_corrector import Round702MultistepCorrector
from .round705_selective_shrinkage import FieldwiseShrinkageGate,shrinkage_features,apply_fieldwise_shrinkage
class Round707FieldwiseCorrector:
 def __init__(self,root:Path):
  self.root=Path(root);result=json.loads((self.root/"build-round707-fieldwise-shrinkage-training/training-result.json").read_text());verification=json.loads((self.root/"build-round707-fieldwise-shrinkage-training/training-verification.json").read_text())
  if verification.get("status")!="passed" or not verification.get("new_evaluation_authorized"):raise ValueError("Round707 training not verified")
  self.correction=Round702MultistepCorrector(root);self.gates=[]
  for row in result["runs"]:
   c=torch.load(self.root/row["checkpoint_path"],map_location="cpu",weights_only=False);model=FieldwiseShrinkageGate();model.load_state_dict(c["model_state_dict"],strict=True);model.eval();self.gates.append((model,c["feature_mean"].numpy(),c["feature_scale"].numpy()))
  self.artifact_id=result["result_id"]
 def correct(self,state,node_mask,edge,action_first,action_second,goal,task_index,recursive_terminal):
  corrected_members,corrected_utilities=self.correction.correct(state,node_mask,edge,action_first,action_second,goal,task_index,recursive_terminal);corrected=corrected_members.mean(0);corrected_utility=float(corrected_utilities.mean());state=np.asarray(state,np.float32);mask=np.asarray(node_mask,np.float32);recursive=np.asarray(recursive_terminal,np.float32);goal=np.asarray(goal,np.float32);task=np.eye(3,dtype=np.float32)[int(task_index)][None];recursive_utility=float(task_utility(torch.from_numpy(recursive)[None],torch.from_numpy(state)[None],torch.from_numpy(goal)[None],torch.asarray([int(task_index)])).item());geometry_mask=np.asarray([1,1,1,0,0,0],np.float32) if int(task_index)<2 else np.ones(6,np.float32);features=shrinkage_features(torch.from_numpy(task),torch.from_numpy(np.asarray(action_first,np.float32))[None],torch.from_numpy(np.asarray(action_second,np.float32))[None],torch.from_numpy(goal)[None],torch.from_numpy(geometry_mask)[None],torch.from_numpy(state)[None],torch.from_numpy(mask)[None],torch.from_numpy(recursive)[None],torch.from_numpy(corrected)[None],torch.asarray([recursive_utility]),torch.asarray([corrected_utility])).numpy();states=[];strengths=[]
  with torch.inference_mode():
   for model,mean,scale in self.gates:
    strength=model(torch.from_numpy(((features-mean)/scale).astype(np.float32)));fused=normalize_actor_quaternions(apply_fieldwise_shrinkage(torch.from_numpy(recursive)[None],torch.from_numpy(corrected)[None],strength));states.append(fused.numpy()[0]);strengths.append(strength.numpy()[0])
  states=np.asarray(states,np.float32);current=np.repeat(state[None],len(states),axis=0);geometry=np.repeat(goal[None],len(states),axis=0);tasks=np.full(len(states),int(task_index),np.int64);utilities=task_utility(torch.from_numpy(states),torch.from_numpy(current),torch.from_numpy(geometry),torch.from_numpy(tasks)).numpy();self.last_strengths=np.asarray(strengths,np.float32);return states,utilities
__all__=["Round707FieldwiseCorrector"]
