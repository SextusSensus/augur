"""Round 263 simultaneous spatial normal-impact Gauntlet."""
import json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.pair_collision_impulse import derive_frictionless_pair_impulse
from src.sealed_evaluation import canonical
from src.simultaneous_frictionless_impact import derive_simultaneous_frictionless_impulses
from src.spatial_rigid_body_dynamics import initialize_spatial_rigid_body
from src.contracts import ContractValidationError

def reject(call):
 try:call();return False
 except(ContractValidationError,ValueError,TypeError,np.linalg.LinAlgError):return True
def rotation(rng):
 q,_=np.linalg.qr(rng.normal(size=(3,3)))
 if np.linalg.det(q)<0:q[:,0]*=-1
 return q
def population(rng,n):
 bodies=[];mass=[];inertia=[]
 for _ in range(n):bodies.append(initialize_spatial_rigid_body(rng.normal(size=3),rotation(rng),rng.normal(size=3),rng.normal(size=3)));mass.append(rng.uniform(.3,6));x=rng.normal(size=(3,3));inertia.append(x.T@x+.5*np.eye(3))
 return bodies,np.asarray(mass),np.asarray(inertia)
def contact(rng,n):
 a,b=rng.choice(n,2,replace=False);return{"body_a":int(a),"body_b":int(b),"point_world":rng.normal(size=3),"normal_b_to_a":rng.normal(size=3),"restitution":float(rng.uniform(0,1))}
def solve(b,m,i,c,**kw):return derive_simultaneous_frictionless_impulses(b,m,i,c,**kw)
def qp_oracle(a,d):
 x=np.zeros(len(d));step=1/np.linalg.eigvalsh(a).max()
 for _ in range(200000):
  new=np.maximum(0.,x-step*(a@x-d))
  if np.max(np.abs(new-x))<=1e-12:return new
  x=new
 return x
