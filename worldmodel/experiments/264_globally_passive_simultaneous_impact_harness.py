"""Round 264 globally passive simultaneous-impact Gauntlet."""
import json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.globally_passive_simultaneous_impact import derive_globally_passive_simultaneous_impulses
from src.pair_collision_impulse import derive_frictionless_pair_impulse
from src.sealed_evaluation import canonical
from src.simultaneous_frictionless_impact import derive_simultaneous_frictionless_impulses
from src.spatial_rigid_body_dynamics import initialize_spatial_rigid_body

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
def solve(b,m,i,c,e=.6,**kw):return derive_globally_passive_simultaneous_impulses(b,m,i,c,e,**kw)
def qp(a,d):
 x=np.zeros(len(d));step=1/np.linalg.eigvalsh(a).max()
 for _ in range(200000):
  y=np.maximum(0.,x-step*(a@x-d))
  if np.max(np.abs(y-x))<=1e-12:return y
  x=y
 return x
def main():
 rng=np.random.default_rng(26301);b,m,i=population(rng,2);c=[contact(rng,2)];single=solve(b,m,i,c);x=c[0];ref=derive_frictionless_pair_impulse(b[x["body_a"]],b[x["body_b"]],m[x["body_a"]],m[x["body_b"]],i[x["body_a"]],i[x["body_b"]],x["point_world"],x["normal_b_to_a"],.6);single_error=abs(single["contact_impulses"][0]-ref["normal_impulse_magnitude"])
 b,m,i=population(rng,4);c=[{"body_a":0,"body_b":1,"point_world":rng.normal(size=3),"normal_b_to_a":rng.normal(size=3),"restitution":.2},{"body_a":2,"body_b":3,"point_world":rng.normal(size=3),"normal_b_to_a":rng.normal(size=3),"restitution":.8}];ind=solve(b,m,i,c);refs=[]
 for x in c:refs.append(derive_frictionless_pair_impulse(b[x["body_a"]],b[x["body_b"]],m[x["body_a"]],m[x["body_b"]],i[x["body_a"]],i[x["body_b"]],x["point_world"],x["normal_b_to_a"],.6)["normal_impulse_magnitude"])
 independent=np.max(np.abs(ind["contact_impulses"]-refs));rows=[];comp=[];post=[];rest=[];energy=[];identity=[];linear=[];torque=[];oracle=[];legacy_energy=[];capped=0;uncapped=0
 for case in range(500):
  n=int(rng.integers(2,6));b,m,i=population(rng,n);count=int(rng.integers(1,min(8,6*(n-1))+1));c=[contact(rng,n)for _ in range(count)];o=solve(b,m,i,c);legacy=derive_simultaneous_frictionless_impulses(b,m,i,c);rows.append((o,b,m,i,c));comp.append(o["compression_complementarity_residual"]);post.append(max(0.,-float(o["post_normal_velocity"].min())));mask=o["compression_impulses"]>1e-9;approach=o["pre_normal_velocity"]<0
  if np.any(mask&approach):rest.append(np.max(np.abs(o["post_normal_velocity"][mask&approach]+o["achieved_restitution"]*o["pre_normal_velocity"][mask&approach])))
  energy.append(max(0.,o["energy_change"]));identity.append(o["energy_identity_residual"]);legacy_energy.append(max(0.,legacy["energy_change"]));capped+=int(o["expansion_capped"]);uncapped+=int(not o["expansion_capped"]);linear.append(np.max(np.abs(o["body_linear_impulses_world"].sum(axis=0))));net=np.zeros(3)
  for k,body in enumerate(b):net+=np.cross(body["pose"]["position"],o["body_linear_impulses_world"][k])+body["pose"]["rotation"]@o["body_angular_impulses_body"][k]
  torque.append(np.max(np.abs(net)))
  if case<100:
   co=o["compression"];qv=qp(co["contact_mobility"],co["demand"]);f=lambda z:.5*z@co["contact_mobility"]@z-co["demand"]@z;oracle.append(float(f(co["contact_impulses"])-f(qv)))
 o,b,m,i,c=rows[0];perm=np.arange(len(c))[::-1];po=solve(b,m,i,[c[k]for k in perm]);un=np.empty(len(c));un[perm]=po["contact_impulses"];contact_perm=np.max(np.abs(un-o["contact_impulses"]));bp=np.arange(len(b))[::-1];inv=np.empty(len(b),int);inv[bp]=np.arange(len(b));pc=[{"body_a":int(inv[x["body_a"]]),"body_b":int(inv[x["body_b"]]),"point_world":x["point_world"],"normal_b_to_a":x["normal_b_to_a"],"restitution":x["restitution"]}for x in c];bo=solve([b[k]for k in bp],m[bp],i[bp],pc);body_perm=np.max(np.abs(bo["contact_impulses"]-o["contact_impulses"]));qrot=rotation(rng);origin=rng.normal(size=3);wb=[initialize_spatial_rigid_body(qrot@x["pose"]["position"]+origin,qrot@x["pose"]["rotation"],qrot@x["linear_velocity_world"],x["angular_velocity_body"])for x in b];wc=[{"body_a":x["body_a"],"body_b":x["body_b"],"point_world":qrot@x["point_world"]+origin,"normal_b_to_a":qrot@x["normal_b_to_a"],"restitution":x["restitution"]}for x in c];wo=solve(wb,m,i,wc);world=np.max(np.abs(wo["contact_impulses"]-o["contact_impulses"]))
 b2,m2,i2=population(rng,2);x=contact(rng,2);dup=solve(b2,m2,i2,[x,dict(x)]);one=solve(b2,m2,i2,[x]);redundant=abs(dup["contact_impulses"].sum()-one["contact_impulses"][0]);replay=solve(b,m,i,c);budget=solve(b,m,i,c*2,mode_budget=1);invalid=reject(lambda:solve(b,m,i,c,e=1.1));work=all(x[0]["modes_evaluated"]==1<<len(x[4])for x in rows)
 gates=[("single_and_block_independent_reduce_to_pair_law",single_error<=2e-9 and independent<=2e-9),("compression_complementarity_and_final_nonpenetration",max(comp)<=2e-9 and max(post)<=2e-9),("achieved_global_restitution_holds_on_compression_active_contacts",max(rest,default=0.)<=2e-9),("analytic_energy_identity_and_global_passivity",max(identity)<=2e-9 and max(energy)==0.),("capped_and_uncapped_expansions_are_observed",capped>=10 and uncapped>=10),("round263_energy_injection_is_removed",max(legacy_energy)>1. and max(energy)==0.),("independent_compression_qp_and_internal_wrenches",max(oracle)<=2e-9 and max(linear)<=2e-12 and max(torque)<=2e-11),("contact_body_world_and_redundant_equivariance",contact_perm<=2e-9 and body_perm<=2e-9 and world<=2e-9 and redundant<=2e-9),("replay_budget_refusal_and_mode_accounting",np.array_equal(replay["contact_impulses"],o["contact_impulses"])and budget["contact_impulses"]is None and invalid and work),("all_passive_outputs_are_nongranting",all(not x[0]["authority"]["execution_authorized"]and not x[0]["authority"]["hardware_approved"]for x in rows))]
 result="PASS"if all(v for _,v in gates)else"FAIL";evidence={"round":264,"title":"Globally passive simultaneous impact","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"random_graphs":len(rows),"maximum_contacts":8,"capped_expansions":capped,"uncapped_expansions":uncapped,"maximum_compression_complementarity":float(max(comp)),"maximum_post_penetration":float(max(post)),"maximum_achieved_restitution_residual":float(max(rest,default=0.)),"maximum_energy_identity_residual":float(max(identity)),"maximum_positive_energy_change":float(max(energy)),"round263_seeded_maximum_positive_energy":float(max(legacy_energy)),"maximum_qp_gap":float(max(oracle)),"contact_permutation_error":float(contact_perm),"body_permutation_error":float(body_perm),"world_frame_error":float(world),"redundant_contact_error":float(redundant),"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"Capped global compression/expansion removes simultaneous Newton energy injection while preserving nonpenetration and compression complementarity through eight contacts.","not_demonstrated":"Independent per-contact restitution targets, simultaneous friction, collision event detection, hardware, or execution authority."}}
 (ROOT/"data"/"round-264-globally-passive-simultaneous-impact.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
