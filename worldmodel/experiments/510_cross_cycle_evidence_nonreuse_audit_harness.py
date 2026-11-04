"""Focused ABI174 immutable-unit replay and cross-cycle non-reuse verifier."""
import ctypes as C
import importlib.util,json,pathlib,subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/"build-round510/Release/worldmodel_action_filter.dll";S=7;U=64
def load(n,f):
 spec=importlib.util.spec_from_file_location(n,R/"experiments"/f);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
m509=load("r509_for_510","509_authenticated_remediation_persistence_trajectory_audit_harness.py")
class PolicyRow(C.Structure):_fields_=[(n,C.c_uint32) for n in ("index","mask","layers","minimum_new","new_unit","new_session","new_endpoint","new_receipt","allow_source","allow_embodiment","reserved0","reserved1")]
class Policy(C.Structure):_fields_=[(n,C.c_uint32) for n in ("size","abi","proposal","revision","strata","reserved0","reserved1","reserved2")]+[(n,C.c_uint64) for n in ("evidence","policy_id","provenance","seal")]+[("rows",PolicyRow*S)]
class Unit(C.Structure):_fields_=[(n,C.c_uint32) for n in ("index","cycle","stratum","mask","layers","available","reserved0","reserved1")]+[(n,C.c_uint64) for n in ("cycle_id","time","unit","source","session","endpoint","receipt","embodiment")]
class Manifest(C.Structure):_fields_=[(n,C.c_uint32) for n in ("size","abi","proposal","revision","units","cycles","strata","reserved")]+[(n,C.c_uint64) for n in ("evidence","manifest_id","provenance","seal")]+[("rows",Unit*U)]
class Req(C.Structure):_fields_=[(n,C.c_uint32) for n in ("size","abi","proposal","revision","unit_capacity","stratum_capacity","expected_units","reserved0")]+[(n,C.c_uint64) for n in ("evidence","audit_id","provenance","expected_trajectory","expected_trajectory_summary","expected_trajectory_manifest","expected_manifest","expected_policy","expected_policy_semantics")]+[("trajectory",C.POINTER(m509.Cert)),("trajectory_summary",C.POINTER(m509.Summary)),("trajectory_manifest",C.POINTER(m509.Manifest)),("manifest",C.POINTER(Manifest)),("policy",C.POINTER(Policy))]
class Result(C.Structure):_fields_=[(n,C.c_uint32) for n in ("index","mask","total","unique","new","reused","reused_session","reused_endpoint","reused_receipt","stable_source","stable_embodiment","covered","policy_ok","trajectory_persistent","qualified","reserved0","reserved1")]
CERT_U32=("size","abi","accepted","status","complete","abstained","revision","reason","units","evaluated_units","cycles","strata","evaluated_strata","satisfied","failed","replayed","qualified_count","canonical","cycle_bound","arithmetic","family_ok","valid_positive","valid_negative","independence","unbiased","training_causality","future_persistence","arbitrary_generalization","robotics_competence","safety","controller","runtime","hardware","execution","policy_authorized","safety_authorized","reserved0","reserved1")
class Cert(C.Structure):_fields_=[(n,C.c_uint32) for n in CERT_U32]+[(n,C.c_uint64) for n in ("evidence","audit_id","provenance","trajectory_identity","trajectory_id","trajectory_manifest_identity","trajectory_manifest_id","manifest_identity","manifest_id","policy_identity","policy_id","seal")]+[("failures",C.c_uint32*S),("results",Result*S)]
SUMMARY_U32=("size","abi","status","accepted","complete","abstained","proposal","reason","units","evaluated_units","cycles","strata","evaluated_strata","satisfied","failed","replayed","qualified_count","canonical","cycle_bound","arithmetic","family_ok","valid_positive","valid_negative","independence","unbiased","training_causality","future_persistence","arbitrary_generalization","robotics_competence","safety","execution")
class Summary(C.Structure):_fields_=[(n,C.c_uint32) for n in SUMMARY_U32]+[(n,C.c_uint64) for n in ("audit_id","trajectory_id","trajectory_manifest_id","manifest_id","policy_id")]
def clone(v):return type(v).from_buffer_copy(bytes(v))
def ident(lib,v):return lib.wm_certificate_content_id(C.cast(C.byref(v),C.POINTER(C.c_ubyte)),C.sizeof(v))
UPSTREAM=None
def upstream(lib):
 global UPSTREAM
 if UPSTREAM is None:
  cycles=m509.fixture(lib);x=m509.invoke(lib,cycles);assert x[0]==0 and x[1].complete;UPSTREAM=(clone(x[1]),clone(x[2]),clone(x[5]))
 return tuple(clone(v) for v in UPSTREAM)
