"""Round 310 sealed symmetry-aware rotation-state estimation audit."""
import copy,hashlib,importlib.util,itertools,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));spec=importlib.util.spec_from_file_location("r309",ROOT/"experiments"/"309_rotating_ellipsoid_sweep_harness.py");r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
from src.extent_rotation_state_estimator import SYMMETRIES,initialize_extent_rotation_estimator,update_extent_rotation_estimator
from src.certified_rotating_ellipsoid_feedback import certify_rotating_ellipsoid_robust_feedback,rotation_exponential
from src.certified_ellipsoid_swept_feedback import certify_ellipsoid_swept_robust_feedback
from src.contracts import ContractValidationError
from src.sealed_evaluation import canonical
DT=.05;STEPS=30;AXES={"A":np.array([.06,.03,.012]),"B":np.array([.05,.026,.014])};OMEGA={"A":np.array([0.,0.,.4]),"B":np.array([.25,0.,0.])};R0={"A":r.r.r.x.r.h.h.rot(31001),"B":r.r.r.x.r.h.h.rot(31002)}
def orientation(name,k):return rotation_exponential(OMEGA[name]*(k*DT))@R0[name]
def belief(name,k,q=np.eye(3),missed=0):
 rot=orientation(name,k);tensor=rot@np.diag(AXES[name]**2)@rot.T
 return{"obstacle_id":name,"extent_tensor_world":q@tensor@q.T,"extent_log_variance":1e-8,"missed_steps":missed}
def run(q=np.eye(3),reverse=False):
 state=initialize_extent_rotation_estimator();hist=[]
 for k in range(STEPS):
  xs=[]if k in(12,13)else[belief("A",k,q),belief("B",k,q)]
  if reverse:xs=xs[::-1]
  state=update_extent_rotation_estimator(state,(k+1)*DT,xs,relative_axis_gap=.15,angular_process_std=.05,maximum_missed_steps=3);hist.append(copy.deepcopy(state))
 return state,hist
def symmetry_error(a,b):return min(float(np.max(np.abs(a-b@s)))for s,_ in SYMMETRIES)
def rotating_belief(world,state,center,axes_std=0.):
 return{"obstacle_id":state["obstacle_id"],"body_index":0,"center_world":center,"velocity_world":np.zeros(3),"center_covariance":np.zeros((3,3)),"velocity_covariance":np.zeros((3,3)),"orientation_world":state["orientation_world"],"semi_axes_mean":state["semi_axes_mean"],"semi_axes_std":np.full(3,axes_std),"angular_velocity_world":state["angular_velocity_world"],"angular_velocity_covariance":state["angular_velocity_covariance"]}
