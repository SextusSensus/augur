"""Compose state kinematics and mechanism-aware terminal quantity heads."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any,Mapping,Sequence
import numpy as np
from .block_regularized_terminal_outcome import BlockRegularizedTerminalOutcome,from_dict as block_from_dict,predict as block_predict
from .contracts import ContractValidationError
@dataclass(frozen=True,slots=True)
class QuantitySpecificTerminalOutcome:
    mechanism_mask:tuple[bool,...];state_model:BlockRegularizedTerminalOutcome;mechanism_model:BlockRegularizedTerminalOutcome
    def __post_init__(self):
        if len(self.mechanism_mask)!=5 or not any(self.mechanism_mask)or not self.state_model.state_conditioned or self.state_model.mechanism_conditioned or not self.mechanism_model.state_conditioned or not self.mechanism_model.mechanism_conditioned:raise ContractValidationError('quantity-specific terminal composition differs')
        if self.state_model.upstream_identity!=self.mechanism_model.upstream_identity:raise ContractValidationError('quantity-specific lineage differs')
    def to_dict(self):return{'schema_version':'worldmodel-quantity-specific-terminal-outcome/1.0','mechanism_mask':list(self.mechanism_mask),'state_model':self.state_model.to_dict(),'mechanism_model':self.mechanism_model.to_dict()}
def predict(model:QuantitySpecificTerminalOutcome,payloads:Sequence[Mapping[str,Any]])->np.ndarray:
    base=block_predict(model.state_model,payloads);mechanism=block_predict(model.mechanism_model,payloads);mask=np.asarray(model.mechanism_mask,bool);base[:,mask]=mechanism[:,mask];base[:,4]=np.maximum(0.,base[:,4]);return base
def from_dict(v:Mapping[str,Any])->QuantitySpecificTerminalOutcome:
    if not isinstance(v,Mapping)or set(v)!={'schema_version','mechanism_mask','state_model','mechanism_model'}or v.get('schema_version')!='worldmodel-quantity-specific-terminal-outcome/1.0':raise ContractValidationError('quantity-specific schema differs')
    return QuantitySpecificTerminalOutcome(tuple(bool(x)for x in v['mechanism_mask']),block_from_dict(v['state_model']),block_from_dict(v['mechanism_model']))
__all__=['QuantitySpecificTerminalOutcome','from_dict','predict']
