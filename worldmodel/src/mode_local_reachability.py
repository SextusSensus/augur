"""Exact affine demand-box reachability inside a certified Coulomb mode."""
from __future__ import annotations
import numpy as np
from .active_set_multicontact import solve_active_set_multicontact
from .contracts import ContractValidationError

def _linear_hull(matrix,intervals):
 lo=intervals[:,0];hi=intervals[:,1];lower=np.sum(np.where(matrix>=0,matrix*lo,matrix*hi),axis=1);upper=np.sum(np.where(matrix>=0,matrix*hi,matrix*lo),axis=1);return np.stack((lower,upper),1)
def _mode_system(a,mu,modes):
 n=len(a);matrix=np.zeros_like(a);route=np.zeros_like(a);row=0
 for i,mode in enumerate(modes):
  ni=2*i;ti=ni+1
  if mode=="separate":matrix[row,ni]=1;row+=1;matrix[row,ti]=1;row+=1
  elif mode=="stick":matrix[row]=a[ni];route[row,ni]=1;row+=1;matrix[row]=a[ti];route[row,ti]=1;row+=1
  else:matrix[row]=a[ni];route[row,ni]=1;row+=1;matrix[row,ti]=1;matrix[row,ni]=-mu[i]if mode=="positive_slip"else mu[i];row+=1
 return matrix,route
def certify_mode_local_demand_box(operator,demand_intervals,friction,support_margin=1e-8,mode_budget=256):
 a=np.asarray(operator,float);di=np.asarray(demand_intervals,float);mu=np.asarray(friction,float);authority={"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
 if a.ndim!=2 or a.shape[0]!=a.shape[1]or len(a)==0 or len(a)%2 or di.shape!=(len(a),2)or mu.shape!=(len(a)//2,)or not np.isfinite(a).all()or not np.isfinite(di).all()or not np.isfinite(mu).all()or np.any(di[:,1]<di[:,0])or np.any(mu<0)or not np.isfinite(support_margin)or support_margin<=0:raise ContractValidationError("mode-local reachability inputs differ")
 center=di.mean(1);selected=solve_active_set_multicontact(a,center,mu,mode_budget)
 if selected["status"]!="accepted_active_set_impulse":return{"schema_version":"worldmodel-mode-local-reachability/1.0","status":"abstained_center_mode","impulse_hull":None,"authority":authority}
 modes=selected["selected_modes"];matrix,route=_mode_system(a,mu,modes)
 try:k=np.linalg.solve(matrix,route)
 except np.linalg.LinAlgError:return{"schema_version":"worldmodel-mode-local-reachability/1.0","status":"abstained_singular_mode","impulse_hull":None,"authority":authority}
 wmap=a@k-np.eye(len(a));xh=_linear_hull(k,di);wh=_linear_hull(wmap,di);margins=[]
 for i,mode in enumerate(modes):
  ni=2*i;ti=ni+1
  if mode=="separate":margins.append(wh[ni,0])
  else:margins.append(xh[ni,0])
  if mode=="stick":margins.extend((mu[i]*xh[ni,0]-xh[ti,1],mu[i]*xh[ni,0]+xh[ti,0]))
  elif mode=="positive_slip":margins.append(-wh[ti,1])
  elif mode=="negative_slip":margins.append(wh[ti,0])
 minimum=float(min(margins))
 if minimum<support_margin:return{"schema_version":"worldmodel-mode-local-reachability/1.0","status":"abstained_mode_boundary","impulse_hull":None,"selected_modes":modes,"minimum_mode_margin":minimum,"continuous_demand_certified":False,"authority":authority}
 return{"schema_version":"worldmodel-mode-local-reachability/1.0","status":"certified_mode_local_demand_box","impulse_hull":xh,"contact_velocity_hull":wh,"impulse_map":k,"contact_velocity_map":wmap,"selected_modes":modes,"minimum_mode_margin":minimum,"continuous_demand_certified":True,"fixed_friction":mu.copy(),"authority":authority}
__all__=["certify_mode_local_demand_box"]
