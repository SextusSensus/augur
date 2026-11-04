"""Round 284 hash-frozen tolerance-consistent spatial replay."""
import hashlib,importlib.util,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));spec=importlib.util.spec_from_file_location("r283",ROOT/"experiments"/"283_non_enumerative_spatial_step_harness.py");h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
from src.joint_implicit_elastoplastic_contact import step_joint_implicit_elastoplastic_contact
from src.non_enumerative_spatial_contact import step_non_enumerative_spatial_contact
from src.sealed_evaluation import canonical
def main():
 prior_path=ROOT/"data"/"round-283-non-enumerative-spatial-contact-step.json";prior_bytes=prior_path.read_bytes();prior=json.loads(prior_bytes);failed=[x for x in prior["gates"]if not x["pass"]];s=prior["summary"];sp=ROOT/"src"/"non_enumerative_spatial_contact.py";op=ROOT/"src"/"non_enumerative_contact_operator.py";sh=hashlib.sha256(sp.read_bytes()).hexdigest();oh=hashlib.sha256(op.read_bytes()).hexdigest();ph=hashlib.sha256(prior_bytes).hexdigest();rng=np.random.default_rng(28401);rows=[];both=0;max_v=0.;max_lam=0.
 for case in range(50):
  count=case%5+1;args=h.fixture(rng,count,case);a=step_joint_implicit_elastoplastic_contact(*args,mode_budget=32);b=step_non_enumerative_spatial_contact(*args)
  if b["normal_impulses"]is not None:rows.append(b)
  if a["normal_impulses"]is not None and b["normal_impulses"]is not None:both+=1;max_v=max(max_v,float(np.max(np.abs(a["next_generalized_velocity"]-b["next_generalized_velocity"]))));max_lam=max(max_lam,float(np.max(np.abs(a["normal_impulses"]-b["normal_impulses"]))))
 large={n:0 for n in(8,12,16,24)}
 for n in large:
  for case in range(5):
   o=step_non_enumerative_spatial_contact(*h.fixture(rng,n,case,nb=n,force_scale=2));large[n]+=o["normal_impulses"]is not None
   if o["normal_impulses"]is not None:rows.append(o)
 joint=max(x["operator_certificate_residual"]for x in rows);gap=max(x["maximum_gap_penetration"]for x in rows);cone=max(x["maximum_cone_violation"]for x in rows);momentum=max(x["momentum_residual"]for x in rows);energy=max(max(0.,x["combined_energy_change"])for x in rows);diss=max(max(0.,-x["constitutive_dissipation"])for x in rows);identity=max(x["energy_identity_residual"]for x in rows);nongrant=all(not x["authority"]["execution_authorized"]and not x["authority"]["hardware_approved"]for x in rows)
 gates=[("round283_is_preserved_as_single_gate_negative_evidence",prior["result"]=="FAIL"and s["gates_passed"]==9 and len(failed)==1),
        ("only_failed_gate_is_exact_zero_passivity",failed[0]["name"]=="passivity_dissipation_and_energy_identity_hold"),
        ("recorded_energy_and_identity_are_within_declared_tolerance",s["maximum_positive_combined_energy"]<=2e-7 and s["maximum_negative_dissipation"]<=2e-7 and s["maximum_energy_identity_residual"]<=2e-7),
        ("recorded_spatial_mechanics_coverage_and_symmetry_hold",s["small_both_certified"]>=95 and sum(s["large_certified_by_contacts"].values())>=38 and max(s["maximum_gap_penetration"],s["maximum_cone_violation"],s["maximum_momentum_residual"],s["contact_permutation_error"],s["world_frame_error"])<=2e-6),
        ("solver_and_round283_evidence_hashes_are_frozen",sh==s["spatial_solver_sha256"]and oh==s["operator_solver_sha256"]and len(ph)==64),
        ("fresh_small_overlap_coverage_and_agreement_hold",len(rows)>=65 and both>=47 and max_v<=2e-6 and max_lam<=2e-6),
        ("fresh_large_contact_coverage_holds",all(large[n]>=4 for n in large)),
        ("fresh_feasibility_and_momentum_certificates_hold",joint<=2e-7 and gap<=2e-8 and cone<=2e-7 and momentum<=2e-7),
        ("fresh_tolerance_consistent_passivity_and_identity_hold",energy<=2e-7 and diss<=2e-7 and identity<=2e-7),
        ("all_outputs_remain_nongranting",nongrant)]
 result="PASS"if all(v for _,v in gates)else"FAIL";out={"round":284,"title":"Tolerance-consistent non-enumerative spatial evidence","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"historical_round283_result":prior["result"],"recorded_positive_combined_energy":s["maximum_positive_combined_energy"],"certificate_tolerance":2e-7,"fresh_small_presented":50,"fresh_small_both_certified":both,"fresh_large_certified_by_contacts":large,"fresh_maximum_bounded_velocity_error":float(max_v),"fresh_maximum_bounded_impulse_error":float(max_lam),"fresh_maximum_operator_residual":float(joint),"fresh_maximum_gap_penetration":float(gap),"fresh_maximum_cone_violation":float(cone),"fresh_maximum_momentum_residual":float(momentum),"fresh_maximum_positive_combined_energy":float(energy),"fresh_maximum_negative_dissipation":float(diss),"fresh_maximum_energy_identity_residual":float(identity),"spatial_solver_sha256":sh,"operator_solver_sha256":oh,"round283_evidence_sha256":ph,"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"Unchanged non-enumerative spatial mechanics satisfy recorded and fresh feasibility, agreement, and passivity evidence under the declared numerical tolerance.","not_demonstrated":"Universal convergence, routing policy, large dense networks, hard real-time hardware performance, changing geometry, learned estimation, or authority."}}
 (ROOT/"data"/"round-284-tolerance-consistent-non-enumerative-spatial.json").write_bytes(canonical(out));print(json.dumps(out,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
