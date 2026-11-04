from __future__ import annotations
import torch
import torch.nn as nn
class SelectiveShrinkageGate(nn.Module):
 INPUT_WIDTH=45
 def __init__(self):
  super().__init__();self.network=nn.Sequential(nn.Linear(45,64),nn.LayerNorm(64),nn.GELU(),nn.Linear(64,64),nn.GELU(),nn.Linear(64,4))
 def forward(self,features):
  if features.shape[-1]!=45:raise ValueError("Round705 feature width differs")
  return torch.sigmoid(self.network(features))
def shrinkage_features(task,action_first,action_second,goal,goal_mask,state,node_mask,recursive,corrected,recursive_utility,corrected_utility):
 mask=node_mask.to(state.dtype);denominator=mask.sum(-1).clamp_min(1);magnitude=(torch.abs(corrected-recursive)*mask).sum(-1)/denominator;motion=(torch.abs(recursive-state)*mask).sum(-1)/denominator;density=mask.mean(-1);return torch.cat([task,action_first,action_second,goal,goal_mask,magnitude,motion,density,recursive_utility[:,None],corrected_utility[:,None]],dim=-1)
def apply_shrinkage(recursive,corrected,strength):return recursive+strength[:,:,None]*(corrected-recursive)
class FieldwiseShrinkageGate(nn.Module):
 def __init__(self):
  super().__init__();self.network=nn.Sequential(nn.Linear(45,64),nn.LayerNorm(64),nn.GELU(),nn.Linear(64,64),nn.GELU(),nn.Linear(64,8))
 def forward(self,features):return torch.sigmoid(self.network(features)).reshape(-1,4,2)
def apply_fieldwise_shrinkage(recursive,corrected,strength):
 weights=strength[:,:,0,None].expand(-1,-1,31).clone();weights[:,:,3:7]=strength[:,:,1,None];return recursive+weights*(corrected-recursive)
__all__=["SelectiveShrinkageGate","FieldwiseShrinkageGate","shrinkage_features","apply_shrinkage","apply_fieldwise_shrinkage"]
