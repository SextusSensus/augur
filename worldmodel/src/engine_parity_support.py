"""Engine-specific speed support for native contact parity claims."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError

def calibrate_speed_support(records,target_relative_error=.005,safety_margin=.05):
 if not records or not 0<target_relative_error<1 or safety_margin<0:raise ContractValidationError("engine support calibration policy differs")
 grouped={}
 for record in records:
  dt=float(record["timestep_seconds"]);residual=float(record["residual_normal_speed"])
  if not np.isfinite(dt)or dt<=0 or not np.isfinite(residual)or residual<0:raise ContractValidationError("engine support record differs")
  grouped.setdefault(dt,[]).append(residual)
 policy={"target_relative_error":target_relative_error,"safety_margin":safety_margin,"timesteps":{}}
 for dt,values in grouped.items():
  upper=(1+safety_margin)*max(values);policy["timesteps"][repr(dt)]={"timestep_seconds":dt,"source_cases":len(values),"residual_speed_upper":upper,"minimum_closing_speed":upper/target_relative_error}
 return policy
def assess_speed_support(closing_speed,timestep,policy):
 if not np.isfinite(closing_speed)or closing_speed<0 or not np.isfinite(timestep)or timestep<=0 or set(policy)!={"target_relative_error","safety_margin","timesteps"}:raise ContractValidationError("engine support query differs")
 matches=[x for x in policy["timesteps"].values()if abs(x["timestep_seconds"]-timestep)<=1e-15]
 if len(matches)!=1:raise ContractValidationError("engine support timestep is uncalibrated")
 entry=matches[0];authority={"runtime_active":False,"command_executed":False,"hardware_approved":False}
 if closing_speed<entry["minimum_closing_speed"]:return{"status":"abstained_native_parity_unsupported","parity_supported":False,"parity_record":None,"minimum_closing_speed":entry["minimum_closing_speed"],"authority":authority}
 return{"status":"native_parity_supported","parity_supported":True,"parity_record":{"closing_speed":closing_speed,"timestep_seconds":timestep},"minimum_closing_speed":entry["minimum_closing_speed"],"authority":authority}
def calibrate_displacement_support(records,target_relative_error=.005,safety_margin=.05):
 if not records or not 0<target_relative_error<1 or safety_margin<0:raise ContractValidationError("displacement support calibration policy differs")
 displacements=[];timesteps=set()
 for record in records:
  dt=float(record["timestep_seconds"]);speed=float(record["residual_normal_speed"])
  if not np.isfinite(dt)or dt<=0 or not np.isfinite(speed)or speed<0:raise ContractValidationError("displacement support record differs")
  displacements.append(dt*speed);timesteps.add(dt)
 upper=(1+safety_margin)*max(displacements);return{"target_relative_error":target_relative_error,"safety_margin":safety_margin,"residual_displacement_upper":upper,"calibrated_timesteps":sorted(timesteps),"source_cases":len(records)}
def assess_displacement_support(closing_speed,timestep,policy):
 required={"target_relative_error","safety_margin","residual_displacement_upper","calibrated_timesteps","source_cases"}
 if set(policy)!=required or not np.isfinite(closing_speed)or closing_speed<0 or not np.isfinite(timestep)or timestep<=0 or not any(abs(timestep-x)<=1e-15 for x in policy["calibrated_timesteps"]):raise ContractValidationError("displacement support query differs")
 threshold=policy["residual_displacement_upper"]/(policy["target_relative_error"]*timestep);authority={"runtime_active":False,"command_executed":False,"hardware_approved":False}
 if closing_speed<threshold:return{"status":"abstained_native_parity_unsupported","parity_supported":False,"parity_record":None,"minimum_closing_speed":threshold,"authority":authority}
 return{"status":"native_parity_supported","parity_supported":True,"parity_record":{"closing_speed":closing_speed,"timestep_seconds":timestep},"minimum_closing_speed":threshold,"authority":authority}
__all__=["calibrate_speed_support","assess_speed_support","calibrate_displacement_support","assess_displacement_support"]
