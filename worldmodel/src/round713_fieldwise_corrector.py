from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import torch
from .round688_residual_dynamics import normalize_actor_quaternions,task_utility
from .round702_multistep_corrector import Round702MultistepCorrector
from .round705_selective_shrinkage import shrinkage_features
from .round711_domain_safety import FieldDomainSafetyGate,apply_field_safe_correction
class Round713FieldwiseCorrector:
 def __init__(self,root:Path):
  self.root=Path(root);result=json.loads((self.root/"build-round713-fieldwise-fallback-training/training-result.json").read_text());verification=json.loads((self.root/"data/round713-new-domain-validation/evaluation-verification.json").read_text())
  if verification.get("status")!="passed" or not verification.get("round714_closed_loop_authorized"):raise ValueError("Round713 correction not authorized")
  self.correction=Round702MultistepCorrector(root);self.gates=[]
  for row in result["runs"]:
   c=torch.load(self.root/row["checkpoint_path"],map_location="cpu",weights_only=False);model=FieldDomainSafetyGate();model.load_state_dict(c["model_state_dict"],strict=True);model.eval();self.gates.append((model,c))
  self.artifact_id=result["result_id"]
 def correct(self,state,node_mask,edge,action_first,action_second,goal,goal_mask,task_index,recursive_terminal,recursive_utility):
  correction_members,correction_utilities=self.correction.correct(state,node_mask,edge,action_first,action_second,goal,task_index,recursive_terminal);corrected=correction_members.mean(0);state=np.asarray(state,np.float32);mask=np.asarray(node_mask,np.float32);recursive=np.asarray(recursive_terminal,np.float32);goal=np.asarray(goal,np.float32);task=np.eye(3,dtype=np.float32)[int(task_index)][None];disagreement=(correction_members.std(0)*mask).sum(-1)/np.maximum(mask.sum(-1),1);features=shrinkage_features(torch.from_numpy(task),torch.from_numpy(np.asarray(action_first,np.float32))[None],torch.from_numpy(np.asarray(action_second,np.float32))[None],torch.from_numpy(goal)[None],torch.from_numpy(np.asarray(goal_mask,np.float32))[None],torch.from_numpy(state)[None],torch.from_numpy(mask)[None],torch.from_numpy(recursive)[None],torch.from_numpy(corrected)[None],torch.asarray([float(recursive_utility)],dtype=torch.float32),torch.asarray([float(correction_utilities.mean())],dtype=torch.float32)).numpy();features=np.concatenate([features,disagreement[None].astype(np.float32)],axis=1);states=[];accept=[]
  with torch.inference_mode():
   for model,c in self.gates:
    strength,a=model(torch.from_numpy(((features-c["feature_mean"].numpy())/c["feature_scale"].numpy()).astype(np.float32)));fused=normalize_actor_quaternions(apply_field_safe_correction(torch.from_numpy(recursive)[None],torch.from_numpy(corrected)[None],strength,a,c["hard_fallback_threshold"],hard=True));states.append(fused.numpy()[0]);accept.append(a.numpy()[0])
  states=np.asarray(states,np.float32);current=np.repeat(state[None],len(states),axis=0);geometry=np.repeat(goal[None],len(states),axis=0);tasks=np.full(len(states),int(task_index),np.int64);utilities=task_utility(torch.from_numpy(states),torch.from_numpy(current),torch.from_numpy(geometry),torch.from_numpy(tasks)).numpy();self.last_acceptance=np.asarray(accept);return states,utilities
__all__=["Round713FieldwiseCorrector"]
