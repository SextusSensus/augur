"""Globally passive simultaneous impact from the full pre-impact velocity LCP."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError
from .coupled_contact_dynamics import solve_lcp

def _authority():return{"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
def derive_full_velocity_passive_impulses(bodies,masses,body_inertias,contacts,restitution,mode_budget=256,tolerance=1e-10):
 if not isinstance(bodies,list)or len(bodies)==0 or not isinstance(contacts,list)or len(contacts)==0 or not np.isfinite(restitution)or restitution<0 or restitution>1 or isinstance(mode_budget,bool)or not isinstance(mode_budget,int)or mode_budget<=0 or not np.isfinite(tolerance)or tolerance<=0:raise ContractValidationError("full-velocity impact population differs")
 n=len(bodies);count=len(contacts);mass=np.asarray(masses,float);inertia=np.asarray(body_inertias,float);authority=_authority();required=1<<count
 if mass.shape!=(n,)or inertia.shape!=(n,3,3)or not np.isfinite(mass).all()or np.any(mass<=0)or not np.isfinite(inertia).all():raise ContractValidationError("full-velocity impact physics differs")
 if required>mode_budget:return{"schema_version":"worldmodel-full-velocity-passive-impact/1.0","status":"abstained_mode_budget","contact_impulses":None,"body_velocity_after":None,"required_modes":required,"mode_budget":mode_budget,"authority":authority}
 q=np.zeros(6*n);minv=np.zeros((6*n,6*n));j=np.zeros((count,6*n));poses=[]
 for k,body in enumerate(bodies):
  try:p=np.asarray(body["pose"]["position"],float);r=np.asarray(body["pose"]["rotation"],float);v=np.asarray(body["linear_velocity_world"],float);w=np.asarray(body["angular_velocity_body"],float)
  except(KeyError,TypeError)as error:raise ContractValidationError("full-velocity body differs")from error
  if any(x.shape!=(3,)or not np.isfinite(x).all()for x in(p,v,w))or r.shape!=(3,3)or not np.isfinite(r).all()or not np.allclose(inertia[k],inertia[k].T,rtol=0,atol=1e-12):raise ContractValidationError("full-velocity body values differ")
  try:np.linalg.cholesky(inertia[k]);inv=np.linalg.inv(inertia[k])
  except np.linalg.LinAlgError as error:raise ContractValidationError("full-velocity inertia is not SPD")from error
  poses.append((p,r));q[6*k:6*k+3]=v;q[6*k+3:6*k+6]=w;minv[6*k:6*k+3,6*k:6*k+3]=np.eye(3)/mass[k];minv[6*k+3:6*k+6,6*k+3:6*k+6]=inv
 normalized=[]
 for k,x in enumerate(contacts):
  if not isinstance(x,dict)or isinstance(x.get("body_a"),bool)or isinstance(x.get("body_b"),bool)or not isinstance(x.get("body_a"),int)or not isinstance(x.get("body_b"),int):raise ContractValidationError("full-velocity contact differs")
  a=x["body_a"];b=x["body_b"];point=np.asarray(x.get("point_world"),float);normal=np.asarray(x.get("normal_b_to_a"),float)
  if a<0 or b<0 or a>=n or b>=n or a==b or point.shape!=(3,)or normal.shape!=(3,)or not np.isfinite(point).all()or not np.isfinite(normal).all()or np.linalg.norm(normal)<=1e-15:raise ContractValidationError("full-velocity contact geometry differs")
  normal=normal/np.linalg.norm(normal);pa,ra=poses[a];pb,rb=poses[b];j[k,6*a:6*a+3]=normal;j[k,6*a+3:6*a+6]=ra.T@np.cross(point-pa,normal);j[k,6*b:6*b+3]=-normal;j[k,6*b+3:6*b+6]=-rb.T@np.cross(point-pb,normal);normalized.append((a,b,point,normal))
 u=j@q;aop=j@minv@j.T;lc,dual,active=solve_lcp(aop,-u,tolerance);z=aop@lc;target=1+float(restitution);caps=[(-u[k]/z[k],k)for k in range(count)if z[k]<-tolerance];minimum=min((float(x[0])for x in caps),default=target)
 if minimum<1-10*tolerance:return{"schema_version":"worldmodel-full-velocity-passive-impact/1.0","status":"abstained_inconsistent_projection","contact_impulses":None,"body_velocity_after":None,"authority":authority}
 alpha=float(min(target,max(1.,minimum)));lam=alpha*lc;delta=minv@j.T@lam;q1=q+delta;post=u+aop@lam;linear=np.zeros((n,3));angular=np.zeros((n,3))
 for k,(aa,bb,point,normal)in enumerate(normalized):
  impulse=lam[k]*normal;pa,ra=poses[aa];pb,rb=poses[bb];linear[aa]+=impulse;linear[bb]-=impulse;angular[aa]+=ra.T@np.cross(point-pa,impulse);angular[bb]+=rb.T@np.cross(point-pb,-impulse)
 quadratic=float(lc@aop@lc);analytic=float(.5*alpha*(alpha-2)*quadratic);direct=float(u@lam+.5*lam@aop@lam);limiting=tuple(k for cap,k in caps if cap<=alpha+10*tolerance)
 return{"schema_version":"worldmodel-full-velocity-passive-impact/1.0","status":"derived_full_velocity_passive_impact","contact_impulses":lam,"compression_impulses":lc,"compression_dual":dual,"pre_normal_velocity":u,"compression_post_normal_velocity":u+z,"post_normal_velocity":post,"contact_mobility":aop,"generalized_velocity_before":q,"generalized_velocity_after":q1,"body_linear_impulses_world":linear,"body_angular_impulses_body":angular,"requested_restitution":float(restitution),"target_expansion_scale":target,"expansion_scale":alpha,"achieved_restitution":alpha-1.,"expansion_capped":bool(alpha<target-10*tolerance),"limiting_contacts":limiting,"compression_complementarity_residual":float(np.max(np.abs(lc*dual))),"energy_change":analytic,"direct_energy_change":direct,"energy_identity_residual":float(abs(analytic-direct)),"active_contacts":active,"required_modes":required,"modes_evaluated":required,"authority":authority}
__all__=["derive_full_velocity_passive_impulses"]
