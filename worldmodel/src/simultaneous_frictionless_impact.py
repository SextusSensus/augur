"""Exact active-set simultaneous normal impact over a spatial body graph."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError
from .coupled_contact_dynamics import solve_lcp

def _authority():return{"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
def derive_simultaneous_frictionless_impulses(bodies,masses,body_inertias,contacts,mode_budget=256,tolerance=1e-10):
 if not isinstance(bodies,list)or len(bodies)==0 or not isinstance(contacts,list)or len(contacts)==0 or isinstance(mode_budget,bool)or not isinstance(mode_budget,int)or mode_budget<=0 or not np.isfinite(tolerance)or tolerance<=0:raise ContractValidationError("simultaneous impact population differs")
 n=len(bodies);m=len(contacts);mass=np.asarray(masses,float);inertia=np.asarray(body_inertias,float);authority=_authority()
 if mass.shape!=(n,)or inertia.shape!=(n,3,3)or not np.isfinite(mass).all()or np.any(mass<=0)or not np.isfinite(inertia).all():raise ContractValidationError("simultaneous impact physics differs")
 required=1<<m
 if required>mode_budget:return{"schema_version":"worldmodel-simultaneous-frictionless-impact/1.0","status":"abstained_mode_budget","contact_impulses":None,"body_velocity_after":None,"required_modes":required,"mode_budget":mode_budget,"authority":authority}
 q=np.zeros(6*n);minv=np.zeros((6*n,6*n));j=np.zeros((m,6*n));restitution=np.empty(m)
 for i,body in enumerate(bodies):
  try:p=np.asarray(body["pose"]["position"],float);r=np.asarray(body["pose"]["rotation"],float);v=np.asarray(body["linear_velocity_world"],float);w=np.asarray(body["angular_velocity_body"],float)
  except(KeyError,TypeError)as error:raise ContractValidationError("simultaneous body state differs")from error
  if any(x.shape!=(3,)or not np.isfinite(x).all()for x in(p,v,w))or r.shape!=(3,3)or not np.isfinite(r).all()or not np.allclose(inertia[i],inertia[i].T,rtol=0,atol=1e-12):raise ContractValidationError("simultaneous body values differ")
  try:inv=np.linalg.inv(inertia[i]);np.linalg.cholesky(inertia[i])
  except np.linalg.LinAlgError as error:raise ContractValidationError("simultaneous inertia is not SPD")from error
  q[6*i:6*i+3]=v;q[6*i+3:6*i+6]=w;minv[6*i:6*i+3,6*i:6*i+3]=np.eye(3)/mass[i];minv[6*i+3:6*i+6,6*i+3:6*i+6]=inv
 for k,x in enumerate(contacts):
  if not isinstance(x,dict)or isinstance(x.get("body_a"),bool)or isinstance(x.get("body_b"),bool)or not isinstance(x.get("body_a"),int)or not isinstance(x.get("body_b"),int):raise ContractValidationError("simultaneous contact differs")
  a=x["body_a"];b=x["body_b"];c=np.asarray(x.get("point_world"),float);normal=np.asarray(x.get("normal_b_to_a"),float);e=x.get("restitution")
  if a<0 or b<0 or a>=n or b>=n or a==b or c.shape!=(3,)or normal.shape!=(3,)or not np.isfinite(c).all()or not np.isfinite(normal).all()or not isinstance(e,(int,float))or isinstance(e,bool)or not np.isfinite(e)or e<0 or e>1 or np.linalg.norm(normal)<=1e-15:raise ContractValidationError("simultaneous contact geometry differs")
  normal=normal/np.linalg.norm(normal);pa=np.asarray(bodies[a]["pose"]["position"],float);pb=np.asarray(bodies[b]["pose"]["position"],float);ra=np.asarray(bodies[a]["pose"]["rotation"],float);rb=np.asarray(bodies[b]["pose"]["rotation"],float);j[k,6*a:6*a+3]=normal;j[k,6*a+3:6*a+6]=ra.T@np.cross(c-pa,normal);j[k,6*b:6*b+3]=-normal;j[k,6*b+3:6*b+6]=-rb.T@np.cross(c-pb,normal);restitution[k]=e
 u=j@q;aop=j@minv@j.T;d=-(1+restitution)*np.minimum(u,0.);lam,dual,active=solve_lcp(aop,d,tolerance);delta=minv@j.T@lam;q1=q+delta;post=j@q1;linear=np.zeros((n,3));angular=np.zeros((n,3))
 for k,x in enumerate(contacts):
  aa=x["body_a"];bb=x["body_b"];normal=np.asarray(x["normal_b_to_a"],float);normal=normal/np.linalg.norm(normal);point=np.asarray(x["point_world"],float);p=lam[k]*normal;ra=np.asarray(bodies[aa]["pose"]["rotation"],float);rb=np.asarray(bodies[bb]["pose"]["rotation"],float);pa=np.asarray(bodies[aa]["pose"]["position"],float);pb=np.asarray(bodies[bb]["pose"]["position"],float);linear[aa]+=p;linear[bb]-=p;angular[aa]+=ra.T@np.cross(point-pa,p);angular[bb]+=rb.T@np.cross(point-pb,-p)
 energy=float(u@lam+.5*lam@aop@lam);comp=float(np.max(np.abs(lam*dual)));return{"schema_version":"worldmodel-simultaneous-frictionless-impact/1.0","status":"derived_simultaneous_frictionless_impact","contact_impulses":lam,"dual":dual,"pre_normal_velocity":u,"post_normal_velocity":post,"demand":d,"contact_mobility":aop,"generalized_velocity_before":q,"generalized_velocity_after":q1,"body_linear_impulses_world":linear,"body_angular_impulses_body":angular,"active_contacts":active,"required_modes":required,"modes_evaluated":required,"complementarity_residual":comp,"energy_change":energy,"authority":authority}
__all__=["derive_simultaneous_frictionless_impulses"]
