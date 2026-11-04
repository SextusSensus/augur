"""Observable transition fingerprint for episode-level physical identification."""
from __future__ import annotations
from typing import Any,Mapping,Sequence
import math
import numpy as np
from .contracts import ContractValidationError
from .temporal_contact_state_model import validate_temporal_input

LATENT_NAMES=('signed_speed_decay_m_s2','dissipation_m_s2','action_tracking','path_efficiency','velocity_change_per_impulse_kg_inv','impulse_per_action_speed_kg','lateral_response','prior_contact')
UNITS=('m/s^2','m/s^2','dimensionless','dimensionless','1/kg','kg','dimensionless','binary')

def estimate(payload:Mapping[str,Any])->np.ndarray:
    raw=validate_temporal_input(payload)
    if not payload['history_initialized']:raise ContractValidationError('episode physics latent requires initialized history')
    v1=np.asarray(payload['object_velocity_m_s'],float);dv=np.asarray(payload['prior_object_velocity_change_m_s'],float);v0=v1-dv;a=np.asarray(payload['prior_action_velocity_m_s'],float);dx=np.asarray(payload['prior_object_displacement_m'],float);dt=float(payload['duration_s']);j=float(payload['prior_normal_impulse_n_s']);speed0=float(np.linalg.norm(v0));speed1=float(np.linalg.norm(v1));aspeed=float(np.linalg.norm(a));decay=(speed0-speed1)/dt
    result=np.asarray([decay,max(0.,decay),float(v1@a)/(aspeed**2+.01),float(np.linalg.norm(dx))/(aspeed*dt+.01),float(np.linalg.norm(dv))/(j+.01),j/(aspeed+.05),abs(float(v1[1]))/(speed1+.01),float(payload['prior_force_contact'])])
    if result.shape!=(8,)or not np.isfinite(result).all():raise ContractValidationError('episode physics latent is invalid')
    return result

def aggregate(latents:Sequence[Sequence[float]])->np.ndarray:
    values=np.asarray(latents,float)
    if values.ndim!=2 or values.shape[0]==0 or values.shape[1]!=8 or not np.isfinite(values).all():raise ContractValidationError('episode latent aggregation is invalid')
    return np.r_[np.median(values,axis=0),np.percentile(values,75,axis=0)-np.percentile(values,25,axis=0)]

def schema()->dict[str,Any]:
    return{'schema_version':'worldmodel-episode-physics-latent/1.0','latent_names':list(LATENT_NAMES),'units':list(UNITS),'aggregation':['coordinate_median','coordinate_interquartile_range'],'equations':['(||v0||-||v1||)/dt','max(0,signed_speed_decay)','dot(v1,a)/(||a||^2+0.01)','||dx||/(||a||*dt+0.01)','||dv||/(J+0.01)','J/(||a||+0.05)','abs(v1_y)/(||v1||+0.01)','prior_contact']}

__all__=['LATENT_NAMES','UNITS','aggregate','estimate','schema']
