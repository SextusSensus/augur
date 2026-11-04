"""Bounded horizon-dependent anchoring for recursive physical state."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any,Mapping
import math
import numpy as np
from .contracts import ContractValidationError

@dataclass(frozen=True,slots=True)
class ConservativeAnchor:
    retention:float
    floor:float
    model_identity:str
    def __post_init__(self):
        if self.retention not in(.85,.9,.95,1.)or self.floor not in(.25,.5,.75)or not isinstance(self.model_identity,str)or len(self.model_identity)!=64:raise ContractValidationError('conservative anchor differs')
    def alpha(self,horizon:int)->float:
        if not isinstance(horizon,int)or not 1<=horizon<=10:raise ContractValidationError('anchor horizon differs')
        return max(self.floor,self.retention**(horizon-1))
    def to_dict(self):return{'schema_version':'worldmodel-conservative-anchor/1.0','retention':self.retention,'floor':self.floor,'model_identity':self.model_identity,'alphas':[self.alpha(h)for h in range(1,11)]}

def from_dict(v:Mapping[str,Any])->ConservativeAnchor:
    if not isinstance(v,Mapping)or v.get('schema_version')!='worldmodel-conservative-anchor/1.0':raise ContractValidationError('anchor schema differs')
    anchor=ConservativeAnchor(float(v['retention']),float(v['floor']),str(v['model_identity']))
    if set(v)!={'schema_version','retention','floor','model_identity','alphas'}or not np.allclose(v['alphas'],[anchor.alpha(h)for h in range(1,11)],rtol=0,atol=1e-15):raise ContractValidationError('anchor payload differs')
    return anchor

def apply(anchor:ConservativeAnchor,initial:Mapping[str,Any],raw:Mapping[str,Any],horizon:int)->dict[str,Any]:
    if not isinstance(initial,Mapping)or not isinstance(raw,Mapping)or any(k not in initial for k in('object_position_m','object_velocity_m_s'))or any(k not in raw for k in('object_position_m','object_velocity_m_s','robot_position_m','normal_impulse_n_s','force_contact')):raise ContractValidationError('anchor state differs')
    a=anchor.alpha(horizon);x0=np.asarray(initial['object_position_m'],float);v0=np.asarray(initial['object_velocity_m_s'],float);x=np.asarray(raw['object_position_m'],float);v=np.asarray(raw['object_velocity_m_s'],float)
    if any(q.shape!=(2,)for q in(x0,v0,x,v))or not np.isfinite(np.r_[x0,v0,x,v]).all():raise ContractValidationError('anchor values differ')
    return{**raw,'object_position_m':(x0+a*(x-x0)).tolist(),'object_velocity_m_s':(v0+a*(v-v0)).tolist()}

__all__=['ConservativeAnchor','apply','from_dict']
