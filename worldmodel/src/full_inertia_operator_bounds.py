"""Full SPD articulated-inertia inverse and effective-operator intervals."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError
from .operator_perturbation_reachability import certify_operator_perturbation_box

def _mul(*intervals):
 values=np.array([1.])
 for interval in intervals:values=np.multiply.outer(values,np.asarray(interval,float)).ravel()
 return np.array([values.min(),values.max()])
def derive_full_inertia_operator_intervals(jacobian_intervals,inertia_intervals,compliance_interval,inverse_contraction_limit=.95,spd_margin_required=1e-8):
 ji=np.asarray(jacobian_intervals,float);hi=np.asarray(inertia_intervals,float);ci=np.asarray(compliance_interval,float);authority={"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
 if ji.ndim!=3 or ji.shape[2]!=2 or ji.shape[0]==0 or ji.shape[0]%2 or hi.shape!=(ji.shape[1],ji.shape[1],2)or ci.shape!=(2,)or not np.isfinite(ji).all()or not np.isfinite(hi).all()or not np.isfinite(ci).all()or np.any(ji[:,:,1]<ji[:,:,0])or np.any(hi[:,:,1]<hi[:,:,0])or ci[1]<ci[0]or ci[0]<0 or not np.allclose(hi[:,:,0],hi[:,:,0].T,rtol=0,atol=1e-12)or not np.allclose(hi[:,:,1],hi[:,:,1].T,rtol=0,atol=1e-12)or not 0<inverse_contraction_limit<1 or spd_margin_required<=0:raise ContractValidationError("full inertia intervals differ")
 h0=hi.mean(2);hr=(hi[:,:,1]-hi[:,:,0])/2;norm_bound=float(np.sqrt(np.max(np.sum(hr,axis=0))*np.max(np.sum(hr,axis=1))));spd_margin=float(np.min(np.linalg.eigvalsh(h0))-norm_bound)
 if spd_margin<spd_margin_required:return{"schema_version":"worldmodel-full-inertia-operator/1.0","status":"abstained_inertia_spd","operator_intervals":None,"inverse_inertia_intervals":None,"inertia_spd_margin":spd_margin,"authority":authority}
 b=np.linalg.inv(h0);q=np.abs(b)@hr;rho=float(np.max(np.sum(q,axis=1)))
 if rho>=inverse_contraction_limit:return{"schema_version":"worldmodel-full-inertia-operator/1.0","status":"abstained_inverse_contraction","operator_intervals":None,"inverse_inertia_intervals":None,"inertia_spd_margin":spd_margin,"inverse_contraction_factor":rho,"authority":authority}
 delta=np.linalg.solve(np.eye(len(h0))-q,q@np.abs(b));radius=np.maximum(delta,delta.T);inverse=np.stack((b-radius,b+radius),2);n=ji.shape[0];operator=np.zeros((n,n,2))
 for i in range(n):
  for j in range(i,n):
   bound=np.zeros(2)
   for k in range(ji.shape[1]):
    for l in range(ji.shape[1]):bound+=_mul(ji[i,k],inverse[k,l],ji[j,l])
   if i==j:bound+=ci
   operator[i,j]=operator[j,i]=bound
 provenance={"formula":"A=J H^-1 J^T + C I","contact_coordinates":n,"generalized_dofs":ji.shape[1],"jacobian_intervals":ji.copy(),"full_inertia_intervals":hi.copy(),"compliance_interval":ci.copy(),"inertia_norm_bound":norm_bound,"inertia_spd_margin":spd_margin,"inverse_contraction_factor":rho,"inverse_dependency_model":"entrywise_Neumann_majorant","operator_dependency_model":"elementwise_independent_conservative"}
 return{"schema_version":"worldmodel-full-inertia-operator/1.0","status":"derived_full_inertia_operator_intervals","operator_intervals":operator,"inverse_inertia_intervals":inverse,"provenance":provenance,"authority":authority}
def certify_full_inertia_contact_box(jacobian_intervals,inertia_intervals,compliance_interval,demand_intervals,friction_intervals,**policy):
 derived=derive_full_inertia_operator_intervals(jacobian_intervals,inertia_intervals,compliance_interval)
 if derived["status"]!="derived_full_inertia_operator_intervals":return{"schema_version":"worldmodel-full-inertia-contact-certificate/1.0","status":"abstained_full_inertia_derivation","impulse_hull":None,"derived_operator":derived,"reachability":None,"authority":derived["authority"]}
 reach=certify_operator_perturbation_box(derived["operator_intervals"],demand_intervals,friction_intervals,**policy)
 if reach["status"]!="certified_operator_perturbation_box":return{"schema_version":"worldmodel-full-inertia-contact-certificate/1.0","status":"abstained_full_inertia_reachability","impulse_hull":None,"derived_operator":derived,"reachability":reach,"authority":derived["authority"]}
 return{"schema_version":"worldmodel-full-inertia-contact-certificate/1.0","status":"certified_full_inertia_contact_box","impulse_hull":reach["impulse_hull"],"derived_operator":derived,"reachability":reach,"authority":derived["authority"]}
__all__=["derive_full_inertia_operator_intervals","certify_full_inertia_contact_box"]