def lineage(t,tm,replay=True,unavailable=False):
 p=Policy(C.sizeof(Policy),174,1,1,t.strata,0,0,0,51001,51002,51003,51004)
 for s in range(t.strata):p.rows[s]=PolicyRow(s,t.rows[s].mask,7,1,1,1,1,1,1,1,0,0)
 a=Manifest(C.sizeof(Manifest),174,1,1,t.cycles*t.strata,t.cycles,t.strata,0,51005,51006,51007,51008);k=0
 for cycle in range(t.cycles):
  for s in range(t.strata):
   unit=10000+cycle*100+s
   if replay and cycle==3 and s==3:unit=10000+2*100+3
   a.rows[k]=Unit(k,cycle,s,t.rows[s].mask,7,0 if unavailable and k==0 else 1,0,0,tm.cycles[cycle].cycle_id,500+cycle,unit,20000+s,30000+cycle*100+s,40000+cycle*100+s,50000+cycle*100+s,60000+s);k+=1
 return a,p
def invoke(lib,replay=True,unavailable=False,unit_capacity=64,mutate=None,upstream_override=None):
 t,ts,tm=upstream(lib) if upstream_override is None else tuple(type(v).from_buffer_copy(bytes(v)) for v in upstream_override);a,p=lineage(t,tm,replay,unavailable);q=Req(C.sizeof(Req),174,1,1,unit_capacity,7,a.units,0,51009,51010,51011,ident(lib,t),ident(lib,ts),ident(lib,tm),ident(lib,a),ident(lib,p),ident(lib,p.rows),C.pointer(t),C.pointer(ts),C.pointer(tm),C.pointer(a),C.pointer(p));out,s=Cert(),Summary();C.memset(C.byref(out),0xA5,C.sizeof(out));C.memset(C.byref(s),0x5A,C.sizeof(s));before=bytes(out),bytes(s)
 if mutate:mutate(q,t,ts,tm,a,p)
 code=lib.wm_audit_cross_cycle_evidence_nonreuse(C.byref(q),C.byref(out),C.byref(s));return code,out,s,before,q,t,ts,tm,a,p
