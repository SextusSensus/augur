"""Round 236 adaptive multi-contact precision Gauntlet."""
import itertools,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.adaptive_multicontact_precision import certified_finite_hypothesis_hull,certified_multicontact_point
from src.contracts import ContractValidationError
from src.multicontact_coulomb import solve_multicontact_coulomb
from src.sparse_graph_contact_solver import dense_to_csr
from src.sealed_evaluation import canonical
MODES=("separate","stick","positive_slip","negative_slip")
def reject(call):
 try:call();return False
 except(ContractValidationError,ValueError,TypeError):return True
def exact_modes(a,d,mu,tol=2e-10):
 n=len(d);valid=[]
 for modes in itertools.product(MODES,repeat=len(mu)):
  matrix=np.zeros((n,n));rhs=np.zeros(n);row=0
  for i,mode in enumerate(modes):
   ni=2*i;ti=ni+1
   if mode=="separate":matrix[row,ni]=1;row+=1;matrix[row,ti]=1;row+=1
   elif mode=="stick":matrix[row]=a[ni];rhs[row]=d[ni];row+=1;matrix[row]=a[ti];rhs[row]=d[ti];row+=1
   else:matrix[row]=a[ni];rhs[row]=d[ni];row+=1;matrix[row,ti]=1;matrix[row,ni]=-mu[i]if mode=="positive_slip"else mu[i];row+=1
  try:x=np.linalg.solve(matrix,rhs)
  except np.linalg.LinAlgError:continue
  w=a@x-d;ok=True
  for i,mode in enumerate(modes):
   ni=2*i;ti=ni+1
   if mode=="separate":ok=ok and w[ni]>=-tol
   elif mode=="stick":ok=ok and x[ni]>=-tol and abs(x[ti])<=mu[i]*x[ni]+tol and abs(w[ni])<=tol and abs(w[ti])<=tol
   elif mode=="positive_slip":ok=ok and x[ni]>=-tol and abs(w[ni])<=tol and w[ti]<=tol
   else:ok=ok and x[ni]>=-tol and abs(w[ni])<=tol and w[ti]>=-tol
  if ok:valid.append(x)
 if not valid:raise RuntimeError("no exact mode")
 return min(valid,key=lambda x:.5*x@a@x-d@x)
def mechanism(rng,contacts):
 n=2*contacts;b=rng.normal(size=(n,n));return b.T@b+.7*np.eye(n),rng.uniform(-1,1,n),rng.uniform(.05,.9,contacts)
