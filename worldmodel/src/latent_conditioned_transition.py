"""Strict linear transition sidecar conditioned by a causal episode fingerprint."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any,Mapping,Sequence
import math
import numpy as np
from .contracts import ContractValidationError

BASE_DIM=11
TARGET_DIM=6
LATENT_DIM=16

def observable_features(row:Mapping[str,Any])->np.ndarray:
    forbidden=('friction','context_id','role','sibling','counterfactual','post_state','normal_impulse_n_s','force_contact')
    if not isinstance(row,Mapping)or any(k in row for k in forbidden)or set(row)!={'pre_state','action_vector_m_s','history_depth'}:raise ContractValidationError('transition input schema differs')
    pre=row['pre_state']
    if not isinstance(pre,Mapping)or set(pre)!={'robot_position_m','object_position_m','object_velocity_m_s'}:raise ContractValidationError('pre-state schema differs')
    robot=np.asarray(pre['robot_position_m'],float);obj=np.asarray(pre['object_position_m'],float);vel=np.asarray(pre['object_velocity_m_s'],float);action=np.asarray(row['action_vector_m_s'],float);depth=float(row['history_depth'])
    if any(x.shape!=(2,)for x in(robot,obj,vel,action))or not np.isfinite(np.r_[robot,obj,vel,action,depth]).all()or depth not in(1.,2.):raise ContractValidationError('transition input values differ')
    return np.r_[robot,obj,vel,action,robot-obj,depth]

def target(row:Mapping[str,Any])->np.ndarray:
    pre=np.asarray(row['pre_state']['object_position_m'],float);post=np.asarray(row['post_state']['object_position_m'],float);vel=np.asarray(row['post_state']['object_velocity_m_s'],float);impulse=float(row['normal_impulse_n_s']);contact=float(bool(row['force_contact']))
    value=np.r_[post-pre,vel,impulse,contact]
    if value.shape!=(TARGET_DIM,)or not np.isfinite(value).all()or impulse<0:raise ContractValidationError('transition target differs')
    return value

@dataclass(frozen=True,slots=True)
class RidgeTransition:
    conditioned:bool
    ridge:float
    x_mean:tuple[float,...]
    x_scale:tuple[float,...]
    y_mean:tuple[float,...]
    coefficients:tuple[tuple[float,...],...]
    probe_identity:str
    def __post_init__(self):
        d=BASE_DIM+(LATENT_DIM if self.conditioned else 0);xm=np.asarray(self.x_mean,float);xs=np.asarray(self.x_scale,float);ym=np.asarray(self.y_mean,float);coef=np.asarray(self.coefficients,float)
        if not math.isfinite(self.ridge)or self.ridge<=0 or xm.shape!=(d,)or xs.shape!=(d,)or ym.shape!=(TARGET_DIM,)or coef.shape!=(d,TARGET_DIM)or not np.isfinite(np.r_[xm,xs,ym,coef.ravel()]).all()or np.any(xs<=0)or not isinstance(self.probe_identity,str)or len(self.probe_identity)!=64:raise ContractValidationError('transition checkpoint differs')
    def to_dict(self)->dict[str,Any]:return{'schema_version':'worldmodel-latent-conditioned-transition/1.0','conditioned':self.conditioned,'ridge':self.ridge,'x_mean':list(self.x_mean),'x_scale':list(self.x_scale),'y_mean':list(self.y_mean),'coefficients':[list(x)for x in self.coefficients],'probe_identity':self.probe_identity}

def fit(rows:Sequence[Mapping[str,Any]],targets:Sequence[Sequence[float]],latents:Sequence[Sequence[float]],ridge:float,conditioned:bool,probe_identity:str)->RidgeTransition:
    if not rows or len(rows)!=len(latents)or len(rows)!=len(targets):raise ContractValidationError('transition training population differs')
    base=np.asarray([observable_features(r)for r in rows]);z=np.asarray(latents,float)
    if z.shape!=(len(rows),LATENT_DIM)or not np.isfinite(z).all():raise ContractValidationError('episode latent differs')
    x=np.c_[base,z]if conditioned else base;y=np.asarray(targets,float)
    if y.shape!=(len(rows),TARGET_DIM)or not np.isfinite(y).all():raise ContractValidationError('transition targets differ')
    mean=x.mean(0);scale=x.std(0);scale=np.where(scale<1e-9,1.,scale);xn=(x-mean)/scale;ym=y.mean(0);coef=np.linalg.solve(xn.T@xn+float(ridge)*np.eye(xn.shape[1]),xn.T@(y-ym))
    return RidgeTransition(conditioned,float(ridge),tuple(mean),tuple(scale),tuple(ym),tuple(tuple(v)for v in coef),probe_identity)

def from_dict(value:Mapping[str,Any])->RidgeTransition:
    if not isinstance(value,Mapping)or value.get('schema_version')!='worldmodel-latent-conditioned-transition/1.0':raise ContractValidationError('transition checkpoint schema differs')
    return RidgeTransition(bool(value['conditioned']),float(value['ridge']),tuple(value['x_mean']),tuple(value['x_scale']),tuple(value['y_mean']),tuple(tuple(x)for x in value['coefficients']),str(value['probe_identity']))

def predict(model:RidgeTransition,rows:Sequence[Mapping[str,Any]],latents:Sequence[Sequence[float]])->np.ndarray:
    if len(rows)!=len(latents)or not rows:raise ContractValidationError('transition inference population differs')
    base=np.asarray([observable_features(r)for r in rows]);z=np.asarray(latents,float)
    if z.shape!=(len(rows),LATENT_DIM)or not np.isfinite(z).all():raise ContractValidationError('episode latent differs')
    x=np.c_[base,z]if model.conditioned else base
    return (x-np.asarray(model.x_mean))/np.asarray(model.x_scale)@np.asarray(model.coefficients)+np.asarray(model.y_mean)

__all__=['BASE_DIM','LATENT_DIM','RidgeTransition','fit','from_dict','observable_features','predict','target']
