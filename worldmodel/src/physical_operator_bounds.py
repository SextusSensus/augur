"""Physical interval derivation for A = J H^-1 J^T + compliance I."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError
from .operator_perturbation_reachability import certify_operator_perturbation_box

def _mul(*intervals):
 values=np.array([1.])
 for interval in intervals:values=np.multiply.outer(values,np.asarray(interval,float)).ravel()
 return np.array([values.min(),values.max()])
def derive_effective_operator_intervals(jacobian_intervals,generalized_inertia_intervals,compliance_interval):
 ji=np.asarray(jacobian_intervals,float);hi=np.asarray(generalized_inertia_intervals,float);ci=np.asarray(compliance_interval,float)
 if ji.ndim!=3 or ji.shape[2]!=2 or ji.shape[0]==0 or ji.shape[0]%2 or hi.shape!=(ji.shape[1],2)or ci.shape!=(2,)or not np.isfinite(ji).all()or not np.isfinite(hi).all()or not np.isfinite(ci).all()or np.any(ji[:,:,1]<ji[:,:,0])or np.any(hi[:,1]<hi[:,0])or np.any(hi<=0)or ci[1]<ci[0]or ci[0]<0:raise ContractValidationError("physical operator intervals differ")
 inverse=np.stack((1/hi[:,1],1/hi[:,0]),1);n=ji.shape[0];operator=np.zeros((n,n,2))
 for i in range(n):
  for j in range(i,n):
   bound=np.zeros(2)
   for k in range(ji.shape[1]):bound+=_mul(ji[i,k],ji[j,k],inverse[k])
   if i==j:bound+=ci
   operator[i,j]=operator[j,i]=bound
 authority={"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
 return{"schema_version":"worldmodel-physical-operator-bounds/1.0","status":"derived_physical_operator_intervals","operator_intervals":operator,"provenance":{"formula":"A=J diag(H^-1) J^T + C I","contact_coordinates":n,"generalized_dofs":ji.shape[1],"jacobian_intervals":ji.copy(),"generalized_inertia_intervals":hi.copy(),"compliance_interval":ci.copy(),"interval_dependency_model":"elementwise_independent_conservative"},"authority":authority}
def certify_physical_contact_box(jacobian_intervals,generalized_inertia_intervals,compliance_interval,demand_intervals,friction_intervals,**policy):
 derived=derive_effective_operator_intervals(jacobian_intervals,generalized_inertia_intervals,compliance_interval);reach=certify_operator_perturbation_box(derived["operator_intervals"],demand_intervals,friction_intervals,**policy);authority=derived["authority"]
 if reach["status"]!="certified_operator_perturbation_box":return{"schema_version":"worldmodel-physical-contact-certificate/1.0","status":"abstained_physical_reachability","impulse_hull":None,"derived_operator":derived,"reachability":reach,"authority":authority}
 return{"schema_version":"worldmodel-physical-contact-certificate/1.0","status":"certified_physical_contact_box","impulse_hull":reach["impulse_hull"],"derived_operator":derived,"reachability":reach,"authority":authority}
__all__=["derive_effective_operator_intervals","certify_physical_contact_box"]
