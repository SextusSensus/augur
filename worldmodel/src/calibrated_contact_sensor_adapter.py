"""Fuse calibrated nonvisual contact sensors into structured uncertain detections."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError

def _authority():return{"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
def adapt_calibrated_contact_measurements(frame_id,frame_time,measurements,max_age=.05,future_tolerance=.002,
        tactile_activation_threshold=.5,minimum_normal_force=.1,consistency_gate=4.):
 if not isinstance(frame_id,str)or not frame_id or not np.isfinite(frame_time)or not isinstance(measurements,list):raise ContractValidationError("contact sensor frame differs")
 accepted=[];rejected=[]
 for m in sorted(measurements,key=lambda x:x.get("sensor_id",'')):
  sid=m.get("sensor_id");mod=m.get("modality");hint=m.get("contact_hint");a=m.get("body_a");b=m.get("body_b");ts=float(m.get("timestamp",np.nan));pose=m.get("sensor_pose_world",{});p0=np.asarray(pose.get("position"),float);r=np.asarray(pose.get("rotation"),float);pl=np.asarray(m.get("point_sensor"),float);nl=np.asarray(m.get("normal_sensor"),float);gap=float(m.get("gap",np.nan));ps=float(m.get("position_std",np.nan));ns=float(m.get("normal_std_radians",np.nan));gs=float(m.get("gap_std",np.nan))
  if not isinstance(sid,str)or not sid or mod not in{"tactile","force_torque","proximity"}or not isinstance(hint,str)or not hint or not isinstance(a,int)or isinstance(a,bool)or not isinstance(b,int)or isinstance(b,bool)or b==a or b< -1 or p0.shape!=(3,)or r.shape!=(3,3)or pl.shape!=(3,)or nl.shape!=(3,)or np.linalg.norm(nl)<=1e-15 or min(ps,ns,gs)<=0 or not np.isfinite([ts,gap,ps,ns,gs]).all()or np.max(np.abs(r.T@r-np.eye(3)))>1e-8 or np.linalg.det(r)<0:raise ContractValidationError("calibrated contact measurement differs")
  age=frame_time-ts
  if age>max_age or age< -future_tolerance:rejected.append({"sensor_id":sid,"reason":"timestamp_out_of_window"});continue
  if mod=="tactile"and float(m.get("activation",0.))<tactile_activation_threshold:rejected.append({"sensor_id":sid,"reason":"inactive_tactile"});continue
  if mod=="force_torque"and float(m.get("normal_force",0.))<minimum_normal_force:rejected.append({"sensor_id":sid,"reason":"insufficient_normal_force"});continue
  point=p0+r@pl;normal=r@nl;normal/=np.linalg.norm(normal);accepted.append({"sensor_id":sid,"modality":mod,"contact_hint":hint,"body_a":a,"body_b":b,"point":point,"normal":normal,"gap":gap,"position_var":ps*ps,"normal_var":ns*ns,"gap_var":gs*gs,"age":age})
 groups={}
 for x in accepted:groups.setdefault((x["contact_hint"],x["body_a"],x["body_b"]),[]).append(x)
 detections=[];conflicts=[];fusion=[]
 for key,xs in sorted(groups.items()):
  worst=0.
  for i in range(len(xs)):
   for j in range(i):
    point=np.linalg.norm(xs[i]["point"]-xs[j]["point"])/np.sqrt(xs[i]["position_var"]+xs[j]["position_var"]);angle=np.arccos(np.clip(xs[i]["normal"]@xs[j]["normal"],-1.,1.))/np.sqrt(xs[i]["normal_var"]+xs[j]["normal_var"]);gap=abs(xs[i]["gap"]-xs[j]["gap"])/np.sqrt(xs[i]["gap_var"]+xs[j]["gap_var"]);worst=max(worst,float(np.sqrt(point*point+angle*angle+gap*gap)))
  if worst>consistency_gate:conflicts.append({"contact_hint":key[0],"body_a":key[1],"body_b":key[2],"sensor_ids":tuple(x["sensor_id"]for x in xs),"consistency_residual":worst});continue
  wp=np.asarray([1/x["position_var"]for x in xs]);wn=np.asarray([1/x["normal_var"]for x in xs]);wg=np.asarray([1/x["gap_var"]for x in xs]);point=sum(w*x["point"]for w,x in zip(wp,xs))/sum(wp);normal=sum(w*x["normal"]for w,x in zip(wn,xs));normal/=np.linalg.norm(normal);gap=sum(w*x["gap"]for w,x in zip(wg,xs))/sum(wg);d={"observation_id":f"{frame_id}:{key[0]}","body_a":key[1],"body_b":key[2],"point_world":point,"normal_b_to_a":normal,"gap":float(gap),"position_std":float(np.sqrt(1/sum(wp))),"normal_std_radians":float(np.sqrt(1/sum(wn))),"gap_std":float(np.sqrt(1/sum(wg)))};detections.append(d);fusion.append({"observation_id":d["observation_id"],"sensor_ids":tuple(x["sensor_id"]for x in xs),"modalities":tuple(x["modality"]for x in xs),"consistency_residual":worst})
 return{"schema_version":"worldmodel-calibrated-contact-sensor-adapter/1.0","status":"partial_sensor_conflict"if conflicts else"accepted_calibrated_contact_measurements","detections":detections,"fusion":fusion,"conflicts":conflicts,"rejected_measurements":rejected,"frame_id":frame_id,"frame_time":float(frame_time),"authority":_authority()}

__all__=["adapt_calibrated_contact_measurements"]
