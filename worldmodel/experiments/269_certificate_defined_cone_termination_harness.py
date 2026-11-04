"""Round 269 certificate-defined convex termination sealed Gauntlet."""
import json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.certificate_defined_cone_termination import derive_certificate_defined_cone_friction
from src.globally_passive_friction_ray import derive_globally_passive_friction_ray
from src.product_cone_maximum_dissipation import derive_product_cone_maximum_dissipation
from src.sealed_evaluation import canonical
from src.spatial_rigid_body_dynamics import initialize_spatial_rigid_body

def rotation(rng):
 q,_=np.linalg.qr(rng.normal(size=(3,3)))
 if np.linalg.det(q)<0:q[:,0]*=-1
 return q
def population(rng,n):
 b=[];m=[];i=[]
 for _ in range(n):b.append(initialize_spatial_rigid_body(rng.normal(size=3),rotation(rng),rng.normal(size=3),rng.normal(size=3)));m.append(rng.uniform(.4,5));x=rng.normal(size=(3,3));i.append(x.T@x+.7*np.eye(3))
 return b,np.asarray(m),np.asarray(i)
def contact(rng,n):
 a,b=rng.choice(n,2,replace=False);return{"body_a":int(a),"body_b":int(b),"point_world":rng.normal(size=3),"normal_b_to_a":rng.normal(size=3),"friction_coefficient":float(rng.uniform(0,1.2))}
def solve(b,m,i,c,e=.5,**kw):return derive_certificate_defined_cone_friction(b,m,i,c,e,**kw)
def objective(o,x):return float(o["tangent_slip_after_normal"]@x+.5*x@o["tangent_mobility"]@x)
def random_feasible(rng,o):
 x=np.zeros(len(o["tangent_coordinates"]))
 for k,r in enumerate(o["coulomb_radii"]):
  a=rng.uniform(0,2*np.pi);x[2*k:2*k+2]=r*np.sqrt(rng.uniform())*np.array([np.cos(a),np.sin(a)])
 response=o["normal_tangent_response"]@x;p=o["normal_margin_before_friction"];caps=[-p[k]/response[k]for k in range(len(p))if response[k]<-1e-15];return max(0.,min(1.,min(caps,default=1.)))*x
