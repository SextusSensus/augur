"""Consecutive-solution numerical certificates for coupled Coulomb contact."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError
from .multicontact_coulomb import solve_multicontact_coulomb
from .sparse_graph_contact_solver import dense_to_csr

def _policy(tolerance_ladder,iteration_ladder,state_tolerance):
 ts=tuple(float(x)for x in tolerance_ladder);bs=tuple(iteration_ladder)
 if len(ts)<2 or len(ts)!=len(bs)or any(not np.isfinite(x)or x<=0 for x in ts)or any(ts[i+1]>=ts[i]for i in range(len(ts)-1))or any(isinstance(x,bool)or not isinstance(x,int)or x<=0 for x in bs)or any(bs[i+1]<=bs[i]for i in range(len(bs)-1))or not np.isfinite(state_tolerance)or state_tolerance<=0:raise ContractValidationError("adaptive multicontact policy differs")
 return ts,bs
def certified_multicontact_point(operator,demand,friction,tolerance_ladder=(1e-8,1e-10,1e-12),iteration_ladder=(1000,20000,400000),state_tolerance=2e-10):
 a=np.asarray(operator,float);d=np.asarray(demand,float);mu=np.asarray(friction,float);ts,bs=_policy(tolerance_ladder,iteration_ladder,state_tolerance)
 if a.ndim!=2 or a.shape[0]!=a.shape[1]or d.shape!=(len(a),)or mu.shape!=(len(a)//2,):raise ContractValidationError("adaptive multicontact inputs differ")
 r,c,v=dense_to_csr(a);previous=None;trace=[];terms=0;authority={"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
 for tolerance,budget in zip(ts,bs):
  result=solve_multicontact_coulomb(r,c,v,d,mu,tolerance,budget);terms+=result["matrix_terms"];record={"tolerance":tolerance,"iteration_budget":budget,"status":result["status"],"matrix_terms":result["matrix_terms"],"state_difference":None,"constraint_residual":None};trace.append(record)
  if result["status"]!="converged_multicontact_coulomb":continue
  residual=max(result["fixed_point_residual"],result["normal_velocity_violation"],result["normal_complementarity_residual"],result["friction_bound_violation"]);record["constraint_residual"]=residual
  if previous is not None:
   difference=float(np.max(np.abs(result["impulses"]-previous["impulses"])));record["state_difference"]=difference
   if difference<=state_tolerance and residual<=state_tolerance:
    radius=state_tolerance;return{"schema_version":"worldmodel-certified-multicontact/1.0","status":"accepted_certified_impulse","impulses":result["impulses"],"certificate_radius":radius,"state_difference":difference,"constraint_residual":residual,"selected_tolerance":tolerance,"selected_iteration_budget":budget,"precision_trace":trace,"cumulative_matrix_terms":terms,"authority":authority}
  previous=result
 return{"schema_version":"worldmodel-certified-multicontact/1.0","status":"abstained_precision_uncertified","impulses":None,"certificate_radius":None,"state_difference":None,"constraint_residual":None,"selected_tolerance":None,"selected_iteration_budget":None,"precision_trace":trace,"cumulative_matrix_terms":terms,"authority":authority}
def certified_finite_hypothesis_hull(operator,demands,frictions,**policy):
 ds=np.asarray(demands,float);mus=np.asarray(frictions,float)
 if ds.ndim!=2 or mus.ndim!=2 or len(ds)==0 or len(ds)!=len(mus):raise ContractValidationError("certified hypothesis inputs differ")
 results=[];terms=0
 for d,mu in zip(ds,mus):
  result=certified_multicontact_point(operator,d,mu,**policy);terms+=result["cumulative_matrix_terms"]
  if result["status"]!="accepted_certified_impulse":return{"schema_version":"worldmodel-certified-finite-multicontact/1.0","status":"abstained_hypothesis_uncertified","impulse_hull":None,"hypotheses":None,"cumulative_matrix_terms":terms,"continuous_box_certified":False,"authority":result["authority"]}
  results.append(result)
 values=np.asarray([x["impulses"]for x in results]);radius=max(x["certificate_radius"]for x in results);hull=np.stack((values.min(0)-radius,values.max(0)+radius),1)
 return{"schema_version":"worldmodel-certified-finite-multicontact/1.0","status":"accepted_certified_finite_hull","impulse_hull":hull,"hypotheses":results,"certificate_radius":radius,"cumulative_matrix_terms":terms,"continuous_box_certified":False,"authority":{"runtime_active":False,"hardware_approved":False,"execution_authorized":False}}
__all__=["certified_multicontact_point","certified_finite_hypothesis_hull"]
