"""Recursive planar frictional contact-chain dynamics with explicit gaps."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError
from .multicontact_coulomb import solve_multicontact_coulomb
from .sparse_graph_contact_solver import dense_to_csr

def _chain_jacobian(bodies):
 j=np.zeros((2*bodies,2*bodies))
 for contact in range(bodies):
  lower=contact-1;upper=contact;ni=2*contact;ti=ni+1
  if lower>=0:j[ni,2*lower+1]=-1;j[ti,2*lower]=-1
  j[ni,2*upper+1]=1;j[ti,2*upper]=1
 return j
def step_frictional_chain(masses,velocities,tangent_positions,gaps,forces,friction,timestep,tolerance=1e-10,max_iterations=100000):
 m=np.asarray(masses,float);vel=np.asarray(velocities,float);pos=np.asarray(tangent_positions,float);gap=np.asarray(gaps,float);force=np.asarray(forces,float);mu=np.asarray(friction,float);bodies=len(m)
 if bodies==0 or vel.shape!=(bodies,2)or pos.shape!=(bodies,)or gap.shape!=(bodies,)or force.shape!=(bodies,2)or mu.shape!=(bodies,)or not all(np.isfinite(x).all()for x in(m,vel,pos,gap,force,mu))or np.any(m<=0)or np.any(gap<0)or np.any(mu<0)or not np.isfinite(timestep)or timestep<=0:raise ContractValidationError("persistent frictional state differs")
 j=_chain_jacobian(bodies);inverse=np.repeat(1/m,2);flat=vel.reshape(-1);free=flat+timestep*inverse*force.reshape(-1);operator=j@np.diag(inverse)@j.T;relative=j@free;demand=-relative;demand[0::2]-=gap/timestep;r,c,v=dense_to_csr(operator);contact=solve_multicontact_coulomb(r,c,v,demand,mu,tolerance,max_iterations)
 authority={"runtime_active":False,"command_executed":False,"hardware_approved":False}
 if contact["status"]!="converged_multicontact_coulomb":return{"schema_version":"worldmodel-persistent-frictional-chain/1.0","status":"abstained_contact_solve","next_state":None,"contact":contact,"authority":authority}
 impulse=contact["impulses"];next_flat=free+inverse*(j.T@impulse);next_velocity=next_flat.reshape(bodies,2);next_position=pos+timestep*next_velocity[:,0];raw_gap=gap+timestep*(j[0::2]@next_flat);gap_violation=max(0.,-float(np.min(raw_gap)))
 if gap_violation>2*tolerance*timestep:return{"schema_version":"worldmodel-persistent-frictional-chain/1.0","status":"abstained_gap_residual","next_state":None,"contact":contact,"gap_violation":gap_violation,"authority":authority}
 next_gap=np.maximum(raw_gap,0.);correction=float(np.max(np.abs(next_gap-raw_gap)));momentum=m[:,None]*(next_velocity-vel)-timestep*force-(j.T@impulse).reshape(bodies,2);gap_complementarity=float(np.max(np.abs(contact["normal_impulses"]*raw_gap/timestep)))
 return{"schema_version":"worldmodel-persistent-frictional-chain/1.0","status":"accepted_frictional_transition","next_state":{"velocities":next_velocity,"tangent_positions":next_position,"gaps":next_gap},"contact":contact,"free_velocity":free.reshape(bodies,2),"momentum_balance_residual":float(np.max(np.abs(momentum))),"gap_violation":gap_violation,"gap_projection_correction":correction,"gap_complementarity_residual":gap_complementarity,"authority":authority}
def rollout_frictional_chain(masses,initial_velocities,initial_positions,initial_gaps,force_sequence,friction,timestep,tolerance=1e-10,max_iterations=100000):
 sequence=np.asarray(force_sequence,float);steps=len(sequence);bodies=len(masses)
 if sequence.shape!=(steps,bodies,2)or steps==0:raise ContractValidationError("persistent force sequence differs")
 velocity=np.asarray(initial_velocities,float).copy();position=np.asarray(initial_positions,float).copy();gaps=np.asarray(initial_gaps,float).copy();transitions=[]
 for force in sequence:
  result=step_frictional_chain(masses,velocity,position,gaps,force,friction,timestep,tolerance,max_iterations)
  if result["status"]!="accepted_frictional_transition":return{"status":"abstained_rollout","states":None,"transitions":transitions+[result],"authority":result["authority"]}
  transitions.append(result);state=result["next_state"];velocity=state["velocities"];position=state["tangent_positions"];gaps=state["gaps"]
 return{"status":"accepted_frictional_rollout","states":{"velocities":velocity,"tangent_positions":position,"gaps":gaps},"transitions":transitions,"authority":{"runtime_active":False,"command_executed":False,"hardware_approved":False}}
__all__=["step_frictional_chain","rollout_frictional_chain"]
