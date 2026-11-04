"""Learned free acceleration with coupled sustained-contact stack projection."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Mapping,Sequence
import numpy as np
from .contracts import ContractValidationError
from .coupled_contact_dynamics import solve_lcp

G=np.asarray([[1.,0.,0.],[-1.,1.,0.],[0.,-1.,1.]])
@dataclass(frozen=True,slots=True)
class StackModel:
 acceleration_weights:np.ndarray;fit_rows:int
 def __post_init__(self):
  if np.asarray(self.acceleration_weights).shape!=(2,)or not np.isfinite(self.acceleration_weights).all()or self.fit_rows<=0:raise ContractValidationError("stack model differs")
def fit(rows:Sequence[Mapping]):
 if len(rows)<2:raise ContractValidationError("stack fit rows differ")
 x=[];y=[]
 for r in rows:
  if set(r)!={"mass_kg","force_n","gravity_m_s2","free_acceleration_m_s2"}:raise ContractValidationError("stack fit schema differs")
  x.append([r["force_n"]/r["mass_kg"],r["gravity_m_s2"]]);y.append(r["free_acceleration_m_s2"])
 x=np.asarray(x,float);y=np.asarray(y,float);return StackModel(np.linalg.solve(x.T@x+1e-12*np.eye(2),x.T@y),len(rows))
def step(model:StackModel,state:Mapping,forces,gravity,dt,mode="coupled"):
 if set(state)!={"masses_kg","gaps_m","velocities_m_s"}:raise ContractValidationError("stack state differs")
 m=np.asarray(state["masses_kg"],float);gaps=np.asarray(state["gaps_m"],float);v=np.asarray(state["velocities_m_s"],float);f=np.asarray(forces,float)
 if any(x.shape!=(3,)or not np.isfinite(x).all()for x in(m,gaps,v,f))or np.any(m<=0)or(mode=="coupled"and np.any(gaps<0))or gravity<=0 or dt<=0:raise ContractValidationError("stack values differ")
 acceleration=model.acceleration_weights[0]*(f/m)+model.acceleration_weights[1]*gravity;free=v+dt*acceleration;a=dt*G@np.diag(1/m)@G.T;b=-(gaps+dt*G@free)
 if mode=="coupled":lam,w,_=solve_lcp(a,b);velocity=free+(G.T@lam)/m;next_gaps=np.maximum(0.,gaps+dt*G@velocity)
 elif mode=="independent":lam=np.maximum(0.,b/np.diag(a));velocity=free+(G.T@lam)/m;next_gaps=gaps+dt*G@velocity;w=a@lam-b
 elif mode=="free":lam=np.zeros(3);velocity=free;next_gaps=gaps+dt*G@velocity;w=a@lam-b
 else:raise ContractValidationError("stack mode differs")
 return{"masses_kg":m,"gaps_m":next_gaps,"velocities_m_s":velocity,"contact_impulses_n_s":lam,"dual_gap_m":w,"free_acceleration_m_s2":acceleration}
def rollout(model:StackModel,episode:Mapping,mode="coupled"):
 state={"masses_kg":episode["masses_kg"],"gaps_m":episode["initial_gaps_m"],"velocities_m_s":episode["initial_velocities_m_s"]};result=[]
 for forces in episode["forces_n"]:
  out=step(model,state,forces,episode["gravity_m_s2"],episode["duration_s"],mode);result.append(out);state={k:out[k]for k in("masses_kg","gaps_m","velocities_m_s")}
 return result
__all__=["G","StackModel","fit","rollout","step"]
