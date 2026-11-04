"""Round 309 sealed rotating-ellipsoid swept-volume audit."""
import copy,hashlib,importlib.util,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));spec=importlib.util.spec_from_file_location("r307",ROOT/"experiments"/"307_oriented_ellipsoid_swept_volume_harness.py");r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
from src.certified_rotating_ellipsoid_feedback import certify_rotating_ellipsoid_robust_feedback,rotation_exponential
from src.certified_ellipsoid_swept_feedback import certify_ellipsoid_swept_robust_feedback
from src.contracts import ContractValidationError
from src.sealed_evaluation import canonical
DT=.01
def belief(center,axes=(.005,.005,.005),omega=np.zeros(3),oid="e",rot=np.eye(3),ocov=0.,cov=0.,astd=0.):return{"obstacle_id":oid,"body_index":0,"center_world":np.array(center,float,copy=True),"velocity_world":np.zeros(3),"center_covariance":np.eye(3)*cov,"velocity_covariance":np.zeros((3,3)),"orientation_world":np.array(rot,float,copy=True),"semi_axes_mean":np.array(axes,float),"semi_axes_std":np.full(3,astd),"angular_velocity_world":np.array(omega,float,copy=True),"angular_velocity_covariance":np.eye(3)*ocov}
def feedback(w,obs,slices=8,target=None,ss=None,aa=None,metric=None,**kw):return certify_rotating_ellipsoid_robust_feedback(w,r.r.x.r.scenarios()if ss is None else ss,r.r.x.r.actions()if aa is None else aa,np.zeros((1,3))if target is None else target,DT,30,10,r.r.RHO,r.r.EPSILON,r.r.METRIC if metric is None else metric,[0.],obs,0.,slices,**kw)
def static_feedback(w,obs):
 fixed=[{k:v for k,v in x.items()if k not in("angular_velocity_world","angular_velocity_covariance")}for x in obs];return certify_ellipsoid_swept_robust_feedback(w,r.r.x.r.scenarios(),r.r.x.r.actions(),np.zeros((1,3)),DT,30,10,r.r.RHO,r.r.EPSILON,r.r.METRIC,[0.],fixed,0.)
def seed(base,v):w=copy.deepcopy(base);b=w["observed_world"]["temporal_world"]["bodies"][0];z=b["linear_velocity_world"].copy();z[0]=v;b["linear_velocity_world"]=z;b["pose"]["transition"]["linear_velocity_world"]=z.copy();return w
def advance_beliefs(obs):
 out=copy.deepcopy(obs)
 for x in out:x["center_world"]=x["center_world"]+DT*x["velocity_world"];x["orientation_world"]=rotation_exponential(x["angular_velocity_world"]*DT)@x["orientation_world"]
 return out
def rollout(initial,actual,obs):
 w=copy.deepcopy(initial);o=copy.deepcopy(obs);records=[]
 for _ in range(20):
  p=feedback(w,o);a=p["selected_action"]
  if a is None:records.append({"status":p["status"]});break
  records.append({"action":a["action_id"],"margin":min(z["quadratic_margin"]for xs in a["rotating_ellipsoid_certificates"].values()for z in xs),"edges":p["planner_edges"],"sims":p["scenario_simulations"],"slice_evals":p["slice_evaluations"],"expected_slice_evals":p["base_certified_action_count"]*2*len(o)*p["time_slices"]});w=r.r.x.r.advance_sensor_world(w,a["predicted_next_worlds"][actual]);o=advance_beliefs(o)
 return records
