"""Audit midpoint versus robust safety in scalar grounded friction dynamics."""
from __future__ import annotations
import itertools
import numpy as np
from .contracts import ContractValidationError
from .interval_frictional_action import soft_threshold,select_robust_force

def constant_force_trace(velocity,mass,friction,force,horizon,timestep,gravity=9.81):
 values=[float(velocity)]
 for _ in range(horizon):values.append(soft_threshold(values[-1]+timestep*force/mass,friction*timestep*gravity))
 return np.asarray(values[1:])

def audit_midpoint_decision(velocity_interval,mass_interval,friction_interval,candidate_forces,horizon,timestep,target_velocity,max_abs_velocity):
 vi=np.asarray(velocity_interval,float);mi=np.asarray(mass_interval,float);mui=np.asarray(friction_interval,float);forces=np.asarray(candidate_forces,float)
 if any(x.shape!=(2,)or not np.isfinite(x).all()or x[1]<x[0]for x in(vi,mi,mui))or mi[0]<=0 or mui[0]<0 or forces.ndim!=1 or len(forces)<2 or not np.isfinite(forces).all():raise ContractValidationError("decision safety audit inputs differ")
 midpoint=(float(np.mean(vi)),float(np.mean(mi)),float(np.mean(mui)))
 midpoint_force=float(min(forces,key=lambda f:(constant_force_trace(*midpoint,float(f),horizon,timestep)[-1]-target_velocity)**2))
 corner_traces=[constant_force_trace(v,m,mu,midpoint_force,horizon,timestep)for v,m,mu in itertools.product(vi,mi,mui)]
 midpoint_trace=constant_force_trace(*midpoint,midpoint_force,horizon,timestep)
 midpoint_action_safe=bool(all(np.max(np.abs(x))<=max_abs_velocity for x in corner_traces))
 robust=select_robust_force(vi,[0.,0.],mi,mui,forces,horizon,timestep,target_velocity,max_abs_velocity)
 old_round233_predicate=(not midpoint_action_safe)and robust["status"]!="proposed_robust_force"
 authority={"runtime_active":False,"command_executed":False,"hardware_approved":False,"execution_authorized":False}
 return{"schema_version":"worldmodel-midpoint-robust-audit/1.0","midpoint_force":midpoint_force,"midpoint_trace":midpoint_trace,"midpoint_action_safe":midpoint_action_safe,"maximum_midpoint_action_corner_speed":max(float(np.max(np.abs(x)))for x in corner_traces),"robust_status":robust["status"],"robust_force":robust["proposed_force"],"old_round233_predicate":bool(old_round233_predicate),"authority":authority,"robust_record":robust}

__all__=["constant_force_trace","audit_midpoint_decision"]
