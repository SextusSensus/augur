"""Probabilistic force-bearing contact and conditional impulse models."""
from __future__ import annotations
import math
import hashlib
import json
from dataclasses import dataclass
from typing import Any,Mapping,Sequence
import numpy as np
from .contact_substrate import ContactEpisode,input_payload,validate_input
from .contracts import ContractValidationError
from .force_contact import ForceContactArtifact,label

def sigmoid(x):
    x=np.asarray(x,float);return np.where(x>=0,1/(1+np.exp(-np.minimum(x,700))),np.exp(np.maximum(x,-700))/(1+np.exp(np.maximum(x,-700))))
def _matrix(rows):return np.stack([validate_input(input_payload(e)) for e in rows])
def labels(rows,artifact):return np.asarray([label(artifact,e.future_impulse_n_s) for e in rows],float)

@dataclass(frozen=True,slots=True)
class OccurrenceModel:
    ridge:float;temperature:float;mean:np.ndarray;scale:np.ndarray;weights:np.ndarray
    def __post_init__(self):
        if not math.isfinite(self.ridge) or self.ridge<=0 or not math.isfinite(self.temperature) or self.temperature<=0 or self.mean.shape!=(10,) or self.scale.shape!=(10,) or self.weights.shape!=(11,) or not all(np.isfinite(x).all() for x in (self.mean,self.scale,self.weights)) or np.any(self.scale<=0):raise ContractValidationError("contact occurrence checkpoint is invalid")
    def to_dict(self):return {"schema_version":"worldmodel-contact-occurrence/1.0","ridge":self.ridge,"temperature":self.temperature,"mean":self.mean.tolist(),"scale":self.scale.tolist(),"weights":self.weights.tolist()}
def fit_occurrence(rows:Sequence[ContactEpisode],artifact:ForceContactArtifact,*,ridge:float,temperature:float=1)->OccurrenceModel:
    if ridge<=0 or temperature<=0:raise ContractValidationError("occurrence fit controls are invalid")
    x=_matrix(rows);y=labels(rows,artifact);mean=x.mean(0);scale=x.std(0);scale[scale<1e-12]=1.;d=np.column_stack((np.ones(len(x)),(x-mean)/scale));w=np.zeros(11);pen=np.eye(11)*ridge;pen[0,0]=0
    for _ in range(100):
        p=sigmoid(d@w);curv=np.maximum(p*(1-p),1e-8);h=d.T@(curv[:,None]*d)+pen;grad=d.T@(p-y)+pen@w;step=np.linalg.solve(h,grad);w-=step
        if np.linalg.norm(step)<1e-10:break
    return OccurrenceModel(float(ridge),float(temperature),mean,scale,w)
def logits(model:OccurrenceModel,rows:Sequence[ContactEpisode]):
    x=_matrix(rows);d=np.column_stack((np.ones(len(x)),(x-model.mean)/model.scale));return d@model.weights
def probabilities(model,rows):return sigmoid(logits(model,rows)/model.temperature)
def probability_payload(model:OccurrenceModel,payload:Mapping[str,Any])->float:
    x=validate_input(payload);d=np.r_[1.,(x-model.mean)/model.scale];out=float(sigmoid(np.asarray([d@model.weights/model.temperature]))[0])
    if not math.isfinite(out) or not 0<=out<=1:raise ContractValidationError("contact occurrence probability is invalid")
    return out
def brier(model,rows,artifact):return float(np.mean((probabilities(model,rows)-labels(rows,artifact))**2))
def log_loss(model,rows,artifact):
    p=np.clip(probabilities(model,rows),1e-12,1-1e-12);y=labels(rows,artifact);return float(-np.mean(y*np.log(p)+(1-y)*np.log(1-p)))
def select_occurrence(fit_rows,selection,artifact,ridges):
    models=[];trace=[]
    for r in ridges:
        m=fit_occurrence(fit_rows,artifact,ridge=float(r));models.append(m);trace.append({"ridge":float(r),"selection_brier":brier(m,selection,artifact),"selection_log_loss":log_loss(m,selection,artifact)})
    i=min(range(len(trace)),key=lambda j:(trace[j]["selection_brier"],trace[j]["selection_log_loss"],-trace[j]["ridge"]));return models[i],trace
def calibrate_temperature(model,rows,artifact,candidates):
    trace=[]
    for t in candidates:
        m=OccurrenceModel(model.ridge,float(t),model.mean,model.scale,model.weights);trace.append({"temperature":float(t),"calibrator_brier":brier(m,rows,artifact)})
    win=min(trace,key=lambda x:(x["calibrator_brier"],x["temperature"]));return OccurrenceModel(model.ridge,win["temperature"],model.mean,model.scale,model.weights),trace

