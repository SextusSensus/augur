"""Round 238 exact mode-local continuous demand reachability Gauntlet."""
import itertools,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.active_set_multicontact import solve_active_set_multicontact
from src.contracts import ContractValidationError
from src.mode_local_reachability import certify_mode_local_demand_box
from src.sealed_evaluation import canonical
def reject(call):
 try:call();return False
 except(ContractValidationError,ValueError,TypeError):return True
def mechanism(rng,contacts):
 n=2*contacts;b=rng.normal(size=(n,n));return b.T@b+np.eye(n),rng.uniform(-1,1,n),rng.uniform(.1,.8,contacts)
def interval_reflect(di,sign):return np.stack((np.minimum(di[:,0]*sign,di[:,1]*sign),np.maximum(di[:,0]*sign,di[:,1]*sign)),1)
def main():
 rng=np.random.default_rng(23801);boxes=200;certified=[];corner_errors=[];interior_contained=[];point_errors=[];scaling=[];attempts=0
 while len(certified)<boxes and attempts<500:
  attempts+=1;contacts=1+len(certified)%3;a,center,mu=mechanism(rng,contacts);width=rng.uniform(1e-5,2e-3,len(center));di=np.stack((center-width,center+width),1);result=certify_mode_local_demand_box(a,di,mu)
  if result["status"]!="certified_mode_local_demand_box":continue
  certified.append((a,di,mu,result));corners=[]
  for d in itertools.product(*di):corners.append(solve_active_set_multicontact(a,np.asarray(d),mu)["impulses"])
  corners=np.asarray(corners);exact=np.stack((corners.min(0),corners.max(0)),1);corner_errors.append(float(np.max(np.abs(exact-result["impulse_hull"]))))
  ok=True
  for _ in range(100):
   d=rng.uniform(di[:,0],di[:,1]);x=solve_active_set_multicontact(a,d,mu)["impulses"];ok=ok and np.all(x>=result["impulse_hull"][:,0]-2e-10)and np.all(x<=result["impulse_hull"][:,1]+2e-10)
  interior_contained.append(ok);point=certify_mode_local_demand_box(a,np.stack((center,center),1),mu);px=solve_active_set_multicontact(a,center,mu)["impulses"];point_errors.append(float(np.max(np.abs(point["impulse_hull"]-px[:,None]))))
  double=np.stack((center-2*width,center+2*width),1);doubled=certify_mode_local_demand_box(a,double,mu)
  if doubled["status"]=="certified_mode_local_demand_box":scaling.append(float(np.max(np.abs((doubled["impulse_hull"][:,1]-doubled["impulse_hull"][:,0])-2*(result["impulse_hull"][:,1]-result["impulse_hull"][:,0])))))
 a,di,mu,base=certified[-1];contacts=len(mu);sign=np.tile([1.,-1.],contacts);ref=certify_mode_local_demand_box(sign[:,None]*a*sign[None,:],interval_reflect(di,sign),mu);expected=interval_reflect(base["impulse_hull"],sign);reflection=float(np.max(np.abs(ref["impulse_hull"]-expected)));perm=rng.permutation(contacts);indices=np.ravel(np.column_stack((2*perm,2*perm+1)));ps=certify_mode_local_demand_box(a[np.ix_(indices,indices)],di[indices],mu[perm]);un=np.empty_like(ps["impulse_hull"]);un[indices]=ps["impulse_hull"];permutation=float(np.max(np.abs(un-base["impulse_hull"])))
 boundary=certify_mode_local_demand_box(np.eye(2),np.array([[-.1,.1],[0.,0.]]),np.array([.5]));replay=certify_mode_local_demand_box(a,di,mu);deterministic=np.array_equal(base["impulse_hull"],replay["impulse_hull"])and base["selected_modes"]==replay["selected_modes"]
 gates=[("continuous_demand_boxes_are_nonvacuously_certified",len(certified)==boxes and attempts<=300),("all_explicit_corners_match_affine_component_extrema",max(corner_errors)<=2e-9),("twenty_thousand_interior_demands_are_contained",len(interior_contained)==boxes and all(interior_contained)),("zero_width_boxes_match_active_set_points",max(point_errors)<=2e-9),("hull_width_scales_linearly_inside_same_mode",len(scaling)>=150 and max(scaling)<=2e-9),("tangent_reflection_and_contact_permutation_equivariance",ref["status"]==ps["status"]=="certified_mode_local_demand_box"and max(reflection,permutation)<=2e-8),("mode_boundary_boxes_abstain_without_hull",boundary["status"]=="abstained_mode_boundary"and boundary["impulse_hull"]is None),("friction_uncertainty_and_invalid_inputs_refuse",reject(lambda:certify_mode_local_demand_box(a,di,np.stack((mu,mu),1)))and reject(lambda:certify_mode_local_demand_box(np.zeros((2,2)),np.zeros((2,2)),np.ones(1)))),("certificate_replay_is_deterministic",deterministic),("continuous_certificates_are_demand_only_and_nongranting",all(x[3]["continuous_demand_certified"]and not x[3]["authority"]["execution_authorized"]and not x[3]["authority"]["hardware_approved"]for x in certified))]
 evidence={"round":238,"title":"Mode-local continuous reachability","result":"PASS"if all(v for _,v in gates)else"FAIL","gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"certified_boxes":len(certified),"generation_attempts":attempts,"contacts_supported":[1,2,3],"explicit_corner_states":sum(2**len(x[1])for x in certified),"interior_samples":len(certified)*100,"maximum_corner_extrema_error":max(corner_errors),"maximum_point_error":max(point_errors),"paired_scaling_boxes":len(scaling),"maximum_scaling_error":max(scaling),"reflection_error":reflection,"permutation_error":permutation,"minimum_certified_mode_margin":min(x[3]["minimum_mode_margin"]for x in certified),"continuous_demand_certified":True,"continuous_friction_certified":False,"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"Within a whole-box certified fixed Coulomb mode, coupled impulses and contact velocities are affine in continuous demand, yielding exact component reachable hulls through three contacts.","not_demonstrated":"Friction or operator uncertainty, mode-crossing boxes, persistent feedback, real-time operation, hardware, or execution authority."}}
 (ROOT/"data"/"round-238-mode-local-continuous-reachability.json").write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2,sort_keys=True));return 0 if evidence["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
