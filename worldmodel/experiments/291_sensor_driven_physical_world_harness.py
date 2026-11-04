"""Round 291 sealed calibrated sensor-to-certified physical world audit."""
import hashlib,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.sensor_driven_physical_world import initialize_sensor_driven_physical_world,step_sensor_driven_physical_world
from src.spatial_rigid_body_dynamics import initialize_spatial_rigid_body
from src.sealed_evaluation import canonical
def rot(seed):r=np.random.default_rng(seed);q,_=np.linalg.qr(r.normal(size=(3,3)));q[:,0]*=np.sign(np.linalg.det(q));return q
def make_measurements(rng,step,state,q=np.eye(3),origin=np.zeros(3),reverse=False):
 body=state["observed_world"]["temporal_world"]["bodies"][0];target=np.asarray(body["pose"]["position"]);base=q.T@(target-origin);normal=np.array([0.,0.,1.]);specs=[("t","tactile",.004,.008,.0008),("w","force_torque",.006,.012,.0012),("p","proximity",.009,.018,.0018)];out=[]
 for j,(sid,mod,ps,ns,gs)in enumerate(specs):
  sr=rot(300+j);sp=np.array([.1*j,-.05*j,.2]);wr=q@sr;wp=q@sp+origin;noisy=base+rng.normal(scale=ps,size=3);nn=normal+rng.normal(scale=ns/2,size=3);nn/=np.linalg.norm(nn);out.append({"sensor_id":sid,"modality":mod,"contact_hint":"support","body_a":0,"body_b":-1,"timestamp":float((step+1)*.01),"sensor_pose_world":{"position":wp,"rotation":wr},"point_sensor":sr.T@(noisy-sp),"normal_sensor":sr.T@nn,"gap":.003+rng.normal(scale=gs),"position_std":ps,"normal_std_radians":ns,"gap_std":gs,"activation":1.,"normal_force":10.})
 return out[::-1]if reverse else out
def run(q=np.eye(3),origin=np.zeros(3),reverse=False):
 body=initialize_spatial_rigid_body(q@np.zeros(3)+origin,q@np.eye(3),q@np.array([.4,0,-1.]),np.zeros(3));state=initialize_sensor_driven_physical_world([body]);rng=np.random.default_rng(29101);trans=[];ids=[]
 for step in range(30):
  measurements=[] if 12<=step<=13 else make_measurements(rng,step,state,q,origin,reverse);o=step_sensor_driven_physical_world(state,[1.],np.eye(3)[None],[q@np.array([0,0,-10.])],[[0,0,0]],f"f{step:03d}",(step+1)*.01,measurements,.01,100.,.8,sensor_policy={"consistency_gate":6.})
  if o["next_sensor_world"]is None:return None,trans,ids
  if o["sensor_result"]["detections"]:ids.extend(x["track_id"]for x in o["observed_transition"]["tracking_result"]["associations"])
  trans.append(o);state=o["next_sensor_world"]
 return state,trans,ids
