"""Round 248 coupled spatial multi-contact Gauntlet."""
import json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.conditional_spatial_kkt import certify_spatial_contact_optimality
from src.contracts import ContractValidationError
from src.coupled_spatial_multicontact import solve_coupled_spatial_contacts
from src.independent_spatial_multicontact import solve_independent_spatial_contacts
from src.sealed_evaluation import canonical

def reject(call):
 try:call();return False
 except(ContractValidationError,ValueError,TypeError):return True

def blocks(rng,n,coupling=.035):
 a=np.zeros((3*n,3*n))
 for i in range(n):
  b=rng.normal(size=(2,2));a[3*i,3*i]=rng.uniform(.8,2.5);a[3*i+1:3*i+3,3*i+1:3*i+3]=b.T@b+.8*np.eye(2)
 base=a.copy();raw=rng.normal(size=(3*n,3*n));raw=np.triu(raw,1);raw=raw+raw.T
 for i in range(n):raw[3*i:3*i+3,3*i:3*i+3]=0
 scale=coupling
 while np.linalg.eigvalsh(base+scale*raw).min()<=.25:scale*=.5
 return base+scale*raw,base

def jacobi_reference(a,d,mu,tolerance=2e-11,max_iterations=30000,relaxation=.55):
 n=len(mu);x=np.zeros(3*n)
 for iteration in range(1,max_iterations+1):
  p=np.empty_like(x)
  for i in range(n):
   sl=slice(3*i,3*i+3);eff=d[sl]-(a[sl]@x-a[sl,sl]@x[sl]);p[sl]=certify_spatial_contact_optimality(a[sl,sl],eff,mu[i])["contact"]["impulse"]
  new=(1-relaxation)*x+relaxation*p
  if np.max(np.abs(new-x))<=tolerance:x=new;break
  x=new
 else:return None,iteration,np.inf
 p=np.empty_like(x)
 for i in range(n):
  sl=slice(3*i,3*i+3);eff=d[sl]-(a[sl]@x-a[sl,sl]@x[sl]);p[sl]=certify_spatial_contact_optimality(a[sl,sl],eff,mu[i])["contact"]["impulse"]
 return x,iteration,float(np.max(np.abs(p-x)))

