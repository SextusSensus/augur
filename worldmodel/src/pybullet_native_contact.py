"""Controlled PyBullet native sphere-plane contact and spatial cone prediction."""
from __future__ import annotations
import numpy as np
from .contracts import ContractValidationError
from .frictional_cone_contact import solve_frictional_cones
from .sparse_graph_contact_solver import dense_to_csr

def predict_sphere_contact(mass,radius,normal_velocity,tangent_velocity,friction,tolerance=1e-12):
 values=np.asarray([mass,radius,normal_velocity,tangent_velocity,friction],float)
 if not np.isfinite(values).all()or mass<=0 or radius<=0 or friction<0:raise ContractValidationError("sphere cone inputs differ")
 inertia=.4*mass*radius*radius;matrix=np.diag([1/mass,1/mass+radius*radius/inertia]);demand=np.array([-normal_velocity,-tangent_velocity]);r,c,v=dense_to_csr(matrix);result=solve_frictional_cones(r,c,v,demand,np.array([friction]),tolerance=tolerance,max_iterations=100000)
 if result["status"]!="converged_frictional_contact":raise ContractValidationError("sphere cone prediction did not converge")
 impulse=result["impulses"];linear=np.array([tangent_velocity+impulse[1]/mass,normal_velocity+impulse[0]/mass]);angular_y=-radius*impulse[1]/inertia;contact_tangent_after=linear[0]-radius*angular_y
 return{"impulse":impulse,"normal_impulse":float(impulse[0]),"tangent_impulse":float(impulse[1]),"linear_velocity_tangent_normal":linear,"angular_velocity_y":float(angular_y),"contact_tangent_velocity":float(contact_tangent_after),"effective_matrix":matrix,"authority":{"runtime_active":False,"command_executed":False,"hardware_approved":False}}
def predict_normal_first_sphere_contact(mass,radius,normal_velocity,tangent_velocity,friction):
 values=np.asarray([mass,radius,normal_velocity,tangent_velocity,friction],float)
 if not np.isfinite(values).all()or mass<=0 or radius<=0 or friction<0:raise ContractValidationError("normal-first sphere inputs differ")
 inertia=.4*mass*radius*radius;ann=1/mass;att=1/mass+radius*radius/inertia;normal=max(0.,-normal_velocity/ann);unbounded=-tangent_velocity/att;tangent=float(np.clip(unbounded,-friction*normal,friction*normal))if normal>0 else 0.;impulse=np.array([normal,tangent]);linear=np.array([tangent_velocity+tangent/mass,normal_velocity+normal/mass]);angular_y=-radius*tangent/inertia;contact_tangent=linear[0]-radius*angular_y
 return{"impulse":impulse,"normal_impulse":normal,"tangent_impulse":tangent,"linear_velocity_tangent_normal":linear,"angular_velocity_y":float(angular_y),"contact_tangent_velocity":float(contact_tangent),"effective_matrix":np.diag([ann,att]),"normal_active":bool(normal>0),"authority":{"runtime_active":False,"command_executed":False,"hardware_approved":False}}
