"""Calibration-bounded residual forecast and early no-state contact abstention."""
from __future__ import annotations
import math
import numpy as np
from .contracts import ContractValidationError
from .deadline_contact_solver import solve_with_term_budget
from .sparse_graph_contact_solver import csr_product

def pilot_trace(row_ptr,column_indices,values,b,pilot_sweeps,omega):
 r=np.asarray(row_ptr,int);c=np.asarray(column_indices,int);v=np.asarray(values,float);rhs=np.asarray(b,float);n=len(rhs)
 if isinstance(pilot_sweeps,bool)or not isinstance(pilot_sweeps,int)or pilot_sweeps<2 or not 0<omega<2 or n==0 or r.shape!=(n+1,)or r[0]!=0 or r[-1]!=len(c)or len(c)!=len(v)or not np.isfinite(v).all()or not np.isfinite(rhs).all():raise ContractValidationError("forecast pilot inputs differ")
 diagonal=np.zeros(n)
 for i in range(n):
  hits=np.flatnonzero(c[r[i]:r[i+1]]==i)
  if len(hits)!=1:raise ContractValidationError("forecast diagonal differs")
  diagonal[i]=v[r[i]+hits[0]]
 if np.any(diagonal<=0):raise ContractValidationError("forecast diagonal is nonpositive")
 x=np.zeros(n);residuals=[]
 for _ in range(pilot_sweeps):
  for i in range(n):
   start,end=r[i],r[i+1];sigma=float(v[start:end]@x[c[start:end]])-diagonal[i]*x[i];gs=(rhs[i]-sigma)/diagonal[i];x[i]=max(0.,x[i]+omega*(gs-x[i]))
  w=csr_product(r,c,v,x)-rhs;residuals.append(float(np.max(np.abs(x-np.maximum(0.,x-w/diagonal)))))
 return x,residuals
def raw_sweep_forecast(residuals,tolerance):
 if tolerance<=0 or len(residuals)<2 or not np.isfinite(residuals).all()or np.any(np.asarray(residuals)<0):raise ContractValidationError("forecast residual policy differs")
 p=len(residuals);mid=p//2;r0=residuals[mid-1];r1=residuals[-1]
 if r1<=tolerance:return p
 if r0<=0 or r1<=0:return math.inf
 q=(r1/r0)**(1/(p-mid))
 if not 0<q<1:return math.inf
 return p+max(0,math.ceil(math.log(tolerance/r1)/math.log(q)))
def solve_with_early_forecast(row_ptr,column_indices,values,b,term_budget,pilot_sweeps,omega,safety_factor,tolerance=1e-10):
 if not np.isfinite(safety_factor)or safety_factor<1 or isinstance(term_budget,bool)or not isinstance(term_budget,int)or term_budget<=0 or tolerance<=0:raise ContractValidationError("forecast policy differs")
 nnz=len(values);pilot_terms=pilot_sweeps*nnz
 if pilot_terms>=term_budget:raise ContractValidationError("forecast pilot exhausts deadline")
 initial,residuals=pilot_trace(row_ptr,column_indices,values,b,pilot_sweeps,omega);raw=raw_sweep_forecast(residuals,tolerance);forecast_sweeps=math.inf if math.isinf(raw)else pilot_sweeps+math.ceil(safety_factor*max(0,raw-pilot_sweeps));forecast_terms=math.inf if math.isinf(forecast_sweeps)else forecast_sweeps*nnz
 authority={"runtime_active":False,"command_executed":False,"hardware_approved":False}
 base={"pilot_sweeps":pilot_sweeps,"pilot_terms":pilot_terms,"pilot_final_residual":residuals[-1],"raw_forecast_sweeps":None if math.isinf(raw)else raw,"safe_forecast_sweeps":None if math.isinf(forecast_sweeps)else forecast_sweeps,"safe_forecast_terms":None if math.isinf(forecast_terms)else forecast_terms,"term_budget":term_budget,"authority":authority}
 if forecast_terms>term_budget:return{"schema_version":"worldmodel-early-contact-forecast/1.0","status":"abstained_predicted_budget","impulses":None,"dual":None,"terms_used":pilot_terms,**base}
 continuation=solve_with_term_budget(row_ptr,column_indices,values,b,term_budget-pilot_terms,tolerance,omega,initial)
 if continuation["status"]!="converged_contact_solution":return{"schema_version":"worldmodel-early-contact-forecast/1.0","status":"abstained_solver_budget","impulses":None,"dual":None,"terms_used":pilot_terms+continuation["terms_used"],**base}
 return{"schema_version":"worldmodel-early-contact-forecast/1.0","status":"converged_contact_solution","impulses":continuation["impulses"],"dual":continuation["dual"],"terms_used":pilot_terms+continuation["terms_used"],"projected_residual":continuation["projected_residual"],"primal_violation":continuation["primal_violation"],"dual_violation":continuation["dual_violation"],"complementarity_residual":continuation["complementarity_residual"],**base}
__all__=["pilot_trace","raw_sweep_forecast","solve_with_early_forecast"]
