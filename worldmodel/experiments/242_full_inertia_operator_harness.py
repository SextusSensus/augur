"""Round 242 full articulated-inertia operator Gauntlet."""
import itertools,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.active_set_multicontact import solve_active_set_multicontact
from src.contracts import ContractValidationError
from src.full_inertia_operator_bounds import certify_full_inertia_contact_box,derive_full_inertia_operator_intervals
from src.physical_operator_bounds import derive_effective_operator_intervals
from src.sealed_evaluation import canonical
def reject(call):
 try:call();return False
 except(ContractValidationError,ValueError,TypeError):return True
def make_case(rng,contacts,dofs=None):
 n=2*contacts;dofs=n+1 if dofs is None else dofs;j=rng.normal(size=(n,dofs));jr=rng.uniform(1e-9,5e-7,(n,dofs));ji=np.stack((j-jr,j+jr),2);z=rng.normal(size=(dofs,dofs));h=z.T@z+2*np.eye(dofs);raw=rng.uniform(1e-9,8e-7,(dofs,dofs));hr=(raw+raw.T)/2;hi=np.stack((h-hr,h+hr),2);ci=np.array([2-5e-7,2+5e-7]);d=rng.uniform(-1,1,n);dr=rng.uniform(1e-9,1e-5,n);di=np.stack((d-dr,d+dr),1);mu=rng.uniform(.15,.75,contacts);mr=rng.uniform(1e-9,5e-7,contacts);mui=np.stack((mu-mr,mu+mr),1);return ji,hi,ci,di,mui
def point_operator(j,h,c):return j@np.linalg.inv(h)@j.T+c*np.eye(len(j))
def sample_symmetric(rng,interval):
 n=len(interval);x=np.zeros((n,n))
 for i in range(n):
  for j in range(i,n):x[i,j]=x[j,i]=rng.uniform(interval[i,j,0],interval[i,j,1])
 return x
def inside(x,interval,tol=1e-11):return bool(np.all(x>=interval[:,:,0]-tol)and np.all(x<=interval[:,:,1]+tol))
def row_transform(ji,sign):
 out=np.empty_like(ji)
 for i,s in enumerate(sign):out[i]=np.stack((np.minimum(ji[i,:,0]*s,ji[i,:,1]*s),np.maximum(ji[i,:,0]*s,ji[i,:,1]*s)),1)
 return out
def operator_transform(ai,sign):
 out=np.empty_like(ai)
 for i in range(len(ai)):
  for j in range(len(ai)):
   x=ai[i,j]*sign[i]*sign[j];out[i,j]=[min(x),max(x)]
 return out
