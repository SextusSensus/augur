"""Round 290 sealed calibrated nonvisual contact sensor fusion audit."""
import hashlib,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.calibrated_contact_sensor_adapter import adapt_calibrated_contact_measurements
from src.sealed_evaluation import canonical
def rot(rng):q,_=np.linalg.qr(rng.normal(size=(3,3)));q[:,0]*=np.sign(np.linalg.det(q));return q
def measurements(rng,frame,q=np.eye(3),origin=np.zeros(3)):
 truep=np.array([.2+.001*frame,-.1,.3]);truen=np.array([0.,0.,1.]);gap=.006+.0005*np.sin(.1*frame);out=[]
 specs=[("t","tactile",.006,.012,.0012),("w","force_torque",.009,.018,.0018),("p","proximity",.012,.022,.0025)]
 for index,(sid,mod,ps,ns,gs)in enumerate(specs):
  sr=rot(np.random.default_rng(100+index));sp=np.array([.3*index,-.1*index,.2]);world_r=q@sr;world_p=q@sp+origin;noisy_p=truep+rng.normal(scale=ps,size=3);noisy_n=truen+rng.normal(scale=ns/2,size=3);noisy_n/=np.linalg.norm(noisy_n);local_p=sr.T@(noisy_p-sp);local_n=sr.T@noisy_n;m={"sensor_id":sid,"modality":mod,"contact_hint":"sole-contact","body_a":0,"body_b":-1,"timestamp":frame*.01,"sensor_pose_world":{"position":world_p,"rotation":world_r},"point_sensor":local_p,"normal_sensor":local_n,"gap":gap+rng.normal(scale=gs),"position_std":ps,"normal_std_radians":ns,"gap_std":gs,"activation":1.,"normal_force":5.};out.append(m)
 return out,q@truep+origin,q@truen,gap
def run(q=np.eye(3),origin=np.zeros(3),reverse=False):
 rng=np.random.default_rng(29001);outs=[];errors=[];coverage=[]
 for frame in range(100):
  ms,p,n,g=measurements(rng,frame,q,origin)
  if reverse:ms=ms[::-1]
  o=adapt_calibrated_contact_measurements(f"f{frame:03d}",frame*.01,ms,consistency_gate=6.);outs.append(o)
  if o["detections"]:
   d=o["detections"][0];err=np.linalg.norm(d["point_world"]-p);errors.append(err);coverage.append(err<=3*np.sqrt(3)*d["position_std"])
 return outs,errors,coverage
def main():
 base,errors,coverage=run();ordered,_,_=run(reverse=True);rng=np.random.default_rng(29099);q=rot(rng);origin=np.array([2.,-1.,.4]);framed,_,_=run(q,origin,True);order_error=0.;frame_error=0.
 for a,b,c in zip(base,ordered,framed):
  if not a["detections"]or not b["detections"]or not c["detections"]:continue
  da,db,dc=a["detections"][0],b["detections"][0],c["detections"][0];order_error=max(order_error,float(np.max(np.abs(da["point_world"]-db["point_world"]))),float(np.max(np.abs(da["normal_b_to_a"]-db["normal_b_to_a"]))));frame_error=max(frame_error,float(np.max(np.abs(dc["point_world"]-(q@da["point_world"]+origin)))),float(np.max(np.abs(dc["normal_b_to_a"]-q@da["normal_b_to_a"]))))
 fused=[x["detections"][0]for x in base if x["detections"]];all_cert=len(fused);coverage_rate=sum(coverage)/len(coverage);max_norm=max(abs(np.linalg.norm(x["normal_b_to_a"])-1)for x in fused);fused_std=max(x["position_std"]for x in fused);modalities=all(set(x["fusion"][0]["modalities"])=={"tactile","force_torque","proximity"}for x in base if x["fusion"])
 # Stale and inactive evidence are excluded.
 ms,_,_,_=measurements(np.random.default_rng(291),0);ms[0]["timestamp"]=-1;ms[1]["normal_force"]=0.;ms[2]["timestamp"]=-1;rejected=adapt_calibrated_contact_measurements("reject",0.,ms);reasons={x["reason"]for x in rejected["rejected_measurements"]}
 # A calibrated but statistically conflicting sensor suppresses its whole group.
 ms,_,_,_=measurements(np.random.default_rng(292),0);ms[2]["point_sensor"]=np.asarray(ms[2]["point_sensor"])+np.array([1.,0,0]);conflict=adapt_calibrated_contact_measurements("conflict",0.,ms,consistency_gate=6.);conflict_safe=conflict["status"]=="partial_sensor_conflict"and len(conflict["conflicts"])==1 and not conflict["detections"]
 source_hash=hashlib.sha256((ROOT/"src"/"calibrated_contact_sensor_adapter.py").read_bytes()).hexdigest();nongrant=all(not x["authority"]["execution_authorized"]for x in base+[rejected,conflict])
 gates=[("three_modalities_fuse_across_one_hundred_frames",all_cert==100 and modalities),
        ("fused_position_uncertainty_improves_every_source",fused_std<.006),
        ("declared_three_sigma_position_coverage_is_conservative",coverage_rate>=.99),
        ("fused_normals_remain_unit_length",max_norm<=2e-12),
        ("measurement_order_is_exactly_invariant",order_error==0.),
        ("world_frame_equivariance_holds",frame_error<=2e-10),
        ("stale_future_and_inactive_measurements_are_excluded",reasons=={"timestamp_out_of_window","insufficient_normal_force"}and not rejected["detections"]),
        ("cross_modal_conflict_emits_no_detection",conflict_safe),
        ("fusion_provenance_retains_all_sensor_ids",all(set(x["fusion"][0]["sensor_ids"])=={"t","w","p"}for x in base)),
        ("implementation_is_hash_recorded_and_nongranting",len(source_hash)==64 and nongrant)]
 result="PASS"if all(v for _,v in gates)else"FAIL";out={"round":290,"title":"Calibrated nonvisual contact sensor adapter","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"frames":100,"frames_fused":all_cert,"modalities":["tactile","force_torque","proximity"],"maximum_fused_position_std":float(fused_std),"three_sigma_position_coverage":float(coverage_rate),"maximum_position_error":float(max(errors)),"maximum_normal_norm_error":float(max_norm),"measurement_order_error":float(order_error),"world_frame_error":float(frame_error),"rejection_reasons":sorted(reasons),"conflict_status":conflict["status"],"conflict_detections_emitted":len(conflict["detections"]),"sensor_adapter_sha256":source_hash,"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"Calibrated tactile, force-contact, and proximity semantics can be transformed and uncertainty-fused into the structured contact contract with timing, provenance, equivariance, and conflict refusal.","not_demonstrated":"Device drivers, calibration estimation, raw tactile/depth/image processing, real sensor noise validity, clock synchronization, material inference, hardware execution, or authority."}}
 (ROOT/"data"/"round-290-calibrated-contact-sensor-adapter.json").write_bytes(canonical(out));print(json.dumps(out,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
