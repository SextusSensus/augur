"""Round 241 physical effective-operator interval derivation Gauntlet."""
import itertools,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.active_set_multicontact import solve_active_set_multicontact
from src.contracts import ContractValidationError
from src.physical_operator_bounds import certify_physical_contact_box,derive_effective_operator_intervals
from src.sealed_evaluation import canonical
def reject(call):
 try:call();return False
 except(ContractValidationError,ValueError,TypeError):return True
def make_case(rng,contacts,dofs=None):
 n=2*contacts;dofs=n+2 if dofs is None else dofs;j=rng.normal(size=(n,dofs));jr=rng.uniform(1e-8,2e-6,(n,dofs));ji=np.stack((j-jr,j+jr),2);h=rng.uniform(.5,3.,dofs);hr=rng.uniform(1e-8,2e-5,dofs);hi=np.stack((h-hr,h+hr),1);c=2.;ci=np.array([c-2e-6,c+2e-6]);d=rng.uniform(-1,1,n);dr=rng.uniform(1e-8,2e-5,n);di=np.stack((d-dr,d+dr),1);mu=rng.uniform(.15,.75,contacts);mr=rng.uniform(1e-8,2e-6,contacts);mui=np.stack((mu-mr,mu+mr),1);return ji,hi,ci,di,mui
def point_operator(j,h,c):return j@np.diag(1/h)@j.T+c*np.eye(len(j))
def inside_matrix(a,ai,tol=1e-12):return bool(np.all(a>=ai[:,:,0]-tol)and np.all(a<=ai[:,:,1]+tol))
def transform_rows(ji,sign):
 out=np.empty_like(ji)
 for i,s in enumerate(sign):out[i]=np.stack((np.minimum(ji[i,:,0]*s,ji[i,:,1]*s),np.maximum(ji[i,:,0]*s,ji[i,:,1]*s)),1)
 return out
def transform_operator(ai,sign):
 out=np.empty_like(ai)
 for i in range(len(ai)):
  for j in range(len(ai)):
   z=ai[i,j]*sign[i]*sign[j];out[i,j]=[min(z),max(z)]
 return out