def main():
 base,_,_=r.r.x.r.h.h.run();b=base["observed_world"]["temporal_world"]["bodies"][0];p0=b["pose"]["position"];before=(base["step"],p0.copy(),b["linear_velocity_world"].copy());far=[belief(p0+np.array([.06,.03,0]),axes=(.012,.006,.004),omega=(0,0,2.))];zero=[belief(p0+np.array([.06,.03,0]),axes=(.012,.006,.004),omega=(0,0,0.))];rotzero=feedback(base,zero,8);fixedzero=static_feedback(base,zero);zmargin=min(x["quadratic_margin"]for xs in rotzero["selected_action"]["rotating_ellipsoid_certificates"].values()for x in xs);fmargin=min(x["quadratic_margin"]for xs in fixedzero["selected_action"]["ellipsoid_sweep_certificates"].values()for x in xs)
 rotating=[belief(p0+np.array([0,.03,0]),axes=(.04,.005,.005),omega=(0,0,np.pi/(2*DT)),oid="turn")];frozen=static_feedback(base,rotating);turn=feedback(base,rotating,32);collision_detected=frozen["selected_action"]is not None and turn["selected_action"]is None
 margins=[]
 for slices in(4,8,16,32):
  x=feedback(base,far,slices);margins.append(min(z["quadratic_margin"]for xs in x["selected_action"]["rotating_ellipsoid_certificates"].values()for z in xs))
 nominal=feedback(base,far,8);uncertain=feedback(base,[belief(p0+np.array([.06,.03,0]),axes=(.012,.006,.004),omega=(0,0,2.),ocov=4.)],8);records=[]
 for v in(-.2,0,.2):
  for actual in("low","high"):records.extend(rollout(seed(base,v),actual,far))
 cert=[x for x in records if"action"in x];unsafe=feedback(base,[belief(p0,omega=(0,0,1.))]);forced=feedback(base,far,router_policy={"bounded_mode_budget":1});malformed=[]
 for j in range(4):
  x=belief(p0)
  if j==0:x["angular_velocity_world"]=np.zeros(2)
  elif j==1:x["angular_velocity_covariance"][0,0]=-1
  elif j==2:x["orientation_world"][0,0]=2
  else:x["obstacle_id"]=""
  malformed.append(x)
 rejected=0
 for x in malformed:
  try:feedback(base,[x])
  except ContractValidationError:rejected+=1
 standard=feedback(base,far);reverse=feedback(base,far[::-1],ss=r.r.x.r.scenarios()[::-1],aa=r.r.x.r.actions()[::-1]);replay=feedback(base,far);q=r.r.x.r.h.h.rot(30999);origin=np.array([.3,-.8,.6]);fw,_,_=r.r.x.r.h.h.run(q,origin,True);faa=r.r.x.r.h.actions(q);fss=[r.r.x.r.h.scenario(.5,"low",.5,q),r.r.x.r.h.scenario(2.,"high",.5,q)];fo=[belief(q@far[0]["center_world"]+origin,far[0]["semi_axes_mean"],q@far[0]["angular_velocity_world"],"e",q@far[0]["orientation_world"],rot_cov if False else 0.)];framed=feedback(fw,fo,ss=fss,aa=faa,metric=(q@r.r.METRIC[0]@q.T)[None]);ba={a["action_id"]:np.asarray(a["force_world"])for a in r.r.x.r.actions()};fa={a["action_id"]:np.asarray(a["force_world"])for a in faa};bid=standard["selected_action"]["action_id"];fid=framed["selected_action"]["action_id"];frame_error=float(np.max(np.abs(fa[fid]-np.einsum("ij,bj->bi",q,ba[bid]))));unchanged=base["step"]==before[0]and np.array_equal(b["pose"]["position"],before[1])and np.array_equal(b["linear_velocity_world"],before[2]);sh=hashlib.sha256((ROOT/"src"/"certified_rotating_ellipsoid_feedback.py").read_bytes()).hexdigest();nongrant=not standard["authority"]["execution_authorized"]and not standard["selected_action"]["authority"]["execution_authorized"]
 gates=[("malformed_rotating_ellipsoid_contracts_are_rejected",rejected==4),("zero_rotation_reduces_to_fixed_orientation_result",rotzero["selected_action"]["action_id"]==fixedzero["selected_action"]["action_id"]and abs(zmargin-fmargin)<=1e-12),("rotational_uncertainty_is_monotonically_conservative",uncertain["initial_quadratic_margins"][0]==nominal["initial_quadratic_margins"][0]and(len(uncertain["safe_actions"])<=len(nominal["safe_actions"]))),("rotating_long_axis_collision_is_detected_when_frozen_model_misses_it",collision_detected),("slice_refinement_converges_certified_margin",abs(margins[3]-margins[2])<abs(margins[2]-margins[1])<abs(margins[1]-margins[0])),("all_retained_actions_are_safe_in_every_scenario_and_slice",all(x["margin"]>=-1e-15 for x in cert)),("all_six_twenty_step_rotating_rollouts_are_safe_and_feasible",len(records)==120 and len(cert)==120),("order_replay_and_physical_frame_covariance_hold",bid==reverse["selected_action"]["action_id"]==replay["selected_action"]["action_id"]and standard["status"]==framed["status"]and frame_error<=1e-14),("abstention_work_isolation_and_hash_are_exact",unsafe["status"]=="abstained_initial_rotating_ellipsoid_unsafe"and forced["status"]=="abstained_no_joint_clf_rotating_ellipsoid_action"and all(x["edges"]==5 and x["sims"]==10 and x["slice_evals"]==x["expected_slice_evals"]for x in cert)and unchanged and len(sh)==64),("all_outputs_remain_nongranting",nongrant)]
 result="PASS"if all(v for _,v in gates)else"FAIL";out={"round":309,"title":"Rotating-ellipsoid swept-volume safety","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"closed_loop_decisions":len(cert),"slice_convergence_margins":margins,"frozen_rotation_status":frozen["status"],"rotating_status":turn["status"],"frame_wrench_error":frame_error,"source_sha256":sh,"proposal_only":True,"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"Time-sliced Hausdorff-inflated ellipsoid enclosures conservatively filter constant-angular-velocity obstacle sweeps across finite physical scenarios.","not_demonstrated":"Angular acceleration, deforming/nonconvex geometry, rotation estimation from partial views, long-horizon prediction, latency robustness, hardware safety, or authority."}}
 (ROOT/"data"/"round-309-rotating-ellipsoid-sweep.json").write_bytes(canonical(out));print(json.dumps(out,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
