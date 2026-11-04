"""Neumann-certified demand/friction reachability inside one Coulomb mode."""
from __future__ import annotations
import numpy as np
from .active_set_multicontact import solve_active_set_multicontact
from .contracts import ContractValidationError

def _mode_system(a,mu,modes):
 matrix=np.zeros_like(a);route=np.zeros_like(a)
 for i,mode in enumerate(modes):
  ni=2*i;ti=ni+1
  if mode=="separate":matrix[ni,ni]=1;matrix[ti,ti]=1
  elif mode=="stick":matrix[ni]=a[ni];route[ni,ni]=1;matrix[ti]=a[ti];route[ti,ti]=1
  else:matrix[ni]=a[ni];route[ni,ni]=1;matrix[ti,ti]=1;matrix[ti,ni]=-mu[i]if mode=="positive_slip"else mu[i]
 return matrix,route
def certify_friction_perturbation_box(operator,demand_intervals,friction_intervals,support_margin=1e-8,contraction_limit=.95,mode_budget=256):
 a=np.asarray(operator,float);di=np.asarray(demand_intervals,float);mui=np.asarray(friction_intervals,float);authority={"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
 if a.ndim!=2 or a.shape[0]!=a.shape[1]or len(a)==0 or len(a)%2 or di.shape!=(len(a),2)or mui.shape!=(len(a)//2,2)or not np.isfinite(a).all()or not np.isfinite(di).all()or not np.isfinite(mui).all()or np.any(di[:,1]<di[:,0])or np.any(mui[:,1]<mui[:,0])or np.any(mui<0)or support_margin<=0 or not 0<contraction_limit<1:raise ContractValidationError("friction perturbation inputs differ")
 d0=di.mean(1);mu0=mui.mean(1);dr=(di[:,1]-di[:,0])/2;mur=(mui[:,1]-mui[:,0])/2;selected=solve_active_set_multicontact(a,d0,mu0,mode_budget)
 if selected["status"]!="accepted_active_set_impulse":return{"schema_version":"worldmodel-friction-perturbation-reachability/1.0","status":"abstained_center_mode","impulse_hull":None,"authority":authority}
 modes=selected["selected_modes"];matrix,route=_mode_system(a,mu0,modes)
 try:b=np.linalg.inv(matrix)
 except np.linalg.LinAlgError:return{"schema_version":"worldmodel-friction-perturbation-reachability/1.0","status":"abstained_singular_center_mode","impulse_hull":None,"authority":authority}
 k=b@route;x0=k@d0;slips=[i for i,m in enumerate(modes)if "slip"in m];rho=max((sum(abs(b[row,2*i+1])*mur[i]for i in slips)for row in range(len(a))),default=0.)
 if rho>=contraction_limit:return{"schema_version":"worldmodel-friction-perturbation-reachability/1.0","status":"abstained_contraction","impulse_hull":None,"contraction_factor":float(rho),"continuous_friction_certified":False,"authority":authority}
 demand_effect=np.abs(k)@dr;friction_effect=np.array([sum(abs(b[row,2*i+1])*mur[i]*abs(x0[2*i])for i in slips)for row in range(len(a))]);radius=float(np.max(demand_effect+friction_effect)/(1-rho));xh=np.stack((x0-radius,x0+radius),1);w0=a@x0-d0;wr=np.abs(a)@np.full(len(a),radius)+dr;wh=np.stack((w0-wr,w0+wr),1);margins=[]
 for i,mode in enumerate(modes):
  ni=2*i;ti=ni+1
  if mode=="separate":margins.append(wh[ni,0])
  else:margins.append(xh[ni,0])
  if mode=="stick":margins.extend((mui[i,0]*xh[ni,0]-xh[ti,1],mui[i,0]*xh[ni,0]+xh[ti,0]))
  elif mode=="positive_slip":margins.append(-wh[ti,1])
  elif mode=="negative_slip":margins.append(wh[ti,0])
 minimum=float(min(margins))
 if minimum<support_margin:return{"schema_version":"worldmodel-friction-perturbation-reachability/1.0","status":"abstained_mode_boundary","impulse_hull":None,"contraction_factor":float(rho),"perturbation_radius":radius,"minimum_mode_margin":minimum,"continuous_friction_certified":False,"authority":authority}
 return{"schema_version":"worldmodel-friction-perturbation-reachability/1.0","status":"certified_friction_perturbation_box","impulse_hull":xh,"contact_velocity_hull":wh,"center_impulse":x0,"selected_modes":modes,"contraction_factor":float(rho),"perturbation_radius":radius,"minimum_mode_margin":minimum,"continuous_demand_certified":True,"continuous_friction_certified":True,"authority":authority}
__all__=["certify_friction_perturbation_box"]
