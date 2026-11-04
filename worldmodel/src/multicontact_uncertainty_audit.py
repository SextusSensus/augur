"""Finite-scenario hulls and fail-closed continuous-box diagnostics."""
from __future__ import annotations
import itertools
import numpy as np
from .contracts import ContractValidationError
from .multicontact_coulomb import solve_multicontact_coulomb
from .sparse_graph_contact_solver import dense_to_csr

def _operator(value):
 a=np.asarray(value,float)
 if a.ndim!=2 or a.shape[0]!=a.shape[1]or a.shape[0]==0 or a.shape[0]%2 or not np.isfinite(a).all()or not np.allclose(a,a.T,rtol=0,atol=1e-12):raise ContractValidationError("uncertainty operator differs")
 try:np.linalg.cholesky(a)
 except np.linalg.LinAlgError as error:raise ContractValidationError("uncertainty operator is not positive definite")from error
 return a
def _solve(a,d,mu,tolerance,max_iterations):
 r,c,v=dense_to_csr(a);result=solve_multicontact_coulomb(r,c,v,d,mu,tolerance,max_iterations)
 return result
def finite_hypothesis_hull(operator,demands,frictions,tolerance=1e-10,max_iterations=200000):
 a=_operator(operator);ds=np.asarray(demands,float);mus=np.asarray(frictions,float);contacts=len(a)//2
 if ds.ndim!=2 or ds.shape[1]!=len(a)or mus.shape!=(len(ds),contacts)or len(ds)==0 or not np.isfinite(ds).all()or not np.isfinite(mus).all()or np.any(mus<0):raise ContractValidationError("finite uncertainty hypotheses differ")
 states=[];terms=0
 for d,mu in zip(ds,mus):
  result=_solve(a,d,mu,tolerance,max_iterations);terms+=result["matrix_terms"]
  if result["status"]!="converged_multicontact_coulomb":return{"schema_version":"worldmodel-multicontact-uncertainty/1.0","status":"abstained_hypothesis_solve","impulse_hull":None,"authority":{"runtime_active":False,"hardware_approved":False,"execution_authorized":False}}
  states.append(result["impulses"])
 states=np.asarray(states);return{"schema_version":"worldmodel-multicontact-uncertainty/1.0","status":"certified_finite_hypothesis_hull","impulse_hull":np.stack((states.min(0),states.max(0)),axis=1),"hypothesis_count":len(states),"matrix_terms":terms,"continuous_box_certified":False,"authority":{"runtime_active":False,"hardware_approved":False,"execution_authorized":False}}
def continuous_box_corner_diagnostic(operator,demand_intervals,friction_intervals,scenario_budget=4096,tolerance=1e-10,max_iterations=200000):
 a=_operator(operator);di=np.asarray(demand_intervals,float);mui=np.asarray(friction_intervals,float);contacts=len(a)//2
 if di.shape!=(len(a),2)or mui.shape!=(contacts,2)or not np.isfinite(di).all()or not np.isfinite(mui).all()or np.any(di[:,1]<di[:,0])or np.any(mui[:,1]<mui[:,0])or np.any(mui<0)or isinstance(scenario_budget,bool)or not isinstance(scenario_budget,int)or scenario_budget<=0:raise ContractValidationError("continuous uncertainty box differs")
 endpoints=[np.unique(x)for x in np.vstack((di,mui))];count=int(np.prod([len(x)for x in endpoints]))
 authority={"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
 if count>scenario_budget:return{"schema_version":"worldmodel-multicontact-uncertainty/1.0","status":"abstained_scenario_budget","impulse_hull":None,"corner_count":count,"continuous_box_certified":False,"authority":authority}
 ds=[];mus=[]
 for values in itertools.product(*endpoints):ds.append(values[:len(a)]);mus.append(values[len(a):])
 finite=finite_hypothesis_hull(a,np.asarray(ds),np.asarray(mus),tolerance,max_iterations)
 if finite["status"]!="certified_finite_hypothesis_hull":return finite
 return{"schema_version":"worldmodel-multicontact-uncertainty/1.0","status":"diagnostic_uncertified_continuous_box","impulse_hull":finite["impulse_hull"],"corner_count":count,"continuous_box_certified":False,"authority":authority}
__all__=["finite_hypothesis_hull","continuous_box_corner_diagnostic"]
