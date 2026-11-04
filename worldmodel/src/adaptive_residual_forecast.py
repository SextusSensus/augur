"""Cumulative checkpointed residual forecasting for sparse contact solves."""
from __future__ import annotations
import math
import numpy as np
from .condition_supported_forecast import condition_signature
from .contracts import ContractValidationError
from .deadline_contact_solver import solve_with_term_budget
from .regime_conditional_forecast import REGIMES,dispatch_regime
from .residual_progress_forecast import raw_sweep_forecast
from .sparse_graph_contact_solver import csr_product

def adaptive_pilot_trace(row_ptr,column_indices,values,b,checkpoints,omega,tolerance=1e-10):
 r=np.asarray(row_ptr,int);c=np.asarray(column_indices,int);v=np.asarray(values,float);rhs=np.asarray(b,float);n=len(rhs);points=tuple(checkpoints)
 condition_signature(r,c,v)
 if not points or any(isinstance(x,bool)or not isinstance(x,int)or x<2 for x in points)or tuple(sorted(set(points)))!=points or not 0<omega<2 or tolerance<=0:raise ContractValidationError("adaptive pilot policy differs")
 diagonal=np.zeros(n)
 for i in range(n):
  hits=np.flatnonzero(c[r[i]:r[i+1]]==i);diagonal[i]=v[r[i]+hits[0]]
 x=np.zeros(n);residuals=[];point_set=set(points)
 for sweep in range(1,points[-1]+1):
  for i in range(n):
   start,end=r[i],r[i+1];sigma=float(v[start:end]@x[c[start:end]])-diagonal[i]*x[i];gs=(rhs[i]-sigma)/diagonal[i];x[i]=max(0.,x[i]+omega*(gs-x[i]))
  w=csr_product(r,c,v,x)-rhs;residual=float(np.max(np.abs(x-np.maximum(0.,x-w/diagonal))));residuals.append(residual)
  if residual<=tolerance:return{"status":"converged_during_pilot","initial":x,"residuals":residuals,"selected_sweeps":sweep,"raw_forecast_sweeps":sweep}
  if sweep in point_set:
   raw=raw_sweep_forecast(residuals,tolerance)
   if not math.isinf(raw):return{"status":"finite_progress_forecast","initial":x,"residuals":residuals,"selected_sweeps":sweep,"raw_forecast_sweeps":raw}
 return{"status":"unresolved_progress","initial":None,"residuals":residuals,"selected_sweeps":points[-1],"raw_forecast_sweeps":None}
def solve_with_adaptive_forecast(row_ptr,column_indices,values,b,term_budget,checkpoints,omega,policy,tolerance=1e-10):
 signature=condition_signature(row_ptr,column_indices,values);regime=dispatch_regime(signature,policy);nnz=len(values);authority={"runtime_active":False,"command_executed":False,"hardware_approved":False}
 base={"schema_version":"worldmodel-adaptive-contact-forecast/1.0","condition_signature":signature,"forecast_regime":regime,"term_budget":term_budget,"authority":authority}
 if regime is None:return{"status":"abstained_unsupported_condition","impulses":None,"dual":None,"terms_used":0,**base}
 factors=policy.get("safety_factors",{})
 if set(factors)!=set(REGIMES)or any(not np.isfinite(x)or x<0 for x in factors.values()):raise ContractValidationError("adaptive regime factors differ")
 if isinstance(term_budget,bool)or not isinstance(term_budget,int)or term_budget<=0:raise ContractValidationError("adaptive term budget differs")
 allowed=tuple(x for x in checkpoints if x*nnz<term_budget)
 if not allowed:raise ContractValidationError("adaptive budget cannot execute first checkpoint")
 pilot=adaptive_pilot_trace(row_ptr,column_indices,values,b,allowed,omega,tolerance);pilot_terms=pilot["selected_sweeps"]*nnz;common={"pilot_status":pilot["status"],"pilot_sweeps":pilot["selected_sweeps"],"pilot_terms":pilot_terms,"raw_forecast_sweeps":pilot["raw_forecast_sweeps"]}
 if pilot["status"]=="unresolved_progress":return{"status":"abstained_unresolved_progress","impulses":None,"dual":None,"terms_used":pilot_terms,**common,**base}
 raw=pilot["raw_forecast_sweeps"];forecast=pilot["selected_sweeps"]+math.ceil(factors[regime]*max(0,raw-pilot["selected_sweeps"]));forecast_terms=forecast*nnz;common.update({"safe_forecast_sweeps":forecast,"safe_forecast_terms":forecast_terms})
 if forecast_terms>term_budget:return{"status":"abstained_predicted_budget","impulses":None,"dual":None,"terms_used":pilot_terms,**common,**base}
 continuation=solve_with_term_budget(row_ptr,column_indices,values,b,term_budget-pilot_terms,tolerance,omega,pilot["initial"])
 if continuation["status"]!="converged_contact_solution":return{"status":"abstained_solver_budget","impulses":None,"dual":None,"terms_used":pilot_terms+continuation["terms_used"],**common,**base}
 return{"status":"converged_contact_solution","impulses":continuation["impulses"],"dual":continuation["dual"],"terms_used":pilot_terms+continuation["terms_used"],"projected_residual":continuation["projected_residual"],"primal_violation":continuation["primal_violation"],"dual_violation":continuation["dual_violation"],"complementarity_residual":continuation["complementarity_residual"],**common,**base}
__all__=["adaptive_pilot_trace","solve_with_adaptive_forecast"]
