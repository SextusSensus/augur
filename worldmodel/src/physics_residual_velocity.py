"""Learned residual correction over a context-only velocity physics baseline."""
from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Any,Mapping,Sequence
import numpy as np
from .contracts import ContractValidationError
from .velocity_substrate import VelocityEpisode,baseline_payload,physics_decay

@dataclass(frozen=True,slots=True)
class PhysicsResidualVelocityModel:
    ridge:float;blend:float;mean:np.ndarray;scale:np.ndarray;weights:np.ndarray
    def __post_init__(self):
        if not math.isfinite(self.ridge) or self.ridge<0 or not math.isfinite(self.blend) or not 0<self.blend<=1 or self.mean.shape!=(9,) or self.scale.shape!=(9,) or self.weights.shape!=(10,2):raise ContractValidationError("physics-residual checkpoint dimensions or controls differ")
        if not all(np.isfinite(x).all() for x in (self.mean,self.scale,self.weights)) or np.any(self.scale<=0):raise ContractValidationError("physics-residual checkpoint numerics are invalid")
    def to_dict(self):return {"schema_version":"worldmodel-physics-residual-velocity/1.0","ridge":self.ridge,"blend":self.blend,"mean":self.mean.tolist(),"scale":self.scale.tolist(),"weights":self.weights.tolist()}

def episode_payload(e:VelocityEpisode)->dict[str,Any]:return {**baseline_payload(e),"contact_impulse_n_s":e.impulse_n_s}
def feature_vector(p:Mapping[str,Any])->tuple[np.ndarray,np.ndarray]:
    required={"pulse_velocity_m_s","initial_velocity_m_s","diagnostic_duration_s","forecast_duration_s","contact_impulse_n_s"}
    if not isinstance(p,Mapping) or set(p)!=required:raise ContractValidationError("physics-residual inference fields differ")
    vp=np.asarray(p["pulse_velocity_m_s"],float);v0=np.asarray(p["initial_velocity_m_s"],float);dt=float(p["diagnostic_duration_s"]);h=float(p["forecast_duration_s"]);impulse=float(p["contact_impulse_n_s"])
    if vp.shape!=(2,) or v0.shape!=(2,) or not np.isfinite(vp).all() or not np.isfinite(v0).all() or not all(math.isfinite(x) for x in (dt,h,impulse)) or dt<=0 or h<=0 or impulse<0:raise ContractValidationError("physics-residual inference values are invalid")
    acceleration=(v0-vp)/dt;features=np.asarray((*vp,*v0,*acceleration,np.linalg.norm(vp),np.linalg.norm(v0),impulse),float);physics=physics_decay({k:p[k] for k in ("pulse_velocity_m_s","initial_velocity_m_s","diagnostic_duration_s","forecast_duration_s")});return features,physics
def _matrix(episodes:Sequence[VelocityEpisode]):
    if not episodes:raise ContractValidationError("physics-residual model requires episodes")
    rows=[feature_vector(episode_payload(e)) for e in episodes];return np.stack([x[0] for x in rows]),np.stack([x[1] for x in rows])
def fit(episodes:Sequence[VelocityEpisode],*,ridge:float,blend:float)->PhysicsResidualVelocityModel:
    if not math.isfinite(ridge) or ridge<0 or not math.isfinite(blend) or not 0<blend<=1:raise ContractValidationError("physics-residual fit controls are invalid")
    x,physics=_matrix(episodes);target=np.stack([e.target_velocity for e in episodes])-physics;mean=x.mean(0);scale=x.std(0);scale[scale<1e-12]=1.;design=np.column_stack((np.ones(len(x)),(x-mean)/scale));pen=np.eye(10)*ridge;pen[0,0]=0;weights=np.linalg.solve(design.T@design+pen,design.T@target);return PhysicsResidualVelocityModel(float(ridge),float(blend),mean,scale,weights)
def predict_payload(model:PhysicsResidualVelocityModel,p:Mapping[str,Any])->np.ndarray:
    x,physics=feature_vector(p);design=np.r_[1.,(x-model.mean)/model.scale];out=physics+model.blend*(design@model.weights)
    if out.shape!=(2,) or not np.isfinite(out).all():raise ContractValidationError("physics-residual prediction is invalid")
    return out
def predict(model:PhysicsResidualVelocityModel,episodes:Sequence[VelocityEpisode]):return np.stack([predict_payload(model,episode_payload(e)) for e in episodes])
def rmse(model:PhysicsResidualVelocityModel,episodes:Sequence[VelocityEpisode]):return float(np.sqrt(np.mean((predict(model,episodes)-np.stack([e.target_velocity for e in episodes]))**2)))
def select(fit_episodes:Sequence[VelocityEpisode],selection:Sequence[VelocityEpisode],*,ridges:Sequence[float],blends:Sequence[float]):
    if not ridges or not blends:raise ContractValidationError("physics-residual candidates are empty")
    models=[];trace=[]
    for ridge in ridges:
        for blend in blends:
            m=fit(fit_episodes,ridge=float(ridge),blend=float(blend));models.append(m);trace.append({"ridge":float(ridge),"blend":float(blend),"selection_velocity_rmse_m_s":rmse(m,selection)})
    i=min(range(len(trace)),key=lambda j:(trace[j]["selection_velocity_rmse_m_s"],trace[j]["blend"],-trace[j]["ridge"]));return models[i],trace
def model_from_dict(p:Mapping[str,Any])->PhysicsResidualVelocityModel:
    required={"schema_version","ridge","blend","mean","scale","weights"}
    if not isinstance(p,Mapping) or set(p)!=required or p["schema_version"]!="worldmodel-physics-residual-velocity/1.0":raise ContractValidationError("physics-residual checkpoint fields differ")
    return PhysicsResidualVelocityModel(float(p["ridge"]),float(p["blend"]),np.asarray(p["mean"],float),np.asarray(p["scale"],float),np.asarray(p["weights"],float))
