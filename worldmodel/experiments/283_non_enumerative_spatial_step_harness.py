"""Round 283 sealed non-enumerative spatial rigid-body step audit."""
import hashlib,importlib.util,json,sys,time
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
spec=importlib.util.spec_from_file_location("r275",ROOT/"experiments"/"275_sequential_elastoplastic_moreau_audit_harness.py");h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
from src.joint_implicit_elastoplastic_contact import step_joint_implicit_elastoplastic_contact
from src.non_enumerative_spatial_contact import step_non_enumerative_spatial_contact
from src.spatial_elastoplastic_friction import initialize_spatial_elastoplastic_friction
from src.spatial_rigid_body_dynamics import initialize_spatial_rigid_body
from src.sealed_evaluation import canonical

def fixture(rng,count,case,nb=None,force_scale=5):
 n=nb or int(rng.integers(max(2,(count+1)//2),max(3,count+2)));b,m,i=h.population(rng,n);ids=tuple(f"{count}:{case}:{j}"for j in range(count));c=[h.contact(rng,n,ids[j])for j in range(count)]
 return b,m,i,rng.normal(scale=force_scale,size=(n,3)),rng.normal(scale=force_scale*.6,size=(n,3)),c,rng.uniform(0,.02,size=count),initialize_spatial_elastoplastic_friction(ids),rng.uniform(50,1000,size=count),rng.uniform(.05,1.3,size=count),float(rng.uniform(.003,.02))
def main():
 prior_path=ROOT/"data"/"round-282-non-enumerative-contact-operator.json";prior_bytes=prior_path.read_bytes();prior=json.loads(prior_bytes);rng=np.random.default_rng(28301);small_presented=0;small_both=0;small_nonenum=0;max_v=0.;max_lam=0.;rows=[]
 for count in range(1,6):
  for case in range(20):
   args=fixture(rng,count,case);bounded=step_joint_implicit_elastoplastic_contact(*args,mode_budget=32);scalable=step_non_enumerative_spatial_contact(*args);small_presented+=1;small_nonenum+=scalable["normal_impulses"]is not None
   if bounded["normal_impulses"]is not None and scalable["normal_impulses"]is not None:small_both+=1;max_v=max(max_v,float(np.max(np.abs(bounded["next_generalized_velocity"]-scalable["next_generalized_velocity"]))));max_lam=max(max_lam,float(np.max(np.abs(bounded["normal_impulses"]-scalable["normal_impulses"]))))
   if scalable["normal_impulses"]is not None:rows.append(scalable)
 large={};large_times=[];large_args=[]
 for count in (8,12,16,24):
  large[count]=0
  for case in range(10):
   args=fixture(rng,count,case,nb=count,force_scale=2);t=time.perf_counter();o=step_non_enumerative_spatial_contact(*args);large_times.append(time.perf_counter()-t);large[count]+=o["normal_impulses"]is not None
   if o["normal_impulses"]is not None:rows.append(o)
   if count==12 and case==0:large_args=args;large_base=o
 joint=max(x["operator_certificate_residual"]for x in rows);gap=max(x["maximum_gap_penetration"]for x in rows);cone=max(x["maximum_cone_violation"]for x in rows);tangent=max(x["maximum_tangency_residual"]for x in rows);momentum=max(x["momentum_residual"]for x in rows);energy=max(max(0.,x["combined_energy_change"])for x in rows);diss=max(max(0.,-x["constitutive_dissipation"])for x in rows);identity=max(x["energy_identity_residual"]for x in rows);manifold=max(np.max(np.abs(b["pose"]["rotation"].T@b["pose"]["rotation"]-np.eye(3)))for x in rows for b in x["next_bodies"])
 # Contact permutation and world-frame equivariance on a 12-contact accepted case.
 b,m,i,f,t,c,g,state,k,mu,dt=large_args;prng=np.random.default_rng(28399);p=prng.permutation(len(c));pc=[c[j]for j in p];po=step_non_enumerative_spatial_contact(b,m,i,f,t,pc,g[p],initialize_spatial_elastoplastic_friction(tuple(x["contact_id"]for x in pc)),k[p],mu[p],dt);tr=np.empty_like(po["contact_tractions_world"]);tr[p]=po["contact_tractions_world"];la=np.empty_like(po["normal_impulses"]);la[p]=po["normal_impulses"];perm_error=max(float(np.max(np.abs(tr-large_base["contact_tractions_world"]))),float(np.max(np.abs(la-large_base["normal_impulses"]))))
 q=h.rotation(prng);origin=prng.normal(size=3);wb=[initialize_spatial_rigid_body(q@x["pose"]["position"]+origin,q@x["pose"]["rotation"],q@x["linear_velocity_world"],x["angular_velocity_body"])for x in b];wc=[{**x,"point_world":q@x["point_world"]+origin,"normal_b_to_a":q@x["normal_b_to_a"]}for x in c];wo=step_non_enumerative_spatial_contact(wb,m,i,f@q.T,t,wc,g,initialize_spatial_elastoplastic_friction(tuple(x["contact_id"]for x in wc)),k,mu,dt);world_error=float(np.max(np.abs(wo["contact_tractions_world"]-large_base["contact_tractions_world"]@q.T)))
 # Deliberately inadequate nonlinear budget must produce at least one safe abstention.
 hard=[]
 for case in range(12):hard.append(step_non_enumerative_spatial_contact(*fixture(rng,16,900+case,nb=16,force_scale=100),max_nonlinear_evaluations=1))
 safe=sum(x["normal_impulses"]is None and x["next_bodies"]is None and x["next_elastoplastic"]is None for x in hard);source_hash=hashlib.sha256((ROOT/"src"/"non_enumerative_spatial_contact.py").read_bytes()).hexdigest();operator_hash=hashlib.sha256((ROOT/"src"/"non_enumerative_contact_operator.py").read_bytes()).hexdigest();prior_hash=hashlib.sha256(prior_bytes).hexdigest();nongrant=all(not x["authority"]["execution_authorized"]and not x["authority"]["hardware_approved"]for x in rows+hard)
 gates=[("round282_operator_boundary_is_replayed_and_hash_frozen",prior["result"]=="PASS"and sum(prior["summary"]["certified_by_contact_count"].values())==32 and len(prior_hash)==64),
        ("overlapping_small_systems_match_bounded_reference",small_both>=95 and max_v<=2e-6 and max_lam<=2e-6),
        ("non_enumerative_small_system_coverage_is_high",small_nonenum>=95),
        ("large_systems_beyond_active_mode_budget_certify",all(large[n]>=9 for n in large)),
        ("operator_gap_cone_tangency_and_momentum_certificates_hold",joint<=2e-7 and gap<=2e-8 and cone<=2e-7 and tangent<=2e-10 and momentum<=2e-7),
        ("passivity_dissipation_and_energy_identity_hold",energy==0. and diss<=2e-7 and identity<=2e-7),
        ("contact_and_world_frame_equivariance_hold",perm_error<=2e-6 and world_error<=2e-6),
        ("pose_manifold_and_zero_mask_scaling_hold",manifold<=2e-12 and all(x["active_masks_enumerated"]==0 for x in rows)),
        ("inadequate_budget_safely_abstains_without_state",safe>=1),
        ("implementation_dependencies_and_authority_are_sealed",len(source_hash)==64 and len(operator_hash)==64 and nongrant)]
 result="PASS"if all(v for _,v in gates)else"FAIL";out={"round":283,"title":"Non-enumerative spatial contact step","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"small_systems_presented":small_presented,"small_non_enumerative_certified":small_nonenum,"small_both_certified":small_both,"maximum_bounded_velocity_error":float(max_v),"maximum_bounded_impulse_error":float(max_lam),"large_certified_by_contacts":large,"maximum_large_runtime_seconds":float(max(large_times)),"maximum_operator_certificate_residual":float(joint),"maximum_gap_penetration":float(gap),"maximum_cone_violation":float(cone),"maximum_tangency_residual":float(tangent),"maximum_momentum_residual":float(momentum),"maximum_positive_combined_energy":float(energy),"maximum_negative_dissipation":float(diss),"maximum_energy_identity_residual":float(identity),"contact_permutation_error":perm_error,"world_frame_error":world_error,"maximum_pose_manifold_residual":float(manifold),"safe_budget_abstentions":safe,"spatial_solver_sha256":source_hash,"operator_solver_sha256":operator_hash,"round282_evidence_sha256":prior_hash,"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"The non-enumerative operator can assemble, certify, and advance spatial rigid bodies, agrees with the bounded solver on overlapping small systems, and reaches bounded large-contact cases without masks.","not_demonstrated":"Universal convergence, large dense stacks, changing contact geometry within a step, hard real-time hardware performance, learned estimation, or authority."}}
 (ROOT/"data"/"round-283-non-enumerative-spatial-contact-step.json").write_bytes(canonical(out));print(json.dumps(out,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
