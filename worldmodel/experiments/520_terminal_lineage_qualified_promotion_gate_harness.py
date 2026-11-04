"""Focused ABI184 terminal-lineage-qualified promotion verifier."""
import ctypes as C
import importlib.util,json,pathlib,subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/"build-round520/Release/worldmodel_action_filter.dll";S=7;CLEAR=8175
def load(n,f):
 spec=importlib.util.spec_from_file_location(n,R/"experiments"/f);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
m519=load("r519_for_520","519_terminal_joint_persistence_lineage_renewal_harness.py");m516=load("r516_for_520","516_remediation_closure_qualified_promotion_gate_harness.py")
class BlockerRow(C.Structure):_fields_=[(n,C.c_uint32) for n in ("index","mask","promotion","pending","external","reserved0","reserved1","reserved2")]
class Manifest(C.Structure):_fields_=[(n,C.c_uint32) for n in ("size","abi","proposal","revision","strata","clearable","reserved0","reserved1")]+[(n,C.c_uint64) for n in ("evidence","manifest_id","provenance","seal","promotion_identity","renewal_identity")]+[("rows",BlockerRow*S)]
class Req(C.Structure):_fields_=[(n,C.c_uint32) for n in ("size","abi","proposal","revision","capacity","reserved0","reserved1","reserved2")]+[(n,C.c_uint64) for n in ("evidence","evaluation_id","provenance","expected_promotion","expected_promotion_summary","expected_renewal","expected_renewal_summary","expected_manifest","expected_semantics")]+[("promotion",C.POINTER(m516.Cert)),("promotion_summary",C.POINTER(m516.Summary)),("renewal",C.POINTER(m519.Cert)),("renewal_summary",C.POINTER(m519.Summary)),("manifest",C.POINTER(Manifest))]
class Result(C.Structure):_fields_=[(n,C.c_uint32) for n in ("index","mask","pre","renewal","cleared","preserved","final","eligible","reserved0","reserved1")]
CERT_U32=("size","abi","accepted","status","complete","abstained","revision","reason","strata","evaluated","eligible_count","blocked_count","renewed_count","unchanged_count","unrelated_count","identity_consistent","novelty_consistent","clearance_scoped","unrelated_preserved","family","valid_positive","valid_negative","independence","causal_sufficiency","training_causality","future_persistence","arbitrary_generalization","robotics_competence","safety","controller","runtime","hardware","execution","policy_authorized","safety_authorized","reserved0","reserved1")
class Cert(C.Structure):_fields_=[(n,C.c_uint32) for n in CERT_U32]+[(n,C.c_uint64) for n in ("evidence","evaluation_id","provenance","promotion_identity","promotion_id","renewal_identity","renewal_id","manifest_identity","manifest_id","cluster_identity","cluster_id","seal")]+[("failures",C.c_uint32*S),("results",Result*S)]
SUMMARY_U32=("size","abi","status","accepted","complete","abstained","proposal","reason","strata","evaluated","eligible_count","blocked_count","renewed_count","unchanged_count","unrelated_count","identity_consistent","novelty_consistent","clearance_scoped","unrelated_preserved","family","valid_positive","valid_negative","independence","causal_sufficiency","training_causality","future_persistence","arbitrary_generalization","robotics_competence","safety","execution")
class Summary(C.Structure):_fields_=[(n,C.c_uint32) for n in SUMMARY_U32]+[(n,C.c_uint64) for n in ("evaluation_id","promotion_id","renewal_id","manifest_id","cluster_id")]
def ident(lib,v):return lib.wm_certificate_content_id(C.cast(C.byref(v),C.POINTER(C.c_ubyte)),C.sizeof(v))
def ident32(lib,v):
 x=C.c_uint32(v);return lib.wm_certificate_content_id(C.cast(C.byref(x),C.POINTER(C.c_ubyte)),4)
