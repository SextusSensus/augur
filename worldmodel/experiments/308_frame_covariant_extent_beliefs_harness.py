"""Round 308 sealed frame-covariant SPD extent-belief audit."""
import copy,hashlib,importlib.util,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));spec=importlib.util.spec_from_file_location("r307",ROOT/"experiments"/"307_oriented_ellipsoid_swept_volume_harness.py");r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
from src.noncontact_extent_tracker import initialize_noncontact_extent_tracker,update_noncontact_extent_tracker
from src.certified_ellipsoid_swept_feedback import certify_ellipsoid_swept_robust_feedback
from src.contracts import ContractValidationError
from src.sealed_evaluation import canonical
DT=.1;STEPS=30
ROT={"A":r.r.x.r.h.h.rot(30801),"B":r.r.x.r.h.h.rot(30802)};AXES={"A":np.array([.06,.025,.012]),"B":np.array([.045,.03,.018])}
def center(name,k):return(np.array([.25,.12,0.])+k*DT*np.array([.06,-.015,.005]))if name=="A"else(np.array([-.15,.3,.08])+k*DT*np.array([.02,.035,-.008]))
def tensor(name):return ROT[name]@np.diag(AXES[name]**2)@ROT[name].T
def detections(k,q=np.eye(3),origin=np.zeros(3),reverse=False):
 rng=np.random.default_rng(30800+k);out=[]
 for name in("A","B"):
  if(name=="A"and k in(10,11))or(name=="B"and k in(18,19)):continue
  local=np.vstack((np.diag(AXES[name]),-np.diag(AXES[name])));noise=rng.normal(scale=.0005,size=(6,3));points=center(name,k)+local@ROT[name].T+noise;out.append({"detection_id":name,"body_index":0,"points_world":points@q.T+origin,"point_covariance":q@(np.eye(3)*2.5e-7)@q.T,"extent_log_variance":.01})
 return out[::-1]if reverse else out
def run(q=np.eye(3),origin=np.zeros(3),reverse=False):
 s=initialize_noncontact_extent_tracker();hist=[]
 for k in range(STEPS):s=update_noncontact_extent_tracker(s,(k+1)*DT,detections(k,q,origin,reverse),sampling_design_scale=3.,minimum_axis=1e-4,extent_process_std=.02,process_acceleration_std=.08,process_radius_std=.002,association_gate=25.,maximum_missed_steps=3);hist.append(copy.deepcopy(s))
 return s,hist
