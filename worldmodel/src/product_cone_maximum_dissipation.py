"""Certified full product-cone maximum-dissipation friction after normal impact."""
from __future__ import annotations
import numpy as np
from scipy.optimize import minimize,nnls
from .contracts import ContractValidationError
from .full_velocity_passive_impact import derive_full_velocity_passive_impulses

def _authority():return {"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
def _skew(x):return np.array([[0.,-x[2],x[1]],[x[2],0.,-x[0]],[-x[1],x[0],0.]])
def _basis(n):
 ref=np.eye(3)[int(np.argmin(np.abs(n)))];a=np.cross(n,ref);a/=np.linalg.norm(a);return np.column_stack((a,np.cross(n,a)))
def _abstain(status,normal=None,diagnostics=None):
 out={"schema_version":"worldmodel-product-cone-maximum-dissipation/1.0","status":status,
  "contact_impulses_normal":None,"contact_impulses_tangent_world":None,"body_velocity_after":None,
  "normal_stage":normal,"authority":_authority()}
 if diagnostics:out.update(diagnostics)
 return out

def derive_product_cone_maximum_dissipation(bodies,masses,body_inertias,contacts,restitution,
        mode_budget=256,tolerance=1e-10,certificate_tolerance=2e-6,max_iterations=3000,
        accept_complete_certificate_without_optimizer_success=False,
        radial_polish_unsuccessful_candidate=False):
 if (not isinstance(bodies,list)or not bodies or not isinstance(contacts,list)or not contacts or
     not np.isfinite(restitution)or not 0<=restitution<=1 or isinstance(mode_budget,bool)or
     not isinstance(mode_budget,int)or mode_budget<=0 or not np.isfinite(tolerance)or tolerance<=0 or
     not np.isfinite(certificate_tolerance)or certificate_tolerance<=0 or isinstance(max_iterations,bool)or
     not isinstance(max_iterations,int)or max_iterations<=0 or
     not isinstance(accept_complete_certificate_without_optimizer_success,bool)or
     not isinstance(radial_polish_unsuccessful_candidate,bool)):raise ContractValidationError("product-cone population differs")
 mus=[];normal_contacts=[]
 for x in contacts:
  if not isinstance(x,dict)or "friction_coefficient"not in x:raise ContractValidationError("product-cone contact differs")
  mu=x["friction_coefficient"]
  if isinstance(mu,bool)or not isinstance(mu,(int,float))or not np.isfinite(mu)or mu<0:raise ContractValidationError("product-cone friction differs")
  mus.append(float(mu));normal_contacts.append({k:v for k,v in x.items()if k!="friction_coefficient"})
 normal=derive_full_velocity_passive_impulses(bodies,masses,body_inertias,normal_contacts,restitution,mode_budget,tolerance)
 if normal["contact_impulses"]is None:return _abstain(normal["status"],normal)
 nb=len(bodies);nc=len(contacts);mass=np.asarray(masses,float);inertia=np.asarray(body_inertias,float)
 minv=np.zeros((6*nb,6*nb));gmass=np.zeros_like(minv);gmat=np.zeros((3*nc,6*nb));jn=np.zeros((nc,6*nb));bases=[];geometry=[]
 for k,body in enumerate(bodies):
  p=np.asarray(body["pose"]["position"],float);r=np.asarray(body["pose"]["rotation"],float)
  try:inv=np.linalg.inv(inertia[k])
  except np.linalg.LinAlgError as error:raise ContractValidationError("product-cone inertia differs")from error
  minv[6*k:6*k+3,6*k:6*k+3]=np.eye(3)/mass[k];minv[6*k+3:6*k+6,6*k+3:6*k+6]=inv
  gmass[6*k:6*k+3,6*k:6*k+3]=mass[k]*np.eye(3);gmass[6*k+3:6*k+6,6*k+3:6*k+6]=inertia[k]
 for k,x in enumerate(contacts):
  a=x["body_a"];b=x["body_b"];point=np.asarray(x["point_world"],float);n=np.asarray(x["normal_b_to_a"],float);n=n/np.linalg.norm(n)
  pa=np.asarray(bodies[a]["pose"]["position"],float);ra=np.asarray(bodies[a]["pose"]["rotation"],float);pb=np.asarray(bodies[b]["pose"]["position"],float);rb=np.asarray(bodies[b]["pose"]["rotation"],float)
  block=np.zeros((3,6*nb));block[:,6*a:6*a+3]=np.eye(3);block[:,6*a+3:6*a+6]=-_skew(point-pa)@ra;block[:,6*b:6*b+3]=-np.eye(3);block[:,6*b+3:6*b+6]=_skew(point-pb)@rb
  gmat[3*k:3*k+3]=block;jn[k]=n@block;bases.append(_basis(n));geometry.append((a,b,point,ra,rb))
 qn=np.asarray(normal["generalized_velocity_after"],float);ln=np.asarray(normal["contact_impulses"],float);radii=np.asarray(mus)*ln;active=np.flatnonzero(radii>tolerance)
 bfull=np.zeros((2*nc,6*nb))
 for k in range(nc):bfull[2*k:2*k+2]=bases[k].T@gmat[3*k:3*k+3]
 indices=np.concatenate([np.array([2*k,2*k+1])for k in active])if len(active)else np.zeros(0,int);bop=bfull[indices];w=bop@minv@bop.T;g=bop@qn;h=jn@minv@bop.T;p=np.asarray(normal["post_normal_velocity"],float)
 def objective(x):return float(g@x+.5*x@w@x)
 def gradient(x):return g+w@x
 def constraints(x):
  cone=np.asarray([radii[k]**2-x[2*j:2*j+2]@x[2*j:2*j+2]for j,k in enumerate(active)])
  return np.r_[cone,p+h@x]
 def jacobian(x):
  jac=np.zeros((len(active)+nc,len(x)))
  for j in range(len(active)):jac[j,2*j:2*j+2]=-2*x[2*j:2*j+2]
  jac[len(active):]=h;return jac
 if len(active):
  direction=-g;direction_delta=minv@bop.T@direction;s=float(g@g);kq=float(direction@w@direction);preferred=0. if s<=tolerance*tolerance else(s/kq if kq>tolerance*tolerance else 0.);caps=[]
  for j,k in enumerate(active):
   norm=float(np.linalg.norm(direction[2*j:2*j+2]));caps.append(np.inf if norm<=tolerance else radii[k]/norm)
  response=jn@direction_delta;caps.extend(np.inf if response[k]>=-tolerance else max(0.,-p[k]/response[k])for k in range(nc));x0=max(0.,min([preferred,*caps]))*direction
  result=minimize(objective,x0,jac=gradient,constraints={"type":"ineq","fun":constraints,"jac":jacobian},method="SLSQP",options={"ftol":1e-13,"maxiter":max_iterations,"disp":False})
  if not result.success:
   result=minimize(objective,np.asarray(result.x,float),jac=gradient,constraints={"type":"ineq","fun":constraints,"jac":jacobian},method="SLSQP",options={"ftol":1e-10,"maxiter":max_iterations,"disp":False})
  x=np.asarray(result.x,float)
  if radial_polish_unsuccessful_candidate and not result.success:
   ratios=[radii[k]/np.linalg.norm(x[2*j:2*j+2])for j,k in enumerate(active)if np.linalg.norm(x[2*j:2*j+2])>radii[k]]
   if ratios:x*=max(0.,min(ratios))*(1.-1e-12)
  cval=constraints(x);grad=gradient(x);jac=jacobian(x);threshold=max(1e-7,100*tolerance);binding=np.flatnonzero(cval<=threshold)
  multipliers=np.zeros(len(cval))
  if len(binding):multipliers[binding]=nnls(jac[binding].T,grad,maxiter=100*max(1,len(binding)))[0]
  stationarity=float(np.max(np.abs(grad-jac.T@multipliers)));complementarity=float(np.max(np.abs(multipliers*cval)));feasibility=float(max(0.,-np.min(cval)))
  diagnostics={"optimizer_success":bool(result.success),"optimizer_iterations":int(result.nit),"kkt_stationarity_residual":stationarity,"kkt_complementarity_residual":complementarity,"constraint_violation":feasibility}
  if (not result.success and not accept_complete_certificate_without_optimizer_success)or max(stationarity,complementarity,feasibility)>certificate_tolerance:return _abstain("abstained_optimality_certificate",normal,diagnostics)
 else:
  x=np.zeros(0);cval=p.copy();multipliers=np.zeros(nc);stationarity=complementarity=0.;feasibility=float(max(0.,-np.min(p)));diagnostics={"optimizer_success":True,"optimizer_iterations":0,"kkt_stationarity_residual":0.,"kkt_complementarity_residual":0.,"constraint_violation":feasibility}
 coords=np.zeros(2*nc);coords[indices]=x;tau=np.zeros((nc,3))
 for k in range(nc):tau[k]=bases[k]@coords[2*k:2*k+2]
 delta=minv@bfull.T@coords;q1=qn+delta;post=p+jn@delta;tangent_energy=float(objective(x));analytic=float(normal["direct_energy_change"]+tangent_energy);q0=np.asarray(normal["generalized_velocity_before"],float);direct=float(.5*q1@gmass@q1-.5*q0@gmass@q0);identity=abs(analytic-direct)
 cone=max((np.linalg.norm(tau[k])-radii[k]for k in range(nc)),default=0.);tangency=max((abs(np.dot(tau[k],np.asarray(contacts[k]["normal_b_to_a"],float)/np.linalg.norm(contacts[k]["normal_b_to_a"]))).item()for k in range(nc)),default=0.)
 if max(0.,cone,tangency,-np.min(post),tangent_energy,identity)>certificate_tolerance:return _abstain("abstained_physics_certificate",normal,{**diagnostics,"energy_identity_residual":float(identity)})
 linear=np.asarray(normal["body_linear_impulses_world"],float).copy();angular=np.asarray(normal["body_angular_impulses_body"],float).copy()
 for k,(a,b,point,ra,rb)in enumerate(geometry):
  impulse=tau[k];pa=np.asarray(bodies[a]["pose"]["position"],float);pb=np.asarray(bodies[b]["pose"]["position"],float);linear[a]+=impulse;linear[b]-=impulse;angular[a]+=ra.T@np.cross(point-pa,impulse);angular[b]+=rb.T@np.cross(point-pb,-impulse)
 cone_slack=radii-np.linalg.norm(tau,axis=1);normal_slack=post
 return {"schema_version":"worldmodel-product-cone-maximum-dissipation/1.0","status":"derived_product_cone_maximum_dissipation","contact_impulses_normal":ln,"contact_impulses_tangent_world":tau,"tangent_coordinates":coords,"tangent_bases_world":np.asarray(bases),"tangent_mobility":bfull@minv@bfull.T,"tangent_slip_after_normal":bfull@qn,"normal_tangent_response":jn@minv@bfull.T,"friction_coefficients":np.asarray(mus),"coulomb_radii":radii,"cone_slack":cone_slack,"normal_slack":normal_slack,"normal_margin_before_friction":p,"generalized_velocity_before":q0,"generalized_velocity_after_normal":qn,"generalized_velocity_after":q1,"body_velocity_after":q1.reshape(nb,6),"body_linear_impulses_world":linear,"body_angular_impulses_body":angular,"tangential_energy_change":tangent_energy,"normal_energy_change":float(normal["direct_energy_change"]),"energy_change":analytic,"direct_energy_change":direct,"energy_identity_residual":float(identity),"maximum_cone_violation":float(max(0.,cone)),"maximum_tangency_residual":float(tangency),"maximum_normal_penetration":float(max(0.,-np.min(post))),"active_cone_constraints":int(np.sum(cone_slack<=max(1e-7,100*tolerance))),"active_normal_constraints":int(np.sum(normal_slack<=max(1e-7,100*tolerance))),"free_contacts":int(np.sum((cone_slack>max(1e-7,100*tolerance))[active])),"normal_stage":normal,"required_modes":normal["required_modes"],"modes_evaluated":normal["modes_evaluated"],**diagnostics,"authority":_authority()}

__all__=["derive_product_cone_maximum_dissipation"]
