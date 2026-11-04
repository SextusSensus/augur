"""Low-dimensional, SI-grounded physical contrast residual model."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any,Mapping,Sequence
import math
import numpy as np
from .contracts import ContractValidationError
from .dimensioned_mechanism_ranker import ACTIVE
from .quantity_specific_terminal_outcome import QuantitySpecificTerminalOutcome,from_dict as base_from_dict,predict as base_predict
BASIS=('impulse','temporal','contact')

def _parts(payload,action_vectors,duration_s):
 required={'robot_object_relative_m','object_velocity_m_s','progress','ordered_actions','episode_latent'}
 if not isinstance(payload,Mapping)or set(payload)!=required:raise ContractValidationError('structured contrast input schema differs')
 rel=np.asarray(payload['robot_object_relative_m'],float);vel=np.asarray(payload['object_velocity_m_s'],float);actions=np.asarray(payload['ordered_actions'],float);latent=np.asarray(payload['episode_latent'],float);vectors=np.asarray(action_vectors,float)
 if rel.shape!=(2,)or vel.shape!=(2,)or actions.shape!=(10,7)or latent.shape!=(16,)or vectors.shape!=(7,2)or not math.isfinite(duration_s)or duration_s<=0 or not np.isfinite(np.r_[rel,vel,actions.ravel(),latent,vectors.ravel()]).all()or not np.allclose(actions.sum(1),1,rtol=0,atol=1e-12):raise ContractValidationError('structured contrast values differ')
 return rel,vel,(actions@vectors)*duration_s,latent[list(ACTIVE)]
def feature(payload,basis,state_conditioned,mechanism_conditioned,action_vectors,duration_s):
 if basis not in BASIS:raise ContractValidationError('structured contrast basis differs')
 rel,vel,step,z=_parts(payload,action_vectors,duration_s);active=step[:4];t=np.arange(1,5,dtype=float)/4;net=active.sum(0);weighted=(active*t[:,None]).sum(0);positive=float(np.maximum(active[:,0],0).sum());reverse=float(np.maximum(-active[:,0],0).sum());lateral=float(np.abs(active[:,1]).sum());effort=float(np.square(active).sum());core=np.r_[net,weighted,positive,reverse,lateral,effort];interaction=np.r_[net,positive,reverse,lateral]
 parts=[core]
 if basis in ('temporal','contact'):
  early=active[:2].sum(0);late=active[2:].sum(0);parts.append(np.r_[active.ravel(),early,late]);interaction=np.r_[interaction,early,late]
 if basis=='contact':
  distance=max(float(np.linalg.norm(rel)),1e-9);toward=-rel/distance;approach=active@toward;tangent=active@np.asarray([-toward[1],toward[0]]);contact=np.r_[np.maximum(approach,0).sum(),np.maximum(-approach,0).sum(),np.abs(tangent).sum(),distance];parts.append(contact);interaction=np.r_[interaction,contact[:3]]
 state=np.r_[rel,vel]
 if state_conditioned:parts.append(np.outer(state,interaction).ravel())
 if mechanism_conditioned:parts.append(np.outer(z,interaction).ravel())
 result=np.concatenate(parts)
 if not np.isfinite(result).all():raise ContractValidationError('structured contrast feature is invalid')
 return result

@dataclass(frozen=True,slots=True)
class StructuredPhysicalContrast:
 basis:str;state_conditioned:bool;mechanism_conditioned:bool;ridge:float;absolute_weight:float;duration_s:float;action_vectors:tuple[tuple[float,float],...];mean:tuple[float,...];scale:tuple[float,...];coef:tuple[tuple[float,...],...];base_model:QuantitySpecificTerminalOutcome;upstream_identity:str
 def __post_init__(self):
  mean=np.asarray(self.mean,float);scale=np.asarray(self.scale,float);coef=np.asarray(self.coef,float);av=np.asarray(self.action_vectors,float)
  if self.basis not in BASIS or not math.isfinite(self.ridge)or self.ridge<=0 or not math.isfinite(self.absolute_weight)or self.absolute_weight<=0 or not math.isfinite(self.duration_s)or self.duration_s<=0 or av.shape!=(7,2)or mean.ndim!=1 or scale.shape!=mean.shape or coef.shape!=(len(mean)+1,5)or np.any(scale<=0)or not np.isfinite(np.r_[av.ravel(),mean,scale,coef.ravel()]).all()or not isinstance(self.upstream_identity,str)or len(self.upstream_identity)!=64:raise ContractValidationError('structured contrast checkpoint differs')
 def to_dict(self):return{'schema_version':'worldmodel-structured-physical-contrast/1.0','basis':self.basis,'state_conditioned':self.state_conditioned,'mechanism_conditioned':self.mechanism_conditioned,'ridge':self.ridge,'absolute_weight':self.absolute_weight,'duration_s':self.duration_s,'action_vectors':[list(x)for x in self.action_vectors],'mean':list(self.mean),'scale':list(self.scale),'coef':[list(x)for x in self.coef],'base_model':self.base_model.to_dict(),'upstream_identity':self.upstream_identity}
def fit(payloads:Sequence[Mapping[str,Any]],targets,group_ids,base_model,*,basis,ridge,absolute_weight,state_conditioned,mechanism_conditioned,action_vectors,duration_s,upstream_identity):
 if not payloads:raise ContractValidationError('structured contrast population is empty')
 x=np.stack([feature(p,basis,state_conditioned,mechanism_conditioned,action_vectors,duration_s)for p in payloads]);y=np.asarray(targets,float);groups=np.asarray(group_ids,object)
 if y.shape!=(len(x),5)or groups.shape!=(len(x),)or not np.isfinite(y).all():raise ContractValidationError('structured contrast targets differ')
 residual=y-base_predict(base_model,payloads);mean=x.mean(0);scale=x.std(0);scale[scale<1e-9]=1.;d=np.column_stack((np.ones(len(x)),(x-mean)/scale));pair_gram=np.zeros((d.shape[1],d.shape[1]));pair_cross=np.zeros((d.shape[1],5))
 for group in sorted(set(groups.tolist())):
  idx=np.flatnonzero(groups==group)
  if len(idx)<2:raise ContractValidationError('structured contrast group is too small')
  gd=d[idx]-d[idx].mean(0);gr=residual[idx]-residual[idx].mean(0);pair_gram+=len(idx)*(gd.T@gd);pair_cross+=len(idx)*(gd.T@gr)
 pen=np.eye(d.shape[1])*ridge;pen[0,0]=0.;coef=np.linalg.solve(pair_gram+absolute_weight*(d.T@d)+pen,pair_cross+absolute_weight*(d.T@residual))
 return StructuredPhysicalContrast(basis,bool(state_conditioned),bool(mechanism_conditioned),float(ridge),float(absolute_weight),float(duration_s),tuple(tuple(float(v)for v in x)for x in action_vectors),tuple(mean),tuple(scale),tuple(tuple(v)for v in coef),base_model,upstream_identity)
def residual(model,payloads):
 if not payloads:raise ContractValidationError('structured contrast inference is empty')
 x=np.stack([feature(p,model.basis,model.state_conditioned,model.mechanism_conditioned,model.action_vectors,model.duration_s)for p in payloads]);d=np.column_stack((np.ones(len(x)),(x-np.asarray(model.mean))/np.asarray(model.scale)));return d@np.asarray(model.coef)
def predict(model,payloads):v=base_predict(model.base_model,payloads)+residual(model,payloads);v[:,4]=np.maximum(0.,v[:,4]);return v
def difference(model,left,right):return residual(model,[left])[0]-residual(model,[right])[0]
def from_dict(v):
 fields={'schema_version','basis','state_conditioned','mechanism_conditioned','ridge','absolute_weight','duration_s','action_vectors','mean','scale','coef','base_model','upstream_identity'}
 if not isinstance(v,Mapping)or set(v)!=fields or v.get('schema_version')!='worldmodel-structured-physical-contrast/1.0':raise ContractValidationError('structured contrast schema differs')
 return StructuredPhysicalContrast(str(v['basis']),bool(v['state_conditioned']),bool(v['mechanism_conditioned']),float(v['ridge']),float(v['absolute_weight']),float(v['duration_s']),tuple(tuple(x)for x in v['action_vectors']),tuple(v['mean']),tuple(v['scale']),tuple(tuple(x)for x in v['coef']),base_from_dict(v['base_model']),str(v['upstream_identity']))
__all__=['BASIS','StructuredPhysicalContrast','difference','feature','fit','from_dict','predict','residual']
