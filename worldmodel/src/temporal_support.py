"""Source-only support and fail-closed dispatch for temporal reuse."""
from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Any,Mapping,Sequence
import numpy as np
from .contact_substrate import validate_input
from .contracts import ContractValidationError
from .joint_physical_forecast import JointPhysicalForecast,JointQuantity
FEATURE_NAMES=("position_x","position_y","velocity_x","velocity_y","pulse_velocity_x","pulse_velocity_y","command_x","command_y","preforecast_impulse_n_s","forecast_duration_s","reference_dt_s")
def vector(contact:Mapping[str,Any],reference_dt_s:float)->np.ndarray:
 x=validate_input(contact);dt=float(reference_dt_s)
 if not math.isfinite(dt) or dt<=0:raise ContractValidationError("temporal support reference interval is invalid")
 return np.r_[x,dt]
@dataclass(frozen=True,slots=True)
class TemporalSupport:
 low:np.ndarray;high:np.ndarray;invariant:np.ndarray;expansion_fraction:float;invariant_tolerance:float
 def __post_init__(self):
  if self.low.shape!=(11,) or self.high.shape!=(11,) or self.invariant.shape!=(11,) or self.invariant.dtype!=bool or not all(np.isfinite(x).all() for x in (self.low,self.high)) or np.any(self.high<self.low) or not math.isfinite(self.expansion_fraction) or not 0<=self.expansion_fraction<=1 or not math.isfinite(self.invariant_tolerance) or self.invariant_tolerance<0:raise ContractValidationError("temporal support artifact is invalid")
  if not np.any(self.invariant) or np.any((self.high==self.low)!=self.invariant):raise ContractValidationError("temporal support invariant mask differs")
 def to_dict(self):return {"schema_version":"worldmodel-temporal-support/1.0","feature_names":list(FEATURE_NAMES),"low":self.low.tolist(),"high":self.high.tolist(),"invariant":self.invariant.tolist(),"expansion_fraction":self.expansion_fraction,"invariant_tolerance":self.invariant_tolerance,"fit_role":"source_fit"}
def fit(rows:Sequence[tuple[Mapping[str,Any],float]],*,expansion_fraction:float,invariant_tolerance:float)->TemporalSupport:
 if not rows:raise ContractValidationError("temporal support fit requires rows")
 x=np.stack([vector(p,dt) for p,dt in rows]);lo=x.min(0);hi=x.max(0);inv=(hi-lo)<=invariant_tolerance;span=hi-lo;low=lo.copy();high=hi.copy();mid=(lo+hi)/2;low[inv]=mid[inv];high[inv]=mid[inv];low[~inv]-=expansion_fraction*span[~inv];high[~inv]+=expansion_fraction*span[~inv];return TemporalSupport(low,high,inv,float(expansion_fraction),float(invariant_tolerance))
def decision(support:TemporalSupport,contact:Mapping[str,Any],reference_dt_s:float)->tuple[bool,list[str]]:
 x=vector(contact,reference_dt_s);inside=np.where(support.invariant,np.abs(x-support.low)<=support.invariant_tolerance,(x>=support.low)&(x<=support.high));return bool(inside.all()),[FEATURE_NAMES[i] for i in np.flatnonzero(~inside)]
def reject_forecast(*,position,velocity,probability,component_identities,dataset_sha256,horizon_s)->JointPhysicalForecast:
 ids={k:(v["component_sha256"],v["authority_sha256"]) for k,v in component_identities.items()}
 return JointPhysicalForecast(JointQuantity("position",np.asarray(position,float),False,"support_rejection",*ids["position"]),JointQuantity("velocity",np.asarray(velocity,float),False,"support_rejection",*ids["velocity"]),JointQuantity("force_contact_probability",np.asarray([probability],float),False,"support_rejection",*ids["force_contact_probability"]),dataset_sha256,float(horizon_s))
def support_from_dict(p:Mapping[str,Any])->TemporalSupport:
 fields={"schema_version","feature_names","low","high","invariant","expansion_fraction","invariant_tolerance","fit_role"}
 if not isinstance(p,Mapping) or set(p)!=fields or p.get("schema_version")!="worldmodel-temporal-support/1.0" or tuple(p.get("feature_names",()))!=FEATURE_NAMES or p.get("fit_role")!="source_fit":raise ContractValidationError("temporal support fields differ")
 return TemporalSupport(np.asarray(p["low"],float),np.asarray(p["high"],float),np.asarray(p["invariant"],bool),float(p["expansion_fraction"]),float(p["invariant_tolerance"]))