def main():
 rng=np.random.default_rng(26301);bodies,mass,inertia=population(rng,2);c=[contact(rng,2)];out=solve(bodies,mass,inertia,c);x=c[0];ref=derive_frictionless_pair_impulse(bodies[x["body_a"]],bodies[x["body_b"]],mass[x["body_a"]],mass[x["body_b"]],inertia[x["body_a"]],inertia[x["body_b"]],x["point_world"],x["normal_b_to_a"],x["restitution"]);single_error=abs(out["contact_impulses"][0]-ref["normal_impulse_magnitude"])
 bodies,mass,inertia=population(rng,4);contacts=[{"body_a":0,"body_b":1,"point_world":rng.normal(size=3),"normal_b_to_a":rng.normal(size=3),"restitution":.3},{"body_a":2,"body_b":3,"point_world":rng.normal(size=3),"normal_b_to_a":rng.normal(size=3),"restitution":.7}];ind=solve(bodies,mass,inertia,contacts);refs=[]
 for x in contacts:refs.append(derive_frictionless_pair_impulse(bodies[x["body_a"]],bodies[x["body_b"]],mass[x["body_a"]],mass[x["body_b"]],inertia[x["body_a"]],inertia[x["body_b"]],x["point_world"],x["normal_b_to_a"],x["restitution"])["normal_impulse_magnitude"])
 independent_error=np.max(np.abs(ind["contact_impulses"]-refs));rows=[];comp=[];post=[];rest=[];linear=[];torque=[];energy=[];oracle=[];active=[]
 for case in range(500):
  n=int(rng.integers(2,6));b,m,i=population(rng,n);count=int(rng.integers(1,min(8,6*(n-1))+1));c=[contact(rng,n)for _ in range(count)];o=solve(b,m,i,c);rows.append((o,b,m,i,c));comp.append(o["complementarity_residual"]);post.append(max(0.,-float(o["post_normal_velocity"].min())));mask=o["contact_impulses"]>1e-9;approach=o["pre_normal_velocity"]<0
  if np.any(mask&approach):ee=np.array([x["restitution"]for x in c]);rest.append(np.max(np.abs(o["post_normal_velocity"][mask&approach]+ee[mask&approach]*o["pre_normal_velocity"][mask&approach])))
  linear.append(np.max(np.abs(o["body_linear_impulses_world"].sum(axis=0))));net=np.zeros(3)
  for k,body in enumerate(b):net+=np.cross(body["pose"]["position"],o["body_linear_impulses_world"][k])+body["pose"]["rotation"]@o["body_angular_impulses_body"][k]
  torque.append(np.max(np.abs(net)));energy.append(max(0.,o["energy_change"]));active.append(o["active_contacts"])
  if case<100:
   q=qp_oracle(o["contact_mobility"],o["demand"]);f=lambda z:.5*z@o["contact_mobility"]@z-o["demand"]@z;oracle.append(float(f(o["contact_impulses"])-f(q)))
 o,b,m,i,c=rows[0];perm=np.arange(len(c))[::-1];po=solve(b,m,i,[c[k]for k in perm]);un=np.empty(len(c));un[perm]=po["contact_impulses"];contact_perm=np.max(np.abs(un-o["contact_impulses"]));bp=np.arange(len(b))[::-1];inv=np.empty(len(b),int);inv[bp]=np.arange(len(b));pc=[{"body_a":int(inv[x["body_a"]]),"body_b":int(inv[x["body_b"]]),"point_world":x["point_world"],"normal_b_to_a":x["normal_b_to_a"],"restitution":x["restitution"]}for x in c];bo=solve([b[k]for k in bp],m[bp],i[bp],pc);body_perm=np.max(np.abs(bo["contact_impulses"]-o["contact_impulses"]))
 qrot=rotation(rng);origin=rng.normal(size=3);wb=[initialize_spatial_rigid_body(qrot@x["pose"]["position"]+origin,qrot@x["pose"]["rotation"],qrot@x["linear_velocity_world"],x["angular_velocity_body"])for x in b];wc=[{"body_a":x["body_a"],"body_b":x["body_b"],"point_world":qrot@x["point_world"]+origin,"normal_b_to_a":qrot@x["normal_b_to_a"],"restitution":x["restitution"]}for x in c];wo=solve(wb,m,i,wc);world_error=np.max(np.abs(wo["contact_impulses"]-o["contact_impulses"]))
 bodies,mass,inertia=population(rng,2);x=contact(rng,2);duplicate=solve(bodies,mass,inertia,[x,dict(x)]);single=solve(bodies,mass,inertia,[x]);redundant_error=abs(duplicate["contact_impulses"].sum()-single["contact_impulses"][0]);replay=solve(b,m,i,c);budget=solve(b,m,i,c*2,mode_budget=1);bad=dict(c[0]);bad["body_b"]=bad["body_a"];invalid=reject(lambda:solve(b,m,i,[bad]));work=all(x[0]["modes_evaluated"]==1<<len(x[4])for x in rows)
 gates=[("single_and_block_independent_reduce_to_round258",single_error<=2e-10 and independent_error<=2e-10),("complementarity_restitution_and_post_nonpenetration",max(comp)<=2e-9 and max(post)<=2e-9 and max(rest,default=0.)<=2e-9),("internal_linear_and_angular_wrenches_cancel",max(linear)<=2e-12 and max(torque)<=2e-11),("total_kinetic_energy_is_passive",max(energy)<=2e-10),("independent_convex_qp_objectives_agree",max(oracle)<=2e-9),("contact_body_and_world_permutation_equivariance",contact_perm<=2e-9 and body_perm<=2e-9 and world_error<=2e-9),("redundant_contact_total_impulse_is_stable",redundant_error<=2e-9),("deterministic_replay_and_exact_mode_accounting",np.array_equal(replay["contact_impulses"],o["contact_impulses"])and work),("mode_budget_abstains_without_state_and_invalid_refuses",budget["status"]=="abstained_mode_budget"and budget["contact_impulses"]is None and budget["body_velocity_after"]is None and invalid),("all_simultaneous_outputs_are_nongranting",all(not x[0]["authority"]["execution_authorized"]and not x[0]["authority"]["hardware_approved"]for x in rows))]
 result="PASS"if all(v for _,v in gates)else"FAIL";evidence={"round":263,"title":"Simultaneous frictionless impact graph","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"random_graphs":len(rows),"maximum_contacts":8,"maximum_complementarity_residual":float(max(comp)),"maximum_post_penetration_velocity":float(max(post)),"maximum_restitution_residual":float(max(rest,default=0.)),"maximum_internal_linear_residual":float(max(linear)),"maximum_internal_torque_residual":float(max(torque)),"maximum_positive_energy_change":float(max(energy)),"maximum_qp_objective_gap":float(max(oracle)),"contact_permutation_error":float(contact_perm),"body_permutation_error":float(body_perm),"world_frame_error":float(world_error),"redundant_contact_error":float(redundant_error),"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"Exact active-set LCP derives simultaneous frictionless normal impulses over spatial body-contact graphs through eight contacts.","not_demonstrated":"Energetic consistency if its passivity gate fails, frictional simultaneous impact, collision event detection, hardware, or execution authority."}}
 (ROOT/"data"/"round-263-simultaneous-frictionless-impact.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
