"""Pose-derived interval Jacobians for planar revolute serial chains."""
from __future__ import annotations
import math
import numpy as np
from .contracts import ContractValidationError
from .full_inertia_operator_bounds import certify_full_inertia_contact_box

def _trig(interval,kind):
 lo,hi=map(float,interval)
 if hi-lo>=2*math.pi:return np.array([-1.,1.])
 values=[math.sin(lo)if kind=="sin"else math.cos(lo),math.sin(hi)if kind=="sin"else math.cos(hi)];offset=math.pi/2 if kind=="sin"else 0.;k0=math.ceil((lo-offset)/math.pi);k1=math.floor((hi-offset)/math.pi)
 for k in range(k0,k1+1):
  x=offset+k*math.pi;values.append(math.sin(x)if kind=="sin"else math.cos(x))
 return np.array([min(values),max(values)])
def _mul(a,b):
 x=np.multiply.outer(a,b).ravel();return np.array([x.min(),x.max()])
def derive_planar_contact_jacobian_intervals(joint_intervals,link_length_intervals,contact_links):
 qi=np.asarray(joint_intervals,float);li=np.asarray(link_length_intervals,float);links=np.asarray(contact_links,int)
 if qi.ndim!=2 or qi.shape[1]!=2 or len(qi)==0 or li.shape!=qi.shape or links.ndim!=1 or len(links)==0 or not np.isfinite(qi).all()or not np.isfinite(li).all()or np.any(qi[:,1]<qi[:,0])or np.any(li[:,1]<li[:,0])or np.any(li<=0)or np.any(links<0)or np.any(links>=len(qi))or len(set(links.tolist()))!=len(links):raise ContractValidationError("planar kinematic intervals differ")
 theta=np.cumsum(qi,axis=0);sines=[_trig(x,"sin")for x in theta];cosines=[_trig(x,"cos")for x in theta];jac=np.zeros((2*len(links),len(qi),2))
 for c,p in enumerate(links):
  for k in range(p+1):
   sx=np.zeros(2);cy=np.zeros(2)
   for r in range(k,p+1):sx+=_mul(li[r],sines[r]);cy+=_mul(li[r],cosines[r])
   jac[2*c,k]=[-sx[1],-sx[0]];jac[2*c+1,k]=cy
 authority={"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
 return{"schema_version":"worldmodel-planar-pose-jacobian/1.0","status":"derived_pose_jacobian_intervals","jacobian_intervals":jac,"provenance":{"formula":"planar serial endpoint Jacobian from cumulative joint angles","joint_intervals":qi.copy(),"link_length_intervals":li.copy(),"contact_links":links.copy(),"contact_coordinates":"world_xy_interleaved","trigonometric_bounds":"endpoint_and_critical_point_exact_scalar_ranges","dependency_model":"interval_independent_conservative"},"authority":authority}
def certify_pose_derived_contact_box(joint_intervals,link_length_intervals,contact_links,inertia_intervals,compliance_interval,demand_intervals,friction_intervals,**policy):
 derived=derive_planar_contact_jacobian_intervals(joint_intervals,link_length_intervals,contact_links);cert=certify_full_inertia_contact_box(derived["jacobian_intervals"],inertia_intervals,compliance_interval,demand_intervals,friction_intervals,**policy)
 if cert["status"]!="certified_full_inertia_contact_box":return{"schema_version":"worldmodel-pose-derived-contact/1.0","status":"abstained_pose_derived_reachability","impulse_hull":None,"derived_jacobian":derived,"contact_certificate":cert,"authority":derived["authority"]}
 return{"schema_version":"worldmodel-pose-derived-contact/1.0","status":"certified_pose_derived_contact_box","impulse_hull":cert["impulse_hull"],"derived_jacobian":derived,"contact_certificate":cert,"authority":derived["authority"]}
__all__=["derive_planar_contact_jacobian_intervals","certify_pose_derived_contact_box"]
