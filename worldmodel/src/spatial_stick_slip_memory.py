"""Nongranting temporal stick/slip memory for certified spatial friction outputs."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError

_REGIMES={"separate","zero_friction","stick","slip"}
def _authority():return{"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
def _skew(x):return np.array([[0.,-x[2],x[1]],[x[2],0.,-x[0]],[-x[1],x[0],0.]])
def _transport(vector,n0,n1,tolerance):
 c=float(np.clip(n0@n1,-1.,1.))
 if c<=-1+tolerance:raise ContractValidationError("antipodal contact-normal transport is ambiguous")
 v=np.cross(n0,n1);s=_skew(v);r=np.eye(3)+s+s@s/(1+c) if c<1-tolerance else np.eye(3)
 return r@vector

def initialize_spatial_stick_slip_memory(contact_ids):
 ids=tuple(contact_ids)
 if not ids or len(set(ids))!=len(ids)or any(not isinstance(x,str)or not x for x in ids):raise ContractValidationError("spatial friction contact identities differ")
 return{"schema_version":"worldmodel-spatial-stick-slip-memory/1.0","status":"initialized_spatial_stick_slip_memory","step":0,"time":0.,"contact_ids":ids,"contacts":[{"phase":"separated","regime":"separate","age_steps":0,"normal_world":None,"tangent_displacement_world":np.zeros(3),"cumulative_slip_distance":0.,"event":"none"}for _ in ids],"impulses":None,"authority":_authority()}

def update_spatial_stick_slip_memory(previous,contact_ids,normals_world,instantaneous,dt,
        stick_enter_speed=1e-5,stick_exit_speed=3e-5,cone_enter_margin=1e-7,
        impulse_tolerance=1e-10,transport_tolerance=1e-10):
 ids=tuple(contact_ids)
 prev_ids=tuple(previous.get("contact_ids",()))if isinstance(previous,dict)else()
 if (not isinstance(previous,dict)or previous.get("schema_version")!="worldmodel-spatial-stick-slip-memory/1.0"or
     len(prev_ids)!=len(ids)or set(prev_ids)!=set(ids)or len(set(ids))!=len(ids)or not isinstance(previous.get("step"),int)or previous["step"]<0 or
     not np.isfinite(previous.get("time",np.nan))or not isinstance(previous.get("contacts"),list)or len(previous["contacts"])!=len(ids)):
  raise ContractValidationError("previous spatial friction memory differs")
 values=(dt,stick_enter_speed,stick_exit_speed,cone_enter_margin,impulse_tolerance,transport_tolerance)
 if not all(np.isfinite(x)for x in values)or dt<=0 or stick_enter_speed<0 or stick_exit_speed<=stick_enter_speed or cone_enter_margin<0 or impulse_tolerance<=0 or transport_tolerance<=0:raise ContractValidationError("spatial friction memory policy differs")
 n=np.asarray(normals_world,float);m=len(ids)
 if n.shape!=(m,3)or not np.isfinite(n).all()or np.any(np.linalg.norm(n,axis=1)<=1e-15):raise ContractValidationError("spatial friction normals differ")
 n=n/np.linalg.norm(n,axis=1)[:,None];old_by_id=dict(zip(prev_ids,previous["contacts"]));ordered_old=[old_by_id[x]for x in ids]
 if not isinstance(instantaneous,dict)or instantaneous.get("contact_impulses_normal")is None or not str(instantaneous.get("status","")).startswith("derived_"):return{"schema_version":"worldmodel-spatial-stick-slip-memory/1.0","status":"abstained_instantaneous_friction","next_state":None,"impulses":None,"authority":_authority()}
 basis=np.asarray(instantaneous.get("tangent_bases_world"),float);w=np.asarray(instantaneous.get("tangent_mobility"),float);g=np.asarray(instantaneous.get("tangent_slip_after_normal"),float);x=np.asarray(instantaneous.get("tangent_coordinates"),float);ln=np.asarray(instantaneous.get("contact_impulses_normal"),float);slack=np.asarray(instantaneous.get("cone_slack"),float);mu=np.asarray(instantaneous.get("friction_coefficients"),float)
 if basis.shape!=(m,3,2)or w.shape!=(2*m,2*m)or g.shape!=(2*m,)or x.shape!=(2*m,)or ln.shape!=(m,)or slack.shape!=(m,)or mu.shape!=(m,)or not all(np.isfinite(z).all()for z in(basis,w,g,x,ln,slack,mu)):raise ContractValidationError("instantaneous spatial friction evidence differs")
 velocity_coordinates=g+w@x;velocity=np.asarray([basis[k]@velocity_coordinates[2*k:2*k+2]for k in range(m)]);out=[]
 for k,old in enumerate(ordered_old):
  if not isinstance(old,dict)or old.get("regime")not in _REGIMES or old.get("phase")not in{"separated","engaged"}or isinstance(old.get("age_steps"),bool)or not isinstance(old.get("age_steps"),int)or old["age_steps"]<0:raise ContractValidationError("previous per-contact friction memory differs")
  active=ln[k]>impulse_tolerance
  if not active:regime="separate"
  elif mu[k]<=impulse_tolerance:regime="zero_friction"
  else:
   speed=float(np.linalg.norm(velocity[k]));retain=old["regime"]=="stick"and speed<=stick_exit_speed and slack[k]>=-impulse_tolerance;enter=speed<=stick_enter_speed and slack[k]>=cone_enter_margin;regime="stick"if retain or enter else"slip"
  if regime=="separate":
   event="release"if old["phase"]=="engaged"else"none";phase="separated";age=0;disp=np.zeros(3);distance=float(old.get("cumulative_slip_distance",0.));normal=None
  else:
   phase="engaged";age=old["age_steps"]+1 if old["phase"]=="engaged"else 1
   if old["phase"]=="separated":base=np.zeros(3);event="enter"
   else:
    oldn=np.asarray(old.get("normal_world"),float);oldd=np.asarray(old.get("tangent_displacement_world"),float)
    if oldn.shape!=(3,)or oldd.shape!=(3,)or not np.isfinite(oldn).all()or not np.isfinite(oldd).all():raise ContractValidationError("previous tangent memory differs")
    base=_transport(oldd,oldn,n[k],transport_tolerance);event="refresh"if old["regime"]==regime else old["regime"]+"_to_"+regime
   disp=base+dt*velocity[k];disp=(np.eye(3)-np.outer(n[k],n[k]))@disp;distance=float(old.get("cumulative_slip_distance",0.))+(dt*float(np.linalg.norm(velocity[k]))if regime=="slip"else 0.);normal=n[k].copy()
   if regime=="zero_friction":disp=np.zeros(3)
  out.append({"phase":phase,"regime":regime,"age_steps":age,"normal_world":normal,"tangent_displacement_world":disp,"cumulative_slip_distance":distance,"event":event,"tangent_speed":float(np.linalg.norm(velocity[k]))})
 return{"schema_version":"worldmodel-spatial-stick-slip-memory/1.0","status":"updated_spatial_stick_slip_memory","step":previous["step"]+1,"time":float(previous["time"]+dt),"contact_ids":ids,"contacts":out,"post_tangent_velocity_world":velocity,"impulses":None,"authority":_authority()}

__all__=["initialize_spatial_stick_slip_memory","update_spatial_stick_slip_memory"]
