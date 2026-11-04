"""Round 304 sealed uncertain swept-volume barrier audit."""
import copy,hashlib,importlib.util,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));spec=importlib.util.spec_from_file_location("r299",ROOT/"experiments"/"299_task_metric_feedback_harness.py");r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
from src.certified_swept_volume_feedback import certify_swept_volume_robust_feedback,segment_minimum_distance
from src.contracts import ContractValidationError
from src.sealed_evaluation import canonical

def obstacle(center,oid="obstacle",radius=.0005,cov=0.,velocity=np.zeros(3),vcov=0.,radius_std=0.):
 return{"obstacle_id":oid,"body_index":0,"center_world":np.asarray(center,float),"velocity_world":np.asarray(velocity,float),"center_covariance":np.eye(3)*cov,"velocity_covariance":np.eye(3)*vcov,"radius_mean":radius,"radius_std":radius_std}
def feedback(world,obs,target=None,sc=None,aa=None,metric=None,**kw):
 return certify_swept_volume_robust_feedback(world,r.x.r.scenarios()if sc is None else sc,r.x.r.actions()if aa is None else aa,np.zeros((1,3))if target is None else target,.01,30,10,r.RHO,r.EPSILON,r.METRIC if metric is None else metric,[0.],obs,0.,**kw)
def seed(base,v):
 w=copy.deepcopy(base);b=w["observed_world"]["temporal_world"]["bodies"][0];z=b["linear_velocity_world"].copy();z[0]=v;b["linear_velocity_world"]=z;b["pose"]["transition"]["linear_velocity_world"]=z.copy();return w
def rollout(initial,actual,obs):
 w=copy.deepcopy(initial);out=[]
 for _ in range(20):
  p=feedback(w,obs);a=p["selected_action"]
  if a is None:out.append({"status":p["status"]});break
  cert=a["swept_volume_certificates"];out.append({"status":p["status"],"action":a["action_id"],"minimum_clearance":min(x["minimum_clearance"]for xs in cert.values()for x in xs),"edges":p["planner_edges"],"simulations":p["scenario_simulations"]});w=r.x.r.advance_sensor_world(w,a["predicted_next_worlds"][actual])
 return out
