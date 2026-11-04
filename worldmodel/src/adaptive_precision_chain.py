"""Metered consecutive-state precision certification for frictional chains."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError
from .persistent_frictional_chain import step_frictional_chain

def certified_chain_step(masses,velocities,tangent_positions,gaps,forces,friction,timestep,tolerance_ladder=(1e-8,1e-10,1e-12,1e-14),state_tolerance=2e-10,max_iterations=100000):
 ladder=tuple(float(x)for x in tolerance_ladder)
 if len(ladder)<2 or any(not np.isfinite(x)or x<=0 for x in ladder)or any(ladder[i+1]>=ladder[i]for i in range(len(ladder)-1))or not np.isfinite(state_tolerance)or state_tolerance<=0:raise ContractValidationError("adaptive precision policy differs")
 previous=None;trace=[];terms=0;authority={"runtime_active":False,"command_executed":False,"hardware_approved":False}
 for tolerance in ladder:
  result=step_frictional_chain(masses,velocities,tangent_positions,gaps,forces,friction,timestep,tolerance,max_iterations);level_terms=result["contact"]["matrix_terms"];terms+=level_terms;record={"tolerance":tolerance,"status":result["status"],"matrix_terms":level_terms,"state_difference":None,"constraint_residual":None};trace.append(record)
  if result["status"]!="accepted_frictional_transition":previous=None;continue
  residual=max(result["gap_violation"],result["gap_complementarity_residual"],result["momentum_balance_residual"],result["contact"]["fixed_point_residual"],result["contact"]["normal_complementarity_residual"],result["contact"]["friction_bound_violation"]);record["constraint_residual"]=residual
  if previous is not None:
   state=result["next_state"];old=previous["next_state"];difference=max(float(np.max(np.abs(state["velocities"]-old["velocities"]))),float(np.max(np.abs(state["tangent_positions"]-old["tangent_positions"]))),float(np.max(np.abs(state["gaps"]-old["gaps"]))),float(np.max(np.abs(result["contact"]["impulses"]-previous["contact"]["impulses"]))));record["state_difference"]=difference
   if difference<=state_tolerance and residual<=state_tolerance:return{"schema_version":"worldmodel-certified-frictional-chain/1.0","status":"accepted_certified_transition","next_state":state,"transition":result,"selected_tolerance":tolerance,"state_difference":difference,"constraint_residual":residual,"precision_levels":len(trace),"cumulative_matrix_terms":terms,"precision_trace":trace,"authority":authority}
  previous=result
 return{"schema_version":"worldmodel-certified-frictional-chain/1.0","status":"abstained_precision_uncertified","next_state":None,"transition":None,"selected_tolerance":None,"state_difference":None,"constraint_residual":None,"precision_levels":len(trace),"cumulative_matrix_terms":terms,"precision_trace":trace,"authority":authority}
def certified_chain_rollout(masses,initial_velocities,initial_positions,initial_gaps,force_sequence,friction,timestep,**policy):
 sequence=np.asarray(force_sequence,float);velocity=np.asarray(initial_velocities,float).copy();position=np.asarray(initial_positions,float).copy();gaps=np.asarray(initial_gaps,float).copy();transitions=[];terms=0
 if sequence.ndim!=3 or len(sequence)==0:raise ContractValidationError("certified rollout force sequence differs")
 for force in sequence:
  result=certified_chain_step(masses,velocity,position,gaps,force,friction,timestep,**policy);terms+=result["cumulative_matrix_terms"]
  if result["status"]!="accepted_certified_transition":return{"status":"abstained_certified_rollout","states":None,"transitions":transitions+[result],"cumulative_matrix_terms":terms,"authority":result["authority"]}
  transitions.append(result);velocity=result["next_state"]["velocities"];position=result["next_state"]["tangent_positions"];gaps=result["next_state"]["gaps"]
 return{"status":"accepted_certified_rollout","states":{"velocities":velocity,"tangent_positions":position,"gaps":gaps},"transitions":transitions,"cumulative_matrix_terms":terms,"authority":{"runtime_active":False,"command_executed":False,"hardware_approved":False}}
__all__=["certified_chain_step","certified_chain_rollout"]
