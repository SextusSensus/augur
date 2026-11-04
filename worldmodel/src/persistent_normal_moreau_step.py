"""Gap-aware frozen-configuration Moreau step for spatial normal contact."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError
from .coupled_contact_dynamics import solve_lcp
from .expansion_lie_group_pose import advance_expansion_spatial_pose

def _authority():return{"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
def _abstain(status,required,budget):return{"schema_version":"worldmodel-persistent-normal-moreau-step/1.0","status":status,"next_bodies":None,"normal_impulses":None,"normal_forces":None,"required_modes":required,"mode_budget":budget,"authority":_authority()}

def step_persistent_normal_contact(bodies,masses,body_inertias,external_forces_world,
        external_torques_body,contacts,gaps,dt,mode_budget=256,tolerance=1e-10):
 if not isinstance(bodies,list)or not bodies or not isinstance(contacts,list)or not contacts or not np.isfinite(dt)or dt<=0 or isinstance(mode_budget,bool)or not isinstance(mode_budget,int)or mode_budget<=0 or not np.isfinite(tolerance)or tolerance<=0:raise ContractValidationError("persistent normal population differs")
 nb=len(bodies);nc=len(contacts);required=1<<nc
 if required>mode_budget:return _abstain("abstained_mode_budget",required,mode_budget)
 mass=np.asarray(masses,float);inertia=np.asarray(body_inertias,float);forces=np.asarray(external_forces_world,float);torques=np.asarray(external_torques_body,float);gap=np.asarray(gaps,float)
 if mass.shape!=(nb,)or inertia.shape!=(nb,3,3)or forces.shape!=(nb,3)or torques.shape!=(nb,3)or gap.shape!=(nc,)or not all(np.isfinite(x).all()for x in(mass,inertia,forces,torques,gap))or np.any(mass<=0)or np.any(gap<0):raise ContractValidationError("persistent normal physics differs")
 q=np.zeros(6*nb);qfree=np.zeros_like(q);minv=np.zeros((6*nb,6*nb));gmass=np.zeros_like(minv);poses=[]
 for k,body in enumerate(bodies):
  if not isinstance(body,dict)or body.get("schema_version")!="worldmodel-spatial-rigid-body/1.0":raise ContractValidationError("persistent normal body differs")
  p=np.asarray(body.get("pose",{}).get("position"),float);r=np.asarray(body.get("pose",{}).get("rotation"),float);v=np.asarray(body.get("linear_velocity_world"),float);w=np.asarray(body.get("angular_velocity_body"),float)
  if p.shape!=(3,)or r.shape!=(3,3)or v.shape!=(3,)or w.shape!=(3,)or not all(np.isfinite(x).all()for x in(p,r,v,w))or not np.allclose(inertia[k],inertia[k].T,rtol=0,atol=1e-12):raise ContractValidationError("persistent normal body values differ")
  try:np.linalg.cholesky(inertia[k]);inv=np.linalg.inv(inertia[k])
  except np.linalg.LinAlgError as error:raise ContractValidationError("persistent normal inertia differs")from error
  poses.append((p,r));q[6*k:6*k+3]=v;q[6*k+3:6*k+6]=w;qfree[6*k:6*k+3]=v+dt*forces[k]/mass[k];qfree[6*k+3:6*k+6]=w+dt*inv@(torques[k]-np.cross(w,inertia[k]@w));minv[6*k:6*k+3,6*k:6*k+3]=np.eye(3)/mass[k];minv[6*k+3:6*k+6,6*k+3:6*k+6]=inv;gmass[6*k:6*k+3,6*k:6*k+3]=mass[k]*np.eye(3);gmass[6*k+3:6*k+6,6*k+3:6*k+6]=inertia[k]
 j=np.zeros((nc,6*nb));normalized=[]
 for k,x in enumerate(contacts):
  if not isinstance(x,dict)or isinstance(x.get("body_a"),bool)or not isinstance(x.get("body_a"),int)or isinstance(x.get("body_b"),bool)or not isinstance(x.get("body_b"),int):raise ContractValidationError("persistent normal contact differs")
  a=x["body_a"];b=x["body_b"];point=np.asarray(x.get("point_world"),float);n=np.asarray(x.get("normal_b_to_a"),float)
  if a<0 or a>=nb or b<-1 or b>=nb or b==a or point.shape!=(3,)or n.shape!=(3,)or not np.isfinite(point).all()or not np.isfinite(n).all()or np.linalg.norm(n)<=1e-15:raise ContractValidationError("persistent normal geometry differs")
  n=n/np.linalg.norm(n);pa,ra=poses[a];j[k,6*a:6*a+3]=n;j[k,6*a+3:6*a+6]=ra.T@np.cross(point-pa,n)
  if b>=0:
   pb,rb=poses[b];j[k,6*b:6*b+3]=-n;j[k,6*b+3:6*b+6]=-rb.T@np.cross(point-pb,n)
  normalized.append((a,b,point,n))
 aop=j@minv@j.T;u=j@qfree;rhs=-(u+gap/dt);lam,dual,active=solve_lcp(aop,rhs,tolerance);q1=qfree+minv@j.T@lam;post=j@q1;g1=gap+dt*post;penetration=max(0.,-float(np.min(g1)))
 if penetration>10*tolerance*dt:return _abstain("abstained_gap_certificate",required,mode_budget)
 body_linear=np.zeros((nb,3));body_angular=np.zeros((nb,3));world_linear=np.zeros(3);world_torque=np.zeros(3)
 for k,(a,b,point,n)in enumerate(normalized):
  impulse=lam[k]*n;pa,ra=poses[a];body_linear[a]+=impulse;body_angular[a]+=ra.T@np.cross(point-pa,impulse)
  if b>=0:
   pb,rb=poses[b];body_linear[b]-=impulse;body_angular[b]+=rb.T@np.cross(point-pb,-impulse)
  else:world_linear-=impulse;world_torque+=np.cross(point,-impulse)
 next_bodies=[]
 for k,body in enumerate(bodies):
  pose=advance_expansion_spatial_pose(body["pose"],q1[6*k:6*k+3],q1[6*k+3:6*k+6],dt);next_bodies.append({"schema_version":"worldmodel-spatial-rigid-body/1.0","status":"advanced_persistent_normal_body","step":body["step"]+1,"time":float(body["time"]+dt),"pose":pose,"linear_velocity_world":q1[6*k:6*k+3].copy(),"angular_velocity_body":q1[6*k+3:6*k+6].copy(),"authority":_authority()})
 contact_energy=float(u@lam+.5*lam@aop@lam);direct=float(.5*q1@gmass@q1-.5*qfree@gmass@qfree);free_increment=qfree-q;contact_increment=q1-qfree;free_residual=np.zeros(6*nb)
 for k in range(nb):free_residual[6*k:6*k+3]=mass[k]*free_increment[6*k:6*k+3]-dt*forces[k];free_residual[6*k+3:6*k+6]=inertia[k]@free_increment[6*k+3:6*k+6]-dt*(torques[k]-np.cross(q[6*k+3:6*k+6],inertia[k]@q[6*k+3:6*k+6]))
 contact_residual=gmass@contact_increment-j.T@lam
 return{"schema_version":"worldmodel-persistent-normal-moreau-step/1.0","status":"accepted_persistent_normal_step","next_bodies":next_bodies,"next_gaps":np.maximum(g1,0.),"normal_impulses":lam,"normal_forces":lam/dt,"pre_free_normal_velocity":u,"post_normal_velocity":post,"contact_mobility":aop,"dual":dual,"active_contacts":active,"body_linear_contact_impulses_world":body_linear,"body_angular_contact_impulses_body":body_angular,"world_reaction_linear_impulse":world_linear,"world_reaction_torque_about_origin":world_torque,"free_generalized_velocity":qfree,"next_generalized_velocity":q1,"complementarity_residual":float(np.max(np.abs(lam*dual))),"gap_penetration":penetration,"contact_energy_change":contact_energy,"direct_contact_energy_change":direct,"contact_energy_identity_residual":float(abs(contact_energy-direct)),"free_momentum_residual":float(np.max(np.abs(free_residual))),"contact_momentum_residual":float(np.max(np.abs(contact_residual))),"required_modes":required,"modes_evaluated":required,"mode_budget":mode_budget,"authority":_authority()}

__all__=["step_persistent_normal_contact"]
