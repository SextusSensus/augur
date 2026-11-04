"""Deterministic operation-budgeted sparse contact solve with safe abstention."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError
from .sparse_graph_contact_solver import csr_product

def solve_with_term_budget(row_ptr,column_indices,values,b,term_budget,tolerance=1e-10,omega=1.4,initial=None):
 r=np.asarray(row_ptr,int);c=np.asarray(column_indices,int);v=np.asarray(values,float);rhs=np.asarray(b,float);n=len(rhs)
 if r.shape!=(n+1,)or n==0 or r[0]!=0 or r[-1]!=len(c)or len(c)!=len(v)or isinstance(term_budget,bool)or not isinstance(term_budget,int)or term_budget<=0 or tolerance<=0 or not 0<omega<2:raise ContractValidationError("deadline solver policy or CSR differs")
 sweeps=term_budget//len(v)
 if sweeps<1:raise ContractValidationError("term budget cannot execute one sparse sweep")
 diagonal=np.zeros(n)
 for i in range(n):
  hits=np.flatnonzero(c[r[i]:r[i+1]]==i)
  if len(hits)!=1:raise ContractValidationError("deadline solver diagonal differs")
  diagonal[i]=v[r[i]+hits[0]]
 if np.any(diagonal<=0):raise ContractValidationError("deadline solver diagonal is nonpositive")
 x=np.zeros(n)if initial is None else np.asarray(initial,float).copy()
 if x.shape!=(n,)or np.any(x<0)or not np.isfinite(x).all():raise ContractValidationError("deadline solver initial state differs")
 converged=False
 for iteration in range(1,sweeps+1):
  for i in range(n):
   start,end=r[i],r[i+1];sigma=float(v[start:end]@x[c[start:end]])-diagonal[i]*x[i];gs=(rhs[i]-sigma)/diagonal[i];x[i]=max(0.,x[i]+omega*(gs-x[i]))
  w=csr_product(r,c,v,x)-rhs;projected=float(np.max(np.abs(x-np.maximum(0.,x-w/diagonal))))
  if projected<=tolerance:converged=True;break
 terms=iteration*len(v);authority={"runtime_active":False,"command_executed":False,"hardware_approved":False}
 if not converged:return{"schema_version":"worldmodel-budgeted-contact-solve/1.0","status":"abstained_solver_budget","impulses":None,"dual":None,"sweeps_used":iteration,"terms_used":terms,"term_budget":term_budget,"projected_residual":projected,"authority":authority}
 w=csr_product(r,c,v,x)-rhs
 return{"schema_version":"worldmodel-budgeted-contact-solve/1.0","status":"converged_contact_solution","impulses":x,"dual":w,"sweeps_used":iteration,"terms_used":terms,"term_budget":term_budget,"projected_residual":projected,"primal_violation":max(0.,-float(np.min(x))),"dual_violation":max(0.,-float(np.min(w))),"complementarity_residual":float(np.max(np.abs(x*w))),"authority":authority}
__all__=["solve_with_term_budget"]
