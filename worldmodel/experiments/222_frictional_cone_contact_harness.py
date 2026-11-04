"""Round 222 frictional cone contact Gauntlet."""
import json,sys
from pathlib import Path
import numpy as np
from scipy.optimize import minimize
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.frictional_cone_contact import project_coulomb_wedge,project_product_cones,solve_frictional_cones
from src.sparse_graph_contact_solver import dense_to_csr,solve_csr_lcp
from src.sealed_evaluation import canonical
def reject(call):
 try:call();return False
 except(ContractValidationError,ValueError,TypeError):return True
def mechanism(contacts,seed,rotation=0.,compliance=1e-3):
 rng=np.random.default_rng(seed);bodies=contacts+1;masses=rng.uniform(.5,2.,bodies);angles=rng.uniform(-1.2,1.2,contacts)+rotation;j=np.zeros((2*contacts,2*bodies))
 for i,angle in enumerate(angles):
  normal=np.array([np.cos(angle),np.sin(angle)]);tangent=np.array([-np.sin(angle),np.cos(angle)])
  for body,sign in((i,-1),(i+1,1)):j[2*i,2*body:2*body+2]=sign*normal;j[2*i+1,2*body:2*body+2]=sign*tangent
 inverse=np.repeat(1/masses,2);matrix=j@np.diag(inverse)@j.T+compliance*np.eye(2*contacts);velocity=rng.normal(0,.15,2*bodies);rot=np.array([[np.cos(rotation),-np.sin(rotation)],[np.sin(rotation),np.cos(rotation)]])
 if rotation:velocity=(velocity.reshape(-1,2)@rot.T).reshape(-1)
 demand=-j@velocity;friction=rng.uniform(.05,.9,contacts);return matrix,demand,friction
def oracle(matrix,demand,mu):
 objective=lambda x:.5*x@matrix@x-demand@x;jac=lambda x:matrix@x-demand;constraints=[]
 for i,value in enumerate(mu):
  constraints.extend(({"type":"ineq","fun":lambda x,i=i,v=value:v*x[2*i]-x[2*i+1]},{"type":"ineq","fun":lambda x,i=i,v=value:v*x[2*i]+x[2*i+1]}))
 result=minimize(objective,np.zeros(len(demand)),jac=jac,constraints=constraints,method="SLSQP",options={"ftol":1e-12,"maxiter":2000});return result
