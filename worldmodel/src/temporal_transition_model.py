"""Deterministic temporal state and contact heads over the Round 50 schema."""
from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Any,Mapping,Sequence
import numpy as np
from .contracts import ContractValidationError
from .temporal_transition_substrate import FEATURE_NAMES,validate_vector
def expand(x,degree):
 x=np.asarray(x,float)
 if x.ndim==1:x=x[None,:];single=True
 elif x.ndim==2:single=False
 else:raise ContractValidationError("temporal feature rank is invalid")
 if x.shape[1]!=22 or not np.isfinite(x).all() or degree not in {1,2}:raise ContractValidationError("temporal feature shape, values, or degree differ")
 if degree==1:out=x
 else:
  terms=[x]
  for i in range(22):
   for j in range(i,22):terms.append((x[:,i]*x[:,j])[:,None])
  out=np.concatenate(terms,axis=1)
 return out[0] if single else out
def expanded_size(degree):return 22 if degree==1 else 275
@dataclass(frozen=True,slots=True)
class TemporalStateModel:
 degree:int;ridge:float;blend:float;horizon_s:float;mean:np.ndarray;scale:np.ndarray;weights:np.ndarray
 def __post_init__(self):
  n=expanded_size(self.degree)
  if not math.isfinite(self.ridge) or self.ridge<=0 or not math.isfinite(self.blend) or not 0<self.blend<=1 or not math.isfinite(self.horizon_s) or self.horizon_s<=0 or self.mean.shape!=(n,) or self.scale.shape!=(n,) or self.weights.shape!=(n+1,4) or not all(np.isfinite(x).all() for x in (self.mean,self.scale,self.weights)) or np.any(self.scale<=0):raise ContractValidationError("temporal state checkpoint is invalid")
 def to_dict(self):return {"schema_version":"worldmodel-temporal-state-model/1.0","feature_names":list(FEATURE_NAMES),"degree":self.degree,"ridge":self.ridge,"blend":self.blend,"horizon_s":self.horizon_s,"mean":self.mean.tolist(),"scale":self.scale.tolist(),"weights":self.weights.tolist()}
@dataclass(frozen=True,slots=True)
class TemporalContactModel:
 degree:int;ridge:float;temperature:float;mean:np.ndarray;scale:np.ndarray;weights:np.ndarray
 def __post_init__(self):
  n=expanded_size(self.degree)
  if not math.isfinite(self.ridge) or self.ridge<=0 or not math.isfinite(self.temperature) or self.temperature<=0 or self.mean.shape!=(n,) or self.scale.shape!=(n,) or self.weights.shape!=(n+1,) or not all(np.isfinite(x).all() for x in (self.mean,self.scale,self.weights)) or np.any(self.scale<=0):raise ContractValidationError("temporal contact checkpoint is invalid")
 def to_dict(self):return {"schema_version":"worldmodel-temporal-contact-model/1.0","feature_names":list(FEATURE_NAMES),"degree":self.degree,"ridge":self.ridge,"temperature":self.temperature,"mean":self.mean.tolist(),"scale":self.scale.tolist(),"weights":self.weights.tolist()}
def matrix(transitions):return np.stack([validate_vector(t["state"]) for t in transitions])
def targets(transitions):return np.stack([np.r_[t["target"]["object_position_m"],t["target"]["object_velocity_m_s"]] for t in transitions])
def baselines(transitions,horizon):
 x=matrix(transitions);position=x[:,2:4];velocity=x[:,8:10];return np.c_[position+velocity*horizon,velocity]
def fit_state(transitions,*,degree,ridge,blend,horizon):
 x=expand(matrix(transitions),degree);mean=x.mean(0);scale=x.std(0);scale[scale<1e-12]=1.;d=np.column_stack((np.ones(len(x)),(x-mean)/scale));y=targets(transitions)-baselines(transitions,horizon);pen=np.eye(d.shape[1])*ridge;pen[0,0]=0;w=np.linalg.solve(d.T@d+pen,d.T@y);return TemporalStateModel(int(degree),float(ridge),float(blend),float(horizon),mean,scale,w)
def predict_state(model,states):
 raw=np.stack([validate_vector(s) for s in states]);x=expand(raw,model.degree);d=np.column_stack((np.ones(len(x)),(x-model.mean)/model.scale));base=np.c_[raw[:,2:4]+raw[:,8:10]*model.horizon_s,raw[:,8:10]];out=base+model.blend*(d@model.weights)
 if not np.isfinite(out).all():raise ContractValidationError("temporal state prediction is invalid")
 return out
def sigmoid(x):
 x=np.clip(np.asarray(x,float),-700,700);return 1/(1+np.exp(-x))
def fit_contact(transitions,*,degree,ridge,temperature=1.):
 x=expand(matrix(transitions),degree);mean=x.mean(0);scale=x.std(0);scale[scale<1e-12]=1.;d=np.column_stack((np.ones(len(x)),(x-mean)/scale));y=np.asarray([t["target"]["force_contact"] for t in transitions],float);w=np.zeros(d.shape[1]);pen=np.eye(d.shape[1])*ridge;pen[0,0]=0
 for _ in range(100):
  p=sigmoid(d@w);curv=np.maximum(p*(1-p),1e-8);step=np.linalg.solve(d.T@(curv[:,None]*d)+pen,d.T@(p-y)+pen@w);w-=step
  if np.linalg.norm(step)<1e-10:break
 return TemporalContactModel(int(degree),float(ridge),float(temperature),mean,scale,w)
def predict_contact(model,states):
 raw=np.stack([validate_vector(s) for s in states]);x=expand(raw,model.degree);d=np.column_stack((np.ones(len(x)),(x-model.mean)/model.scale));out=sigmoid((d@model.weights)/model.temperature)
 if not np.isfinite(out).all() or np.any(out<0) or np.any(out>1):raise ContractValidationError("temporal contact probability is invalid")
 return out
def state_from_dict(p:Mapping[str,Any])->TemporalStateModel:
 fields={"schema_version","feature_names","degree","ridge","blend","horizon_s","mean","scale","weights"}
 if not isinstance(p,Mapping) or set(p)!=fields or p.get("schema_version")!="worldmodel-temporal-state-model/1.0" or tuple(p.get("feature_names",()))!=FEATURE_NAMES:raise ContractValidationError("temporal state checkpoint fields differ")
 return TemporalStateModel(int(p["degree"]),float(p["ridge"]),float(p["blend"]),float(p["horizon_s"]),np.asarray(p["mean"],float),np.asarray(p["scale"],float),np.asarray(p["weights"],float))
def contact_from_dict(p:Mapping[str,Any])->TemporalContactModel:
 fields={"schema_version","feature_names","degree","ridge","temperature","mean","scale","weights"}
 if not isinstance(p,Mapping) or set(p)!=fields or p.get("schema_version")!="worldmodel-temporal-contact-model/1.0" or tuple(p.get("feature_names",()))!=FEATURE_NAMES:raise ContractValidationError("temporal contact checkpoint fields differ")
 return TemporalContactModel(int(p["degree"]),float(p["ridge"]),float(p["temperature"]),np.asarray(p["mean"],float),np.asarray(p["scale"],float),np.asarray(p["weights"],float))
