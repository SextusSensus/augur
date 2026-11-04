"""Bounded active-set Coulomb solver and adaptive small-system fallback."""
from __future__ import annotations
import itertools
import numpy as np
from .adaptive_multicontact_precision import certified_multicontact_point
from .contracts import ContractValidationError
MODES=("separate","stick","positive_slip","negative_slip")

def solve_active_set_multicontact(operator,demand,friction,mode_budget=256,feasibility_tolerance=2e-9):
 a=np.asarray(operator,float);d=np.asarray(demand,float);mu=np.asarray(friction,float);authority={"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
 if a.ndim!=2 or a.shape[0]!=a.shape[1]or len(a)==0 or len(a)%2 or d.shape!=(len(a),)or mu.shape!=(len(a)//2,)or not np.isfinite(a).all()or not np.isfinite(d).all()or not np.isfinite(mu).all()or np.any(mu<0)or not np.allclose(a,a.T,rtol=0,atol=1e-12)or isinstance(mode_budget,bool)or not isinstance(mode_budget,int)or mode_budget<=0 or feasibility_tolerance<=0:raise ContractValidationError("active-set multicontact inputs differ")
 try:np.linalg.cholesky(a)
 except np.linalg.LinAlgError as error:raise ContractValidationError("active-set operator is not positive definite")from error
 contacts=len(mu);total=4**contacts
 if total>mode_budget:return{"schema_version":"worldmodel-active-set-multicontact/1.0","status":"abstained_mode_budget","impulses":None,"selected_modes":None,"modes_evaluated":0,"required_modes":total,"authority":authority}
 candidates=[]
 for modes in itertools.product(MODES,repeat=contacts):
  matrix=np.zeros_like(a);rhs=np.zeros(len(d));row=0
  for i,mode in enumerate(modes):
   ni=2*i;ti=ni+1
   if mode=="separate":matrix[row,ni]=1;row+=1;matrix[row,ti]=1;row+=1
   elif mode=="stick":matrix[row]=a[ni];rhs[row]=d[ni];row+=1;matrix[row]=a[ti];rhs[row]=d[ti];row+=1
   else:matrix[row]=a[ni];rhs[row]=d[ni];row+=1;matrix[row,ti]=1;matrix[row,ni]=-mu[i]if mode=="positive_slip"else mu[i];row+=1
  try:x=np.linalg.solve(matrix,rhs)
  except np.linalg.LinAlgError:continue
  w=a@x-d;violations=[]
  for i,mode in enumerate(modes):
   ni=2*i;ti=ni+1;violations.extend((max(0.,-x[ni]),max(0.,-w[ni]),abs(x[ni]*w[ni]),max(0.,abs(x[ti])-mu[i]*x[ni])))
   if mode=="separate":violations.extend((abs(x[ni]),abs(x[ti])))
   elif mode=="stick":violations.extend((abs(w[ni]),abs(w[ti])))
   elif mode=="positive_slip":violations.extend((abs(w[ni]),max(0.,w[ti]),abs(x[ti]-mu[i]*x[ni])))
   else:violations.extend((abs(w[ni]),max(0.,-w[ti]),abs(x[ti]+mu[i]*x[ni])))
  residual=float(max(violations,default=0.))
  if residual<=feasibility_tolerance:candidates.append((.5*float(x@a@x)-float(d@x),modes,x,w,residual))
 if not candidates:return{"schema_version":"worldmodel-active-set-multicontact/1.0","status":"abstained_no_feasible_mode","impulses":None,"selected_modes":None,"modes_evaluated":total,"required_modes":total,"authority":authority}
 objective,modes,x,w,residual=min(candidates,key=lambda z:(z[0],z[1]));return{"schema_version":"worldmodel-active-set-multicontact/1.0","status":"accepted_active_set_impulse","impulses":x,"contact_velocity":w,"selected_modes":modes,"modes_evaluated":total,"required_modes":total,"feasible_candidates":len(candidates),"feasibility_residual":residual,"objective":objective,"authority":authority}

def certified_multicontact_with_fallback(operator,demand,friction,mode_budget=256,adaptive_policy=None,feasibility_tolerance=2e-9):
 policy={}if adaptive_policy is None else dict(adaptive_policy);primary=certified_multicontact_point(operator,demand,friction,**policy)
 if primary["status"]=="accepted_certified_impulse":return{"schema_version":"worldmodel-multicontact-dispatch/1.0","status":"accepted_primary_impulse","route":"adaptive_projected","impulses":primary["impulses"],"primary":primary,"fallback":None,"authority":primary["authority"]}
 fallback=solve_active_set_multicontact(operator,demand,friction,mode_budget,feasibility_tolerance)
 if fallback["status"]!="accepted_active_set_impulse":return{"schema_version":"worldmodel-multicontact-dispatch/1.0","status":"abstained_all_routes","route":None,"impulses":None,"primary":primary,"fallback":fallback,"authority":fallback["authority"]}
 return{"schema_version":"worldmodel-multicontact-dispatch/1.0","status":"accepted_fallback_impulse","route":"active_set","impulses":fallback["impulses"],"primary":primary,"fallback":fallback,"authority":fallback["authority"]}
__all__=["solve_active_set_multicontact","certified_multicontact_with_fallback"]
