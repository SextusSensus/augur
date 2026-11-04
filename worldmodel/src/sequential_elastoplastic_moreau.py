"""Unrepaired sequential normal Moreau plus elastoplastic tangent composition."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError
from .persistent_normal_moreau_step import step_persistent_normal_contact
from .spatial_elastoplastic_friction import update_spatial_elastoplastic_friction

def _authority():return{"runtime_active":False,"hardware_approved":False,"execution_authorized":False}
def _skew(x):return np.array([[0.,-x[2],x[1]],[x[2],0.,-x[0]],[-x[1],x[0],0.]])

def step_sequential_elastoplastic_moreau(bodies,masses,body_inertias,external_forces_world,
        external_torques_body,contacts,gaps,previous_elastoplastic,stiffness,friction,dt,
        mode_budget=256,tolerance=1e-10):
 normal=step_persistent_normal_contact(bodies,masses,body_inertias,external_forces_world,external_torques_body,contacts,gaps,dt,mode_budget,tolerance)
 if normal["normal_impulses"]is None:return{"schema_version":"worldmodel-sequential-elastoplastic-moreau/1.0","status":"abstained_normal_stage","next_bodies":None,"next_elastoplastic":None,"normal_stage":normal,"authority":_authority()}
 nb=len(bodies);nc=len(contacts);mass=np.asarray(masses,float);inertia=np.asarray(body_inertias,float);minv=np.zeros((6*nb,6*nb));gmass=np.zeros_like(minv);gmat=np.zeros((3*nc,6*nb));jn=np.zeros((nc,6*nb));normals=[]
 for k in range(nb):
  inv=np.linalg.inv(inertia[k]);minv[6*k:6*k+3,6*k:6*k+3]=np.eye(3)/mass[k];minv[6*k+3:6*k+6,6*k+3:6*k+6]=inv;gmass[6*k:6*k+3,6*k:6*k+3]=mass[k]*np.eye(3);gmass[6*k+3:6*k+6,6*k+3:6*k+6]=inertia[k]
 for k,x in enumerate(contacts):
  a=x["body_a"];b=x["body_b"];point=np.asarray(x["point_world"],float);n=np.asarray(x["normal_b_to_a"],float);n=n/np.linalg.norm(n);pa=np.asarray(bodies[a]["pose"]["position"],float);ra=np.asarray(bodies[a]["pose"]["rotation"],float);block=np.zeros((3,6*nb));block[:,6*a:6*a+3]=np.eye(3);block[:,6*a+3:6*a+6]=-_skew(point-pa)@ra
  if b>=0:
   pb=np.asarray(bodies[b]["pose"]["position"],float);rb=np.asarray(bodies[b]["pose"]["rotation"],float);block[:,6*b:6*b+3]=-np.eye(3);block[:,6*b+3:6*b+6]=_skew(point-pb)@rb
  gmat[3*k:3*k+3]=block;jn[k]=n@block;normals.append(n)
 qn=np.asarray(normal["next_generalized_velocity"],float);relative=(gmat@qn).reshape(nc,3);increments=np.asarray([dt*(np.eye(3)-np.outer(normals[k],normals[k]))@relative[k]for k in range(nc)])
 constitutive=update_spatial_elastoplastic_friction(previous_elastoplastic,bodies,contacts,normal["normal_forces"],increments,stiffness,friction,dt,tolerance)
 traction=np.asarray(constitutive["contact_tractions_world"],float);tangent_impulse=(dt*traction).reshape(-1);q1=qn+minv@gmat.T@tangent_impulse;final_gaps=np.asarray(gaps,float)+dt*(jn@q1);tangent_kinetic=float(.5*q1@gmass@q1-.5*qn@gmass@qn);stored=float(np.sum(constitutive["stored_energy_change"]));combined=tangent_kinetic+stored
 next_bodies=[]
 for k,x in enumerate(normal["next_bodies"]):next_bodies.append({**x,"linear_velocity_world":q1[6*k:6*k+3].copy(),"angular_velocity_body":q1[6*k+3:6*k+6].copy(),"status":"advanced_sequential_elastoplastic_body"})
 tangent_momentum=gmass@(q1-qn)-gmat.T@tangent_impulse
 return{"schema_version":"worldmodel-sequential-elastoplastic-moreau/1.0","status":"completed_unrepaired_sequential_audit","next_bodies":next_bodies,"next_elastoplastic":constitutive,"normal_stage":normal,"tangent_increments_world":increments,"contact_tractions_world":traction,"tangent_impulses_world":dt*traction,"next_generalized_velocity":q1,"final_gaps":final_gaps,"maximum_final_penetration":float(max(0.,-np.min(final_gaps))),"tangent_kinetic_energy_change":tangent_kinetic,"stored_energy_change":stored,"combined_tangent_stored_energy_change":combined,"constitutive_dissipation":float(constitutive["total_dissipation"]),"tangent_momentum_residual":float(np.max(np.abs(tangent_momentum))),"required_modes":normal["required_modes"],"modes_evaluated":normal["modes_evaluated"],"authority":_authority()}

__all__=["step_sequential_elastoplastic_moreau"]
