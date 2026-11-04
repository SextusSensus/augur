"""Antisymmetric program scoring with causal-latent/action interactions."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any,Mapping,Sequence
import math
import numpy as np
from .contracts import ContractValidationError
OBS_DIM=98;COND_DIM=322

def _parts(payload:Mapping[str,Any]):
    if not isinstance(payload,Mapping)or set(payload)!={'ordered_actions','goal_relative_m','episode_latent'}:raise ContractValidationError('causal ranking input schema differs')
    a=np.asarray(payload['ordered_actions'],float);g=np.asarray(payload['goal_relative_m'],float);z=np.asarray(payload['episode_latent'],float)
    if a.shape!=(10,7)or g.shape!=(2,)or z.shape!=(16,)or not np.isfinite(np.r_[a.ravel(),g,z]).all()or not np.allclose(a.sum(1),1,rtol=0,atol=1e-12):raise ContractValidationError('causal ranking values differ')
    return a,g,z

def program_feature(payload:Mapping[str,Any],conditioned:bool)->np.ndarray:
    a,g,z=_parts(payload);t=np.linspace(0.1,1.,10);descriptor=np.r_[a.sum(0),(a*t[:,None]).sum(0)];base=np.r_[a.ravel(),np.outer(g,descriptor).ravel()]
    return np.r_[base,np.outer(z,descriptor).ravel()]if conditioned else base

@dataclass(frozen=True,slots=True)
class CausalInterventionRanker:
    conditioned:bool;ridge:float;scale:tuple[float,...];coef:tuple[float,...];upstream_identity:str
    def __post_init__(self):
        d=COND_DIM if self.conditioned else OBS_DIM;s=np.asarray(self.scale,float);c=np.asarray(self.coef,float)
        if not math.isfinite(self.ridge)or self.ridge<=0 or s.shape!=(d,)or c.shape!=(d,)or np.any(s<=0)or not np.isfinite(np.r_[s,c]).all()or not isinstance(self.upstream_identity,str)or len(self.upstream_identity)!=64:raise ContractValidationError('causal ranker checkpoint differs')
    def to_dict(self):return{'schema_version':'worldmodel-causal-intervention-ranker/1.0','conditioned':self.conditioned,'ridge':self.ridge,'scale':list(self.scale),'coef':list(self.coef),'upstream_identity':self.upstream_identity}

def fit(left:Sequence[Mapping[str,Any]],right:Sequence[Mapping[str,Any]],targets:Sequence[float],ridge:float,conditioned:bool,upstream_identity:str)->CausalInterventionRanker:
    if not left or len(left)!=len(right)or len(left)!=len(targets):raise ContractValidationError('causal ranking population differs')
    d=np.asarray([program_feature(a,conditioned)-program_feature(b,conditioned)for a,b in zip(left,right)]);y=np.asarray(targets,float)
    if y.shape!=(len(left),)or not np.isfinite(np.r_[d.ravel(),y]).all():raise ContractValidationError('causal ranking targets differ')
    scale=np.where(d.std(0)<1e-9,1.,d.std(0));x=d/scale;coef=np.linalg.solve(x.T@x+ridge*np.eye(x.shape[1]),x.T@y);return CausalInterventionRanker(conditioned,float(ridge),tuple(scale),tuple(coef),upstream_identity)
def score(model:CausalInterventionRanker,payloads:Sequence[Mapping[str,Any]])->np.ndarray:
    if not payloads:raise ContractValidationError('causal ranking inference is empty')
    return np.asarray([program_feature(x,model.conditioned)for x in payloads])/np.asarray(model.scale)@np.asarray(model.coef)
def difference(model:CausalInterventionRanker,left:Mapping[str,Any],right:Mapping[str,Any])->float:return float((program_feature(left,model.conditioned)-program_feature(right,model.conditioned))/np.asarray(model.scale)@np.asarray(model.coef))
def from_dict(v:Mapping[str,Any])->CausalInterventionRanker:
    if not isinstance(v,Mapping)or set(v)!={'schema_version','conditioned','ridge','scale','coef','upstream_identity'}or v.get('schema_version')!='worldmodel-causal-intervention-ranker/1.0':raise ContractValidationError('causal ranker schema differs')
    return CausalInterventionRanker(bool(v['conditioned']),float(v['ridge']),tuple(v['scale']),tuple(v['coef']),str(v['upstream_identity']))
__all__=['CausalInterventionRanker','difference','fit','from_dict','program_feature','score']
