"""Round 237 bounded active-set fallback Gauntlet."""
import json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.active_set_multicontact import certified_multicontact_with_fallback,solve_active_set_multicontact
from src.contracts import ContractValidationError
from src.multicontact_coulomb import solve_multicontact_coulomb
from src.sparse_graph_contact_solver import dense_to_csr
from src.sealed_evaluation import canonical
def reject(call):
 try:call();return False
 except(ContractValidationError,ValueError,TypeError):return True
def mechanism(rng,contacts):
 n=2*contacts;b=rng.normal(size=(n,n));return b.T@b+.7*np.eye(n),rng.uniform(-1,1,n),rng.uniform(.05,.9,contacts)
def main():
 rng=np.random.default_rng(23601);replayed=[];fallbacks=0;errors=[];residuals=[];objectives=[]
 for case in range(180):
  contacts=1+case%3;a,d,mu=mechanism(rng,contacts);dispatch=certified_multicontact_with_fallback(a,d,mu);replayed.append(dispatch);fallbacks+=dispatch["route"]=="active_set";active=solve_active_set_multicontact(a,d,mu);r,c,v=dense_to_csr(a);reference=solve_multicontact_coulomb(r,c,v,d,mu,tolerance=1e-12,max_iterations=1000000)
  if reference["status"]=="converged_multicontact_coulomb":errors.append(float(np.max(np.abs(active["impulses"]-reference["impulses"]))))
  residuals.append(active["feasibility_residual"]);objectives.append(active["objective"])
 recovered=[]
 for _ in range(80):
  a,d,mu=mechanism(rng,2);dispatch=certified_multicontact_with_fallback(a,d,mu,adaptive_policy={"tolerance_ladder":(1e-8,1e-10),"iteration_ladder":(1,2),"state_tolerance":1e-20});recovered.append(dispatch)
 rng2=np.random.default_rng(23701);independent_errors=[]
 for case in range(300):
  contacts=1+case%3;a,d,mu=mechanism(rng2,contacts);active=solve_active_set_multicontact(a,d,mu);r,c,v=dense_to_csr(a);projected=solve_multicontact_coulomb(r,c,v,d,mu,tolerance=1e-12,max_iterations=1000000)
  if projected["status"]=="converged_multicontact_coulomb":independent_errors.append(float(np.max(np.abs(active["impulses"]-projected["impulses"]))))
 a,d,mu=mechanism(rng2,3);base=solve_active_set_multicontact(a,d,mu);sign=np.tile([1.,-1.],3);ref=solve_active_set_multicontact(sign[:,None]*a*sign[None,:],d*sign,mu);reflection=float(np.max(np.abs(ref["impulses"]-base["impulses"]*sign)));perm=rng2.permutation(3);indices=np.ravel(np.column_stack((2*perm,2*perm+1)));ps=solve_active_set_multicontact(a[np.ix_(indices,indices)],d[indices],mu[perm]);un=np.empty_like(ps["impulses"]);un[indices]=ps["impulses"];permutation=float(np.max(np.abs(un-base["impulses"])))
 replay=solve_active_set_multicontact(a,d,mu);deterministic=np.array_equal(base["impulses"],replay["impulses"])and base["selected_modes"]==replay["selected_modes"];large_a=np.eye(8);large_d=np.ones(8);large_mu=np.full(4,.5);over=solve_active_set_multicontact(large_a,large_d,large_mu,mode_budget=255);numerically_infeasible=solve_active_set_multicontact(a,d,mu,feasibility_tolerance=1e-30)
 gates=[("round236_mode_population_is_fully_supported",all(x["status"].startswith("accepted")for x in replayed)and len(replayed)==180),("previously_uncertified_case_activates_independent_fallback",fallbacks>=1),("all_deliberately_coarse_failures_recover_by_fallback",all(x["status"]=="accepted_fallback_impulse"for x in recovered)),("active_sets_agree_with_tightly_converged_projected_solutions",len(errors)>=170 and len(independent_errors)>=280 and max(errors+independent_errors)<=2e-8),("accepted_modes_satisfy_complementarity_and_passivity",max(residuals)<=2e-9 and max(objectives)<=1e-10),("tangent_reflection_and_contact_permutation_hold",max(reflection,permutation)<=2e-8),("mode_selection_and_replay_are_deterministic",deterministic),("mode_enumeration_accounting_is_exact",all(x["fallback"] is None or x["fallback"]["modes_evaluated"]==4**(len(x["impulses"])//2)for x in replayed)and all(x["fallback"] is None or x["fallback"]["modes_evaluated"]==16 for x in recovered)),("over_budget_and_no_feasible_tolerance_return_no_state",over["status"]=="abstained_mode_budget"and over["impulses"]is None and numerically_infeasible["status"]=="abstained_no_feasible_mode"and numerically_infeasible["impulses"]is None),("invalid_inputs_refuse_and_all_routes_are_nongranting",reject(lambda:solve_active_set_multicontact(np.zeros((2,2)),np.ones(2),np.ones(1)))and all(not x["authority"]["execution_authorized"]and not x["authority"]["hardware_approved"]for x in replayed+recovered+[over,numerically_infeasible]))]
 evidence={"round":237,"title":"Active-set multi-contact fallback","result":"PASS"if all(v for _,v in gates)else"FAIL","gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"round236_population_cases":len(replayed),"default_fallback_activations":int(fallbacks),"coarse_cases_accepted_total":sum(x["status"].startswith("accepted")for x in recovered),"coarse_primary_acceptances":sum(x["status"]=="accepted_primary_impulse"for x in recovered),"coarse_fallback_acceptances":sum(x["status"]=="accepted_fallback_impulse"for x in recovered),"coarse_failure_cases":len(recovered),"projected_agreement_cases":len(errors)+len(independent_errors),"maximum_projected_agreement_error":max(errors+independent_errors),"maximum_feasibility_residual":max(residuals),"maximum_objective":max(objectives),"reflection_error":reflection,"permutation_error":permutation,"maximum_supported_contacts":3,"mode_budget":256,"continuous_box_certified":False,"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"A bounded exhaustive active-set fallback repairs small-system support gaps left by projected consecutive-solution certification through three planar contacts.","not_demonstrated":"Scalable large contact graphs, exact floating-point error bounds, continuous uncertainty boxes, persistent feedback, real-time operation, hardware, or execution authority."}}
 (ROOT/"data"/"round-237-active-set-multicontact-fallback.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if evidence["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
