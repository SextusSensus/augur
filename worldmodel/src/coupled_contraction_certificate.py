"""Sufficient block-contraction certificate for coupled spatial contacts."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError

def certify_coupled_contact_contraction(operator,friction,margin=1e-12):
 a=np.asarray(operator,float);mu=np.asarray(friction,float);n=len(mu);authority={"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
 if n==0 or a.shape!=(3*n,3*n)or not np.isfinite(a).all()or not np.isfinite(mu).all()or np.any(mu<0)or not np.isfinite(margin)or margin<0 or not np.allclose(a,a.T,rtol=0,atol=1e-12):raise ContractValidationError("contraction certificate inputs differ")
 try:np.linalg.cholesky(a)
 except np.linalg.LinAlgError as error:raise ContractValidationError("contraction operator is not SPD")from error
 lipschitz=np.empty(n)
 for i in range(n):
  b=a[3*i:3*i+3,3*i:3*i+3]
  if max(abs(b[0,1]),abs(b[0,2]),abs(b[1,0]),abs(b[2,0]))>1e-12:raise ContractValidationError("local normal tangent coupling unsupported")
  eig=np.linalg.eigvalsh(b[1:,1:]);an=float(b[0,0]);m=float(eig[0]);mmax=float(eig[-1]);comparison=np.array([[1/an,0.],[mu[i]*np.sqrt(mmax/m)/an,1/m]])
  lipschitz[i]=np.linalg.norm(comparison,2)
 gains=np.zeros((n,n))
 for i in range(n):
  for j in range(n):
   if i!=j:gains[i,j]=lipschitz[i]*np.linalg.norm(a[3*i:3*i+3,3*j:3*j+3],2)
 row_sums=gains.sum(axis=1);q=float(row_sums.max());certified=bool(q+margin<1.)
 return{"schema_version":"worldmodel-coupled-contraction/1.0","status":"certified_unique_convergent_fixed_point"if certified else"not_certified_contraction","certified":certified,"contraction_factor_bound":q,"certificate_margin":float(1.-q),"local_lipschitz_bounds":lipschitz,"comparison_gains":gains,"row_sums":row_sums,"fixed_point":None,"claim_on_failure":"none"if not certified else"not_applicable","authority":authority}

__all__=["certify_coupled_contact_contraction"]
