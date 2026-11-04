"""Round 256 implicit-midpoint spatial rigid-body dynamics Gauntlet."""
import json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.spatial_rigid_body_dynamics import initialize_spatial_rigid_body,advance_spatial_rigid_body
from src.sealed_evaluation import canonical

def reject(call):
 try:call();return False
 except(ContractValidationError,ValueError,TypeError,np.linalg.LinAlgError):return True
def rotation(rng):
 q,_=np.linalg.qr(rng.normal(size=(3,3)))
 if np.linalg.det(q)<0:q[:,0]*=-1
 return q
def step(state,mass,inertia,f,tau,p,l,dt,**kw):return advance_spatial_rigid_body(state,mass,inertia,np.asarray(f),np.asarray(tau),np.asarray(p),np.asarray(l),dt,**kw)
def main():
 rng=np.random.default_rng(25601);sphere=2.5*np.eye(3);s0=initialize_spatial_rigid_body(np.zeros(3),np.eye(3),[.2,-.1,.4],[.3,-.5,.7]);f=np.array([1.,2.,-3.]);tau=np.array([.4,-.2,.1]);out=step(s0,2.,sphere,f,tau,np.zeros(3),np.zeros(3),.05);ss=out["state"];sphere_error=max(np.max(np.abs(ss["linear_velocity_world"]-(np.array([.2,-.1,.4])+.05*f/2))),np.max(np.abs(ss["angular_velocity_body"]-(np.array([.3,-.5,.7])+.05*tau/2.5))))
 mass=3.;force=np.array([3.,-6.,1.5]);dt=.01;nsteps=200;constant=initialize_spatial_rigid_body(np.zeros(3),np.eye(3),[.1,.2,-.3],np.zeros(3));acc=force/mass
 for _ in range(nsteps):constant=step(constant,mass,np.eye(3),force,np.zeros(3),np.zeros(3),np.zeros(3),dt)["state"]
 total=nsteps*dt;force_error=max(np.max(np.abs(constant["linear_velocity_world"]-(np.array([.1,.2,-.3])+total*acc))),np.max(np.abs(constant["pose"]["position"]-(total*np.array([.1,.2,-.3])+.5*acc*total*total))))
 lin=np.array([.7,-.2,.4]);ang=np.array([.3,.5,-.1]);imp=step(s0,2.,sphere,np.zeros(3),np.zeros(3),lin,ang,.02)["state"];impulse_error=max(np.max(np.abs(imp["linear_velocity_world"]-(np.array([.2,-.1,.4])+lin/2))),np.max(np.abs(imp["angular_velocity_body"]-(np.array([.3,-.5,.7])+ang/2.5))))
 inertia=np.array([[2.,.2,.1],[.2,1.4,.15],[.1,.15,.9]]);free=initialize_spatial_rigid_body(np.zeros(3),np.eye(3),np.zeros(3),[.8,-.4,.6]);e0=.5*free["angular_velocity_body"]@inertia@free["angular_velocity_body"];free_res=[]
 for _ in range(1000):rr=step(free,1.,inertia,np.zeros(3),np.zeros(3),np.zeros(3),np.zeros(3),.002);free=rr["state"];free_res.append(free["transition"]["energy_identity_residual"])
 free_drift=abs(.5*free["angular_velocity_body"]@inertia@free["angular_velocity_body"]-e0)
 momentum=[];angular=[];energy=[];outputs=[];iterations=[]
 for _ in range(500):
  b=rng.normal(size=(3,3));ii=b.T@b+.5*np.eye(3);m=float(rng.uniform(.2,8));v=rng.normal(size=3);w=rng.normal(size=3);f=rng.normal(size=3);tau=rng.normal(size=3);p=rng.normal(size=3)*.2;l=rng.normal(size=3)*.2;dtt=float(rng.uniform(1e-4,.03));prev=initialize_spatial_rigid_body(rng.normal(size=3),rotation(rng),v,w);rr=step(prev,m,ii,f,tau,p,l,dtt);outputs.append(rr);st=rr["state"];tr=st["transition"];momentum.append(np.max(np.abs(m*(st["linear_velocity_world"]-v)-tr["linear_wrench_impulse"])));wm=tr["angular_velocity_midpoint"];angular.append(np.max(np.abs(ii@(st["angular_velocity_body"]-w)+dtt*np.cross(wm,ii@wm)-tr["angular_wrench_impulse"])));energy.append(tr["energy_identity_residual"]);iterations.append(rr["iterations"])
 p0=rng.normal(size=3);r0=rotation(rng);v0=rng.normal(size=3);w0=rng.normal(size=3);b=rng.normal(size=(3,3));ii=b.T@b+np.eye(3);m=2.;f=rng.normal(size=3);tau=rng.normal(size=3);pl=rng.normal(size=3);pa=rng.normal(size=3);dt=.01;base0=initialize_spatial_rigid_body(p0,r0,v0,w0);base=step(base0,m,ii,f,tau,pl,pa,dt)["state"]
 q=rotation(rng);world=step(initialize_spatial_rigid_body(q@p0,q@r0,q@v0,w0),m,ii,q@f,tau,q@pl,pa,dt)["state"];world_error=max(np.max(np.abs(world["pose"]["position"]-q@base["pose"]["position"])),np.max(np.abs(world["pose"]["rotation"]-q@base["pose"]["rotation"])),np.max(np.abs(world["linear_velocity_world"]-q@base["linear_velocity_world"])))
 s=rotation(rng);body=step(initialize_spatial_rigid_body(p0,r0@s.T,v0,s@w0),m,s@ii@s.T,f,s@tau,pl,s@pa,dt)["state"];body_error=max(np.max(np.abs(body["pose"]["rotation"]-base["pose"]["rotation"]@s.T)),np.max(np.abs(body["angular_velocity_body"]-s@base["angular_velocity_body"])))
 replay=step(base0,m,ii,f,tau,pl,pa,dt)["state"];nonmutation=np.array_equal(base0["linear_velocity_world"],v0)and np.array_equal(base0["angular_velocity_body"],w0)
 budget=step(base0,m,ii,f,tau,pl,pa,dt,tolerance=1e-30,max_iterations=1);bad=ii.copy();bad[0,0]=-1.;invalid=reject(lambda:step(base0,m,bad,f,tau,pl,pa,dt))and reject(lambda:step(base0,0.,ii,f,tau,pl,pa,dt))and reject(lambda:step(base0,m,ii,f,tau,pl,pa,0.))
 states=[x["state"]for x in outputs]+[ss,constant,imp,free,base,world,body,replay];gates=[("spherical_inertia_matches_analytic_velocity",sphere_error<=2e-15),("constant_force_midpoint_trajectory_is_analytic",force_error<=2e-13),("pure_spherical_wrench_impulses_are_exact",impulse_error<=2e-15),("asymmetric_torque_free_rotational_energy_is_preserved",free_drift<=2e-11 and max(free_res)<=2e-12),("random_spd_momentum_and_euler_equations_hold",max(momentum)<=2e-12 and max(angular)<=2e-12),("discrete_total_kinetic_work_identity_holds",max(energy)<=2e-11),("world_frame_and_body_basis_equivariance",world_error<=2e-12 and body_error<=2e-12),("deterministic_replay_nonmutation_and_expansion_provenance",np.array_equal(replay["pose"]["position"],base["pose"]["position"])and np.array_equal(replay["angular_velocity_body"],base["angular_velocity_body"])and nonmutation and all("position_expansion"in x["pose"]for x in states)),("invalid_physics_refuses_and_budget_exposes_no_state",invalid and budget["status"]=="abstained_rotational_newton"and budget["state"]is None),("all_rigid_body_states_are_nongranting",all(not x["authority"]["execution_authorized"]and not x["authority"]["hardware_approved"]for x in states))]
 result="PASS"if all(v for _,v in gates)else"FAIL";evidence={"round":256,"title":"Spatial rigid-body wrench dynamics","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"random_transitions":len(outputs),"torque_free_steps":1000,"maximum_newton_iterations":max(iterations),"maximum_linear_momentum_residual":float(max(momentum)),"maximum_rotational_equation_residual":float(max(angular)),"maximum_energy_identity_residual":float(max(energy)),"torque_free_energy_drift":float(free_drift),"world_frame_error":float(world_error),"body_basis_error":float(body_error),"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"One free spatial rigid body advances under world force and body torque/impulses with implicit-midpoint Euler dynamics and discrete energy accounting.","not_demonstrated":"Articulated or multi-body constraints, collision generation, learned action selection, hardware, or execution authority."}}
 (ROOT/"data"/"round-256-spatial-rigid-body-dynamics.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
