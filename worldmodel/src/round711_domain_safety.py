from __future__ import annotations
import torch
import torch.nn as nn
from .round705_selective_shrinkage import apply_fieldwise_shrinkage
class DomainSafetyGate(nn.Module):
 INPUT_WIDTH=49
 def __init__(self):
  super().__init__();self.trunk=nn.Sequential(nn.Linear(49,96),nn.LayerNorm(96),nn.GELU(),nn.Linear(96,96),nn.GELU());self.strength=nn.Linear(96,8);self.accept=nn.Linear(96,1)
 def forward(self,features):
  h=self.trunk(features);return torch.sigmoid(self.strength(h)).reshape(-1,4,2),torch.sigmoid(self.accept(h)).squeeze(-1)
def apply_safe_correction(recursive,corrected,strength,acceptance,threshold=.5):
 active=(acceptance>=threshold).to(recursive.dtype)[:,None,None];return recursive+active*(apply_fieldwise_shrinkage(recursive,corrected,strength)-recursive)
class FieldDomainSafetyGate(nn.Module):
 INPUT_WIDTH=49
 def __init__(self):
  super().__init__();self.trunk=nn.Sequential(nn.Linear(49,96),nn.LayerNorm(96),nn.GELU(),nn.Linear(96,96),nn.GELU());self.strength=nn.Linear(96,8);self.accept=nn.Linear(96,2)
 def forward(self,features):
  h=self.trunk(features);return torch.sigmoid(self.strength(h)).reshape(-1,4,2),torch.sigmoid(self.accept(h))
def apply_field_safe_correction(recursive,corrected,strength,acceptance,threshold=.5,hard=True):
 weights=strength.clone();active=(acceptance>=threshold).to(recursive.dtype) if hard else acceptance;weights[:,:,0]*=active[:,0,None];weights[:,:,1]*=active[:,1,None];return apply_fieldwise_shrinkage(recursive,corrected,weights)
__all__=["DomainSafetyGate","apply_safe_correction","FieldDomainSafetyGate","apply_field_safe_correction"]
