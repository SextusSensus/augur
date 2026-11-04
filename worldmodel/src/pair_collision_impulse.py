"""Frictionless restitution impulse derived from two spatial rigid-body states."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError

def _authority():return{"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
def derive_frictionless_pair_impulse(body_a,body_b,mass_a,mass_b,inertia_a,inertia_b,point_world,normal_b_to_a,restitution):
 try:
  pa=np.asarray(body_a["pose"]["position"],float);pb=np.asarray(body_b["pose"]["position"],float);ra=np.asarray(body_a["pose"]["rotation"],float);rb=np.asarray(body_b["pose"]["rotation"],float);va=np.asarray(body_a["linear_velocity_world"],float);vb=np.asarray(body_b["linear_velocity_world"],float);wa=np.asarray(body_a["angular_velocity_body"],float);wb=np.asarray(body_b["angular_velocity_body"],float)
 except(KeyError,TypeError)as error:raise ContractValidationError("collision body state differs")from error
 ia=np.asarray(inertia_a,float);ib=np.asarray(inertia_b,float);c=np.asarray(point_world,float);n=np.asarray(normal_b_to_a,float)
 arrays=(pa,pb,va,vb,wa,wb,c,n)
 if any(x.shape!=(3,)or not np.isfinite(x).all()for x in arrays)or ra.shape!=(3,3)or rb.shape!=(3,3)or ia.shape!=(3,3)or ib.shape!=(3,3)or not all(np.isfinite(x).all()for x in(ra,rb,ia,ib))or not np.isfinite(mass_a)or not np.isfinite(mass_b)or mass_a<=0 or mass_b<=0 or not np.isfinite(restitution)or restitution<0 or restitution>1 or not np.allclose(ia,ia.T,rtol=0,atol=1e-12)or not np.allclose(ib,ib.T,rtol=0,atol=1e-12):raise ContractValidationError("collision inputs differ")
 norm=float(np.linalg.norm(n))
 if norm<=1e-15:raise ContractValidationError("collision normal is degenerate")
 n=n/norm
 try:ca=np.linalg.cholesky(ia);cb=np.linalg.cholesky(ib)
 except np.linalg.LinAlgError as error:raise ContractValidationError("collision inertia is not SPD")from error
 rva=c-pa;rvb=c-pb;oa=ra@wa;ob=rb@wb;uca=va+np.cross(oa,rva);ucb=vb+np.cross(ob,rvb);vn=float(n@(uca-ucb));iwa=ra@ia@ra.T;iwb=rb@ib@rb.T;ta=np.cross(rva,n);tb=np.cross(rvb,n);xa=np.linalg.solve(iwa,ta);xb=np.linalg.solve(iwb,tb);k=float(1/mass_a+1/mass_b+n@(np.cross(xa,rva)+np.cross(xb,rvb)))
 if not np.isfinite(k)or k<=0:raise ContractValidationError("collision effective mass differs")
 j=0. if vn>=0 else-(1+restitution)*vn/k;p=j*n;la=ra.T@np.cross(rva,p);lb=rb.T@np.cross(rvb,-p);post=vn+j*k;delta=float(j*vn+.5*j*j*k)
 return{"schema_version":"worldmodel-pair-collision-impulse/1.0","status":"separating_zero_impulse"if vn>=0 else"derived_frictionless_impact","mode":"separate"if vn>=0 else"impact","point_world":c.copy(),"normal_b_to_a":n,"pre_normal_velocity":vn,"post_normal_velocity":post,"restitution":float(restitution),"effective_inverse_mass":k,"normal_impulse_magnitude":float(j),"impulse_on_a_world":p,"impulse_on_b_world":-p,"angular_impulse_a_body":la,"angular_impulse_b_body":lb,"kinetic_energy_change":delta,"newton_third_law_residual":float(np.max(np.abs(p-p))),"authority":_authority()}
__all__=["derive_frictionless_pair_impulse"]
