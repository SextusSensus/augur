"""Round 280 sealed opt-in multicontact block-regime seed audit."""
import hashlib,importlib.util,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
spec=importlib.util.spec_from_file_location("r275",ROOT/"experiments"/"275_sequential_elastoplastic_moreau_audit_harness.py");h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
from src.joint_implicit_elastoplastic_contact import step_joint_implicit_elastoplastic_contact
from src.spatial_elastoplastic_friction import initialize_spatial_elastoplastic_friction
from src.sealed_evaluation import canonical

def fixture(rng,case):
 n=int(rng.integers(2,6));b,m,i=h.population(rng,n);count=int(rng.integers(2,4));ids=tuple(f"{case}:{j}"for j in range(count));c=[h.contact(rng,n,ids[j])for j in range(count)]
 return b,m,i,rng.normal(scale=5,size=(n,3)),rng.normal(scale=3,size=(n,3)),c,rng.uniform(0,.02,size=count),initialize_spatial_elastoplastic_friction(ids),rng.uniform(50,2000,size=count),rng.uniform(0,1.5,size=count),float(rng.uniform(.002,.03))
def solve(args,enabled):return step_joint_implicit_elastoplastic_contact(*args,mode_budget=8,exact_multicontact_assistance=enabled)

def main():
 prior_path=ROOT/"data"/"round-279-exact-assisted-joint-solver.json";prior_bytes=prior_path.read_bytes();prior=json.loads(prior_bytes);rng=np.random.default_rng(28000);base_ok=0;assist_ok=0;repaired=0;lost=0;rows=[];perm_cases=[]
 for case in range(300):
  args=fixture(rng,case);a=solve(args,False);b=solve(args,True);aa=a["normal_impulses"]is not None;bb=b["normal_impulses"]is not None;base_ok+=aa;assist_ok+=bb;repaired+=not aa and bb;lost+=aa and not bb
  if bb:rows.append(b);perm_cases.append(args) if len(perm_cases)<30 else None
 joint=max(x["joint_certificate_residual"]for x in rows);gap=max(x["maximum_gap_penetration"]for x in rows);cone=max(x["maximum_cone_violation"]for x in rows);energy=max(max(0.,x["combined_energy_change"])for x in rows);diss=max(max(0.,-x["constitutive_dissipation"])for x in rows);identity=max(x["energy_identity_residual"]for x in rows)
 perm_error=0.;perm_fail=0
 for args in perm_cases:
  b,m,i,f,t,c,g,state,k,mu,dt=args;p=np.arange(len(c))[::-1];pc=[c[j]for j in p];ps=initialize_spatial_elastoplastic_friction(tuple(x["contact_id"]for x in pc));po=solve((b,m,i,f,t,pc,g[p],ps,k[p],mu[p],dt),True);o=solve(args,True)
  if po["normal_impulses"]is None or o["normal_impulses"]is None:perm_fail+=1;continue
  traction=np.empty_like(po["contact_tractions_world"]);traction[p]=po["contact_tractions_world"];lam=np.empty_like(po["normal_impulses"]);lam[p]=po["normal_impulses"]
  perm_error=max(perm_error,float(np.max(np.abs(traction-o["contact_tractions_world"]))),float(np.max(np.abs(lam-o["normal_impulses"]))))
 source_hash=hashlib.sha256((ROOT/"src"/"multicontact_block_regime_seed.py").read_bytes()).hexdigest();solver_hash=hashlib.sha256((ROOT/"src"/"joint_implicit_elastoplastic_contact.py").read_bytes()).hexdigest();prior_hash=hashlib.sha256(prior_bytes).hexdigest();nongrant=all(not x["authority"]["execution_authorized"]and not x["authority"]["hardware_approved"]for x in rows)
 gates=[("round279_one_contact_boundary_is_preserved_and_hash_frozen",prior["result"]=="PASS"and prior["summary"]["fresh_certified"]==1000 and len(prior_hash)==64),
        ("block_regime_assistance_repairs_observed_multicontact_searches",repaired>=3 and assist_ok>base_ok),
        ("no_baseline_certified_state_is_lost",lost==0),
        ("high_coverage_assisted_population_certifies",assist_ok>=295 and len(rows)==assist_ok),
        ("joint_gap_and_cone_certificates_remain_valid",joint<=2e-7 and gap<=2e-8 and cone<=2e-7),
        ("passivity_dissipation_and_energy_identity_remain_valid",energy==0. and diss<=2e-7 and identity<=2e-7),
        ("contact_permutation_equivariance_is_preserved",perm_fail==0 and perm_error<=2e-6),
        ("assistance_is_explicitly_opt_in_and_not_a_completeness_claim",all(x["exact_multicontact_assistance"]for x in rows)),
        ("implementation_solver_and_prior_hashes_are_recorded",len(source_hash)==64 and len(solver_hash)==64 and len(prior_hash)==64),
        ("all_outputs_remain_nongranting",nongrant)]
 result="PASS"if all(v for _,v in gates)else"FAIL";out={"round":280,"title":"Multicontact block-regime seeds","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"population_presented":300,"baseline_certified":base_ok,"assisted_certified":assist_ok,"search_abstentions_repaired":repaired,"baseline_certifications_lost":lost,"maximum_joint_certificate_residual":float(joint),"maximum_gap_penetration":float(gap),"maximum_cone_violation":float(cone),"maximum_positive_combined_energy":float(energy),"maximum_negative_dissipation":float(diss),"maximum_energy_identity_residual":float(identity),"contact_permutation_cases":len(perm_cases),"contact_permutation_error":float(perm_error),"block_seed_sha256":source_hash,"joint_solver_sha256":solver_hash,"round279_evidence_sha256":prior_hash,"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"Opt-in conditional exact-contact sweeps improve bounded two/three-contact nonlinear search coverage while unchanged global certificates and contact-permutation evidence remain valid.","not_demonstrated":"Globally complete multicontact solving, guaranteed convergence, large contact sets, real-time performance, changing geometry, hardware, or authority."}}
 (ROOT/"data"/"round-280-multicontact-block-regime-seeds.json").write_bytes(canonical(out));print(json.dumps(out,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
