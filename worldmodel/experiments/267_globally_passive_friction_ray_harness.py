"""Round 267 globally passive simultaneous-friction-ray Gauntlet."""
import json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.full_velocity_passive_impact import derive_full_velocity_passive_impulses
from src.globally_passive_friction_ray import derive_globally_passive_friction_ray
from src.sealed_evaluation import canonical
from src.spatial_rigid_body_dynamics import initialize_spatial_rigid_body

def rotation(rng):
 q,_=np.linalg.qr(rng.normal(size=(3,3)))
 if np.linalg.det(q)<0:q[:,0]*=-1
 return q
def population(rng,n):
 b=[];m=[];i=[]
 for _ in range(n):
  b.append(initialize_spatial_rigid_body(rng.normal(size=3),rotation(rng),rng.normal(size=3),rng.normal(size=3)));m.append(rng.uniform(.4,5));x=rng.normal(size=(3,3));i.append(x.T@x+.7*np.eye(3))
 return b,np.asarray(m),np.asarray(i)
def contact(rng,n,mu=None):
 a,b=rng.choice(n,2,replace=False);return {"body_a":int(a),"body_b":int(b),"point_world":rng.normal(size=3),"normal_b_to_a":rng.normal(size=3),"friction_coefficient":float(rng.uniform(0,1.2)if mu is None else mu)}
def solve(b,m,i,c,e=.5,**kw):return derive_globally_passive_friction_ray(b,m,i,c,e,**kw)
def reject(call):
 try:call();return False
 except (ContractValidationError,ValueError,TypeError,np.linalg.LinAlgError):return True