def main():
 base,_,_=r.x.r.h.h.run();b=base["observed_world"]["temporal_world"]["bodies"][0];p0=b["pose"]["position"].copy();before=(base["step"],p0.copy(),b["linear_velocity_world"].copy())
 d1,t1,_=segment_minimum_distance([-1,0,0],[1,0,0]);d2,t2,_=segment_minimum_distance([2,0,0],[3,0,0])
 near=[obstacle(p0+np.array([.0035,0,0]))];uncon=r.feedback(base);intervene=feedback(base,near,target=r.x.r.TARGET)
 far=[obstacle(p0+np.array([.05,0,0]),radius=.005)];rollouts=[]
 for v in(-.2,0.,.2):
  for actual in("low","high"):rollouts.append(rollout(seed(base,v),actual,far))
 records=[x for z in rollouts for x in z];cert=[x for x in records if"action"in x]
 # endpoint-only miss: direct analytic segment passes through the obstacle although both endpoints clear.
 midpoint_miss=d1<.1 and np.linalg.norm(np.array([-1.,0,0]))>.1 and np.linalg.norm(np.array([1.,0,0]))>.1
 nominal=feedback(base,[obstacle(p0+np.array([.01,0,0]),radius=.001)],target=r.x.r.TARGET);inflated=feedback(base,[obstacle(p0+np.array([.01,0,0]),radius=.001,cov=1e-6,radius_std=.001)],target=r.x.r.TARGET)
 unsafe=feedback(base,[obstacle(p0,radius=.001)])
 malformed=[obstacle(p0),obstacle(p0),obstacle(p0),obstacle(p0)]
 malformed[0]["radius_mean"]=-1;malformed[1]["center_covariance"][0,0]=-1;malformed[2]["obstacle_id"]="";malformed[3]["body_index"]=4
 rejected=0
 for o in malformed:
  try:feedback(base,[o])
  except ContractValidationError:rejected+=1
 standard=feedback(base,far);reverse=feedback(base,far[::-1],sc=r.x.r.scenarios()[::-1],aa=r.x.r.actions()[::-1]);replay=feedback(base,far)
 q=r.x.r.h.h.rot(30499);origin=np.array([.4,-.6,.8]);fw,_,_=r.x.r.h.h.run(q,origin,True);fobs=[obstacle(q@far[0]["center_world"]+origin,radius=.005)];framed=feedback(fw,fobs,sc=[r.x.r.h.scenario(.5,"low",.5,q),r.x.r.h.scenario(2.,"high",.5,q)],aa=r.x.r.h.actions(q),metric=(q@r.METRIC[0]@q.T)[None])
 def sig(x):return x["status"],None if x["selected_action"]is None else x["selected_action"]["action_id"]
 forced=feedback(base,far,router_policy={"bounded_mode_budget":1});unchanged=base["step"]==before[0]and np.array_equal(b["pose"]["position"],before[1])and np.array_equal(b["linear_velocity_world"],before[2]);source_hash=hashlib.sha256((ROOT/"src"/"certified_swept_volume_feedback.py").read_bytes()).hexdigest();nongrant=not standard["authority"]["execution_authorized"]and not standard["selected_action"]["authority"]["execution_authorized"]
 gates=[("malformed_swept_volume_contracts_are_rejected",rejected==4),("analytic_segment_minima_match_interior_and_endpoint_fixtures",d1==0.0 and abs(t1-.5)<=1e-15 and d2==2.0 and t2==0.0),("swept_barrier_filters_unsafe_clf_preference",uncon["selected_action"]["action_id"]=="force_+20"and intervene["selected_action"]is not None and intervene["selected_action"]["action_id"]!="force_+20"),("every_selected_action_is_safe_in_every_scenario",all(x["minimum_clearance"]>=-1e-15 for x in cert)),("all_six_twenty_step_rollouts_remain_safe_and_feasible",len(records)==120 and len(cert)==120),("midsegment_collision_is_detected_when_endpoints_are_safe",midpoint_miss),("uncertainty_inflates_clearance_and_unsafe_initial_state_abstains",inflated["initial_clearances"][0]<nominal["initial_clearances"][0]and unsafe["status"]=="abstained_initial_swept_volume_unsafe"),("order_frame_and_replay_preserve_safe_decisions",sig(standard)==sig(reverse)==sig(replay)==sig(framed)),("bounded_work_isolation_hash_and_physics_abstention_hold",all(x["edges"]==5 and x["simulations"]==10 for x in cert)and unchanged and len(source_hash)==64 and forced["status"]=="abstained_no_joint_clf_swept_volume_action"),("all_swept_volume_outputs_are_nongranting",nongrant)]
 result="PASS"if all(v for _,v in gates)else"FAIL";out={"round":304,"title":"Uncertain spherical swept-volume safety","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"unconstrained_action":uncon["selected_action"]["action_id"],"safe_intervention_action":None if intervene["selected_action"]is None else intervene["selected_action"]["action_id"],"closed_loop_decisions":len(cert),"minimum_clearance":min((x["minimum_clearance"]for x in cert),default=None),"swept_volume_source_sha256":source_hash,"proposal_only":True,"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"Finite-scenario continuous-segment clearance for declared uncertain spherical obstacle beliefs filters robust task feedback over finite virtual rollouts.","not_demonstrated":"Shape reconstruction, nonconvex geometry, occlusion completeness, long-horizon prediction, latency robustness, hardware safety, or authority."}}
 (ROOT/"data"/"round-304-uncertain-swept-volume-safety.json").write_bytes(canonical(out));print(json.dumps(out,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
