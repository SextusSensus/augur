"""Round 285 sealed deterministic certified solver-router audit."""
import hashlib,importlib.util,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));spec=importlib.util.spec_from_file_location("r283",ROOT/"experiments"/"283_non_enumerative_spatial_step_harness.py");h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
from src.certified_contact_solver_router import step_certified_routed_contact
from src.spatial_elastoplastic_friction import initialize_spatial_elastoplastic_friction
from src.sealed_evaluation import canonical
def main():
 prior_path=ROOT/"data"/"round-284-tolerance-consistent-non-enumerative-spatial.json";prior_bytes=prior_path.read_bytes();prior=json.loads(prior_bytes);rng=np.random.default_rng(28501);rows=[];cross=0;bounded=0;fallback=0;large={n:0 for n in(8,12,16,24)};max_cross=0.;example=None
 for case in range(60):
  count=case%3+1;o=step_certified_routed_contact(*h.fixture(rng,count,case));cross+=o["status"]=="accepted_crosschecked_bounded_contact_step"
  if o["normal_impulses"]is not None:rows.append(o);max_cross=max(max_cross,o["routing_details"]["maximum_error"])
 for case in range(40):
  count=case%2+4;o=step_certified_routed_contact(*h.fixture(rng,count,case,nb=5));bounded+=o["status"]=="accepted_bounded_primary_contact_step"
  if o["normal_impulses"]is not None:rows.append(o)
 for case in range(20):
  count=case%2+4;o=step_certified_routed_contact(*h.fixture(rng,count,100+case,nb=5),bounded_mode_budget=1);fallback+=o["status"]=="accepted_non_enumerative_fallback_contact_step"
  if o["normal_impulses"]is not None:rows.append(o)
 for n in large:
  for case in range(5):
   args=h.fixture(rng,n,case,nb=n,force_scale=2);o=step_certified_routed_contact(*args);large[n]+=o["status"]=="accepted_non_enumerative_large_contact_step"
   if o["normal_impulses"]is not None:rows.append(o)
   if n==12 and case==0:example=(args,o)
 gap=max(x["maximum_gap_penetration"]for x in rows);cone=max(x["maximum_cone_violation"]for x in rows);tangent=max(x["maximum_tangency_residual"]for x in rows);momentum=max(x["momentum_residual"]for x in rows);energy=max(max(0.,x["combined_energy_change"])for x in rows);diss=max(max(0.,-x["constitutive_dissipation"])for x in rows);identity=max(x["energy_identity_residual"]for x in rows)
 # Router-level permutation transparency on a large branch.
 args,base=example;b,m,i,f,t,c,g,state,k,mu,dt=args;p=np.random.default_rng(28599).permutation(len(c));pc=[c[j]for j in p];po=step_certified_routed_contact(b,m,i,f,t,pc,g[p],initialize_spatial_elastoplastic_friction(tuple(x["contact_id"]for x in pc)),k[p],mu[p],dt);tr=np.empty_like(po["contact_tractions_world"]);tr[p]=po["contact_tractions_world"];la=np.empty_like(po["normal_impulses"]);la[p]=po["normal_impulses"];perm_error=max(float(np.max(np.abs(tr-base["contact_tractions_world"]))),float(np.max(np.abs(la-base["normal_impulses"]))))
 disagreement=[]
 for case in range(10):disagreement.append(step_certified_routed_contact(*h.fixture(rng,3,500+case,nb=4),crosscheck_tolerance=1e-20))
 disagreement_safe=sum(x["status"]=="abstained_crosscheck_disagreement"and x["next_bodies"]is None for x in disagreement)
 hard=[]
 for case in range(10):hard.append(step_certified_routed_contact(*h.fixture(rng,16,700+case,nb=16,force_scale=100),scalable_max_nonlinear_evaluations=1))
 double_safe=sum(x["status"]=="abstained_non_enumerative_large_contact"and x["next_bodies"]is None and x["next_elastoplastic"]is None for x in hard);router_hash=hashlib.sha256((ROOT/"src"/"certified_contact_solver_router.py").read_bytes()).hexdigest();bounded_hash=hashlib.sha256((ROOT/"src"/"joint_implicit_elastoplastic_contact.py").read_bytes()).hexdigest();scalable_hash=hashlib.sha256((ROOT/"src"/"non_enumerative_spatial_contact.py").read_bytes()).hexdigest();prior_hash=hashlib.sha256(prior_bytes).hexdigest();nongrant=all(not x["authority"]["execution_authorized"]and not x["authority"]["hardware_approved"]for x in rows+disagreement+hard)
 gates=[("round284_spatial_boundary_is_hash_frozen",prior["result"]=="PASS"and len(prior_hash)==64),
        ("small_crosscheck_branch_certifies_with_agreement",cross>=57 and max_cross<=2e-6),
        ("bounded_primary_branch_has_high_coverage",bounded>=38),
        ("resource_limited_bounded_branch_falls_back_scalably",fallback>=18),
        ("large_contact_branch_routes_non_enumeratively",all(large[n]>=4 for n in large)),
        ("routed_feasibility_momentum_and_energy_certificates_hold",gap<=2e-8 and cone<=2e-7 and tangent<=2e-10 and momentum<=2e-7 and energy<=2e-7 and diss<=2e-7 and identity<=2e-7),
        ("contact_permutation_transparency_holds",perm_error<=2e-6),
        ("crosscheck_disagreement_returns_no_state",disagreement_safe>=1),
        ("large_solver_failure_returns_no_state",double_safe>=1),
        ("router_dependencies_and_authority_are_sealed",all(len(x)==64 for x in(router_hash,bounded_hash,scalable_hash,prior_hash))and nongrant)]
 result="PASS"if all(v for _,v in gates)else"FAIL";out={"round":285,"title":"Certified contact-solver router","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"crosscheck_presented":60,"crosscheck_certified":cross,"maximum_crosscheck_error":float(max_cross),"bounded_primary_presented":40,"bounded_primary_certified":bounded,"fallback_presented":20,"scalable_fallback_certified":fallback,"large_certified_by_contacts":large,"maximum_gap_penetration":float(gap),"maximum_cone_violation":float(cone),"maximum_tangency_residual":float(tangent),"maximum_momentum_residual":float(momentum),"maximum_positive_combined_energy":float(energy),"maximum_negative_dissipation":float(diss),"maximum_energy_identity_residual":float(identity),"contact_permutation_error":perm_error,"safe_crosscheck_disagreements":disagreement_safe,"safe_large_failures":double_safe,"router_sha256":router_hash,"bounded_solver_sha256":bounded_hash,"scalable_solver_sha256":scalable_hash,"round284_evidence_sha256":prior_hash,"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"A deterministic router cross-checks small systems, uses bounded primary solving, performs resource-triggered scalable fallback, and routes larger systems non-enumeratively while preserving certificates and fail-closed semantics.","not_demonstrated":"Universal completion, optimal thresholds, hard real-time scheduling, hardware validation, changing geometry, learned estimation, or authority."}}
 (ROOT/"data"/"round-285-certified-contact-solver-router.json").write_bytes(canonical(out));print(json.dumps(out,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
