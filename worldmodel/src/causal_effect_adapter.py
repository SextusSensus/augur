"""Identity-bound projection of unsupported action effects to a reference."""
from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Any,Mapping
import numpy as np
from .contracts import ContractValidationError

@dataclass(frozen=True,slots=True)
class CausalEffectAdapter:
 state_checkpoint_sha256:str;contact_checkpoint_sha256:str;impulse_checkpoint_sha256:str;history_adapter_sha256:str;effect_threshold:float;reference_action:str
 def __post_init__(self):
  ids=(self.state_checkpoint_sha256,self.contact_checkpoint_sha256,self.impulse_checkpoint_sha256,self.history_adapter_sha256)
  if any(len(x)!=64 or any(c not in '0123456789abcdef' for c in x) for x in ids) or not math.isfinite(self.effect_threshold) or not 0<self.effect_threshold<1 or self.reference_action!='idle':raise ContractValidationError('causal effect adapter is invalid')
 def to_dict(self):return {'schema_version':'worldmodel-causal-effect-adapter/1.0','state_checkpoint_sha256':self.state_checkpoint_sha256,'contact_checkpoint_sha256':self.contact_checkpoint_sha256,'impulse_checkpoint_sha256':self.impulse_checkpoint_sha256,'history_adapter_sha256':self.history_adapter_sha256,'effect_threshold':self.effect_threshold,'reference_action':self.reference_action,'impulse_unit':'N*s','no_effect_semantics':'reference_state_zero_contact_zero_impulse'}
def project(adapter,*,effect_probability,raw_state,reference_state,conditional_impulse_n_s):
 p=float(effect_probability);j=float(conditional_impulse_n_s);raw=np.asarray(raw_state,float);ref=np.asarray(reference_state,float)
 if not math.isfinite(p) or not 0<=p<=1 or not math.isfinite(j) or j<0 or raw.shape!=(4,) or ref.shape!=(4,) or not np.isfinite(raw).all() or not np.isfinite(ref).all():raise ContractValidationError('causal effect projection input is invalid')
 effect=p>=adapter.effect_threshold
 return {'effect':bool(effect),'state':(raw if effect else ref).copy(),'contact_probability':p if effect else 0.,'impulse_n_s':j if effect else 0.}
def from_dict(p:Mapping[str,Any]):
 fields={'schema_version','state_checkpoint_sha256','contact_checkpoint_sha256','impulse_checkpoint_sha256','history_adapter_sha256','effect_threshold','reference_action','impulse_unit','no_effect_semantics'}
 if not isinstance(p,Mapping) or set(p)!=fields or p.get('schema_version')!='worldmodel-causal-effect-adapter/1.0' or p.get('impulse_unit')!='N*s' or p.get('no_effect_semantics')!='reference_state_zero_contact_zero_impulse':raise ContractValidationError('causal effect adapter fields differ')
 return CausalEffectAdapter(str(p['state_checkpoint_sha256']),str(p['contact_checkpoint_sha256']),str(p['impulse_checkpoint_sha256']),str(p['history_adapter_sha256']),float(p['effect_threshold']),str(p['reference_action']))