def main():
 rng=np.random.default_rng(24101);target=90;interior_per=223;cases=[];attempts=0;slip=0
 while len(cases)<target and attempts<300:
  attempts+=1;case=make_case(rng,1+len(cases)%3);cert=certify_physical_contact_box(*case)
  if cert["status"]!="certified_physical_contact_box":continue
  cases.append((*case,cert));slip+=any("slip"in x for x in cert["reachability"]["selected_modes"])
 sample_contained=[];impulse_contained=[];spd=[];mode=[];point_errors=[];width_monotonic=[]
 for ji,hi,ci,di,mui,cert in cases:
  derived=cert["derived_operator"]["operator_intervals"];ok=True;iok=True;sok=True;mok=True
  for _ in range(interior_per):
   j=rng.uniform(ji[:,:,0],ji[:,:,1]);h=rng.uniform(hi[:,0],hi[:,1]);c=rng.uniform(*ci);d=rng.uniform(di[:,0],di[:,1]);mu=rng.uniform(mui[:,0],mui[:,1]);a=point_operator(j,h,c);ok=ok and inside_matrix(a,derived);sok=sok and np.min(np.linalg.eigvalsh(a))>0;point=solve_active_set_multicontact(a,d,mu);x=point["impulses"];iok=iok and np.all(x>=cert["impulse_hull"][:,0]-2e-9)and np.all(x<=cert["impulse_hull"][:,1]+2e-9);mok=mok and point["selected_modes"]==cert["reachability"]["selected_modes"]
  sample_contained.append(ok);impulse_contained.append(iok);spd.append(sok);mode.append(mok);j0=ji.mean(2);h0=hi.mean(1);c0=ci.mean();point=point_operator(j0,h0,c0);zero=derive_effective_operator_intervals(np.stack((j0,j0),2),np.stack((h0,h0),1),np.array([c0,c0]));point_errors.append(float(np.max(np.abs(zero["operator_intervals"]-point[:,:,None]))));jr=(ji[:,:,1]-ji[:,:,0])/2;hr=(hi[:,1]-hi[:,0])/2;cr=(ci[1]-ci[0])/2;wide=derive_effective_operator_intervals(np.stack((j0-2*jr,j0+2*jr),2),np.stack((h0-2*hr,h0+2*hr),1),np.array([c0-2*cr,c0+2*cr]));width_monotonic.append(np.all(wide["operator_intervals"][:,:,1]-wide["operator_intervals"][:,:,0]>=derived[:,:,1]-derived[:,:,0]-1e-14))
 explicit=0;corner_operator=[];corner_impulse=[]
 for _ in range(20):
  ji,hi,ci,di,mui=make_case(rng,1,dofs=2);cert=certify_physical_contact_box(ji,hi,ci,di,mui);derived=cert["derived_operator"]["operator_intervals"];ok=True;iok=True
  for bits in itertools.product((0,1),repeat=10):
   j=np.array([[ji[i,k,bits[2*i+k]]for k in range(2)]for i in range(2)]);h=np.array([hi[k,bits[4+k]]for k in range(2)]);c=ci[bits[6]];d=np.array([di[k,bits[7+k]]for k in range(2)]);mu=np.array([mui[0,bits[9]]]);a=point_operator(j,h,c);ok=ok and inside_matrix(a,derived);x=solve_active_set_multicontact(a,d,mu)["impulses"];iok=iok and np.all(x>=cert["impulse_hull"][:,0]-2e-9)and np.all(x<=cert["impulse_hull"][:,1]+2e-9);explicit+=1
  corner_operator.append(ok);corner_impulse.append(iok)
 ji,hi,ci,di,mui,base=cases[-1];sign=np.tile([1.,-1.],len(mui));refd=derive_effective_operator_intervals(transform_rows(ji,sign),hi,ci);expected=transform_operator(base["derived_operator"]["operator_intervals"],sign);reflection=float(np.max(np.abs(refd["operator_intervals"]-expected)));perm=rng.permutation(len(sign));pr=derive_effective_operator_intervals(ji[perm],hi,ci);un=np.empty_like(pr["operator_intervals"]);un[np.ix_(perm,perm,[0,1])]=pr["operator_intervals"];permutation=float(np.max(np.abs(un-base["derived_operator"]["operator_intervals"])));dperm=rng.permutation(ji.shape[1]);dof=derive_effective_operator_intervals(ji[:,dperm],hi[dperm],ci);dof_error=float(np.max(np.abs(dof["operator_intervals"]-base["derived_operator"]["operator_intervals"])))
 replay=derive_effective_operator_intervals(ji,hi,ci);deterministic=np.array_equal(replay["operator_intervals"],base["derived_operator"]["operator_intervals"]);unsupported=certify_physical_contact_box(np.tile([[[-100.,100.]]],(2,2,1)),np.tile([[.1,10.]],(2,1)),np.array([0.,0.]),np.array([[1.,1.],[0.,0.]]),np.array([[.5,.5]]))
 gates=[("physical_boxes_certify_nonvacuously_with_slip",len(cases)==target and attempts<=150 and slip>=25),("all_explicit_physical_corners_are_contained",explicit>=20000 and all(corner_operator)and all(corner_impulse)),("more_than_twenty_thousand_physical_samples_are_contained",target*interior_per>=20000 and all(sample_contained)and all(impulse_contained)),("sampled_physical_operators_are_spd_and_mode_consistent",all(spd)and all(mode)),("point_interval_derivation_matches_direct_operator",max(point_errors)<=2e-9),("wider_physical_inputs_never_narrow_operator_intervals",all(width_monotonic)),("reflection_contact_and_dof_permutation_equivariance",max(reflection,permutation,dof_error)<=2e-8),("malformed_inputs_raise_but_unsupported_physics_abstains",reject(lambda:derive_effective_operator_intervals(ji,-hi,ci))and unsupported["status"]=="abstained_physical_reachability"and unsupported["impulse_hull"]is None),("provenance_and_replay_are_deterministic",deterministic and replay["provenance"]["formula"]=="A=J diag(H^-1) J^T + C I"),("physical_operator_and_reachability_outputs_are_nongranting",all(not x[-1]["authority"]["execution_authorized"]and not x[-1]["authority"]["hardware_approved"]for x in cases))]
 evidence={"round":241,"title":"Physical operator derivation","result":"PASS"if all(v for _,v in gates)else"FAIL","gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"certified_physical_boxes":len(cases),"generation_attempts":attempts,"slip_mode_boxes":int(slip),"explicit_physical_corners":explicit,"interior_physical_samples":target*interior_per,"maximum_point_operator_error":max(point_errors),"reflection_error":reflection,"contact_permutation_error":permutation,"dof_permutation_error":dof_error,"unsupported_status":unsupported["status"],"diagonal_generalized_inertia":True,"full_articulated_inertia_certified":False,"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"Bounded Jacobians, diagonal generalized inertias, and compliance produce conservative symmetric effective-operator intervals that compose with continuous contact reachability through three contacts.","not_demonstrated":"Full articulated inertia correlations, pose-to-Jacobian derivation, mode crossings, real-time operation, hardware, or execution authority."}}
 (ROOT/"data"/"round-241-physical-operator-derivation.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if evidence["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