def main():
 base,bt,ids=run();ordered,ot,oids=run(reverse=True);q=rot(29199);origin=np.array([1.,-2.,.5]);framed,ft,fids=run(q,origin,True);bb=base["observed_world"]["temporal_world"]["bodies"][0];ob=ordered["observed_world"]["temporal_world"]["bodies"][0];fb=framed["observed_world"]["temporal_world"]["bodies"][0];order_error=max(float(np.max(np.abs(bb["pose"]["position"]-ob["pose"]["position"]))),float(np.max(np.abs(bb["linear_velocity_world"]-ob["linear_velocity_world"]))));frame_error=max(float(np.max(np.abs(fb["pose"]["position"]-(q@bb["pose"]["position"]+origin)))),float(np.max(np.abs(fb["linear_velocity_world"]-q@bb["linear_velocity_world"]))),float(np.max(np.abs(fb["pose"]["rotation"]-q@bb["pose"]["rotation"]))))
 fused=sum(bool(x["sensor_result"]["detections"])for x in bt);empty=sum(x["details"]["confirmed_empty_frame"]for x in bt);energy=max(x["observed_transition"]["temporal_transition"]["temporal_combined_energy_change"]for x in bt);diss=min(x["observed_transition"]["temporal_transition"]["temporal_constitutive_dissipation"]for x in bt);provenance=all(set(x["sensor_result"]["fusion"][0]["sensor_ids"])=={"t","w","p"}for x in bt if x["sensor_result"]["fusion"])
 before=base["step"];next_time=base["observed_world"]["temporal_world"]["time"]+.01;valid=make_measurements(np.random.default_rng(292),30,base)
 clock=step_sensor_driven_physical_world(base,[1.],np.eye(3)[None],[[0,0,-10]],[[0,0,0]],"clock",next_time+.1,valid,.01,100,.8)
 stale=[dict(x,timestamp=next_time-1.)for x in valid];unavailable=step_sensor_driven_physical_world(base,[1.],np.eye(3)[None],[[0,0,-10]],[[0,0,0]],"stale",next_time,stale,.01,100,.8)
 conflict=[dict(x)for x in valid];conflict[2]["point_sensor"]=np.asarray(conflict[2]["point_sensor"])+np.array([1.,0,0]);conf=step_sensor_driven_physical_world(base,[1.],np.eye(3)[None],[[0,0,-10]],[[0,0,0]],"conflict",next_time,conflict,.01,100,.8,sensor_policy={"consistency_gate":6.})
 physics=step_sensor_driven_physical_world(base,[1.],np.eye(3)[None],[[0,0,-10]],[[0,0,0]],"physics",next_time,valid,.01,100,.8,sensor_policy={"consistency_gate":6.},observation_policy={"router_policy":{"bounded_mode_budget":1}});atomic=all(x["next_sensor_world"]is None for x in(clock,unavailable,conf,physics))and base["step"]==before
 source_hash=hashlib.sha256((ROOT/"src"/"sensor_driven_physical_world.py").read_bytes()).hexdigest();nongrant=all(not x["authority"]["execution_authorized"]for x in bt+[clock,unavailable,conf,physics])
 gates=[("thirty_multimodal_frames_atomically_advance",base is not None and len(bt)==30 and base["step"]==30),
        ("sensor_frames_fuse_and_retain_provenance",fused==28 and provenance),
        ("persistent_contact_identity_has_no_swaps",len(set(ids))==1 and ids==oids==fids),
        ("explicit_empty_frames_alone_advance_free_dynamics",empty==2 and sum(x["observed_transition"]["temporal_transition"]["route_result"]["selected_solver"]=="free_dynamics"for x in bt)==2),
        ("end_to_end_temporal_passivity_holds",energy<=2e-7 and diss>=-2e-7),
        ("measurement_order_invariance_holds",order_error<=2e-10),
        ("world_frame_equivariance_holds",frame_error<=2e-6),
        ("clock_stale_and_conflict_failures_are_distinct",clock["status"]=="abstained_sensor_frame_clock"and unavailable["status"]=="abstained_sensor_evidence_unavailable"and conf["status"]=="abstained_sensor_conflict"),
        ("physics_refusal_and_all_sensor_failures_are_atomic",physics["status"]=="abstained_sensor_driven_observed_world"and atomic),
        ("implementation_is_hash_recorded_and_nongranting",len(source_hash)==64 and nongrant)]
 result="PASS"if all(v for _,v in gates)else"FAIL";out={"round":291,"title":"Sensor-driven certified physical world","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"frames":30,"multimodal_fused_frames":fused,"confirmed_empty_frames":empty,"unique_contact_track_ids":sorted(set(ids)),"maximum_temporal_energy_change":float(energy),"minimum_temporal_dissipation":float(diss),"measurement_order_error":order_error,"world_frame_error":frame_error,"clock_failure_status":clock["status"],"unavailable_evidence_status":unavailable["status"],"conflict_status":conf["status"],"physics_failure_status":physics["status"],"prior_state_unchanged":base["step"]==before,"sensor_driven_world_sha256":source_hash,"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"Calibrated nonvisual multimodal measurements atomically drive fused detections, persistent identity, temporal contact memory, routed certified dynamics, and distinct fail-closed evidence semantics.","not_demonstrated":"Device drivers, online calibration, real clock synchronization, empirical sensor distributions, material learning, arbitrary environments, hardware execution, or authority."}}
 (ROOT/"data"/"round-291-sensor-driven-certified-physical-world.json").write_bytes(canonical(out));print(json.dumps(out,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
