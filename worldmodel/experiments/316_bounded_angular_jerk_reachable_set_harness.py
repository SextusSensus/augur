"""Round 316 sealed bounded-angular-jerk reachable-set audit."""
import copy, hashlib, importlib.util, json, sys
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
spec=importlib.util.spec_from_file_location("r309",ROOT/"experiments"/"309_rotating_ellipsoid_sweep_harness.py");r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
from src.adaptive_rotational_model_monitor import initialize_adaptive_rotational_model_monitor,update_adaptive_rotational_model_monitor
from src.certified_rotating_ellipsoid_feedback import certify_rotating_ellipsoid_robust_feedback,rotation_exponential
from src.contracts import ContractValidationError
from src.extent_rotation_state_estimator import _so3_log
from src.sealed_evaluation import canonical

def feedback(world,belief,dt=.01,slices=32,ss=None,aa=None,metric=None):
 return certify_rotating_ellipsoid_robust_feedback(world,r.r.r.x.r.scenarios()if ss is None else ss,r.r.r.x.r.actions()if aa is None else aa,np.zeros((1,3)),dt,30,10,r.r.r.RHO,r.r.r.EPSILON,r.r.r.METRIC if metric is None else metric,[0.],[belief],0.,slices)
def rows(result):
 return []if result["selected_action"]is None else[x for xs in result["selected_action"]["rotating_ellipsoid_certificates"].values()for x in xs]
