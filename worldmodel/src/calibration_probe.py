"""Executable causal probe contract and observed-transition fingerprint."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any,Mapping,Sequence
import math
import numpy as np
from .contracts import ContractValidationError
from .episode_physics_latent import aggregate,estimate,schema

@dataclass(frozen=True,slots=True)
class CalibrationProbe:
    actions: tuple[str,...]
    action_vectors_m_s: Mapping[str,tuple[float,float]]
    duration_s: float
    decoder_ridge: float
    latent_schema_identity: str
    def __post_init__(self):
        if not 1<=len(self.actions)<=3 or len(set(self.action_vectors_m_s))!=7 or any(a not in self.action_vectors_m_s for a in self.actions)or not math.isfinite(self.duration_s)or self.duration_s<=0 or not math.isfinite(self.decoder_ridge)or self.decoder_ridge<=0 or not isinstance(self.latent_schema_identity,str)or len(self.latent_schema_identity)!=64:raise ContractValidationError('calibration probe is invalid')
        for value in self.action_vectors_m_s.values():
            x=np.asarray(value,float)
            if x.shape!=(2,)or not np.isfinite(x).all()or np.linalg.norm(x)>1.5+1e-12:raise ContractValidationError('calibration action is invalid')
    def to_dict(self)->dict[str,Any]:return{'schema_version':'worldmodel-calibration-probe/1.0','actions':list(self.actions),'action_vectors_m_s':{k:list(v)for k,v in sorted(self.action_vectors_m_s.items())},'duration_s':self.duration_s,'decoder_ridge':self.decoder_ridge,'latent_schema_identity':self.latent_schema_identity,'latent_schema':schema()}

def transition_payload(row:Mapping[str,Any],duration_s:float)->dict[str,Any]:
    if not isinstance(row,Mapping)or any(k not in row for k in('pre_state','post_state','action_vector_m_s','force_contact','normal_impulse_n_s')):raise ContractValidationError('probe transition fields differ')
    if any(k in row for k in ('sibling','counterfactual','unexecuted_transition')):raise ContractValidationError('probe transition contains noncausal data')
    pre=row['pre_state'];post=row['post_state'];p0=np.asarray(pre['object_position_m'],float);p1=np.asarray(post['object_position_m'],float);v0=np.asarray(pre['object_velocity_m_s'],float);v1=np.asarray(post['object_velocity_m_s'],float);j=float(row['normal_impulse_n_s'])
    if j<0:raise ContractValidationError('probe impulse is negative')
    return{'robot_position_m':post['robot_position_m'],'object_position_m':post['object_position_m'],'object_velocity_m_s':post['object_velocity_m_s'],'action_velocity_m_s':[0.,0.],'duration_s':duration_s,'history_initialized':True,'prior_action_velocity_m_s':row['action_vector_m_s'],'prior_object_displacement_m':(p1-p0).tolist(),'prior_object_velocity_change_m_s':(v1-v0).tolist(),'prior_force_contact':bool(row['force_contact']),'prior_normal_impulse_n_s':j}

def fingerprint(transitions:Sequence[Mapping[str,Any]],duration_s:float)->np.ndarray:
    if not 1<=len(transitions)<=3:raise ContractValidationError('probe transition count is invalid')
    return aggregate([estimate(transition_payload(row,duration_s))for row in transitions])

__all__=['CalibrationProbe','fingerprint','transition_payload']
