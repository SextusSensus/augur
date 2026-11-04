"""Ordered, interaction-aware, factorized terminal program outcome model."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any,Mapping,Sequence
import math
import numpy as np
from .contracts import ContractValidationError
BASE_DIM=99;LATENT_DIM=16;CONDITIONED_DIM=227

def feature(payload:Mapping[str,Any],conditioned:bool)->np.ndarray:
    required={'predicted_outcome','initial_geometry','ordered_actions','interaction_trace','episode_latent'}
    if not isinstance(payload,Mapping)or set(payload)!=required:raise ContractValidationError('ordered outcome input schema differs')
    pred=np.asarray(payload['predicted_outcome'],float);geo=np.asarray(payload['initial_geometry'],float);actions=np.asarray(payload['ordered_actions'],float);trace=np.asarray(payload['interaction_trace'],float);z=np.asarray(payload['episode_latent'],float)
    if pred.shape!=(5,)or geo.shape!=(4,)or actions.shape!=(10,7)or trace.shape!=(10,2)or z.shape!=(16,)or not np.isfinite(np.r_[pred,geo,actions.ravel(),trace.ravel(),z]).all()or not np.allclose(actions.sum(1),1,rtol=0,atol=1e-12)or np.any((actions<0)|(actions>1))or np.any(trace<0):raise ContractValidationError('ordered outcome values differ')
    base=np.r_[pred,geo,actions.ravel(),trace.ravel()]
    interaction=np.r_[pred,trace[:,0].sum(),trace[:,1].sum()/10]
    return np.r_[base,z,np.outer(z,interaction).ravel()]if conditioned else base

@dataclass(frozen=True,slots=True)
class OrderedProgramOutcome:
    conditioned:bool;state_ridge:float;impulse_ridge:float;x_mean:tuple[float,...];x_scale:tuple[float,...];state_mean:tuple[float,...];impulse_mean:float;state_coef:tuple[tuple[float,...],...];impulse_coef:tuple[float,...];upstream_identity:str
    def __post_init__(self):
        d=CONDITIONED_DIM if self.conditioned else BASE_DIM;xm=np.asarray(self.x_mean,float);xs=np.asarray(self.x_scale,float);sm=np.asarray(self.state_mean,float);sc=np.asarray(self.state_coef,float);ic=np.asarray(self.impulse_coef,float)
        if any(not math.isfinite(x)or x<=0 for x in(self.state_ridge,self.impulse_ridge))or xm.shape!=(d,)or xs.shape!=(d,)or sm.shape!=(4,)or sc.shape!=(d,4)or ic.shape!=(d,)or not math.isfinite(self.impulse_mean)or not np.isfinite(np.r_[xm,xs,sm,sc.ravel(),ic]).all()or np.any(xs<=0)or not isinstance(self.upstream_identity,str)or len(self.upstream_identity)!=64:raise ContractValidationError('ordered outcome checkpoint differs')
    def to_dict(self):return{'schema_version':'worldmodel-ordered-program-outcome/1.0','conditioned':self.conditioned,'state_ridge':self.state_ridge,'impulse_ridge':self.impulse_ridge,'x_mean':list(self.x_mean),'x_scale':list(self.x_scale),'state_mean':list(self.state_mean),'impulse_mean':self.impulse_mean,'state_coef':[list(x)for x in self.state_coef],'impulse_coef':list(self.impulse_coef),'upstream_identity':self.upstream_identity}

def fit(payloads:Sequence[Mapping[str,Any]],targets:Sequence[Sequence[float]],state_ridge:float,impulse_ridge:float,conditioned:bool,upstream_identity:str)->OrderedProgramOutcome:
    if not payloads or len(payloads)!=len(targets):raise ContractValidationError('ordered outcome population differs')
    x=np.asarray([feature(p,conditioned)for p in payloads]);y=np.asarray(targets,float)
    if y.shape!=(len(payloads),5)or not np.isfinite(y).all()or np.any(y[:,4]<0):raise ContractValidationError('ordered outcome targets differ')
    mean=x.mean(0);scale=np.where(x.std(0)<1e-9,1.,x.std(0));xn=(x-mean)/scale;sm=y[:,:4].mean(0);im=float(y[:,4].mean());eye=np.eye(xn.shape[1]);sc=np.linalg.solve(xn.T@xn+state_ridge*eye,xn.T@(y[:,:4]-sm));ic=np.linalg.solve(xn.T@xn+impulse_ridge*eye,xn.T@(y[:,4]-im));return OrderedProgramOutcome(conditioned,float(state_ridge),float(impulse_ridge),tuple(mean),tuple(scale),tuple(sm),im,tuple(tuple(v)for v in sc),tuple(ic),upstream_identity)
def predict(model:OrderedProgramOutcome,payloads:Sequence[Mapping[str,Any]])->np.ndarray:
    if not payloads:raise ContractValidationError('ordered outcome inference is empty')
    x=np.asarray([feature(p,model.conditioned)for p in payloads]);xn=(x-np.asarray(model.x_mean))/np.asarray(model.x_scale);state=xn@np.asarray(model.state_coef)+np.asarray(model.state_mean);impulse=np.maximum(xn@np.asarray(model.impulse_coef)+model.impulse_mean,0.);return np.c_[state,impulse]
def from_dict(v:Mapping[str,Any])->OrderedProgramOutcome:
    required={'schema_version','conditioned','state_ridge','impulse_ridge','x_mean','x_scale','state_mean','impulse_mean','state_coef','impulse_coef','upstream_identity'}
    if not isinstance(v,Mapping)or set(v)!=required or v.get('schema_version')!='worldmodel-ordered-program-outcome/1.0':raise ContractValidationError('ordered outcome schema differs')
    return OrderedProgramOutcome(bool(v['conditioned']),float(v['state_ridge']),float(v['impulse_ridge']),tuple(v['x_mean']),tuple(v['x_scale']),tuple(v['state_mean']),float(v['impulse_mean']),tuple(tuple(x)for x in v['state_coef']),tuple(v['impulse_coef']),str(v['upstream_identity']))
__all__=['OrderedProgramOutcome','feature','fit','from_dict','predict']
