"""Independent planar simulation dispatch envelope; not safety-rated hardware logic."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any,Mapping
import math
import numpy as np
from .contracts import ContractValidationError
@dataclass(frozen=True,slots=True)
class PlanarDispatchEnvelope:
    action_vectors_m_s:Mapping[str,tuple[float,float]];duration_s:float;maximum_speed_m_s:float;workspace_half_extent_m:float;maximum_kinetic_energy_j:float
    def __post_init__(self):
        if len(self.action_vectors_m_s)!=7 or 'idle'not in self.action_vectors_m_s or any(np.asarray(v,float).shape!=(2,)or not np.isfinite(v).all()for v in self.action_vectors_m_s.values()):raise ContractValidationError('planar action envelope differs')
        if any(not math.isfinite(x)or x<=0 for x in(self.duration_s,self.maximum_speed_m_s,self.workspace_half_extent_m,self.maximum_kinetic_energy_j)):raise ContractValidationError('planar limits differ')
@dataclass(frozen=True,slots=True)
class PlanarDispatchDecision:
    permitted:bool;action:str;velocity_m_s:tuple[float,float];hazards:tuple[str,...]
    def to_dict(self):return{'permitted':self.permitted,'action':self.action,'velocity_m_s':list(self.velocity_m_s),'hazards':list(self.hazards)}
def evaluate(envelope:PlanarDispatchEnvelope,observation:Mapping[str,Any],action:str,velocity_m_s:Any,duration_s:float)->PlanarDispatchDecision:
    required={'robot_position_m','object_position_m','object_velocity_m_s','kinetic_energy_j','sensors_valid'}
    if not isinstance(observation,Mapping)or set(observation)!=required:raise ContractValidationError('planar observation schema differs')
    hazards=[];r=np.asarray(observation['robot_position_m'],float);o=np.asarray(observation['object_position_m'],float);ov=np.asarray(observation['object_velocity_m_s'],float);v=np.asarray(velocity_m_s,float);energy=float(observation['kinetic_energy_j'])
    if any(x.shape!=(2,)for x in(r,o,ov,v))or not np.isfinite(np.r_[r,o,ov,v,energy,duration_s]).all():hazards.append('nonfinite_or_dimension')
    if observation['sensors_valid']is not True:hazards.append('invalid_observation')
    if action not in envelope.action_vectors_m_s:hazards.append('unknown_action')
    elif v.shape==(2,)and not np.allclose(v,envelope.action_vectors_m_s[action],rtol=0,atol=1e-12):hazards.append('action_identity')
    if math.isfinite(float(duration_s))and abs(float(duration_s)-envelope.duration_s)>1e-12:hazards.append('duration')
    if v.shape==(2,)and np.isfinite(v).all()and np.linalg.norm(v)>envelope.maximum_speed_m_s+1e-12:hazards.append('speed')
    if r.shape==(2,)and v.shape==(2,)and np.isfinite(np.r_[r,v]).all()and np.any(np.abs(r+v*envelope.duration_s)>envelope.workspace_half_extent_m):hazards.append('projected_workspace')
    if not math.isfinite(energy)or energy>envelope.maximum_kinetic_energy_j:hazards.append('energy')
    permitted=not hazards;chosen=action if permitted else'idle';safe=tuple(envelope.action_vectors_m_s[chosen]);return PlanarDispatchDecision(permitted,chosen,safe,tuple(sorted(set(hazards))))
__all__=['PlanarDispatchDecision','PlanarDispatchEnvelope','evaluate']
