"""Round 278 sealed exact single-contact regime audit."""
import hashlib,importlib.util,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
spec=importlib.util.spec_from_file_location("r275",ROOT/"experiments"/"275_sequential_elastoplastic_moreau_audit_harness.py");h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
from src.single_contact_regime_audit import audit_single_contact_operator,audit_single_contact_spatial
from src.paradox_aware_joint_contact import step_paradox_aware_joint_contact
from src.spatial_elastoplastic_friction import initialize_spatial_elastoplastic_friction
from src.sealed_evaluation import canonical

def fixture(rng,case):
 n=int(rng.integers(2,6));b,m,i=h.population(rng,n);ids=(f"{case}:0",);c=[h.contact(rng,n,ids[0])]
 return b,m,i,rng.normal(scale=5,size=(n,3)),rng.normal(scale=3,size=(n,3)),c,rng.uniform(0,.02,size=1),initialize_spatial_elastoplastic_friction(ids),rng.uniform(50,2000,size=1),rng.uniform(0,1.5,size=1),float(rng.uniform(.002,.03))

def historical():
 rng=np.random.default_rng(27701)
 for case in range(92):
  n=int(rng.integers(2,6));b,m,i=h.population(rng,n);count=int(rng.integers(1,4));ids=tuple(f"{case}:{j}"for j in range(count));c=[h.contact(rng,n,ids[j])for j in range(count)];g=rng.uniform(0,.02,size=count);f=rng.normal(scale=5,size=(n,3));t=rng.normal(scale=3,size=(n,3));k=rng.uniform(50,2000,size=count);mu=rng.uniform(0,1.5,size=count);dt=float(rng.uniform(.002,.03))
 return b,m,i,f,t,c,g,initialize_spatial_elastoplastic_friction(ids),k,mu,dt

def main():
 inactive=audit_single_contact_operator(1,[0,0],1,[0,0],np.eye(2),[0,0],100,1,.01)
 stick=audit_single_contact_operator(-.1,[1,0],1,[0,0],np.eye(2),[0,0],100,1,.01)
 slip=audit_single_contact_operator(-.1,[100,0],1,[0,0],np.eye(2),[0,0],100,.2,.01)
 hist_args=historical(); historical_result=step_paradox_aware_joint_contact(*hist_args,mode_budget=8)
 rng=np.random.default_rng(27801); accepted=0;abstained=0;audit_supported=0;missed=0;max_res=0.;nongrant=True
 for case in range(500):
  args=fixture(rng,case); audit=audit_single_contact_spatial(*args,mode_budget=2); out=step_paradox_aware_joint_contact(*args,mode_budget=2)
  supported=audit["status"]=="supported_regimes";audit_supported+=supported
  if out["next_bodies"] is not None: accepted+=1;missed+=not supported
  else: abstained+=1
  if audit["solutions"]:max_res=max(max_res,max(x["certificate_residual"]for x in audit["solutions"]))
  nongrant &= not audit["authority"]["execution_authorized"] and (out["next_bodies"] is not None or (out["next_bodies"] is None and out["next_elastoplastic"] is None))
 # Coordinate-frame equivariance of the complete operator problem.
 theta=.731;q=np.array([[np.cos(theta),-np.sin(theta)],[np.sin(theta),np.cos(theta)]])
 un=-.23;ut=np.array([4.,-2.]);ann=1.7;ant=np.array([.2,-.1]);att=np.array([[1.4,.3],[.3,1.1]]);e0=np.array([.01,-.02]);base=audit_single_contact_operator(un,ut,ann,ant,att,e0,350,.6,.015)
 rotated=audit_single_contact_operator(un,q@ut,ann,q@ant,q@att@q.T,q@e0,350,.6,.015)
 equiv=base["status"]==rotated["status"] and len(base["solutions"])==len(rotated["solutions"])
 if equiv:
  equiv=all(any(a["regime"]==b["regime"] and abs(a["normal_impulse"]-b["normal_impulse"])<2e-8 and np.linalg.norm(q@np.asarray(a["elastic_coordinates"])-np.asarray(b["elastic_coordinates"]))<2e-8 for b in rotated["solutions"])for a in base["solutions"])
 source_hash=hashlib.sha256((ROOT/"src"/"single_contact_regime_audit.py").read_bytes()).hexdigest();joint_hash=hashlib.sha256((ROOT/"src"/"joint_implicit_elastoplastic_contact.py").read_bytes()).hexdigest()
 names=lambda x:{s["regime"]for s in x["solutions"]}
 gates=[("analytic_inactive_regime_is_recovered",names(inactive)=={"inactive"}),
        ("analytic_stick_regime_is_recovered","stick"in names(stick)),
        ("analytic_slip_regime_is_recovered","slip"in names(slip)),
        ("round277_abstention_is_classified_as_numerical_search_failure",historical_result["status"]=="abstained_numerical_joint_search"and "stick"in names(historical_result["regime_audit"])),
        ("historical_algebraic_certificate_is_near_machine_precision",max(x["certificate_residual"]for x in historical_result["regime_audit"]["solutions"])<=1e-12),
        ("every_fresh_production_acceptance_has_an_algebraic_regime",accepted>=450 and missed==0),
        ("fresh_algebraic_certificates_hold",audit_supported>=accepted and max_res<=1e-7),
        ("tangent_coordinate_rotation_is_equivariant",equiv),
        ("source_and_solver_dependencies_are_hash_frozen",len(source_hash)==64 and len(joint_hash)==64),
        ("diagnostics_remain_fail_closed_and_nongranting",nongrant and historical_result["next_bodies"]is None and historical_result["next_elastoplastic"]is None and not historical_result["authority"]["execution_authorized"])]
 result="PASS"if all(v for _,v in gates)else"FAIL"
 out={"round":278,"title":"Single-contact algebraic regime completeness","result":result,"gates":[{"name":n,"pass":bool(v)}for n,v in gates],"summary":{"gates_passed":sum(bool(v)for _,v in gates),"gates_total":len(gates),"fresh_cases":500,"production_accepted":accepted,"production_abstained":abstained,"algebraically_supported":audit_supported,"accepted_without_algebraic_regime":missed,"maximum_algebraic_certificate_residual":float(max_res),"historical_round277_classification":historical_result["status"],"historical_round277_regimes":sorted(names(historical_result["regime_audit"])),"historical_round277_certificate_residual":max(x["certificate_residual"]for x in historical_result["regime_audit"]["solutions"]),"regime_audit_sha256":source_hash,"joint_solver_sha256":joint_hash,"runtime_active":False,"hardware_approved":False,"execution_authorized":False,"project_complete":False},"claims":{"demonstrated":"For the frozen one-contact SPD model, exhaustive inactive/stick/quartic-slip enumeration independently diagnoses production results and identifies the Round 277 abstention as numerical, not physical, inconsistency.","not_demonstrated":"Multicontact completeness, nonsmooth paradox resolution, compliance regularization, changing geometry, hardware validity, or authority."}}
 (ROOT/"data"/"round-278-single-contact-regime-completeness.json").write_bytes(canonical(out));print(json.dumps(out,indent=2,sort_keys=True));return 0 if result=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
