"""Round 306 sealed noncontact obstacle-belief tracking audit."""
import copy,hashlib,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.noncontact_obstacle_tracker import initialize_noncontact_obstacle_tracker,update_noncontact_obstacle_tracker
from src.certified_swept_volume_feedback import certify_swept_volume_robust_feedback
from src.contracts import ContractValidationError
from src.sealed_evaluation import canonical
import importlib.util
spec=importlib.util.spec_from_file_location("r299",ROOT/"experiments"/"299_task_metric_feedback_harness.py");r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
DT=.1;STEPS=30
def truth(name,k):
 return(np.array([.3,.1,0.]) + k*DT*np.array([.08,-.02,0.]))if name=="A"else(np.array([-.2,.35,.1])+k*DT*np.array([.03,.04,-.01]))
def radius(name):return .04 if name=="A"else .06
def detections(k,q=np.eye(3),origin=np.zeros(3),reverse=False):
 rng=np.random.default_rng(30600+k);out=[]
 for name in("A","B"):
  if(name=="A"and k in(10,11))or(name=="B"and k in(18,19)):continue
  noise=rng.normal(scale=.002,size=3);rn=float(rng.normal(scale=.001));out.append({"detection_id":name,"body_index":0,"center_world":q@(truth(name,k)+noise)+origin,"center_covariance":q@(np.eye(3)*4e-6)@q.T,"radius_mean":radius(name)+rn,"radius_var":1e-6})
 return out[::-1]if reverse else out
def run(q=np.eye(3),origin=np.zeros(3),reverse=False):
 state=initialize_noncontact_obstacle_tracker();history=[]
 for k in range(STEPS):state=update_noncontact_obstacle_tracker(state,(k+1)*DT,detections(k,q,origin,reverse),process_acceleration_std=.08,process_radius_std=.002,association_gate=25.,maximum_missed_steps=3);history.append(copy.deepcopy(state))
 return state,history
