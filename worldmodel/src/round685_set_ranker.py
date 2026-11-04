from __future__ import annotations
import torch
import torch.nn as nn

class SharedCandidateSetRanker(nn.Module):
    def __init__(self,input_width:int=477):
        super().__init__()
        self.encoder=nn.Sequential(nn.Linear(input_width,256),nn.LayerNorm(256),nn.GELU(),nn.Linear(256,128),nn.LayerNorm(128),nn.GELU())
        self.score_head=nn.Sequential(nn.Linear(256,128),nn.LayerNorm(128),nn.GELU(),nn.Linear(128,1))
    def forward(self,x:torch.Tensor)->torch.Tensor:
        encoded=self.encoder(x); context=encoded.max(dim=1,keepdim=True).values.expand(-1,x.shape[1],-1)
        return self.score_head(torch.cat([encoded,context],dim=-1)).squeeze(-1)
    def forward_exact(self,x:torch.Tensor)->torch.Tensor:
        if x.ndim!=3 or x.shape[0]!=1: raise ValueError("exact inference requires one candidate set")
        encoded=torch.stack([self.encoder(x[:,i,:]).squeeze(0) for i in range(x.shape[1])],dim=0)
        context=encoded.max(dim=0).values
        return torch.stack([self.score_head(torch.cat([encoded[i],context])[None,:]).squeeze() for i in range(x.shape[1])])

__all__=["SharedCandidateSetRanker"]
