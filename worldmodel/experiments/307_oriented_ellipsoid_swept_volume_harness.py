"""Round 307 sealed oriented-ellipsoid swept-volume audit."""
import copy,hashlib,importlib.util,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));spec=importlib.util.spec_from_file_location("r299",ROOT/"experiments"/"299_task_metric_feedback_harness.py");r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
from src.certified_ellipsoid_swept_feedback import certify_ellipsoid_swept_robust_feedback,segment_minimum_ellipsoid_quadratic
from src.certified_swept_volume_feedback import certify_swept_volume_robust_feedback
from src.contracts import ContractValidationError
from src.sealed_evaluation import canonical
def belief(center,axes=(.005,.005,.005),oid="e",rot=np.eye(3),cov=0.,astd=0.,velocity=np.zeros(3),vcov=0.):return{"obstacle_id":oid,"body_index":0,"center_world":np.array(center,float,copy=True),"velocity_world":np.array(velocity,float,copy=True),"center_covariance":np.eye(3)*cov,"velocity_covariance":np.eye(3)*vcov,"orientation_world":np.array(rot,float,copy=True),"semi_axes_mean":np.array(axes,float,copy=True),"semi_axes_std":np.full(3,astd)}
def feedback(w,obs,target=None,ss=None,aa=None,metric=None,**kw):return certify_ellipsoid_swept_robust_feedback(w,r.x.r.scenarios()if ss is None else ss,r.x.r.actions()if aa is None else aa,np.zeros((1,3))if target is None else target,.01,30,10,r.RHO,r.EPSILON,r.METRIC if metric is None else metric,[0.],obs,0.,**kw)
def seed(base,v):w=copy.deepcopy(base);b=w["observed_world"]["temporal_world"]["bodies"][0];z=b["linear_velocity_world"].copy();z[0]=v;b["linear_velocity_world"]=z;b["pose"]["transition"]["linear_velocity_world"]=z.copy();return w
def rollout(initial,actual,obs):
 w=copy.deepcopy(initial);out=[]
 for _ in range(20):
  p=feedback(w,obs);a=p["selected_action"]
  if a is None:out.append({"status":p["status"]});break
  out.append({"action":a["action_id"],"margin":min(z["quadratic_margin"]for xs in a["ellipsoid_sweep_certificates"].values()for z in xs),"edges":p["planner_edges"],"sims":p["scenario_simulations"]});w=r.x.r.advance_sensor_world(w,a["predicted_next_worlds"][actual])
 return out
