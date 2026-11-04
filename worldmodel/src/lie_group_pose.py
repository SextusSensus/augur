"""SE(3) pose kinematics using the SO(3) exponential map."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError

def _authority():return{"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
def _hat(x):return np.array([[0.,-x[2],x[1]],[x[2],0.,-x[0]],[-x[1],x[0],0.]])
def so3_exp(rotation_vector):
 x=np.asarray(rotation_vector,float)
 if x.shape!=(3,)or not np.isfinite(x).all():raise ContractValidationError("rotation vector differs")
 theta=float(np.linalg.norm(x));k=_hat(x);t2=theta*theta
 if theta<1e-4:a=1-t2/6+t2*t2/120-t2*t2*t2/5040;b=.5-t2/24+t2*t2/720-t2*t2*t2/40320
 else:a=np.sin(theta)/theta;b=(1-np.cos(theta))/t2
 return np.eye(3)+a*k+b*(k@k)

def _valid_rotation(r):return r.shape==(3,3)and np.isfinite(r).all()and np.max(np.abs(r.T@r-np.eye(3)))<=1e-10 and abs(np.linalg.det(r)-1.)<=1e-10
def initialize_spatial_pose(position,rotation):
 p=np.asarray(position,float);r=np.asarray(rotation,float)
 if p.shape!=(3,)or not np.isfinite(p).all()or not _valid_rotation(r):raise ContractValidationError("spatial pose differs")
 return{"schema_version":"worldmodel-spatial-pose/1.0","status":"initialized_spatial_pose","step":0,"time":0.,"position":p.copy(),"rotation":r.copy(),"authority":_authority()}

def advance_spatial_pose(previous,linear_velocity_world,angular_velocity_body,dt):
 if not isinstance(previous,dict)or previous.get("schema_version")!="worldmodel-spatial-pose/1.0"or not isinstance(previous.get("step"),int)or previous["step"]<0 or not np.isfinite(previous.get("time",np.nan)):raise ContractValidationError("previous spatial pose differs")
 p=np.asarray(previous.get("position"),float);r=np.asarray(previous.get("rotation"),float);v=np.asarray(linear_velocity_world,float);w=np.asarray(angular_velocity_body,float)
 if p.shape!=(3,)or not np.isfinite(p).all()or not _valid_rotation(r)or v.shape!=(3,)or w.shape!=(3,)or not np.isfinite(v).all()or not np.isfinite(w).all()or not np.isfinite(dt)or dt<=0:raise ContractValidationError("spatial pose transition differs")
 rn=r@so3_exp(dt*w);pn=p+dt*v;orth=float(np.max(np.abs(rn.T@rn-np.eye(3))));det=float(abs(np.linalg.det(rn)-1.))
 return{"schema_version":"worldmodel-spatial-pose/1.0","status":"advanced_spatial_pose","step":previous["step"]+1,"time":float(previous["time"]+dt),"position":pn,"rotation":rn,"transition":{"dt":float(dt),"linear_velocity_world":v.copy(),"angular_velocity_body":w.copy(),"orthogonality_residual":orth,"determinant_residual":det},"authority":_authority()}

__all__=["so3_exp","initialize_spatial_pose","advance_spatial_pose"]
