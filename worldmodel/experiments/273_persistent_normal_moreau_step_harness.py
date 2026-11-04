"""Round 273 persistent normal Moreau step sealed Gauntlet."""
import json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.full_velocity_passive_impact import derive_full_velocity_passive_impulses
from src.persistent_normal_moreau_step import step_persistent_normal_contact
from src.sealed_evaluation import canonical
from src.spatial_rigid_body_dynamics import initialize_spatial_rigid_body

def rotation(rng):
 q,_=np.linalg.qr(rng.normal(size=(3,3)))
 if np.linalg.det(q)<0:q[:,0]*=-1
 return q
def population(rng,n):
 b=[];m=[];i=[]
 for _ in range(n):b.append(initialize_spatial_rigid_body(rng.normal(size=3),rotation(rng),rng.normal(size=3),rng.normal(size=3)));m.append(rng.uniform(.5,5));x=rng.normal(size=(3,3));i.append(x.T@x+.8*np.eye(3))
 return b,np.asarray(m),np.asarray(i)
def contact(rng,n):
 a=int(rng.integers(n));b=-1 if rng.random()<.25 else int(rng.integers(n-1));b=b+(b>=a)if b>=0 else b;return{"body_a":a,"body_b":b,"point_world":rng.normal(size=3),"normal_b_to_a":rng.normal(size=3)}
def solve(b,m,i,f,t,c,g,dt=.01,**kw):return step_persistent_normal_contact(b,m,i,f,t,c,g,dt,**kw)
def reject(call):
 try:call();return False
 except(ContractValidationError,ValueError,TypeError,np.linalg.LinAlgError):return True
def stack(n):
 b=[initialize_spatial_rigid_body(np.array([0.,0.,j+.5]),np.eye(3),np.zeros(3),np.zeros(3))for j in range(n)];c=[{"body_a":0,"body_b":-1,"point_world":np.array([0.,0.,0.]),"normal_b_to_a":np.array([0.,0.,1.])}]+[{"body_a":j,"body_b":j-1,"point_world":np.array([0.,0.,float(j)]),"normal_b_to_a":np.array([0.,0.,1.])}for j in range(1,n)];return b,c
