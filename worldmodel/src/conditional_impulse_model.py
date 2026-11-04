"""Conditional nonnegative normal-impulse regression over temporal state."""
from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Any,Mapping,Sequence
import numpy as np
from .contracts import ContractValidationError
from .temporal_transition_model import expand,expanded_size
from .temporal_transition_substrate import FEATURE_NAMES,validate_vector

@dataclass(frozen=True,slots=True)
class ConditionalImpulseModel:
 degree:int;target_transform:str;ridge:float;mean:np.ndarray;scale:np.ndarray;weights:np.ndarray;residual_sigma_n_s:float;interval_radius_n_s:float
 def __post_init__(self):
  n=expanded_size(self.degree)
  if self.target_transform not in {'raw','log1p'} or not math.isfinite(self.ridge) or self.ridge<=0 or self.mean.shape!=(n,) or self.scale.shape!=(n,) or self.weights.shape!=(n+1,) or not all(np.isfinite(x).all() for x in (self.mean,self.scale,self.weights)) or np.any(self.scale<=0) or not math.isfinite(self.residual_sigma_n_s) or self.residual_sigma_n_s<=0 or not math.isfinite(self.interval_radius_n_s) or self.interval_radius_n_s<0:raise ContractValidationError('conditional impulse checkpoint is invalid')
 def to_dict(self):return {'schema_version':'worldmodel-conditional-impulse/1.0','feature_names':list(FEATURE_NAMES),'output_name':'normal_impulse','output_unit':'N*s','degree':self.degree,'target_transform':self.target_transform,'ridge':self.ridge,'mean':self.mean.tolist(),'scale':self.scale.tolist(),'weights':self.weights.tolist(),'residual_sigma_n_s':self.residual_sigma_n_s,'interval_radius_n_s':self.interval_radius_n_s}

def _positive(rows):
 if not rows or any(not bool(r['target']['force_contact']) or not float(r['target']['normal_impulse_n_s'])>0 for r in rows):raise ContractValidationError('conditional impulse requires positive-contact rows only')
def fit(rows,*,degree,target_transform,ridge):
 _positive(rows);raw=np.stack([validate_vector(r['state']) for r in rows]);x=expand(raw,degree);mean=x.mean(0);scale=x.std(0);scale[scale<1e-12]=1;d=np.column_stack((np.ones(len(x)),(x-mean)/scale));y=np.asarray([r['target']['normal_impulse_n_s'] for r in rows],float);yt=np.log1p(y) if target_transform=='log1p' else y;pen=np.eye(d.shape[1])*ridge;pen[0,0]=0;w=np.linalg.solve(d.T@d+pen,d.T@yt);return ConditionalImpulseModel(int(degree),target_transform,float(ridge),mean,scale,w,1.,0.)
def predict(model,states:Sequence[Mapping[str,Any]]):
 raw=np.stack([validate_vector(s) for s in states]);x=expand(raw,model.degree);d=np.column_stack((np.ones(len(x)),(x-model.mean)/model.scale));v=d@model.weights
 if model.target_transform=='log1p':v=np.expm1(np.clip(v,-50,50))
 out=np.maximum(v,0.)
 if not np.isfinite(out).all():raise ContractValidationError('conditional impulse prediction is invalid')
 return out
def with_uncertainty(model,*,sigma,radius):return ConditionalImpulseModel(model.degree,model.target_transform,model.ridge,model.mean,model.scale,model.weights,float(sigma),float(radius))
def interval(model,states):
 p=predict(model,states);lo=np.maximum(0,p-model.interval_radius_n_s);hi=p+model.interval_radius_n_s
 if not np.isfinite(lo).all() or not np.isfinite(hi).all() or np.any(lo<0) or np.any(hi<lo):raise ContractValidationError('conditional impulse interval is invalid')
 return np.column_stack((lo,hi))
def materialize(model,*,checkpoint_identity,expected_identity,contact,states):
 if checkpoint_identity!=expected_identity:raise ContractValidationError('conditional impulse integration identity differs')
 if not isinstance(contact,(bool,np.bool_)):raise ContractValidationError('conditional impulse contact gate is invalid')
 return predict(model,states) if contact else np.zeros(len(states),float)
def from_dict(p:Mapping[str,Any]):
 fields={'schema_version','feature_names','output_name','output_unit','degree','target_transform','ridge','mean','scale','weights','residual_sigma_n_s','interval_radius_n_s'}
 if not isinstance(p,Mapping) or set(p)!=fields or p.get('schema_version')!='worldmodel-conditional-impulse/1.0' or tuple(p.get('feature_names',()))!=FEATURE_NAMES or p.get('output_name')!='normal_impulse' or p.get('output_unit')!='N*s':raise ContractValidationError('conditional impulse checkpoint fields differ')
 return ConditionalImpulseModel(int(p['degree']),str(p['target_transform']),float(p['ridge']),np.asarray(p['mean'],float),np.asarray(p['scale'],float),np.asarray(p['weights'],float),float(p['residual_sigma_n_s']),float(p['interval_radius_n_s']))
