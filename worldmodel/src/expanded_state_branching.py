"""Contract for expanded equal-depth matched-state intervention histories."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Mapping
from .contracts import ContractValidationError
@dataclass(frozen=True,slots=True)
class ExpandedBranchSpec:
 anchor_histories:Mapping[str,tuple[str,...]];sequences:Mapping[str,tuple[str,...]];action_names:tuple[str,...];branch_horizon:int
 def __post_init__(self):
  allowed=set(self.action_names);depths={len(x)for x in self.anchor_histories.values()}
  if len(self.anchor_histories)!=12 or len(self.sequences)!=12 or len(allowed)!=7 or depths!={4}or self.branch_horizon!=4:raise ContractValidationError('expanded branch population differs')
  if len(set(self.anchor_histories.values()))!=12 or any(any(a not in allowed for a in x)for x in self.anchor_histories.values()):raise ContractValidationError('expanded anchor histories differ')
  if any(len(x)!=10 or any(a not in allowed for a in x)for x in self.sequences.values()):raise ContractValidationError('expanded candidate sequences differ')
 def future(self,sequence_id):
  if sequence_id not in self.sequences:raise ContractValidationError('unknown expanded branch sequence')
  return self.sequences[sequence_id][:self.branch_horizon]
 def padded(self,sequence_id):return self.future(sequence_id)+('idle',)*(10-self.branch_horizon)
__all__=['ExpandedBranchSpec']