def clone(v):return type(v).from_buffer_copy(bytes(v))
CACHE={}
def linked(lib,kind="positive",unavailable=False):
 key=(kind,unavailable)
 if key not in CACHE:
  rx=m519.invoke(lib,kind,unavailable_terminal=unavailable);assert rx[0]==0;rc,rs=clone(rx[1]),clone(rx[2])
  raw=m519.evidence(lib,kind);types=(m516.m510.m509.Cert,m516.m510.m509.Summary,m516.m510.m509.Manifest);trajectory=tuple(t.from_buffer_copy(bytes(v)) for t,v in zip(types,raw))
  px=m516.invoke(lib,unavailable=unavailable,trajectory=trajectory,cycle_tag=4);assert px[0]==0;pc,ps=clone(px[1]),clone(px[2]);CACHE[key]=(pc,ps,rc,rs)
 return tuple(clone(v) for v in CACHE[key])
def invoke(lib,kind="positive",unavailable=False,capacity=7,external=None,mutate=None,source=None):
 pc,ps,rc,rs=linked(lib,kind,unavailable) if source is None else tuple(clone(v) for v in source);pi,ri=ident(lib,pc),ident(lib,rc);m=Manifest(C.sizeof(Manifest),184,1,1,pc.strata,CLEAR,0,0,52001,52002,52003,52004,pi,ri)
 external=external or {}
 for i in range(pc.strata):m.rows[i]=BlockerRow(i,pc.results[i].mask,pc.results[i].final_blockers,CLEAR,external.get(i,0),0,0,0)
 q=Req(C.sizeof(Req),184,1,1,capacity,0,0,0,52005,52006,52007,pi,ident(lib,ps),ri,ident(lib,rs),ident(lib,m),ident32(lib,CLEAR),C.pointer(pc),C.pointer(ps),C.pointer(rc),C.pointer(rs),C.pointer(m));out,s=Cert(),Summary();C.memset(C.byref(out),0xA5,C.sizeof(out));C.memset(C.byref(s),0x5A,C.sizeof(s));before=bytes(out),bytes(s)
 if mutate:mutate(q,pc,ps,rc,rs,m)
 code=lib.wm_evaluate_terminal_lineage_qualified_promotion(C.byref(q),C.byref(out),C.byref(s));return code,out,s,before,q,pc,ps,rc,rs,m
