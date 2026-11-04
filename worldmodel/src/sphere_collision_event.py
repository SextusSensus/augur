"""Continuous constant-velocity sphere event detection composed with pair impact."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError
from .pair_collision_impulse import derive_frictionless_pair_impulse

def _authority():return{"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
def detect_sphere_pair_collision(body_a,body_b,radius_a,radius_b,mass_a,mass_b,inertia_a,inertia_b,horizon,restitution,tolerance=1e-12):
 try:pa=np.asarray(body_a["pose"]["position"],float);pb=np.asarray(body_b["pose"]["position"],float);va=np.asarray(body_a["linear_velocity_world"],float);vb=np.asarray(body_b["linear_velocity_world"],float)
 except(KeyError,TypeError)as error:raise ContractValidationError("sphere body state differs")from error
 if any(x.shape!=(3,)or not np.isfinite(x).all()for x in(pa,pb,va,vb))or not all(np.isfinite(x)for x in(radius_a,radius_b,mass_a,mass_b,horizon,restitution,tolerance))or radius_a<=0 or radius_b<=0 or mass_a<=0 or mass_b<=0 or horizon<=0 or restitution<0 or restitution>1 or tolerance<=0:raise ContractValidationError("sphere event inputs differ")
 r=pa-pb;v=va-vb;radius=float(radius_a+radius_b);c0=float(r@r-radius*radius);authority=_authority()
 if c0<-tolerance:return{"schema_version":"worldmodel-sphere-collision-event/1.0","status":"abstained_initial_overlap","event":None,"collision":None,"authority":authority}
 rv=float(r@v);speed2=float(v@v)
 if abs(c0)<=tolerance:
  if rv>=0:return{"schema_version":"worldmodel-sphere-collision-event/1.0","status":"no_collision_in_horizon","event":None,"collision":None,"authority":authority}
  time=0.
 elif speed2==0 or rv>=0:return{"schema_version":"worldmodel-sphere-collision-event/1.0","status":"no_collision_in_horizon","event":None,"collision":None,"authority":authority}
 else:
  bq=2*rv;disc=bq*bq-4*speed2*c0
  if disc<0:return{"schema_version":"worldmodel-sphere-collision-event/1.0","status":"no_collision_in_horizon","event":None,"collision":None,"authority":authority}
  root=np.sqrt(max(0.,disc));q=-.5*(bq+np.copysign(root,bq));time=float(c0/q if q!=0 else-bq/(2*speed2))
  if time<0 or time>horizon:return{"schema_version":"worldmodel-sphere-collision-event/1.0","status":"no_collision_in_horizon","event":None,"collision":None,"authority":authority}
 sep=r+time*v;normal=sep/np.linalg.norm(sep);point=pa+time*va-radius_a*normal;aa=dict(body_a);bb=dict(body_b);aa["pose"]=dict(body_a["pose"]);bb["pose"]=dict(body_b["pose"]);aa["pose"]["position"]=pa+time*va;bb["pose"]["position"]=pb+time*vb
 collision=derive_frictionless_pair_impulse(aa,bb,mass_a,mass_b,inertia_a,inertia_b,point,normal,restitution);event={"time":time,"point_world":point,"normal_b_to_a":normal,"surface_residual":float(abs(np.linalg.norm(sep)-radius)),"horizon":float(horizon)}
 return{"schema_version":"worldmodel-sphere-collision-event/1.0","status":"detected_sphere_collision","event":event,"collision":collision,"authority":authority}
__all__=["detect_sphere_pair_collision"]