@dataclass(frozen=True,slots=True)
class ImpulseModel:
    ridge:float;mean:np.ndarray;scale:np.ndarray;weights:np.ndarray
    def __post_init__(self):
        if not math.isfinite(self.ridge) or self.ridge<=0 or self.mean.shape!=(10,) or self.scale.shape!=(10,) or self.weights.shape!=(11,) or not all(np.isfinite(x).all() for x in (self.mean,self.scale,self.weights)) or np.any(self.scale<=0):raise ContractValidationError("contact impulse checkpoint is invalid")
    def to_dict(self):return {"schema_version":"worldmodel-contact-impulse/1.0","ridge":self.ridge,"mean":self.mean.tolist(),"scale":self.scale.tolist(),"weights":self.weights.tolist()}
def _positive(rows,artifact):return [e for e in rows if label(artifact,e.future_impulse_n_s)]
def fit_impulse(rows,artifact,*,ridge):
    pos=_positive(rows,artifact);x=_matrix(pos);y=np.log([e.future_impulse_n_s for e in pos]);mean=x.mean(0);scale=x.std(0);scale[scale<1e-12]=1.;d=np.column_stack((np.ones(len(x)),(x-mean)/scale));pen=np.eye(11)*ridge;pen[0,0]=0;w=np.linalg.solve(d.T@d+pen,d.T@y);return ImpulseModel(float(ridge),mean,scale,w)
def predict_log_impulse(model,rows):
    x=_matrix(rows);d=np.column_stack((np.ones(len(x)),(x-model.mean)/model.scale));out=d@model.weights
    if not np.isfinite(out).all():raise ContractValidationError("contact impulse prediction is invalid")
    return out
def impulse_log_rmse(model,rows,artifact):
    pos=_positive(rows,artifact);return float(np.sqrt(np.mean((predict_log_impulse(model,pos)-np.log([e.future_impulse_n_s for e in pos]))**2)))
def select_impulse(fit_rows,selection,artifact,ridges):
    models=[];trace=[]
    for r in ridges:
        m=fit_impulse(fit_rows,artifact,ridge=float(r));models.append(m);trace.append({"ridge":float(r),"selection_positive_log_rmse":impulse_log_rmse(m,selection,artifact)})
    i=min(range(len(trace)),key=lambda j:(trace[j]["selection_positive_log_rmse"],-trace[j]["ridge"]));return models[i],trace

@dataclass(frozen=True,slots=True)
class LogConformalInterval:
    radius:float;quantile:float;calibration_cases:int
    def __post_init__(self):
        if not math.isfinite(self.radius) or self.radius<0 or not 0<self.quantile<1 or self.calibration_cases<=0:raise ContractValidationError("contact conformal interval is invalid")
    def to_dict(self):return {"schema_version":"worldmodel-contact-log-conformal/1.0","radius":self.radius,"quantile":self.quantile,"calibration_cases":self.calibration_cases,"calibration_role":"source_calibration_calibrator"}
def calibrate_interval(model,rows,artifact,quantile):
    pos=_positive(rows,artifact);res=np.abs(predict_log_impulse(model,pos)-np.log([e.future_impulse_n_s for e in pos]));return LogConformalInterval(float(np.quantile(res,quantile,method="higher")),float(quantile),len(pos))
def impulse_prediction(model,interval,rows):
    logp=predict_log_impulse(model,rows);point=np.exp(logp);low=np.exp(logp-interval.radius);high=np.exp(logp+interval.radius)
    if not np.isfinite(np.c_[point,low,high]).all() or np.any(low<=0) or np.any(low>point) or np.any(point>high):raise ContractValidationError("contact impulse interval output is invalid")
    return point,low,high
def occurrence_from_dict(p:Mapping[str,Any])->OccurrenceModel:
    if not isinstance(p,Mapping) or set(p)!={"schema_version","ridge","temperature","mean","scale","weights"} or p["schema_version"]!="worldmodel-contact-occurrence/1.0":raise ContractValidationError("occurrence checkpoint fields differ")
    return OccurrenceModel(float(p["ridge"]),float(p["temperature"]),np.asarray(p["mean"],float),np.asarray(p["scale"],float),np.asarray(p["weights"],float))
def impulse_from_dict(p:Mapping[str,Any])->ImpulseModel:
    if not isinstance(p,Mapping) or set(p)!={"schema_version","ridge","mean","scale","weights"} or p["schema_version"]!="worldmodel-contact-impulse/1.0":raise ContractValidationError("impulse checkpoint fields differ")
    return ImpulseModel(float(p["ridge"]),np.asarray(p["mean"],float),np.asarray(p["scale"],float),np.asarray(p["weights"],float))
def require_checkpoint_identity(payload:Mapping[str,Any],expected_sha256:str)->None:
    if not isinstance(expected_sha256,str) or len(expected_sha256)!=64:raise ContractValidationError("contact checkpoint expected identity is invalid")
    try:actual=hashlib.sha256((json.dumps(payload,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()).hexdigest()
    except (TypeError,ValueError) as e:raise ContractValidationError("contact checkpoint identity payload is invalid") from e
    if actual!=expected_sha256:raise ContractValidationError("contact checkpoint identity differs")
