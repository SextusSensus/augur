"""Goal-independent terminal displacement, velocity, and impulse prediction."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any,Mapping,Sequence
import math
import numpy as np
from .contracts import ContractValidationError
from .dimensioned_mechanism_ranker import ACTIVE
BASE_DIM=72;STATE_DIM=136;FULL_DIM=244;TARGET_DIM=5
def feature(payload:Mapping[str,Any],state_conditioned:bool,mechanism_conditioned:bool)->np.ndarray:
    required={'robot_object_relative_m','object_velocity_m_s','progress','ordered_actions','episode_latent'}
    if not isinstance(payload,Mapping)or set(payload)!=required:raise ContractValidationError('terminal outcome input schema differs')
    rel=np.asarray(payload['robot_object_relative_m'],float);vel=np.asarray(payload['object_velocity_m_s'],float);progress=float(payload['progress']);a=np.asarray(payload['ordered_actions'],float);z=np.asarray(payload['episode_latent'],float)
    if rel.shape!=(2,)or vel.shape!=(2,)or a.shape!=(10,7)or z.shape!=(16,)or not np.isfinite(np.r_[rel,vel,progress,a.ravel(),z]).all()or not 0<=progress<=1 or not np.allclose(a.sum(1),1,rtol=0,atol=1e-12):raise ContractValidationError('terminal outcome values differ')
    t=np.linspace(.1,1.,10);d=np.r_[a.sum(0),(a*t[:,None]).sum(0)];parts=[np.r_[progress,progress**2,a.ravel()]];sv=np.r_[rel,vel]
    if state_conditioned:parts.append(np.r_[sv,sv**2,np.outer(sv,d).ravel()])
    if mechanism_conditioned:
        q=z[list(ACTIVE)];parts.append(np.r_[np.outer(q,d).ravel(),np.outer(q,sv).ravel()])
    return np.concatenate(parts)
@dataclass(frozen=True,slots=True)
class FactorizedStateTerminalOutcome:
    state_conditioned:bool;mechanism_conditioned:bool;ridge:float;x_mean:tuple[float,...];x_scale:tuple[float,...];y_mean:tuple[float,...];coef:tuple[tuple[float,...],...];upstream_identity:str
    def __post_init__(self):
        d=BASE_DIM+(64 if self.state_conditioned else 0)+(108 if self.mechanism_conditioned else 0);xm=np.asarray(self.x_mean);xs=np.asarray(self.x_scale);ym=np.asarray(self.y_mean);w=np.asarray(self.coef)
        if not math.isfinite(self.ridge)or self.ridge<=0 or xm.shape!=(d,)or xs.shape!=(d,)or ym.shape!=(TARGET_DIM,)or w.shape!=(d,TARGET_DIM)or np.any(xs<=0)or not np.isfinite(np.r_[xm,xs,ym,w.ravel()]).all()or not isinstance(self.upstream_identity,str)or len(self.upstream_identity)!=64:raise ContractValidationError('terminal outcome checkpoint differs')
    def to_dict(self):return{'schema_version':'worldmodel-factorized-state-terminal-outcome/1.0','state_conditioned':self.state_conditioned,'mechanism_conditioned':self.mechanism_conditioned,'ridge':self.ridge,'x_mean':list(self.x_mean),'x_scale':list(self.x_scale),'y_mean':list(self.y_mean),'coef':[list(x)for x in self.coef],'upstream_identity':self.upstream_identity}
def fit(payloads:Sequence[Mapping[str,Any]],targets:Sequence[Sequence[float]],ridge:float,state_conditioned:bool,mechanism_conditioned:bool,upstream_identity:str)->FactorizedStateTerminalOutcome:
    if not payloads or len(payloads)!=len(targets):raise ContractValidationError('terminal outcome population differs')
    x=np.asarray([feature(p,state_conditioned,mechanism_conditioned)for p in payloads]);y=np.asarray(targets,float)
    if y.shape!=(len(payloads),TARGET_DIM)or np.any(y[:,4]<0)or not np.isfinite(y).all():raise ContractValidationError('terminal outcome targets differ')
    mean=x.mean(0);scale=np.where(x.std(0)<1e-9,1.,x.std(0));z=(x-mean)/scale;ym=y.mean(0);w=np.linalg.solve(z.T@z+ridge*np.eye(z.shape[1]),z.T@(y-ym));return FactorizedStateTerminalOutcome(state_conditioned,mechanism_conditioned,float(ridge),tuple(mean),tuple(scale),tuple(ym),tuple(tuple(v)for v in w),upstream_identity)
def predict(model:FactorizedStateTerminalOutcome,payloads:Sequence[Mapping[str,Any]])->np.ndarray:
    if not payloads:raise ContractValidationError('terminal outcome inference is empty')
    x=np.asarray([feature(p,model.state_conditioned,model.mechanism_conditioned)for p in payloads]);y=np.asarray(model.y_mean)+(x-np.asarray(model.x_mean))/np.asarray(model.x_scale)@np.asarray(model.coef);y[:,4]=np.maximum(0.,y[:,4]);return y
def from_dict(v:Mapping[str,Any])->FactorizedStateTerminalOutcome:
    fields={'schema_version','state_conditioned','mechanism_conditioned','ridge','x_mean','x_scale','y_mean','coef','upstream_identity'}
    if not isinstance(v,Mapping)or set(v)!=fields or v.get('schema_version')!='worldmodel-factorized-state-terminal-outcome/1.0':raise ContractValidationError('terminal outcome schema differs')
    return FactorizedStateTerminalOutcome(bool(v['state_conditioned']),bool(v['mechanism_conditioned']),float(v['ridge']),tuple(v['x_mean']),tuple(v['x_scale']),tuple(v['y_mean']),tuple(tuple(x)for x in v['coef']),str(v['upstream_identity']))
__all__=['FactorizedStateTerminalOutcome','feature','fit','from_dict','predict']
