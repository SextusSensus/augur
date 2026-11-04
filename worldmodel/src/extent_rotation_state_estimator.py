"""Symmetry-aware orientation and angular-velocity inference from SPD extents."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError
from .certified_rotating_ellipsoid_feedback import rotation_exponential

def _authority():return{"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
def _symmetries():
 out=[]
 for signs in ((1.,1.,1.),(1.,-1.,-1.),(-1.,1.,-1.),(-1.,-1.,1.)):
  out.append((np.diag(signs),(0,1,2)))
 return tuple(out)
SYMMETRIES=_symmetries()
def _so3_log(rotation):
 cosine=float(np.clip((np.trace(rotation)-1)/2,-1,1));theta=float(np.arccos(cosine))
 if theta<=1e-10:return .5*np.array([rotation[2,1]-rotation[1,2],rotation[0,2]-rotation[2,0],rotation[1,0]-rotation[0,1]])
 if np.pi-theta<=1e-7:
  values,vectors=np.linalg.eigh((rotation+np.eye(3))/2);axis=vectors[:,int(np.argmax(values))];i=int(np.argmax(np.abs(axis)));axis*=1 if axis[i]>=0 else-1;return theta*axis
 return theta/(2*np.sin(theta))*np.array([rotation[2,1]-rotation[1,2],rotation[0,2]-rotation[2,0],rotation[1,0]-rotation[0,1]])
def initialize_extent_rotation_estimator():return{"schema_version":"worldmodel-extent-rotation-estimator/1.0","time":0.,"states":{},"retired_track_ids":[],"authority":_authority()}
def update_extent_rotation_estimator(previous,timestamp,extent_beliefs,relative_axis_gap=.15,angular_process_std=.2,maximum_missed_steps=3):
 if previous.get("schema_version")!="worldmodel-extent-rotation-estimator/1.0"or not isinstance(extent_beliefs,list):raise ContractValidationError("rotation estimator population differs")
 time=float(timestamp);dt=time-float(previous["time"]);gap=float(relative_axis_gap);process=float(angular_process_std)
 if not np.isfinite(time)or dt<=0 or not np.isfinite(gap)or gap<=0 or gap>=1 or not np.isfinite(process)or process<0 or not isinstance(maximum_missed_steps,int)or isinstance(maximum_missed_steps,bool)or maximum_missed_steps<0:raise ContractValidationError("rotation estimator policy differs")
 seen=set();states={};retired=list(previous["retired_track_ids"])
 for belief in sorted(extent_beliefs,key=lambda x:x.get("obstacle_id","")):
  oid=belief.get("obstacle_id");tensor=np.asarray(belief.get("extent_tensor_world"),float);variance=float(belief.get("extent_log_variance",np.nan));missed=belief.get("missed_steps")
  if not isinstance(oid,str)or not oid or oid in seen or tensor.shape!=(3,3)or not np.isfinite(tensor).all()or not np.allclose(tensor,tensor.T,rtol=0,atol=1e-12)or np.min(np.linalg.eigvalsh(tensor))<=0 or not np.isfinite(variance)or variance<0 or not isinstance(missed,int)or isinstance(missed,bool)or missed<0:raise ContractValidationError("rotation extent belief differs")
  seen.add(oid);old=previous["states"].get(oid);values,vectors=np.linalg.eigh(tensor);order=np.argsort(values)[::-1];values=values[order];vectors=vectors[:,order];identifiable=bool(min((values[0]-values[1])/values[0],(values[1]-values[2])/values[1])>=gap)
  if np.linalg.det(vectors)<0:vectors[:,-1]*=-1
  if old is None:
   predicted=np.eye(3);omega=np.zeros(3);cov=np.eye(3)*max(variance/(dt*dt),process*process)
  else:
   omega=np.asarray(old["angular_velocity_world"],float);predicted=rotation_exponential(omega*dt)@np.asarray(old["orientation_world"],float);cov=np.asarray(old["angular_velocity_covariance"],float)+np.eye(3)*process*process*dt
  if not identifiable:
   states[oid]={"obstacle_id":oid,"status":"rotation_unidentifiable","extent_tensor_world":tensor,"orientation_world":predicted,"semi_axes_mean":np.sqrt(values),"angular_velocity_world":np.zeros(3),"angular_velocity_covariance":cov+np.eye(3)*variance/(dt*dt),"orientation_observations":0,"missed_steps":missed,"authority":_authority()};continue
  if missed>0 and old is not None:
   states[oid]={**old,"orientation_world":predicted,"angular_velocity_covariance":cov,"missed_steps":missed,"status":"predicted_rotation_during_occlusion","extent_tensor_world":tensor,"authority":_authority()};continue
  candidates=[]
  for symmetry,perm in SYMMETRIES:
   candidate=vectors@symmetry;axes=np.sqrt(values[list(perm)]);distance=float(np.arccos(np.clip((np.trace(predicted.T@candidate)-1)/2,-1,1)));candidates.append((distance,tuple(perm),candidate,axes))
  _,_,orientation,axes=min(candidates,key=lambda x:(x[0],x[1]));observations=0 if old is None else int(old.get("orientation_observations",0));raw=np.zeros(3)if old is None else _so3_log(orientation@np.asarray(old["orientation_world"]).T)/dt;obs_var=max(variance/(dt*dt),1e-12);prior_var=float(np.max(np.diag(cov)))
  if observations==0:
   updated=np.zeros(3);updated_cov=cov;status="insufficient_angular_history"
  else:
   gain=prior_var/(prior_var+obs_var);updated=(1-gain)*omega+gain*raw;updated_cov=np.eye(3)*((1-gain)*prior_var);status="estimated_identifiable_rotation"
  states[oid]={"obstacle_id":oid,"status":status,"extent_tensor_world":tensor,"orientation_world":orientation,"semi_axes_mean":axes,"angular_velocity_world":updated,"angular_velocity_covariance":updated_cov,"orientation_observations":observations+1,"missed_steps":missed,"authority":_authority()}
 for oid,old in previous["states"].items():
  if oid in states:continue
  missed=int(old["missed_steps"])+1
  if missed>maximum_missed_steps:retired.append(oid);continue
  omega=np.asarray(old["angular_velocity_world"]);states[oid]={**old,"orientation_world":rotation_exponential(omega*dt)@np.asarray(old["orientation_world"]),"angular_velocity_covariance":np.asarray(old["angular_velocity_covariance"])+np.eye(3)*process*process*dt,"missed_steps":missed,"status":"predicted_rotation_during_occlusion","authority":_authority()}
 return{"schema_version":"worldmodel-extent-rotation-estimator/1.0","time":time,"states":states,"retired_track_ids":sorted(set(retired)),"authority":_authority()}
__all__=["SYMMETRIES","initialize_extent_rotation_estimator","update_extent_rotation_estimator"]
