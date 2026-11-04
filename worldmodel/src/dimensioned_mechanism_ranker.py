"""Program ranker using six named, dimensioned causal-probe coordinates."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any,Mapping,Sequence
import math
import numpy as np
from .contracts import ContractValidationError
ACTIVE=(0,2,3,4,5,6);OBS_DIM=98;MECH_DIM=182;FULL_DIM=350
def _parts(payload:Mapping[str,Any]):
    if not isinstance(payload,Mapping)or set(payload)!={'ordered_actions','goal_relative_m','episode_latent'}:raise ContractValidationError('dimensioned ranking input schema differs')
    a=np.asarray(payload['ordered_actions'],float);g=np.asarray(payload['goal_relative_m'],float);z=np.asarray(payload['episode_latent'],float)
    if a.shape!=(10,7)or g.shape!=(2,)or z.shape!=(16,)or not np.isfinite(np.r_[a.ravel(),g,z]).all()or not np.allclose(a.sum(1),1,rtol=0,atol=1e-12):raise ContractValidationError('dimensioned ranking values differ')
    return a,g,z[list(ACTIVE)]
def program_feature(payload:Mapping[str,Any],conditioned:bool,goal_interaction:bool)->np.ndarray:
    a,g,z=_parts(payload);t=np.linspace(.1,1.,10);d=np.r_[a.sum(0),(a*t[:,None]).sum(0)];base=np.r_[a.ravel(),np.outer(g,d).ravel()]
    if not conditioned:
        if goal_interaction:raise ContractValidationError('observable ranker cannot enable mechanism-goal interaction')
        return base
    mechanism=np.outer(z,d).ravel();return np.r_[base,mechanism,np.einsum('i,j,k->ijk',z,g,d).ravel()]if goal_interaction else np.r_[base,mechanism]
@dataclass(frozen=True,slots=True)
class DimensionedMechanismRanker:
    conditioned:bool;goal_interaction:bool;ridge:float;scale:tuple[float,...];coef:tuple[float,...];upstream_identity:str
    def __post_init__(self):
        d=FULL_DIM if self.conditioned and self.goal_interaction else MECH_DIM if self.conditioned else OBS_DIM;s=np.asarray(self.scale,float);c=np.asarray(self.coef,float)
        if not self.conditioned and self.goal_interaction:raise ContractValidationError('ranker flags differ')
        if not math.isfinite(self.ridge)or self.ridge<=0 or s.shape!=(d,)or c.shape!=(d,)or np.any(s<=0)or not np.isfinite(np.r_[s,c]).all()or not isinstance(self.upstream_identity,str)or len(self.upstream_identity)!=64:raise ContractValidationError('dimensioned ranker checkpoint differs')
    def to_dict(self):return{'schema_version':'worldmodel-dimensioned-mechanism-ranker/1.0','conditioned':self.conditioned,'goal_interaction':self.goal_interaction,'ridge':self.ridge,'scale':list(self.scale),'coef':list(self.coef),'upstream_identity':self.upstream_identity}
def fit(left:Sequence[Mapping[str,Any]],right:Sequence[Mapping[str,Any]],targets:Sequence[float],ridge:float,conditioned:bool,goal_interaction:bool,upstream_identity:str)->DimensionedMechanismRanker:
    if not left or len(left)!=len(right)or len(left)!=len(targets):raise ContractValidationError('dimensioned ranking population differs')
    d=np.asarray([program_feature(a,conditioned,goal_interaction)-program_feature(b,conditioned,goal_interaction)for a,b in zip(left,right)]);y=np.asarray(targets,float)
    if y.shape!=(len(left),)or not np.isfinite(np.r_[d.ravel(),y]).all():raise ContractValidationError('dimensioned ranking targets differ')
    scale=np.where(d.std(0)<1e-9,1.,d.std(0));x=d/scale;coef=np.linalg.solve(x.T@x+ridge*np.eye(x.shape[1]),x.T@y);return DimensionedMechanismRanker(conditioned,goal_interaction,float(ridge),tuple(scale),tuple(coef),upstream_identity)
def score(model:DimensionedMechanismRanker,payloads:Sequence[Mapping[str,Any]])->np.ndarray:
    if not payloads:raise ContractValidationError('dimensioned ranking inference is empty')
    return np.asarray([program_feature(x,model.conditioned,model.goal_interaction)for x in payloads])/np.asarray(model.scale)@np.asarray(model.coef)
def difference(model:DimensionedMechanismRanker,left:Mapping[str,Any],right:Mapping[str,Any])->float:return float((program_feature(left,model.conditioned,model.goal_interaction)-program_feature(right,model.conditioned,model.goal_interaction))/np.asarray(model.scale)@np.asarray(model.coef))
def from_dict(v:Mapping[str,Any])->DimensionedMechanismRanker:
    if not isinstance(v,Mapping)or set(v)!={'schema_version','conditioned','goal_interaction','ridge','scale','coef','upstream_identity'}or v.get('schema_version')!='worldmodel-dimensioned-mechanism-ranker/1.0':raise ContractValidationError('dimensioned ranker schema differs')
    return DimensionedMechanismRanker(bool(v['conditioned']),bool(v['goal_interaction']),float(v['ridge']),tuple(v['scale']),tuple(v['coef']),str(v['upstream_identity']))
__all__=['ACTIVE','DimensionedMechanismRanker','difference','fit','from_dict','program_feature','score']
