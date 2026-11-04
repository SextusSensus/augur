"""Contact-wise projected Gauss-Seidel for planar Coulomb complementarity."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError
from .sparse_graph_contact_solver import csr_product

def _validate(row_ptr,column_indices,values,n):
 r=np.asarray(row_ptr,int);c=np.asarray(column_indices,int);v=np.asarray(values,float)
 if r.shape!=(n+1,)or r[0]!=0 or r[-1]!=len(c)or len(c)!=len(v)or not np.isfinite(v).all():raise ContractValidationError("multicontact CSR differs")
 dense=np.zeros((n,n));diagonal=np.zeros(n)
 for i in range(n):
  cols=c[r[i]:r[i+1]]
  if np.any(cols<0)or np.any(cols>=n)or len(set(cols.tolist()))!=len(cols):raise ContractValidationError("multicontact CSR columns differ")
  dense[i,cols]=v[r[i]:r[i+1]];hits=np.flatnonzero(cols==i)
  if len(hits)!=1:raise ContractValidationError("multicontact diagonal differs")
  diagonal[i]=v[r[i]+hits[0]]
 if not np.allclose(dense,dense.T,rtol=0,atol=1e-12):raise ContractValidationError("multicontact operator is not symmetric")
 try:np.linalg.cholesky(dense)
 except np.linalg.LinAlgError as error:raise ContractValidationError("multicontact operator is not positive definite")from error
 return r,c,v,dense,diagonal
def solve_multicontact_coulomb(row_ptr,column_indices,values,demand,friction,tolerance=1e-9,max_iterations=100000,initial=None):
 d=np.asarray(demand,float);mu=np.asarray(friction,float);n=len(d)
 if n==0 or n%2 or mu.shape!=(n//2,)or not np.isfinite(d).all()or not np.isfinite(mu).all()or np.any(mu<0)or tolerance<=0 or isinstance(max_iterations,bool)or not isinstance(max_iterations,int)or max_iterations<=0:raise ContractValidationError("multicontact policy differs")
 r,c,v,dense,diagonal=_validate(row_ptr,column_indices,values,n);x=np.zeros(n)if initial is None else np.asarray(initial,float).copy()
 if x.shape!=(n,)or not np.isfinite(x).all()or np.any(x[0::2]<0)or np.any(np.abs(x[1::2])-mu*x[0::2]>1e-12):raise ContractValidationError("multicontact initial state differs")
 converged=False
 for iteration in range(1,max_iterations+1):
  for contact in range(len(mu)):
   ni=2*contact;ti=ni+1;wn=float(v[r[ni]:r[ni+1]]@x[c[r[ni]:r[ni+1]]])-d[ni];x[ni]=max(0.,x[ni]-wn/diagonal[ni]);wt=float(v[r[ti]:r[ti+1]]@x[c[r[ti]:r[ti+1]]])-d[ti];bound=mu[contact]*x[ni];x[ti]=float(np.clip(x[ti]-wt/diagonal[ti],-bound,bound))
  w=csr_product(r,c,v,x)-d;normal=x[0::2];tangent=x[1::2];wn=w[0::2];wt=w[1::2];pn=np.max(np.abs(normal-np.maximum(0.,normal-wn/diagonal[0::2])));pt=np.max(np.abs(tangent-np.clip(tangent-wt/diagonal[1::2],-mu*normal,mu*normal)));residual=float(max(pn,pt))
  if residual<=tolerance and np.min(wn)>=-tolerance and np.max(np.abs(normal*wn))<=tolerance and np.max(np.maximum(0.,np.abs(tangent)-mu*normal))<=tolerance:converged=True;break
 terms=2*iteration*len(v);authority={"runtime_active":False,"command_executed":False,"hardware_approved":False}
 if not converged:return{"schema_version":"worldmodel-multicontact-coulomb/1.0","status":"abstained_iteration_budget","impulses":None,"normal_impulses":None,"tangential_impulses":None,"iterations":iteration,"matrix_terms":terms,"fixed_point_residual":residual,"authority":authority}
 objective=.5*float(x@csr_product(r,c,v,x))-float(d@x);return{"schema_version":"worldmodel-multicontact-coulomb/1.0","status":"converged_multicontact_coulomb","impulses":x,"normal_impulses":normal.copy(),"tangential_impulses":tangent.copy(),"contact_velocity":w,"iterations":iteration,"matrix_terms":terms,"nonzeros":len(v),"fixed_point_residual":residual,"normal_velocity_violation":max(0.,-float(np.min(wn))),"normal_complementarity_residual":float(np.max(np.abs(normal*wn))),"friction_bound_violation":float(np.max(np.maximum(0.,np.abs(tangent)-mu*normal))),"objective":objective,"authority":authority}
__all__=["solve_multicontact_coulomb"]
