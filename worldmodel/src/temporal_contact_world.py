"""Atomic temporal world transitions from structured changing-contact observations."""
from __future__ import annotations
import numpy as np
from .certified_contact_solver_router import step_certified_routed_contact
from .contact_memory_reconciliation import empty_elastoplastic_memory,reconcile_contact_memory
from .contracts import ContractValidationError
from .expansion_lie_group_pose import advance_expansion_spatial_pose

def _authority():return{"runtime_active":False,"hardware_approved":False,"execution_authorized":False}

def initialize_temporal_contact_world(bodies):
 if not isinstance(bodies,list)or not bodies:raise ContractValidationError("temporal body population differs")
 steps={x.get("step")for x in bodies};times={float(x.get("time"))for x in bodies}
 if len(steps)!=1 or len(times)!=1:raise ContractValidationError("temporal body clocks differ")
 step=steps.pop();time=times.pop();return{"schema_version":"worldmodel-temporal-contact-world/1.0","status":"initialized_temporal_contact_world","step":step,"time":time,"bodies":bodies,"elastoplastic":empty_elastoplastic_memory(step,time),"active_contact_ids":(),"last_lifecycle":{"born":(),"retained":(),"released":()},"authority":_authority()}

def _free_step(bodies,masses,inertias,forces,torques,dt):
 out=[]
 for j,b in enumerate(bodies):
  inv=np.linalg.inv(inertias[j]);v=np.asarray(b["linear_velocity_world"],float)+dt*np.asarray(forces[j],float)/masses[j];w0=np.asarray(b["angular_velocity_body"],float);w=w0+dt*inv@(np.asarray(torques[j],float)-np.cross(w0,inertias[j]@w0));pose=advance_expansion_spatial_pose(b["pose"],v,w,dt);out.append({"schema_version":"worldmodel-spatial-rigid-body/1.0","status":"advanced_temporal_free_body","step":b["step"]+1,"time":float(b["time"]+dt),"pose":pose,"linear_velocity_world":v,"angular_velocity_body":w,"authority":_authority()})
 return out

def step_temporal_contact_world(previous,masses,body_inertias,external_forces_world,
        external_torques_body,contacts,gaps,stiffness,friction,dt,**router_policy):
 if previous.get("schema_version")!="worldmodel-temporal-contact-world/1.0":raise ContractValidationError("temporal world state differs")
 ids=tuple(x.get("contact_id")for x in contacts)if isinstance(contacts,list)else();rec=reconcile_contact_memory(previous["elastoplastic"],ids);lifecycle={k:rec[k]for k in("born","retained","released","released_stored_energy")}
 if not contacts:
  bodies=_free_step(previous["bodies"],np.asarray(masses,float),np.asarray(body_inertias,float),np.asarray(external_forces_world,float),np.asarray(external_torques_body,float),dt);memory=empty_elastoplastic_memory(previous["step"]+1,previous["time"]+dt);route={"schema_version":"worldmodel-certified-contact-solver-router/1.0","status":"accepted_temporal_free_step","selected_solver":"free_dynamics","attempted_solvers":["free_dynamics"],"next_bodies":bodies,"next_elastoplastic":memory,"normal_impulses":np.zeros(0),"authority":_authority()}
 else:
  route=step_certified_routed_contact(previous["bodies"],masses,body_inertias,external_forces_world,external_torques_body,contacts,gaps,rec["memory"],stiffness,friction,dt,**router_policy)
  if route.get("next_bodies")is None:return{"schema_version":"worldmodel-temporal-contact-transition/1.0","status":"abstained_temporal_contact_transition","next_world":None,"route_result":route,"lifecycle":lifecycle,"authority":_authority()}
  bodies=route["next_bodies"];memory=route["next_elastoplastic"]
 released=rec["released_stored_energy"];route_diss=float(route.get("constitutive_dissipation",0.));route_combined=float(route.get("combined_energy_change",0.));world={"schema_version":"worldmodel-temporal-contact-world/1.0","status":"advanced_temporal_contact_world","step":previous["step"]+1,"time":float(previous["time"]+dt),"bodies":bodies,"elastoplastic":memory,"active_contact_ids":ids,"last_lifecycle":lifecycle,"authority":_authority()}
 return{"schema_version":"worldmodel-temporal-contact-transition/1.0","status":"accepted_temporal_contact_transition","next_world":world,"route_result":route,"lifecycle":lifecycle,"temporal_combined_energy_change":route_combined-released,"temporal_constitutive_dissipation":route_diss+released,"authority":_authority()}

__all__=["initialize_temporal_contact_world","step_temporal_contact_world"]
