"""Goal-independent terminal physical-outcome correction for action programs."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any,Mapping,Sequence
import math
import numpy as np
from .contracts import ContractValidationError
LATENT_DIM=16;BASE_DIM=20;TARGET_DIM=5

def feature(payload:Mapping[str,Any],conditioned:bool)->np.ndarray:
    required={'predicted_outcome','initial_geometry','program_descriptor','episode_latent'}
    if not isinstance(payload,Mapping)or set(payload)!=required:raise ContractValidationError('program outcome input schema differs')
    pred=np.asarray(payload['predicted_outcome'],float);geo=np.asarray(payload['initial_geometry'],float);program=np.asarray(payload['program_descriptor'],float);z=np.asarray(payload['episode_latent'],float)
    if pred.shape!=(5,)or geo.shape!=(4,)or program.shape!=(11,)or z.shape!=(LATENT_DIM,)or not np.isfinite(np.r_[pred,geo,program,z]).all():raise ContractValidationError('program outcome values differ')
    base=np.r_[pred,geo,program]
    return np.r_[base,z,np.outer(z,pred).ravel()]if conditioned else base

@dataclass(frozen=True,slots=True)
class ProgramOutcomeModel:
    conditioned:bool;ridge:float;x_mean:tuple[float,...];x_scale:tuple[float,...];y_mean:tuple[float,...];coef:tuple[tuple[float,...],...];upstream_identity:str
    def __post_init__(self):
        d=BASE_DIM+(LATENT_DIM+LATENT_DIM*5 if self.conditioned else 0);xm=np.asarray(self.x_mean,float);xs=np.asarray(self.x_scale,float);ym=np.asarray(self.y_mean,float);c=np.asarray(self.coef,float)
        if not math.isfinite(self.ridge)or self.ridge<=0 or xm.shape!=(d,)or xs.shape!=(d,)or ym.shape!=(TARGET_DIM,)or c.shape!=(d,TARGET_DIM)or np.any(xs<=0)or not np.isfinite(np.r_[xm,xs,ym,c.ravel()]).all()or not isinstance(self.upstream_identity,str)or len(self.upstream_identity)!=64:raise ContractValidationError('program outcome checkpoint differs')
    def to_dict(self):return{'schema_version':'worldmodel-program-outcome/1.0','conditioned':self.conditioned,'ridge':self.ridge,'x_mean':list(self.x_mean),'x_scale':list(self.x_scale),'y_mean':list(self.y_mean),'coef':[list(x)for x in self.coef],'upstream_identity':self.upstream_identity}

def fit(payloads:Sequence[Mapping[str,Any]],targets:Sequence[Sequence[float]],ridge:float,conditioned:bool,upstream_identity:str)->ProgramOutcomeModel:
    if not payloads or len(payloads)!=len(targets):raise ContractValidationError('program outcome population differs')
    x=np.asarray([feature(p,conditioned)for p in payloads]);y=np.asarray(targets,float)
    if y.shape!=(len(payloads),TARGET_DIM)or not np.isfinite(y).all()or np.any(y[:,4]<0):raise ContractValidationError('program outcome targets differ')
    mean=x.mean(0);scale=np.where(x.std(0)<1e-9,1.,x.std(0));xn=(x-mean)/scale;ym=y.mean(0);coef=np.linalg.solve(xn.T@xn+ridge*np.eye(xn.shape[1]),xn.T@(y-ym));return ProgramOutcomeModel(conditioned,float(ridge),tuple(mean),tuple(scale),tuple(ym),tuple(tuple(v)for v in coef),upstream_identity)
def predict(model:ProgramOutcomeModel,payloads:Sequence[Mapping[str,Any]])->np.ndarray:
    if not payloads:raise ContractValidationError('program outcome inference is empty')
    x=np.asarray([feature(p,model.conditioned)for p in payloads]);y=(x-np.asarray(model.x_mean))/np.asarray(model.x_scale)@np.asarray(model.coef)+np.asarray(model.y_mean);y[:,4]=np.maximum(y[:,4],0.);return y
def from_dict(v:Mapping[str,Any])->ProgramOutcomeModel:
    if not isinstance(v,Mapping)or set(v)!={'schema_version','conditioned','ridge','x_mean','x_scale','y_mean','coef','upstream_identity'}or v.get('schema_version')!='worldmodel-program-outcome/1.0':raise ContractValidationError('program outcome schema differs')
    return ProgramOutcomeModel(bool(v['conditioned']),float(v['ridge']),tuple(v['x_mean']),tuple(v['x_scale']),tuple(v['y_mean']),tuple(tuple(x)for x in v['coef']),str(v['upstream_identity']))
__all__=['ProgramOutcomeModel','feature','fit','from_dict','predict']
