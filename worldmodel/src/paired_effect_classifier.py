"""Probabilistic causal-effect classifier over the temporal state schema."""
from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Any,Mapping,Sequence
import numpy as np
from .contracts import ContractValidationError
from .quantity_effect_adapter import QUANTITIES
from .temporal_transition_model import expand,expanded_size,sigmoid
from .temporal_transition_substrate import FEATURE_NAMES,validate_vector

@dataclass(frozen=True,slots=True)
class PairedEffectClassifier:
 quantity:str;degree:int;ridge:float;temperature:float;decision_threshold:float;mean:np.ndarray;scale:np.ndarray;weights:np.ndarray
 def __post_init__(self):
  n=expanded_size(self.degree)
  if self.quantity not in QUANTITIES or not math.isfinite(self.ridge) or self.ridge<=0 or not math.isfinite(self.temperature) or self.temperature<=0 or not math.isfinite(self.decision_threshold) or not 0<self.decision_threshold<1 or self.mean.shape!=(n,) or self.scale.shape!=(n,) or self.weights.shape!=(n+1,) or not all(np.isfinite(x).all() for x in (self.mean,self.scale,self.weights)) or np.any(self.scale<=0):raise ContractValidationError('paired effect classifier is invalid')
 def to_dict(self):return {'schema_version':'worldmodel-paired-effect-classifier/1.0','quantity':self.quantity,'feature_names':list(FEATURE_NAMES),'degree':self.degree,'ridge':self.ridge,'temperature':self.temperature,'decision_threshold':self.decision_threshold,'mean':self.mean.tolist(),'scale':self.scale.tolist(),'weights':self.weights.tolist()}
def fit(states,labels,*,quantity,degree,ridge):
 if quantity not in QUANTITIES:raise ContractValidationError('paired effect quantity differs')
 raw=np.stack([validate_vector(s) for s in states]);y=np.asarray(labels,float)
 if y.shape!=(len(raw),) or np.any((y!=0)&(y!=1)) or not y.any() or np.all(y):raise ContractValidationError('paired effect labels are invalid')
 x=expand(raw,degree);mean=x.mean(0);scale=x.std(0);scale[scale<1e-12]=1.;d=np.column_stack((np.ones(len(x)),(x-mean)/scale));w=np.zeros(d.shape[1]);pen=np.eye(d.shape[1])*ridge;pen[0,0]=0
 for _ in range(100):
  p=sigmoid(d@w);curv=np.maximum(p*(1-p),1e-8);step=np.linalg.solve(d.T@(curv[:,None]*d)+pen,d.T@(p-y)+pen@w);w-=step
  if np.linalg.norm(step)<1e-10:break
 return PairedEffectClassifier(quantity,int(degree),float(ridge),1.,.5,mean,scale,w)
def with_controls(model,*,temperature,decision_threshold):return PairedEffectClassifier(model.quantity,model.degree,model.ridge,float(temperature),float(decision_threshold),model.mean,model.scale,model.weights)
def predict(model,states:Sequence[Mapping[str,Any]]):
 raw=np.stack([validate_vector(s) for s in states]);x=expand(raw,model.degree);d=np.column_stack((np.ones(len(x)),(x-model.mean)/model.scale));p=sigmoid((d@model.weights)/model.temperature)
 if not np.isfinite(p).all() or np.any(p<0) or np.any(p>1):raise ContractValidationError('paired effect probability is invalid')
 return p
def classify(model,states):return predict(model,states)>=model.decision_threshold
def from_dict(p:Mapping[str,Any]):
 fields={'schema_version','quantity','feature_names','degree','ridge','temperature','decision_threshold','mean','scale','weights'}
 if not isinstance(p,Mapping) or set(p)!=fields or p.get('schema_version')!='worldmodel-paired-effect-classifier/1.0' or tuple(p.get('feature_names',()))!=FEATURE_NAMES:raise ContractValidationError('paired effect checkpoint fields differ')
 return PairedEffectClassifier(str(p['quantity']),int(p['degree']),float(p['ridge']),float(p['temperature']),float(p['decision_threshold']),np.asarray(p['mean'],float),np.asarray(p['scale'],float),np.asarray(p['weights'],float))
