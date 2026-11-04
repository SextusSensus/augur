"""Round 282 sealed non-enumerative contact-operator audit."""
import hashlib,json,sys,time
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.non_enumerative_contact_operator import solve_non_enumerative_contact_operator
from src.sealed_evaluation import canonical

def make(n,seed,coupling=.02):
 r=np.random.default_rng(seed);a=r.normal(scale=coupling,size=(3*n,3*n));wmat=a@a.T+np.eye(3*n);ann=wmat[:n,:n];ant=wmat[:n,n:];att=wmat[n:,n:];k=r.uniform(50,500,n);mu=r.uniform(.2,1.2,n);dt=.01;lam=np.zeros(n);e=np.zeros(2*n);trial=np.zeros(2*n);w=np.zeros(n);e0=r.normal(scale=.001,size=2*n);reg=[]
 for j in range(n):
  typ=j%3
  if typ==0:w[j]=r.uniform(.05,.5);trial[2*j:2*j+2]=r.normal(size=2);reg.append("inactive")
  else:
   lam[j]=r.uniform(.05,.8);radius=mu[j]*lam[j]/(dt*k[j]);z=r.normal(size=2);z/=np.linalg.norm(z)
   if typ==1:e[2*j:2*j+2]=.4*radius*z;trial[2*j:2*j+2]=e[2*j:2*j+2];reg.append("stick")
   else:e[2*j:2*j+2]=radius*z;trial[2*j:2*j+2]=(radius+r.uniform(.01,.1))*z;reg.append("slip")
 kk=np.repeat(k,2);un=w-ann@lam+dt*ant@(kk*e);ut=(trial-e0)/dt-ant.T@lam+dt*att@(kk*e)
 return (un,ut,ann,ant,att,e0,k,mu,dt),lam,e,reg

def permute(args,p):
 un,ut,ann,ant,att,e0,k,mu,dt=args;tp=np.ravel(np.column_stack((2*p,2*p+1)))
 return un[p],ut[tp],ann[np.ix_(p,p)],ant[np.ix_(p,tp)],att[np.ix_(tp,tp)],e0[tp],k[p],mu[p],dt

def main():
 sizes=(8,16,32,64);presented={n:0 for n in sizes};certified={n:0 for n in sizes};max_cert=0.;max_lam=0.;max_e=0.;times={n:[]for n in sizes};evals={n:[]for n in sizes};examples={}
 for n in sizes:
  for case in range(8):
   args,truth_lam,truth_e,truth_reg=make(n,28200+100*n+case);t=time.perf_counter();o=solve_non_enumerative_contact_operator(*args);times[n].append(time.perf_counter()-t);presented[n]+=1
   if o["normal_impulses"]is not None:
    certified[n]+=1;max_cert=max(max_cert,o["certificate_residual"]);max_lam=max(max_lam,float(np.max(np.abs(o["normal_impulses"]-truth_lam))));max_e=max(max_e,float(np.max(np.abs(o["elastic_coordinates"]-truth_e))));evals[n].append(o["nonlinear_evaluations"])
    if case==0:examples[n]=(args,o)
 # One independent random permutation per size.
 rng=np.random.default_rng(28299);perm_error=0.;perm_fail=0
 for n,(args,base) in examples.items():
  p=rng.permutation(n);po=solve_non_enumerative_contact_operator(*permute(args,p))
  if po["normal_impulses"]is None:perm_fail+=1;continue
  lam=np.empty(n);lam[p]=po["normal_impulses"];pe=np.empty(2*n)
  for new,old in enumerate(p):pe[2*old:2*old+2]=po["elastic_coordinates"][2*new:2*new+2]
  perm_error=max(perm_error,float(np.max(np.abs(lam-base["normal_impulses"]))),float(np.max(np.abs(pe-base["elastic_coordinates"]))))
 hard=solve_non_enumerative_contact_operator(*make(32,282999,.15)[0],max_nonlinear_evaluations=1);source_hash=hashlib.sha256((ROOT/"src"/"non_enumerative_contact_operator.py").read_bytes()).hexdigest();max_time=max(max(v)for v in times.values());nongrant=all(not o[1]["authority"]["execution_authorized"]for o in examples.values())and not hard["authority"]["execution_authorized"]
 gates=[("mixed_regime_populations_span_8_to_64_contacts",all(presented[n]==8 for n in sizes)),
        ("at_least_seven_of_eight_cases_certify_per_size",all(certified[n]>=7 for n in sizes)),
        ("direct_complementarity_and_radial_certificates_hold",max_cert<=2e-7),
        ("independently_constructed_solution_is_recovered",max_lam<=2e-5 and max_e<=2e-5),
        ("contact_permutation_equivariance_holds",perm_fail==0 and perm_error<=2e-6),
        ("solver_enumerates_zero_active_masks",all(o[1]["active_masks_enumerated"]==0 for o in examples.values())),
        ("unknown_dimension_scales_as_three_times_contacts",all(o[1]["unknown_dimension"]==3*n for n,o in examples.items())),
        ("bounded_empirical_runtime_reaches_64_contacts",max_time<=15.),
        ("hard_uncertified_case_abstains_without_state",hard["status"]=="abstained_operator_certificate"and hard["normal_impulses"]is None),
        ("implementation_is_hash_recorded_and_nongranting",len(source_hash)==64 and nongrant)]
 result="PASS"if all(v for _,v in gates)else"FAIL";out={"round":282,"title":"Non-enumerative contact operator","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"presented_by_contact_count":presented,"certified_by_contact_count":certified,"maximum_certificate_residual":float(max_cert),"maximum_normal_impulse_recovery_error":float(max_lam),"maximum_elastic_recovery_error":float(max_e),"permutation_error":float(perm_error),"maximum_case_runtime_seconds":float(max_time),"median_runtime_seconds_by_contacts":{str(n):float(np.median(times[n]))for n in sizes},"median_nonlinear_evaluations_by_contacts":{str(n):float(np.median(evals[n]))if evals[n]else None for n in sizes},"active_masks_enumerated":0,"hard_case_status":hard["status"],"operator_solver_sha256":source_hash,"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"A simultaneous 3n-dimensional Fischer-Burmeister/radial-return residual solves independently constructed mixed-regime SPD contact operators through 64 contacts without active-mask enumeration.","not_demonstrated":"Universal convergence, strong dense coupling, polynomial iteration complexity, rigid-body integration, real-time hardware performance, or authority."}}
 (ROOT/"data"/"round-282-non-enumerative-contact-operator.json").write_bytes(canonical(out));print(json.dumps(out,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
