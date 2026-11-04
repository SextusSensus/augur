"""Round 286 sealed temporal changing-contact world audit."""
import hashlib,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.contact_memory_reconciliation import reconcile_contact_memory
from src.spatial_rigid_body_dynamics import initialize_spatial_rigid_body
from src.temporal_contact_world import initialize_temporal_contact_world,step_temporal_contact_world
from src.sealed_evaluation import canonical

def rotation(seed=286):
 r=np.random.default_rng(seed);q,_=np.linalg.qr(r.normal(size=(3,3)));q[:,0]*=np.sign(np.linalg.det(q));return q
def rollout(q=np.eye(3),origin=np.zeros(3),reverse=False):
 body=initialize_spatial_rigid_body(q@np.zeros(3)+origin,q@np.eye(3),q@np.array([1.,0.,-1.]),np.zeros(3));world=initialize_temporal_contact_world([body]);transitions=[];born=[];released=[];max_tangent=0.;min_diss=np.inf;max_energy=-np.inf;release_energy=0.;routes={}
 for step in range(50):
  angle=.01*step;na=q@np.array([np.sin(angle),0.,np.cos(angle)]);nb=q@(np.array([.2,0,.98])/np.linalg.norm([.2,0,.98]));pos=world["bodies"][0]["pose"]["position"]
  ca={"contact_id":"A","body_a":0,"body_b":-1,"point_world":pos.copy(),"normal_b_to_a":na};cb={"contact_id":"B","body_a":0,"body_b":-1,"point_world":pos+q@np.array([0.,.3,0.]),"normal_b_to_a":nb}
  if step<15:contacts=[ca];g=[0.];force=-10*na
  elif step<25:contacts=[ca,cb];g=[0.,.05];force=-10*na
  elif step<30:contacts=[cb];g=[0.];force=-10*nb
  elif step<35:contacts=[];g=[];force=np.zeros(3)
  else:contacts=[ca];g=[0.];force=-10*na
  if reverse and len(contacts)>1:contacts=contacts[::-1];g=g[::-1]
  stiffness=np.full(len(contacts),100.);friction=np.full(len(contacts),.8);out=step_temporal_contact_world(world,[1.],np.eye(3)[None],[force],[[0,0,0]],contacts,g,stiffness,friction,.01)
  if out["next_world"]is None:return None,transitions
  transitions.append(out);born.extend(out["lifecycle"]["born"]);released.extend(out["lifecycle"]["released"]);release_energy+=out["lifecycle"]["released_stored_energy"];min_diss=min(min_diss,out["temporal_constitutive_dissipation"]);max_energy=max(max_energy,out["temporal_combined_energy_change"]);routes[out["route_result"]["selected_solver"]]=routes.get(out["route_result"]["selected_solver"],0)+1
  for c in out["next_world"]["elastoplastic"]["contacts"]:
   if c["normal_world"]is not None:max_tangent=max(max_tangent,abs(float(np.asarray(c["normal_world"])@np.asarray(c["elastic_displacement_world"]))))
  world=out["next_world"]
 return world,{"transitions":transitions,"born":born,"released":released,"release_energy":release_energy,"minimum_dissipation":min_diss,"maximum_energy":max_energy,"maximum_tangency":max_tangent,"routes":routes}

