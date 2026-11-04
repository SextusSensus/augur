"""Learned position head for unified position/velocity state forecasting."""
from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Any,Mapping,Sequence
import numpy as np
from .contracts import ContractValidationError
from .velocity_substrate import VelocityEpisode

def start_position(e:VelocityEpisode)->np.ndarray:return np.asarray(e.phases[3]["state"]["object_position_m"],float)
def target_position(e:VelocityEpisode)->np.ndarray:return np.asarray(e.phases[4]["state"]["object_position_m"],float)
def episode_payload(e:VelocityEpisode)->dict[str,Any]:return {"initial_position_m":start_position(e).tolist(),"pulse_velocity_m_s":e.pulse_velocity.tolist(),"initial_velocity_m_s":e.initial_velocity.tolist(),"diagnostic_duration_s":e.diagnostic_duration_s,"forecast_duration_s":e.forecast_duration_s,"contact_impulse_n_s":e.impulse_n_s}
def feature_vector(p:Mapping[str,Any],horizon:float)->tuple[np.ndarray,np.ndarray]:
    required={"initial_position_m","pulse_velocity_m_s","initial_velocity_m_s","diagnostic_duration_s","forecast_duration_s","contact_impulse_n_s"}
    if not isinstance(p,Mapping) or set(p)!=required:raise ContractValidationError("unified position inference fields differ")
    pos=np.asarray(p["initial_position_m"],float);vp=np.asarray(p["pulse_velocity_m_s"],float);v0=np.asarray(p["initial_velocity_m_s"],float);dt=float(p["diagnostic_duration_s"]);forecast=float(p["forecast_duration_s"]);impulse=float(p["contact_impulse_n_s"])
    if any(x.shape!=(2,) or not np.isfinite(x).all() for x in (pos,vp,v0)) or not all(math.isfinite(x) for x in (dt,forecast,impulse)) or dt<=0 or forecast!=horizon or impulse<0:raise ContractValidationError("unified position inference values or horizon differ")
    acceleration=(v0-vp)/dt;features=np.asarray((*pos,*vp,*v0,*acceleration,np.linalg.norm(vp),np.linalg.norm(v0),impulse),float);return features,pos

@dataclass(frozen=True,slots=True)
class UnifiedPositionModel:
    horizon_s:float;ridge:float;blend:float;mean:np.ndarray;scale:np.ndarray;weights:np.ndarray
    def __post_init__(self):
        if not all(math.isfinite(x) for x in (self.horizon_s,self.ridge,self.blend)) or self.horizon_s<=0 or self.ridge<0 or not 0<self.blend<=1 or self.mean.shape!=(11,) or self.scale.shape!=(11,) or self.weights.shape!=(12,2):raise ContractValidationError("unified position checkpoint dimensions or controls differ")
        if not all(np.isfinite(x).all() for x in (self.mean,self.scale,self.weights)) or np.any(self.scale<=0):raise ContractValidationError("unified position checkpoint numerics are invalid")
    def to_dict(self):return {"schema_version":"worldmodel-unified-position/1.0","horizon_s":self.horizon_s,"ridge":self.ridge,"blend":self.blend,"mean":self.mean.tolist(),"scale":self.scale.tolist(),"weights":self.weights.tolist()}
def _matrix(rows,horizon):
    pairs=[feature_vector(episode_payload(e),horizon) for e in rows];return np.stack([x[0] for x in pairs]),np.stack([x[1] for x in pairs])
def fit(rows:Sequence[VelocityEpisode],*,ridge:float,blend:float)->UnifiedPositionModel:
    if not rows:raise ContractValidationError("unified position fit requires episodes")
    horizon=rows[0].forecast_duration_s
    if any(e.forecast_duration_s!=horizon for e in rows):raise ContractValidationError("unified position fit horizons differ")
    x,pos=_matrix(rows,horizon);target=np.stack([target_position(e) for e in rows])-pos;mean=x.mean(0);scale=x.std(0);scale[scale<1e-12]=1.;design=np.column_stack((np.ones(len(x)),(x-mean)/scale));pen=np.eye(12)*ridge;pen[0,0]=0;weights=np.linalg.solve(design.T@design+pen,design.T@target);return UnifiedPositionModel(horizon,float(ridge),float(blend),mean,scale,weights)
def predict_payload(model:UnifiedPositionModel,p:Mapping[str,Any])->np.ndarray:
    x,pos=feature_vector(p,model.horizon_s);design=np.r_[1.,(x-model.mean)/model.scale];out=pos+model.blend*(design@model.weights)
    if not np.isfinite(out).all():raise ContractValidationError("unified position prediction is non-finite")
    return out
def predict(model,rows):return np.stack([predict_payload(model,episode_payload(e)) for e in rows])
def rmse(model,rows):return float(np.sqrt(np.mean((predict(model,rows)-np.stack([target_position(e) for e in rows]))**2)))
def persistence_rmse(rows):return float(np.sqrt(np.mean((np.stack([start_position(e) for e in rows])-np.stack([target_position(e) for e in rows]))**2)))
def select_leave_one_friction_out(rows:Sequence[VelocityEpisode],*,ridges:Sequence[float],blends:Sequence[float]):
    frictions=sorted({e.friction for e in rows});trace=[]
    if len(frictions)!=5 or any(e.role!="fit" for e in rows):raise ContractValidationError("unified position selection requires five source-fit mechanisms")
    for ridge in ridges:
        for blend in blends:
            folds=[]
            for held in frictions:
                train=[e for e in rows if e.friction!=held];test=[e for e in rows if e.friction==held];m=fit(train,ridge=float(ridge),blend=float(blend));mr=rmse(m,test);pr=persistence_rmse(test);folds.append({"held_friction":held,"train_friction":[x for x in frictions if x!=held],"model_rmse_m":mr,"persistence_rmse_m":pr,"model_persistence_ratio":mr/pr})
            trace.append({"ridge":float(ridge),"blend":float(blend),"worst_fold_ratio":max(x["model_persistence_ratio"] for x in folds),"mean_fold_ratio":float(np.mean([x["model_persistence_ratio"] for x in folds])),"folds":folds})
    winner=min(trace,key=lambda r:(r["worst_fold_ratio"],r["blend"],-r["ridge"]));return fit(rows,ridge=winner["ridge"],blend=winner["blend"]),trace
def model_from_dict(p:Mapping[str,Any])->UnifiedPositionModel:
    required={"schema_version","horizon_s","ridge","blend","mean","scale","weights"}
    if not isinstance(p,Mapping) or set(p)!=required or p["schema_version"]!="worldmodel-unified-position/1.0":raise ContractValidationError("unified position checkpoint fields differ")
    return UnifiedPositionModel(float(p["horizon_s"]),float(p["ridge"]),float(p["blend"]),np.asarray(p["mean"],float),np.asarray(p["scale"],float),np.asarray(p["weights"],float))
