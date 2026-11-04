"""Three-orientation angular-acceleration inference over identifiable extents."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError
from .extent_rotation_state_estimator import initialize_extent_rotation_estimator,update_extent_rotation_estimator

def _authority():return{"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
def initialize_extent_angular_acceleration_estimator():return{"schema_version":"worldmodel-extent-angular-acceleration-estimator/1.0","time":0.,"rotation_estimator":initialize_extent_rotation_estimator(),"acceleration_states":{},"retired_track_ids":[],"authority":_authority()}
def update_extent_angular_acceleration_estimator(previous,timestamp,extent_beliefs,angular_acceleration_process_std=.5,**rotation_policy):
 if previous.get("schema_version")!="worldmodel-extent-angular-acceleration-estimator/1.0":raise ContractValidationError("angular acceleration population differs")
 process=float(angular_acceleration_process_std);time=float(timestamp);dt=time-float(previous["time"])
 if not np.isfinite(process)or process<0 or not np.isfinite(time)or dt<=0:raise ContractValidationError("angular acceleration policy differs")
 rotation=update_extent_rotation_estimator(previous["rotation_estimator"],time,extent_beliefs,**rotation_policy);states={};old_states=previous["acceleration_states"]
 for oid,state in rotation["states"].items():
  old=old_states.get(oid);missed=int(state["missed_steps"]);observations=int(state.get("orientation_observations",0));velocity=np.asarray(state["angular_velocity_world"],float);velocity_cov=np.asarray(state["angular_velocity_covariance"],float)
  if state["status"]=="rotation_unidentifiable":status="rotation_unidentifiable";acceleration=np.zeros(3);cov=np.eye(3)*process*process;samples=0;streak=0
  elif observations<2:status="insufficient_angular_history";acceleration=np.zeros(3);cov=np.eye(3)*process*process;samples=0;streak=0
  elif missed>0:
   status="predicted_acceleration_during_occlusion";acceleration=np.zeros(3)if old is None else np.asarray(old["angular_acceleration_world"]);cov=(np.eye(3)*process*process if old is None else np.asarray(old["angular_acceleration_covariance"]))+np.eye(3)*process*process*dt;samples=0 if old is None else int(old["velocity_samples"]);streak=0
  elif old is None or int(old.get("observed_velocity_streak",0))==0:
   status="insufficient_acceleration_history"if old is None or int(old.get("velocity_samples",0))==0 else"insufficient_acceleration_reacquisition_history";acceleration=np.zeros(3)if old is None else np.asarray(old["angular_acceleration_world"]);cov=np.eye(3)*process*process if old is None else np.asarray(old["angular_acceleration_covariance"])+np.eye(3)*process*process*dt;samples=1 if old is None else int(old["velocity_samples"]);streak=1
  else:
   raw=(velocity-np.asarray(old["last_observed_angular_velocity_world"]))/dt;measurement_cov=(velocity_cov+np.asarray(old["last_observed_angular_velocity_covariance"]))/(dt*dt);prior_cov=np.asarray(old["angular_acceleration_covariance"])+np.eye(3)*process*process*dt;k=prior_cov@np.linalg.pinv(prior_cov+measurement_cov);acceleration=np.asarray(old["angular_acceleration_world"])+k@(raw-np.asarray(old["angular_acceleration_world"]));cov=(np.eye(3)-k)@prior_cov;status="estimated_angular_acceleration";samples=int(old["velocity_samples"])+1;streak=int(old["observed_velocity_streak"])+1
  output_velocity=velocity+.5*acceleration*dt if status=="estimated_angular_acceleration"else velocity
  states[oid]={**state,"status":status,"angular_velocity_world":output_velocity,"angular_acceleration_world":acceleration,"angular_acceleration_covariance":cov,"velocity_samples":samples,"observed_velocity_streak":streak,"last_observed_angular_velocity_world":velocity,"last_observed_angular_velocity_covariance":velocity_cov,"authority":_authority()}
 return{"schema_version":"worldmodel-extent-angular-acceleration-estimator/1.0","time":time,"rotation_estimator":rotation,"acceleration_states":states,"retired_track_ids":rotation["retired_track_ids"],"authority":_authority()}
__all__=["initialize_extent_angular_acceleration_estimator","update_extent_angular_acceleration_estimator"]