def main():
 base,record=rollout();replay,replay_record=rollout();q=rotation();origin=np.array([2.,-1.,.5]);framed,framed_record=rollout(q,origin,True);final=base["bodies"][0];rfinal=replay["bodies"][0];ffinal=framed["bodies"][0];replay_error=max(float(np.max(np.abs(final["pose"]["position"]-rfinal["pose"]["position"]))),float(np.max(np.abs(final["linear_velocity_world"]-rfinal["linear_velocity_world"]))));frame_error=max(float(np.max(np.abs(ffinal["pose"]["position"]-(q@final["pose"]["position"]+origin)))),float(np.max(np.abs(ffinal["linear_velocity_world"]-q@final["linear_velocity_world"]))),float(np.max(np.abs(ffinal["pose"]["rotation"]-q@final["pose"]["rotation"]))))
 # A released identity must be born with zero memory on re-entry.
 rec=reconcile_contact_memory(base["elastoplastic"],("A","C"));new=rec["memory"]["contacts"][1];zero_birth=new["regime"]=="separate"and new["stored_energy"]==0 and np.array_equal(new["elastic_displacement_world"],np.zeros(3))
 # Force a cross-check disagreement; temporal state must remain atomic.
 pos=base["bodies"][0]["pose"]["position"];c=[{"contact_id":"A","body_a":0,"body_b":-1,"point_world":pos,"normal_b_to_a":np.array([0.,0.,1.])}];failure=step_temporal_contact_world(base,[1.],np.eye(3)[None],[[0,0,-10]],[[0,0,0]],c,[0.],[100.],[.8],.01,crosscheck_tolerance=1e-30);atomic=failure["next_world"]is None and failure["status"]=="abstained_temporal_contact_transition"and base["step"]==50
 ages=[x["next_world"]["elastoplastic"]["contacts"][0]["age_steps"]for x in record["transitions"][:15]];manifold=max(float(np.max(np.abs(x["next_world"]["bodies"][0]["pose"]["rotation"].T@x["next_world"]["bodies"][0]["pose"]["rotation"]-np.eye(3))))for x in record["transitions"]);source_hash=hashlib.sha256((ROOT/"src"/"temporal_contact_world.py").read_bytes()).hexdigest();reconcile_hash=hashlib.sha256((ROOT/"src"/"contact_memory_reconciliation.py").read_bytes()).hexdigest();nongrant=all(not x["authority"]["execution_authorized"]for x in record["transitions"]+[failure])
 gates=[("fifty_step_changing_geometry_rollout_certifies",base is not None and len(record["transitions"])==50 and base["step"]==50),
        ("birth_retention_release_and_reentry_are_observed",record["born"].count("A")==2 and "B"in record["born"]and "A"in record["released"]and "B"in record["released"]),
        ("retained_contact_age_and_tangent_memory_are_consistent",ages==list(range(1,16))and record["maximum_tangency"]<=2e-10),
        ("new_identity_has_zero_constitutive_memory",zero_birth),
        ("released_stored_energy_is_explicit_nonnegative_dissipation",record["release_energy"]>0 and record["minimum_dissipation"]>=-2e-7 and record["maximum_energy"]<=2e-7),
        ("complete_separation_uses_free_dynamics_branch",record["routes"].get("free_dynamics",0)==5),
        ("rollout_replay_is_deterministic",replay_error==0.),
        ("world_frame_and_observation_reordering_are_equivariant",frame_error<=2e-6),
        ("failed_routing_is_atomic_and_pose_manifold_holds",atomic and manifold<=2e-12),
        ("implementation_is_hash_recorded_and_nongranting",len(source_hash)==64 and len(reconcile_hash)==64 and nongrant)]
 result="PASS"if all(v for _,v in gates)else"FAIL";out={"round":286,"title":"Temporal changing-contact world","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"rollout_steps":50,"birth_events":record["born"],"release_events":record["released"],"released_stored_energy":float(record["release_energy"]),"minimum_temporal_dissipation":float(record["minimum_dissipation"]),"maximum_temporal_combined_energy_change":float(record["maximum_energy"]),"maximum_memory_tangency_residual":float(record["maximum_tangency"]),"route_counts":record["routes"],"replay_error":replay_error,"world_frame_and_reorder_error":frame_error,"maximum_pose_manifold_residual":manifold,"forced_failure_status":failure["status"],"temporal_world_sha256":source_hash,"memory_reconciliation_sha256":reconcile_hash,"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"Structured contact observations can drive an atomic temporal world state with identity-based birth/retention/release, transported constitutive memory, free separation, deterministic replay, and certified routed dynamics.","not_demonstrated":"Contact discovery from sensors, identity inference, occlusion handling, uncertain geometry, long-horizon learned prediction, real-time hardware execution, or authority."}}
 (ROOT/"data"/"round-286-temporal-changing-contact-world.json").write_bytes(canonical(out));print(json.dumps(out,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
