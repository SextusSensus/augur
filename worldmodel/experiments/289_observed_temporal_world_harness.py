"""Round 289 sealed noisy structured-observation to temporal physics audit."""
import hashlib,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.observed_temporal_world import initialize_observed_temporal_world,step_observed_temporal_world
from src.spatial_rigid_body_dynamics import initialize_spatial_rigid_body
from src.structured_contact_tracker import update_structured_contact_tracker
from src.sealed_evaluation import canonical
def run(q=np.eye(3),origin=np.zeros(3),reverse=False):
 rng=np.random.default_rng(28901);body=initialize_spatial_rigid_body(q@np.zeros(3)+origin,q@np.eye(3),q@np.array([.5,0,-1.]),np.zeros(3));state=initialize_observed_temporal_world([body]);mapping={};swaps=0;trans=[];free=0;reacquire=False
 for step in range(40):
  world=state["temporal_world"];b=world["bodies"][0];p=np.asarray(b["pose"]["position"]);r=np.asarray(b["pose"]["rotation"]);labels=[] if 15<=step<=16 else ["A"]+(["B"]if step>=25 else[]);d=[]
  for label in labels:
   anchor=np.array([0.,0,0.])if label=="A"else np.array([.4,0,0]);point=p+r@anchor+q@rng.normal(scale=.002,size=3);normal=q@np.array([0.,0.,1.])+q@rng.normal(scale=.002,size=3);normal/=np.linalg.norm(normal);gap=(.004 if label=="A"else .04)+rng.normal(scale=.0005);d.append({"observation_id":f"{step:03d}-{label}","body_a":0,"body_b":-1,"point_world":point,"normal_b_to_a":normal,"gap":gap,"position_std":.003,"normal_std_radians":.006,"gap_std":.0007})
  if reverse:d=d[::-1]
  force=q@np.array([0,0,-10.]);o=step_observed_temporal_world(state,[1.],np.eye(3)[None],[force],[[0,0,0]],d,.01,100.,.8)
  if o["next_observed_world"]is None:return None,trans,{"swaps":swaps,"mapping":mapping}
  assoc={x["observation_id"]:x["track_id"]for x in o["tracking_result"]["associations"]}
  for x in d:
   label=x["observation_id"].split("-")[-1];tid=assoc.get(x["observation_id"])
   if tid is None:continue
   if label not in mapping:mapping[label]=tid
   elif mapping[label]!=tid:swaps+=1
   if label=="A"and step==17:reacquire=tid==mapping["A"]
  free+=o["temporal_transition"]["route_result"]["selected_solver"]=="free_dynamics";trans.append(o);state=o["next_observed_world"]
 return state,trans,{"swaps":swaps,"mapping":mapping,"free":free,"reacquire":reacquire}
