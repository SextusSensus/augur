"""SPD and Neumann-certified operator/demand/friction reachable hulls."""
from __future__ import annotations
import numpy as np
from .active_set_multicontact import solve_active_set_multicontact
from .contracts import ContractValidationError

def _mode_system(a,mu,modes):
 matrix=np.zeros_like(a);route=np.zeros_like(a);radius_rows=np.zeros_like(a)
 for i,mode in enumerate(modes):
  ni=2*i;ti=ni+1
  if mode=="separate":matrix[ni,ni]=1;matrix[ti,ti]=1
  elif mode=="stick":matrix[ni]=a[ni];route[ni,ni]=1;matrix[ti]=a[ti];route[ti,ti]=1
  else:matrix[ni]=a[ni];route[ni,ni]=1;matrix[ti,ti]=1;matrix[ti,ni]=-mu[i]if mode=="positive_slip"else mu[i]
 return matrix,route
def certify_operator_perturbation_box(operator_intervals,demand_intervals,friction_intervals,support_margin=1e-8,contraction_limit=.95,spd_margin_required=1e-8,mode_budget=256):
 ai=np.asarray(operator_intervals,float);di=np.asarray(demand_intervals,float);mui=np.asarray(friction_intervals,float);authority={"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
 if ai.ndim!=3 or ai.shape[2]!=2 or ai.shape[0]!=ai.shape[1]or ai.shape[0]==0 or ai.shape[0]%2 or di.shape!=(ai.shape[0],2)or mui.shape!=(ai.shape[0]//2,2)or not np.isfinite(ai).all()or not np.isfinite(di).all()or not np.isfinite(mui).all()or np.any(ai[:,:,1]<ai[:,:,0])or np.any(di[:,1]<di[:,0])or np.any(mui[:,1]<mui[:,0])or np.any(mui<0)or not np.allclose(ai[:,:,0],ai[:,:,0].T,rtol=0,atol=1e-12)or not np.allclose(ai[:,:,1],ai[:,:,1].T,rtol=0,atol=1e-12)or support_margin<=0 or spd_margin_required<=0 or not 0<contraction_limit<1:raise ContractValidationError("operator perturbation inputs differ")
 a0=ai.mean(2);ar=(ai[:,:,1]-ai[:,:,0])/2;d0=di.mean(1);dr=(di[:,1]-di[:,0])/2;mu0=mui.mean(1);mur=(mui[:,1]-mui[:,0])/2;norm_bound=float(np.sqrt(np.max(np.sum(ar,axis=0))*np.max(np.sum(ar,axis=1))));spd_margin=float(np.min(np.linalg.eigvalsh(a0))-norm_bound)
 if spd_margin<spd_margin_required:return{"schema_version":"worldmodel-operator-perturbation-reachability/1.0","status":"abstained_spd_margin","impulse_hull":None,"operator_spd_margin":spd_margin,"continuous_operator_certified":False,"authority":authority}
 selected=solve_active_set_multicontact(a0,d0,mu0,mode_budget)
 if selected["status"]!="accepted_active_set_impulse":return{"schema_version":"worldmodel-operator-perturbation-reachability/1.0","status":"abstained_center_mode","impulse_hull":None,"continuous_operator_certified":False,"authority":authority}
 modes=selected["selected_modes"];matrix,route=_mode_system(a0,mu0,modes);mr=np.zeros_like(a0)
 for i,mode in enumerate(modes):
  ni=2*i;ti=ni+1
  if mode!="separate":mr[ni]=ar[ni]
  if mode=="stick":mr[ti]=ar[ti]
  elif "slip"in mode:mr[ti,ni]=mur[i]
 try:b=np.linalg.inv(matrix)
 except np.linalg.LinAlgError:return{"schema_version":"worldmodel-operator-perturbation-reachability/1.0","status":"abstained_singular_center_mode","impulse_hull":None,"continuous_operator_certified":False,"authority":authority}
 ebound=np.abs(b)@mr;rho=float(np.max(np.sum(ebound,axis=1)))
 if rho>=contraction_limit:return{"schema_version":"worldmodel-operator-perturbation-reachability/1.0","status":"abstained_contraction","impulse_hull":None,"operator_spd_margin":spd_margin,"contraction_factor":rho,"continuous_operator_certified":False,"authority":authority}
 k=b@route;x0=k@d0;forcing=np.abs(b)@mr@np.abs(x0);demand=np.abs(k)@dr;radius=float(np.max(forcing+demand)/(1-rho));xh=np.stack((x0-radius,x0+radius),1);w0=a0@x0-d0;wr=np.abs(a0)@np.full(len(a0),radius)+ar@np.abs(x0)+np.sum(ar,axis=1)*radius+dr;wh=np.stack((w0-wr,w0+wr),1);margins=[]
 for i,mode in enumerate(modes):
  ni=2*i;ti=ni+1
  if mode=="separate":margins.append(wh[ni,0])
  else:margins.append(xh[ni,0])
  if mode=="stick":margins.extend((mui[i,0]*xh[ni,0]-xh[ti,1],mui[i,0]*xh[ni,0]+xh[ti,0]))
  elif mode=="positive_slip":margins.append(-wh[ti,1])
  elif mode=="negative_slip":margins.append(wh[ti,0])
 minimum=float(min(margins))
 if minimum<support_margin:return{"schema_version":"worldmodel-operator-perturbation-reachability/1.0","status":"abstained_mode_boundary","impulse_hull":None,"operator_spd_margin":spd_margin,"contraction_factor":rho,"perturbation_radius":radius,"minimum_mode_margin":minimum,"continuous_operator_certified":False,"authority":authority}
 return{"schema_version":"worldmodel-operator-perturbation-reachability/1.0","status":"certified_operator_perturbation_box","impulse_hull":xh,"contact_velocity_hull":wh,"selected_modes":modes,"center_impulse":x0,"operator_norm_bound":norm_bound,"operator_spd_margin":spd_margin,"contraction_factor":rho,"perturbation_radius":radius,"minimum_mode_margin":minimum,"continuous_demand_certified":True,"continuous_friction_certified":True,"continuous_operator_certified":True,"authority":authority}
__all__=["certify_operator_perturbation_box"]
