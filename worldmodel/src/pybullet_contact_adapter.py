"""External PyBullet impulse-response adapter for planar contact operators."""
from __future__ import annotations
import numpy as np
from .contact_operator_adapter import validate_scene
from .contracts import ContractValidationError

def probe_pybullet_operator(scene,timestep=1/240,force_timestep=None,force_sign=1.,linear_damping=0.,reset_each_probe=True,include_compliance=True):
 masses,vel,pairs,normals,tangents,mu,eps=validate_scene(scene)
 if not np.isfinite(timestep)or timestep<=0 or force_timestep is not None and(not np.isfinite(force_timestep)or force_timestep<=0)or not np.isfinite(force_sign)or force_sign==0 or not np.isfinite(linear_damping)or linear_damping<0 or not isinstance(reset_each_probe,bool)or not isinstance(include_compliance,bool):raise ContractValidationError("PyBullet probe policy differs")
 try:import pybullet as bullet
 except ImportError as error:raise ContractValidationError("PyBullet backend is unavailable")from error
 client=bullet.connect(bullet.DIRECT)
 if client<0:raise ContractValidationError("PyBullet DIRECT connection failed")
 bodies=[];positions=[];resets=0;steps=0;force_calls=0;n=2*len(mu);actual_force_dt=timestep if force_timestep is None else force_timestep
 try:
  bullet.resetSimulation(physicsClientId=client);bullet.setGravity(0,0,0,physicsClientId=client);bullet.setTimeStep(timestep,physicsClientId=client)
  for i,mass in enumerate(masses):
   position=[float(i)*2.,0.,0.];body=bullet.createMultiBody(baseMass=float(mass),baseCollisionShapeIndex=-1,baseVisualShapeIndex=-1,basePosition=position,physicsClientId=client);bullet.changeDynamics(body,-1,linearDamping=float(linear_damping),angularDamping=0.,physicsClientId=client);bodies.append(body);positions.append(position)
  def reset_state():
   nonlocal resets
   for body,position,velocity in zip(bodies,positions,vel):bullet.resetBasePositionAndOrientation(body,position,[0,0,0,1],physicsClientId=client);bullet.resetBaseVelocity(body,[float(velocity[0]),float(velocity[1]),0.],[0,0,0],physicsClientId=client)
   resets+=1
  def observe():
   current=[]
   for body in bodies:current.append(np.asarray(bullet.getBaseVelocity(body,physicsClientId=client)[0][:2],float))
   current=np.asarray(current);out=np.empty(n)
   for i,(a,b)in enumerate(pairs):
    relative=(current[b]if b>=0 else 0)-(current[a]if a>=0 else 0);out[2*i]=normals[i]@relative;out[2*i+1]=tangents[i]@relative
   return out
  reset_state();bullet.stepSimulation(physicsClientId=client);steps+=1;baseline=observe();matrix=np.empty((n,n))
  for column in range(n):
   if reset_each_probe:reset_state()
   contact=column//2;direction=normals[contact]if column%2==0 else tangents[contact];impulse=force_sign*direction;force=impulse/actual_force_dt
   for body,sign in((pairs[contact,0],-1.),(pairs[contact,1],1.)):
    if body>=0:
     bullet.applyExternalForce(bodies[body],-1,[float(sign*force[0]),float(sign*force[1]),0.],positions[body],bullet.WORLD_FRAME,physicsClientId=client);force_calls+=1
   bullet.stepSimulation(physicsClientId=client);steps+=1;matrix[:,column]=observe()-baseline
  if include_compliance:matrix+=eps*np.eye(n)
  operator={"matrix":matrix,"demand":-baseline,"friction":mu.copy(),"backend":"pybullet_impulse_response","probe_calls":n+1}
  metadata={"engine":"pybullet","api_version":int(bullet.getAPIVersion()),"connection_mode":"DIRECT","native_collision_solver_active":False,"timestep_seconds":float(timestep),"force_timestep_seconds":float(actual_force_dt),"force_units":"N","impulse_units":"N s","velocity_units":"m/s","reset_count":resets,"step_count":steps,"force_applications":force_calls,"bodies":len(bodies),"contacts":len(mu)}
 finally:
  bullet.disconnect(physicsClientId=client)
 metadata["connection_cleaned"]=not bullet.isConnected(client);operator["metadata"]=metadata;return operator
__all__=["probe_pybullet_operator"]
