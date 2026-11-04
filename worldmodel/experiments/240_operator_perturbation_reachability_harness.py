"""Round 240 operator/demand/friction perturbation reachability Gauntlet."""
import itertools,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.active_set_multicontact import solve_active_set_multicontact
from src.contracts import ContractValidationError
from src.friction_perturbation_reachability import certify_friction_perturbation_box
from src.operator_perturbation_reachability import certify_operator_perturbation_box
from src.sealed_evaluation import canonical
def reject(call):
 try:call();return False
 except(ContractValidationError,ValueError,TypeError):return True
def mechanism(rng,contacts):
 n=2*contacts;b=rng.normal(size=(n,n));a=b.T@b+1.5*np.eye(n);raw=rng.uniform(1e-7,4e-5,(n,n));ar=(raw+raw.T)/2;ai=np.stack((a-ar,a+ar),2);d=rng.uniform(-1,1,n);dw=rng.uniform(1e-6,2e-4,n);di=np.stack((d-dw,d+dw),1);mu=rng.uniform(.15,.75,contacts);mw=rng.uniform(1e-7,8e-5,contacts);mui=np.stack((mu-mw,mu+mw),1);return ai,di,mui
def sample_operator(rng,ai):
 n=len(ai);z=np.zeros((n,n))
 for i in range(n):
  for j in range(i,n):z[i,j]=z[j,i]=rng.uniform(ai[i,j,0],ai[i,j,1])
 return z
def transform_operator_intervals(ai,sign):
 out=np.empty_like(ai)
 for i in range(len(ai)):
  for j in range(len(ai)):
   vals=ai[i,j]*sign[i]*sign[j];out[i,j]=[min(vals),max(vals)]
 return out
