"""Tie-aware candidate selection for full-coupling frictional pair impact."""
from __future__ import annotations
import numpy as np
from .frictional_pair_impact import derive_frictional_pair_impulse

def derive_precise_frictional_pair_impulse(body_a,body_b,mass_a,mass_b,inertia_a,inertia_b,point_world,contact_frame,restitution,friction,grid_size=8192,refinement_iterations=80):
 result=derive_frictional_pair_impulse(body_a,body_b,mass_a,mass_b,inertia_a,inertia_b,point_world,contact_frame,restitution,friction,grid_size=grid_size,refinement_iterations=refinement_iterations)
 result=dict(result);result["schema_version"]="worldmodel-frictional-pair-impact-precision/1.0"
 if result.get("mode")!="slip":result["candidate_selection"]="not_applicable";result["selection_work_evaluations"]=0;result["total_work_evaluations"]=result.get("work_evaluations",0);return result
 s=result["reduced_hessian"];g=result["reduced_linear"];w=result["contact_mobility"];relative=result["pre_contact_velocity"];frame=np.asarray(contact_frame,float);point=np.asarray(point_world,float);a=w[0,0];b=w[0,1:];d=-(1+restitution)*relative[0];c=friction*b/a;r=friction*d/a
 angles=np.arange(grid_size)*(2*np.pi/grid_size);z=np.column_stack((np.cos(angles),np.sin(angles)));candidates=r*z/(1+z@c)[:,None];values=.5*np.einsum("ij,jk,ik->i",candidates,s,candidates)+candidates@g;index=int(np.argmin(values));grid_t=candidates[index];grid_value=float(values[index]);ref_t=result["impulse_contact"][1:];ref_value=.5*float(ref_t@s@ref_t)+float(g@ref_t);eta=float(64*np.finfo(float).eps*max(1.,abs(grid_value),abs(ref_value)));use_refined=bool(ref_value<grid_value-eta);t=ref_t if use_refined else grid_t
 ln=float((d-b@t)/a);lam=np.r_[ln,t];world=frame.T@lam;pa=np.asarray(body_a["pose"]["position"],float);pb=np.asarray(body_b["pose"]["position"],float);ra=np.asarray(body_a["pose"]["rotation"],float);rb=np.asarray(body_b["pose"]["rotation"],float);rva=point-pa;rvb=point-pb;post=relative+w@lam
 result.update({"impulse_contact":lam,"impulse_on_a_world":world,"impulse_on_b_world":-world,"angular_impulse_a_body":ra.T@np.cross(rva,world),"angular_impulse_b_body":rb.T@np.cross(rvb,-world),"post_contact_velocity":post,"cone_residual":float(np.linalg.norm(t)-friction*ln),"restitution_residual":float(post[0]+restitution*relative[0]),"energy_change":float(relative@lam+.5*lam@w@lam),"candidate_selection":"refined"if use_refined else"grid","grid_candidate_index":index,"grid_objective":grid_value,"refined_objective":float(ref_value),"selection_tolerance":eta,"selection_work_evaluations":grid_size,"total_work_evaluations":result["work_evaluations"]+grid_size})
 return result
__all__=["derive_precise_frictional_pair_impulse"]
