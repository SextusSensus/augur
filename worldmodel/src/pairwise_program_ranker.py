"""Antisymmetric goal-conditioned program scoring and pair differences."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any,Mapping,Sequence
import math
import numpy as np
from .contracts import ContractValidationError
OBS_DIM=122;COND_DIM=138

def program_feature(payload:Mapping[str,Any],conditioned:bool)->np.ndarray:
    required={'corrected_outcome','raw_outcome','corrected_cost','raw_cost','episode_latent','ordered_actions','interaction_trace','goal_relative_m'}
    if not isinstance(payload,Mapping)or set(payload)!=required:raise ContractValidationError('pairwise program input schema differs')
    corrected=np.asarray(payload['corrected_outcome'],float);raw=np.asarray(payload['raw_outcome'],float);costs=np.asarray([payload['corrected_cost'],payload['raw_cost']],float);z=np.asarray(payload['episode_latent'],float);actions=np.asarray(payload['ordered_actions'],float);trace=np.asarray(payload['interaction_trace'],float);goal=np.asarray(payload['goal_relative_m'],float)
    if corrected.shape!=(5,)or raw.shape!=(5,)or z.shape!=(16,)or actions.shape!=(10,7)or trace.shape!=(10,2)or goal.shape!=(2,)or not np.isfinite(np.r_[corrected,raw,costs,z,actions.ravel(),trace.ravel(),goal]).all()or np.any(costs<0)or np.any(trace<0)or not np.allclose(actions.sum(1),1,rtol=0,atol=1e-12):raise ContractValidationError('pairwise program values differ')
    outcomes=np.r_[corrected,raw];base=np.r_[outcomes,costs,actions.ravel(),trace.ravel(),np.outer(goal,outcomes).ravel()]
    return np.r_[base,z]if conditioned else base

@dataclass(frozen=True,slots=True)
class PairwiseProgramRanker:
    conditioned:bool;ridge:float;scale:tuple[float,...];coef:tuple[float,...];upstream_identity:str
    def __post_init__(self):
        d=COND_DIM if self.conditioned else OBS_DIM;s=np.asarray(self.scale,float);c=np.asarray(self.coef,float)
        if not math.isfinite(self.ridge)or self.ridge<=0 or s.shape!=(d,)or c.shape!=(d,)or np.any(s<=0)or not np.isfinite(np.r_[s,c]).all()or not isinstance(self.upstream_identity,str)or len(self.upstream_identity)!=64:raise ContractValidationError('pairwise ranker checkpoint differs')
    def to_dict(self):return{'schema_version':'worldmodel-pairwise-program-ranker/1.0','conditioned':self.conditioned,'ridge':self.ridge,'scale':list(self.scale),'coef':list(self.coef),'upstream_identity':self.upstream_identity}

def fit(left:Sequence[Mapping[str,Any]],right:Sequence[Mapping[str,Any]],targets:Sequence[float],ridge:float,conditioned:bool,upstream_identity:str)->PairwiseProgramRanker:
    if not left or len(left)!=len(right)or len(left)!=len(targets):raise ContractValidationError('pairwise population differs')
    d=np.asarray([program_feature(a,conditioned)-program_feature(b,conditioned)for a,b in zip(left,right)]);y=np.asarray(targets,float)
    if y.shape!=(len(left),)or not np.isfinite(np.r_[d.ravel(),y]).all():raise ContractValidationError('pairwise targets differ')
    scale=np.where(d.std(0)<1e-9,1.,d.std(0));x=d/scale;coef=np.linalg.solve(x.T@x+ridge*np.eye(x.shape[1]),x.T@y);return PairwiseProgramRanker(conditioned,float(ridge),tuple(scale),tuple(coef),upstream_identity)
def score(model:PairwiseProgramRanker,payloads:Sequence[Mapping[str,Any]])->np.ndarray:
    if not payloads:raise ContractValidationError('pairwise inference is empty')
    return np.asarray([program_feature(x,model.conditioned)for x in payloads])/np.asarray(model.scale)@np.asarray(model.coef)
def difference(model:PairwiseProgramRanker,left:Mapping[str,Any],right:Mapping[str,Any])->float:return float((program_feature(left,model.conditioned)-program_feature(right,model.conditioned))/np.asarray(model.scale)@np.asarray(model.coef))
def from_dict(v:Mapping[str,Any])->PairwiseProgramRanker:
    if not isinstance(v,Mapping)or set(v)!={'schema_version','conditioned','ridge','scale','coef','upstream_identity'}or v.get('schema_version')!='worldmodel-pairwise-program-ranker/1.0':raise ContractValidationError('pairwise ranker schema differs')
    return PairwiseProgramRanker(bool(v['conditioned']),float(v['ridge']),tuple(v['scale']),tuple(v['coef']),str(v['upstream_identity']))
__all__=['PairwiseProgramRanker','difference','fit','from_dict','program_feature','score']
