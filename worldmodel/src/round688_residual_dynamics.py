from __future__ import annotations
import torch
import torch.nn as nn
class ResidualSuccessorModel(nn.Module):
 def __init__(self):
  super().__init__();self.network=nn.Sequential(nn.Linear(477,512),nn.LayerNorm(512),nn.GELU(),nn.Linear(512,256),nn.LayerNorm(256),nn.GELU(),nn.Linear(256,124))
 def forward(self,x:torch.Tensor)->torch.Tensor:return 6.0*torch.tanh(self.network(x))
def normalize_actor_quaternions(state:torch.Tensor)->torch.Tensor:
 rows=[]
 for row in range(4):
  value=state[:,row,:]
  if row>0:
   q=value[:,3:7];q=q/torch.linalg.vector_norm(q,dim=1,keepdim=True).clamp_min(1e-8);value=torch.cat([value[:,:3],q,value[:,7:]],dim=1)
  rows.append(value)
 return torch.stack(rows,dim=1)
def rotate(q:torch.Tensor,v:torch.Tensor)->torch.Tensor:
 q=q/torch.linalg.vector_norm(q,dim=-1,keepdim=True).clamp_min(1e-8);xyz=q[...,1:];uv=torch.linalg.cross(xyz,v);uuv=torch.linalg.cross(xyz,uv);return v+2*(q[...,:1]*uv+uuv)
def task_utility(state:torch.Tensor,current:torch.Tensor,geometry:torch.Tensor,tasks:torch.Tensor)->torch.Tensor:
 drift=(torch.linalg.vector_norm(state[:,2,:3]-current[:,2,:3],dim=1)+torch.linalg.vector_norm(state[:,3,:3]-current[:,3,:3],dim=1))/.01;result=torch.empty(len(state),device=state.device)
 pick=tasks==0
 if pick.any():
  distance=torch.linalg.vector_norm(state[pick,1,:3]-current[pick,2,:3],dim=1);speed=torch.linalg.vector_norm(state[pick,0,22:29],dim=1);result[pick]=-distance/geometry[pick,0]-torch.clamp(speed-geometry[pick,1],min=0)/geometry[pick,1]-drift[pick]
 push=tasks==1
 if push.any():
  distance=torch.linalg.vector_norm(state[push,1,:2]-current[push,2,:2],dim=1);z=torch.clamp(state[push,1,2]-geometry[push,1],min=0)/.005;result[push]=-distance/geometry[push,0]-z-drift[push]
 peg=tasks==2
 if peg.any():
  ps=state[peg];cur=current[peg];g=geometry[peg];local=torch.zeros((int(peg.sum()),3),device=state.device);local[:,0]=g[:,0];head=ps[:,1,:3]+rotate(ps[:,1,3:7],local);hole_local=torch.stack([torch.zeros_like(g[:,2]),g[:,2],g[:,3]],dim=1);boxq=cur[:,2,3:7];hole=cur[:,2,:3]+rotate(boxq,hole_local);inverse=boxq.clone();inverse[:,1:]*=-1;inside=rotate(inverse,head-hole);violation=torch.clamp(g[:,5]-inside[:,0],min=0)/.015+inside[:,1].abs()/g[:,4]+inside[:,2].abs()/g[:,4];result[peg]=-violation-drift[peg]
 return result
__all__=["ResidualSuccessorModel","normalize_actor_quaternions","task_utility"]
