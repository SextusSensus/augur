"""Dimensioned terminal physical objective and uncertainty radius."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any,Mapping,Sequence
import math
import numpy as np
from .contracts import ContractValidationError

@dataclass(frozen=True,slots=True)
class TerminalProgramObjective:
    target_relative_m:tuple[float,float];position_scale_m:float;velocity_scale_m_s:float;velocity_weight:float;impulse_scale_n_s:float;impulse_weight:float
    def __post_init__(self):
        if np.asarray(self.target_relative_m).shape!=(2,)or not np.isfinite(self.target_relative_m).all()or any(not math.isfinite(x)or x<=0 for x in(self.position_scale_m,self.velocity_scale_m_s,self.velocity_weight,self.impulse_scale_n_s,self.impulse_weight)):raise ContractValidationError('terminal objective differs')
    def cost(self,initial_position_m:Sequence[float],terminal:Mapping[str,Any],cumulative_impulse_n_s:float)->float:
        x0=np.asarray(initial_position_m,float);x=np.asarray(terminal['object_position_m'],float);v=np.asarray(terminal['object_velocity_m_s'],float);j=float(cumulative_impulse_n_s)
        if any(a.shape!=(2,)for a in(x0,x,v))or not np.isfinite(np.r_[x0,x,v,j]).all()or j<0:raise ContractValidationError('terminal outcome differs')
        e=(x-(x0+np.asarray(self.target_relative_m)))/self.position_scale_m;return float(e@e+self.velocity_weight*(v@v)/(self.velocity_scale_m_s**2)+self.impulse_weight*(j/self.impulse_scale_n_s)**2)
    def radius(self,initial_position_m:Sequence[float],terminal:Mapping[str,Any],envelope:Sequence[float])->float:
        x0=np.asarray(initial_position_m,float);x=np.asarray(terminal['object_position_m'],float);v=np.asarray(terminal['object_velocity_m_s'],float);u=np.asarray(envelope,float)
        if u.shape!=(4,)or np.any(u<0)or not np.isfinite(np.r_[x0,x,v,u]).all():raise ContractValidationError('terminal uncertainty differs')
        e=x-(x0+np.asarray(self.target_relative_m));return float(np.sum(2*np.abs(e)*u[:2]+u[:2]**2)/self.position_scale_m**2+self.velocity_weight*np.sum(2*np.abs(v)*u[2:]+u[2:]**2)/self.velocity_scale_m_s**2)

__all__=['TerminalProgramObjective']