def main():
 rng=np.random.default_rng(26701);cone=[];tangent=[];post=[];energy=[];identity=[];descent=[];linear=[];torque=[];rows=[];limits={"free_ray_minimum":0,"coulomb_cone":0,"normal_feasibility":0}
 for _ in range(500):
  n=int(rng.integers(2,6));b,m,i=population(rng,n);count=int(rng.integers(1,min(8,5*n)+1));c=[contact(rng,n)for _ in range(count)];o=solve(b,m,i,c);rows.append((o,b,m,i,c));cone.append(o["maximum_cone_violation"]);tangent.append(o["maximum_tangency_residual"]);post.append(o["maximum_normal_penetration"]);energy.append(max(0.,o["direct_energy_change"]));identity.append(o["energy_identity_residual"]);descent.append(max(0.,o["tangential_energy_change"]));linear.append(np.max(np.abs(o["body_linear_impulses_world"].sum(axis=0))));net=np.zeros(3)
  for k,body in enumerate(b):net+=np.cross(body["pose"]["position"],o["body_linear_impulses_world"][k])+body["pose"]["rotation"]@o["body_angular_impulses_body"][k]
  torque.append(np.max(np.abs(net)))
  for x in o["limiting_constraints"]:limits[x]+=1
 b,m,i=population(rng,3);c=[contact(rng,3,0.)for _ in range(3)];zero=solve(b,m,i,c);normal=derive_full_velocity_passive_impulses(b,m,i,[{k:v for k,v in x.items()if k!="friction_coefficient"}for x in c],.5);zero_mu=np.max(np.abs(zero["generalized_velocity_after"]-normal["generalized_velocity_after"]));zb=[initialize_spatial_rigid_body(np.zeros(3),np.eye(3),np.zeros(3),np.zeros(3))for _ in range(2)];zc=[{"body_a":0,"body_b":1,"point_world":np.zeros(3),"normal_b_to_a":np.array([1.,0.,0.]),"friction_coefficient":.8}];zs=solve(zb,np.ones(2),np.repeat(np.eye(3)[None],2,axis=0),zc);zero_slip=np.max(np.abs(zs["contact_impulses_tangent_world"]))
 cb=[initialize_spatial_rigid_body(np.array([-.5,0.,0.]),np.eye(3),np.array([1.,1.,0.]),np.zeros(3)),initialize_spatial_rigid_body(np.array([.5,0.,0.]),np.eye(3),np.array([-1.,0.,0.]),np.zeros(3))];cm=np.array([2.,3.]);ci=np.repeat(np.eye(3)[None],2,axis=0);cc=[{"body_a":0,"body_b":1,"point_world":np.zeros(3),"normal_b_to_a":np.array([-1.,0.,0.]),"friction_coefficient":.4}];co=solve(cb,cm,ci,cc);g=co["slip_velocity_after_normal_world"][0];d=g/np.linalg.norm(g);block=np.zeros((3,12));block[:,:3]=np.eye(3);block[:,3:6]=-np.array([[0.,0.,0.],[0.,0.,.5],[0.,-.5,0.]])@np.eye(3);block[:,6:9]=-np.eye(3);block[:,9:12]=np.array([[0.,0.,0.],[0.,0.,-.5],[0.,.5,0.]])@np.eye(3);mi=np.zeros((12,12));mi[:3,:3]=np.eye(3)/2;mi[3:6,3:6]=np.eye(3);mi[6:9,6:9]=np.eye(3)/3;mi[9:12,9:12]=np.eye(3);kt=float(d@block@mi@block.T@d);expected=min(np.linalg.norm(g)/kt,.4*co["contact_impulses_normal"][0]);classical=abs(np.linalg.norm(co["contact_impulses_tangent_world"][0])-expected)
 o,b,m,i,c=rows[0];perm=np.arange(len(c))[::-1];po=solve(b,m,i,[c[k]for k in perm]);ut=np.empty_like(po["contact_impulses_tangent_world"]);ut[perm]=po["contact_impulses_tangent_world"];contact_error=np.max(np.abs(ut-o["contact_impulses_tangent_world"]));bp=np.arange(len(b))[::-1];inv=np.empty(len(b),int);inv[bp]=np.arange(len(b));pc=[{**x,"body_a":int(inv[x["body_a"]]),"body_b":int(inv[x["body_b"]])}for x in c];bo=solve([b[k]for k in bp],m[bp],i[bp],pc);body_error=np.max(np.abs(bo["contact_impulses_tangent_world"]-o["contact_impulses_tangent_world"]));q=rotation(rng);origin=rng.normal(size=3);wb=[initialize_spatial_rigid_body(q@x["pose"]["position"]+origin,q@x["pose"]["rotation"],q@x["linear_velocity_world"],x["angular_velocity_body"])for x in b];wc=[{**x,"point_world":q@x["point_world"]+origin,"normal_b_to_a":q@x["normal_b_to_a"]}for x in c];wo=solve(wb,m,i,wc);world_error=np.max(np.abs(wo["contact_impulses_tangent_world"]-o["contact_impulses_tangent_world"]@q.T))
 replay=solve(b,m,i,c);budget=solve(b,m,i,c,mode_budget=1);invalid=reject(lambda:solve(b,m,i,[{**c[0],"friction_coefficient":-1}]));work=all(x[0]["modes_evaluated"]==1<<len(x[4])for x in rows);nongrant=all(not x[0]["authority"]["execution_authorized"]and not x[0]["authority"]["hardware_approved"]for x in rows)
 gates=[("zero_friction_and_zero_slip_reduce_exactly",zero_mu<=2e-10 and zero_slip==0.),("decoupled_single_contact_reduces_to_classical_coulomb",classical<=2e-10),("all_tangent_impulses_are_tangent_and_inside_coulomb_cones",max(cone)<=2e-10 and max(tangent)<=2e-10),("normal_nonpenetration_survives_tangential_coupling",max(post)<=2e-9),("direct_and_analytic_total_energy_are_passive",max(energy)==0. and max(identity)<=2e-9),("friction_ray_is_always_dissipative",max(descent)==0.),("free_cone_and_normal_limited_regimes_are_observed",all(limits[x]>=5 for x in limits)),("contact_body_world_equivariance_and_internal_wrenches",contact_error<=2e-9 and body_error<=2e-9 and world_error<=2e-9 and max(linear)<=2e-12 and max(torque)<=2e-11),("replay_budget_refusal_validation_and_mode_accounting",np.array_equal(replay["contact_impulses_tangent_world"],o["contact_impulses_tangent_world"])and budget["contact_impulses_normal"]is None and budget["body_velocity_after"]is None and invalid and work),("all_outputs_are_nongranting",nongrant)]
 result="PASS"if all(v for _,v in gates)else"FAIL";evidence={"round":267,"title":"Globally passive simultaneous friction ray","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"random_graphs":len(rows),"maximum_contacts":8,"limiting_regime_counts":limits,"maximum_cone_violation":float(max(cone)),"maximum_tangency_residual":float(max(tangent)),"maximum_normal_penetration":float(max(post)),"maximum_positive_energy_change":float(max(energy)),"maximum_energy_identity_residual":float(max(identity)),"maximum_positive_tangential_energy":float(max(descent)),"classical_reduction_error":float(classical),"contact_permutation_error":float(contact_error),"body_permutation_error":float(body_error),"world_frame_error":float(world_error),"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"A graph-wide world-coordinate friction ray preserves Coulomb bounds, normal feasibility, and global passivity through eight contacts.","not_demonstrated":"Full cone-constrained maximum dissipation, persistent friction, scalable large friction graphs, hardware, or authority."}}
 (ROOT/"data"/"round-267-globally-passive-friction-ray.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
