"""Round 268 full product-cone maximum-dissipation sealed Gauntlet."""
import json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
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
def contact(rng,n,mu=None):
 a,b=rng.choice(n,2,replace=False);return{"body_a":int(a),"body_b":int(b),"point_world":rng.normal(size=3),"normal_b_to_a":rng.normal(size=3),"friction_coefficient":float(rng.uniform(0,1.2)if mu is None else mu)}
def solve(b,m,i,c,e=.5,**kw):return derive_product_cone_maximum_dissipation(b,m,i,c,e,**kw)
def reject(call):
 try:call();return False
 except(ContractValidationError,ValueError,TypeError,np.linalg.LinAlgError):return True
def objective(o,x):return float(o["tangent_slip_after_normal"]@x+.5*x@o["tangent_mobility"]@x)
def random_feasible(rng,o):
 x=np.zeros(len(o["tangent_coordinates"]))
 for k,r in enumerate(o["coulomb_radii"]):
  angle=rng.uniform(0,2*np.pi);radius=r*np.sqrt(rng.uniform());x[2*k:2*k+2]=radius*np.array([np.cos(angle),np.sin(angle)])
 response=o["normal_tangent_response"]@x;p=o["normal_margin_before_friction"];caps=[-p[k]/response[k]for k in range(len(p))if response[k]<-1e-15];scale=max(0.,min(1.,min(caps,default=1.)));return scale*x
