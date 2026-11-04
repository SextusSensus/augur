"""Lie-group pose kinematics with explicit compensated Cartesian accumulation."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError
from .lie_group_pose import so3_exp

def _authority():return{"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
def _valid_rotation(r):return r.shape==(3,3)and np.isfinite(r).all()and np.max(np.abs(r.T@r-np.eye(3)))<=1e-10 and abs(np.linalg.det(r)-1.)<=1e-10
def initialize_compensated_spatial_pose(position,rotation):
 p=np.asarray(position,float);r=np.asarray(rotation,float)
 if p.shape!=(3,)or not np.isfinite(p).all()or not _valid_rotation(r):raise ContractValidationError("compensated spatial pose differs")
 return{"schema_version":"worldmodel-compensated-spatial-pose/1.0","status":"initialized_compensated_spatial_pose","step":0,"time":0.,"position":p.copy(),"position_compensation":np.zeros(3),"rotation":r.copy(),"authority":_authority()}
def advance_compensated_spatial_pose(previous,linear_velocity_world,angular_velocity_body,dt):
 if not isinstance(previous,dict)or previous.get("schema_version")!="worldmodel-compensated-spatial-pose/1.0"or not isinstance(previous.get("step"),int)or previous["step"]<0 or not np.isfinite(previous.get("time",np.nan)):raise ContractValidationError("previous compensated pose differs")
 p=np.asarray(previous.get("position"),float);c=np.asarray(previous.get("position_compensation"),float);r=np.asarray(previous.get("rotation"),float);v=np.asarray(linear_velocity_world,float);w=np.asarray(angular_velocity_body,float)
 if p.shape!=(3,)or c.shape!=(3,)or v.shape!=(3,)or w.shape!=(3,)or not all(np.isfinite(x).all()for x in(p,c,v,w))or not _valid_rotation(r)or not np.isfinite(dt)or dt<=0:raise ContractValidationError("compensated pose transition differs")
  # Explicit Kahan state makes the lost low-order translation observable.
 y=dt*v-c;pn=p+y;cn=(pn-p)-y;rn=r@so3_exp(dt*w);orth=float(np.max(np.abs(rn.T@rn-np.eye(3))));det=float(abs(np.linalg.det(rn)-1.))
 return{"schema_version":"worldmodel-compensated-spatial-pose/1.0","status":"advanced_compensated_spatial_pose","step":previous["step"]+1,"time":float(previous["time"]+dt),"position":pn,"position_compensation":cn,"rotation":rn,"transition":{"dt":float(dt),"linear_velocity_world":v.copy(),"angular_velocity_body":w.copy(),"compensation_norm":float(np.linalg.norm(cn)),"orthogonality_residual":orth,"determinant_residual":det},"authority":_authority()}
__all__=["initialize_compensated_spatial_pose","advance_compensated_spatial_pose"]
