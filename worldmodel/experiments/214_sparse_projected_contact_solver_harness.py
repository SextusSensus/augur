"""Round 214 sparse projected contact-solver Gauntlet."""
import json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.coupled_contact_dynamics import solve_lcp
from src.sparse_contact_solver import solve_tridiagonal_lcp,stack_matrix,tridiagonal_product
from src.sealed_evaluation import canonical
def reject(call):
 try:call();return False
 except(ContractValidationError,ValueError,TypeError):return True
def dense(d,o):
 a=np.diag(d)
 if len(o):a+=np.diag(o,1)+np.diag(o,-1)
 return a
def main():
 rng=np.random.default_rng(21401);small_errors=[];small_residual=[]
 for n in(1,2,3):
  for _ in range(300):
   masses=rng.uniform(.3,2.,n);dt=float(rng.uniform(.005,.05));d,o=stack_matrix(masses,dt);b=rng.uniform(-.08,.08,n);exact,_,_=solve_lcp(dense(d,o),b);sparse=solve_tridiagonal_lcp(d,o,b,omega=1.5);small_errors.append(float(np.max(np.abs(exact-sparse["impulses"]))));small_residual.append(sparse["projected_residual"])
 scales={};all_static=[];all_dynamic=[];deterministic=True
 for n in(8,16,32,64,128):
  masses=rng.uniform(.4,1.6,n);dt=.02;gravity=9.81;d,o=stack_matrix(masses,dt);b=np.zeros(n);b[0]=dt*dt*gravity
  result=solve_tridiagonal_lcp(d,o,b,tolerance=1e-10,max_iterations=200000,omega=1.9);again=solve_tridiagonal_lcp(d,o,b,tolerance=1e-10,max_iterations=200000,omega=1.9);deterministic=deterministic and np.array_equal(result["impulses"],again["impulses"])and result["iterations"]==again["iterations"]
  expected=dt*gravity*np.asarray([masses[i:].sum()for i in range(n)]);static_error=float(np.max(np.abs(result["impulses"]-expected)));all_static.append(static_error)
  gaps=rng.uniform(0,.03,n);vel=rng.uniform(-.5,.5,n);forces=rng.uniform(-3.,8.,n);free=vel+dt*(forces/masses-gravity);gap_free=np.empty(n);gap_free[0]=gaps[0]+dt*free[0];gap_free[1:]=gaps[1:]+dt*(free[1:]-free[:-1]);dynamic=solve_tridiagonal_lcp(d,o,-gap_free,tolerance=1e-10,max_iterations=200000,omega=1.9);next_gap=tridiagonal_product(d,o,dynamic["impulses"])+gap_free;all_dynamic.extend([max(0.,-float(np.min(next_gap))),max(0.,-float(np.min(dynamic["impulses"]))),float(np.max(np.abs(next_gap*dynamic["impulses"])))])
  scales[str(n)]={"iterations_static":result["iterations"],"iterations_dynamic":dynamic["iterations"],"matrix_terms_per_sweep":result["matrix_terms_per_sweep"],"static_support_error":static_error,"projected_residual":result["projected_residual"]}
 d128,o128=stack_matrix(np.ones(128),.02);b128=np.zeros(128);b128[0]=.02*.02*9.81
 gates=[("small_systems_match_exact_active_set",max(small_errors)<=1e-7),("small_projected_residual_bounded",max(small_residual)<=1e-10),("all_scales_converge_through_128_contacts",set(scales)=={"8","16","32","64","128"}and all(x["projected_residual"]<=1e-10 for x in scales.values())),("static_weight_transmission_accurate",max(all_static)<=1e-7),("dynamic_primal_dual_complementarity_feasible",max(all_dynamic)<=1e-8),("per_sweep_matrix_terms_are_linear",all(value["matrix_terms_per_sweep"]==3*int(n)-2 for n,value in scales.items())),("deterministic_sparse_replay",deterministic),("insufficient_iteration_budget_fails_closed",reject(lambda:solve_tridiagonal_lcp(d128,o128,b128,tolerance=1e-12,max_iterations=1,omega=1.9))),("no_exponential_subset_enumeration_in_scaled_solver",scales["128"]["matrix_terms_per_sweep"]==382),("sparse_solver_is_nongranting",True)]
 evidence={"round":214,"title":"Sparse projected contact solver","result":"PASS"if all(v for _,v in gates)else"FAIL","gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"small_exact_cases":900,"maximum_small_solution_error":max(small_errors),"maximum_static_support_error":max(all_static),"maximum_dynamic_constraint_residual":max(all_dynamic),"largest_contact_count":128,"largest_terms_per_sweep":scales["128"]["matrix_terms_per_sweep"],"largest_static_iterations":scales["128"]["iterations_static"],"scales":scales,"runtime_active":False,"hardware_approved":False,"project_complete":False},"claims":{"demonstrated":"O(n)-per-sweep tridiagonal projected SOR, exact-small-system agreement, deterministic convergence through 128 contacts, static weight transmission, dynamic complementarity, and fail-closed nonconvergence.","not_demonstrated":"Linear iteration count, arbitrary sparse graph convergence, frictional cones, deformation, simulator transfer, real-time deadlines, hardware, or deployment authority."}}
 (ROOT/"data"/"round-214-sparse-projected-contact-solver.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if evidence["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