def native_pybullet_sphere_contact(mass,radius,normal_velocity,tangent_velocity,friction,timestep=1/240):
 values=np.asarray([mass,radius,normal_velocity,tangent_velocity,friction,timestep],float)
 if not np.isfinite(values).all()or mass<=0 or radius<=0 or friction<0 or timestep<=0:raise ContractValidationError("native sphere inputs differ")
 try:import pybullet as bullet
 except ImportError as error:raise ContractValidationError("PyBullet backend is unavailable")from error
 client=bullet.connect(bullet.DIRECT)
 if client<0:raise ContractValidationError("PyBullet native DIRECT connection failed")
 try:
  bullet.resetSimulation(physicsClientId=client);bullet.setGravity(0,0,0,physicsClientId=client);bullet.setTimeStep(timestep,physicsClientId=client);bullet.setPhysicsEngineParameter(numSolverIterations=100,solverResidualThreshold=0,contactERP=0,physicsClientId=client)
  plane_shape=bullet.createCollisionShape(bullet.GEOM_PLANE,physicsClientId=client);plane=bullet.createMultiBody(0,plane_shape,physicsClientId=client);bullet.changeDynamics(plane,-1,lateralFriction=1.,restitution=0,physicsClientId=client)
  sphere_shape=bullet.createCollisionShape(bullet.GEOM_SPHERE,radius=radius,physicsClientId=client);sphere=bullet.createMultiBody(mass,sphere_shape,-1,[0,0,radius],physicsClientId=client);bullet.changeDynamics(sphere,-1,lateralFriction=friction,restitution=0,linearDamping=0,angularDamping=0,physicsClientId=client);bullet.resetBaseVelocity(sphere,[tangent_velocity,0,normal_velocity],[0,0,0],physicsClientId=client);bullet.stepSimulation(physicsClientId=client)
  points=bullet.getContactPoints(sphere,plane,physicsClientId=client);normal_force=0.;friction_world=np.zeros(3);normal=np.array([0.,0.,1.]);distance=None
  if points:
   point=points[0];normal=np.asarray(point[7],float);distance=float(point[8]);normal_force=float(point[9]);friction_world=timestep*(float(point[10])*np.asarray(point[11],float)+float(point[12])*np.asarray(point[13],float))
  linear3,angular3=bullet.getBaseVelocity(sphere,physicsClientId=client);linear3=np.asarray(linear3,float);angular3=np.asarray(angular3,float);normal_impulse=normal_force*timestep;tangent=np.array([1.,0.,0.]);tangent_impulse=float(friction_world@tangent);contact_tangent=float(linear3[0]-radius*angular3[1])
  record={"normal_impulse":normal_impulse,"tangent_impulse":tangent_impulse,"impulse":np.array([normal_impulse,tangent_impulse]),"reported_normal_force":normal_force,"reported_friction_impulse_world":friction_world,"contact_normal_world":normal,"declared_tangent_world":tangent,"contact_distance":distance,"linear_velocity_tangent_normal":np.array([linear3[0],linear3[2]]),"angular_velocity_y":float(angular3[1]),"contact_tangent_velocity":contact_tangent,"friction":float(friction),"timestep_seconds":float(timestep),"force_units":"N","impulse_units":"N s","velocity_units":"m/s","api_version":int(bullet.getAPIVersion()),"contact_points":len(points),"authority":{"runtime_active":False,"command_executed":False,"hardware_approved":False}}
 finally:bullet.disconnect(physicsClientId=client)
 record["connection_cleaned"]=not bullet.isConnected(client);return record
def validate_native_contact_record(record,tolerance=1e-10):
 authority={"runtime_active":False,"command_executed":False,"hardware_approved":False}
 try:
  required={"normal_impulse","tangent_impulse","impulse","reported_normal_force","reported_friction_impulse_world","contact_normal_world","declared_tangent_world","contact_distance","linear_velocity_tangent_normal","angular_velocity_y","contact_tangent_velocity","friction","timestep_seconds","force_units","impulse_units","velocity_units","api_version","contact_points","authority","connection_cleaned"}
  if set(record)!=required or record["force_units"]!="N"or record["impulse_units"]!="N s"or record["velocity_units"]!="m/s"or not record["connection_cleaned"]:raise ContractValidationError("native contact record schema differs")
  impulse=np.asarray(record["impulse"],float);normal=np.asarray(record["contact_normal_world"],float);tangent=np.asarray(record["declared_tangent_world"],float);friction_world=np.asarray(record["reported_friction_impulse_world"],float);mu=float(record["friction"]);dt=float(record["timestep_seconds"])
  if impulse.shape!=(2,)or normal.shape!=(3,)or tangent.shape!=(3,)or friction_world.shape!=(3,)or not np.isfinite(impulse).all()or mu<0 or dt<=0 or abs(np.linalg.norm(normal)-1)>tolerance or abs(np.linalg.norm(tangent)-1)>tolerance or abs(normal@tangent)>tolerance or abs(impulse[0]-record["reported_normal_force"]*dt)>tolerance or abs(impulse[1]-friction_world@tangent)>tolerance or impulse[0]<-tolerance or abs(impulse[1])>mu*impulse[0]+tolerance:raise ContractValidationError("native contact record physics differs")
 except(ContractValidationError,ValueError,TypeError):return{"status":"abstained_invalid_native_contact","record":None,"authority":authority}
 return{"status":"validated_native_contact","record":record,"authority":authority}
__all__=["predict_sphere_contact","predict_normal_first_sphere_contact","native_pybullet_sphere_contact","validate_native_contact_record"]
