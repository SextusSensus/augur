"""Sparse convex frictional contact impulses over planar Coulomb wedges."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError
from .sparse_graph_contact_solver import csr_product

def project_coulomb_wedge(pair,mu):
 x=np.asarray(pair,float)
 if x.shape!=(2,)or not np.isfinite(x).all()or not np.isfinite(mu)or mu<0:raise ContractValidationError("Coulomb wedge input differs")
 n,t=float(x[0]),float(x[1]);a=abs(t)
 if n>=0 and a<=mu*n:return x.copy()
 if n+mu*a<=0:return np.zeros(2)
 coefficient=(n+mu*a)/(1+mu*mu);return np.array([coefficient,np.sign(t)*mu*coefficient])
def project_product_cones(vector,friction):
 x=np.asarray(vector,float);mu=np.asarray(friction,float)
 if x.shape!=(2*len(mu),)or not np.isfinite(x).all()or not np.isfinite(mu).all()or np.any(mu<0):raise ContractValidationError("product cone input differs")
 out=np.empty_like(x)
 for i,value in enumerate(mu):out[2*i:2*i+2]=project_coulomb_wedge(x[2*i:2*i+2],value)
 return out
def _validated_dense(row_ptr,column_indices,values,n):
 r=np.asarray(row_ptr,int);c=np.asarray(column_indices,int);v=np.asarray(values,float)
 if r.shape!=(n+1,)or r[0]!=0 or r[-1]!=len(c)or len(c)!=len(v)or not np.isfinite(v).all():raise ContractValidationError("frictional CSR differs")
 dense=np.zeros((n,n))
 for i in range(n):
  cols=c[r[i]:r[i+1]]
  if np.any(cols<0)or np.any(cols>=n)or len(set(cols.tolist()))!=len(cols):raise ContractValidationError("frictional CSR columns differ")
  dense[i,cols]=v[r[i]:r[i+1]]
 if not np.allclose(dense,dense.T,rtol=0,atol=1e-12):raise ContractValidationError("frictional operator is not symmetric")
 try:np.linalg.cholesky(dense)
 except np.linalg.LinAlgError as error:raise ContractValidationError("frictional operator is not positive definite")from error
 return r,c,v,dense
def solve_frictional_cones(row_ptr,column_indices,values,demand,friction,tolerance=1e-9,max_iterations=100000,initial=None):
 d=np.asarray(demand,float);mu=np.asarray(friction,float);n=len(d)
 if n==0 or n%2 or mu.shape!=(n//2,)or not np.isfinite(d).all()or not np.isfinite(mu).all()or np.any(mu<0)or tolerance<=0 or isinstance(max_iterations,bool)or not isinstance(max_iterations,int)or max_iterations<=0:raise ContractValidationError("frictional solver policy differs")
 r,c,v,dense=_validated_dense(row_ptr,column_indices,values,n);row_bound=max(float(np.sum(np.abs(dense[i])))for i in range(n));step=.9/row_bound
 x=np.zeros(n)if initial is None else np.asarray(initial,float).copy()
 if x.shape!=(n,)or not np.isfinite(x).all()or not np.array_equal(project_product_cones(x,mu),x):raise ContractValidationError("frictional initial state differs")
 converged=False;residual=float("inf")
 for iteration in range(1,max_iterations+1):
  gradient=csr_product(r,c,v,x)-d;updated=project_product_cones(x-step*gradient,mu);residual=float(np.max(np.abs(x-updated))/step);x=updated
  if residual<=tolerance:converged=True;break
 terms=iteration*len(v);authority={"runtime_active":False,"command_executed":False,"hardware_approved":False}
 if not converged:return{"schema_version":"worldmodel-frictional-cone-contact/1.0","status":"abstained_iteration_budget","impulses":None,"normal_impulses":None,"tangential_impulses":None,"iterations":iteration,"matrix_terms":terms,"projected_gradient_residual":residual,"authority":authority}
 gradient=csr_product(r,c,v,x)-d;objective=.5*float(x@csr_product(r,c,v,x))-float(d@x);cone_violation=max([max(0.,-x[2*i],abs(x[2*i+1])-mu[i]*x[2*i])for i in range(len(mu))],default=0.)
 return{"schema_version":"worldmodel-frictional-cone-contact/1.0","status":"converged_frictional_contact","impulses":x,"normal_impulses":x[0::2].copy(),"tangential_impulses":x[1::2].copy(),"iterations":iteration,"matrix_terms":terms,"nonzeros":len(v),"step_size":step,"projected_gradient_residual":residual,"cone_violation":float(cone_violation),"objective":objective,"gradient":gradient,"authority":authority}
__all__=["project_coulomb_wedge","project_product_cones","solve_frictional_cones"]