def main():
 rng=np.random.default_rng(26801);rows=[];preserved=[];recovered=[];oracle=[];ray_gap=[];energy=[];identity=[];station=[];kcomp=[];cone=[];post=[];linear=[];torque=[];strict=0;recovered_fixture=None
 for case in range(500):
  n=int(rng.integers(2,6));b,m,i=population(rng,n);count=int(rng.integers(1,min(8,5*n)+1));c=[contact(rng,n)for _ in range(count)];old=derive_product_cone_maximum_dissipation(b,m,i,c,.5);o=solve(b,m,i,c);ray=derive_globally_passive_friction_ray(b,m,i,c,.5);rows.append((o,b,m,i,c));energy.append(max(0.,o["direct_energy_change"]));identity.append(o["energy_identity_residual"]);station.append(o["kkt_stationarity_residual"]);kcomp.append(o["kkt_complementarity_residual"]);cone.append(o["maximum_cone_violation"]);post.append(o["maximum_normal_penetration"]);gap=ray["tangential_energy_change"]-o["tangential_energy_change"];ray_gap.append(gap);strict+=int(gap>1e-7);linear.append(np.max(np.abs(o["body_linear_impulses_world"].sum(axis=0))));net=np.zeros(3)
  for k,body in enumerate(b):net+=np.cross(body["pose"]["position"],o["body_linear_impulses_world"][k])+body["pose"]["rotation"]@o["body_angular_impulses_body"][k]
  torque.append(np.max(np.abs(net)))
  if old["contact_impulses_normal"]is None:
   recovered.append((case,o));recovered_fixture=(b,m,i,c)if recovered_fixture is None else recovered_fixture
  else:preserved.append(np.max(np.abs(old["contact_impulses_tangent_world"]-o["contact_impulses_tangent_world"])))
  if case<100:
   for _ in range(50):oracle.append(o["tangential_energy_change"]-objective(o,random_feasible(rng,o)))
 b,m,i,c=recovered_fixture;impossible=solve(b,m,i,c,certificate_tolerance=1e-12);o,b,m,i,c=rows[0];perm=np.arange(len(c))[::-1];po=solve(b,m,i,[c[k]for k in perm]);ut=np.empty_like(po["contact_impulses_tangent_world"]);ut[perm]=po["contact_impulses_tangent_world"];contact_error=np.max(np.abs(ut-o["contact_impulses_tangent_world"]));bp=np.arange(len(b))[::-1];inv=np.empty(len(b),int);inv[bp]=np.arange(len(b));pc=[{**x,"body_a":int(inv[x["body_a"]]),"body_b":int(inv[x["body_b"]])}for x in c];bo=solve([b[k]for k in bp],m[bp],i[bp],pc);body_error=np.max(np.abs(bo["contact_impulses_tangent_world"]-o["contact_impulses_tangent_world"]));q=rotation(rng);origin=rng.normal(size=3);wb=[initialize_spatial_rigid_body(q@x["pose"]["position"]+origin,q@x["pose"]["rotation"],q@x["linear_velocity_world"],x["angular_velocity_body"])for x in b];wc=[{**x,"point_world":q@x["point_world"]+origin,"normal_b_to_a":q@x["normal_b_to_a"]}for x in c];wo=solve(wb,m,i,wc);world_error=np.max(np.abs(wo["contact_impulses_tangent_world"]-o["contact_impulses_tangent_world"]@q.T));replay=solve(b,m,i,c);budget=solve(b,m,i,c,mode_budget=1);work=all(x[0]["modes_evaluated"]==1<<len(x[4])for x in rows);nongrant=all(not x[0]["authority"]["execution_authorized"]and not x[0]["authority"]["hardware_approved"]for x in rows)
 recovered_ids=[x[0]for x in recovered];recovered_flags=[x[1]["optimizer_success"]for x in recovered];gates=[("all_identical_500_graphs_are_certificate_accepted",len(rows)==500 and all(x[0]["contact_impulses_normal"]is not None for x in rows)),("exactly_three_historical_abstentions_are_recovered",recovered_ids==[212,438,463]and not any(recovered_flags)),("all_497_historical_successes_are_preserved_exactly",len(preserved)==497 and max(preserved)==0.),("recovered_candidates_pass_the_same_convex_kkt_certificate",max(station)<=2e-6 and max(kcomp)<=2e-6),("product_cone_normal_and_energy_physics_remain_certified",max(cone)<=2e-8 and max(post)<=2e-8 and max(energy)==0. and max(identity)<=2e-8),("ray_dominance_and_random_feasible_oracles_remain",min(ray_gap)>=-2e-8 and strict>=100 and max(oracle)<=2e-6),("failed_complete_certificate_still_returns_no_state",impossible["contact_impulses_normal"]is None and impossible["body_velocity_after"]is None and not impossible["accepted_by_complete_certificate"]),("contact_body_world_equivariance_and_internal_wrenches",contact_error<=2e-6 and body_error<=2e-6 and world_error<=2e-6 and max(linear)<=2e-12 and max(torque)<=2e-11),("replay_budget_refusal_and_mode_accounting",np.array_equal(replay["contact_impulses_tangent_world"],o["contact_impulses_tangent_world"])and budget["contact_impulses_normal"]is None and budget["body_velocity_after"]is None and work),("all_outputs_are_nongranting",nongrant)]
 result="PASS"if all(v for _,v in gates)else"FAIL";evidence={"round":269,"title":"Certificate-defined cone termination","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"identical_graphs":len(rows),"historical_successes_preserved":len(preserved),"recovered_case_ids":recovered_ids,"recovered_optimizer_success_flags":recovered_flags,"maximum_preservation_error":float(max(preserved)),"strict_ray_improvements":strict,"random_feasible_oracles":len(oracle),"maximum_random_oracle_advantage":float(max(oracle)),"maximum_kkt_stationarity":float(max(station)),"maximum_kkt_complementarity":float(max(kcomp)),"maximum_cone_violation":float(max(cone)),"maximum_normal_penetration":float(max(post)),"maximum_positive_energy_change":float(max(energy)),"maximum_energy_identity_residual":float(max(identity)),"impossible_tolerance_status":impossible["status"],"contact_permutation_error":float(contact_error),"body_permutation_error":float(body_error),"world_frame_error":float(world_error),"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"Complete convex certificates, rather than optimizer metadata alone, recover all 500 product-cone solutions without weakening physical or KKT gates.","not_demonstrated":"Joint normal-tangent optimization, persistence, large friction graphs, hardware, or authority."}}
 (ROOT/"data"/"round-269-certificate-defined-cone-termination.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
