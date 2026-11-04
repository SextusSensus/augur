"""Round 239 Neumann-certified demand/friction reachability Gauntlet."""
import itertools,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.active_set_multicontact import solve_active_set_multicontact
from src.contracts import ContractValidationError
from src.friction_perturbation_reachability import certify_friction_perturbation_box
from src.mode_local_reachability import certify_mode_local_demand_box
from src.sealed_evaluation import canonical
def reject(call):
 try:call();return False
 except(ContractValidationError,ValueError,TypeError):return True
def mechanism(rng,contacts):
 n=2*contacts;b=rng.normal(size=(n,n));return b.T@b+np.eye(n),rng.uniform(-1,1,n),rng.uniform(.15,.75,contacts)
def reflect_interval(interval,sign):return np.stack((np.minimum(interval[:,0]*sign,interval[:,1]*sign),np.maximum(interval[:,0]*sign,interval[:,1]*sign)),1)
def main():
 rng=np.random.default_rng(23901);target=120;interior_per=167;certified=[];attempts=0;slip_boxes=0
 while len(certified)<target and attempts<1000:
  attempts+=1;contacts=1+len(certified)%3;a,d0,mu0=mechanism(rng,contacts);dw=rng.uniform(1e-5,4e-4,len(d0));mw=np.minimum(rng.uniform(1e-6,2e-4,contacts),.5*mu0);di=np.stack((d0-dw,d0+dw),1);mui=np.stack((mu0-mw,mu0+mw),1);result=certify_friction_perturbation_box(a,di,mui)
  if result["status"]!="certified_friction_perturbation_box":continue
  certified.append((a,di,mui,result));slip_boxes+=any("slip"in m for m in result["selected_modes"])
 corner_contained=[];interior_contained=[];mode_agreement=[];point_errors=[];fixed_included=[];widening=[];corner_count=0
 for a,di,mui,result in certified:
  ok=True;mode_ok=True
  for values in itertools.product(*np.vstack((di,mui))):
   d=np.asarray(values[:len(di)]);mu=np.asarray(values[len(di):]);point=solve_active_set_multicontact(a,d,mu);x=point["impulses"];ok=ok and np.all(x>=result["impulse_hull"][:,0]-2e-9)and np.all(x<=result["impulse_hull"][:,1]+2e-9);mode_ok=mode_ok and point["selected_modes"]==result["selected_modes"];corner_count+=1
  corner_contained.append(ok);inner=True
  for _ in range(interior_per):
   d=rng.uniform(di[:,0],di[:,1]);mu=rng.uniform(mui[:,0],mui[:,1]);point=solve_active_set_multicontact(a,d,mu);x=point["impulses"];inner=inner and np.all(x>=result["impulse_hull"][:,0]-2e-9)and np.all(x<=result["impulse_hull"][:,1]+2e-9);mode_ok=mode_ok and point["selected_modes"]==result["selected_modes"]
  interior_contained.append(inner);mode_agreement.append(mode_ok);d0=di.mean(1);mu0=mui.mean(1);point=solve_active_set_multicontact(a,d0,mu0);zero=certify_friction_perturbation_box(a,np.stack((d0,d0),1),np.stack((mu0,mu0),1));point_errors.append(float(np.max(np.abs(zero["impulse_hull"]-point["impulses"][:,None]))))
  fixed=certify_mode_local_demand_box(a,di,mu0);fixed_included.append(fixed["status"]=="certified_mode_local_demand_box"and np.all(fixed["impulse_hull"][:,0]>=result["impulse_hull"][:,0]-2e-12)and np.all(fixed["impulse_hull"][:,1]<=result["impulse_hull"][:,1]+2e-12))
  dr=(di[:,1]-di[:,0])/2;mr=(mui[:,1]-mui[:,0])/2;wide=certify_friction_perturbation_box(a,np.stack((d0-2*dr,d0+2*dr),1),np.stack((np.maximum(0,mu0-2*mr),mu0+2*mr),1));widening.append(wide["status"]!="certified_friction_perturbation_box"or wide["perturbation_radius"]>=result["perturbation_radius"]-1e-15)
 a,di,mui,base=certified[-1];contacts=len(mui);sign=np.tile([1.,-1.],contacts);ref=certify_friction_perturbation_box(sign[:,None]*a*sign[None,:],reflect_interval(di,sign),mui);expected=reflect_interval(base["impulse_hull"],sign);reflection=float(np.max(np.abs(ref["impulse_hull"]-expected)));perm=rng.permutation(contacts);indices=np.ravel(np.column_stack((2*perm,2*perm+1)));ps=certify_friction_perturbation_box(a[np.ix_(indices,indices)],di[indices],mui[perm]);un=np.empty_like(ps["impulse_hull"]);un[indices]=ps["impulse_hull"];permutation=float(np.max(np.abs(un-base["impulse_hull"])))
 contraction=certify_friction_perturbation_box(np.eye(2),np.array([[1.,1.],[10.,10.]]),np.array([[0.,10.]]));boundary=certify_friction_perturbation_box(np.eye(2),np.array([[-.1,.1],[0.,0.]]),np.array([[.4,.6]]));replay=certify_friction_perturbation_box(a,di,mui);deterministic=np.array_equal(base["impulse_hull"],replay["impulse_hull"])and base["selected_modes"]==replay["selected_modes"]
 gates=[("friction_boxes_are_nonvacuously_certified_with_slip",len(certified)==target and attempts<=300 and slip_boxes>=35),("all_explicit_demand_friction_corners_are_contained",all(corner_contained)and corner_count>=10000),("more_than_twenty_thousand_interiors_are_contained",all(interior_contained)and len(certified)*interior_per>=20000),("certified_samples_preserve_the_selected_mode",all(mode_agreement)),("point_boxes_match_active_set_impulses",max(point_errors)<=2e-9),("fixed_friction_affine_hulls_are_included",all(fixed_included)),("uncertainty_widening_never_claims_a_smaller_radius",all(widening)),("reflection_and_contact_permutation_equivariance",ref["status"]==ps["status"]=="certified_friction_perturbation_box"and max(reflection,permutation)<=2e-8),("contraction_and_mode_boundary_fail_closed",contraction["status"]=="abstained_contraction"and contraction["impulse_hull"]is None and boundary["status"]=="abstained_mode_boundary"and boundary["impulse_hull"]is None),("invalid_inputs_replay_and_nongranting_hold",reject(lambda:certify_friction_perturbation_box(np.zeros((2,2)),np.zeros((2,2)),np.zeros((1,2))))and deterministic and all(not x[3]["authority"]["execution_authorized"]and not x[3]["authority"]["hardware_approved"]for x in certified))]
 evidence={"round":239,"title":"Friction-perturbation reachability","result":"PASS"if all(v for _,v in gates)else"FAIL","gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"certified_boxes":len(certified),"generation_attempts":attempts,"slip_mode_boxes":int(slip_boxes),"explicit_corner_states":corner_count,"interior_samples":len(certified)*interior_per,"maximum_point_error":max(point_errors),"maximum_contraction_factor":max(x[3]["contraction_factor"]for x in certified),"maximum_perturbation_radius":max(x[3]["perturbation_radius"]for x in certified),"minimum_mode_margin":min(x[3]["minimum_mode_margin"]for x in certified),"reflection_error":reflection,"permutation_error":permutation,"continuous_demand_certified":True,"continuous_friction_certified":True,"continuous_operator_certified":False,"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"A structured Neumann perturbation bound conservatively certifies simultaneous continuous demand and friction uncertainty inside fixed coupled Coulomb modes through three contacts.","not_demonstrated":"Exact component extrema, operator uncertainty, mode-crossing boxes, persistent feedback, real-time operation, hardware, or execution authority."}}
 (ROOT/"data"/"round-239-friction-perturbation-reachability.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if evidence["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
