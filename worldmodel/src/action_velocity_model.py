"""Contact-gated action-conditioned residual over a passive velocity model."""
from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Any, Mapping, Sequence
import numpy as np
from .contact_substrate import ContactEpisode, input_payload, validate_input
from .contracts import ContractValidationError
from .velocity_substrate import physics_decay

FEATURE_NAMES=("initial_vx","initial_vy","pulse_vx","pulse_vy","command_vx","command_vy","relative_command_vx","relative_command_vy","position_x","position_y","passive_vx","passive_vy")

def passive(e:ContactEpisode,diagnostic_duration_s:float)->np.ndarray:
 return physics_decay({"pulse_velocity_m_s":e.pulse_velocity.tolist(),"initial_velocity_m_s":e.initial_velocity.tolist(),"diagnostic_duration_s":diagnostic_duration_s,"forecast_duration_s":e.forecast_duration_s})
def target(e:ContactEpisode)->np.ndarray:return np.asarray(e.phases[4]["state"]["object_linear_velocity_m_s"][:2],float)
def feature_payload(e:ContactEpisode,probability:float,diagnostic_duration_s:float)->dict[str,Any]:return {**input_payload(e),"force_contact_probability":float(probability),"diagnostic_duration_s":float(diagnostic_duration_s)}
def feature_vector(payload:Mapping[str,Any])->tuple[np.ndarray,float,np.ndarray]:
 required={"initial_position_m","initial_velocity_m_s","pulse_velocity_m_s","preforecast_impulse_n_s","future_command_m_s","forecast_duration_s","force_contact_probability","diagnostic_duration_s"}
 if not isinstance(payload,Mapping) or set(payload)!=required:raise ContractValidationError("action velocity input fields differ")
 base={k:payload[k] for k in ("initial_position_m","initial_velocity_m_s","pulse_velocity_m_s","preforecast_impulse_n_s","future_command_m_s","forecast_duration_s")};validate_input(base);p=float(payload["force_contact_probability"]);dt=float(payload["diagnostic_duration_s"])
 if not math.isfinite(p) or not 0<=p<=1 or not math.isfinite(dt) or dt<=0:raise ContractValidationError("action velocity probability or duration is invalid")
 v=np.asarray(payload["initial_velocity_m_s"],float);vp=np.asarray(payload["pulse_velocity_m_s"],float);u=np.asarray(payload["future_command_m_s"],float);x=np.asarray(payload["initial_position_m"],float);pas=physics_decay({"pulse_velocity_m_s":vp.tolist(),"initial_velocity_m_s":v.tolist(),"diagnostic_duration_s":dt,"forecast_duration_s":float(payload["forecast_duration_s"])});return np.r_[v,vp,u,u-v,x,pas],p,pas

@dataclass(frozen=True,slots=True)
class ActionVelocityModel:
 horizon_s:float;ridge:float;blend:float;mean:np.ndarray;scale:np.ndarray;weights:np.ndarray
 def __post_init__(self):
  if not all(math.isfinite(x) for x in (self.horizon_s,self.ridge,self.blend)) or self.horizon_s<=0 or self.ridge<=0 or not 0<self.blend<=1 or self.mean.shape!=(12,) or self.scale.shape!=(12,) or self.weights.shape!=(13,2) or not all(np.isfinite(x).all() for x in (self.mean,self.scale,self.weights)) or np.any(self.scale<=0):raise ContractValidationError("action velocity checkpoint is invalid")
 def to_dict(self):return {"schema_version":"worldmodel-action-velocity/1.0","horizon_s":self.horizon_s,"ridge":self.ridge,"blend":self.blend,"feature_names":list(FEATURE_NAMES),"mean":self.mean.tolist(),"scale":self.scale.tolist(),"weights":self.weights.tolist()}
def _parts(rows,probs,dt):
 pairs=[feature_vector(feature_payload(e,p,dt)) for e,p in zip(rows,probs)];return np.stack([z[0] for z in pairs]),np.asarray([z[1] for z in pairs]),np.stack([z[2] for z in pairs])
def fit(rows:Sequence[ContactEpisode],probs:Sequence[float],*,diagnostic_duration_s:float,ridge:float,blend:float)->ActionVelocityModel:
 if not rows or len(rows)!=len(probs) or any(e.role!="fit" for e in rows):raise ContractValidationError("action velocity fit role or rows are invalid")
 horizon=rows[0].forecast_duration_s
 if any(e.forecast_duration_s!=horizon for e in rows):raise ContractValidationError("action velocity fit horizons differ")
 x,p,pas=_parts(rows,probs,diagnostic_duration_s);mean=x.mean(0);scale=x.std(0);scale[scale<1e-12]=1.;design=p[:,None]*np.column_stack((np.ones(len(x)),(x-mean)/scale));y=np.stack([target(e) for e in rows])-pas;pen=np.eye(13)*ridge;pen[0,0]=0;w=np.linalg.solve(design.T@design+pen,design.T@y);return ActionVelocityModel(horizon,float(ridge),float(blend),mean,scale,w)
def predict_payload(model:ActionVelocityModel,payload:Mapping[str,Any])->np.ndarray:
 x,p,pas=feature_vector(payload)
 if float(payload["forecast_duration_s"])!=model.horizon_s:raise ContractValidationError("action velocity horizon differs")
 out=pas+model.blend*p*(np.r_[1.,(x-model.mean)/model.scale]@model.weights)
 if out.shape!=(2,) or not np.isfinite(out).all():raise ContractValidationError("action velocity prediction is invalid")
 return out
def predict(model,rows,probs,dt):return np.stack([predict_payload(model,feature_payload(e,p,dt)) for e,p in zip(rows,probs)])
def rmse(model,rows,probs,dt):return float(np.sqrt(np.mean((predict(model,rows,probs,dt)-np.stack([target(e) for e in rows]))**2)))
def baseline_rmse(rows,dt,kind):
 pred=np.stack([e.initial_velocity if kind=="persistence" else passive(e,dt) for e in rows]);return float(np.sqrt(np.mean((pred-np.stack([target(e) for e in rows]))**2)))
def model_from_dict(payload:Mapping[str,Any])->ActionVelocityModel:
 fields={"schema_version","horizon_s","ridge","blend","feature_names","mean","scale","weights"}
 if not isinstance(payload,Mapping) or set(payload)!=fields or payload.get("schema_version")!="worldmodel-action-velocity/1.0" or tuple(payload.get("feature_names",()))!=FEATURE_NAMES:raise ContractValidationError("action velocity checkpoint fields differ")
 return ActionVelocityModel(float(payload["horizon_s"]),float(payload["ridge"]),float(payload["blend"]),np.asarray(payload["mean"],float),np.asarray(payload["scale"],float),np.asarray(payload["weights"],float))
