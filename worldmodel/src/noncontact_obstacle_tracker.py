"""Deterministic Gaussian tracking of spherical noncontact obstacle beliefs."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError

def _authority():return{"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
def initialize_noncontact_obstacle_tracker():
 return{"schema_version":"worldmodel-noncontact-obstacle-tracker/1.0","step":0,"time":0.0,"next_track_index":0,"tracks":[],"retired_track_ids":[],"authority":_authority()}
def update_noncontact_obstacle_tracker(previous,timestamp,detections,process_acceleration_std=.5,process_radius_std=.01,association_gate=16.,maximum_missed_steps=3):
 if previous.get("schema_version")!="worldmodel-noncontact-obstacle-tracker/1.0"or not isinstance(detections,list):raise ContractValidationError("obstacle tracker population differs")
 time=float(timestamp);dt=time-float(previous["time"]);pa=float(process_acceleration_std);pr=float(process_radius_std);gate=float(association_gate)
 if not np.isfinite(time)or dt<=0 or not np.isfinite(pa)or pa<0 or not np.isfinite(pr)or pr<0 or not np.isfinite(gate)or gate<=0 or not isinstance(maximum_missed_steps,int)or isinstance(maximum_missed_steps,bool)or maximum_missed_steps<0:raise ContractValidationError("obstacle tracker policy differs")
 obs=[];seen=set()
 for d in detections:
  oid=d.get("detection_id");bi=d.get("body_index");c=np.asarray(d.get("center_world"),float);cov=np.asarray(d.get("center_covariance"),float);radius=float(d.get("radius_mean",np.nan));rv=float(d.get("radius_var",np.nan))
  if not isinstance(oid,str)or not oid or oid in seen or not isinstance(bi,int)or isinstance(bi,bool)or bi<0 or c.shape!=(3,)or cov.shape!=(3,3)or not np.isfinite(c).all()or not np.isfinite(cov).all()or not np.allclose(cov,cov.T,rtol=0,atol=1e-12)or np.min(np.linalg.eigvalsh(cov))<-1e-12 or not np.isfinite(radius)or radius<0 or not np.isfinite(rv)or rv<0:raise ContractValidationError("obstacle detection differs")
  seen.add(oid);obs.append({"detection_id":oid,"body_index":bi,"center":c,"cov":cov,"radius":radius,"radius_var":rv})
 obs.sort(key=lambda x:x["detection_id"]);f=np.block([[np.eye(3),dt*np.eye(3)],[np.zeros((3,3)),np.eye(3)]]);g=np.vstack((.5*dt*dt*np.eye(3),dt*np.eye(3)));q=(pa*pa)*(g@g.T);tracks=[]
 for old in sorted(previous["tracks"],key=lambda x:x["track_id"]):
  x=np.asarray(old["state_mean"],float);p=np.asarray(old["state_covariance"],float);tracks.append({**old,"state_mean":f@x,"state_covariance":f@p@f.T+q,"radius_var":float(old["radius_var"]+pr*pr*dt),"missed_steps":old["missed_steps"]+1})
 pairs=[]
 for i,t in enumerate(tracks):
  for j,o in enumerate(obs):
   if t["body_index"]!=o["body_index"]:continue
   s=t["state_covariance"][:3,:3]+o["cov"];delta=o["center"]-t["state_mean"][:3];cost=float(delta@np.linalg.pinv(s)@delta)
   if cost<=gate:pairs.append((cost,t["track_id"],o["detection_id"],i,j))
 pairs.sort();used_t=set();used_o=set();associations=[]
 for cost,_,_,i,j in pairs:
  if i in used_t or j in used_o:continue
  t=tracks[i];o=obs[j];h=np.hstack((np.eye(3),np.zeros((3,3))));s=h@t["state_covariance"]@h.T+o["cov"];k=t["state_covariance"]@h.T@np.linalg.pinv(s);innovation=o["center"]-h@t["state_mean"];t["state_mean"]=t["state_mean"]+k@innovation;t["state_covariance"]=(np.eye(6)-k@h)@t["state_covariance"];kr=t["radius_var"]/(t["radius_var"]+o["radius_var"])if t["radius_var"]+o["radius_var"]>0 else 0.;t["radius_mean"]=float(t["radius_mean"]+kr*(o["radius"]-t["radius_mean"]));t["radius_var"]=float((1-kr)*t["radius_var"]);t["missed_steps"]=0;t["age_steps"]+=1;t["last_detection_id"]=o["detection_id"];used_t.add(i);used_o.add(j);associations.append({"detection_id":o["detection_id"],"track_id":t["track_id"],"mahalanobis_squared":cost})
 next_index=int(previous["next_track_index"])
 for j,o in enumerate(obs):
  if j in used_o:continue
  tid=f"obstacle-track-{next_index:06d}";next_index+=1;p=np.zeros((6,6));p[:3,:3]=o["cov"];p[3:,3:]=np.eye(3)*pa*pa;tracks.append({"track_id":tid,"body_index":o["body_index"],"state_mean":np.r_[o["center"],np.zeros(3)],"state_covariance":p,"radius_mean":o["radius"],"radius_var":o["radius_var"],"age_steps":1,"missed_steps":0,"last_detection_id":o["detection_id"]});associations.append({"detection_id":o["detection_id"],"track_id":tid,"mahalanobis_squared":0.})
 retired=list(previous["retired_track_ids"]);kept=[]
 for t in tracks:
  if t["missed_steps"]>maximum_missed_steps:retired.append(t["track_id"])
  else:kept.append(t)
 kept.sort(key=lambda x:x["track_id"]);beliefs=[{"obstacle_id":t["track_id"],"body_index":t["body_index"],"center_world":t["state_mean"][:3],"velocity_world":t["state_mean"][3:],"center_covariance":t["state_covariance"][:3,:3],"velocity_covariance":t["state_covariance"][3:,3:],"radius_mean":t["radius_mean"],"radius_std":float(np.sqrt(t["radius_var"])),"missed_steps":t["missed_steps"],"last_detection_id":t["last_detection_id"],"proposal_only":True,"authority":_authority()}for t in kept]
 return{"schema_version":"worldmodel-noncontact-obstacle-tracker/1.0","step":previous["step"]+1,"time":time,"next_track_index":next_index,"tracks":kept,"obstacle_beliefs":beliefs,"associations":sorted(associations,key=lambda x:x["detection_id"]),"retired_track_ids":sorted(set(retired)),"authority":_authority()}
__all__=["initialize_noncontact_obstacle_tracker","update_noncontact_obstacle_tracker"]
