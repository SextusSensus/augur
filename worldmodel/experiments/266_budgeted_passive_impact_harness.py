"""Round 266 budgeted passive-impact sealed Gauntlet."""
import json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.budgeted_passive_impact import derive_budgeted_passive_impulses
from src.contracts import ContractValidationError
from src.full_velocity_passive_impact import derive_full_velocity_passive_impulses
from src.pair_collision_impulse import derive_frictionless_pair_impulse
from src.sealed_evaluation import canonical
from src.spatial_rigid_body_dynamics import initialize_spatial_rigid_body

def rotation(rng):
 q,_=np.linalg.qr(rng.normal(size=(3,3)))
 if np.linalg.det(q)<0:q[:,0]*=-1
 return q
def population(rng,n):
 b=[];m=[];i=[]
 for _ in range(n):
  b.append(initialize_spatial_rigid_body(rng.normal(size=3),rotation(rng),rng.normal(size=3),rng.normal(size=3)))
  m.append(rng.uniform(.4,5));x=rng.normal(size=(3,3));i.append(x.T@x+.6*np.eye(3))
 return b,np.asarray(m),np.asarray(i)
def contact(rng,n):
 a,b=rng.choice(n,2,replace=False)
 return {"body_a":int(a),"body_b":int(b),"point_world":rng.normal(size=3),"normal_b_to_a":rng.normal(size=3)}
def solve(b,m,i,c,e=.6,**kw):return derive_budgeted_passive_impulses(b,m,i,c,e,**kw)
def reject(call):
 try:call();return False
 except (ContractValidationError,ValueError,TypeError,np.linalg.LinAlgError):return True
def chain(size):
 b=[]
 for k in range(size+1):
  velocity=np.array([float(k),0.,0.])
  b.append(initialize_spatial_rigid_body(np.array([float(k),0.,0.]),np.eye(3),velocity,np.zeros(3)))
 c=[{"body_a":k,"body_b":k+1,"point_world":np.array([k+.5,0.,0.]),"normal_b_to_a":np.array([1.,0.,0.])}for k in range(size)]
 return b,np.ones(size+1),np.repeat(np.eye(3)[None,:,:],size+1,axis=0),c
