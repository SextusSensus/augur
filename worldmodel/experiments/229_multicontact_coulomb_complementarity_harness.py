"""Round 229 multi-contact Coulomb complementarity Gauntlet."""
import itertools,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.multicontact_coulomb import solve_multicontact_coulomb
from src.pybullet_native_contact import predict_normal_first_sphere_contact
from src.sparse_graph_contact_solver import dense_to_csr,solve_csr_lcp
from src.sealed_evaluation import canonical
MODES=("separate","stick","positive_slip","negative_slip")
def reject(call):
 try:call();return False
 except(ContractValidationError,ValueError,TypeError):return True
def mechanism(contacts,seed,compliance=2e-2):
 rng=np.random.default_rng(seed);bodies=contacts+1;masses=rng.uniform(.5,2.,bodies);angles=rng.uniform(-1.1,1.1,contacts);j=np.zeros((2*contacts,2*bodies))
 for i,a in enumerate(angles):
  n=np.array([np.cos(a),np.sin(a)]);t=np.array([-np.sin(a),np.cos(a)])
  for body,sign in((i,-1),(i+1,1)):j[2*i,2*body:2*body+2]=sign*n;j[2*i+1,2*body:2*body+2]=sign*t
 a=j@np.diag(np.repeat(1/masses,2))@j.T+compliance*np.eye(2*contacts);d=rng.uniform(-.8,.8,2*contacts);mu=rng.uniform(.05,.9,contacts);return a,d,mu
def exact_modes(a,d,mu,tol=2e-8):
 n=len(d);candidates=[]
 for modes in itertools.product(MODES,repeat=len(mu)):
  matrix=np.zeros((n,n));rhs=np.zeros(n);row=0
  for i,mode in enumerate(modes):
   ni=2*i;ti=ni+1
   if mode=="separate":matrix[row,ni]=1;row+=1;matrix[row,ti]=1;row+=1
   elif mode=="stick":matrix[row]=a[ni];rhs[row]=d[ni];row+=1;matrix[row]=a[ti];rhs[row]=d[ti];row+=1
   else:
    matrix[row]=a[ni];rhs[row]=d[ni];row+=1;matrix[row,ti]=1;matrix[row,ni]=-mu[i]if mode=="positive_slip"else mu[i];row+=1
  try:x=np.linalg.solve(matrix,rhs)
  except np.linalg.LinAlgError:continue
  w=a@x-d;ok=True
  for i,mode in enumerate(modes):
   ni=2*i;ti=ni+1
   if mode=="separate":ok=ok and w[ni]>=-tol
   elif mode=="stick":ok=ok and x[ni]>=-tol and abs(x[ti])<=mu[i]*x[ni]+tol and abs(w[ni])<=tol and abs(w[ti])<=tol
   elif mode=="positive_slip":ok=ok and x[ni]>=-tol and abs(w[ni])<=tol and w[ti]<=tol
   else:ok=ok and x[ni]>=-tol and abs(w[ni])<=tol and w[ti]>=-tol
  if ok:candidates.append(x)
 if not candidates:raise RuntimeError("no exact Coulomb mode")
 objectives=[.5*x@a@x-d@x for x in candidates];return candidates[int(np.argmin(objectives))]
