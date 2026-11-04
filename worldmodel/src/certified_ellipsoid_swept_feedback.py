"""Robust feedback filtered by oriented-ellipsoid continuous sweeps."""
from __future__ import annotations
import numpy as np
from .certified_robust_feedback import certify_robust_velocity_feedback
from .contracts import ContractValidationError

def _authority():return{"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
def segment_minimum_ellipsoid_quadratic(relative_start,relative_end,shape_matrix):
 r0=np.asarray(relative_start,float);r1=np.asarray(relative_end,float);m=np.asarray(shape_matrix,float);d=r1-r0;den=float(d@m@d);tau=0. if den<=1e-30 else float(np.clip(-(r0@m@d)/den,0.,1.));closest=r0+tau*d;return float(closest@m@closest),tau,closest
def certify_ellipsoid_swept_robust_feedback(sensor_world,scenarios,action_library,target_velocities_world,dt,maximum_force_norm,maximum_torque_norm,contraction_rate,practical_slack,lyapunov_metrics,body_radii,obstacle_beliefs,safety_margin,confidence_sigma=3.,router_policy=None):
 bodies=sensor_world.get("observed_world",{}).get("temporal_world",{}).get("bodies");nb=0 if not isinstance(bodies,list)else len(bodies);radii=np.asarray(body_radii,float);margin=float(safety_margin);sigma=float(confidence_sigma)
 if nb<=0 or radii.shape!=(nb,)or not np.isfinite(radii).all()or np.any(radii<0)or not np.isfinite(margin)or margin<0 or not np.isfinite(sigma)or sigma<0 or not isinstance(obstacle_beliefs,list):raise ContractValidationError("ellipsoid swept population differs")
 obs=[];seen=set()
 for o in obstacle_beliefs:
  oid=o.get("obstacle_id");bi=o.get("body_index");c=np.asarray(o.get("center_world"),float);v=np.asarray(o.get("velocity_world"),float);cov=np.asarray(o.get("center_covariance"),float);vcov=np.asarray(o.get("velocity_covariance"),float);rot=np.asarray(o.get("orientation_world"),float);axes=np.asarray(o.get("semi_axes_mean"),float);astd=np.asarray(o.get("semi_axes_std"),float)
  if not isinstance(oid,str)or not oid or oid in seen or not isinstance(bi,int)or isinstance(bi,bool)or not 0<=bi<nb or c.shape!=(3,)or v.shape!=(3,)or cov.shape!=(3,3)or vcov.shape!=(3,3)or rot.shape!=(3,3)or axes.shape!=(3,)or astd.shape!=(3,)or not all(np.isfinite(x).all()for x in(c,v,cov,vcov,rot,axes,astd))or np.any(axes<=0)or np.any(astd<0):raise ContractValidationError("ellipsoid obstacle differs")
  if not np.allclose(rot.T@rot,np.eye(3),rtol=0,atol=1e-10)or abs(np.linalg.det(rot)-1)>1e-10:raise ContractValidationError("ellipsoid orientation differs")
  for x in(cov,vcov):
   if not np.allclose(x,x.T,rtol=0,atol=1e-12)or np.min(np.linalg.eigvalsh(x))<-1e-12:raise ContractValidationError("ellipsoid covariance differs")
  seen.add(oid);infl=sigma*(np.sqrt(max(0.,float(np.max(np.linalg.eigvalsh(cov)))))+dt*np.sqrt(max(0.,float(np.max(np.linalg.eigvalsh(vcov)))))+float(np.max(astd)));expanded=axes+radii[bi]+margin+infl;m=rot@np.diag(1/(expanded*expanded))@rot.T;obs.append({"obstacle_id":oid,"body_index":bi,"center":c,"next_center":c+dt*v,"expanded_axes":expanded,"shape_matrix":m,"uncertainty_inflation":infl})
 obs.sort(key=lambda x:x["obstacle_id"]);starts=np.asarray([b["pose"]["position"]for b in bodies]);initial=[float((starts[o["body_index"]]-o["center"])@o["shape_matrix"]@(starts[o["body_index"]]-o["center"])-1)for o in obs];base=certify_robust_velocity_feedback(sensor_world,scenarios,action_library,target_velocities_world,dt,maximum_force_norm,maximum_torque_norm,contraction_rate,practical_slack,confidence_sigma=confidence_sigma,router_policy=router_policy,lyapunov_metrics=lyapunov_metrics);accepted=[]
 if all(x>=0 for x in initial):
  for a in base["certified_actions"]:
   cert={};valid=True
   for sid,w in a["predicted_next_worlds"].items():
    ends=np.asarray([b["pose"]["position"]for b in w["bodies"]]);rows=[]
    for o in obs:
     value,tau,closest=segment_minimum_ellipsoid_quadratic(starts[o["body_index"]]-o["center"],ends[o["body_index"]]-o["next_center"],o["shape_matrix"]);rows.append({"obstacle_id":o["obstacle_id"],"minimum_quadratic":value,"quadratic_margin":value-1.,"minimizer_tau":tau,"closest_relative_vector":closest,"expanded_axes":o["expanded_axes"]});valid=valid and value>=1.
    cert[sid]=rows
   if valid:item=dict(a);item["ellipsoid_sweep_certificates"]=cert;accepted.append(item)
 accepted.sort(key=lambda x:(x["worst_next_lyapunov"],x["action_id"]));selected=None if not accepted else accepted[0];status="abstained_initial_ellipsoid_unsafe"if any(x<0 for x in initial)else("abstained_no_joint_clf_ellipsoid_action"if selected is None else"certified_ellipsoid_swept_feedback_proposal")
 return{"schema_version":"worldmodel-certified-ellipsoid-swept-feedback/1.0","status":status,"selected_action":selected,"safe_actions":accepted,"base_selected_action_id":None if base["selected_action"]is None else base["selected_action"]["action_id"],"obstacle_ids":tuple(o["obstacle_id"]for o in obs),"initial_quadratic_margins":np.asarray(initial),"planner_status":base["planner_status"],"planner_edges":base["planner_edges"],"scenario_simulations":base["scenario_simulations"],"proposal_only":True,"authority":_authority()}
__all__=["segment_minimum_ellipsoid_quadratic","certify_ellipsoid_swept_robust_feedback"]
