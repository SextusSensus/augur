"""Causal semi-implicit transition for Euclidean generalized mechanical state."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError

def _authority():return{"runtime_active":False,"hardware_approved":False,"execution_authorized":False}

def initialize_generalized_state(position,velocity):
 q=np.asarray(position,float);v=np.asarray(velocity,float)
 if q.ndim!=1 or q.size==0 or v.shape!=q.shape or not np.isfinite(q).all()or not np.isfinite(v).all():raise ContractValidationError("generalized initial state differs")
 return{"schema_version":"worldmodel-generalized-state/1.0","status":"initialized_generalized_state","step":0,"time":0.,"position":q.copy(),"velocity":v.copy(),"kinetic_energy":None,"authority":_authority()}

def advance_generalized_state(previous,inertia,generalized_force,contact_jacobian,contact_impulse,dt):
 if not isinstance(previous,dict)or previous.get("schema_version")!="worldmodel-generalized-state/1.0"or not isinstance(previous.get("step"),int)or previous["step"]<0 or not np.isfinite(previous.get("time",np.nan)):raise ContractValidationError("previous generalized state differs")
 q=np.asarray(previous.get("position"),float);v=np.asarray(previous.get("velocity"),float);h=np.asarray(inertia,float);tau=np.asarray(generalized_force,float);j=np.asarray(contact_jacobian,float);lam=np.asarray(contact_impulse,float)
 n=q.size
 if q.ndim!=1 or n==0 or v.shape!=(n,)or h.shape!=(n,n)or tau.shape!=(n,)or j.ndim!=2 or j.shape[1]!=n or lam.shape!=(j.shape[0],)or not all(np.isfinite(x).all()for x in(q,v,h,tau,j,lam))or not np.isfinite(dt)or dt<=0 or not np.allclose(h,h.T,rtol=0,atol=1e-12):raise ContractValidationError("generalized transition inputs differ")
 try:chol=np.linalg.cholesky(h)
 except np.linalg.LinAlgError as error:raise ContractValidationError("generalized inertia is not SPD")from error
 momentum=dt*tau+j.T@lam;delta_v=np.linalg.solve(chol.T,np.linalg.solve(chol,momentum));vn=v+delta_v;qn=q+dt*vn;t0=.5*float(v@h@v);t1=.5*float(vn@h@vn);work=float(v@momentum+.5*momentum@delta_v);residual=float(abs((t1-t0)-work))
 return{"schema_version":"worldmodel-generalized-state/1.0","status":"advanced_generalized_state","step":previous["step"]+1,"time":float(previous["time"]+dt),"position":qn,"velocity":vn,"kinetic_energy":t1,"transition":{"dt":float(dt),"generalized_force":tau.copy(),"contact_impulse":lam.copy(),"momentum_increment":momentum,"velocity_increment":delta_v,"kinetic_energy_before":t0,"kinetic_energy_after":t1,"discrete_work":work,"energy_identity_residual":residual},"authority":_authority()}

__all__=["initialize_generalized_state","advance_generalized_state"]