def main():
 stack_errors=[];static_velocity=[]
 for n in (1,2,3):
  b,c=stack(n);m=np.ones(n);i=np.repeat(np.eye(3)[None],n,axis=0);o=solve(b,m,i,np.tile([0,0,-9.81],(n,1)),np.zeros((n,3)),c,np.zeros(n));expected=9.81*np.arange(n,0,-1);stack_errors.append(np.max(np.abs(o["normal_forces"]-expected)));static_velocity.append(np.max(np.abs(o["next_generalized_velocity"])))
 rng=np.random.default_rng(27301);rows=[];comp=[];penetration=[];energy=[];identity=[];free_mom=[];contact_mom=[];linear=[];torque=[];manifold=[]
 for _ in range(500):
  n=int(rng.integers(2,6));b,m,i=population(rng,n);count=int(rng.integers(1,min(8,5*n)+1));c=[contact(rng,n)for _ in range(count)];g=rng.uniform(0,.05,size=count);f=rng.normal(size=(n,3));t=rng.normal(size=(n,3));o=solve(b,m,i,f,t,c,g);rows.append((o,b,m,i,f,t,c,g));comp.append(o["complementarity_residual"]);penetration.append(o["gap_penetration"]);energy.append(max(0.,o["contact_energy_change"]));identity.append(o["contact_energy_identity_residual"]);free_mom.append(o["free_momentum_residual"]);contact_mom.append(o["contact_momentum_residual"]);total=o["body_linear_contact_impulses_world"].sum(axis=0)+o["world_reaction_linear_impulse"];linear.append(np.max(np.abs(total)));net=o["world_reaction_torque_about_origin"].copy()
  for k,body in enumerate(b):net+=np.cross(body["pose"]["position"],o["body_linear_contact_impulses_world"][k])+body["pose"]["rotation"]@o["body_angular_contact_impulses_body"][k]
  torque.append(np.max(np.abs(net)))
  for x in o["next_bodies"]:r=x["pose"]["rotation"];manifold.append(max(np.max(np.abs(r.T@r-np.eye(3))),abs(np.linalg.det(r)-1)))
 b,m,i=population(rng,4);c=[]
 for a,d in ((0,1),(2,3)):c.append({"body_a":a,"body_b":d,"point_world":rng.normal(size=3),"normal_b_to_a":rng.normal(size=3)})
 normal=[{**x}for x in c];moreau=solve(b,m,i,np.zeros((4,3)),np.zeros((4,3)),c,np.zeros(2),dt=.01);impact=derive_full_velocity_passive_impulses(b,m,i,normal,0.,mode_budget=4);reduction=np.max(np.abs(moreau["next_generalized_velocity"]-impact["generalized_velocity_after"]))
 cb=[initialize_spatial_rigid_body(np.zeros(3),np.eye(3),np.zeros(3),np.zeros(3))];cm=np.array([2.]);ci=np.eye(3)[None];cc=[{"body_a":0,"body_b":-1,"point_world":np.zeros(3),"normal_b_to_a":np.array([0.,1.,0.])}];errors=[]
 for steps in (10,20,40):
  state=cb;dt=1/steps
  for _ in range(steps):state=solve(state,cm,ci,np.array([[4.,0,0]]),np.zeros((1,3)),cc,np.array([10.]),dt=dt)["next_bodies"]
  errors.append(abs(state[0]["pose"]["position"][0]-1.))
 convergence=(errors[0]/errors[1],errors[1]/errors[2])
 o,b,m,i,f,t,c,g=rows[0];perm=np.arange(len(c))[::-1];po=solve(b,m,i,f,t,[c[k]for k in perm],g[perm]);un=np.empty(len(c));un[perm]=po["normal_impulses"];contact_error=np.max(np.abs(un-o["normal_impulses"]));bp=np.arange(len(b))[::-1];inv=np.empty(len(b),int);inv[bp]=np.arange(len(b));pc=[{**x,"body_a":int(inv[x["body_a"]]),"body_b":(-1 if x["body_b"]<0 else int(inv[x["body_b"]]))}for x in c];bo=solve([b[k]for k in bp],m[bp],i[bp],f[bp],t[bp],pc,g);body_error=np.max(np.abs(bo["normal_impulses"]-o["normal_impulses"]));q=rotation(rng);origin=rng.normal(size=3);wb=[initialize_spatial_rigid_body(q@x["pose"]["position"]+origin,q@x["pose"]["rotation"],q@x["linear_velocity_world"],x["angular_velocity_body"])for x in b];wc=[{**x,"point_world":q@x["point_world"]+origin,"normal_b_to_a":q@x["normal_b_to_a"]}for x in c];wo=solve(wb,m,i,f@q.T,t,wc,g);world_error=np.max(np.abs(wo["normal_impulses"]-o["normal_impulses"]));replay=solve(b,m,i,f,t,c,g);budget=solve(b,m,i,f,t,c,g,mode_budget=1);invalid=reject(lambda:solve(b,m,i,f,t,[{**c[0],"body_b":-2}],g[:1]));work=all(x[0]["modes_evaluated"]==1<<len(x[6])for x in rows);nongrant=all(not x[0]["authority"]["execution_authorized"]and not x[0]["authority"]["hardware_approved"]for x in rows)
 gates=[("one_two_three_body_supported_weights_are_exact",max(stack_errors)<=2e-12 and max(static_velocity)<=2e-12),("gap_complementarity_and_nonpenetration_hold",max(comp)<=2e-9 and max(penetration)<=2e-12),("contact_projection_is_passive_with_exact_energy_identity",max(energy)==0. and max(identity)<=2e-10),("free_and_contact_generalized_momentum_balances_hold",max(free_mom)<=2e-12 and max(contact_mom)<=2e-12),("internal_and_world_reaction_wrenches_balance",max(linear)<=2e-12 and max(torque)<=2e-11),("zero_gap_step_reduces_to_accepted_inelastic_projection",reduction<=2e-9),("no_contact_constant_force_is_first_order_and_pose_stays_on_manifold",all(1.9<x<2.1 for x in convergence)and max(manifold)<=2e-12),("contact_body_and_world_equivariance_hold",contact_error<=2e-9 and body_error<=2e-9 and world_error<=2e-9),("replay_budget_refusal_validation_and_mode_accounting",np.array_equal(replay["normal_impulses"],o["normal_impulses"])and budget["normal_impulses"]is None and budget["next_bodies"]is None and invalid and work),("all_persistent_normal_outputs_are_nongranting",nongrant)]
 result="PASS"if all(v for _,v in gates)else"FAIL";evidence={"round":273,"title":"Persistent normal Moreau step","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"random_populations":len(rows),"maximum_contacts":8,"maximum_stack_load_error":float(max(stack_errors)),"maximum_static_velocity":float(max(static_velocity)),"maximum_complementarity_residual":float(max(comp)),"maximum_gap_penetration":float(max(penetration)),"maximum_positive_contact_energy":float(max(energy)),"maximum_contact_energy_identity_residual":float(max(identity)),"maximum_free_momentum_residual":float(max(free_mom)),"maximum_contact_momentum_residual":float(max(contact_mom)),"maximum_internal_linear_residual":float(max(linear)),"maximum_wrench_torque_residual":float(max(torque)),"inelastic_reduction_error":float(reduction),"constant_force_errors":[float(x)for x in errors],"constant_force_convergence_ratios":[float(x)for x in convergence],"maximum_pose_manifold_residual":float(max(manifold)),"contact_permutation_error":float(contact_error),"body_permutation_error":float(body_error),"world_frame_error":float(world_error),"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"Gap-aware persistent normal complementarity solves support loads and advances spatial rigid bodies with a first-order Moreau step.","not_demonstrated":"Tangential integration, changing-J gap geometry, higher order, CCD, hardware, or authority."}}
 (ROOT/"data"/"round-273-persistent-normal-moreau-step.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