def rejected(x):return x[0]!=0 and bytes(x[1])==x[3][0] and bytes(x[2])==x[3][1]
def main():
 lib=C.CDLL(str(DLL));lib.wm_certificate_content_id.restype=C.c_uint64
 for fn in ("wm_plan_exact_binomial_acceptance_boundaries","wm_join_presealed_acceptance_boundary_attainment","wm_audit_presealed_multi_endpoint_acceptance_suite","wm_audit_presealed_factorial_benchmark_coverage","wm_audit_presealed_out_of_design_generalization_challenge","wm_audit_presealed_novelty_stratified_replication","wm_audit_presealed_novelty_source_lineage","wm_audit_presealed_source_attestation_receipts","wm_evaluate_authenticated_novelty_evidence_promotion","wm_derive_authenticated_novelty_evidence_remediation","wm_audit_authenticated_remediation_persistence_trajectory","wm_audit_cross_cycle_evidence_nonreuse","wm_evaluate_nonreuse_qualified_persistent_promotion","wm_audit_cross_cycle_dependence_clusters","wm_evaluate_cluster_qualified_persistent_promotion","wm_derive_dependence_cluster_remediation_manifest","wm_audit_dependence_cluster_remediation_closure","wm_evaluate_remediation_closure_qualified_promotion","wm_audit_cluster_closure_persistence_trajectory","wm_audit_joint_evidence_cluster_persistence","wm_verify_terminal_joint_persistence_lineage_renewal","wm_evaluate_terminal_lineage_qualified_promotion"):getattr(lib,fn).restype=C.c_uint32
 good=invoke(lib);c=good[1];positive=good[0]==0 and c.complete and c.family and c.eligible_count==4 and c.renewed_count==4 and all(c.results[i].cleared==CLEAR and c.results[i].final==0 and c.results[i].eligible for i in range(4))
 preserve=invoke(lib,external={3:8192|32768|65536});p=preserve[1];z=p.results[3];preserved=bool(preserve[0]==0 and p.complete and p.blocked_count==1 and p.unrelated_count==1 and z.cleared==CLEAR and z.preserved==106496 and z.final==106496 and not z.eligible and p.unrelated_preserved)
 neg=invoke(lib,"negative");n=neg[1];negative=neg[0]==0 and n.complete and not n.family and n.blocked_count==1 and n.results[3].cleared==0 and n.results[3].final!=0 and n.unchanged_count==1
 unavailable=invoke(lib,unavailable=True);capacity=invoke(lib,capacity=3);abstain=unavailable[0]==capacity[0]==0 and unavailable[1].reason==1 and capacity[1].reason==2
 stale=invoke(lib,source=linked(lib,"negative")[:2]+linked(lib,"positive")[2:])
 def reseal(f):
  def x(q,pc,ps,rc,rs,m):f(q,pc,ps,rc,rs,m);q.expected_manifest=ident(lib,m)
  return x
 bad=[stale,invoke(lib,mutate=lambda q,pc,ps,rc,rs,m:setattr(q,"expected_promotion",q.expected_promotion+1)),invoke(lib,mutate=reseal(lambda q,pc,ps,rc,rs,m:setattr(m.rows[2],"index",1))),invoke(lib,mutate=reseal(lambda q,pc,ps,rc,rs,m:setattr(m.rows[2],"pending",8192))),invoke(lib,mutate=reseal(lambda q,pc,ps,rc,rs,m:setattr(m.rows[2],"external",1))),invoke(lib,mutate=reseal(lambda q,pc,ps,rc,rs,m:setattr(m.rows[2],"promotion",1))),invoke(lib,mutate=lambda q,pc,ps,rc,rs,m:setattr(rc,"cluster_identity",rc.cluster_identity+1)),invoke(lib,mutate=lambda q,pc,ps,rc,rs,m:setattr(q,"reserved0",1))]
 buf=C.create_string_buffer(max(C.sizeof(Cert),C.sizeof(Summary)));before=bytes(buf);alias=lib.wm_evaluate_terminal_lineage_qualified_promotion(C.byref(good[4]),C.cast(buf,C.POINTER(Cert)),C.cast(buf,C.POINTER(Summary)));refusal=all(rejected(v) for v in bad) and alias==7 and bytes(buf)==before
 deterministic=bytes(c)==bytes(invoke(lib)[1]);authority=not any(getattr(c,n) for n in ("independence","causal_sufficiency","training_causality","future_persistence","arbitrary_generalization","robotics_competence","safety","controller","runtime","hardware","execution","policy_authorized","safety_authorized"))
 metadata=json.loads((R/"build-round520/worldmodel-action-filter-metadata.json").read_text());tests=subprocess.run(["ctest","--test-dir",str(R/"build-round520"),"-C","Release","--output-on-failure"],capture_output=True,text=True);passed=tests.stdout.count("   Passed")
 gates={"exact_lineage_clears_only_preregistered_mask":positive,"coverage_dynamics_uncertainty_blockers_preserved_bit_exact":preserved,"complete_negative_stratum_remains_blocked":negative,"unavailable_upstream_and_capacity_abstentions_distinct":abstain,"stale_cross_run_resealed_reordered_policy_result_reserved_alias_reject":refusal,"byte_deterministic":deterministic,"causality_future_generalization_safety_execution_denied":authority,"package_metadata_abi184":metadata.get("package_version")=="1.84.0" and metadata.get("terminal_lineage_qualified_promotion_gate_abi_version")==184,"native_suite_187_of_187":tests.returncode==0 and passed==187}
 report={"round":520,"result":"PASS" if all(gates.values()) else "FAIL","gates":gates,"clearance":{"mask":CLEAR,"positive_renewed_strata":c.renewed_count},"preservation_control":{"pre_renewal_mask":z.pre,"cleared_mask":z.cleared,"preserved_mask":z.preserved,"final_mask":z.final},"negative":{"blocked_strata":n.blocked_count,"terminal_stratum_cleared_mask":n.results[3].cleared},"native_tests":f"{passed}/187","claim_boundary":"finite terminal-lineage-qualified research promotion only; no causal learning, future persistence, generalization, safety, controller, hardware, policy, or execution authority","execution_authorized":False,"project_complete":False}
 (R/"data/round-520-terminal-lineage-qualified-promotion-gate.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));return 0 if report["result"]=="PASS" else 1
if __name__=="__main__":raise SystemExit(main())
