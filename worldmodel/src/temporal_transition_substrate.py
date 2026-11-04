"""Time-consistent structured state for multi-transition physical sequences."""
from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Any,Mapping
import numpy as np
from .contracts import ContractValidationError
FEATURE_NAMES=("robot_x","robot_y","object_x","object_y","relative_x","relative_y","robot_velocity_x","robot_velocity_y","object_velocity_x","object_velocity_y","relative_velocity_x","relative_velocity_y","previous_action_x","previous_action_y","future_action_x","future_action_y","elapsed_s","recent_impulse_older_n_s","recent_impulse_newer_n_s","recent_force_older","recent_force_newer","transition_index")
@dataclass(frozen=True,slots=True)
class TemporalState:
 robot_position:np.ndarray;object_position:np.ndarray;robot_velocity:np.ndarray;object_velocity:np.ndarray;previous_action:np.ndarray;future_action:np.ndarray;elapsed_s:float;recent_impulses:np.ndarray;recent_force:np.ndarray;transition_index:int
 def __post_init__(self):
  vectors=(self.robot_position,self.object_position,self.robot_velocity,self.object_velocity,self.previous_action,self.future_action,self.recent_impulses,self.recent_force)
  if any(x.shape!=(2,) or not np.isfinite(x).all() for x in vectors) or not math.isfinite(self.elapsed_s) or self.elapsed_s<=0 or self.transition_index<0 or self.transition_index>4 or np.any(self.recent_impulses<0) or np.any((self.recent_force!=0)&(self.recent_force!=1)):raise ContractValidationError("temporal transition state is invalid")
  if np.linalg.norm(self.previous_action)>1.5+1e-12 or np.linalg.norm(self.future_action)>1.5+1e-12:raise ContractValidationError("temporal transition action exceeds bounds")
 def vector(self):
  relative=self.object_position-self.robot_position;relative_velocity=self.object_velocity-self.robot_velocity;return np.asarray((*self.robot_position,*self.object_position,*relative,*self.robot_velocity,*self.object_velocity,*relative_velocity,*self.previous_action,*self.future_action,self.elapsed_s,*self.recent_impulses,*self.recent_force,float(self.transition_index)),float)
 def to_dict(self):return {"schema_version":"worldmodel-temporal-state/1.0","feature_names":list(FEATURE_NAMES),"values":self.vector().tolist()}
def state_from_payload(p:Mapping[str,Any])->TemporalState:
 fields={"robot_position_m","object_position_m","robot_velocity_m_s","object_velocity_m_s","previous_action_m_s","future_action_m_s","elapsed_s","recent_impulses_n_s","recent_force","transition_index"}
 if not isinstance(p,Mapping) or set(p)!=fields:raise ContractValidationError("temporal transition input fields differ")
 return TemporalState(*(np.asarray(p[k],float) for k in ("robot_position_m","object_position_m","robot_velocity_m_s","object_velocity_m_s","previous_action_m_s","future_action_m_s")),float(p["elapsed_s"]),np.asarray(p["recent_impulses_n_s"],float),np.asarray(p["recent_force"],float),int(p["transition_index"]))
def validate_vector(payload:Mapping[str,Any])->np.ndarray:
 fields={"schema_version","feature_names","values"}
 if not isinstance(payload,Mapping) or set(payload)!=fields or payload.get("schema_version")!="worldmodel-temporal-state/1.0" or tuple(payload.get("feature_names",()))!=FEATURE_NAMES:raise ContractValidationError("temporal state vector fields differ")
 x=np.asarray(payload["values"],float)
 if x.shape!=(22,) or not np.isfinite(x).all():raise ContractValidationError("temporal state vector is invalid")
 if not np.array_equal(x[4:6],x[2:4]-x[0:2]) or not np.array_equal(x[10:12],x[8:10]-x[6:8]):raise ContractValidationError("temporal relative state differs")
 return x
