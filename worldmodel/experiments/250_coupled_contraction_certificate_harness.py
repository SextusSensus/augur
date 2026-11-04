"""Round 250 coupled-contact contraction-certificate Gauntlet."""
import json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.conditional_spatial_kkt import certify_spatial_contact_optimality
from src.contracts import ContractValidationError
from src.coupled_contraction_certificate import certify_coupled_contact_contraction
from src.coupled_spatial_multicontact import solve_coupled_spatial_contacts
from src.sealed_evaluation import canonical

def reject(call):
 try:call();return False
 except(ContractValidationError,ValueError,TypeError):return True

def local(rng,n):
 a=np.zeros((3*n,3*n))
 for i in range(n):
  b=rng.normal(size=(2,2));a[3*i,3*i]=rng.uniform(.7,2.5);a[3*i+1:3*i+3,3*i+1:3*i+3]=b.T@b+.7*np.eye(2)
 return a

def coupled(rng,n,target):
 base=local(rng,n);raw=np.zeros_like(base)
 for i in range(n):
  for j in range(i+1,n):raw[3*i:3*i+3,3*j:3*j+3]=rng.normal(size=(3,3));raw[3*j:3*j+3,3*i:3*i+3]=raw[3*i:3*i+3,3*j:3*j+3].T
 mu=rng.uniform(.05,.9,n);unit=certify_coupled_contact_contraction(base+1e-8*raw,mu)["contraction_factor_bound"]/1e-8;scale=target/unit
 while np.linalg.eigvalsh(base+scale*raw).min()<=.2:scale*=.7
 return base+scale*raw,mu

def jacobi(a,d,mu,tol=2e-11,budget=30000,omega=.55):
 n=len(mu);x=np.zeros(3*n)
 for _ in range(budget):
  p=np.empty_like(x)
  for i in range(n):
   sl=slice(3*i,3*i+3);eff=d[sl]-(a[sl]@x-a[sl,sl]@x[sl]);p[sl]=certify_spatial_contact_optimality(a[sl,sl],eff,mu[i])["contact"]["impulse"]
  new=(1-omega)*x+omega*p
  if np.max(np.abs(new-x))<=tol:return new
  x=new
 return None

def main():
 rng=np.random.default_rng(25001);block_q=[];scale_errors=[];local_slack=[];accepted=[];multi=[];jacobi_errors=[];margins=[];replay=True;refusals=[]
 for n in(1,2,4,8):
  a=local(rng,n);mu=rng.uniform(.1,1.,n);block_q.append(certify_coupled_contact_contraction(a,mu)["contraction_factor_bound"])
 for _ in range(100):
  h=local(rng,1);mu=float(rng.uniform(.05,1.));cert=certify_coupled_contact_contraction(h,np.array([mu]));l=cert["local_lipschitz_bounds"][0]
  for _ in range(100):
   e1=rng.normal(size=3)*4;e2=e1+rng.normal(size=3)*rng.uniform(1e-5,2.);x1=certify_spatial_contact_optimality(h,e1,mu)["contact"]["impulse"];x2=certify_spatial_contact_optimality(h,e2,mu)["contact"]["impulse"];den=np.linalg.norm(e2-e1);local_slack.append(l-np.linalg.norm(x2-x1)/den)
 for n in(2,4):
  for target in(.1,.4,.7,.9):
   for _ in range(25):
    a,mu=coupled(rng,n,target);cert=certify_coupled_contact_contraction(a,mu);accepted.append(cert);margins.append(cert["certificate_margin"]);c=rng.uniform(.1,10.);scaled=certify_coupled_contact_contraction(c*a,mu);scale_errors.append(abs(cert["contraction_factor_bound"]-scaled["contraction_factor_bound"]));d=rng.normal(size=3*n)*2.;d[0::3]+=1.
    base=solve_coupled_spatial_contacts(a,d,mu,tolerance=1e-10);alt=solve_coupled_spatial_contacts(a,d,mu,tolerance=1e-10,initial=rng.normal(size=3*n)*10);multi.append(np.max(np.abs(base["impulses"]-alt["impulses"])));ref=jacobi(a,d,mu);jacobi_errors.append(np.inf if ref is None else np.max(np.abs(base["impulses"]-ref)));again=certify_coupled_contact_contraction(a,mu);replay&=np.array_equal(cert["comparison_gains"],again["comparison_gains"])
 for _ in range(80):
  a,mu=coupled(rng,4,2.);cert=certify_coupled_contact_contraction(a,mu);refusals.append(not cert["certified"]and cert["fixed_point"]is None and cert["claim_on_failure"]=="none")
 bad=np.eye(6);bad[0,1]=bad[1,0]=.1
 gates=[("block_diagonal_is_exactly_certified_with_zero_gain",max(block_q)==0.),("contact_operator_scaling_invariance",max(scale_errors)<=2e-12),("local_lipschitz_bound_dominates_finite_differences",min(local_slack)>=-2e-10),("all_preregistered_contractive_operators_are_certified",len(accepted)==200 and all(x["certified"]for x in accepted)),("certified_population_converges_uniquely_from_multiple_starts",max(multi)<=1e-7),("certified_gauss_seidel_agrees_with_independent_jacobi",max(jacobi_errors)<=1e-7),("noncontractive_comparison_refuses_without_divergence_claim",len(refusals)==80 and all(refusals)),("malformed_and_unsupported_operators_refuse",reject(lambda:certify_coupled_contact_contraction(np.eye(3),np.ones(2)))and reject(lambda:certify_coupled_contact_contraction(bad,np.ones(2)))),("certificate_replay_and_provenance_are_exact",replay and all(x["schema_version"]=="worldmodel-coupled-contraction/1.0"for x in accepted)),("all_certificates_are_nongranting",all(not x["authority"]["execution_authorized"]and not x["authority"]["hardware_approved"]for x in accepted))]
 result="PASS"if all(v for _,v in gates)else"FAIL";evidence={"round":250,"title":"Coupled-contact contraction certificate","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"certified_population":len(accepted),"uncertified_population":len(refusals),"finite_difference_pairs":len(local_slack),"minimum_lipschitz_slack":float(min(local_slack)),"maximum_scaling_error":float(max(scale_errors)),"minimum_certificate_margin":float(min(margins)),"maximum_multistart_error":float(max(multi)),"maximum_jacobi_error":float(max(jacobi_errors)),"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"A computable sufficient block-contraction certificate proves unique globally convergent fixed points for its accepted operator population.","not_demonstrated":"Necessity, certification of every stable operator, arbitrary local normal-tangent coupling, hardware, or execution authority."}}
 (ROOT/"data"/"round-250-coupled-contraction-certificate.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