def main():
 rng=np.random.default_rng(23601);errors=[];accepted=[]
 for case in range(180):
  contacts=1+case%3;a,d,mu=mechanism(rng,contacts);reference=exact_modes(a,d,mu);result=certified_multicontact_point(a,d,mu);accepted.append(result)
  errors.append(float(np.max(np.abs(result["impulses"]-reference)))if result["impulses"]is not None else np.inf)
 recovered=[]
 for case in range(80):
  a,d,mu=mechanism(rng,2);r,c,v=dense_to_csr(a);coarse=solve_multicontact_coulomb(r,c,v,d,mu,tolerance=1e-12,max_iterations=1);adaptive=certified_multicontact_point(a,d,mu);recovered.append(coarse["status"]=="abstained_iteration_budget"and adaptive["status"]=="accepted_certified_impulse")
 a,d,mu=mechanism(rng,2);ds=[];mus=[]
 for _ in range(120):ds.append(d+rng.uniform(-.4,.4,4));mus.append(np.clip(mu+rng.uniform(-.2,.2,2),0,1.2))
 finite=certified_finite_hypothesis_hull(a,np.asarray(ds),np.asarray(mus));references=[]
 for hd,hm in zip(ds,mus):
  r,c,v=dense_to_csr(a);strict=solve_multicontact_coulomb(r,c,v,hd,hm,tolerance=1e-13,max_iterations=1000000);references.append(strict["impulses"])
 references=np.asarray(references);h=finite["impulse_hull"];reference_contained=bool(np.all(references>=h[:,0]-1e-15)and np.all(references<=h[:,1]+1e-15));maximum_reference_margin=float(min(np.min(references-h[:,0]),np.min(h[:,1]-references)))
 a,d,mu=mechanism(rng,5);base=certified_multicontact_point(a,d,mu);sign=np.tile([1.,-1.],5);ref=certified_multicontact_point(sign[:,None]*a*sign[None,:],d*sign,mu);reflection_error=float(np.max(np.abs(ref["impulses"]-base["impulses"]*sign)));perm=rng.permutation(5);indices=np.ravel(np.column_stack((2*perm,2*perm+1)));ps=certified_multicontact_point(a[np.ix_(indices,indices)],d[indices],mu[perm]);un=np.empty_like(ps["impulses"]);un[indices]=ps["impulses"];permutation_error=float(np.max(np.abs(un-base["impulses"])))
 replay=certified_multicontact_point(a,d,mu);deterministic=np.array_equal(base["impulses"],replay["impulses"])and base["selected_tolerance"]==replay["selected_tolerance"]and base["selected_iteration_budget"]==replay["selected_iteration_budget"];accounting=all(x["cumulative_matrix_terms"]==sum(level["matrix_terms"]for level in x["precision_trace"])for x in accepted+[base,ref,ps,replay]+finite["hypotheses"]);hard=certified_multicontact_point(a,d,mu,tolerance_ladder=(1e-8,1e-10),iteration_ladder=(1,2),state_tolerance=1e-20)
 gates=[("adaptive_points_match_independent_mode_enumeration",max(errors)<=2e-9 and all(x["status"]=="accepted_certified_impulse"for x in accepted)),("adaptive_ladder_recovers_after_insufficient_coarse_budget",sum(recovered)>=70),("certified_finite_hull_contains_stricter_reference_solves",finite["status"]=="accepted_certified_finite_hull"and reference_contained),("certificate_radius_preserves_round235_precision_scale",finite["certificate_radius"]==2e-10 and maximum_reference_margin>=0),("tangent_reflection_and_contact_permutation_hold",max(reflection_error,permutation_error)<=2e-8),("selection_and_replay_are_deterministic",deterministic),("cumulative_matrix_work_is_exact",accounting),("uncertified_precision_returns_no_impulse",hard["status"]=="abstained_precision_uncertified"and hard["impulses"]is None),("invalid_policy_and_inputs_refuse",reject(lambda:certified_multicontact_point(a,d,mu,tolerance_ladder=(1e-10,1e-8),iteration_ladder=(10,20)))and reject(lambda:certified_multicontact_point(a,d[:-1],mu))),("finite_and_point_certificates_are_nongranting",all(not x["authority"]["execution_authorized"]and not x["authority"]["hardware_approved"]for x in accepted+[finite,hard]))]
 finite_errors=[x for x in errors if np.isfinite(x)];selected=[x["selected_tolerance"]for x in accepted if x["status"]=="accepted_certified_impulse"]
 evidence={"round":236,"title":"Adaptive multi-contact precision","result":"PASS"if all(v for _,v in gates)else"FAIL","gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"mode_enumeration_cases":len(errors),"certified_mode_cases":len(finite_errors),"uncertified_mode_cases":len(errors)-len(finite_errors),"maximum_certified_mode_error":max(finite_errors),"selected_tolerances":{str(x):selected.count(x)for x in sorted(set(selected))},"coarse_budget_recoveries":sum(recovered),"recovery_cases":len(recovered),"finite_hypotheses":len(ds),"finite_certificate_radius":finite["certificate_radius"],"minimum_reference_hull_margin":maximum_reference_margin,"reflection_error":reflection_error,"permutation_error":permutation_error,"finite_matrix_terms":finite["cumulative_matrix_terms"],"continuous_box_certified":False,"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"Consecutive-solution refinement certifies numerically stable coupled-contact impulses and finite-hypothesis hulls, recovering from deliberately insufficient coarse budgets without granting continuous-box authority.","not_demonstrated":"Exact real-arithmetic error bounds, certified continuous boxes, arbitrary conditioning, real-time latency, feedback, hardware, or execution authority."}}
 (ROOT/"data"/"round-236-adaptive-multicontact-precision.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if evidence["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