def main():
 rng=np.random.default_rng(22201);projection_errors=[];projection_violations=[]
 for _ in range(1500):
  mu=rng.uniform(0,1.2);x=rng.normal(size=2);p=project_coulomb_wedge(x,mu);projection_errors.append(float(np.max(np.abs(project_coulomb_wedge(p,mu)-p))));projection_violations.append(max(0.,-p[0],abs(p[1])-mu*p[0]))
 polar_zero=np.array_equal(project_coulomb_wedge(np.array([-2.,.4]),.5),np.zeros(2));small_errors=[];objective_errors=[]
 for case in range(180):
  contacts=1+case%3;a,d,mu=mechanism(contacts,22210+case);r,c,v=dense_to_csr(a);ours=solve_frictional_cones(r,c,v,d,mu,tolerance=1e-10);reference=oracle(a,d,mu);small_errors.append(float(np.max(np.abs(ours["impulses"]-reference.x))));objective_errors.append(abs(ours["objective"]-reference.fun))
 frictionless=[]
 for case in range(120):
  contacts=1+case%4;a,d,_=mechanism(contacts,22400+case);mu=np.zeros(contacts);r,c,v=dense_to_csr(a);ours=solve_frictional_cones(r,c,v,d,mu,tolerance=1e-10);an=a[0::2,0::2];rn,cn,vn=dense_to_csr(an);scalar=solve_csr_lcp(rn,cn,vn,d[0::2],tolerance=1e-10,omega=1.2);frictionless.append(max(float(np.max(np.abs(ours["normal_impulses"]-scalar["impulses"]))),float(np.max(np.abs(ours["tangential_impulses"])))))
 scales={};accepted=[];deterministic=True
 for contacts in(4,8,16,32):
  a,d,mu=mechanism(contacts,22500+contacts);r,c,v=dense_to_csr(a);result=solve_frictional_cones(r,c,v,d,mu,tolerance=1e-9,max_iterations=200000);again=solve_frictional_cones(r,c,v,d,mu,tolerance=1e-9,max_iterations=200000);deterministic=deterministic and result["status"]==again["status"]and result["iterations"]==again["iterations"]and np.array_equal(result["impulses"],again["impulses"]);accepted.append(result);scales[str(contacts)]={"contacts":contacts,"iterations":result["iterations"],"nonzeros":result["nonzeros"],"matrix_terms":result["matrix_terms"],"residual":result["projected_gradient_residual"],"cone_violation":result["cone_violation"]}
 a,d,mu=mechanism(12,22600);r,c,v=dense_to_csr(a);base=solve_frictional_cones(r,c,v,d,mu,tolerance=1e-10);perm=np.random.default_rng(22601).permutation(12);indices=np.ravel(np.column_stack((2*perm,2*perm+1)));ap=a[np.ix_(indices,indices)];dp=d[indices];mp=mu[perm];rp,cp,vp=dense_to_csr(ap);permuted=solve_frictional_cones(rp,cp,vp,dp,mp,tolerance=1e-10);un=np.empty_like(permuted["impulses"]);un[indices]=permuted["impulses"];permutation_error=float(np.max(np.abs(un-base["impulses"])))
 a0,d0,mu0=mechanism(12,22610,0.);ar,dr,mur=mechanism(12,22610,.73);rotation_operator_error=float(np.max(np.abs(a0-ar)));rotation_demand_error=float(np.max(np.abs(d0-dr)));r0,c0,v0=dense_to_csr(a0);rr,cr,vr=dense_to_csr(ar);s0=solve_frictional_cones(r0,c0,v0,d0,mu0,tolerance=1e-10);sr=solve_frictional_cones(rr,cr,vr,dr,mur,tolerance=1e-10);rotation_solution_error=float(np.max(np.abs(s0["impulses"]-sr["impulses"])))
 max_res=max(max(x["projected_gradient_residual"],x["cone_violation"])for x in accepted);max_objective=max(x["objective"]for x in accepted);a32,d32,mu32=mechanism(32,22700);r32,c32,v32=dense_to_csr(a32);refusal=solve_frictional_cones(r32,c32,v32,d32,mu32,tolerance=1e-12,max_iterations=1)
 gates=[("exact_wedge_projection_is_feasible_idempotent_and_polar",max(projection_errors)<=1e-12 and max(projection_violations)<=1e-12 and polar_zero),("small_systems_match_independent_constrained_optimizer",max(small_errors)<=2e-6 and max(objective_errors)<=1e-9),("zero_friction_matches_scalar_complementarity",max(frictionless)<=2e-7),("coupled_cone_KKT_and_objective_bounds_hold",max_res<=1e-8 and max_objective<=1e-12),("contact_order_permutation_equivariance",permutation_error<=2e-7),("global_planar_rotation_invariance",max(rotation_operator_error,rotation_demand_error,rotation_solution_error)<=2e-10),("deterministic_convergence_through_32_contacts",len(scales)==4 and deterministic and all(x["status"]=="converged_frictional_contact"for x in accepted)),("sparse_matrix_term_accounting_is_exact",all(x["matrix_terms"]==x["iterations"]*x["nonzeros"]for x in accepted)),("insufficient_iteration_budget_returns_no_state",refusal["status"]=="abstained_iteration_budget"and refusal["impulses"]is None and refusal["normal_impulses"]is None and refusal["tangential_impulses"]is None),("invalid_friction_and_non_SPD_inputs_refused",reject(lambda:solve_frictional_cones(r,c,v,d,-np.ones(len(mu))))and reject(lambda:solve_frictional_cones(*dense_to_csr(np.zeros((2,2))),np.ones(2),np.ones(1)))),("frictional_solver_is_nongranting",all(not x["authority"]["runtime_active"]and not x["authority"]["hardware_approved"]for x in accepted+[refusal]))]
 evidence={"round":222,"title":"Frictional cone contact reasoning","result":"PASS"if all(v for _,v in gates)else"FAIL","gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"projection_cases":1500,"independent_oracle_cases":180,"frictionless_cases":120,"maximum_small_solution_error":max(small_errors),"maximum_small_objective_error":max(objective_errors),"maximum_frictionless_error":max(frictionless),"maximum_constraint_residual":max_res,"maximum_objective":max_objective,"permutation_error":permutation_error,"rotation_operator_error":rotation_operator_error,"rotation_demand_error":rotation_demand_error,"rotation_solution_error":rotation_solution_error,"scales":scales,"runtime_active":False,"hardware_approved":False,"project_complete":False},"claims":{"demonstrated":"Exact planar Coulomb-wedge projection and sparse convex compliant maximum-dissipation contact solving on mechanically coupled analytical systems through 32 contacts, with independent small references and symmetry tests.","not_demonstrated":"The full rigid nonsmooth Coulomb law, stick-slip uniqueness, deformable contact, learned friction, simulator transfer, wall-clock real time, hardware, or deployment authority."}}
 (ROOT/"data"/"round-222-frictional-cone-contact.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if evidence["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
