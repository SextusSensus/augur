"""Learned free acceleration projected onto a unilateral sustained-contact law."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Mapping,Sequence
import math
import numpy as np
from .contracts import ContractValidationError

def _finite(x):return isinstance(x,(int,float))and not isinstance(x,bool)and math.isfinite(x)
def _transition(row):
 fields={"mass_kg","height_m","velocity_m_s","force_n","gravity_m_s2","duration_s","free_acceleration_m_s2"}
 if not isinstance(row,Mapping)or set(row)!=fields or any(not _finite(row[k])for k in fields):raise ContractValidationError("sustained transition fields differ")
 if row["mass_kg"]<=0 or row["height_m"]<0 or row["gravity_m_s2"]<=0 or row["duration_s"]<=0:raise ContractValidationError("sustained transition domain differs")
 return dict(row)
@dataclass(frozen=True,slots=True)
class SustainedContactModel:
 acceleration_weights:np.ndarray;fit_rows:int
 def __post_init__(self):
  if np.asarray(self.acceleration_weights).shape!=(2,)or not np.isfinite(self.acceleration_weights).all()or self.fit_rows<=0:raise ContractValidationError("sustained model differs")
def fit(rows:Sequence[Mapping]):
 parsed=[_transition(x)for x in rows]
 if len(parsed)<2:raise ContractValidationError("sustained fit rows differ")
 x=np.asarray([[r["force_n"]/r["mass_kg"],r["gravity_m_s2"]]for r in parsed]);y=np.asarray([r["free_acceleration_m_s2"]for r in parsed]);w=np.linalg.solve(x.T@x+1e-12*np.eye(2),x.T@y);return SustainedContactModel(w,len(parsed))
def step(model:SustainedContactModel,state:Mapping,force_n,gravity_m_s2,duration_s,project=True):
 if not isinstance(state,Mapping)or set(state)!={"mass_kg","height_m","velocity_m_s"}or any(not _finite(state[k])for k in state)or state["mass_kg"]<=0 or(project and state["height_m"]<0)or not all(_finite(x)for x in(force_n,gravity_m_s2,duration_s))or gravity_m_s2<=0 or duration_s<=0:raise ContractValidationError("sustained step differs")
 m=state["mass_kg"];a=float(np.asarray([force_n/m,gravity_m_s2])@model.acceleration_weights);free=state["velocity_m_s"]+duration_s*a
 velocity=max(free,-state["height_m"]/duration_s)if project else free;impulse=m*(velocity-free)if project else 0.;height=state["height_m"]+duration_s*velocity;height=max(0.,height)if project else height
 return{"mass_kg":m,"height_m":height,"velocity_m_s":velocity,"contact_impulse_n_s":impulse,"free_acceleration_m_s2":a}
def rollout(model:SustainedContactModel,episode:Mapping,project=True):
 fields={"episode_id","mass_kg","initial_height_m","initial_velocity_m_s","gravity_m_s2","duration_s","forces_n"}
 if not isinstance(episode,Mapping)or set(episode)!=fields or not isinstance(episode["forces_n"],list)or not episode["forces_n"]:raise ContractValidationError("sustained episode differs")
 state={"mass_kg":episode["mass_kg"],"height_m":episode["initial_height_m"],"velocity_m_s":episode["initial_velocity_m_s"]};result=[]
 for force in episode["forces_n"]:
  output=step(model,state,force,episode["gravity_m_s2"],episode["duration_s"],project);result.append(dict(output));state={key:output[key]for key in("mass_kg","height_m","velocity_m_s")}
 return result
__all__=["SustainedContactModel","fit","rollout","step"]