def main():
 base,h=run();reverse,rh=run(reverse=True);q=r.r.x.r.h.h.rot(30899);origin=np.array([.8,-.5,.4]);framed,fh=run(q,origin,True);ids=[[x["obstacle_id"]for x in s["ellipsoid_beliefs"]]for s in h];replay=all(np.array_equal(a["extent_tensor_world"],b["extent_tensor_world"])and np.array_equal(a["center_world"],b["center_world"])for a,b in zip(base["ellipsoid_beliefs"],reverse["ellipsoid_beliefs"]));mapping={"obstacle-track-000000":"A","obstacle-track-000001":"B"};tensor_error=max(np.linalg.norm(x["extent_tensor_world"]-tensor(mapping[x["obstacle_id"]]),ord=2)for x in base["ellipsoid_beliefs"]);axis_error=max(np.max(np.abs(np.sort(x["semi_axes_mean"])-np.sort(AXES[mapping[x["obstacle_id"]]])))for x in base["ellipsoid_beliefs"]);frame_center=0.;frame_tensor=0.;reconstruct=0.
 for a,f in zip(base["ellipsoid_beliefs"],framed["ellipsoid_beliefs"]):frame_center=max(frame_center,float(np.max(np.abs(f["center_world"]-(q@a["center_world"]+origin)))));frame_tensor=max(frame_tensor,float(np.max(np.abs(f["extent_tensor_world"]-q@a["extent_tensor_world"]@q.T))));reconstruct=max(reconstruct,float(np.max(np.abs(a["extent_tensor_world"]-a["orientation_world"]@np.diag(a["semi_axes_mean"]**2)@a["orientation_world"].T))))
 growth=[];contract=[]
 for tid,start,end in(("obstacle-track-000000",9,11),("obstacle-track-000001",17,19)):
  get=lambda s:next(x for x in s["ellipsoid_beliefs"]if x["obstacle_id"]==tid);growth.append(get(h[end])["extent_log_variance"]>get(h[start])["extent_log_variance"]);contract.append(get(h[end+1])["extent_log_variance"]<get(h[end])["extent_log_variance"])
 retired=copy.deepcopy(base)
 for j in range(4):retired=update_noncontact_extent_tracker(retired,(STEPS+j+1)*DT,[],sampling_design_scale=3.,minimum_axis=1e-4,extent_process_std=.02,process_acceleration_std=.08,process_radius_std=.002,association_gate=25.,maximum_missed_steps=3)
 world,_,_=r.r.x.r.h.h.run();body=world["observed_world"]["temporal_world"]["bodies"][0];p0=body["pose"]["position"];near=initialize_noncontact_extent_tracker();axes=np.array([.0005,.0003,.0002]);pts=np.vstack((np.diag(axes),-np.diag(axes)))+p0+np.array([.0035,0,0]);near=update_noncontact_extent_tracker(near,.01,[{"detection_id":"near","body_index":0,"points_world":pts,"point_covariance":np.eye(3)*1e-12,"extent_log_variance":1e-6}],sampling_design_scale=3.,minimum_axis=1e-5,extent_process_std=.001,process_acceleration_std=.001,process_radius_std=.001);beliefs=near["ellipsoid_beliefs"];safe=certify_ellipsoid_swept_robust_feedback(world,[r.r.x.r.h.scenario(.5,"low",.5),r.r.x.r.h.scenario(2.,"high",.5)],r.r.x.r.h.actions(),r.r.x.r.TARGET,.01,30,10,r.r.RHO,r.r.EPSILON,r.r.METRIC,[0.],beliefs,0.)
 bad={"detection_id":"x","body_index":0,"points_world":np.zeros((6,3)),"point_covariance":np.eye(3),"extent_log_variance":.1};malformed=[]
 for j in range(4):
  x=copy.deepcopy(bad)
  if j==0:x["points_world"]=np.zeros((5,3))
  elif j==1:x["point_covariance"][0,0]=-1
  elif j==2:x["extent_log_variance"]=-1
  else:x["detection_id"]=""
  malformed.append(x)
 rejected=0
 for d in malformed:
  try:update_noncontact_extent_tracker(initialize_noncontact_extent_tracker(),.1,[d])
  except ContractValidationError:rejected+=1
 sh=hashlib.sha256((ROOT/"src"/"noncontact_extent_tracker.py").read_bytes()).hexdigest();nongrant=all(not x["authority"]["execution_authorized"]for x in base["ellipsoid_beliefs"])and not safe["authority"]["execution_authorized"]
 gates=[("malformed_extent_observations_are_rejected",rejected==4),("sealed_extent_tensors_and_axes_are_recovered",tensor_error<=8e-5 and axis_error<=.002),("two_spd_extent_identities_persist_through_shuffle_and_occlusion",all(len(x)==2 for x in ids)and ids==[[x["obstacle_id"]for x in s["ellipsoid_beliefs"]]for s in rh]and all(np.min(np.linalg.eigvalsh(x["extent_tensor_world"]))>0 for x in base["ellipsoid_beliefs"])),("extent_uncertainty_grows_on_occlusion_and_contracts_on_reacquisition",all(growth)and all(contract)),("observation_reversal_replays_exact_extent_and_motion_state",replay),("centers_and_extent_tensors_are_rigid_frame_covariant",frame_center<=1e-12 and frame_tensor<=1e-12),("boundary_orientation_axes_reconstruct_authoritative_tensor",reconstruct<=1e-14),("estimated_extent_drives_oriented_safety_intervention",safe["selected_action"]is not None and safe["base_selected_action_id"]=="strong"and safe["selected_action"]["action_id"]!="strong"),("retirement_is_exact_and_source_is_hashed",not retired["ellipsoid_beliefs"]and len(retired["retired_track_ids"])==2 and len(sh)==64),("all_estimator_and_safety_outputs_are_nongranting",nongrant)]
 result="PASS"if all(v for _,v in gates)else"FAIL";out={"round":308,"title":"Frame-covariant noncontact ellipsoid extent beliefs","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"frames":STEPS,"tensor_spectral_error":tensor_error,"axis_error":axis_error,"frame_center_error":frame_center,"frame_tensor_error":frame_tensor,"tensor_reconstruction_error":reconstruct,"intervention_action":None if safe["selected_action"]is None else safe["selected_action"]["action_id"],"source_sha256":sh,"proposal_only":True,"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"Frame-covariant SPD ellipsoid extents are estimated and persist through finite noncontact sequences and directly drive oriented swept-volume intervention.","not_demonstrated":"Raw sensor reconstruction, partial-view identifiability, arbitrary shapes, rotating dynamics, crowded association, hardware safety, or authority."}}
 (ROOT/"data"/"round-308-frame-covariant-extent-beliefs.json").write_bytes(canonical(out));print(json.dumps(out,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