def transform_interval(x,sign):return np.stack((np.minimum(x[:,0]*sign,x[:,1]*sign),np.maximum(x[:,0]*sign,x[:,1]*sign)),1)
def main():
 rng=np.random.default_rng(24001);target=90;interior_per=223;certified=[];attempts=0;slip_boxes=0
 while len(certified)<target and attempts<500:
  attempts+=1;ai,di,mui=mechanism(rng,1+len(certified)%3);result=certify_operator_perturbation_box(ai,di,mui)
  if result["status"]!="certified_operator_perturbation_box":continue
  certified.append((ai,di,mui,result));slip_boxes+=any("slip"in x for x in result["selected_modes"])
 explicit=0;corner_ok=[];sample_ok=[];mode_ok=[];spd_ok=[];point_errors=[];prior_included=[];widening=[]
 for ai,di,mui,result in certified:
  n=len(ai);ok=True;mok=True
  if n==2:
   unique=[(0,0),(0,1),(1,1)]
   for bits in itertools.product((0,1),repeat=6):
    a=np.empty((2,2));
    for k,(i,j) in enumerate(unique):a[i,j]=a[j,i]=ai[i,j,bits[k]]
    d=np.array([di[i,bits[3+i]]for i in range(2)]);mu=np.array([mui[0,bits[5]]]);point=solve_active_set_multicontact(a,d,mu);x=point["impulses"];ok=ok and np.all(x>=result["impulse_hull"][:,0]-2e-9)and np.all(x<=result["impulse_hull"][:,1]+2e-9);mok=mok and point["selected_modes"]==result["selected_modes"];explicit+=1
  corner_ok.append(ok);inner=True;all_spd=True
  for _ in range(interior_per):
   a=sample_operator(rng,ai);d=rng.uniform(di[:,0],di[:,1]);mu=rng.uniform(mui[:,0],mui[:,1]);all_spd=all_spd and np.min(np.linalg.eigvalsh(a))>0;point=solve_active_set_multicontact(a,d,mu);x=point["impulses"];inner=inner and np.all(x>=result["impulse_hull"][:,0]-2e-9)and np.all(x<=result["impulse_hull"][:,1]+2e-9);mok=mok and point["selected_modes"]==result["selected_modes"]
  sample_ok.append(inner);mode_ok.append(mok);spd_ok.append(all_spd);a0=ai.mean(2);d0=di.mean(1);mu0=mui.mean(1);point=solve_active_set_multicontact(a0,d0,mu0);zero=certify_operator_perturbation_box(np.stack((a0,a0),2),np.stack((d0,d0),1),np.stack((mu0,mu0),1));point_errors.append(float(np.max(np.abs(zero["impulse_hull"]-point["impulses"][:,None]))));prior=certify_friction_perturbation_box(a0,di,mui);prior_included.append(prior["status"]=="certified_friction_perturbation_box"and np.all(prior["impulse_hull"][:,0]>=result["impulse_hull"][:,0]-2e-12)and np.all(prior["impulse_hull"][:,1]<=result["impulse_hull"][:,1]+2e-12))
  ar=(ai[:,:,1]-ai[:,:,0])/2;dr=(di[:,1]-di[:,0])/2;mr=(mui[:,1]-mui[:,0])/2;wide=certify_operator_perturbation_box(np.stack((a0-2*ar,a0+2*ar),2),np.stack((d0-2*dr,d0+2*dr),1),np.stack((np.maximum(0,mu0-2*mr),mu0+2*mr),1));widening.append(wide["status"]!="certified_operator_perturbation_box"or wide["perturbation_radius"]>=result["perturbation_radius"]-1e-15)
 ai,di,mui,base=certified[-1];contacts=len(mui);sign=np.tile([1.,-1.],contacts);ref=certify_operator_perturbation_box(transform_operator_intervals(ai,sign),transform_interval(di,sign),mui);expected=transform_interval(base["impulse_hull"],sign);reflection=float(np.max(np.abs(ref["impulse_hull"]-expected)));perm=rng.permutation(contacts);indices=np.ravel(np.column_stack((2*perm,2*perm+1)));ps=certify_operator_perturbation_box(ai[np.ix_(indices,indices,[0,1])],di[indices],mui[perm]);un=np.empty_like(ps["impulse_hull"]);un[indices]=ps["impulse_hull"];permutation=float(np.max(np.abs(un-base["impulse_hull"])))
 spd_fail=certify_operator_perturbation_box(np.stack((np.eye(2)-np.ones((2,2)),np.eye(2)+np.ones((2,2))),2),np.array([[1.,1.],[0.,0.]]),np.array([[.5,.5]]));a0=10*np.eye(2);ar=4.9*np.ones((2,2));contract=certify_operator_perturbation_box(np.stack((a0-ar,a0+ar),2),np.array([[1.,1.],[10.,10.]]),np.array([[.5,.5]]));boundary=certify_operator_perturbation_box(np.stack((np.eye(2),np.eye(2)),2),np.array([[-.1,.1],[0.,0.]]),np.array([[.4,.6]]));replay=certify_operator_perturbation_box(ai,di,mui);deterministic=np.array_equal(base["impulse_hull"],replay["impulse_hull"])
 zero_operator=certify_operator_perturbation_box(np.zeros((2,2,2)),np.zeros((2,2)),np.zeros((1,2)));nongranting=all(not x[3]["authority"]["execution_authorized"]and not x[3]["authority"]["hardware_approved"]for x in certified)
 gates=[("operator_boxes_are_nonvacuously_certified_with_slip",len(certified)==target and attempts<=200 and slip_boxes>=25),("all_one_contact_joint_corners_are_contained",all(corner_ok)and explicit>=1900),("more_than_twenty_thousand_multicontact_samples_are_contained",all(sample_ok)and target*interior_per>=20000),("all_sampled_operators_are_spd_and_modes_are_preserved",all(spd_ok)and all(mode_ok)),("point_boxes_match_active_set_impulses",max(point_errors)<=2e-9),("zero_operator_radius_contains_round239_hulls",all(prior_included)),("uncertainty_widening_never_claims_smaller_radius",all(widening)),("reflection_and_contact_permutation_equivariance",ref["status"]==ps["status"]=="certified_operator_perturbation_box"and max(reflection,permutation)<=2e-8),("spd_contraction_and_mode_boundary_fail_closed",spd_fail["status"]=="abstained_spd_margin"and contract["status"]=="abstained_contraction"and boundary["status"]=="abstained_mode_boundary"and all(x["impulse_hull"]is None for x in(spd_fail,contract,boundary))),("invalid_inputs_replay_and_nongranting_hold",reject(lambda:certify_operator_perturbation_box(np.zeros((2,2,2)),np.zeros((2,2)),np.zeros((1,2))))and deterministic and nongranting)]
 evidence={"round":240,"title":"Operator-perturbation reachability","result":"PASS"if all(v for _,v in gates)else"FAIL","gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"certified_boxes":len(certified),"generation_attempts":attempts,"slip_mode_boxes":int(slip_boxes),"explicit_one_contact_corners":explicit,"interior_samples":target*interior_per,"maximum_point_error":max(point_errors),"maximum_operator_norm_bound":max(x[3]["operator_norm_bound"]for x in certified),"minimum_operator_spd_margin":min(x[3]["operator_spd_margin"]for x in certified),"maximum_contraction_factor":max(x[3]["contraction_factor"]for x in certified),"maximum_perturbation_radius":max(x[3]["perturbation_radius"]for x in certified),"minimum_mode_margin":min(x[3]["minimum_mode_margin"]for x in certified),"reflection_error":reflection,"permutation_error":permutation,"zero_operator_status":zero_operator["status"],"replay_deterministic":bool(deterministic),"all_certificates_nongranting":bool(nongranting),"continuous_operator_certified":True,"continuous_demand_certified":True,"continuous_friction_certified":True,"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"Elementwise symmetric SPD operator boxes, demand boxes, and friction boxes are conservatively enclosed inside fixed coupled Coulomb modes through three contacts.","not_demonstrated":"Physical parameter correlation, mode crossings, persistent feedback, real-time operation, hardware, or execution authority."}}
 (ROOT/"data"/"round-240-operator-perturbation-reachability.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if evidence["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