def main():
 rng=np.random.default_rng(26601);exact_errors=[];comp=[];post=[];energy=[];identity=[];terms=[];linear=[];torque=[];rows=[]
 for _ in range(300):
  n=int(rng.integers(2,6));b,m,i=population(rng,n);count=int(rng.integers(1,min(8,5*n)+1));c=[contact(rng,n)for _ in range(count)]
  out=solve(b,m,i,c);ref=derive_full_velocity_passive_impulses(b,m,i,c,.6,mode_budget=1<<count)
  if out["contact_impulses"] is None:raise RuntimeError("preregistered ordinary case abstained")
  exact_errors.append(np.max(np.abs(out["generalized_velocity_after"]-ref["generalized_velocity_after"])))
  comp.append(max(out["projected_residual"],out["primal_violation"],out["dual_violation"],out["complementarity_residual"]))
  post.append(max(0.,-float(out["post_normal_velocity"].min())));energy.append(max(0.,out["direct_energy_change"]));identity.append(out["energy_identity_residual"]);terms.append(out["terms_used"])
  linear.append(np.max(np.abs(out["body_linear_impulses_world"].sum(axis=0))));net=np.zeros(3)
  for k,body in enumerate(b):net+=np.cross(body["pose"]["position"],out["body_linear_impulses_world"][k])+body["pose"]["rotation"]@out["body_angular_impulses_body"][k]
  torque.append(np.max(np.abs(net)));rows.append((out,b,m,i,c))
 b,m,i=population(rng,2);c=[contact(rng,2)];one=solve(b,m,i,c);x=c[0];pair=derive_frictionless_pair_impulse(b[x["body_a"]],b[x["body_b"]],m[x["body_a"]],m[x["body_b"]],i[x["body_a"]],i[x["body_b"]],x["point_world"],x["normal_b_to_a"],.6);pair_error=abs(one["contact_impulses"][0]-pair["normal_impulse_magnitude"])
 out,b,m,i,c=rows[0];perm=np.arange(len(c))[::-1];po=solve(b,m,i,[c[k]for k in perm]);un=np.empty(len(c));un[perm]=po["contact_impulses"];contact_error=np.max(np.abs(un-out["contact_impulses"]));bp=np.arange(len(b))[::-1];inv=np.empty(len(b),int);inv[bp]=np.arange(len(b));pc=[{"body_a":int(inv[x["body_a"]]),"body_b":int(inv[x["body_b"]]),"point_world":x["point_world"],"normal_b_to_a":x["normal_b_to_a"]}for x in c];bo=solve([b[k]for k in bp],m[bp],i[bp],pc);body_error=np.max(np.abs(bo["contact_impulses"]-out["contact_impulses"]));q=rotation(rng);origin=rng.normal(size=3);wb=[initialize_spatial_rigid_body(q@x["pose"]["position"]+origin,q@x["pose"]["rotation"],q@x["linear_velocity_world"],x["angular_velocity_body"])for x in b];wc=[{"body_a":x["body_a"],"body_b":x["body_b"],"point_world":q@x["point_world"]+origin,"normal_b_to_a":q@x["normal_b_to_a"]}for x in c];wo=solve(wb,m,i,wc);world_error=np.max(np.abs(wo["contact_impulses"]-out["contact_impulses"]))
 chain_rows=[]
 for size in (16,32,64):
  cb,cm,ci,cc=chain(size);co=solve(cb,cm,ci,cc,e=.4,term_budget=30_000_000,tolerance=1e-13,certificate_tolerance=2e-8);chain_rows.append((size,co))
 chain_ok=all(x[1]["contact_impulses"] is not None and np.min(x[1]["contact_impulses"])>0 and x[1]["sweeps_used"]>1 and x[1]["matrix_nonzeros"]<=3*x[0]-2 and x[1]["terms_used"]<=30_000_000 and min(x[1]["post_normal_velocity"])>=-2e-8 and x[1]["direct_energy_change"]<=2e-8 for x in chain_rows)
 low=solve(b,m,i,c,term_budget=out["matrix_nonzeros"]);replay=solve(b,m,i,c);invalid=reject(lambda:solve(b,m,i,c,e=1.1));nongrant=all(not x[0]["authority"]["execution_authorized"] and not x[0]["authority"]["hardware_approved"] for x in rows)
 gates=[("iterative_backend_agrees_with_exact_accepted_transition",max(exact_errors)<=2e-8),("compression_is_numerically_certified",max(comp)<=1e-8),("final_graph_is_nonpenetrating",max(post)<=1e-8),("direct_energy_is_passive_and_matches_identity",max(energy)<=1e-8 and max(identity)<=1e-8),("single_contact_reduces_to_pair_law",pair_error<=2e-8),("internal_linear_and_angular_wrenches_cancel",max(linear)<=2e-12 and max(torque)<=2e-11),("contact_body_and_world_equivariance",contact_error<=2e-8 and body_error<=2e-8 and world_error<=2e-8),("sixteen_thirtytwo_and_sixtyfour_contact_chains_certify",chain_ok),("budget_abstention_replay_refusal_and_term_accounting",low["contact_impulses"] is None and low["body_velocity_after"] is None and np.array_equal(replay["contact_impulses"],out["contact_impulses"]) and invalid and all(x[0]["terms_used"]==x[0]["sweeps_used"]*x[0]["matrix_nonzeros"] for x in rows)),("all_outputs_are_nongranting",nongrant)]
 result="PASS"if all(v for _,v in gates)else"FAIL";evidence={"round":266,"title":"Budgeted polynomial-work passive impact","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"exact_comparison_graphs":len(rows),"maximum_exact_transition_error":float(max(exact_errors)),"maximum_compression_certificate_residual":float(max(comp)),"maximum_post_penetration":float(max(post)),"maximum_positive_energy_change":float(max(energy)),"maximum_energy_identity_residual":float(max(identity)),"maximum_terms_used_small_graph":int(max(terms)),"chain_contacts":[x[0]for x in chain_rows],"chain_terms_used":[int(x[1].get("terms_used",0))for x in chain_rows],"low_budget_status":low["status"],"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"Certified budgeted iterative passive normal impact agrees with the exact law and reaches sparse 64-contact chains.","not_demonstrated":"Dense large graphs, simultaneous friction, contact discovery, hardware, or execution authority."}}
 (ROOT/"data"/"round-266-budgeted-passive-impact.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
