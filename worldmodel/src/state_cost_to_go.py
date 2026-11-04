"""State- and mechanism-conditioned realized cost-to-go regression."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any,Mapping,Sequence
import math
import numpy as np
from .contracts import ContractValidationError
from .dimensioned_mechanism_ranker import ACTIVE
TASK_DIM=104;STATE_DIM=168;FULL_DIM=420
def feature(payload:Mapping[str,Any],state_conditioned:bool,mechanism_conditioned:bool)->np.ndarray:
    required={'robot_object_relative_m','object_velocity_m_s','remaining_goal_m','progress','ordered_actions','episode_latent'}
    if not isinstance(payload,Mapping)or set(payload)!=required:raise ContractValidationError('cost-to-go input schema differs')
    rel=np.asarray(payload['robot_object_relative_m'],float);vel=np.asarray(payload['object_velocity_m_s'],float);goal=np.asarray(payload['remaining_goal_m'],float);progress=float(payload['progress']);a=np.asarray(payload['ordered_actions'],float);z=np.asarray(payload['episode_latent'],float)
    if any(x.shape!=(2,)for x in(rel,vel,goal))or a.shape!=(10,7)or z.shape!=(16,)or not np.isfinite(np.r_[rel,vel,goal,progress,a.ravel(),z]).all()or not 0<=progress<=1 or not np.allclose(a.sum(1),1,rtol=0,atol=1e-12):raise ContractValidationError('cost-to-go input values differ')
    t=np.linspace(.1,1.,10);d=np.r_[a.sum(0),(a*t[:,None]).sum(0)];task=np.r_[goal,progress,goal**2,progress**2,a.ravel(),np.outer(goal,d).ravel()];parts=[task]
    sv=np.r_[rel,vel]
    if state_conditioned:parts.append(np.r_[sv,sv**2,np.outer(sv,d).ravel()])
    if mechanism_conditioned:
        q=z[list(ACTIVE)];parts.append(np.r_[np.outer(q,d).ravel(),np.einsum('i,j,k->ijk',q,goal,d).ravel()])
    return np.concatenate(parts)
@dataclass(frozen=True,slots=True)
class StateCostToGo:
    state_conditioned:bool;mechanism_conditioned:bool;ridge:float;x_mean:tuple[float,...];x_scale:tuple[float,...];intercept:float;coef:tuple[float,...];upstream_identity:str
    def __post_init__(self):
        d=TASK_DIM+(64 if self.state_conditioned else 0)+(252 if self.mechanism_conditioned else 0);xm=np.asarray(self.x_mean);xs=np.asarray(self.x_scale);w=np.asarray(self.coef)
        if not math.isfinite(self.ridge)or self.ridge<=0 or xm.shape!=(d,)or xs.shape!=(d,)or w.shape!=(d,)or np.any(xs<=0)or not np.isfinite(np.r_[xm,xs,self.intercept,w]).all()or not isinstance(self.upstream_identity,str)or len(self.upstream_identity)!=64:raise ContractValidationError('cost-to-go checkpoint differs')
    def to_dict(self):return{'schema_version':'worldmodel-state-cost-to-go/1.0','state_conditioned':self.state_conditioned,'mechanism_conditioned':self.mechanism_conditioned,'ridge':self.ridge,'x_mean':list(self.x_mean),'x_scale':list(self.x_scale),'intercept':self.intercept,'coef':list(self.coef),'upstream_identity':self.upstream_identity}
def fit(payloads:Sequence[Mapping[str,Any]],costs:Sequence[float],ridge:float,state_conditioned:bool,mechanism_conditioned:bool,upstream_identity:str)->StateCostToGo:
    if not payloads or len(payloads)!=len(costs):raise ContractValidationError('cost-to-go population differs')
    x=np.asarray([feature(p,state_conditioned,mechanism_conditioned)for p in payloads]);cost=np.asarray(costs,float)
    if cost.shape!=(len(payloads),)or np.any(cost<0)or not np.isfinite(cost).all():raise ContractValidationError('cost-to-go targets differ')
    mean=x.mean(0);scale=np.where(x.std(0)<1e-9,1.,x.std(0));z=(x-mean)/scale;y=np.log1p(cost);ym=float(y.mean());w=np.linalg.solve(z.T@z+ridge*np.eye(z.shape[1]),z.T@(y-ym));return StateCostToGo(state_conditioned,mechanism_conditioned,float(ridge),tuple(mean),tuple(scale),ym,tuple(w),upstream_identity)
def predict(model:StateCostToGo,payloads:Sequence[Mapping[str,Any]])->np.ndarray:
    if not payloads:raise ContractValidationError('cost-to-go inference is empty')
    x=np.asarray([feature(p,model.state_conditioned,model.mechanism_conditioned)for p in payloads]);y=model.intercept+(x-np.asarray(model.x_mean))/np.asarray(model.x_scale)@np.asarray(model.coef);return np.maximum(0.,np.expm1(np.clip(y,-30,30)))
def from_dict(v:Mapping[str,Any])->StateCostToGo:
    fields={'schema_version','state_conditioned','mechanism_conditioned','ridge','x_mean','x_scale','intercept','coef','upstream_identity'}
    if not isinstance(v,Mapping)or set(v)!=fields or v.get('schema_version')!='worldmodel-state-cost-to-go/1.0':raise ContractValidationError('cost-to-go schema differs')
    return StateCostToGo(bool(v['state_conditioned']),bool(v['mechanism_conditioned']),float(v['ridge']),tuple(v['x_mean']),tuple(v['x_scale']),float(v['intercept']),tuple(v['coef']),str(v['upstream_identity']))
__all__=['StateCostToGo','feature','fit','from_dict','predict']
