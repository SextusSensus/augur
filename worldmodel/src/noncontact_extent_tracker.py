"""Frame-covariant SPD extent tracking over noncontact point observations."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError
from .noncontact_obstacle_tracker import initialize_noncontact_obstacle_tracker,update_noncontact_obstacle_tracker

def _authority():return{"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
def _spd_function(matrix,function):
 values,vectors=np.linalg.eigh((matrix+matrix.T)/2);return(vectors*function(values))@vectors.T
def _canonical_axes(tensor):
 values,vectors=np.linalg.eigh((tensor+tensor.T)/2);order=np.argsort(values)[::-1];values=values[order];vectors=vectors[:,order]
 for j in range(3):
  i=int(np.argmax(np.abs(vectors[:,j])))
  if vectors[i,j]<0:vectors[:,j]*=-1
 if np.linalg.det(vectors)<0:vectors[:,-1]*=-1
 return vectors,np.sqrt(values)
def initialize_noncontact_extent_tracker():return{"schema_version":"worldmodel-noncontact-extent-tracker/1.0","motion_tracker":initialize_noncontact_obstacle_tracker(),"extent_states":{},"authority":_authority()}
def update_noncontact_extent_tracker(previous,timestamp,detections,sampling_design_scale=3.,minimum_axis=1e-4,extent_process_std=.01,**motion_policy):
 if previous.get("schema_version")!="worldmodel-noncontact-extent-tracker/1.0"or not isinstance(detections,list):raise ContractValidationError("extent tracker population differs")
 scale=float(sampling_design_scale);floor=float(minimum_axis);process=float(extent_process_std)
 if not np.isfinite(scale)or scale<=0 or not np.isfinite(floor)or floor<=0 or not np.isfinite(process)or process<0:raise ContractValidationError("extent tracker policy differs")
 converted=[];instant={};seen=set()
 for d in detections:
  did=d.get("detection_id");bi=d.get("body_index");points=np.asarray(d.get("points_world"),float);pcov=np.asarray(d.get("point_covariance"),float);evar=float(d.get("extent_log_variance",np.nan))
  if not isinstance(did,str)or not did or did in seen or not isinstance(bi,int)or isinstance(bi,bool)or bi<0 or points.ndim!=2 or points.shape[1:]!=(3,)or len(points)<6 or not np.isfinite(points).all()or pcov.shape!=(3,3)or not np.isfinite(pcov).all()or not np.allclose(pcov,pcov.T,rtol=0,atol=1e-12)or np.min(np.linalg.eigvalsh(pcov))<-1e-12 or not np.isfinite(evar)or evar<=0:raise ContractValidationError("extent observation differs")
  seen.add(did);center=np.mean(points,axis=0);centered=points-center;raw=scale*(centered.T@centered/len(points)-pcov);values,vectors=np.linalg.eigh((raw+raw.T)/2);values=np.maximum(values,floor*floor);tensor=(vectors*values)@vectors.T;instant[did]=(tensor,evar);axes=np.sqrt(values);converted.append({"detection_id":did,"body_index":bi,"center_world":center,"center_covariance":pcov/len(points),"radius_mean":float(np.max(axes)),"radius_var":float(evar)})
 motion=update_noncontact_obstacle_tracker(previous["motion_tracker"],timestamp,converted,**motion_policy);old=previous["extent_states"];states={}
 association={x["detection_id"]:x["track_id"]for x in motion["associations"]}
 for track in motion["tracks"]:
  tid=track["track_id"]
  if tid in old:state={"extent_tensor":np.asarray(old[tid]["extent_tensor"]),"log_variance":float(old[tid]["log_variance"]+process*process*(motion["time"]-previous["motion_tracker"]["time"]))}
  else:state=None
  matched=next((did for did,t in association.items()if t==tid),None)
  if matched is not None:
   obs,var=instant[matched]
   if state is None:state={"extent_tensor":obs,"log_variance":var}
   else:
    gain=state["log_variance"]/(state["log_variance"]+var);log_old=_spd_function(state["extent_tensor"],np.log);log_obs=_spd_function(obs,np.log);state={"extent_tensor":_spd_function((1-gain)*log_old+gain*log_obs,np.exp),"log_variance":float((1-gain)*state["log_variance"])}
  if state is not None:states[tid]=state
 beliefs=[]
 for track in motion["tracks"]:
  tid=track["track_id"]
  if tid not in states:continue
  tensor=states[tid]["extent_tensor"];rotation,axes=_canonical_axes(tensor);beliefs.append({"obstacle_id":tid,"body_index":track["body_index"],"center_world":track["state_mean"][:3],"velocity_world":track["state_mean"][3:],"center_covariance":track["state_covariance"][:3,:3],"velocity_covariance":track["state_covariance"][3:,3:],"extent_tensor_world":tensor,"extent_log_variance":states[tid]["log_variance"],"orientation_world":rotation,"semi_axes_mean":axes,"semi_axes_std":np.full(3,float(np.max(axes)*np.sqrt(states[tid]["log_variance"]))),"missed_steps":track["missed_steps"],"proposal_only":True,"authority":_authority()})
 beliefs.sort(key=lambda x:x["obstacle_id"])
 return{"schema_version":"worldmodel-noncontact-extent-tracker/1.0","motion_tracker":motion,"extent_states":states,"ellipsoid_beliefs":beliefs,"retired_track_ids":motion["retired_track_ids"],"authority":_authority()}
__all__=["initialize_noncontact_extent_tracker","update_noncontact_extent_tracker"]
