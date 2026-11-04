"""Velocity-specific residual ridge head over structured physical context."""
from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Any,Mapping,Sequence
import numpy as np
from .context_mechanism_model import ContextMechanismBatch,prediction_features
from .contracts import ContractValidationError

@dataclass(frozen=True,slots=True)
class VelocityHead:
    horizon:int; ridge:float; blend:float; mean:np.ndarray; scale:np.ndarray; weights:np.ndarray
    def __post_init__(self):
        d=7+2*self.horizon+72
        if self.horizon<=0 or not math.isfinite(self.ridge) or self.ridge<0 or not math.isfinite(self.blend) or not 0<self.blend<=1 or self.mean.shape!=(d,) or self.scale.shape!=(d,) or self.weights.shape!=(d+1,2): raise ContractValidationError("velocity checkpoint dimensions or controls differ")
        if not all(np.isfinite(x).all() for x in (self.mean,self.scale,self.weights)) or np.any(self.scale<=0): raise ContractValidationError("velocity checkpoint numerics are invalid")
    def to_dict(self):return {"schema_version":"worldmodel-velocity-head/1.0","horizon":self.horizon,"ridge":self.ridge,"blend":self.blend,"mean":self.mean.tolist(),"scale":self.scale.tolist(),"weights":self.weights.tolist()}

def payload(batch:ContextMechanismBatch)->dict[str,np.ndarray]:return {"initial_state":batch.initial_state.copy(),"context":batch.context.copy(),"future_commands":batch.future_commands.copy()}
def _features(p:Mapping[str,Any],horizon:int):return prediction_features(p,mode="context",horizon=horizon)
def fit(batch:ContextMechanismBatch,*,ridge:float,blend:float)->VelocityHead:
    if not math.isfinite(ridge) or ridge<0 or not math.isfinite(blend) or not 0<blend<=1:raise ContractValidationError("velocity fit controls are invalid")
    x=_features(payload(batch),batch.horizon);mean=x.mean(0);scale=x.std(0);scale[scale<1e-12]=1.;design=np.column_stack((np.ones(len(x)),(x-mean)/scale));target=batch.target_state[:,2:]-batch.initial_state[:,4:6];penalty=np.eye(design.shape[1])*ridge;penalty[0,0]=0;weights=np.linalg.solve(design.T@design+penalty,design.T@target);return VelocityHead(batch.horizon,float(ridge),float(blend),mean,scale,weights)
def predict_payload(model:VelocityHead,p:Mapping[str,Any])->np.ndarray:
    x=_features(p,model.horizon);initial=np.asarray(p["initial_state"],dtype=np.float64);design=np.column_stack((np.ones(len(x)),(x-model.mean)/model.scale));out=initial[:,4:6]+model.blend*(design@model.weights)
    if not np.isfinite(out).all():raise ContractValidationError("velocity prediction is non-finite")
    return out
def predict(model:VelocityHead,batch:ContextMechanismBatch):return predict_payload(model,payload(batch))
def rmse(model:VelocityHead,batch:ContextMechanismBatch):return float(np.sqrt(np.mean((predict(model,batch)-batch.target_state[:,2:])**2)))
def select(fit_batch:ContextMechanismBatch,selection:ContextMechanismBatch,*,ridges:Sequence[float],blends:Sequence[float]):
    if not ridges or not blends:raise ContractValidationError("velocity selection candidates are empty")
    rows=[];models=[]
    for ridge in ridges:
        for blend in blends:
            model=fit(fit_batch,ridge=float(ridge),blend=float(blend));rows.append({"ridge":float(ridge),"blend":float(blend),"selection_velocity_rmse_m_s":rmse(model,selection)});models.append(model)
    i=min(range(len(rows)),key=lambda j:(rows[j]["selection_velocity_rmse_m_s"],rows[j]["blend"],-rows[j]["ridge"]));return models[i],rows
def model_from_dict(p:Mapping[str,Any])->VelocityHead:
    required={"schema_version","horizon","ridge","blend","mean","scale","weights"}
    if not isinstance(p,Mapping) or set(p)!=required or p["schema_version"]!="worldmodel-velocity-head/1.0":raise ContractValidationError("velocity checkpoint fields differ")
    return VelocityHead(int(p["horizon"]),float(p["ridge"]),float(p["blend"]),np.asarray(p["mean"],float),np.asarray(p["scale"],float),np.asarray(p["weights"],float))
