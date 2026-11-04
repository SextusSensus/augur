from __future__ import annotations
import torch
import torch.nn as nn
from .round678_fresh_simulator_collector import EDGE_INDEX
class TwoStepGraphResidual(nn.Module):
 def __init__(self):
  super().__init__();self.node_encoder=nn.Sequential(nn.Linear(87,128),nn.LayerNorm(128),nn.GELU(),nn.Linear(128,128),nn.GELU());self.message=nn.Sequential(nn.Linear(262,128),nn.LayerNorm(128),nn.GELU(),nn.Linear(128,128),nn.GELU());self.update=nn.Sequential(nn.Linear(256,128),nn.LayerNorm(128),nn.GELU(),nn.Linear(128,128),nn.GELU());self.output=nn.Linear(128,31);self.register_buffer("edge_index",torch.from_numpy(EDGE_INDEX.astype("int64")))
 def forward(self,state:torch.Tensor,mask:torch.Tensor,edge:torch.Tensor,action_first:torch.Tensor,action_second:torch.Tensor,goal:torch.Tensor,task:torch.Tensor)->torch.Tensor:
  global_features=torch.cat([action_first,action_second,goal,task],dim=1);h=self.node_encoder(torch.cat([state,mask,global_features[:,None,:].expand(-1,4,-1)],dim=2));source=self.edge_index[0];target=self.edge_index[1]
  for _ in range(2):
   messages=self.message(torch.cat([h[:,source],h[:,target],edge],dim=2));aggregate=torch.zeros_like(h)
   for index in range(12):aggregate[:,target[index]]+=messages[:,index]
   h=self.update(torch.cat([h,aggregate],dim=2))
  return 6*torch.tanh(self.output(h))*mask
__all__=["TwoStepGraphResidual"]
