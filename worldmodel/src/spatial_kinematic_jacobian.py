"""Interval spatial geometric Jacobians for mixed serial chains."""
from __future__ import annotations
import math
import numpy as np
from .contracts import ContractValidationError
def _add(a,b):return np.asarray(a)+np.asarray(b)
def _mul(a,b):
 x=np.multiply.outer(np.asarray(a),np.asarray(b)).ravel();return np.array([x.min(),x.max()])
def _mm(a,b):
 out=np.zeros((a.shape[0],b.shape[1],2))
 for i in range(a.shape[0]):
  for j in range(b.shape[1]):
   for k in range(a.shape[1]):out[i,j]+=_mul(a[i,k],b[k,j])
 return out
def _mv(a,v):
 out=np.zeros((a.shape[0],2))
 for i in range(a.shape[0]):
  for k in range(a.shape[1]):out[i]+=_mul(a[i,k],v[k])
 return out
def _cross(a,b):return np.array([_add(_mul(a[1],b[2]),-_mul(a[2],b[1])[::-1]),_add(_mul(a[2],b[0]),-_mul(a[0],b[2])[::-1]),_add(_mul(a[0],b[1]),-_mul(a[1],b[0])[::-1])])
def _trig(x,kind):
 lo,hi=x
 if hi-lo>=2*math.pi:return np.array([-1.,1.])
 f=math.sin if kind=="sin"else math.cos;values=[f(lo),f(hi)];offset=math.pi/2 if kind=="sin"else 0.
 for k in range(math.ceil((lo-offset)/math.pi),math.floor((hi-offset)/math.pi)+1):values.append(f(offset+k*math.pi))
 return np.array([min(values),max(values)])
def _rotation(axis,q):
 s=_trig(q,"sin");c=_trig(q,"cos");z=np.array([0.,0.]);o=np.array([1.,1.]);m=np.array([[o,z,z],[z,o,z],[z,z,o]])
 if axis==0:m=np.array([[o,z,z],[z,c,[-s[1],-s[0]]],[z,s,c]])
 elif axis==1:m=np.array([[c,z,s],[z,o,z],[[-s[1],-s[0]],z,c]])
 else:m=np.array([[c,[-s[1],-s[0]],z],[s,c,z],[z,z,o]])
 return m
def derive_spatial_contact_jacobian_intervals(joint_intervals,joint_types,joint_axes,link_translation_intervals,contact_links):
 qi=np.asarray(joint_intervals,float);types=tuple(joint_types);axes=np.asarray(joint_axes,int);ti=np.asarray(link_translation_intervals,float);links=np.asarray(contact_links,int);n=len(qi)
 if qi.shape!=(n,2)or n==0 or len(types)!=n or axes.shape!=(n,)or ti.shape!=(n,3,2)or links.ndim!=1 or len(links)==0 or any(x not in("revolute","prismatic")for x in types)or np.any((axes<0)|(axes>2))or not np.isfinite(qi).all()or not np.isfinite(ti).all()or np.any(qi[:,1]<qi[:,0])or np.any(ti[:,:,1]<ti[:,:,0])or np.any(links<0)or np.any(links>=n)or len(set(links.tolist()))!=len(links):raise ContractValidationError("spatial kinematic intervals differ")
 z=np.array([0.,0.]);o=np.array([1.,1.]);r=np.array([[o,z,z],[z,o,z],[z,z,o]]);p=np.zeros((3,2));world_axes=[];origins=[];points=[]
 for k in range(n):
  local=np.zeros((3,2));local[axes[k]]=[1,1];axis=_mv(r,local);world_axes.append(axis);origins.append(p.copy())
  if types[k]=="revolute":r=_mm(r,_rotation(axes[k],qi[k]))
  else:p=p+_mv(r,np.array([[0,0]if j!=axes[k]else qi[k]for j in range(3)]))
  p=p+_mv(r,ti[k]);points.append(p.copy())
 jac=np.zeros((6*len(links),n,2))
 for c,link in enumerate(links):
  for k in range(link+1):
   if types[k]=="revolute":jac[6*c:6*c+3,k]=_cross(world_axes[k],points[link]-origins[k]);jac[6*c+3:6*c+6,k]=world_axes[k]
   else:jac[6*c:6*c+3,k]=world_axes[k]
 authority={"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
 return{"schema_version":"worldmodel-spatial-pose-jacobian/1.0","status":"derived_spatial_jacobian_intervals","jacobian_intervals":jac,"provenance":{"formula":"spatial geometric Jacobian by interval serial transforms","joint_types":types,"joint_axes":axes.copy(),"joint_intervals":qi.copy(),"link_translation_intervals":ti.copy(),"contact_links":links.copy(),"row_order":"per-contact linear_xyz angular_xyz","axis_support":"principal_local_axes","dependency_model":"interval_independent_conservative"},"authority":authority}
__all__=["derive_spatial_contact_jacobian_intervals"]