def main():
 base,_,_=r.x.r.h.h.run();b=base["observed_world"]["temporal_world"]["bodies"][0];p0=b["pose"]["position"];before=(base["step"],p0.copy(),b["linear_velocity_world"].copy());m=np.diag([1/4,1,1]);v1,t1,_=segment_minimum_ellipsoid_quadratic([-2,1,0],[2,1,0],m);v2,t2,_=segment_minimum_ellipsoid_quadratic([3,0,0],[4,0,0],m);midpoint=v1==1.0 and t1==.5
 longthin=[belief(p0+np.array([0,.02,0]),axes=(.05,.005,.005),oid="thin")];ell=feedback(base,longthin);sphere_belief=[{"obstacle_id":"thin","body_index":0,"center_world":longthin[0]["center_world"],"velocity_world":np.zeros(3),"center_covariance":np.zeros((3,3)),"velocity_covariance":np.zeros((3,3)),"radius_mean":.05,"radius_std":0.}];sph=certify_swept_volume_robust_feedback(base,r.x.r.scenarios(),r.x.r.actions(),np.zeros((1,3)),.01,30,10,r.RHO,r.EPSILON,r.METRIC,[0.],sphere_belief,0.)
 near=[belief(p0+np.array([.0035,0,0]),axes=(.0005,.0005,.0005),oid="near")];uncon=r.feedback(base);intervene=feedback(base,near,target=r.x.r.TARGET);far=[belief(p0+np.array([.05,.02,0]),axes=(.005,.01,.007),oid="far")];records=[]
 for vel in(-.2,0.,.2):
  for actual in("low","high"):records.extend(rollout(seed(base,vel),actual,far))
 cert=[x for x in records if"action"in x];inflated=feedback(base,[belief(p0+np.array([.02,0,0]),cov=1e-6,astd=.001)]);nominal=feedback(base,[belief(p0+np.array([.02,0,0]))]);unsafe=feedback(base,[belief(p0)]);forced=feedback(base,far,router_policy={"bounded_mode_budget":1})
 malformed=[]
 for kind in range(5):
  o=belief(p0)
  if kind==0:o["semi_axes_mean"][0]=0
  elif kind==1:o["orientation_world"][0,0]=2
  elif kind==2:o["center_covariance"][0,0]=-1
  elif kind==3:o["obstacle_id"]=""
  else:o["body_index"]=8
  malformed.append(o)
 rejected=0
 for o in malformed:
  try:feedback(base,[o])
  except ContractValidationError:rejected+=1
 standard=feedback(base,far);reverse=feedback(base,far[::-1],ss=r.x.r.scenarios()[::-1],aa=r.x.r.actions()[::-1]);replay=feedback(base,far);q=r.x.r.h.h.rot(30799);origin=np.array([-.2,.7,.5]);fw,_,_=r.x.r.h.h.run(q,origin,True);faa=r.x.r.h.actions(q);fss=[r.x.r.h.scenario(.5,"low",.5,q),r.x.r.h.scenario(2.,"high",.5,q)];fo=[belief(q@far[0]["center_world"]+origin,far[0]["semi_axes_mean"],"far",q@far[0]["orientation_world"])];framed=feedback(fw,fo,ss=fss,aa=faa,metric=(q@r.METRIC[0]@q.T)[None]);ba={a["action_id"]:np.asarray(a["force_world"])for a in r.x.r.actions()};fa={a["action_id"]:np.asarray(a["force_world"])for a in faa};bid=standard["selected_action"]["action_id"];fid=framed["selected_action"]["action_id"];frame_error=float(np.max(np.abs(fa[fid]-np.einsum("ij,bj->bi",q,ba[bid]))));unchanged=base["step"]==before[0]and np.array_equal(b["pose"]["position"],before[1])and np.array_equal(b["linear_velocity_world"],before[2]);sh=hashlib.sha256((ROOT/"src"/"certified_ellipsoid_swept_feedback.py").read_bytes()).hexdigest();nongrant=not standard["authority"]["execution_authorized"]and not standard["selected_action"]["authority"]["execution_authorized"]
 gates=[("malformed_ellipsoid_contracts_are_rejected",rejected==5),("analytic_oriented_ellipsoid_minima_match",abs(v1-1)<=1e-15 and abs(t1-.5)<=1e-15 and abs(v2-2.25)<=1e-15 and t2==0.),("midsegment_collision_is_detected_between_safe_endpoints",midpoint and np.array([-2,1,0])@m@np.array([-2,1,0])>1 and np.array([2,1,0])@m@np.array([2,1,0])>1),("ellipsoid_is_less_conservative_than_circumscribed_sphere",ell["selected_action"]is not None and sph["selected_action"]is None),("near_ellipsoid_filters_unsafe_clf_preference",uncon["selected_action"]["action_id"]=="force_+20"and intervene["selected_action"]is not None and intervene["selected_action"]["action_id"]!="force_+20"),("every_retained_action_is_safe_in_every_scenario",all(x["margin"]>=-1e-15 for x in cert)),("all_six_twenty_step_rollouts_are_safe_and_feasible",len(records)==120 and len(cert)==120),("order_replay_and_physical_frame_covariance_hold",bid==reverse["selected_action"]["action_id"]==replay["selected_action"]["action_id"]and standard["status"]==framed["status"]and frame_error<=1e-14),("uncertainty_abstention_work_isolation_and_hash_hold",inflated["initial_quadratic_margins"][0]<nominal["initial_quadratic_margins"][0]and unsafe["status"]=="abstained_initial_ellipsoid_unsafe"and forced["status"]=="abstained_no_joint_clf_ellipsoid_action"and all(x["edges"]==5 and x["sims"]==10 for x in cert)and unchanged and len(sh)==64),("all_outputs_remain_nongranting",nongrant)]
 result="PASS"if all(x for _,x in gates)else"FAIL";out={"round":307,"title":"Oriented-ellipsoid swept-volume safety","result":result,"gates":[{"name":n,"pass":bool(x)}for n,x in gates],"summary":{"gates_passed":sum(bool(x)for _,x in gates),"gates_total":len(gates),"closed_loop_decisions":len(cert),"minimum_quadratic_margin":min((x["margin"]for x in cert),default=None),"ellipsoid_action":None if ell["selected_action"]is None else ell["selected_action"]["action_id"],"circumscribed_sphere_status":sph["status"],"intervention_action":None if intervene["selected_action"]is None else intervene["selected_action"]["action_id"],"frame_wrench_error":frame_error,"source_sha256":sh,"proposal_only":True,"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"Exact continuous relative-segment safety for declared fixed-orientation ellipsoid beliefs is less conservative than bounding spheres and filters finite-scenario feedback.","not_demonstrated":"Ellipsoid estimation, rotational sweeps, arbitrary convex/nonconvex shapes, occlusion completeness, latency robustness, hardware safety, or authority."}}
 (ROOT/"data"/"round-307-oriented-ellipsoid-swept-volume.json").write_bytes(canonical(out));print(json.dumps(out,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
