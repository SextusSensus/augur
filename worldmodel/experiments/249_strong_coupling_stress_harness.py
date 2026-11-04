"""Round 249 strong-coupling convergence and uniqueness stress audit."""
import json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.conditional_spatial_kkt import certify_spatial_contact_optimality
from src.coupled_spatial_multicontact import solve_coupled_spatial_contacts
from src.sealed_evaluation import canonical

def system(rng,n,rho):
 d0=np.zeros((3*n,3*n))
 for i in range(n):
  b=rng.normal(size=(2,2));d0[3*i,3*i]=rng.uniform(.6,2.4);d0[3*i+1:3*i+3,3*i+1:3*i+3]=b.T@b+.6*np.eye(2)
 k=np.zeros_like(d0)
 for i in range(n):
  for j in range(i+1,n):k[3*i:3*i+3,3*j:3*j+3]=rng.normal(size=(3,3));k[3*j:3*j+3,3*i:3*i+3]=k[3*i:3*i+3,3*j:3*j+3].T
 norm=np.max(np.abs(np.linalg.eigvalsh(k)));k/=norm
 l=np.linalg.cholesky(d0);a=l@(np.eye(3*n)+rho*k)@l.T
 demand=rng.normal(size=3*n)*2.;demand[0::3]+=rng.uniform(-.5,1.5,n);mu=rng.uniform(.08,1.2,n)
 return a,demand,mu

def jacobi(a,d,mu,tol=2e-10,budget=30000,omega=.45):
 n=len(mu);x=np.zeros(3*n)
 for iteration in range(budget):
  p=np.empty_like(x)
  for i in range(n):
   sl=slice(3*i,3*i+3);eff=d[sl]-(a[sl]@x-a[sl,sl]@x[sl]);p[sl]=certify_spatial_contact_optimality(a[sl,sl],eff,mu[i])["contact"]["impulse"]
  new=(1-omega)*x+omega*p
  if np.max(np.abs(new-x))<=tol:x=new;break
  x=new
 else:return None
 return x

def physical_residual(out,mu):
 x=out["impulses"];w=out["contact_velocity"];n=len(mu)
 disk=max(np.linalg.norm(x[3*i+1:3*i+3])-mu[i]*x[3*i] for i in range(n))
 comp=max(abs(x[3*i]*w[3*i]) for i in range(n))
 return max(max(0.,-float(x[0::3].min())),max(0.,-float(w[0::3].min())),max(0.,disk),comp,out["best_response_residual"],max(0.,out["objective"]))

def main():
 rng=np.random.default_rng(24901);levels=(.05,.25,.5,.75,.9);cells={};spd_ok=True;weak_complete=True;all_complete=True;multi_errors=[];order_errors=[];jacobi_errors=[];residuals=[];replay_ok=True;outputs=[];example=None
 for n in(2,4):
  for rho in levels:
   accepted=0;abstained=0;cell_iterations=[]
   for case in range(40):
    a,d,mu=system(rng,n,rho);spd_ok&=np.linalg.eigvalsh(a).min()>0 and all(np.max(np.abs(a[3*i,3*i+1:3*i+3]))<=1e-12 for i in range(n))
    base=solve_coupled_spatial_contacts(a,d,mu,tolerance=1e-9,max_iterations=20000);outputs.append(base)
    if base["impulses"] is None:
     abstained+=1;all_complete=False
     if rho==.05:weak_complete=False
     if example is None:example={"kind":"base_abstention","contacts":n,"rho":rho,"case":case,"residual":base["best_response_residual"]}
     continue
    accepted+=1;cell_iterations.append(base["iterations"]);residuals.append(physical_residual(base,mu));x=base["impulses"]
    starts=[rng.normal(size=3*n)*s for s in(.1,1.,10.)]
    for initial in starts:
     alt=solve_coupled_spatial_contacts(a,d,mu,tolerance=1e-9,max_iterations=20000,initial=initial);outputs.append(alt)
     if alt["impulses"] is None:all_complete=False
     else:multi_errors.append(float(np.max(np.abs(alt["impulses"]-x))))
    perm=np.arange(n-1,-1,-1);idx=np.concatenate([np.arange(3*i,3*i+3)for i in perm]);rev=solve_coupled_spatial_contacts(a[np.ix_(idx,idx)],d[idx],mu[perm],tolerance=1e-9,max_iterations=20000);outputs.append(rev)
    if rev["impulses"] is None:all_complete=False
    else:
     un=np.empty_like(x);un[idx]=rev["impulses"];order_errors.append(float(np.max(np.abs(un-x))))
    ref=jacobi(a,d,mu)
    if ref is not None:jacobi_errors.append(float(np.max(np.abs(ref-x))))
    replay=solve_coupled_spatial_contacts(a,d,mu,tolerance=1e-9,max_iterations=20000);replay_ok&=replay["impulses"] is not None and np.array_equal(replay["impulses"],x)
   cells[f"n{n}_rho{rho:.2f}"]={"cases":40,"accepted":accepted,"abstained":abstained,"maximum_iterations":max(cell_iterations)if cell_iterations else None}
 budget_a,budget_d,budget_mu=system(rng,4,.9);budget=solve_coupled_spatial_contacts(budget_a,budget_d,budget_mu,tolerance=1e-30,max_iterations=1)
 multi_max=max(multi_errors)if multi_errors else 0.;order_max=max(order_errors)if order_errors else 0.;jacobi_max=max(jacobi_errors)if jacobi_errors else 0.;physical_max=max(residuals)if residuals else 0.
 gates=[("all_operators_are_spd_with_supported_local_blocks",spd_ok),("weak_coupling_baseline_converges_completely",weak_complete),("all_tested_spd_strong_coupling_systems_converge",all_complete),("deterministic_multistart_uniqueness",len(multi_errors)>0 and multi_max<=1e-7),("contact_order_reaches_same_fixed_point",len(order_errors)>0 and order_max<=1e-7),("independent_jacobi_agrees_when_converged",len(jacobi_errors)>0 and jacobi_max<=1e-7),("accepted_physical_residuals_hold",len(residuals)>0 and physical_max<=2e-7),("exact_replays_are_deterministic",replay_ok),("iteration_exhaustion_exposes_no_impulse",budget["status"]=="abstained_iteration_budget"and budget["impulses"]is None),("all_outputs_are_nongranting",all(not o["authority"]["execution_authorized"]and not o["authority"]["hardware_approved"]for o in outputs+[budget]))]
 result="PASS"if all(v for _,v in gates)else"FAIL";evidence={"round":249,"title":"Strong-coupling spatial contact stress audit","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"population_cases":400,"cells":cells,"maximum_multistart_error":multi_max,"maximum_contact_order_error":order_max,"maximum_jacobi_error":jacobi_max,"maximum_physical_residual":physical_max,"first_failure":example,"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"The passing gates map the tested strong-coupling behavior without broadening authority.","not_demonstrated":"A universal convergence or uniqueness theorem, rolling/torsional friction, persistence, hardware, or execution authority."}}
 (ROOT/"data"/"round-249-strong-coupling-stress.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
