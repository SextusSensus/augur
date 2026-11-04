"""Round 235 coupled-contact continuous-box corner audit."""
import itertools,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contracts import ContractValidationError
from src.multicontact_coulomb import solve_multicontact_coulomb
from src.multicontact_uncertainty_audit import continuous_box_corner_diagnostic,finite_hypothesis_hull
from src.sparse_graph_contact_solver import dense_to_csr
from src.sealed_evaluation import canonical
def reject(call):
 try:call();return False
 except(ContractValidationError,ValueError,TypeError):return True
def solve(a,d,mu):
 r,c,v=dense_to_csr(a);return solve_multicontact_coulomb(r,c,v,d,mu,tolerance=1e-11,max_iterations=200000)["impulses"]
def mechanism(rng,contacts=2):
 n=2*contacts;b=rng.normal(size=(n,n));a=b.T@b+.3*np.eye(n);dc=rng.uniform(-1,1,n);dw=rng.uniform(.05,.8,n);di=np.stack((dc-dw,dc+dw),1);ml=rng.uniform(0,.5,contacts);mui=np.stack((ml,ml+rng.uniform(.05,.8,contacts)),1);return a,di,mui
def inside(x,h,tol=1e-9):return bool(np.all(x>=h[:,0]-tol)and np.all(x<=h[:,1]+tol))
def main():
 a=np.array([[3.3703264942510627,-.5800272899113036,-1.6031128488495296,-1.1667702216539246],[-.5800272899113036,12.661037885187612,-2.22504545342966,3.6340810953044134],[-1.6031128488495296,-2.22504545342966,1.7772617210366142,.055188968440177684],[-1.1667702216539246,3.6340810953044134,.055188968440177684,1.9107791443808146]])
 di=np.array([[.5354023423103285,1.4233849920605883],[.17444584566031657,1.1493836057810347],[.21656734372405873,1.6537358769115562],[.2692696045344958,.7980345038799213]]);mui=np.array([[.3798799704483396,.6070379581725591],[.30416649065417867,.5889426361905306]]);interior_d=np.array([1.4171839868547687,.229735900100701,.7318874008933779,.6666957782403662]);interior_mu=np.array([.42335321002638193,.5361896475607638]);fixed=continuous_box_corner_diagnostic(a,di,mui);fixed_x=solve(a,interior_d,interior_mu);fixed_excess=float(np.max(np.maximum(fixed["impulse_hull"][:,0]-fixed_x,fixed_x-fixed["impulse_hull"][:,1])))
 rng=np.random.default_rng(23501);evaluation_cases=80;interior_per_case=250;violating_cases=0;violating_samples=0;maximum_excess=0.;zero_errors=[];supported_cases=0;unsupported_cases=0;unsupported_interior=0;attempts=0
 while supported_cases<evaluation_cases and attempts<400:
  attempts+=1;ea,edi,emui=mechanism(rng);diagnostic=continuous_box_corner_diagnostic(ea,edi,emui)
  if diagnostic["status"]!="diagnostic_uncertified_continuous_box":unsupported_cases+=1;continue
  supported_cases+=1;case_bad=False
  for _ in range(interior_per_case):
   x=solve(ea,rng.uniform(edi[:,0],edi[:,1]),rng.uniform(emui[:,0],emui[:,1]))
   if x is None:unsupported_interior+=1;continue
   excess=float(np.max(np.maximum(diagnostic["impulse_hull"][:,0]-x,x-diagnostic["impulse_hull"][:,1])))
   if excess>1e-8:violating_samples+=1;case_bad=True;maximum_excess=max(maximum_excess,excess)
  violating_cases+=case_bad
  d=edi.mean(1);mu=emui.mean(1);point=solve(ea,d,mu);zero=continuous_box_corner_diagnostic(ea,np.stack((d,d),1),np.stack((mu,mu),1));zero_errors.append(float(np.max(np.abs(zero["impulse_hull"]-point[:,None]))))
 hypotheses_d=np.array([[.5,.2,.3,-.1],[1.,-.4,.7,.2],[-.2,.8,-.1,.6]]);hypotheses_mu=np.array([[.2,.4],[.5,.1],[.3,.7]]);finite=finite_hypothesis_hull(a,hypotheses_d,hypotheses_mu);states=np.array([solve(a,d,m)for d,m in zip(hypotheses_d,hypotheses_mu)]);finite_error=float(np.max(np.abs(finite["impulse_hull"]-np.stack((states.min(0),states.max(0)),1))))
 separating_di=np.array([[-2.,-.1],[-10.,10.],[-2.,-.1],[-10.,10.]]);separating=continuous_box_corner_diagnostic(a,separating_di,mui)
 base=continuous_box_corner_diagnostic(a,di,mui);sign=np.array([1.,-1.,1.,-1.]);ref_di=np.stack((np.minimum(di[:,0]*sign,di[:,1]*sign),np.maximum(di[:,0]*sign,di[:,1]*sign)),1);ref=continuous_box_corner_diagnostic(sign[:,None]*a*sign[None,:],ref_di,mui);expected=np.stack((np.minimum(base["impulse_hull"][:,0]*sign,base["impulse_hull"][:,1]*sign),np.maximum(base["impulse_hull"][:,0]*sign,base["impulse_hull"][:,1]*sign)),1);reflection_error=float(np.max(np.abs(ref["impulse_hull"]-expected)))
 perm=np.array([1,0]);indices=np.ravel(np.column_stack((2*perm,2*perm+1)));pd=di[indices];pm=mui[perm];pa=a[np.ix_(indices,indices)];ph=continuous_box_corner_diagnostic(pa,pd,pm);un=np.empty_like(ph["impulse_hull"]);un[indices]=ph["impulse_hull"];permutation_error=float(np.max(np.abs(un-base["impulse_hull"])))
 big_a=np.eye(8);big_di=np.tile([[-1.,1.]],(8,1));big_mu=np.tile([[.1,.9]],(4,1));budget=continuous_box_corner_diagnostic(big_a,big_di,big_mu,scenario_budget=100);replay=continuous_box_corner_diagnostic(a,di,mui)
 gates=[("source_counterexample_is_reproduced",fixed_excess>=.002),("independent_interior_population_refutes_corner_enclosure",supported_cases==evaluation_cases and unsupported_interior==0 and violating_cases>=2 and violating_samples>=2),("zero_width_box_matches_point_solver",max(zero_errors)<=2e-9),("finite_hypothesis_hull_is_exact",finite_error<=2e-12 and finite["status"]=="certified_finite_hypothesis_hull"),("global_separation_corner_hull_is_zero",np.max(np.abs(separating["impulse_hull"]))==0.),("reflection_and_contact_permutation_equivariance",max(reflection_error,permutation_error)<=2e-7),("continuous_box_is_explicitly_uncertified",base["status"]=="diagnostic_uncertified_continuous_box"and not base["continuous_box_certified"]),("scenario_budget_returns_no_hull",budget["status"]=="abstained_scenario_budget"and budget["impulse_hull"]is None),("invalid_inputs_refuse_and_replay_is_deterministic",reject(lambda:continuous_box_corner_diagnostic(np.zeros((2,2)),np.zeros((2,2)),np.zeros((1,2))))and np.array_equal(base["impulse_hull"],replay["impulse_hull"])),("all_uncertainty_outputs_are_nongranting",all(not x["authority"]["execution_authorized"]and not x["authority"]["hardware_approved"]for x in(base,fixed,finite,separating,budget)))]
 evidence={"round":235,"title":"Coupled-contact uncertainty corner audit","result":"PASS"if all(v for _,v in gates)else"FAIL","gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"evaluation_cases":evaluation_cases,"evaluation_attempts":attempts,"unsupported_corner_solve_cases":unsupported_cases,"unsupported_interior_solve_cases":unsupported_interior,"interior_samples":supported_cases*interior_per_case,"violating_cases":int(violating_cases),"violating_samples":int(violating_samples),"fixed_counterexample_excess":fixed_excess,"maximum_evaluation_excess":maximum_excess,"maximum_zero_width_error":max(zero_errors),"finite_hypothesis_error":finite_error,"reflection_error":reflection_error,"permutation_error":permutation_error,"continuous_box_certified":False,"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"Finite coupled-contact hypothesis hulls are exact for their declared scenarios, while continuous demand/friction box extrema are not generally attained at corners and must remain uncertified.","not_demonstrated":"A certified continuous reachable set, uncertain operators, persistent feedback, actuators, hardware safety, or execution authority."}}
 (ROOT/"data"/"round-235-coupled-uncertainty-corner-audit.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if evidence["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
