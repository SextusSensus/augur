"""Full normal/tangent-coupled Coulomb impact for two spatial rigid bodies."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError

def _authority():return{"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
def _hat(x):return np.array([[0.,-x[2],x[1]],[x[2],0.,-x[0]],[-x[1],x[0],0.]])
def derive_frictional_pair_impulse(body_a,body_b,mass_a,mass_b,inertia_a,inertia_b,point_world,contact_frame,restitution,friction,grid_size=8192,refinement_iterations=80):
 try:pa=np.asarray(body_a["pose"]["position"],float);pb=np.asarray(body_b["pose"]["position"],float);ra=np.asarray(body_a["pose"]["rotation"],float);rb=np.asarray(body_b["pose"]["rotation"],float);va=np.asarray(body_a["linear_velocity_world"],float);vb=np.asarray(body_b["linear_velocity_world"],float);wa=np.asarray(body_a["angular_velocity_body"],float);wb=np.asarray(body_b["angular_velocity_body"],float)
 except(KeyError,TypeError)as error:raise ContractValidationError("frictional impact body differs")from error
 ia=np.asarray(inertia_a,float);ib=np.asarray(inertia_b,float);point=np.asarray(point_world,float);frame=np.asarray(contact_frame,float)
 if any(x.shape!=(3,)or not np.isfinite(x).all()for x in(pa,pb,va,vb,wa,wb,point))or any(x.shape!=(3,3)or not np.isfinite(x).all()for x in(ra,rb,ia,ib,frame))or not all(np.isfinite(x)for x in(mass_a,mass_b,restitution,friction))or mass_a<=0 or mass_b<=0 or restitution<0 or restitution>1 or friction<0 or isinstance(grid_size,bool)or not isinstance(grid_size,int)or grid_size<256 or isinstance(refinement_iterations,bool)or not isinstance(refinement_iterations,int)or refinement_iterations<=0 or not np.allclose(ia,ia.T,rtol=0,atol=1e-12)or not np.allclose(ib,ib.T,rtol=0,atol=1e-12)or np.max(np.abs(frame@frame.T-np.eye(3)))>1e-10 or abs(np.linalg.det(frame)-1)>1e-10:raise ContractValidationError("frictional impact inputs differ")
 try:np.linalg.cholesky(ia);np.linalg.cholesky(ib)
 except np.linalg.LinAlgError as error:raise ContractValidationError("frictional impact inertia is not SPD")from error
 rva=point-pa;rvb=point-pb;iwa=ra@ia@ra.T;iwb=rb@ib@rb.T;mobility=(1/mass_a+1/mass_b)*np.eye(3)-_hat(rva)@np.linalg.solve(iwa,_hat(rva))-_hat(rvb)@np.linalg.solve(iwb,_hat(rvb));w=frame@mobility@frame.T;relative=frame@((va+np.cross(ra@wa,rva))-(vb+np.cross(rb@wb,rvb)));authority=_authority();un=float(relative[0])
 if un>=0:return{"schema_version":"worldmodel-frictional-pair-impact/1.0","status":"separating_zero_impulse","mode":"separate","impulse_contact":np.zeros(3),"impulse_on_a_world":np.zeros(3),"pre_contact_velocity":relative,"post_contact_velocity":relative.copy(),"energy_change":0.,"work_evaluations":0,"authority":authority}
 a=float(w[0,0]);b=w[0,1:];s=w[1:,1:]-np.outer(b,b)/a;g=relative[1:]-(b/a)*un;d=-(1+restitution)*un;c=friction*b/a;r=friction*d/a;cn=float(np.linalg.norm(c))
 if cn>=1-1e-12:return{"schema_version":"worldmodel-frictional-pair-impact/1.0","status":"abstained_coupling_paradox","mode":None,"impulse_contact":None,"impulse_on_a_world":None,"coupling_norm":cn,"work_evaluations":0,"authority":authority}
 unconstrained=-np.linalg.solve(s,g);feasible=np.linalg.norm(unconstrained)+c@unconstrained<=r+1e-13;work=0
 if friction==0:t=np.zeros(2);mode="zero_friction"
 elif feasible:t=unconstrained;mode="stick"
 else:
  angles=np.arange(grid_size)*(2*np.pi/grid_size);z=np.column_stack((np.cos(angles),np.sin(angles)));tt=r*z/(1+z@c)[:,None];values=.5*np.einsum("ij,jk,ik->i",tt,s,tt)+tt@g;idx=int(np.argmin(values));step=2*np.pi/grid_size;left=angles[idx]-step;right=angles[idx]+step;gold=(np.sqrt(5)-1)/2
  def value(theta):
   zz=np.array([np.cos(theta),np.sin(theta)]);x=r*zz/(1+c@zz);return .5*float(x@s@x)+float(g@x),x
  x1=right-gold*(right-left);x2=left+gold*(right-left);f1,_=value(x1);f2,_=value(x2);work=grid_size+2
  for _ in range(refinement_iterations):
   if f1>f2:left=x1;x1=x2;f1=f2;x2=left+gold*(right-left);f2,_=value(x2)
   else:right=x2;x2=x1;f2=f1;x1=right-gold*(right-left);f1,_=value(x1)
   work+=1
  _,t=value(.5*(left+right));mode="slip"
 ln=float((d-b@t)/a);lam=np.r_[ln,t];world=frame.T@lam;la=ra.T@np.cross(rva,world);lb=rb.T@np.cross(rvb,-world);post=relative+w@lam;energy=float(relative@lam+.5*lam@w@lam);cone=float(np.linalg.norm(t)-friction*ln);rest=float(post[0]+restitution*un)
 return{"schema_version":"worldmodel-frictional-pair-impact/1.0","status":"derived_frictional_impact","mode":mode,"impulse_contact":lam,"impulse_on_a_world":world,"impulse_on_b_world":-world,"angular_impulse_a_body":la,"angular_impulse_b_body":lb,"pre_contact_velocity":relative,"post_contact_velocity":post,"contact_mobility":w,"reduced_hessian":s,"reduced_linear":g,"coupling_norm":cn,"cone_residual":cone,"restitution_residual":rest,"energy_change":energy,"work_evaluations":work,"authority":authority}
__all__=["derive_frictional_pair_impulse"]
