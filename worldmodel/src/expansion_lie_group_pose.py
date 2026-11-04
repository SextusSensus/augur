"""Lie-group pose kinematics with streaming floating expansions for position."""
from __future__ import annotations
import math
import numpy as np
from .contracts import ContractValidationError
from .lie_group_pose import so3_exp

def _authority():return{"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
def _valid_rotation(r):return r.shape==(3,3)and np.isfinite(r).all()and np.max(np.abs(r.T@r-np.eye(3)))<=1e-10 and abs(np.linalg.det(r)-1.)<=1e-10
def _add(partials,value):
 x=float(value);out=[]
 for y in partials:
  y=float(y)
  if abs(x)<abs(y):x,y=y,x
  hi=x+y;lo=y-(hi-x)
  if lo!=0.:out.append(lo)
  x=hi
 out.append(x);return out
def _position(expansion):return np.array([math.fsum(x)for x in expansion])
def _valid_expansion(e):return isinstance(e,list)and len(e)==3 and all(isinstance(x,list)and 0<len(x)<=64 and all(np.isfinite(y)for y in x)for x in e)

def initialize_expansion_spatial_pose(position,rotation):
 p=np.asarray(position,float);r=np.asarray(rotation,float)
 if p.shape!=(3,)or not np.isfinite(p).all()or not _valid_rotation(r):raise ContractValidationError("expansion spatial pose differs")
 e=[[float(x)]for x in p];return{"schema_version":"worldmodel-expansion-spatial-pose/1.0","status":"initialized_expansion_spatial_pose","step":0,"time":0.,"position":p.copy(),"position_expansion":e,"rotation":r.copy(),"authority":_authority()}
def advance_expansion_spatial_pose(previous,linear_velocity_world,angular_velocity_body,dt):
 if not isinstance(previous,dict)or previous.get("schema_version")!="worldmodel-expansion-spatial-pose/1.0"or not isinstance(previous.get("step"),int)or previous["step"]<0 or not np.isfinite(previous.get("time",np.nan)):raise ContractValidationError("previous expansion pose differs")
 e=previous.get("position_expansion");p=np.asarray(previous.get("position"),float);r=np.asarray(previous.get("rotation"),float);v=np.asarray(linear_velocity_world,float);w=np.asarray(angular_velocity_body,float)
 if not _valid_expansion(e)or p.shape!=(3,)or not np.array_equal(p,_position(e))or not _valid_rotation(r)or v.shape!=(3,)or w.shape!=(3,)or not np.isfinite(v).all()or not np.isfinite(w).all()or not np.isfinite(dt)or dt<=0:raise ContractValidationError("expansion pose transition differs")
 en=[_add(e[i],dt*v[i])for i in range(3)]
 if any(len(x)>64 for x in en):raise ContractValidationError("position expansion budget exceeded")
 pn=_position(en);rn=r@so3_exp(dt*w);orth=float(np.max(np.abs(rn.T@rn-np.eye(3))));det=float(abs(np.linalg.det(rn)-1.))
 return{"schema_version":"worldmodel-expansion-spatial-pose/1.0","status":"advanced_expansion_spatial_pose","step":previous["step"]+1,"time":float(previous["time"]+dt),"position":pn,"position_expansion":en,"rotation":rn,"transition":{"dt":float(dt),"linear_velocity_world":v.copy(),"angular_velocity_body":w.copy(),"expansion_lengths":tuple(len(x)for x in en),"orthogonality_residual":orth,"determinant_residual":det},"authority":_authority()}
__all__=["initialize_expansion_spatial_pose","advance_expansion_spatial_pose"]