def main():
 rng=np.random.default_rng(24201);target=90;interior_per=223;cases=[];attempts=0;slip=0
 while len(cases)<target and attempts<400:
  attempts+=1;case=make_case(rng,1+len(cases)%3);cert=certify_full_inertia_contact_box(*case)
  if cert["status"]!="certified_full_inertia_contact_box":continue
  cases.append((*case,cert));slip+=any("slip"in x for x in cert["reachability"]["selected_modes"])
 inv_ok=[];operator_ok=[];impulse_ok=[];spd_ok=[];mode_ok=[];point_inv=[];point_op=[];widen=[];diagonal=[]
 for ji,hi,ci,di,mui,cert in cases:
  derived=cert["derived_operator"];iok=True;aok=True;xok=True;sok=True;mok=True
  for _ in range(interior_per):
   j=rng.uniform(ji[:,:,0],ji[:,:,1]);h=sample_symmetric(rng,hi);c=rng.uniform(*ci);d=rng.uniform(di[:,0],di[:,1]);mu=rng.uniform(mui[:,0],mui[:,1]);inv=np.linalg.inv(h);a=point_operator(j,h,c);iok=iok and inside(inv,derived["inverse_inertia_intervals"]);aok=aok and inside(a,derived["operator_intervals"]);sok=sok and np.min(np.linalg.eigvalsh(h))>0 and np.min(np.linalg.eigvalsh(a))>0;point=solve_active_set_multicontact(a,d,mu);x=point["impulses"];xok=xok and np.all(x>=cert["impulse_hull"][:,0]-2e-9)and np.all(x<=cert["impulse_hull"][:,1]+2e-9);mok=mok and point["selected_modes"]==cert["reachability"]["selected_modes"]
  inv_ok.append(iok);operator_ok.append(aok);impulse_ok.append(xok);spd_ok.append(sok);mode_ok.append(mok);j0=ji.mean(2);h0=hi.mean(2);c0=ci.mean();zero=derive_full_inertia_operator_intervals(np.stack((j0,j0),2),np.stack((h0,h0),2),np.array([c0,c0]));point_inv.append(float(np.max(np.abs(zero["inverse_inertia_intervals"]-np.linalg.inv(h0)[:,:,None]))));point_op.append(float(np.max(np.abs(zero["operator_intervals"]-point_operator(j0,h0,c0)[:,:,None]))));jr=(ji[:,:,1]-ji[:,:,0])/2;hr=(hi[:,:,1]-hi[:,:,0])/2;cr=(ci[1]-ci[0])/2;wide=derive_full_inertia_operator_intervals(np.stack((j0-2*jr,j0+2*jr),2),np.stack((h0-2*hr,h0+2*hr),2),np.array([c0-2*cr,c0+2*cr]));widen.append(wide["status"]!="derived_full_inertia_operator_intervals"or np.all(wide["operator_intervals"][:,:,1]-wide["operator_intervals"][:,:,0]>=derived["operator_intervals"][:,:,1]-derived["operator_intervals"][:,:,0]-1e-13))
  hd=np.zeros_like(hi)
  for k in range(len(hi)):hd[k,k]=hi[k,k]
  full_diag=derive_full_inertia_operator_intervals(ji,hd,ci);diag=derive_effective_operator_intervals(ji,np.stack((np.diag(hi[:,:,0]),np.diag(hi[:,:,1])),1),ci);diagonal.append(np.all(diag["operator_intervals"][:,:,0]>=full_diag["operator_intervals"][:,:,0]-1e-12)and np.all(diag["operator_intervals"][:,:,1]<=full_diag["operator_intervals"][:,:,1]+1e-12))
 explicit=0;corner_inv=[];corner_operator=[];corner_impulse=[]
 for _ in range(10):
  ji,hi,ci,di,mui=make_case(rng,1,dofs=2);cert=certify_full_inertia_contact_box(ji,hi,ci,di,mui);derived=cert["derived_operator"];ok_i=True;ok_a=True;ok_x=True
  for bits in itertools.product((0,1),repeat=11):
   j=np.array([[ji[i,k,bits[2*i+k]]for k in range(2)]for i in range(2)]);h=np.empty((2,2));unique=((0,0),(0,1),(1,1))
   for k,(i,l) in enumerate(unique):h[i,l]=h[l,i]=hi[i,l,bits[4+k]]
   c=ci[bits[7]];d=np.array([di[k,bits[8+k]]for k in range(2)]);mu=np.array([mui[0,bits[10]]]);inv=np.linalg.inv(h);a=point_operator(j,h,c);ok_i=ok_i and inside(inv,derived["inverse_inertia_intervals"]);ok_a=ok_a and inside(a,derived["operator_intervals"]);x=solve_active_set_multicontact(a,d,mu)["impulses"];ok_x=ok_x and np.all(x>=cert["impulse_hull"][:,0]-2e-9)and np.all(x<=cert["impulse_hull"][:,1]+2e-9);explicit+=1
  corner_inv.append(ok_i);corner_operator.append(ok_a);corner_impulse.append(ok_x)
 ji,hi,ci,di,mui,base=cases[-1];sign=np.tile([1.,-1.],len(mui));ref=derive_full_inertia_operator_intervals(row_transform(ji,sign),hi,ci);expected=operator_transform(base["derived_operator"]["operator_intervals"],sign);reflection=float(np.max(np.abs(ref["operator_intervals"]-expected)));perm=rng.permutation(len(sign));pr=derive_full_inertia_operator_intervals(ji[perm],hi,ci);un=np.empty_like(pr["operator_intervals"]);un[np.ix_(perm,perm,[0,1])]=pr["operator_intervals"];contact_perm=float(np.max(np.abs(un-base["derived_operator"]["operator_intervals"])));dp=rng.permutation(ji.shape[1]);dof=derive_full_inertia_operator_intervals(ji[:,dp],hi[np.ix_(dp,dp,[0,1])],ci);dof_error=float(np.max(np.abs(dof["operator_intervals"]-base["derived_operator"]["operator_intervals"])))
 spd_hi=np.stack((np.eye(2)-np.ones((2,2)),np.eye(2)+np.ones((2,2))),2);spd_fail=derive_full_inertia_operator_intervals(np.zeros((2,2,2)),spd_hi,np.array([1.,1.]));h0=10*np.eye(2);hr=4.9*np.ones((2,2));contract=derive_full_inertia_operator_intervals(np.zeros((2,2,2)),np.stack((h0-hr,h0+hr),2),np.array([1.,1.]));bad=hi.copy();bad[0,1,0]+=1;malformed=reject(lambda:derive_full_inertia_operator_intervals(ji,bad,ci));replay=derive_full_inertia_operator_intervals(ji,hi,ci);deterministic=np.array_equal(replay["operator_intervals"],base["derived_operator"]["operator_intervals"])
 gates=[("full_inertia_boxes_certify_nonvacuously_with_slip",len(cases)==target and attempts<=180 and slip>=25),("all_explicit_full_physical_corners_are_contained",explicit>=20000 and all(corner_inv)and all(corner_operator)and all(corner_impulse)),("more_than_twenty_thousand_full_inertia_samples_are_contained",target*interior_per>=20000 and all(inv_ok)and all(operator_ok)and all(impulse_ok)),("sampled_inertias_operators_and_modes_are_physical",all(spd_ok)and all(mode_ok)),("point_inverse_and_operator_are_exact",max(point_inv+point_op)<=2e-9),("diagonal_reduction_contains_round241_operator_bounds",all(diagonal)),("widening_never_narrows_derived_operator",all(widen)),("reflection_contact_and_dof_permutation_equivariance",max(reflection,contact_perm,dof_error)<=2e-8),("spd_contraction_and_malformed_inputs_fail_closed",spd_fail["status"]=="abstained_inertia_spd"and contract["status"]=="abstained_inverse_contraction"and spd_fail["operator_intervals"]is None and contract["operator_intervals"]is None and malformed),("provenance_replay_and_outputs_are_nongranting",deterministic and replay["provenance"]["formula"]=="A=J H^-1 J^T + C I"and all(not x[-1]["authority"]["execution_authorized"]and not x[-1]["authority"]["hardware_approved"]for x in cases))]
 evidence={"round":242,"title":"Full articulated-inertia operator","result":"PASS"if all(v for _,v in gates)else"FAIL","gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"certified_boxes":len(cases),"generation_attempts":attempts,"slip_mode_boxes":int(slip),"explicit_physical_corners":explicit,"interior_physical_samples":target*interior_per,"maximum_point_inverse_error":max(point_inv),"maximum_point_operator_error":max(point_op),"maximum_inertia_contraction":max(x[-1]["derived_operator"]["provenance"]["inverse_contraction_factor"]for x in cases),"minimum_inertia_spd_margin":min(x[-1]["derived_operator"]["provenance"]["inertia_spd_margin"]for x in cases),"reflection_error":reflection,"contact_permutation_error":contact_perm,"dof_permutation_error":dof_error,"full_articulated_inertia_certified":True,"pose_derived_jacobian_certified":False,"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"Full symmetric SPD articulated-inertia boxes receive entrywise inverse bounds and compose with Jacobian/contact reachability through three contacts.","not_demonstrated":"Physical parameter correlations, pose-derived Jacobians, mode crossings, real-time operation, hardware, or execution authority."}}
 (ROOT/"data"/"round-242-full-inertia-operator.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if evidence["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
