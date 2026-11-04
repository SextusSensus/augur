"""Atomic multi-body transitions from Newton-third-law internal wrench pairs."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError
from .spatial_rigid_body_dynamics import advance_spatial_rigid_body

def _authority():return{"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
def advance_multibody_internal_wrenches(bodies,masses,body_inertias,interactions,dt,tolerance=1e-12,max_iterations=50):
 if not isinstance(bodies,list)or len(bodies)==0 or not isinstance(interactions,list):raise ContractValidationError("multibody population differs")
 n=len(bodies);m=np.asarray(masses,float);ii=np.asarray(body_inertias,float)
 if m.shape!=(n,)or ii.shape!=(n,3,3)or not np.isfinite(m).all()or np.any(m<=0)or not np.isfinite(ii).all():raise ContractValidationError("multibody physics differs")
 linear=np.zeros((n,3));angular=np.zeros((n,3));pair_audits=[]
 for k,x in enumerate(interactions):
  if not isinstance(x,dict)or isinstance(x.get("body_a"),bool)or isinstance(x.get("body_b"),bool)or not isinstance(x.get("body_a"),int)or not isinstance(x.get("body_b"),int):raise ContractValidationError("internal interaction differs")
  a=x["body_a"];b=x["body_b"];c=np.asarray(x.get("point_world"),float);p=np.asarray(x.get("impulse_on_a_world"),float)
  if a<0 or b<0 or a>=n or b>=n or a==b or c.shape!=(3,)or p.shape!=(3,)or not np.isfinite(c).all()or not np.isfinite(p).all():raise ContractValidationError("internal interaction geometry differs")
  try:pa=np.asarray(bodies[a]["pose"]["position"],float);pb=np.asarray(bodies[b]["pose"]["position"],float);ra=np.asarray(bodies[a]["pose"]["rotation"],float);rb=np.asarray(bodies[b]["pose"]["rotation"],float)
  except(KeyError,TypeError)as error:raise ContractValidationError("internal body pose differs")from error
  la=ra.T@np.cross(c-pa,p);lb=rb.T@np.cross(c-pb,-p);linear[a]+=p;linear[b]-=p;angular[a]+=la;angular[b]+=lb
  net_linear=p-p;net_torque=pa*0+np.cross(pa,p)+ra@la+np.cross(pb,-p)+rb@lb;pair_audits.append({"interaction":k,"net_linear_impulse":net_linear,"net_world_torque_impulse":net_torque})
 net_linear=linear.sum(axis=0);net_torque=np.zeros(3)
 for i in range(n):net_torque+=np.cross(np.asarray(bodies[i]["pose"]["position"],float),linear[i])+np.asarray(bodies[i]["pose"]["rotation"],float)@angular[i]
 next_bodies=[];child=[]
 for i in range(n):
  result=advance_spatial_rigid_body(bodies[i],float(m[i]),ii[i],np.zeros(3),np.zeros(3),linear[i],angular[i],dt,tolerance=tolerance,max_iterations=max_iterations)
  if result["state"]is None:return{"schema_version":"worldmodel-multibody-internal-wrenches/1.0","status":"abstained_child_transition","bodies":None,"failed_body":i,"authority":_authority()}
  next_bodies.append(result["state"]);child.append(result)
 work=sum(x["state"]["transition"]["discrete_work"]for x in child);de=sum(x["state"]["transition"]["kinetic_energy_after"]-x["state"]["transition"]["kinetic_energy_before"]for x in child)
 return{"schema_version":"worldmodel-multibody-internal-wrenches/1.0","status":"accepted_multibody_internal_wrenches","bodies":next_bodies,"linear_impulses_world":linear,"angular_impulses_body":angular,"pair_audits":pair_audits,"net_internal_linear_impulse":net_linear,"net_internal_world_torque_impulse":net_torque,"summed_discrete_work":float(work),"summed_kinetic_change":float(de),"energy_identity_residual":float(abs(de-work)),"authority":_authority()}
__all__=["advance_multibody_internal_wrenches"]