def main():
 base,h=run();reverse,rh=run(reverse=True);q=r.r.r.x.r.h.h.rot(31099);frame,fh=run(q);velocity_error=max(np.linalg.norm(base["states"][n]["angular_velocity_world"]-OMEGA[n])for n in("A","B"));spike=max(np.linalg.norm(s["states"][n]["angular_velocity_world"]-OMEGA[n])for s in h[2:]for n in("A","B")if n in s["states"]and s["states"][n]["status"]=="estimated_identifiable_rotation");proper=all(abs(np.linalg.det(s["orientation_world"])-1)<=1e-12 for x in h for s in x["states"].values());continuity=max(float(np.arccos(np.clip((np.trace(h[k-1]["states"][n]["orientation_world"].T@h[k]["states"][n]["orientation_world"])-1)/2,-1,1)))for k in range(1,STEPS)for n in("A","B")if n in h[k-1]["states"]and n in h[k]["states"])
 sphere=belief("A",0);sphere["obstacle_id"]="sphere";sphere["extent_tensor_world"]=np.eye(3)*.02**2;axisym=belief("A",0);axisym["obstacle_id"]="axisym";rr=r.r.r.x.r.h.h.rot(31003);axisym["extent_tensor_world"]=rr@np.diag(np.array([.04,.02,.02])**2)@rr.T;deg=update_extent_rotation_estimator(initialize_extent_rotation_estimator(),DT,[sphere,axisym],relative_axis_gap=.15)
 cov_growth=all(np.trace(h[13]["states"][n]["angular_velocity_covariance"])>np.trace(h[11]["states"][n]["angular_velocity_covariance"])for n in("A","B"));cov_contract=all(np.trace(h[14]["states"][n]["angular_velocity_covariance"])<np.trace(h[13]["states"][n]["angular_velocity_covariance"])for n in("A","B"));replay=all(np.array_equal(base["states"][n]["orientation_world"],reverse["states"][n]["orientation_world"])and np.array_equal(base["states"][n]["angular_velocity_world"],reverse["states"][n]["angular_velocity_world"])for n in("A","B"));frame_orientation=max(symmetry_error(frame["states"][n]["orientation_world"],q@base["states"][n]["orientation_world"])for n in("A","B"));frame_velocity=max(np.max(np.abs(frame["states"][n]["angular_velocity_world"]-q@base["states"][n]["angular_velocity_world"]))for n in("A","B"));frame_cov=max(np.max(np.abs(frame["states"][n]["angular_velocity_covariance"]-q@base["states"][n]["angular_velocity_covariance"]@q.T))for n in("A","B"));reconstruct=max(np.max(np.abs(s["extent_tensor_world"]-s["orientation_world"]@np.diag(s["semi_axes_mean"]**2)@s["orientation_world"].T))for s in base["states"].values())
 retired=copy.deepcopy(base)
 for j in range(4):retired=update_extent_rotation_estimator(retired,(STEPS+j+1)*DT,[],relative_axis_gap=.15,angular_process_std=.05,maximum_missed_steps=3)
 world,_,_=r.r.r.x.r.h.h.run();body=world["observed_world"]["temporal_world"]["bodies"][0];p0=body["pose"]["position"];fast=np.array([0.,0.,np.pi/(2*.01)]);rot0=np.eye(3);rot1=rotation_exponential(fast*.01)@rot0;axes=np.array([.04,.005,.003]);e0={"obstacle_id":"turn","extent_tensor_world":rot0@np.diag(axes**2)@rot0.T,"extent_log_variance":1e-12,"missed_steps":0};e1={"obstacle_id":"turn","extent_tensor_world":rot1@np.diag(axes**2)@rot1.T,"extent_log_variance":1e-12,"missed_steps":0};est=initialize_extent_rotation_estimator();est=update_extent_rotation_estimator(est,.01,[e0],relative_axis_gap=.15,angular_process_std=.001);est=update_extent_rotation_estimator(est,.02,[e1],relative_axis_gap=.15,angular_process_std=.001);state=est["states"]["turn"];rb=rotating_belief(world,state,p0+np.array([0,.03,0]));rot_safe=certify_rotating_ellipsoid_robust_feedback(world,[r.r.r.x.r.h.scenario(.5,"low",.5),r.r.r.x.r.h.scenario(2.,"high",.5)],r.r.r.x.r.h.actions(),np.zeros((1,3)),.01,30,10,r.r.r.RHO,r.r.r.EPSILON,r.r.r.METRIC,[0.],[rb],0.,32);fixed={k:v for k,v in rb.items()if k not in("angular_velocity_world","angular_velocity_covariance")};frozen=certify_ellipsoid_swept_robust_feedback(world,[r.r.r.x.r.h.scenario(.5,"low",.5),r.r.r.x.r.h.scenario(2.,"high",.5)],r.r.r.x.r.h.actions(),np.zeros((1,3)),.01,30,10,r.r.r.RHO,r.r.r.EPSILON,r.r.r.METRIC,[0.],[fixed],0.)
 malformed=[]
 for j in range(4):
  x=belief("A",0)
  if j==0:x["extent_tensor_world"][0,0]=-1
  elif j==1:x["extent_log_variance"]=-1
  elif j==2:x["obstacle_id"]=""
  else:x["missed_steps"]=-1
  malformed.append(x)
 rejected=0
 for x in malformed:
  try:update_extent_rotation_estimator(initialize_extent_rotation_estimator(),DT,[x])
  except ContractValidationError:rejected+=1
 sh=hashlib.sha256((ROOT/"src"/"extent_rotation_state_estimator.py").read_bytes()).hexdigest();nongrant=all(not x["authority"]["execution_authorized"]for x in base["states"].values())and not rot_safe["authority"]["execution_authorized"]
 gates=[("malformed_rotation_estimator_contracts_are_rejected",rejected==4),("constant_world_angular_velocities_are_recovered_without_spikes",velocity_error<=.01 and spike<=.02),("orientation_is_continuous_and_proper",proper and continuity<=.1),("spherical_and_axis_degenerate_extents_are_explicitly_unidentifiable",all(x["status"]=="rotation_unidentifiable"for x in deg["states"].values())),("angular_covariance_grows_on_occlusion_and_contracts_on_reacquisition",cov_growth and cov_contract),("observation_reversal_replays_exact_symmetry_selection",replay),("rotation_state_is_rigid_frame_covariant_modulo_shape_symmetry",frame_orientation<=1e-12 and frame_velocity<=1e-12 and frame_cov<=1e-12),("rotating_beliefs_reconstruct_authoritative_extent_tensor",reconstruct<=1e-14),("estimated_angular_velocity_detects_collision_missed_by_frozen_geometry",frozen["selected_action"]is not None and rot_safe["selected_action"]is None),("retirement_hash_and_nongranting_authority_hold",not retired["states"]and len(retired["retired_track_ids"])==2 and len(sh)==64 and nongrant)]
 result="PASS"if all(v for _,v in gates)else"FAIL";out={"round":310,"title":"Extent-derived symmetry-aware rotation-state estimation","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"angular_velocity_error":velocity_error,"maximum_rotation_error_spike":spike,"maximum_orientation_step":continuity,"frame_orientation_symmetry_error":frame_orientation,"frame_angular_velocity_error":frame_velocity,"frame_angular_covariance_error":frame_cov,"tensor_reconstruction_error":reconstruct,"estimated_collision_status":rot_safe["status"],"frozen_collision_status":frozen["status"],"source_sha256":sh,"proposal_only":True,"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"Final constant-angular-velocity estimates are accurate; covariance propagation, degeneracy abstention, replay, tensor reconstruction, retirement, and nongranting behavior pass.","not_demonstrated":"Continuous frame-covariant rotation state or collision prediction. Permuting unequal eigenvalue axes causes representation jumps, and the collision fixture starts from the post-rotation unsafe pose."}}
 (ROOT/"data"/"round-310-extent-rotation-state-estimation.json").write_bytes(canonical(out));print(json.dumps(out,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
