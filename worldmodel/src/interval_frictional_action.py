"""Exact grounded-friction interval dynamics and nongranting robust force choice."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError

def _interval(value,name,nonnegative=False,positive=False):
 x=np.asarray(value,float)
 if x.shape!=(2,)or not np.isfinite(x).all()or x[1]<x[0]or nonnegative and x[0]<0 or positive and x[0]<=0:raise ContractValidationError(f"{name} interval differs")
 return x
def soft_threshold(value,threshold):return float(np.sign(value)*max(abs(value)-threshold,0.))
def propagate_grounded_interval(velocity_interval,position_interval,mass_interval,friction_interval,force_sequence,timestep,gravity=9.81):
 velocity=_interval(velocity_interval,"velocity");position=_interval(position_interval,"position");mass=_interval(mass_interval,"mass",positive=True);mu=_interval(friction_interval,"friction",nonnegative=True);forces=np.asarray(force_sequence,float)
 if forces.ndim!=1 or len(forces)==0 or not np.isfinite(forces).all()or not np.isfinite(timestep)or timestep<=0 or not np.isfinite(gravity)or gravity<=0:raise ContractValidationError("interval dynamics policy differs")
 trace=[]
 for force in forces:
  acceleration=np.sort(np.array([force/mass[0],force/mass[1]]));u=np.array([velocity[0]+timestep*acceleration[0],velocity[1]+timestep*acceleration[1]]);lower=min(soft_threshold(u[0],mu[0]*timestep*gravity),soft_threshold(u[0],mu[1]*timestep*gravity));upper=max(soft_threshold(u[1],mu[0]*timestep*gravity),soft_threshold(u[1],mu[1]*timestep*gravity));velocity=np.array([lower,upper]);position=np.array([position[0]+timestep*velocity[0],position[1]+timestep*velocity[1]]);trace.append({"velocity_interval":velocity.copy(),"position_interval":position.copy(),"force":float(force)})
 return{"schema_version":"worldmodel-grounded-friction-interval/1.0","status":"valid_interval_rollout","velocity_interval":velocity,"position_interval":position,"trace":trace,"authority":{"runtime_active":False,"command_executed":False,"hardware_approved":False}}
def _squared_error_interval(interval,target):
 shifted=np.asarray(interval)-target;lower=0. if shifted[0]<=0<=shifted[1]else min(shifted[0]**2,shifted[1]**2);return np.array([lower,max(shifted[0]**2,shifted[1]**2)])
def select_robust_force(velocity_interval,position_interval,mass_interval,friction_interval,candidate_forces,horizon,timestep,target_velocity,max_abs_velocity,dominance_margin=0.,gravity=9.81):
 candidates=np.asarray(candidate_forces,float)
 if candidates.ndim!=1 or len(candidates)<2 or len(np.unique(candidates))!=len(candidates)or not np.isfinite(candidates).all()or isinstance(horizon,bool)or not isinstance(horizon,int)or horizon<=0 or max_abs_velocity<=0 or dominance_margin<0:raise ContractValidationError("robust force selection policy differs")
 records=[]
 for force in candidates:
  rollout=propagate_grounded_interval(velocity_interval,position_interval,mass_interval,friction_interval,np.full(horizon,force),timestep,gravity);safe=all(max(abs(x["velocity_interval"][0]),abs(x["velocity_interval"][1]))<=max_abs_velocity for x in rollout["trace"]);cost=_squared_error_interval(rollout["velocity_interval"],target_velocity);records.append({"force":float(force),"safe":bool(safe),"cost_interval":cost,"terminal_velocity_interval":rollout["velocity_interval"],"rollout":rollout})
 feasible=[x for x in records if x["safe"]];authority={"runtime_active":False,"command_executed":False,"hardware_approved":False,"execution_authorized":False}
 if not feasible:return{"schema_version":"worldmodel-robust-force-proposal/1.0","status":"abstained_no_safe_force","proposed_force":None,"records":records,"authority":authority}
 best=min(feasible,key=lambda x:(x["cost_interval"][1],abs(x["force"]),x["force"]));others=[x for x in feasible if x is not best];dominant=not others or best["cost_interval"][1]+dominance_margin<min(x["cost_interval"][0]for x in others)
 if not dominant:return{"schema_version":"worldmodel-robust-force-proposal/1.0","status":"abstained_cost_overlap","proposed_force":None,"records":records,"authority":authority}
 return{"schema_version":"worldmodel-robust-force-proposal/1.0","status":"proposed_robust_force","proposed_force":best["force"],"records":records,"selected_cost_interval":best["cost_interval"],"authority":authority}
__all__=["soft_threshold","propagate_grounded_interval","select_robust_force"]
