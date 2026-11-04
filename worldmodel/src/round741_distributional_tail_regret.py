from __future__ import annotations
import torch
import torch.nn as nn
import torch.nn.functional as F

class DistributionalTailRegretModel(nn.Module):
    HISTORY_WIDTH=204; CANDIDATE_WIDTH=273
    def __init__(self)->None:
        super().__init__();self.history_encoder=nn.GRU(self.HISTORY_WIDTH,128,batch_first=True);self.trunk=nn.Sequential(nn.Linear(128+self.CANDIDATE_WIDTH,256),nn.LayerNorm(256),nn.GELU(),nn.Linear(256,128),nn.LayerNorm(128),nn.GELU());self.utility=nn.Linear(128,1);self.regret_median=nn.Linear(128,1);self.regret_q90=nn.Linear(128,1);self.catastrophic_logit=nn.Linear(128,1)
    def forward(self,history:torch.Tensor,lengths:torch.Tensor,candidate:torch.Tensor)->dict[str,torch.Tensor]:
        if history.ndim!=3 or lengths.ndim!=1 or candidate.ndim!=3 or candidate.shape[-1]!=self.CANDIDATE_WIDTH:raise ValueError("Round741 distributional tensor shapes differ")
        packed=nn.utils.rnn.pack_padded_sequence(history,lengths.cpu(),batch_first=True,enforce_sorted=False);_,hidden=self.history_encoder(packed);context=hidden[-1,:,None].expand(-1,candidate.shape[1],-1);encoded=self.trunk(torch.cat([context,candidate],dim=-1));median=F.softplus(self.regret_median(encoded).squeeze(-1));q90=median+F.softplus(self.regret_q90(encoded).squeeze(-1));return {"expected_utility":self.utility(encoded).squeeze(-1),"regret_median":median,"regret_q90":q90,"catastrophic_logit":self.catastrophic_logit(encoded).squeeze(-1)}

__all__=["DistributionalTailRegretModel"]
