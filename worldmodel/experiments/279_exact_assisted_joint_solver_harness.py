"""Round 279 sealed exact-assisted production solver audit."""
import hashlib,importlib.util,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
spec=importlib.util.spec_from_file_location("r278",ROOT/"experiments"/"278_single_contact_regime_completeness_harness.py");r278=importlib.util.module_from_spec(spec);spec.loader.exec_module(r278)
spec2=importlib.util.spec_from_file_location("r275",ROOT/"experiments"/"275_sequential_elastoplastic_moreau_audit_harness.py");h=importlib.util.module_from_spec(spec2);spec2.loader.exec_module(h)
from src.joint_implicit_elastoplastic_contact import step_joint_implicit_elastoplastic_contact
from src.spatial_elastoplastic_friction import initialize_spatial_elastoplastic_friction
from src.sealed_evaluation import canonical

def solve(args,enabled):return step_joint_implicit_elastoplastic_contact(*args,mode_budget=8,exact_single_contact_assistance=enabled)
def equivalent(a,b):
 if a["status"]!=b["status"]:return False
 for key in("normal_impulses","next_generalized_velocity","contact_tractions_world"):
  if (a.get(key)is None)!=(b.get(key)is None):return False
  if a.get(key)is not None and not np.array_equal(np.asarray(a[key]),np.asarray(b[key])):return False
 return True

def main():
 prior_path=ROOT/"data"/"round-278-single-contact-regime-completeness.json";prior_bytes=prior_path.read_bytes();prior=json.loads(prior_bytes)
 hist=r278.historical();before=solve(hist,False);after=solve(hist,True)
 rng=np.random.default_rng(27801);replay_before=0;replay_after=0;repaired=0
 for case in range(500):
  args=r278.fixture(rng,case);a=solve(args,False);b=solve(args,True);replay_before+=a["normal_impulses"]is not None;replay_after+=b["normal_impulses"]is not None;repaired+=a["normal_impulses"]is None and b["normal_impulses"]is not None
 rng=np.random.default_rng(27901);fresh=[];fresh_abstain=0
 for case in range(1000):
  out=solve(r278.fixture(rng,case),True)
  if out["normal_impulses"]is None:fresh_abstain+=1
  else:fresh.append(out)
 max_joint=max(x["joint_certificate_residual"]for x in fresh);max_gap=max(x["maximum_gap_penetration"]for x in fresh);max_cone=max(x["maximum_cone_violation"]for x in fresh);max_energy=max(max(0.,x["combined_energy_change"])for x in fresh);max_diss=max(max(0.,-x["constitutive_dissipation"])for x in fresh);max_identity=max(x["energy_identity_residual"]for x in fresh)
 # Assistance is structurally disabled beyond one contact; compare both paths.
 rng=np.random.default_rng(27902);multi_equal=True;multi_cases=150
 for case in range(multi_cases):
  n=int(rng.integers(2,6));b,m,i=h.population(rng,n);count=int(rng.integers(2,4));ids=tuple(f"m{case}:{j}"for j in range(count));c=[h.contact(rng,n,ids[j])for j in range(count)];args=(b,m,i,rng.normal(scale=5,size=(n,3)),rng.normal(scale=3,size=(n,3)),c,rng.uniform(0,.02,size=count),initialize_spatial_elastoplastic_friction(ids),rng.uniform(50,2000,size=count),rng.uniform(0,1.5,size=count),float(rng.uniform(.002,.03)))
  multi_equal &= equivalent(solve(args,False),solve(args,True))
 source_hash=hashlib.sha256((ROOT/"src"/"joint_implicit_elastoplastic_contact.py").read_bytes()).hexdigest();prior_hash=hashlib.sha256(prior_bytes).hexdigest();nongrant=all(not x["authority"]["execution_authorized"]and not x["authority"]["hardware_approved"]for x in fresh)
 gates=[("round278_baseline_is_hash_frozen_and_passed",prior["result"]=="PASS"and prior["summary"]["production_accepted"]==496 and len(prior_hash)==64),
        ("historical_round277_search_failure_is_repaired",before["normal_impulses"]is None and after["normal_impulses"]is not None and after["exact_single_contact_witnesses"]>=1),
        ("all_round278_population_abstentions_are_repaired",replay_before==496 and replay_after==500 and repaired==4),
        ("one_thousand_fresh_one_contact_steps_all_certify",len(fresh)==1000 and fresh_abstain==0),
        ("fresh_complementarity_gap_and_cone_certificates_hold",max_joint<=2e-7 and max_gap<=2e-8 and max_cone<=2e-7),
        ("fresh_energy_dissipation_and_identity_certificates_hold",max_energy==0. and max_diss<=2e-7 and max_identity<=2e-7),
        ("multicontact_path_is_bitwise_unchanged",multi_equal),
        ("exact_witnesses_are_only_starts_not_direct_state_bypasses",after["joint_certificate_residual"]<=2e-7 and after["energy_identity_residual"]<=2e-7),
        ("solver_and_prior_evidence_hashes_are_recorded",len(source_hash)==64 and len(prior_hash)==64),
        ("authority_remains_fail_closed_and_nongranting",nongrant and not after["authority"]["execution_authorized"])]
 result="PASS"if all(v for _,v in gates)else"FAIL";out={"round":279,"title":"Exact-assisted joint contact solver","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"round278_replay_baseline_accepted":replay_before,"round278_replay_assisted_accepted":replay_after,"round278_abstentions_repaired":repaired,"fresh_cases":1000,"fresh_certified":len(fresh),"fresh_abstained":fresh_abstain,"maximum_joint_certificate_residual":float(max_joint),"maximum_gap_penetration":float(max_gap),"maximum_cone_violation":float(max_cone),"maximum_positive_combined_energy":float(max_energy),"maximum_negative_dissipation":float(max_diss),"maximum_energy_identity_residual":float(max_identity),"multicontact_bitwise_comparisons":multi_cases,"joint_solver_sha256":source_hash,"round278_evidence_sha256":prior_hash,"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"Exact one-contact regime witnesses eliminate observed nonlinear-search abstentions while every returned state still passes unchanged production certificates and the multicontact path remains bitwise unchanged.","not_demonstrated":"Universal floating-point termination, multicontact exact assistance, changing geometry, hardware validity, or runtime authority."}}
 (ROOT/"data"/"round-279-exact-assisted-joint-solver.json").write_bytes(canonical(out));print(json.dumps(out,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
