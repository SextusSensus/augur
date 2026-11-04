from __future__ import annotations
import torch
import torch.nn as nn
from .round678_fresh_simulator_collector import EDGE_INDEX
class GraphResidualDynamics(nn.Module):
 def __init__(self):
  super().__init__();self.node_encoder=nn.Sequential(nn.Linear(79,128),nn.LayerNorm(128),nn.GELU(),nn.Linear(128,128),nn.GELU());self.message=nn.Sequential(nn.Linear(262,128),nn.LayerNorm(128),nn.GELU(),nn.Linear(128,128),nn.GELU());self.update=nn.Sequential(nn.Linear(256,128),nn.LayerNorm(128),nn.GELU(),nn.Linear(128,128),nn.GELU());self.output=nn.Linear(128,31);self.register_buffer("edge_index",torch.from_numpy(EDGE_INDEX.astype("int64")))
 def forward(self,node_state:torch.Tensor,node_mask:torch.Tensor,edge:torch.Tensor,action:torch.Tensor,goal:torch.Tensor,task:torch.Tensor)->torch.Tensor:
  batch=node_state.shape[0];global_features=torch.cat([action,goal,task],dim=1);g=global_features[:,None,:].expand(-1,4,-1);h=self.node_encoder(torch.cat([node_state,node_mask,g],dim=2));source=self.edge_index[0];target=self.edge_index[1]
  for _ in range(2):
   messages=self.message(torch.cat([h[:,source,:],h[:,target,:],edge],dim=2));aggregate=torch.zeros_like(h)
   for i in range(12):aggregate[:,target[i],:]=aggregate[:,target[i],:]+messages[:,i,:]
   h=self.update(torch.cat([h,aggregate],dim=2))
  return 6*torch.tanh(self.output(h))*node_mask
def quaternion_geodesic(predicted:torch.Tensor,target:torch.Tensor)->torch.Tensor:
 losses=[]
 for row in (1,2,3):
  p=predicted[:,row,3:7];t=target[:,row,3:7];p=p/torch.linalg.vector_norm(p,dim=1,keepdim=True).clamp_min(1e-8);t=t/torch.linalg.vector_norm(t,dim=1,keepdim=True).clamp_min(1e-8);losses.append(1-torch.abs((p*t).sum(1)).clamp(max=1))
 return torch.stack(losses,dim=1).mean(1)
__all__=["GraphResidualDynamics","quaternion_geodesic"]
