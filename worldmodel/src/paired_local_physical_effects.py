"""Integrable local physical residuals learned from matched sibling pairs."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any,Mapping,Sequence
import math
import numpy as np
from .contracts import ContractValidationError
from .factorized_state_terminal_outcome import feature
from .quantity_specific_terminal_outcome import QuantitySpecificTerminalOutcome,from_dict as base_from_dict,predict as base_predict

@dataclass(frozen=True,slots=True)
class PairedLocalPhysicalEffects:
 state_conditioned:bool;mechanism_conditioned:bool;ridge:float;absolute_weight:float
 mean:tuple[float,...];scale:tuple[float,...];coef:tuple[tuple[float,...],...]
 base_model:QuantitySpecificTerminalOutcome;upstream_identity:str
 def __post_init__(self):
  mean=np.asarray(self.mean,float);scale=np.asarray(self.scale,float);coef=np.asarray(self.coef,float)
  if not math.isfinite(self.ridge)or self.ridge<=0 or not math.isfinite(self.absolute_weight)or self.absolute_weight<=0 or mean.ndim!=1 or scale.shape!=mean.shape or coef.shape!=(len(mean)+1,5)or np.any(scale<=0)or not np.isfinite(np.r_[mean,scale,coef.ravel()]).all()or not isinstance(self.upstream_identity,str)or len(self.upstream_identity)!=64:raise ContractValidationError('paired local physical checkpoint differs')
 def to_dict(self):return {'schema_version':'worldmodel-paired-local-physical-effects/1.0','state_conditioned':self.state_conditioned,'mechanism_conditioned':self.mechanism_conditioned,'ridge':self.ridge,'absolute_weight':self.absolute_weight,'mean':list(self.mean),'scale':list(self.scale),'coef':[list(x)for x in self.coef],'base_model':self.base_model.to_dict(),'upstream_identity':self.upstream_identity}

def _matrix(payloads,state,mechanism):
 if not payloads:raise ContractValidationError('paired local physical population is empty')
 return np.stack([feature(x,state,mechanism) for x in payloads])

def fit(payloads:Sequence[Mapping[str,Any]],targets:Sequence[Sequence[float]],group_ids:Sequence[str],base_model:QuantitySpecificTerminalOutcome,*,ridge:float,absolute_weight:float,state_conditioned:bool,mechanism_conditioned:bool,upstream_identity:str)->PairedLocalPhysicalEffects:
 x=_matrix(payloads,state_conditioned,mechanism_conditioned);y=np.asarray(targets,float);groups=np.asarray(group_ids,object)
 if y.shape!=(len(x),5)or groups.shape!=(len(x),)or not np.isfinite(y).all():raise ContractValidationError('paired local physical targets differ')
 baseline=base_predict(base_model,payloads);residual=y-baseline;mean=x.mean(0);scale=x.std(0);scale[scale<1e-9]=1.;z=(x-mean)/scale;d=np.column_stack((np.ones(len(z)),z));pairs=[];pair_targets=[]
 for group in sorted(set(groups.tolist())):
  idx=np.flatnonzero(groups==group)
  if len(idx)<2:raise ContractValidationError('paired local physical group is too small')
  for a in range(len(idx)):
   for b in range(a+1,len(idx)):pairs.append(d[idx[a]]-d[idx[b]]);pair_targets.append(residual[idx[a]]-residual[idx[b]])
 pd=np.asarray(pairs);pt=np.asarray(pair_targets);aw=math.sqrt(absolute_weight);design=np.vstack((pd,aw*d));response=np.vstack((pt,aw*residual));pen=np.eye(d.shape[1])*ridge;pen[0,0]=0.;coef=np.linalg.solve(design.T@design+pen,design.T@response)
 return PairedLocalPhysicalEffects(bool(state_conditioned),bool(mechanism_conditioned),float(ridge),float(absolute_weight),tuple(mean),tuple(scale),tuple(tuple(v)for v in coef),base_model,upstream_identity)

def residual(model:PairedLocalPhysicalEffects,payloads):
 x=_matrix(payloads,model.state_conditioned,model.mechanism_conditioned);d=np.column_stack((np.ones(len(x)),(x-np.asarray(model.mean))/np.asarray(model.scale)));v=d@np.asarray(model.coef)
 if not np.isfinite(v).all():raise ContractValidationError('paired local physical residual is invalid')
 return v
def predict(model:PairedLocalPhysicalEffects,payloads):
 v=base_predict(model.base_model,payloads)+residual(model,payloads);v[:,4]=np.maximum(0.,v[:,4]);return v
def difference(model:PairedLocalPhysicalEffects,left,right):return residual(model,[left])[0]-residual(model,[right])[0]
def from_dict(v:Mapping[str,Any]):
 fields={'schema_version','state_conditioned','mechanism_conditioned','ridge','absolute_weight','mean','scale','coef','base_model','upstream_identity'}
 if not isinstance(v,Mapping)or set(v)!=fields or v.get('schema_version')!='worldmodel-paired-local-physical-effects/1.0':raise ContractValidationError('paired local physical schema differs')
 return PairedLocalPhysicalEffects(bool(v['state_conditioned']),bool(v['mechanism_conditioned']),float(v['ridge']),float(v['absolute_weight']),tuple(v['mean']),tuple(v['scale']),tuple(tuple(x)for x in v['coef']),base_from_dict(v['base_model']),str(v['upstream_identity']))
__all__=['PairedLocalPhysicalEffects','difference','fit','from_dict','predict','residual']