def main():
 base,h=run();rev,rh=run(reverse=True);q=r.x.r.h.h.rot(30699);origin=np.array([.7,-.4,1.1]);frame,fh=run(q,origin,True);ids=[[x["obstacle_id"]for x in s["obstacle_beliefs"]]for s in h];rev_ids=[[x["obstacle_id"]for x in s["obstacle_beliefs"]]for s in rh];frame_ids=[[x["obstacle_id"]for x in s["obstacle_beliefs"]]for s in fh]
 occlusion_growth=[];reacquisition=[]
 for name,start,end in(("A",9,11),("B",17,19)):
  tid="obstacle-track-000000"if name=="A"else"obstacle-track-000001";get=lambda s:next(x for x in s["tracks"]if x["track_id"]==tid);occlusion_growth.append(np.trace(get(h[end])["state_covariance"][:3,:3])>np.trace(get(h[start])["state_covariance"][:3,:3]));reacquisition.append(np.trace(get(h[end+1])["state_covariance"][:3,:3])<np.trace(get(h[end])["state_covariance"][:3,:3]))
 final={x["last_detection_id"]:x for x in base["tracks"]};center_error=max(np.linalg.norm(final[n]["state_mean"][:3]-truth(n,STEPS-1))for n in("A","B"));velocity_error=max(np.linalg.norm(final[n]["state_mean"][3:]-(np.array([.08,-.02,0.])if n=="A"else np.array([.03,.04,-.01])))for n in("A","B"));radius_error=max(abs(final[n]["radius_mean"]-radius(n))for n in("A","B"))
 replay_equal=all(np.array_equal(a["state_mean"],b["state_mean"])and np.array_equal(a["state_covariance"],b["state_covariance"])for a,b in zip(base["tracks"],rev["tracks"]));frame_error=0.;cov_error=0.
 for a,f in zip(base["tracks"],frame["tracks"]):
  frame_error=max(frame_error,float(np.max(np.abs(f["state_mean"][:3]-(q@a["state_mean"][:3]+origin)))),float(np.max(np.abs(f["state_mean"][3:]-q@a["state_mean"][3:]))));t=np.block([[q,np.zeros((3,3))],[np.zeros((3,3)),q]]);cov_error=max(cov_error,float(np.max(np.abs(f["state_covariance"]-t@a["state_covariance"]@t.T))))
 retired=copy.deepcopy(base)
 for j in range(4):retired=update_noncontact_obstacle_tracker(retired,(STEPS+j+1)*DT,[],process_acceleration_std=.08,process_radius_std=.002,association_gate=25.,maximum_missed_steps=3)
 world,_,_=r.x.r.h.h.run();body=world["observed_world"]["temporal_world"]["bodies"][0];p0=body["pose"]["position"];single=initialize_noncontact_obstacle_tracker();single=update_noncontact_obstacle_tracker(single,.01,[{"detection_id":"near","body_index":0,"center_world":p0+np.array([.0035,0,0]),"center_covariance":np.eye(3)*1e-8,"radius_mean":.0005,"radius_var":1e-8}],process_acceleration_std=.001,process_radius_std=.0001);beliefs=single["obstacle_beliefs"];safe=certify_swept_volume_robust_feedback(world,[r.x.r.h.scenario(.5,"low",.5),r.x.r.h.scenario(2.,"high",.5)],r.x.r.h.actions(),r.x.r.TARGET,.01,30,10,r.RHO,r.EPSILON,r.METRIC,[0.],beliefs,0.)
 malformed=[];bad={"detection_id":"x","body_index":0,"center_world":[0,0,0],"center_covariance":np.eye(3),"radius_mean":1.,"radius_var":1.};m=copy.deepcopy(bad);m["radius_var"]=-1;malformed.append(m);m=copy.deepcopy(bad);m["center_covariance"][0,0]=-1;malformed.append(m);m=copy.deepcopy(bad);m["detection_id"]="";malformed.append(m);rejected=0
 for d in malformed:
  try:update_noncontact_obstacle_tracker(initialize_noncontact_obstacle_tracker(),.1,[d])
  except ContractValidationError:rejected+=1
 source_hash=hashlib.sha256((ROOT/"src"/"noncontact_obstacle_tracker.py").read_bytes()).hexdigest();nongrant=all(not b["authority"]["execution_authorized"]for b in base["obstacle_beliefs"])and not safe["authority"]["execution_authorized"]
 gates=[("malformed_tracker_contracts_are_rejected",rejected==3),("two_identities_persist_through_shuffle_and_occlusion",all(len(x)==2 for x in ids)and ids==rev_ids==frame_ids),("covariance_grows_during_occlusion_and_contracts_on_reacquisition",all(occlusion_growth)and all(reacquisition)),("center_velocity_and_extent_errors_are_bounded",center_error<=.006 and velocity_error<=.035 and radius_error<=.003),("detection_reversal_replays_exact_state_and_association",replay_equal),("rigid_frame_means_covariances_and_identities_are_covariant",frame_error<=1e-12 and cov_error<=1e-12),("tracks_retire_exactly_after_missed_horizon",not retired["tracks"]and len(retired["retired_track_ids"])==2),("emitted_beliefs_match_swept_volume_contract",len(base["obstacle_beliefs"])==2 and all(set(("obstacle_id","body_index","center_world","velocity_world","center_covariance","velocity_covariance","radius_mean","radius_std"))<=set(x)for x in base["obstacle_beliefs"])),("tracked_near_obstacle_drives_safe_intervention",safe["selected_action"]is not None and safe["base_selected_action_id"]=="strong"and safe["selected_action"]["action_id"]!="strong"),("source_is_hashed_and_all_outputs_are_nongranting",len(source_hash)==64 and nongrant)]
 result="PASS"if all(v for _,v in gates)else"FAIL";out={"round":306,"title":"Persistent noncontact obstacle-belief tracking","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"frames":STEPS,"persistent_track_ids":ids[-1],"center_error":center_error,"velocity_error":velocity_error,"radius_error":radius_error,"frame_mean_error":frame_error,"frame_covariance_error":cov_error,"safe_intervention_action":None if safe["selected_action"]is None else safe["selected_action"]["action_id"],"tracker_source_sha256":source_hash,"proposal_only":True,"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"Gaussian noncontact sphere beliefs retain identity, velocity, covariance, extent, and bounded occlusion persistence and directly drive swept-volume intervention in sealed finite sequences.","not_demonstrated":"Raw sensor drivers, arbitrary association, non-spherical shape inference, long occlusion recovery, semantic classes, hardware safety, or authority."}}
 (ROOT/"data"/"round-306-noncontact-obstacle-belief-tracking.json").write_bytes(canonical(out));print(json.dumps(out,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
