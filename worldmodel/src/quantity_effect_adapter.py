"""Independent identity-bound causal effect projection by physical quantity."""
from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Any,Mapping
from .contracts import ContractValidationError

QUANTITIES=('position_x','velocity_x','contact','impulse')
@dataclass(frozen=True,slots=True)
class QuantityEffectAdapter:
 state_checkpoint_sha256:str;contact_checkpoint_sha256:str;impulse_checkpoint_sha256:str;history_adapter_sha256:str;thresholds:Mapping[str,float];reference_action:str
 def __post_init__(self):
  ids=(self.state_checkpoint_sha256,self.contact_checkpoint_sha256,self.impulse_checkpoint_sha256,self.history_adapter_sha256)
  if any(len(x)!=64 or any(c not in '0123456789abcdef' for c in x) for x in ids) or set(self.thresholds)!=set(QUANTITIES) or any(not math.isfinite(float(v)) or float(v)<0 for v in self.thresholds.values()) or self.reference_action!='idle':raise ContractValidationError('quantity effect adapter is invalid')
 def to_dict(self):return {'schema_version':'worldmodel-quantity-effect-adapter/1.0','state_checkpoint_sha256':self.state_checkpoint_sha256,'contact_checkpoint_sha256':self.contact_checkpoint_sha256,'impulse_checkpoint_sha256':self.impulse_checkpoint_sha256,'history_adapter_sha256':self.history_adapter_sha256,'thresholds':{k:float(self.thresholds[k]) for k in QUANTITIES},'reference_action':self.reference_action,'units':{'position_x':'m','velocity_x':'m/s','contact':'probability','impulse':'N*s'},'contact_score_semantics':'binary_causal_effect'}
def project(adapter,*,raw,reference):
 if set(raw)!=set(QUANTITIES) or set(reference)!=set(QUANTITIES):raise ContractValidationError('quantity effect projection fields differ')
 out={}
 for q in QUANTITIES:
  v=float(raw[q]);r=float(reference[q]);score=v if q=='contact' else abs(v-r);threshold=float(adapter.thresholds[q])
  if not math.isfinite(v) or not math.isfinite(r) or (q in {'contact','impulse'} and (v<0 or r<0)) or (q=='contact' and (v>1 or r>1)):raise ContractValidationError('quantity effect projection value is invalid')
  effect=score>=threshold if threshold>0 else score>0
  out[q]={'effect':bool(effect),'score':float(score),'value':float((1. if effect else 0.) if q=='contact' else (v if effect else r))}
 return out
def from_dict(p:Mapping[str,Any]):
 fields={'schema_version','state_checkpoint_sha256','contact_checkpoint_sha256','impulse_checkpoint_sha256','history_adapter_sha256','thresholds','reference_action','units','contact_score_semantics'}
 units={'position_x':'m','velocity_x':'m/s','contact':'probability','impulse':'N*s'}
 if not isinstance(p,Mapping) or set(p)!=fields or p.get('schema_version')!='worldmodel-quantity-effect-adapter/1.0' or p.get('units')!=units or p.get('contact_score_semantics')!='binary_causal_effect':raise ContractValidationError('quantity effect adapter fields differ')
 return QuantityEffectAdapter(str(p['state_checkpoint_sha256']),str(p['contact_checkpoint_sha256']),str(p['impulse_checkpoint_sha256']),str(p['history_adapter_sha256']),dict(p['thresholds']),str(p['reference_action']))
