"""Energy-accounted implicit-midpoint dynamics for one free spatial rigid body."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError
from .expansion_lie_group_pose import initialize_expansion_spatial_pose,advance_expansion_spatial_pose

def _authority():return{"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
def _hat(x):return np.array([[0.,-x[2],x[1]],[x[2],0.,-x[0]],[-x[1],x[0],0.]])
def initialize_spatial_rigid_body(position,rotation,linear_velocity_world,angular_velocity_body):
 pose=initialize_expansion_spatial_pose(position,rotation);v=np.asarray(linear_velocity_world,float);w=np.asarray(angular_velocity_body,float)
 if v.shape!=(3,)or w.shape!=(3,)or not np.isfinite(v).all()or not np.isfinite(w).all():raise ContractValidationError("spatial rigid-body velocity differs")
 return{"schema_version":"worldmodel-spatial-rigid-body/1.0","status":"initialized_spatial_rigid_body","step":0,"time":0.,"pose":pose,"linear_velocity_world":v.copy(),"angular_velocity_body":w.copy(),"authority":_authority()}
def advance_spatial_rigid_body(previous,mass,body_inertia,force_world,torque_body,linear_impulse_world,angular_impulse_body,dt,tolerance=1e-12,max_iterations=50):
 if not isinstance(previous,dict)or previous.get("schema_version")!="worldmodel-spatial-rigid-body/1.0"or not isinstance(previous.get("step"),int)or previous["step"]<0 or not np.isfinite(previous.get("time",np.nan)):raise ContractValidationError("previous spatial rigid body differs")
 pose=previous.get("pose");v0=np.asarray(previous.get("linear_velocity_world"),float);w0=np.asarray(previous.get("angular_velocity_body"),float);inertia=np.asarray(body_inertia,float);f=np.asarray(force_world,float);tau=np.asarray(torque_body,float);pl=np.asarray(linear_impulse_world,float);pa=np.asarray(angular_impulse_body,float)
 if not np.isfinite(mass)or mass<=0 or inertia.shape!=(3,3)or not np.allclose(inertia,inertia.T,rtol=0,atol=1e-12)or any(x.shape!=(3,)or not np.isfinite(x).all()for x in(v0,w0,f,tau,pl,pa))or not np.isfinite(dt)or dt<=0 or not np.isfinite(tolerance)or tolerance<=0 or isinstance(max_iterations,bool)or not isinstance(max_iterations,int)or max_iterations<=0:raise ContractValidationError("spatial rigid-body transition differs")
 try:chol=np.linalg.cholesky(inertia)
 except np.linalg.LinAlgError as error:raise ContractValidationError("body inertia is not SPD")from error
 p=dt*f+pl;u=dt*tau+pa;v1=v0+p/mass;w1=w0+np.linalg.solve(chol.T,np.linalg.solve(chol,u));converged=False;residual=np.inf
 for iteration in range(1,max_iterations+1):
  wm=.5*(w0+w1);iw=inertia@wm;fun=inertia@(w1-w0)+dt*np.cross(wm,iw)-u;residual=float(np.max(np.abs(fun)))
  if residual<=tolerance:converged=True;break
  jac=inertia+.5*dt*(-_hat(iw)+_hat(wm)@inertia);w1=w1-np.linalg.solve(jac,fun)
 if not converged:return{"schema_version":"worldmodel-spatial-rigid-body/1.0","status":"abstained_rotational_newton","state":None,"iterations":iteration,"rotational_residual":residual,"authority":_authority()}
 vm=.5*(v0+v1);wm=.5*(w0+w1);next_pose=advance_expansion_spatial_pose(pose,vm,wm,dt);t0=.5*mass*float(v0@v0)+.5*float(w0@inertia@w0);t1=.5*mass*float(v1@v1)+.5*float(w1@inertia@w1);work=float(vm@p+wm@u);energy_residual=float(abs((t1-t0)-work))
 state={"schema_version":"worldmodel-spatial-rigid-body/1.0","status":"advanced_spatial_rigid_body","step":previous["step"]+1,"time":float(previous["time"]+dt),"pose":next_pose,"linear_velocity_world":v1,"angular_velocity_body":w1,"transition":{"dt":float(dt),"linear_wrench_impulse":p,"angular_wrench_impulse":u,"linear_velocity_midpoint":vm,"angular_velocity_midpoint":wm,"kinetic_energy_before":t0,"kinetic_energy_after":t1,"discrete_work":work,"energy_identity_residual":energy_residual,"rotational_equation_residual":residual,"newton_iterations":iteration},"authority":_authority()};return{"schema_version":"worldmodel-spatial-rigid-body-result/1.0","status":"accepted_spatial_rigid_body_transition","state":state,"iterations":iteration,"rotational_residual":residual,"authority":_authority()}
__all__=["initialize_spatial_rigid_body","advance_spatial_rigid_body"]