def main():
 rng=np.random.default_rng(26801);rows=[];abstained=[];cone=[];tangent=[];post=[];energy=[];identity=[];station=[];kcomp=[];oracle=[];ray_gap=[];linear=[];torque=[];strict=0;regimes={"cone":0,"normal":0,"free":0}
 for case in range(500):
  n=int(rng.integers(2,6));b,m,i=population(rng,n);count=int(rng.integers(1,min(8,5*n)+1));c=[contact(rng,n)for _ in range(count)];o=solve(b,m,i,c);ray=derive_globally_passive_friction_ray(b,m,i,c,.5)
  if o["contact_impulses_normal"]is None:abstained.append(o);continue
  rows.append((o,b,m,i,c));cone.append(o["maximum_cone_violation"]);tangent.append(o["maximum_tangency_residual"]);post.append(o["maximum_normal_penetration"]);energy.append(max(0.,o["direct_energy_change"]));identity.append(o["energy_identity_residual"]);station.append(o["kkt_stationarity_residual"]);kcomp.append(o["kkt_complementarity_residual"]);gap=ray["tangential_energy_change"]-o["tangential_energy_change"];ray_gap.append(gap);strict+=int(gap>1e-7);regimes["cone"]+=int(o["active_cone_constraints"]>0);regimes["normal"]+=int(o["active_normal_constraints"]>0);regimes["free"]+=int(o["free_contacts"]>0);linear.append(np.max(np.abs(o["body_linear_impulses_world"].sum(axis=0))));net=np.zeros(3)
  for k,body in enumerate(b):net+=np.cross(body["pose"]["position"],o["body_linear_impulses_world"][k])+body["pose"]["rotation"]@o["body_angular_impulses_body"][k]
  torque.append(np.max(np.abs(net)))
  if case<100:
   for _ in range(50):oracle.append(o["tangential_energy_change"]-objective(o,random_feasible(rng,o)))
 b,m,i=population(rng,3);c=[contact(rng,3,0.)for _ in range(3)];zero=solve(b,m,i,c);zero_error=np.max(np.abs(zero["generalized_velocity_after"]-zero["generalized_velocity_after_normal"]));zb=[initialize_spatial_rigid_body(np.zeros(3),np.eye(3),np.zeros(3),np.zeros(3))for _ in range(2)];zc=[{"body_a":0,"body_b":1,"point_world":np.zeros(3),"normal_b_to_a":np.array([1.,0.,0.]),"friction_coefficient":.8}];zs=solve(zb,np.ones(2),np.repeat(np.eye(3)[None],2,axis=0),zc);zero_slip=np.max(np.abs(zs["contact_impulses_tangent_world"]))
 cb=[initialize_spatial_rigid_body(np.array([-.5,0.,0.]),np.eye(3),np.array([1.,1.,0.]),np.zeros(3)),initialize_spatial_rigid_body(np.array([.5,0.,0.]),np.eye(3),np.array([-1.,0.,0.]),np.zeros(3))];cm=np.array([2.,3.]);ci=np.repeat(np.eye(3)[None],2,axis=0);cc=[{"body_a":0,"body_b":1,"point_world":np.zeros(3),"normal_b_to_a":np.array([-1.,0.,0.]),"friction_coefficient":.4}];co=solve(cb,cm,ci,cc);un=-np.linalg.solve(co["tangent_mobility"],co["tangent_slip_after_normal"]);expected=un if np.linalg.norm(un)<=co["coulomb_radii"][0]else co["coulomb_radii"][0]*un/np.linalg.norm(un);classical=np.max(np.abs(co["tangent_coordinates"]-expected))
 o,b,m,i,c=rows[0];perm=np.arange(len(c))[::-1];po=solve(b,m,i,[c[k]for k in perm]);ut=np.empty_like(po["contact_impulses_tangent_world"]);ut[perm]=po["contact_impulses_tangent_world"];contact_error=np.max(np.abs(ut-o["contact_impulses_tangent_world"]));bp=np.arange(len(b))[::-1];inv=np.empty(len(b),int);inv[bp]=np.arange(len(b));pc=[{**x,"body_a":int(inv[x["body_a"]]),"body_b":int(inv[x["body_b"]])}for x in c];bo=solve([b[k]for k in bp],m[bp],i[bp],pc);body_error=np.max(np.abs(bo["contact_impulses_tangent_world"]-o["contact_impulses_tangent_world"]));q=rotation(rng);origin=rng.normal(size=3);wb=[initialize_spatial_rigid_body(q@x["pose"]["position"]+origin,q@x["pose"]["rotation"],q@x["linear_velocity_world"],x["angular_velocity_body"])for x in b];wc=[{**x,"point_world":q@x["point_world"]+origin,"normal_b_to_a":q@x["normal_b_to_a"]}for x in c];wo=solve(wb,m,i,wc);world_error=np.max(np.abs(wo["contact_impulses_tangent_world"]-o["contact_impulses_tangent_world"]@q.T))
 replay=solve(b,m,i,c);budget=solve(b,m,i,c,mode_budget=1);invalid=reject(lambda:solve(b,m,i,[{**c[0],"friction_coefficient":-1}]));work=all(x[0]["modes_evaluated"]==1<<len(x[4])for x in rows);nongrant=all(not x[0]["authority"]["execution_authorized"]and not x[0]["authority"]["hardware_approved"]for x in rows)
 gates=[("all_500_graphs_receive_certified_solutions",len(rows)==500 and not abstained),("zero_friction_zero_slip_and_classical_reductions",zero_error<=2e-10 and zero_slip==0. and classical<=2e-8),("product_cones_tangency_and_normal_feasibility_hold",max(cone)<=2e-8 and max(tangent)<=2e-8 and max(post)<=2e-8),("direct_and_analytic_energy_are_globally_passive",max(energy)==0. and max(identity)<=2e-8),("convex_kkt_certificate_holds",max(station)<=2e-6 and max(kcomp)<=2e-6),("full_cone_objective_dominates_ray_with_strict_improvements",min(ray_gap)>=-2e-8 and strict>=100),("independent_random_feasible_points_do_not_improve_optimum",max(oracle)<=2e-6),("cone_normal_and_free_regimes_and_equivariance",all(regimes[x]>=5 for x in regimes)and contact_error<=2e-6 and body_error<=2e-6 and world_error<=2e-6 and max(linear)<=2e-12 and max(torque)<=2e-11),("replay_budget_refusal_validation_and_mode_accounting",np.array_equal(replay["contact_impulses_tangent_world"],o["contact_impulses_tangent_world"])and budget["contact_impulses_normal"]is None and budget["body_velocity_after"]is None and invalid and work),("all_outputs_are_nongranting",nongrant)]
 result="PASS"if all(v for _,v in gates)else"FAIL";evidence={"round":268,"title":"Product-cone maximum dissipation","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"random_graphs":500,"certified_graphs":len(rows),"strict_ray_improvements":strict,"regime_graph_counts":regimes,"random_feasible_oracles":len(oracle),"maximum_random_oracle_advantage":float(max(oracle)),"minimum_improvement_over_ray":float(min(ray_gap)),"maximum_improvement_over_ray":float(max(ray_gap)),"maximum_kkt_stationarity":float(max(station)),"maximum_kkt_complementarity":float(max(kcomp)),"maximum_cone_violation":float(max(cone)),"maximum_normal_penetration":float(max(post)),"maximum_positive_energy_change":float(max(energy)),"maximum_energy_identity_residual":float(max(identity)),"contact_permutation_error":float(contact_error),"body_permutation_error":float(body_error),"world_frame_error":float(world_error),"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"Certified convex maximum dissipation over independent Coulomb disks with coupled normal feasibility through eight contacts.","not_demonstrated":"Joint normal-tangent reoptimization, persistence, large friction graphs, hardware, or authority."}}
 (ROOT/"data"/"round-268-product-cone-maximum-dissipation.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