def rejected(x):return x[0]!=0 and bytes(x[1])==x[3][0] and bytes(x[2])==x[3][1]
def main():
 lib=C.CDLL(str(DLL));lib.wm_certificate_content_id.restype=C.c_uint64
 for fn in ("wm_plan_exact_binomial_acceptance_boundaries","wm_join_presealed_acceptance_boundary_attainment","wm_audit_presealed_multi_endpoint_acceptance_suite","wm_audit_presealed_factorial_benchmark_coverage","wm_audit_presealed_out_of_design_generalization_challenge","wm_audit_presealed_novelty_stratified_replication","wm_audit_presealed_novelty_source_lineage","wm_audit_presealed_source_attestation_receipts","wm_evaluate_authenticated_novelty_evidence_promotion","wm_derive_authenticated_novelty_evidence_remediation","wm_audit_authenticated_remediation_persistence_trajectory","wm_audit_cross_cycle_evidence_nonreuse"):getattr(lib,fn).restype=C.c_uint32
 good=invoke(lib);c=good[1];exact=good[0]==0 and c.complete and c.units==16 and c.replayed==1 and c.satisfied==3 and c.failed==1 and c.qualified_count==3 and c.results[2].policy_ok and c.results[2].trajectory_persistent and c.results[2].qualified and c.results[3].reused==1 and c.results[3].unique==3 and c.results[3].new==3 and not c.results[3].policy_ok and not c.results[3].qualified and c.results[3].reused_session==0 and c.results[3].reused_endpoint==0 and c.results[3].reused_receipt==0
 fresh=invoke(lib,replay=False);fresh_exact=fresh[0]==0 and fresh[1].family_ok and fresh[1].replayed==0 and fresh[1].satisfied==4 and fresh[1].qualified_count==3
 unavailable=invoke(lib,unavailable=True);capacity=invoke(lib,unit_capacity=8);abstain=unavailable[0]==capacity[0]==0 and unavailable[1].reason==1 and capacity[1].reason==2
 def reseal_a(f):
  def x(q,t,ts,tm,a,p):f(q,t,ts,tm,a,p);q.expected_manifest=ident(lib,a)
  return x
 def reseal_p(f):
  def x(q,t,ts,tm,a,p):f(q,t,ts,tm,a,p);q.expected_policy=ident(lib,p)
  return x
 bad=[invoke(lib,mutate=reseal_a(lambda q,t,ts,tm,a,p:setattr(a.rows[5],"index",4))),invoke(lib,mutate=reseal_a(lambda q,t,ts,tm,a,p:setattr(a.rows[5],"cycle",0))),invoke(lib,mutate=reseal_a(lambda q,t,ts,tm,a,p:setattr(a,"units",15))),invoke(lib,mutate=lambda q,t,ts,tm,a,p:setattr(q,"expected_manifest",q.expected_manifest+1)),invoke(lib,mutate=reseal_p(lambda q,t,ts,tm,a,p:setattr(p.rows[3],"new_unit",0))),invoke(lib,mutate=lambda q,t,ts,tm,a,p:setattr(t,"manifest_identity",t.manifest_identity+1)),invoke(lib,mutate=reseal_a(lambda q,t,ts,tm,a,p:setattr(a.rows[4],"cycle_id",a.rows[4].cycle_id+1))),invoke(lib,mutate=lambda q,t,ts,tm,a,p:setattr(q,"reserved0",1))]
 shared=C.create_string_buffer(max(C.sizeof(Cert),C.sizeof(Summary)));before=bytes(shared);alias=lib.wm_audit_cross_cycle_evidence_nonreuse(C.byref(good[4]),C.cast(shared,C.POINTER(Cert)),C.cast(shared,C.POINTER(Summary)));refusal=all(rejected(x) for x in bad) and alias==7 and bytes(shared)==before
 deterministic=bytes(c)==bytes(invoke(lib)[1]);authority=not any(getattr(c,n) for n in ("independence","unbiased","training_causality","future_persistence","arbitrary_generalization","robotics_competence","safety","controller","runtime","hardware","execution","policy_authorized","safety_authorized"))
 metadata=json.loads((R/"build-round510/worldmodel-action-filter-metadata.json").read_text());tests=subprocess.run(["ctest","--test-dir",str(R/"build-round510"),"-C","Release","--output-on-failure"],capture_output=True,text=True);passed=tests.stdout.count("   Passed")
 gates={"exact_unique_new_reused_and_recurrence_arithmetic":exact,"immutable_unit_replay_survives_changed_wrapper_session_endpoint_receipt_ids":c.results[3].reused==1 and c.results[3].reused_session==c.results[3].reused_endpoint==c.results[3].reused_receipt==0,"fresh_control_satisfies_nonreuse_without_overclaiming_composed_persistence":fresh_exact,"lineage_unavailable_and_capacity_abstentions_distinct":abstain,"omission_duplication_permutation_policy_cross_run_identity_reserved_alias_reject":refusal,"byte_deterministic":deterministic,"independence_training_causality_future_persistence_generalization_safety_execution_denied":authority,"package_metadata_abi174":metadata.get("package_version")=="1.74.0" and metadata.get("cross_cycle_evidence_nonreuse_audit_abi_version")==174,"native_suite_177_of_177":tests.returncode==0 and passed==177}
 report={"round":510,"result":"PASS" if all(gates.values()) else "FAIL","gates":gates,"units":16,"unique_units":15,"replayed_units":1,"policy_satisfied_strata":[0,1,2],"policy_failed_strata":[3],"nonreuse_qualified_persistent_strata":[0,1,2],"replay_fixture":{"stratum":3,"earlier_cycle":2,"replay_cycle":3,"unit_identity":10203,"wrapper_session_endpoint_receipt_changed":True},"native_tests":f"{passed}/177","claim_boundary":"finite sealed unit-identity non-reuse policy only; no statistical independence, unbiased sampling, training causality, future persistence, generalization, safety, or execution authority","execution_authorized":False,"project_complete":False}
 (R/"data/round-510-cross-cycle-evidence-nonreuse-audit.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));return 0 if report["result"]=="PASS" else 1
if __name__=="__main__":raise SystemExit(main())
