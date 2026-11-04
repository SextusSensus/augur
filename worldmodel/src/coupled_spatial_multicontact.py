"""Contact-wise best-response iteration for coupled spatial Coulomb contacts."""
from __future__ import annotations
import numpy as np
from .conditional_spatial_kkt import certify_spatial_contact_optimality
from .contracts import ContractValidationError
def solve_coupled_spatial_contacts(operator,demand,friction,tolerance=1e-9,max_iterations=100000,initial=None):
 a=np.asarray(operator,float);d=np.asarray(demand,float);mu=np.asarray(friction,float);n=len(mu);authority={"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
 if n==0 or a.shape!=(3*n,3*n)or d.shape!=(3*n,)or not np.isfinite(a).all()or not np.isfinite(d).all()or not np.isfinite(mu).all()or np.any(mu<0)or tolerance<=0 or isinstance(max_iterations,bool)or not isinstance(max_iterations,int)or max_iterations<=0 or not np.allclose(a,a.T,rtol=0,atol=1e-12):raise ContractValidationError("coupled spatial inputs differ")
 try:np.linalg.cholesky(a)
 except np.linalg.LinAlgError as error:raise ContractValidationError("coupled spatial operator is not SPD")from error
 for i in range(n):
  block=a[3*i:3*i+3,3*i:3*i+3]
  if max(abs(block[0,1]),abs(block[0,2]),abs(block[1,0]),abs(block[2,0]))>1e-12:raise ContractValidationError("local normal tangent coupling unsupported")
 x=np.zeros(3*n)if initial is None else np.asarray(initial,float).copy()
 if x.shape!=(3*n,)or not np.isfinite(x).all():raise ContractValidationError("coupled spatial initial state differs")
 converged=False;certificates=[];residual=np.inf
 for iteration in range(1,max_iterations+1):
  for i in range(n):
   sl=slice(3*i,3*i+3);effective=d[sl]-(a[sl]@x-a[sl,sl]@x[sl]);local=certify_spatial_contact_optimality(a[sl,sl],effective,mu[i]);x[sl]=local["contact"]["impulse"]
  proposals=[];certificates=[]
  for i in range(n):
   sl=slice(3*i,3*i+3);effective=d[sl]-(a[sl]@x-a[sl,sl]@x[sl]);local=certify_spatial_contact_optimality(a[sl,sl],effective,mu[i]);proposals.append(local["contact"]["impulse"]);certificates.append(local)
  residual=float(np.max(np.abs(np.concatenate(proposals)-x)))
  if residual<=tolerance:converged=True;break
 if not converged:return{"schema_version":"worldmodel-coupled-spatial-multicontact/1.0","status":"abstained_iteration_budget","impulses":None,"iterations":iteration,"best_response_residual":residual,"authority":authority}
 w=a@x-d;objective=.5*float(x@a@x)-float(d@x);return{"schema_version":"worldmodel-coupled-spatial-multicontact/1.0","status":"accepted_coupled_spatial_contacts","impulses":x,"contact_velocity":w,"contacts":certificates,"modes":tuple(c["contact"]["mode"]for c in certificates),"iterations":iteration,"best_response_residual":residual,"objective":objective,"best_response_evaluations":iteration*n+n,"authority":authority}
__all__=["solve_coupled_spatial_contacts"]