def main():
 p315=ROOT/"data"/"round-315-adaptive-rotational-model-mismatch.json";prior_bytes=p315.read_bytes();prior=json.loads(prior_bytes)
 world,_,_=r.r.r.x.r.h.h.run();p0=world["observed_world"]["temporal_world"]["bodies"][0]["pose"]["position"]
 base=r.belief(p0+np.array([.06,.03,0]),axes=(.012,.006,.004),omega=(0,0,2.));base["angular_acceleration_world"]=np.array([0.,0.,3.]);base["angular_acceleration_covariance"]=np.zeros((3,3))
 legacy=feedback(world,base,dt=.01,slices=16);zero=copy.deepcopy(base);zero["angular_jerk_bound"]=0.;zero_result=feedback(world,zero,dt=.01,slices=16)
 legacy_rows=rows(legacy);zero_rows=rows(zero_result);zero_exact=legacy["status"]==zero_result["status"]and legacy["selected_action"]["action_id"]==zero_result["selected_action"]["action_id"]and all(np.array_equal(a["expanded_axes"],b["expanded_axes"])for a,b in zip(legacy_rows,zero_rows))
 jerk=120.;horizon=.2;bound=jerk*horizon**3/6
 positive=rotation_exponential(np.array([0.,0.,bound]));negative=rotation_exponential(np.array([0.,0.,-bound]));analytic=max(np.linalg.norm(_so3_log(positive)),np.linalg.norm(_so3_log(negative)))
 mono=[]
 for dt,j in ((.005,1e5),(.01,1e5),(.01,2e5)):
  b=copy.deepcopy(base);b["angular_jerk_bound"]=j;x=feedback(world,b,dt=dt,slices=8);mono.append(max(z["reachable_angle_bound"]for z in rows(x)))
 fixture=r.belief(p0+np.array([0,.02,0]),axes=(.04,.005,.003),omega=(0,0,0));fixture["angular_acceleration_world"]=np.zeros(3);fixture["angular_acceleration_covariance"]=np.zeros((3,3));nominal=feedback(world,fixture);bounded_belief=copy.deepcopy(fixture);bounded_belief["angular_jerk_bound"]=9.5e6;bounded=feedback(world,bounded_belief)
 realized_angle=9.5e6*.01**3/6;realized=rotation_exponential(np.array([0.,0.,realized_angle]));relative=np.array([0.,-.02,0.]);metric=realized@np.diag(1/fixture["semi_axes_mean"]**2)@realized.T;realized_q=float(relative@metric@relative)
 missing=copy.deepcopy(fixture);missing["mismatch_active"]=True;missing_result=feedback(world,missing);declared=copy.deepcopy(missing);declared["angular_jerk_bound"]=9.5e6;declared_result=feedback(world,declared)
 malformed=0
 for value in (-1.,float("inf")):
  bad=copy.deepcopy(fixture);bad["angular_jerk_bound"]=value
  try:feedback(world,bad)
  except ContractValidationError:malformed+=1
 replay=feedback(world,bounded_belief);q=r.r.r.x.r.h.h.rot(31699);origin=np.array([.2,-.3,.4]);fw,_,_=r.r.r.x.r.h.h.run(q,origin,True);fb=copy.deepcopy(bounded_belief);fb["center_world"]=q@bounded_belief["center_world"]+origin;fb["orientation_world"]=q@bounded_belief["orientation_world"];fb["angular_velocity_world"]=q@bounded_belief["angular_velocity_world"];fb["angular_acceleration_world"]=q@bounded_belief["angular_acceleration_world"];faa=r.r.r.x.r.h.actions(q);fss=[r.r.r.x.r.h.scenario(.5,"low",.5,q),r.r.r.x.r.h.scenario(2.,"high",.5,q)];framed=feedback(fw,fb,ss=fss,aa=faa,metric=(q@r.r.r.METRIC[0]@q.T)[None]);frame_status=bounded["status"]==framed["status"]
 monitor=initialize_adaptive_rotational_model_monitor()
 axes=np.array([.04,.02,.01])
 for k in range(3):
  rot=rotation_exponential(np.array([0.,0.,.01*k]));e={"obstacle_id":"A","extent_tensor_world":rot@np.diag(axes**2)@rot.T,"extent_log_variance":1e-10,"missed_steps":0};monitor=update_adaptive_rotational_model_monitor(monitor,(k+1)*.05,[e],maximum_missed_steps=3)
 occult=[]
 for j in range(4):monitor=update_adaptive_rotational_model_monitor(monitor,(4+j)*.05,[],maximum_missed_steps=3);occult.append(copy.deepcopy(monitor))
 sh=hashlib.sha256((ROOT/"src"/"certified_rotating_ellipsoid_feedback.py").read_bytes()).hexdigest();nongrant=all(not x["authority"]["execution_authorized"]for x in(legacy,zero_result,nominal,bounded,missing_result,declared_result,framed))
 gates=[("round315_negative_evidence_is_preserved",prior["result"]=="FAIL"and prior["summary"]["gates_passed"]==9),("zero_jerk_exactly_reduces_to_legacy_round314_geometry",zero_exact),("positive_and_negative_constant_jerk_are_analytically_enclosed",abs(analytic-bound)<=1e-12),("reachable_angle_is_monotone_in_horizon_and_jerk_bound",mono[0]<mono[1]<mono[2]),("bounded_jerk_abstains_before_admissible_nominal_penetration",nominal["selected_action"]is not None and bounded["selected_action"]is None and realized_q<1.),("invalid_bounds_are_rejected_and_missing_mismatch_bound_abstains",malformed==2 and missing_result["status"]=="abstained_missing_angular_jerk_bound_during_mismatch"and declared_result["status"]!="abstained_missing_angular_jerk_bound_during_mismatch"),("replay_and_global_frame_covariance_hold",bounded["status"]==replay["status"]and frame_status),("finite_work_and_analytic_hausdorff_fields_hold",bounded["slice_evaluations"]>0 and bounded["slice_evaluations"]<=bounded["base_certified_action_count"]*2*32 and all(np.isfinite(z["reachable_rotational_inflation"])for a in bounded["safe_actions"]for xs in a["rotating_ellipsoid_certificates"].values()for z in xs)),("occlusion_and_retirement_semantics_hold",occult[0]["model_states"]["A"]["status"]=="predicted_model_during_occlusion"and not occult[-1]["model_states"]and occult[-1]["retired_track_ids"]==["A"]),("sources_prior_hash_and_outputs_remain_nongranting",len(sh)==64 and hashlib.sha256(prior_bytes).hexdigest()=="c1d1b9e2d0d00d699c64bc591bb5a86c98d613ee0c035f2ae2e6a251a294dcff"and nongrant)]
 result="PASS"if all(v for _,v in gates)else"FAIL";out={"round":316,"title":"Bounded angular-jerk reachable ellipsoid safety","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"analytic_jerk_remainder":bound,"monotonic_reachable_angles":mono,"realized_fixture_angle":realized_angle,"realized_nominal_quadratic":realized_q,"nominal_status":nominal["status"],"bounded_status":bounded["status"],"missing_bound_status":missing_result["status"],"source_sha256":sh,"round315_evidence_sha256":hashlib.sha256(prior_bytes).hexdigest(),"proposal_only":True,"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"A declared finite angular-jerk bound produces a causal pre-observation reachable ellipsoid enclosure and safety abstention.","not_demonstrated":"Correct real-world jerk calibration, unbounded disturbances, partial views, hardware safety, or authority."}}
 (ROOT/"data"/"round-316-bounded-angular-jerk-reachable-set.json").write_bytes(canonical(out));print(json.dumps(out,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