def main():
 rng=np.random.default_rng(22901);single=[]
 for _ in range(500):
  mass=rng.uniform(.3,3.);radius=rng.uniform(.15,1.);vn=rng.uniform(-2,2);vt=rng.uniform(-5,5);mu=rng.uniform(0,1.2);model=predict_normal_first_sphere_contact(mass,radius,vn,vt,mu);a=model["effective_matrix"];d=np.array([-vn,-vt]);r,c,v=dense_to_csr(a);multi=solve_multicontact_coulomb(r,c,v,d,np.array([mu]),tolerance=1e-11);single.append(float(np.max(np.abs(model["impulse"]-multi["impulses"]))))
 separation=[]
 for contacts in(1,2,4,8):
  for case in range(100):
   a,_,mu=mechanism(contacts,23000+contacts*100+case);d=np.empty(2*contacts);d[0::2]=-rng.uniform(.01,2.,contacts);d[1::2]=rng.uniform(-20,20,contacts);r,c,v=dense_to_csr(a);result=solve_multicontact_coulomb(r,c,v,d,mu);separation.append(float(np.max(np.abs(result["impulses"]))))
 exact_errors=[]
 for case in range(240):
  contacts=1+case%3;a,d,mu=mechanism(contacts,24000+case);reference=exact_modes(a,d,mu);r,c,v=dense_to_csr(a);result=solve_multicontact_coulomb(r,c,v,d,mu,tolerance=1e-10);exact_errors.append(float(np.max(np.abs(reference-result["impulses"]))))
 frictionless=[]
 for case in range(160):
  contacts=1+case%4;a,d,_=mechanism(contacts,25000+case);mu=np.zeros(contacts);r,c,v=dense_to_csr(a);result=solve_multicontact_coulomb(r,c,v,d,mu,tolerance=1e-10);an=a[0::2,0::2];rn,cn,vn=dense_to_csr(an);normal=solve_csr_lcp(rn,cn,vn,d[0::2],tolerance=1e-10,omega=1.2);frictionless.append(max(float(np.max(np.abs(result["normal_impulses"]-normal["impulses"]))),float(np.max(np.abs(result["tangential_impulses"])))))
 scales={};accepted=[];deterministic=True
 for contacts in(2,4,8,16):
  a,d,mu=mechanism(contacts,26000+contacts);r,c,v=dense_to_csr(a);result=solve_multicontact_coulomb(r,c,v,d,mu,tolerance=1e-9,max_iterations=200000);again=solve_multicontact_coulomb(r,c,v,d,mu,tolerance=1e-9,max_iterations=200000);deterministic=deterministic and result["status"]==again["status"]and result["iterations"]==again["iterations"]and np.array_equal(result["impulses"],again["impulses"]);accepted.append(result);scales[str(contacts)]={"iterations":result["iterations"],"nonzeros":result["nonzeros"],"matrix_terms":result["matrix_terms"],"fixed_point_residual":result["fixed_point_residual"]}
 a,d,mu=mechanism(10,27000);r,c,v=dense_to_csr(a);base=solve_multicontact_coulomb(r,c,v,d,mu,tolerance=1e-10);sign=np.tile([1.,-1.],10);ar=a*sign[:,None]*sign[None,:];dr=d*sign;rr,cr,vr=dense_to_csr(ar);reflected=solve_multicontact_coulomb(rr,cr,vr,dr,mu,tolerance=1e-10);reflection_error=float(np.max(np.abs(reflected["impulses"]-base["impulses"]*sign)));perm=np.random.default_rng(27001).permutation(10);indices=np.ravel(np.column_stack((2*perm,2*perm+1)));ap=a[np.ix_(indices,indices)];dp=d[indices];mp=mu[perm];rp,cp,vp=dense_to_csr(ap);ps=solve_multicontact_coulomb(rp,cp,vp,dp,mp,tolerance=1e-10);un=np.empty_like(ps["impulses"]);un[indices]=ps["impulses"];permutation_error=float(np.max(np.abs(un-base["impulses"])))
 max_constraints=max(max(x["fixed_point_residual"],x["normal_velocity_violation"],x["normal_complementarity_residual"],x["friction_bound_violation"])for x in accepted);max_objective=max(x["objective"]for x in accepted);a16,d16,mu16=mechanism(16,28000);r16,c16,v16=dense_to_csr(a16);refusal=solve_multicontact_coulomb(r16,c16,v16,d16,mu16,tolerance=1e-12,max_iterations=1)
 gates=[("single_contact_matches_normal_first_law",max(single)<=2e-9),("global_separation_with_arbitrary_tangent_is_exact_zero",max(separation)==0.),("small_systems_match_independent_mode_enumeration",max(exact_errors)<=2e-7),("zero_friction_matches_normal_LCP",max(frictionless)<=2e-7),("normal_complementarity_tangent_fixed_point_and_bounds_hold",max_constraints<=1e-8),("accepted_impacts_are_passive",max_objective<=1e-10),("tangent_reflection_and_contact_permutation_equivariance",max(reflection_error,permutation_error)<=2e-7),("deterministic_convergence_through_16_contacts",len(scales)==4 and deterministic and all(x["status"]=="converged_multicontact_coulomb"for x in accepted)),("sparse_term_accounting_is_exact",all(x["matrix_terms"]==2*x["iterations"]*x["nonzeros"]for x in accepted)),("iteration_exhaustion_returns_no_state",refusal["status"]=="abstained_iteration_budget"and refusal["impulses"]is None and refusal["normal_impulses"]is None and refusal["tangential_impulses"]is None),("invalid_non_SPD_and_friction_inputs_refused",reject(lambda:solve_multicontact_coulomb(*dense_to_csr(np.zeros((2,2))),np.ones(2),np.ones(1)))and reject(lambda:solve_multicontact_coulomb(r,c,v,d,-np.ones(len(mu))))),("multicontact_solver_is_nongranting",all(not x["authority"]["runtime_active"]and not x["authority"]["hardware_approved"]for x in accepted+[refusal]))]
 evidence={"round":229,"title":"Multi-contact Coulomb complementarity","result":"PASS"if all(v for _,v in gates)else"FAIL","gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"single_contact_cases":len(single),"separation_cases":len(separation),"exact_mode_cases":len(exact_errors),"frictionless_cases":len(frictionless),"maximum_single_error":max(single),"maximum_separation_impulse":max(separation),"maximum_exact_mode_error":max(exact_errors),"maximum_frictionless_error":max(frictionless),"maximum_constraint_residual":max_constraints,"maximum_objective":max_objective,"reflection_error":reflection_error,"permutation_error":permutation_error,"scales":scales,"runtime_active":False,"hardware_approved":False,"project_complete":False},"claims":{"demonstrated":"Contact-wise normal complementarity plus bounded tangential maximum dissipation solves compliant planar multi-contact mechanics through 16 contacts, matches independent mode enumeration, and preserves exact noninteraction.","not_demonstrated":"Rigid redundant uniqueness, 3D/rolling friction, persistent contact, PyBullet native multi-contact parity, real-time latency, hardware, or deployment authority."}}
 (ROOT/"data"/"round-229-multicontact-coulomb-complementarity.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if evidence["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