def main():
 base,bt,bm=run();ordered,ot,om=run(reverse=True);rng=np.random.default_rng(28999);q,_=np.linalg.qr(rng.normal(size=(3,3)));q[:,0]*=np.sign(np.linalg.det(q));origin=np.array([1.,-2.,.7]);framed,ft,fm=run(q,origin,True);fb=base["temporal_world"]["bodies"][0];ff=framed["temporal_world"]["bodies"][0];order_error=max(float(np.max(np.abs(base["temporal_world"]["bodies"][0]["pose"]["position"]-ordered["temporal_world"]["bodies"][0]["pose"]["position"]))),float(np.max(np.abs(base["temporal_world"]["bodies"][0]["linear_velocity_world"]-ordered["temporal_world"]["bodies"][0]["linear_velocity_world"]))));frame_error=max(float(np.max(np.abs(ff["pose"]["position"]-(q@fb["pose"]["position"]+origin)))),float(np.max(np.abs(ff["linear_velocity_world"]-q@fb["linear_velocity_world"]))),float(np.max(np.abs(ff["pose"]["rotation"]-q@fb["pose"]["rotation"]))))
 energy=max(x["temporal_transition"]["temporal_combined_energy_change"]for x in bt);diss=min(x["temporal_transition"]["temporal_constitutive_dissipation"]for x in bt);max_std=max((c["position_std"]for x in bt for c in x["tracking_result"]["contacts"]),default=0.);conservative=all(0<=c["gap"]<=c["gap_mean"]for x in bt for c in x["tracking_result"]["contacts"])
 # Prepare an ambiguous prior tracker without advancing physics.
 amb_state=initialize_observed_temporal_world([initialize_spatial_rigid_body([0,0,0],np.eye(3),[0,0,0],[0,0,0])]);body=amb_state["temporal_world"]["bodies"][0];initial=[{"observation_id":"x","body_a":0,"body_b":-1,"point_world":[-.01,0,0],"normal_b_to_a":[0,0,1],"gap":.01,"position_std":.01,"normal_std_radians":.01,"gap_std":.001},{"observation_id":"y","body_a":0,"body_b":-1,"point_world":[.01,0,0],"normal_b_to_a":[0,0,1],"gap":.01,"position_std":.01,"normal_std_radians":.01,"gap_std":.001}];amb_state["tracker"]=update_structured_contact_tracker(amb_state["tracker"],[body],initial)["next_tracker"];middle=[{"observation_id":"middle","body_a":0,"body_b":-1,"point_world":[0,0,0],"normal_b_to_a":[0,0,1],"gap":.01,"position_std":.01,"normal_std_radians":.01,"gap_std":.001}];ambiguity=step_observed_temporal_world(amb_state,[1.],np.eye(3)[None],[[0,0,0]],[[0,0,0]],middle,.01,100,.8);amb_atomic=ambiguity["status"]=="abstained_observation_ambiguity"and ambiguity["next_observed_world"]is None and amb_state["step"]==0
 uncertain=[{"observation_id":"u","body_a":0,"body_b":-1,"point_world":[0,0,0],"normal_b_to_a":[0,0,1],"gap":.01,"position_std":.1,"normal_std_radians":.1,"gap_std":.1}];uncertainty=step_observed_temporal_world(initialize_observed_temporal_world([body]),[1.],np.eye(3)[None],[[0,0,0]],[[0,0,0]],uncertain,.01,100,.8);unc_atomic=uncertainty["status"]=="abstained_observation_uncertainty"and uncertainty["next_observed_world"]is None
 # Guaranteed physical routing refusal after a valid observation.
 b=base["temporal_world"]["bodies"][0];p=b["pose"]["position"];valid=[{"observation_id":"fail-A","body_a":0,"body_b":-1,"point_world":p,"normal_b_to_a":[0,0,1],"gap":.004,"position_std":.003,"normal_std_radians":.006,"gap_std":.0007}];physical=step_observed_temporal_world(base,[1.],np.eye(3)[None],[[0,0,-10]],[[0,0,0]],valid,.01,100,.8,router_policy={"bounded_mode_budget":1});phys_atomic=physical["status"]=="abstained_observed_physics"and physical["next_observed_world"]is None and base["step"]==40
 source_hash=hashlib.sha256((ROOT/"src"/"observed_temporal_world.py").read_bytes()).hexdigest();nongrant=all(not x["authority"]["execution_authorized"]for x in bt+[ambiguity,uncertainty,physical])
 gates=[("forty_noisy_observation_frames_atomically_advance",base is not None and len(bt)==40 and base["step"]==40),
        ("persistent_identity_survives_occlusion_without_swaps",bm["swaps"]==0 and bm["reacquire"]and len(bm["mapping"])==2),
        ("empty_observation_frames_advance_free_dynamics",bm["free"]==2),
        ("conservative_uncertainty_and_material_policy_are_explicit",conservative and max_std<=.02 and all(x["details"]["material_stiffness"]==100. and x["details"]["material_friction"]==.8 for x in bt)),
        ("temporal_passivity_is_preserved",energy<=2e-7 and diss>=-2e-7),
        ("detection_order_invariance_holds",order_error<=2e-10 and bm["mapping"]==om["mapping"]),
        ("world_frame_equivariance_holds",frame_error<=2e-6 and bm["mapping"]==fm["mapping"]),
        ("ambiguity_and_excess_uncertainty_are_atomic",amb_atomic and unc_atomic),
        ("certified_physics_failure_is_atomic",phys_atomic),
        ("implementation_is_hash_recorded_and_nongranting",len(source_hash)==64 and nongrant)]
 result="PASS"if all(v for _,v in gates)else"FAIL";out={"round":289,"title":"Observed temporal world","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"frames":40,"truth_to_track":bm["mapping"],"identity_swaps":bm["swaps"],"occlusion_reacquired":bm["reacquire"],"free_dynamics_frames":bm["free"],"maximum_filtered_position_std":float(max_std),"maximum_temporal_energy_change":float(energy),"minimum_temporal_dissipation":float(diss),"detection_order_error":order_error,"world_frame_error":frame_error,"ambiguity_status":ambiguity["status"],"uncertainty_status":uncertainty["status"],"physical_failure_status":physical["status"],"observed_world_sha256":source_hash,"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"Noisy structured detections can be atomically tracked and composed with certified temporal dynamics under explicit uncertainty and material policies, with order/frame invariance and refusal at every stage.","not_demonstrated":"Raw sensor adapters, learned perception, real-noise calibration, material inference, arbitrary clutter, long-horizon prediction, hardware execution, or authority."}}
 (ROOT/"data"/"round-289-observed-temporal-world.json").write_bytes(canonical(out));print(json.dumps(out,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
