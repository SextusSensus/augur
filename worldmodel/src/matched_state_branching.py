"""Contracts for exact replayed-state counterfactual branching."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Mapping,Sequence
from .contracts import ContractValidationError
@dataclass(frozen=True,slots=True)
class MatchedBranchSpec:
    anchor_histories:Mapping[str,tuple[str,...]];sequences:Mapping[str,tuple[str,...]];action_names:tuple[str,...];branch_horizon:int
    def __post_init__(self):
        allowed=set(self.action_names)
        if len(self.anchor_histories)!=4 or len(self.sequences)!=12 or len(allowed)!=7 or not 1<=self.branch_horizon<=10:raise ContractValidationError('matched branch population differs')
        if any(not key or len(history)>9 or any(a not in allowed for a in history)for key,history in self.anchor_histories.items()):raise ContractValidationError('anchor history differs')
        if any(len(seq)!=10 or any(a not in allowed for a in seq)for seq in self.sequences.values()):raise ContractValidationError('branch sequence differs')
    def future(self,sequence_id:str)->tuple[str,...]:
        if sequence_id not in self.sequences:raise ContractValidationError('unknown branch sequence')
        return self.sequences[sequence_id][:self.branch_horizon]
    def padded(self,sequence_id:str)->tuple[str,...]:return self.future(sequence_id)+('idle',)*(10-self.branch_horizon)
__all__=['MatchedBranchSpec']
