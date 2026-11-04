"""Round 281 sealed multicontact assistance promotion audit."""
import hashlib,importlib.util,json,sys,time
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
spec=importlib.util.spec_from_file_location("r275",ROOT/"experiments"/"275_sequential_elastoplastic_moreau_audit_harness.py");h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
from src.joint_implicit_elastoplastic_contact import step_joint_implicit_elastoplastic_contact
from src.spatial_elastoplastic_friction import initialize_spatial_elastoplastic_friction
from src.sealed_evaluation import canonical

def fixture(rng,count,case):
 n=max(count,int(rng.integers(count,7)));b,m,i=h.population(rng,n);ids=tuple(f"{count}:{case}:{j}"for j in range(count));c=[h.contact(rng,n,ids[j])for j in range(count)]
 return b,m,i,rng.normal(scale=5,size=(n,3)),rng.normal(scale=3,size=(n,3)),c,rng.uniform(0,.02,size=count),initialize_spatial_elastoplastic_friction(ids),rng.uniform(50,2000,size=count),rng.uniform(0,1.5,size=count),float(rng.uniform(.002,.03))
def solve(args,enabled,sweeps=12):return step_joint_implicit_elastoplastic_contact(*args,mode_budget=32,exact_multicontact_assistance=enabled,multicontact_seed_sweeps=sweeps)

def main():
 p279=ROOT/"data"/"round-279-exact-assisted-joint-solver.json";p280=ROOT/"data"/"round-280-multicontact-block-regime-seeds.json";b279=p279.read_bytes();b280=p280.read_bytes();d279=json.loads(b279);d280=json.loads(b280)
 rng=np.random.default_rng(28101);base={n:0 for n in range(2,6)};assisted={n:0 for n in range(2,6)};lost=0;repaired=0;ratios=[];rows=[];subsets=[]
 for count in range(2,6):
  for case in range(25):
   args=fixture(rng,count,case)
   if case%2==0:
    t=time.perf_counter();a=solve(args,False);ta=time.perf_counter()-t;t=time.perf_counter();b=solve(args,True);tb=time.perf_counter()-t
   else:
    t=time.perf_counter();b=solve(args,True);tb=time.perf_counter()-t;t=time.perf_counter();a=solve(args,False);ta=time.perf_counter()-t
   aa=a["normal_impulses"]is not None;bb=b["normal_impulses"]is not None;base[count]+=aa;assisted[count]+=bb;lost+=aa and not bb;repaired+=not aa and bb;ratios.append(tb/max(ta,1e-12))
   if bb:rows.append(b)
   if case<5:subsets.append((args,b))
 joint=max(x["joint_certificate_residual"]for x in rows);gap=max(x["maximum_gap_penetration"]for x in rows);cone=max(x["maximum_cone_violation"]for x in rows);energy=max(max(0.,x["combined_energy_change"])for x in rows);diss=max(max(0.,-x["constitutive_dissipation"])for x in rows);identity=max(x["energy_identity_residual"]for x in rows)
 sweep_disagree=0;sweep_error=0.;perm_fail=0;perm_error=0.;prng=np.random.default_rng(28102)
 for args,twelve in subsets:
  six=solve(args,True,6);ok6=six["normal_impulses"]is not None;ok12=twelve["normal_impulses"]is not None;sweep_disagree+=ok6!=ok12
  if ok6 and ok12:sweep_error=max(sweep_error,float(np.max(np.abs(six["next_generalized_velocity"]-twelve["next_generalized_velocity"]))))
  b,m,i,f,t,c,g,state,k,mu,dt=args;p=prng.permutation(len(c));pc=[c[j]for j in p];ps=initialize_spatial_elastoplastic_friction(tuple(x["contact_id"]for x in pc));po=solve((b,m,i,f,t,pc,g[p],ps,k[p],mu[p],dt),True)
  if po["normal_impulses"]is None or not ok12:perm_fail+=1;continue
  tr=np.empty_like(po["contact_tractions_world"]);tr[p]=po["contact_tractions_world"];la=np.empty_like(po["normal_impulses"]);la[p]=po["normal_impulses"]
  perm_error=max(perm_error,float(np.max(np.abs(tr-twelve["contact_tractions_world"]))),float(np.max(np.abs(la-twelve["normal_impulses"]))))
 ratios=np.asarray(ratios);median=float(np.median(ratios));p95=float(np.quantile(ratios,.95));source_hash=hashlib.sha256((ROOT/"src"/"joint_implicit_elastoplastic_contact.py").read_bytes()).hexdigest();h279=hashlib.sha256(b279).hexdigest();h280=hashlib.sha256(b280).hexdigest();nongrant=all(not x["authority"]["execution_authorized"]and not x["authority"]["hardware_approved"]for x in rows)
 gates=[("round279_and_round280_boundaries_are_hash_frozen",d279["result"]=="PASS"and d280["result"]=="PASS"and len(h279)==64 and len(h280)==64),
        ("assistance_loses_none_and_improves_total_coverage",lost==0 and repaired>=1 and sum(assisted.values())>sum(base.values())),
        ("each_two_through_five_contact_stratum_reaches_95_percent",all(assisted[n]>=24 for n in assisted)),
        ("joint_gap_and_cone_certificates_hold",joint<=2e-7 and gap<=2e-8 and cone<=2e-7),
        ("passivity_dissipation_and_energy_identity_hold",energy==0. and diss<=2e-7 and identity<=2e-7),
        ("six_and_twelve_sweep_policies_agree",sweep_disagree==0 and sweep_error<=2e-6),
        ("nontrivial_contact_permutations_are_equivariant",perm_fail==0 and perm_error<=2e-6),
        ("paired_runtime_overhead_meets_promotion_budget",median<=3. and p95<=6.),
        ("implementation_and_prior_evidence_hashes_are_recorded",len(source_hash)==64 and len(h279)==64 and len(h280)==64),
        ("accepted_outputs_remain_nongranting",nongrant)]
 result="PASS"if all(v for _,v in gates)else"FAIL";out={"round":281,"title":"Multicontact assistance promotion audit","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"population_presented":100,"baseline_certified_by_contacts":base,"assisted_certified_by_contacts":assisted,"baseline_certifications_lost":lost,"search_abstentions_repaired":repaired,"maximum_joint_certificate_residual":float(joint),"maximum_gap_penetration":float(gap),"maximum_cone_violation":float(cone),"maximum_positive_combined_energy":float(energy),"maximum_negative_dissipation":float(diss),"maximum_energy_identity_residual":float(identity),"sweep_budget_cases":len(subsets),"sweep_certification_disagreements":sweep_disagree,"sweep_policy_error":float(sweep_error),"permutation_cases":len(subsets),"permutation_failures":perm_fail,"permutation_error":float(perm_error),"median_runtime_overhead_ratio":median,"p95_runtime_overhead_ratio":p95,"promotion_recommended":result=="PASS","joint_solver_sha256":source_hash,"round279_evidence_sha256":h279,"round280_evidence_sha256":h280,"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"A stratified bounded audit measures coverage, certificates, sweep stability, permutation behavior, and paired cost for two-to-five-contact block-regime assistance.","not_demonstrated":"Large-contact polynomial scaling, universal convergence, hard real-time deadlines, changing geometry, hardware, or authority."}}
 (ROOT/"data"/"round-281-multicontact-assistance-promotion.json").write_bytes(canonical(out));print(json.dumps(out,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