def main():
 rng=np.random.default_rng(24801);single=[];block=[];coupled=[];oracle_errors=[];physical=[];modes=set();work=[]
 for _ in range(120):
  a,_=blocks(rng,1);d=np.r_[rng.uniform(-2,2),rng.normal(size=2)*3];mu=np.array([rng.uniform(.05,1.1)])
  out=solve_coupled_spatial_contacts(a,d,mu);ref=certify_spatial_contact_optimality(a,d,float(mu[0]));single.append(np.max(np.abs(out["impulses"]-ref["contact"]["impulse"])))
 for n in(2,4):
  for _ in range(80):
   _,a=blocks(rng,n);d=np.empty(3*n);d.reshape(n,3)[:,0]=rng.uniform(-1.5,1.5,n);d.reshape(n,3)[:,1:]=rng.normal(size=(n,2))*3;mu=rng.uniform(.05,1.1,n)
   out=solve_coupled_spatial_contacts(a,d,mu);ref=solve_independent_spatial_contacts(a,d,mu);block.append(np.max(np.abs(out["impulses"]-ref["impulses"])))
 for _ in range(140):
  n=2;a,_=blocks(rng,n);d=np.empty(6);d.reshape(n,3)[:,0]=rng.uniform(-1.5,1.5,n);d.reshape(n,3)[:,1:]=rng.normal(size=(n,2))*2.5;mu=rng.uniform(.08,1.,n)
  out=solve_coupled_spatial_contacts(a,d,mu,tolerance=1e-10);ref,_,_=jacobi_reference(a,d,mu);coupled.append(out);modes.update(out["modes"]);oracle_errors.append(np.inf if ref is None else np.max(np.abs(out["impulses"]-ref)));work.append(out["best_response_evaluations"]==n*(out["iterations"]+1))
  x=out["impulses"];w=out["contact_velocity"];disk=max(np.linalg.norm(x[3*i+1:3*i+3])-mu[i]*x[3*i] for i in range(n));comp=max(abs(x[3*i]*w[3*i]) for i in range(n));physical.append(max(max(0.,-x[0::3].min()),max(0.,-w[0::3].min()),max(0.,disk),comp,out["best_response_residual"],max(0.,out["objective"])))
 sep_a,_=blocks(rng,4);sep_d=np.array([-1.,2.,-3.,-.5,-4.,1.,-2.,7.,5.,-.2,-1.,3.]);sep=solve_coupled_spatial_contacts(sep_a,sep_d,np.full(4,.5))
 a,_=blocks(rng,3);d=rng.normal(size=9);d[0::3]+=1.;mu=rng.uniform(.1,.9,3);base=solve_coupled_spatial_contacts(a,d,mu,tolerance=1e-10)
 perm=np.array([2,0,1]);idx=np.concatenate([np.arange(3*i,3*i+3)for i in perm]);po=solve_coupled_spatial_contacts(a[np.ix_(idx,idx)],d[idx],mu[perm],tolerance=1e-10);un=np.empty(9);un[idx]=po["impulses"];perm_error=float(np.max(np.abs(un-base["impulses"])))
 q=np.zeros((9,9))
 for i,theta in enumerate((.3,-.7,1.1)):
  c,s=np.cos(theta),np.sin(theta);q[3*i:3*i+3,3*i:3*i+3]=np.array([[1,0,0],[0,c,-s],[0,s,c]])
 ro=solve_coupled_spatial_contacts(q@a@q.T,q@d,mu,tolerance=1e-10);rotation_error=float(np.max(np.abs(ro["impulses"]-q@base["impulses"])))
 scale_ok=True;scale_iterations={}
 for n in(2,4,8):
  aa,_=blocks(rng,n,.02);dd=rng.normal(size=3*n);dd[0::3]+=1.;mm=rng.uniform(.1,.8,n);oo=solve_coupled_spatial_contacts(aa,dd,mm,tolerance=1e-9,max_iterations=50000);scale_ok&=oo["status"].startswith("accepted");scale_iterations[str(n)]=oo["iterations"]
 budget=solve_coupled_spatial_contacts(a,d,mu,tolerance=1e-20,max_iterations=1);bad=a.copy();bad[0,1]=bad[1,0]=.05;replay=solve_coupled_spatial_contacts(a,d,mu,tolerance=1e-10)
 gates=[("single_contact_exactly_reduces_to_round246",max(single)<=2e-10),("block_diagonal_exactly_reduces_to_round247",max(block)<=2e-10),("global_separation_is_exact_zero",np.max(np.abs(sep["impulses"]))==0.),("independent_jacobi_fixed_point_agrees",max(oracle_errors)<=2e-7),("coupled_physical_and_fixed_point_residuals_hold",max(physical)<=2e-8),("mixed_coupled_regimes_are_observed",len(modes)>=3),("tangent_rotation_and_contact_permutation_equivariance",rotation_error<=2e-8 and perm_error<=2e-8),("deterministic_convergence_through_eight_contacts",scale_ok and np.array_equal(base["impulses"],replay["impulses"])),("best_response_work_accounting_is_exact",all(work)),("iteration_budget_abstains_without_state",budget["status"]=="abstained_iteration_budget" and budget["impulses"]is None),("invalid_and_unsupported_operators_refuse",reject(lambda:solve_coupled_spatial_contacts(bad,d,mu))and reject(lambda:solve_coupled_spatial_contacts(np.eye(3),np.ones(2),np.ones(1)))),("all_outputs_are_nongranting",all(not x["authority"]["execution_authorized"]and not x["authority"]["hardware_approved"]for x in coupled+[base,sep]))]
 evidence={"round":248,"title":"Coupled spatial multi-contact best responses","result":"PASS"if all(v for _,v in gates)else"FAIL","gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"coupled_population_cases":len(coupled),"maximum_contacts":8,"observed_modes":sorted(modes),"maximum_jacobi_agreement_error":float(max(oracle_errors)),"maximum_physical_residual":float(max(physical)),"rotation_error":rotation_error,"permutation_error":perm_error,"scale_iterations":scale_iterations,"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"Contact-wise best-response iteration satisfies preregistered coupled spatial Coulomb-contact gates through eight weakly coupled contacts." if all(v for _,v in gates) else "Only the passing gates are demonstrated; coupled spatial contact certification remains incomplete.","not_demonstrated":"Strong-coupling completeness, uniqueness, rolling/torsional friction, persistence, hardware, or execution authority."}}
 (ROOT/"data"/"round-248-coupled-spatial-multicontact.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if evidence["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
