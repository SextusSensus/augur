"""Sparse mechanism-state-action contact residuals with block penalties."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any,Mapping,Sequence
import math
import numpy as np
from .contracts import ContractValidationError
from .dimensioned_mechanism_ranker import ACTIVE
from .nonlinear_contact_geometry import feature as contact_feature
from .quantity_specific_terminal_outcome import QuantitySpecificTerminalOutcome,from_dict as base_from_dict,predict as base_predict
SETS=('closure','contact','contact_time')
def three_way(payload,interaction_set,action_vectors,duration_s,contact_radius_m,maximum_ttc_s):
 if interaction_set not in SETS:raise ContractValidationError('sparse interaction set differs')
 rel=np.asarray(payload['robot_object_relative_m'],float);vel=np.asarray(payload['object_velocity_m_s'],float);a=np.asarray(payload['ordered_actions'],float);z=np.asarray(payload['episode_latent'],float);vectors=np.asarray(action_vectors,float)
 if rel.shape!=(2,)or vel.shape!=(2,)or a.shape!=(10,7)or z.shape!=(16,)or vectors.shape!=(7,2)or not np.isfinite(np.r_[rel,vel,a.ravel(),z,vectors.ravel()]).all():raise ContractValidationError('sparse interaction values differ')
 distance=max(float(np.linalg.norm(rel)),1e-9);n=-rel/distance;t=np.asarray([-n[1],n[0]]);gap=distance-contact_radius_m;vr=float(vel@n);vt=float(vel@t);step=(a@vectors)[:4]*duration_s;radial=step@n;tangential=step@t;positive=np.maximum(radial,0);cumulative=np.cumsum(radial);hinge=np.maximum(cumulative-gap,0);remaining=np.maximum(gap-cumulative,0);closing=np.maximum(radial/duration_s-vr,1e-6);ttc=np.clip(np.maximum(gap,0)/closing,0,maximum_ttc_s);closure=float(positive.sum());values=[gap*closure,vr*closure]
 if interaction_set in ('contact','contact_time'):values.extend([vt*float(np.abs(tangential).sum()),float(hinge.sum()),float(remaining[-1])])
 if interaction_set=='contact_time':values.extend([float(hinge[:2].sum()),float(hinge[2:].sum()),float(ttc.min())])
 return np.outer(z[list(ACTIVE)],np.asarray(values,float)).ravel()
def feature(payload,interaction_set,state_conditioned,mechanism_conditioned,action_vectors,duration_s,contact_radius_m,maximum_ttc_s):
 base=contact_feature(payload,'contact_time',state_conditioned,mechanism_conditioned,action_vectors,duration_s,contact_radius_m,maximum_ttc_s)
 return np.r_[base,three_way(payload,interaction_set,action_vectors,duration_s,contact_radius_m,maximum_ttc_s)]if state_conditioned and mechanism_conditioned else base
@dataclass(frozen=True,slots=True)
class SparseMechanismStateAction:
 interaction_set:str;state_conditioned:bool;mechanism_conditioned:bool;base_ridge:float;three_way_ridge:float;absolute_weight:float;duration_s:float;contact_radius_m:float;maximum_ttc_s:float;action_vectors:tuple[tuple[float,float],...];base_dimension:int;mean:tuple[float,...];scale:tuple[float,...];coef:tuple[tuple[float,...],...];base_model:QuantitySpecificTerminalOutcome;upstream_identity:str
 def __post_init__(self):
  av=np.asarray(self.action_vectors,float);mean=np.asarray(self.mean,float);scale=np.asarray(self.scale,float);coef=np.asarray(self.coef,float)
  if self.interaction_set not in SETS or not all(math.isfinite(x)and x>0 for x in (self.base_ridge,self.three_way_ridge,self.absolute_weight,self.duration_s,self.contact_radius_m,self.maximum_ttc_s))or av.shape!=(7,2)or not 0<self.base_dimension<=len(mean)or scale.shape!=mean.shape or coef.shape!=(len(mean)+1,5)or np.any(scale<=0)or not np.isfinite(np.r_[av.ravel(),mean,scale,coef.ravel()]).all()or not isinstance(self.upstream_identity,str)or len(self.upstream_identity)!=64:raise ContractValidationError('sparse mechanism-state-action checkpoint differs')
  if (not self.state_conditioned or not self.mechanism_conditioned)and self.base_dimension!=len(mean):raise ContractValidationError('ablated sparse checkpoint has three-way block')
 def to_dict(self):return{'schema_version':'worldmodel-sparse-mechanism-state-action/1.0','interaction_set':self.interaction_set,'state_conditioned':self.state_conditioned,'mechanism_conditioned':self.mechanism_conditioned,'base_ridge':self.base_ridge,'three_way_ridge':self.three_way_ridge,'absolute_weight':self.absolute_weight,'duration_s':self.duration_s,'contact_radius_m':self.contact_radius_m,'maximum_ttc_s':self.maximum_ttc_s,'action_vectors':[list(x)for x in self.action_vectors],'base_dimension':self.base_dimension,'mean':list(self.mean),'scale':list(self.scale),'coef':[list(x)for x in self.coef],'base_model':self.base_model.to_dict(),'upstream_identity':self.upstream_identity}
def fit(payloads:Sequence[Mapping[str,Any]],targets,group_ids,base_model,*,interaction_set,base_ridge,three_way_ridge,absolute_weight,state_conditioned,mechanism_conditioned,action_vectors,duration_s,contact_radius_m,maximum_ttc_s,upstream_identity):
 if not payloads:raise ContractValidationError('sparse mechanism-state-action population is empty')
 base_dim=len(contact_feature(payloads[0],'contact_time',state_conditioned,mechanism_conditioned,action_vectors,duration_s,contact_radius_m,maximum_ttc_s));x=np.stack([feature(p,interaction_set,state_conditioned,mechanism_conditioned,action_vectors,duration_s,contact_radius_m,maximum_ttc_s)for p in payloads]);y=np.asarray(targets,float);groups=np.asarray(group_ids,object)
 if y.shape!=(len(x),5)or groups.shape!=(len(x),)or not np.isfinite(y).all():raise ContractValidationError('sparse mechanism-state-action targets differ')
 target=y-base_predict(base_model,payloads);mean=x.mean(0);scale=x.std(0);scale[scale<1e-9]=1.;d=np.column_stack((np.ones(len(x)),(x-mean)/scale));gram=np.zeros((d.shape[1],d.shape[1]));cross=np.zeros((d.shape[1],5))
 for group in sorted(set(groups.tolist())):
  idx=np.flatnonzero(groups==group)
  if len(idx)<2:raise ContractValidationError('sparse mechanism-state-action group is too small')
  gd=d[idx]-d[idx].mean(0);gt=target[idx]-target[idx].mean(0);gram+=len(idx)*(gd.T@gd);cross+=len(idx)*(gd.T@gt)
 penalty=np.r_[0.,np.full(base_dim,base_ridge),np.full(len(x[0])-base_dim,three_way_ridge)];coef=np.linalg.solve(gram+absolute_weight*(d.T@d)+np.diag(penalty),cross+absolute_weight*(d.T@target));return SparseMechanismStateAction(interaction_set,bool(state_conditioned),bool(mechanism_conditioned),float(base_ridge),float(three_way_ridge),float(absolute_weight),float(duration_s),float(contact_radius_m),float(maximum_ttc_s),tuple(tuple(float(v)for v in x)for x in action_vectors),base_dim,tuple(mean),tuple(scale),tuple(tuple(v)for v in coef),base_model,upstream_identity)
def residual(model,payloads):
 if not payloads:raise ContractValidationError('sparse mechanism-state-action inference is empty')
 x=np.stack([feature(p,model.interaction_set,model.state_conditioned,model.mechanism_conditioned,model.action_vectors,model.duration_s,model.contact_radius_m,model.maximum_ttc_s)for p in payloads]);d=np.column_stack((np.ones(len(x)),(x-np.asarray(model.mean))/np.asarray(model.scale)));return d@np.asarray(model.coef)
def predict(model,payloads):v=base_predict(model.base_model,payloads)+residual(model,payloads);v[:,4]=np.maximum(0.,v[:,4]);return v
def difference(model,left,right):return residual(model,[left])[0]-residual(model,[right])[0]
def from_dict(v):
 fields={'schema_version','interaction_set','state_conditioned','mechanism_conditioned','base_ridge','three_way_ridge','absolute_weight','duration_s','contact_radius_m','maximum_ttc_s','action_vectors','base_dimension','mean','scale','coef','base_model','upstream_identity'}
 if not isinstance(v,Mapping)or set(v)!=fields or v.get('schema_version')!='worldmodel-sparse-mechanism-state-action/1.0':raise ContractValidationError('sparse mechanism-state-action schema differs')
 return SparseMechanismStateAction(str(v['interaction_set']),bool(v['state_conditioned']),bool(v['mechanism_conditioned']),float(v['base_ridge']),float(v['three_way_ridge']),float(v['absolute_weight']),float(v['duration_s']),float(v['contact_radius_m']),float(v['maximum_ttc_s']),tuple(tuple(x)for x in v['action_vectors']),int(v['base_dimension']),tuple(v['mean']),tuple(v['scale']),tuple(tuple(x)for x in v['coef']),base_from_dict(v['base_model']),str(v['upstream_identity']))
__all__=['SETS','SparseMechanismStateAction','difference','feature','fit','from_dict','predict','residual','three_way']
