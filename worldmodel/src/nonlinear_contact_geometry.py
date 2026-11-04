"""Geometry-aware nonlinear contact residuals for matched physical effects."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any,Mapping,Sequence
import math
import numpy as np
from .contracts import ContractValidationError
from .dimensioned_mechanism_ranker import ACTIVE
from .quantity_specific_terminal_outcome import QuantitySpecificTerminalOutcome,from_dict as base_from_dict,predict as base_predict
BASIS=('radial','contact_hinge','contact_time')
def feature(payload,basis,state_conditioned,mechanism_conditioned,action_vectors,duration_s,contact_radius_m,maximum_ttc_s):
 if basis not in BASIS:raise ContractValidationError('nonlinear contact basis differs')
 required={'robot_object_relative_m','object_velocity_m_s','progress','ordered_actions','episode_latent'}
 if not isinstance(payload,Mapping)or set(payload)!=required:raise ContractValidationError('nonlinear contact input schema differs')
 rel=np.asarray(payload['robot_object_relative_m'],float);vel=np.asarray(payload['object_velocity_m_s'],float);a=np.asarray(payload['ordered_actions'],float);z=np.asarray(payload['episode_latent'],float);vectors=np.asarray(action_vectors,float)
 if rel.shape!=(2,)or vel.shape!=(2,)or a.shape!=(10,7)or z.shape!=(16,)or vectors.shape!=(7,2)or not math.isfinite(duration_s)or duration_s<=0 or not math.isfinite(contact_radius_m)or contact_radius_m<=0 or not math.isfinite(maximum_ttc_s)or maximum_ttc_s<=0 or not np.isfinite(np.r_[rel,vel,a.ravel(),z,vectors.ravel()]).all()or not np.allclose(a.sum(1),1,rtol=0,atol=1e-12):raise ContractValidationError('nonlinear contact values differ')
 active=(a@vectors)[:4]*duration_s;t=np.arange(1,5,dtype=float)/4;net=active.sum(0);weighted=(active*t[:,None]).sum(0);cart=np.r_[net,weighted,np.maximum(active[:,0],0).sum(),np.maximum(-active[:,0],0).sum(),np.abs(active[:,1]).sum(),np.square(active).sum()];parts=[cart];mechanism_summary=cart
 if state_conditioned:
  distance=max(float(np.linalg.norm(rel)),1e-9);n=-rel/distance;tangent=np.asarray([-n[1],n[0]]);gap=distance-contact_radius_m;vr=float(vel@n);vt=float(vel@tangent);radial=active@n;tangential=active@tangent;cumulative=np.cumsum(radial);positive=np.maximum(radial,0);separation=np.maximum(-radial,0);state=[gap,vr,vt,*radial,*tangential,positive.sum(),separation.sum(),np.abs(tangential).sum()];mechanism_summary=np.r_[positive.sum(),separation.sum(),np.abs(tangential).sum(),np.square(radial).sum()]
  if basis in ('contact_hinge','contact_time'):
   contact_hinge=np.maximum(cumulative-gap,0);remaining=np.maximum(gap-cumulative,0);state.extend([*contact_hinge,*remaining]);mechanism_summary=np.r_[mechanism_summary,contact_hinge.sum(),remaining[-1]]
  if basis=='contact_time':
   closing_speed=np.maximum(radial/duration_s-vr,1e-6);ttc=np.clip(np.maximum(gap,0)/closing_speed,0,maximum_ttc_s);early=float(contact_hinge[:2].sum());late=float(contact_hinge[2:].sum());state.extend([*ttc,early,late]);mechanism_summary=np.r_[mechanism_summary,ttc.min(),early,late]
  parts.append(np.asarray(state,float))
 if mechanism_conditioned:
  q=z[list(ACTIVE)];parts.append(np.outer(q,mechanism_summary).ravel())
 result=np.concatenate(parts)
 if not np.isfinite(result).all():raise ContractValidationError('nonlinear contact feature is invalid')
 return result
@dataclass(frozen=True,slots=True)
class NonlinearContactGeometry:
 basis:str;state_conditioned:bool;mechanism_conditioned:bool;ridge:float;absolute_weight:float;duration_s:float;contact_radius_m:float;maximum_ttc_s:float;action_vectors:tuple[tuple[float,float],...];mean:tuple[float,...];scale:tuple[float,...];coef:tuple[tuple[float,...],...];base_model:QuantitySpecificTerminalOutcome;upstream_identity:str
 def __post_init__(self):
  av=np.asarray(self.action_vectors,float);mean=np.asarray(self.mean,float);scale=np.asarray(self.scale,float);coef=np.asarray(self.coef,float)
  if self.basis not in BASIS or not math.isfinite(self.ridge)or self.ridge<=0 or not math.isfinite(self.absolute_weight)or self.absolute_weight<=0 or not math.isfinite(self.duration_s)or self.duration_s<=0 or not math.isfinite(self.contact_radius_m)or self.contact_radius_m<=0 or not math.isfinite(self.maximum_ttc_s)or self.maximum_ttc_s<=0 or av.shape!=(7,2)or mean.ndim!=1 or scale.shape!=mean.shape or coef.shape!=(len(mean)+1,5)or np.any(scale<=0)or not np.isfinite(np.r_[av.ravel(),mean,scale,coef.ravel()]).all()or not isinstance(self.upstream_identity,str)or len(self.upstream_identity)!=64:raise ContractValidationError('nonlinear contact checkpoint differs')
 def to_dict(self):return{'schema_version':'worldmodel-nonlinear-contact-geometry/1.0','basis':self.basis,'state_conditioned':self.state_conditioned,'mechanism_conditioned':self.mechanism_conditioned,'ridge':self.ridge,'absolute_weight':self.absolute_weight,'duration_s':self.duration_s,'contact_radius_m':self.contact_radius_m,'maximum_ttc_s':self.maximum_ttc_s,'action_vectors':[list(x)for x in self.action_vectors],'mean':list(self.mean),'scale':list(self.scale),'coef':[list(x)for x in self.coef],'base_model':self.base_model.to_dict(),'upstream_identity':self.upstream_identity}
def fit(payloads:Sequence[Mapping[str,Any]],targets,group_ids,base_model,*,basis,ridge,absolute_weight,state_conditioned,mechanism_conditioned,action_vectors,duration_s,contact_radius_m,maximum_ttc_s,upstream_identity):
 if not payloads:raise ContractValidationError('nonlinear contact population is empty')
 x=np.stack([feature(p,basis,state_conditioned,mechanism_conditioned,action_vectors,duration_s,contact_radius_m,maximum_ttc_s)for p in payloads]);y=np.asarray(targets,float);groups=np.asarray(group_ids,object)
 if y.shape!=(len(x),5)or groups.shape!=(len(x),)or not np.isfinite(y).all():raise ContractValidationError('nonlinear contact targets differ')
 target=y-base_predict(base_model,payloads);mean=x.mean(0);scale=x.std(0);scale[scale<1e-9]=1.;d=np.column_stack((np.ones(len(x)),(x-mean)/scale));gram=np.zeros((d.shape[1],d.shape[1]));cross=np.zeros((d.shape[1],5))
 for group in sorted(set(groups.tolist())):
  idx=np.flatnonzero(groups==group)
  if len(idx)<2:raise ContractValidationError('nonlinear contact group is too small')
  gd=d[idx]-d[idx].mean(0);gt=target[idx]-target[idx].mean(0);gram+=len(idx)*(gd.T@gd);cross+=len(idx)*(gd.T@gt)
 pen=np.eye(d.shape[1])*ridge;pen[0,0]=0.;coef=np.linalg.solve(gram+absolute_weight*(d.T@d)+pen,cross+absolute_weight*(d.T@target));return NonlinearContactGeometry(basis,bool(state_conditioned),bool(mechanism_conditioned),float(ridge),float(absolute_weight),float(duration_s),float(contact_radius_m),float(maximum_ttc_s),tuple(tuple(float(v)for v in x)for x in action_vectors),tuple(mean),tuple(scale),tuple(tuple(v)for v in coef),base_model,upstream_identity)
def residual(model,payloads):
 if not payloads:raise ContractValidationError('nonlinear contact inference is empty')
 x=np.stack([feature(p,model.basis,model.state_conditioned,model.mechanism_conditioned,model.action_vectors,model.duration_s,model.contact_radius_m,model.maximum_ttc_s)for p in payloads]);d=np.column_stack((np.ones(len(x)),(x-np.asarray(model.mean))/np.asarray(model.scale)));v=d@np.asarray(model.coef)
 if not np.isfinite(v).all():raise ContractValidationError('nonlinear contact residual is invalid')
 return v
def predict(model,payloads):v=base_predict(model.base_model,payloads)+residual(model,payloads);v[:,4]=np.maximum(0.,v[:,4]);return v
def difference(model,left,right):return residual(model,[left])[0]-residual(model,[right])[0]
def from_dict(v):
 fields={'schema_version','basis','state_conditioned','mechanism_conditioned','ridge','absolute_weight','duration_s','contact_radius_m','maximum_ttc_s','action_vectors','mean','scale','coef','base_model','upstream_identity'}
 if not isinstance(v,Mapping)or set(v)!=fields or v.get('schema_version')!='worldmodel-nonlinear-contact-geometry/1.0':raise ContractValidationError('nonlinear contact schema differs')
 return NonlinearContactGeometry(str(v['basis']),bool(v['state_conditioned']),bool(v['mechanism_conditioned']),float(v['ridge']),float(v['absolute_weight']),float(v['duration_s']),float(v['contact_radius_m']),float(v['maximum_ttc_s']),tuple(tuple(x)for x in v['action_vectors']),tuple(v['mean']),tuple(v['scale']),tuple(tuple(x)for x in v['coef']),base_from_dict(v['base_model']),str(v['upstream_identity']))
__all__=['BASIS','NonlinearContactGeometry','difference','feature','fit','from_dict','predict','residual']
