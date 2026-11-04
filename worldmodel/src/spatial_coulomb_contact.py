"""Normal-first 3D point contact with a circular two-tangent Coulomb disk."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError
def solve_spatial_coulomb_contact(effective_operator,demand,friction,coupling_tolerance=1e-12,kkt_tolerance=1e-12):
 a=np.asarray(effective_operator,float);d=np.asarray(demand,float);authority={"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
 if a.shape!=(3,3)or d.shape!=(3,)or not np.isfinite(a).all()or not np.isfinite(d).all()or not np.isfinite(friction)or friction<0 or not np.allclose(a,a.T,rtol=0,atol=1e-12)or coupling_tolerance<0 or kkt_tolerance<=0:raise ContractValidationError("spatial Coulomb inputs differ")
 try:np.linalg.cholesky(a)
 except np.linalg.LinAlgError as error:raise ContractValidationError("spatial Coulomb operator is not SPD")from error
 if max(np.max(np.abs(a[0,1:])),np.max(np.abs(a[1:,0])))>coupling_tolerance:raise ContractValidationError("normal tangent coupling unsupported")
 ln=max(0.,d[0]/a[0,0]);lt=np.zeros(2);alpha=0.;mode="separate"if ln==0 else"stick"
 if ln>0:
  radius=friction*ln;b=d[1:];free=np.linalg.solve(a[1:,1:],b)
  if radius==0:lt[:]=0;mode="zero_friction"
  elif np.linalg.norm(free)<=radius+kkt_tolerance:lt=free;mode="stick"
  else:
   lo=0.;hi=1.
   while np.linalg.norm(np.linalg.solve(a[1:,1:]+hi*np.eye(2),b))>radius:hi*=2
   for _ in range(100):
    alpha=(lo+hi)/2;trial=np.linalg.solve(a[1:,1:]+alpha*np.eye(2),b)
    if np.linalg.norm(trial)>radius:lo=alpha
    else:hi=alpha
   alpha=hi;lt=np.linalg.solve(a[1:,1:]+alpha*np.eye(2),b);mode="slip"
 impulse=np.r_[ln,lt];w=a@impulse-d;objective=.5*float(impulse@a@impulse)-float(d@impulse);kkt=float(np.linalg.norm((a[1:,1:]+alpha*np.eye(2))@lt-d[1:]));return{"schema_version":"worldmodel-spatial-coulomb-contact/1.0","status":"accepted_spatial_contact","mode":mode,"impulse":impulse,"normal_impulse":ln,"tangential_impulse":lt,"contact_velocity":w,"friction_radius":friction*ln,"kkt_multiplier":alpha,"kkt_residual":kkt,"objective":objective,"authority":authority}
__all__=["solve_spatial_coulomb_contact"]
