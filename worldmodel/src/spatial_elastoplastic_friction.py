"""Passive spatial elastoplastic tangent traction with radial return mapping."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError

def _authority():return{"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
def _skew(x):return np.array([[0.,-x[2],x[1]],[x[2],0.,-x[0]],[-x[1],x[0],0.]])
def _transport(x,a,b,tol):
 c=float(np.clip(a@b,-1.,1.))
 if c<=-1+tol:raise ContractValidationError("antipodal elastoplastic transport is ambiguous")
 v=np.cross(a,b);s=_skew(v);return(np.eye(3)+s+s@s/(1+c))@x if c<1-tol else x.copy()

def initialize_spatial_elastoplastic_friction(contact_ids):
 ids=tuple(contact_ids)
 if not ids or len(set(ids))!=len(ids)or any(not isinstance(x,str)or not x for x in ids):raise ContractValidationError("elastoplastic contact identities differ")
 return{"schema_version":"worldmodel-spatial-elastoplastic-friction/1.0","status":"initialized_spatial_elastoplastic_friction","step":0,"time":0.,"contact_ids":ids,"contacts":[{"regime":"separate","age_steps":0,"normal_world":None,"elastic_displacement_world":np.zeros(3),"cumulative_plastic_slip":0.,"stiffness":None,"stored_energy":0.,"event":"none"}for _ in ids],"forces":None,"impulses":None,"authority":_authority()}

def update_spatial_elastoplastic_friction(previous,bodies,contacts,normal_forces,tangent_increments_world,
        stiffness,friction,dt,tolerance=1e-10,transport_tolerance=1e-10):
 if not isinstance(previous,dict)or previous.get("schema_version")!="worldmodel-spatial-elastoplastic-friction/1.0"or not isinstance(previous.get("contacts"),list):raise ContractValidationError("previous elastoplastic state differs")
 ids=tuple(x.get("contact_id")for x in contacts)if isinstance(contacts,list)else()
 prev_ids=tuple(previous.get("contact_ids",()))
 if not ids or len(set(ids))!=len(ids)or set(ids)!=set(prev_ids)or len(previous["contacts"])!=len(ids):raise ContractValidationError("elastoplastic contact population differs")
 if not isinstance(bodies,list)or not bodies:raise ContractValidationError("elastoplastic body population differs")
 m=len(ids);nf=np.asarray(normal_forces,float);ds=np.asarray(tangent_increments_world,float);kappa=np.asarray(stiffness,float);mu=np.asarray(friction,float)
 if nf.shape!=(m,)or ds.shape!=(m,3)or kappa.shape!=(m,)or mu.shape!=(m,)or not all(np.isfinite(x).all()for x in(nf,ds,kappa,mu))or np.any(nf<0)or np.any(kappa<=0)or np.any(mu<0)or not np.isfinite(dt)or dt<=0 or tolerance<=0 or transport_tolerance<=0:raise ContractValidationError("elastoplastic constitutive inputs differ")
 poses=[]
 for body in bodies:
  p=np.asarray(body.get("pose",{}).get("position"),float);r=np.asarray(body.get("pose",{}).get("rotation"),float)
  if p.shape!=(3,)or r.shape!=(3,3)or not np.isfinite(p).all()or not np.isfinite(r).all():raise ContractValidationError("elastoplastic body pose differs")
  poses.append((p,r))
 oldmap=dict(zip(prev_ids,previous["contacts"]));out=[];tractions=np.zeros((m,3));linear=np.zeros((len(bodies),3));angular=np.zeros((len(bodies),3));world_linear=np.zeros(3);world_torque=np.zeros(3);diss=[];work=[];delta_energy=[]
 for j,x in enumerate(contacts):
  a=x.get("body_a");b=x.get("body_b");point=np.asarray(x.get("point_world"),float);normal=np.asarray(x.get("normal_b_to_a"),float)
  if isinstance(a,bool)or isinstance(b,bool)or not isinstance(a,int)or not isinstance(b,int)or a<0 or b< -1 or a>=len(bodies)or b>=len(bodies)or a==b or point.shape!=(3,)or normal.shape!=(3,)or not np.isfinite(point).all()or not np.isfinite(normal).all()or np.linalg.norm(normal)<=1e-15:raise ContractValidationError("elastoplastic geometry differs")
  normal=normal/np.linalg.norm(normal);increment=(np.eye(3)-np.outer(normal,normal))@ds[j];old=oldmap[ids[j]]
  if not isinstance(old,dict)or old.get("regime")not in{"separate","zero_friction","stick","slip"}:raise ContractValidationError("previous elastoplastic contact differs")
  olde=np.asarray(old.get("elastic_displacement_world"),float);oldn=old.get("normal_world");oldk=old.get("stiffness");u0=float(old.get("stored_energy",np.nan));plastic0=float(old.get("cumulative_plastic_slip",np.nan))
  if olde.shape!=(3,)or not np.isfinite(olde).all()or not np.isfinite(u0)or u0<0 or not np.isfinite(plastic0)or plastic0<0:raise ContractValidationError("previous elastoplastic values differ")
  if old["regime"]!="separate":
   oldn=np.asarray(oldn,float)
   if oldn.shape!=(3,)or not np.isfinite(oldn).all()or oldk is None or abs(float(oldk)-kappa[j])>tolerance*max(1.,kappa[j]):raise ContractValidationError("elastoplastic material history differs")
   e0=_transport(olde,oldn/np.linalg.norm(oldn),normal,transport_tolerance)
  else:e0=np.zeros(3);u0=0.
  if nf[j]<=tolerance:
   e1=np.zeros(3);plastic=np.zeros(3);traction=np.zeros(3);regime="separate";event="release"if old["regime"]!="separate"else"none";age=0;newnormal=None;newk=None
  else:
   trial=e0+increment;radius=mu[j]*nf[j]/kappa[j];norm=float(np.linalg.norm(trial));e1=trial if norm<=radius+tolerance else(radius*trial/norm if norm>0 else np.zeros(3));plastic=trial-e1;traction=-kappa[j]*e1;regime="zero_friction"if mu[j]<=tolerance else("stick"if np.linalg.norm(plastic)<=tolerance else"slip");event="enter"if old["regime"]=="separate"else("refresh"if old["regime"]==regime else old["regime"]+"_to_"+regime);age=old.get("age_steps",0)+1 if old["regime"]!="separate"else 1;newnormal=normal.copy();newk=float(kappa[j])
  u1=.5*kappa[j]*float(e1@e1);absorbed=-float(traction@increment);du=u1-u0;d=absorbed-du
  tractions[j]=traction;linear[a]+=traction;pa,ra=poses[a];angular[a]+=ra.T@np.cross(point-pa,traction)
  if b>=0:
   linear[b]-=traction;pb,rb=poses[b];angular[b]+=rb.T@np.cross(point-pb,-traction)
  else:world_linear-=traction;world_torque+=np.cross(point,-traction)
  diss.append(d);work.append(absorbed);delta_energy.append(du)
  out.append({"regime":regime,"age_steps":age,"normal_world":newnormal,"elastic_displacement_world":e1,"cumulative_plastic_slip":plastic0+float(np.linalg.norm(plastic)),"plastic_increment_world":plastic,"stiffness":newk,"stored_energy":u1,"event":event})
 return{"schema_version":"worldmodel-spatial-elastoplastic-friction/1.0","status":"updated_spatial_elastoplastic_friction","step":previous["step"]+1,"time":float(previous["time"]+dt),"contact_ids":ids,"contacts":out,"contact_tractions_world":tractions,"body_linear_forces_world":linear,"body_angular_forces_body":angular,"world_reaction_linear_force":world_linear,"world_reaction_torque_about_origin":world_torque,"absorbed_work":np.asarray(work),"stored_energy_change":np.asarray(delta_energy),"dissipation":np.asarray(diss),"total_dissipation":float(sum(diss)),"forces":"constitutive_only","impulses":None,"authority":_authority()}

__all__=["initialize_spatial_elastoplastic_friction","update_spatial_elastoplastic_friction"]
