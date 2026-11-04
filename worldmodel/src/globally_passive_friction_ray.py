"""Graph-wide Coulomb-bounded passive friction along the post-normal slip ray."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError
from .full_velocity_passive_impact import derive_full_velocity_passive_impulses

def _authority():return {"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
def _skew(x):return np.array([[0.,-x[2],x[1]],[x[2],0.,-x[0]],[-x[1],x[0],0.]])
def _abstain(status,normal=None):
 return {"schema_version":"worldmodel-globally-passive-friction-ray/1.0","status":status,
  "contact_impulses_normal":None,"contact_impulses_tangent_world":None,
  "body_velocity_after":None,"normal_stage":normal,"authority":_authority()}

def derive_globally_passive_friction_ray(bodies,masses,body_inertias,contacts,restitution,
        mode_budget=256,tolerance=1e-10):
 if (not isinstance(bodies,list)or not bodies or not isinstance(contacts,list)or not contacts or
     not np.isfinite(restitution)or not 0<=restitution<=1 or isinstance(mode_budget,bool)or
     not isinstance(mode_budget,int)or mode_budget<=0 or not np.isfinite(tolerance)or tolerance<=0):
  raise ContractValidationError("friction-ray population differs")
 mus=[];normal_contacts=[]
 for x in contacts:
  if not isinstance(x,dict)or "friction_coefficient" not in x:raise ContractValidationError("friction-ray contact differs")
  mu=x["friction_coefficient"]
  if isinstance(mu,bool)or not isinstance(mu,(int,float))or not np.isfinite(mu)or mu<0:raise ContractValidationError("friction coefficient differs")
  mus.append(float(mu));normal_contacts.append({k:v for k,v in x.items()if k!="friction_coefficient"})
 normal=derive_full_velocity_passive_impulses(bodies,masses,body_inertias,normal_contacts,restitution,mode_budget,tolerance)
 if normal["contact_impulses"] is None:return _abstain(normal["status"],normal)
 nbody=len(bodies);count=len(contacts);mass=np.asarray(masses,float);inertia=np.asarray(body_inertias,float)
 if mass.shape!=(nbody,)or inertia.shape!=(nbody,3,3):raise ContractValidationError("friction-ray physics differs")
 minv=np.zeros((6*nbody,6*nbody));gmat=np.zeros((3*count,6*nbody));jn=np.zeros((count,6*nbody));projectors=[];geometry=[]
 for k,body in enumerate(bodies):
  try:p=np.asarray(body["pose"]["position"],float);r=np.asarray(body["pose"]["rotation"],float)
  except (KeyError,TypeError) as error:raise ContractValidationError("friction-ray body differs")from error
  if p.shape!=(3,)or r.shape!=(3,3)or not np.isfinite(p).all()or not np.isfinite(r).all():raise ContractValidationError("friction-ray body values differ")
  try:inv=np.linalg.inv(inertia[k])
  except np.linalg.LinAlgError as error:raise ContractValidationError("friction-ray inertia differs")from error
  minv[6*k:6*k+3,6*k:6*k+3]=np.eye(3)/mass[k];minv[6*k+3:6*k+6,6*k+3:6*k+6]=inv
 for k,x in enumerate(contacts):
  try:a=x["body_a"];b=x["body_b"];point=np.asarray(x["point_world"],float);n=np.asarray(x["normal_b_to_a"],float)
  except (KeyError,TypeError) as error:raise ContractValidationError("friction-ray geometry differs")from error
  if (isinstance(a,bool)or isinstance(b,bool)or not isinstance(a,int)or not isinstance(b,int)or
      a<0 or b<0 or a>=nbody or b>=nbody or a==b or point.shape!=(3,)or n.shape!=(3,)or
      not np.isfinite(point).all()or not np.isfinite(n).all()or np.linalg.norm(n)<=1e-15):
   raise ContractValidationError("friction-ray geometry differs")
  n=n/np.linalg.norm(n);pa=np.asarray(bodies[a]["pose"]["position"],float);ra=np.asarray(bodies[a]["pose"]["rotation"],float);pb=np.asarray(bodies[b]["pose"]["position"],float);rb=np.asarray(bodies[b]["pose"]["rotation"],float)
  block=np.zeros((3,6*nbody));block[:,6*a:6*a+3]=np.eye(3);block[:,6*a+3:6*a+6]=-_skew(point-pa)@ra;block[:,6*b:6*b+3]=-np.eye(3);block[:,6*b+3:6*b+6]=_skew(point-pb)@rb
  gmat[3*k:3*k+3]=block;jn[k]=n@block;projectors.append(np.eye(3)-np.outer(n,n));geometry.append((a,b,point,ra,rb))
 qn=np.asarray(normal["generalized_velocity_after"],float);slip=np.zeros((count,3));direction=np.zeros(3*count)
 for k,p in enumerate(projectors):slip[k]=p@(gmat[3*k:3*k+3]@qn);direction[3*k:3*k+3]=-slip[k]
 delta_direction=minv@gmat.T@direction;h=jn@delta_direction;postn=np.asarray(normal["post_normal_velocity"],float);ln=np.asarray(normal["contact_impulses"],float)
 s=float(np.sum(slip*slip));kq=float(direction@gmat@delta_direction);preferred=0. if s<=tolerance*tolerance else (s/kq if kq>tolerance*tolerance else 0.)
 cone_caps=[]
 for k in range(count):
  norm=float(np.linalg.norm(direction[3*k:3*k+3]));cone_caps.append(np.inf if norm<=tolerance else mus[k]*ln[k]/norm)
 normal_caps=[np.inf if h[k]>=-tolerance else max(0.,-postn[k]/h[k])for k in range(count)]
 beta=float(max(0.,min([preferred,*cone_caps,*normal_caps])));tau=(beta*direction).reshape(count,3);q1=qn+beta*delta_direction;post=postn+beta*h
 tangent_energy=float(-beta*s+.5*beta*beta*kq);normal_energy=float(normal["direct_energy_change"]);analytic=normal_energy+tangent_energy
 generalized_mass=np.zeros_like(minv)
 for k in range(nbody):generalized_mass[6*k:6*k+3,6*k:6*k+3]=mass[k]*np.eye(3);generalized_mass[6*k+3:6*k+6,6*k+3:6*k+6]=inertia[k]
 q0=np.asarray(normal["generalized_velocity_before"],float);direct=float(.5*q1@generalized_mass@q1-.5*q0@generalized_mass@q0)
 linear=np.asarray(normal["body_linear_impulses_world"],float).copy();angular=np.asarray(normal["body_angular_impulses_body"],float).copy()
 for k,(a,b,point,ra,rb) in enumerate(geometry):
  impulse=tau[k];pa=np.asarray(bodies[a]["pose"]["position"],float);pb=np.asarray(bodies[b]["pose"]["position"],float)
  linear[a]+=impulse;linear[b]-=impulse;angular[a]+=ra.T@np.cross(point-pa,impulse);angular[b]+=rb.T@np.cross(point-pb,-impulse)
 cone_res=max((np.linalg.norm(tau[k])-mus[k]*ln[k] for k in range(count)),default=0.)
 tangency=max((abs(projectors[k]@tau[k]-tau[k]).max() for k in range(count)),default=0.)
 limiting=[]
 if preferred<=beta+10*tolerance:limiting.append("free_ray_minimum")
 if any(x<=beta+10*tolerance for x in cone_caps):limiting.append("coulomb_cone")
 if any(x<=beta+10*tolerance for x in normal_caps):limiting.append("normal_feasibility")
 return {"schema_version":"worldmodel-globally-passive-friction-ray/1.0","status":"derived_globally_passive_friction_ray",
  "contact_impulses_normal":ln,"contact_impulses_tangent_world":tau,"slip_velocity_after_normal_world":slip,
  "normal_velocity_after":post,"generalized_velocity_before":q0,"generalized_velocity_after_normal":qn,
  "generalized_velocity_after":q1,"body_velocity_after":q1.reshape(nbody,6),"body_linear_impulses_world":linear,
  "body_angular_impulses_body":angular,"friction_coefficients":np.asarray(mus),"ray_scale":beta,
  "free_ray_scale":preferred,"cone_scale_caps":np.asarray(cone_caps),"normal_scale_caps":np.asarray(normal_caps),
  "limiting_constraints":tuple(limiting),"tangential_energy_change":tangent_energy,"normal_energy_change":normal_energy,
  "energy_change":analytic,"direct_energy_change":direct,"energy_identity_residual":float(abs(analytic-direct)),
  "maximum_cone_violation":float(max(0.,cone_res)),"maximum_tangency_residual":float(tangency),
  "maximum_normal_penetration":float(max(0.,-np.min(post))),"normal_stage":normal,"required_modes":normal["required_modes"],
  "modes_evaluated":normal["modes_evaluated"],"authority":_authority()}

__all__=["derive_globally_passive_friction_ray"]
