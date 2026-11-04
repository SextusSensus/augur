"""Factorized terminal outcome with separate base/state and mechanism penalties."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any,Mapping,Sequence
import math
import numpy as np
from .contracts import ContractValidationError
from .factorized_state_terminal_outcome import TARGET_DIM,feature
def dims(state:bool,mechanism:bool):return 72+(64 if state else 0)+(108 if mechanism else 0),72+(64 if state else 0)
@dataclass(frozen=True,slots=True)
class BlockRegularizedTerminalOutcome:
    state_conditioned:bool;mechanism_conditioned:bool;base_ridge:float;mechanism_ridge:float;x_mean:tuple[float,...];x_scale:tuple[float,...];y_mean:tuple[float,...];coef:tuple[tuple[float,...],...];upstream_identity:str
    def __post_init__(self):
        d,_=dims(self.state_conditioned,self.mechanism_conditioned);xm=np.asarray(self.x_mean);xs=np.asarray(self.x_scale);ym=np.asarray(self.y_mean);w=np.asarray(self.coef)
        if any(not math.isfinite(x)or x<=0 for x in(self.base_ridge,self.mechanism_ridge))or xm.shape!=(d,)or xs.shape!=(d,)or ym.shape!=(TARGET_DIM,)or w.shape!=(d,TARGET_DIM)or np.any(xs<=0)or not np.isfinite(np.r_[xm,xs,ym,w.ravel()]).all()or not isinstance(self.upstream_identity,str)or len(self.upstream_identity)!=64:raise ContractValidationError('block terminal checkpoint differs')
    def to_dict(self):return{'schema_version':'worldmodel-block-terminal-outcome/1.0','state_conditioned':self.state_conditioned,'mechanism_conditioned':self.mechanism_conditioned,'base_ridge':self.base_ridge,'mechanism_ridge':self.mechanism_ridge,'x_mean':list(self.x_mean),'x_scale':list(self.x_scale),'y_mean':list(self.y_mean),'coef':[list(x)for x in self.coef],'upstream_identity':self.upstream_identity}
def fit(payloads:Sequence[Mapping[str,Any]],targets:Sequence[Sequence[float]],base_ridge:float,mechanism_ridge:float,state_conditioned:bool,mechanism_conditioned:bool,upstream_identity:str)->BlockRegularizedTerminalOutcome:
    if not payloads or len(payloads)!=len(targets):raise ContractValidationError('block terminal population differs')
    x=np.asarray([feature(p,state_conditioned,mechanism_conditioned)for p in payloads]);y=np.asarray(targets,float)
    if y.shape!=(len(payloads),TARGET_DIM)or np.any(y[:,4]<0)or not np.isfinite(y).all():raise ContractValidationError('block terminal targets differ')
    if any(not math.isfinite(v)or v<=0 for v in(base_ridge,mechanism_ridge)):raise ContractValidationError('block penalties differ')
    mean=x.mean(0);scale=np.where(x.std(0)<1e-9,1.,x.std(0));z=(x-mean)/scale;ym=y.mean(0);d,boundary=dims(state_conditioned,mechanism_conditioned);pen=np.full(d,float(base_ridge));
    if mechanism_conditioned:pen[boundary:]=mechanism_ridge
    w=np.linalg.solve(z.T@z+np.diag(pen),z.T@(y-ym));return BlockRegularizedTerminalOutcome(state_conditioned,mechanism_conditioned,float(base_ridge),float(mechanism_ridge),tuple(mean),tuple(scale),tuple(ym),tuple(tuple(v)for v in w),upstream_identity)
def predict(model:BlockRegularizedTerminalOutcome,payloads:Sequence[Mapping[str,Any]])->np.ndarray:
    if not payloads:raise ContractValidationError('block terminal inference is empty')
    x=np.asarray([feature(p,model.state_conditioned,model.mechanism_conditioned)for p in payloads]);y=np.asarray(model.y_mean)+(x-np.asarray(model.x_mean))/np.asarray(model.x_scale)@np.asarray(model.coef);y[:,4]=np.maximum(0.,y[:,4]);return y
def from_dict(v:Mapping[str,Any])->BlockRegularizedTerminalOutcome:
    fields={'schema_version','state_conditioned','mechanism_conditioned','base_ridge','mechanism_ridge','x_mean','x_scale','y_mean','coef','upstream_identity'}
    if not isinstance(v,Mapping)or set(v)!=fields or v.get('schema_version')!='worldmodel-block-terminal-outcome/1.0':raise ContractValidationError('block terminal schema differs')
    return BlockRegularizedTerminalOutcome(bool(v['state_conditioned']),bool(v['mechanism_conditioned']),float(v['base_ridge']),float(v['mechanism_ridge']),tuple(v['x_mean']),tuple(v['x_scale']),tuple(v['y_mean']),tuple(tuple(x)for x in v['coef']),str(v['upstream_identity']))
__all__=['BlockRegularizedTerminalOutcome','fit','from_dict','predict']
