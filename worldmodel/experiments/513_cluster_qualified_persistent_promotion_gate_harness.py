"""Focused ABI177 persistence, non-reuse, and dependence-cluster promotion verifier."""
import ctypes as C
import importlib.util,json,pathlib,subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/"build-round513/Release/worldmodel_action_filter.dll";S=7
def load(n,f):
 spec=importlib.util.spec_from_file_location(n,R/"experiments"/f);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
m511=load("r511_for_513","511_nonreuse_qualified_persistent_promotion_gate_harness.py")
m512=load("r512_for_513","512_cross_cycle_dependence_cluster_audit_harness.py")
class Req(C.Structure):_fields_=[(n,C.c_uint32) for n in ("size","abi","proposal","revision","capacity","reserved0","reserved1","reserved2")]+[(n,C.c_uint64) for n in ("evidence","evaluation_id","provenance","expected_promotion","expected_promotion_summary","expected_cluster","expected_cluster_summary")]+[("promotion",C.POINTER(m511.Cert)),("promotion_summary",C.POINTER(m511.Summary)),("cluster",C.POINTER(m512.Cert)),("cluster_summary",C.POINTER(m512.Summary))]
class Result(C.Structure):_fields_=[(n,C.c_uint32) for n in ("index","mask","upstream_blockers","failed_axes","combined_blockers","upstream_eligible","cluster_sufficient","eligible","cluster_only","simultaneous","reserved0","reserved1")]
CERT_U32=("size","abi","accepted","status","complete","abstained","revision","reason","strata","evaluated","eligible_count","blocked_count","cluster_only_count","simultaneous_count","identity_consistent","novelty_consistent","blockers_enforced","family_eligible","valid_positive","valid_negative","independence","causal_sufficiency","training_causality","future_persistence","arbitrary_generalization","robotics_competence","safety","controller","runtime","hardware","execution","policy_authorized","safety_authorized","reserved0","reserved1")
class Cert(C.Structure):_fields_=[(n,C.c_uint32) for n in CERT_U32]+[(n,C.c_uint64) for n in ("evidence","evaluation_id","provenance","promotion_identity","promotion_id","cluster_identity","cluster_id","nonreuse_identity","nonreuse_id","seal")]+[("failures",C.c_uint32*S),("results",Result*S)]
SUMMARY_U32=("size","abi","status","accepted","complete","abstained","proposal","reason","strata","evaluated","eligible_count","blocked_count","cluster_only_count","simultaneous_count","identity_consistent","novelty_consistent","blockers_enforced","family_eligible","valid_positive","valid_negative","independence","causal_sufficiency","training_causality","future_persistence","arbitrary_generalization","robotics_competence","safety","execution")
class Summary(C.Structure):_fields_=[(n,C.c_uint32) for n in SUMMARY_U32]+[(n,C.c_uint64) for n in ("evaluation_id","promotion_id","cluster_id","nonreuse_id")]
def clone(v):return type(v).from_buffer_copy(bytes(v))
def ident(lib,v):return lib.wm_certificate_content_id(C.cast(C.byref(v),C.POINTER(C.c_ubyte)),C.sizeof(v))
def cluster_only_mutation(lib):
 def mutate(q,nc,ns,am,np,cm,cp):
  for k in range(cm.units):
   if cm.rows[k].stratum==0:cm.rows[k].parent=913000
  q.expected_cluster_manifest=ident(lib,cm)
 return mutate
def upstream(lib,replay=False,shared=True,cluster_only=False,unavailable=False):
 p=m511.invoke(lib,replay=replay);assert p[0]==0
 mut=cluster_only_mutation(lib) if cluster_only else None
 d=m512.invoke(lib,replay=replay,shared=shared,unavailable=unavailable,mutate=mut);assert d[0]==0
 return clone(p[1]),clone(p[2]),clone(d[1]),clone(d[2])
def invoke(lib,replay=False,shared=True,cluster_only=False,unavailable=False,capacity=7,mutate=None):
 pc,ps,cc,cs=upstream(lib,replay,shared,cluster_only,unavailable);q=Req(C.sizeof(Req),177,1,1,capacity,0,0,0,51301,51302,51303,ident(lib,pc),ident(lib,ps),ident(lib,cc),ident(lib,cs),C.pointer(pc),C.pointer(ps),C.pointer(cc),C.pointer(cs));out,s=Cert(),Summary();C.memset(C.byref(out),0xA5,C.sizeof(out));C.memset(C.byref(s),0x5A,C.sizeof(s));before=bytes(out),bytes(s)
 if mutate:mutate(q,pc,ps,cc,cs)
 code=lib.wm_evaluate_cluster_qualified_persistent_promotion(C.byref(q),C.byref(out),C.byref(s));return code,out,s,before,q,pc,ps,cc,cs
def rejected(x):return x[0]!=0 and bytes(x[1])==x[3][0] and bytes(x[2])==x[3][1]
def main():
 lib=C.CDLL(str(DLL));lib.wm_certificate_content_id.restype=C.c_uint64
 for fn in ("wm_plan_exact_binomial_acceptance_boundaries","wm_join_presealed_acceptance_boundary_attainment","wm_audit_presealed_multi_endpoint_acceptance_suite","wm_audit_presealed_factorial_benchmark_coverage","wm_audit_presealed_out_of_design_generalization_challenge","wm_audit_presealed_novelty_stratified_replication","wm_audit_presealed_novelty_source_lineage","wm_audit_presealed_source_attestation_receipts","wm_evaluate_authenticated_novelty_evidence_promotion","wm_derive_authenticated_novelty_evidence_remediation","wm_audit_authenticated_remediation_persistence_trajectory","wm_audit_cross_cycle_evidence_nonreuse","wm_evaluate_nonreuse_qualified_persistent_promotion","wm_audit_cross_cycle_dependence_clusters","wm_evaluate_cluster_qualified_persistent_promotion"):getattr(lib,fn).restype=C.c_uint32
 good=invoke(lib,replay=True);c=good[1];z=c.results[3];exact=good[0]==0 and c.complete and c.eligible_count==3 and c.blocked_count==1 and c.simultaneous_count==1 and not c.cluster_only_count and z.upstream_blockers==15 and z.failed_axes==48 and z.combined_blockers==1551 and z.simultaneous and not z.eligible and all(c.results[i].eligible for i in range(3))
 only=invoke(lib,replay=False,shared=False,cluster_only=True);o=only[1];x=o.results[0];cluster_only=x.upstream_eligible and x.failed_axes==16 and x.combined_blockers==512 and x.cluster_only and not x.simultaneous and not x.eligible and o.cluster_only_count==1
 separate=invoke(lib,replay=False,shared=False);separation=separate[0]==0 and separate[1].results[0].eligible and separate[1].results[3].upstream_blockers==11 and not separate[1].results[3].failed_axes
 unavailable=invoke(lib,replay=False,unavailable=True);capacity=invoke(lib,replay=False,capacity=3);abstain=unavailable[0]==capacity[0]==0 and unavailable[1].reason==1 and capacity[1].reason==2
 bad=[invoke(lib,mutate=lambda q,pc,ps,cc,cs:setattr(q,"expected_promotion",q.expected_promotion+1)),invoke(lib,mutate=lambda q,pc,ps,cc,cs:setattr(pc,"nonreuse_identity",pc.nonreuse_identity+1)),invoke(lib,mutate=lambda q,pc,ps,cc,cs:setattr(cc.results[1],"mask",7)),invoke(lib,mutate=lambda q,pc,ps,cc,cs:setattr(pc.results[0],"blockers",1)),invoke(lib,mutate=lambda q,pc,ps,cc,cs:setattr(cc.results[0],"failed_mask",1)),invoke(lib,mutate=lambda q,pc,ps,cc,cs:setattr(q,"reserved0",1))]
 sharedbuf=C.create_string_buffer(max(C.sizeof(Cert),C.sizeof(Summary)));before=bytes(sharedbuf);alias=lib.wm_evaluate_cluster_qualified_persistent_promotion(C.byref(good[4]),C.cast(sharedbuf,C.POINTER(Cert)),C.cast(sharedbuf,C.POINTER(Summary)));refusal=all(rejected(v) for v in bad) and alias==7 and bytes(sharedbuf)==before
 deterministic=bytes(c)==bytes(invoke(lib,replay=True)[1]);authority=not any(getattr(c,n) for n in ("independence","causal_sufficiency","training_causality","future_persistence","arbitrary_generalization","robotics_competence","safety","controller","runtime","hardware","execution","policy_authorized","safety_authorized"))
 metadata=json.loads((R/"build-round513/worldmodel-action-filter-metadata.json").read_text());tests=subprocess.run(["ctest","--test-dir",str(R/"build-round513"),"-C","Release","--output-on-failure"],capture_output=True,text=True);passed=tests.stdout.count("   Passed")
 gates={"exact_fail_closed_persistence_nonreuse_cluster_conjunction":exact,"cluster_only_common_cause_blocks_otherwise_eligible_stratum":cluster_only,"all_distinct_control_separates_cluster_from_upstream_failures":separation,"upstream_unavailable_and_capacity_abstentions_distinct":abstain,"identity_policy_result_mask_reserved_alias_mutations_reject":refusal,"byte_deterministic":deterministic,"independence_causal_sufficiency_training_future_generalization_safety_execution_denied":authority,"package_metadata_abi177":metadata.get("package_version")=="1.77.0" and metadata.get("cluster_qualified_persistent_promotion_gate_abi_version")==177,"native_suite_180_of_180":tests.returncode==0 and passed==180}
 report={"round":513,"result":"PASS" if all(gates.values()) else "FAIL","gates":gates,"cluster_only_negative":{"stratum":"task_novelty","failed_axis":"parent_dataset","combined_blocker_mask":x.combined_blockers},"simultaneous_negative":{"stratum":"composed_novelty","upstream_blocker_mask":z.upstream_blockers,"cluster_failed_axis_mask":z.failed_axes,"combined_blocker_mask":z.combined_blockers},"native_tests":f"{passed}/180","claim_boundary":"finite sealed promotion conjunction only; no independence, causal sufficiency, training causality, future persistence, generalization, safety, controller, hardware, or execution authority","execution_authorized":False,"project_complete":False}
 (R/"data/round-513-cluster-qualified-persistent-promotion-gate.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));return 0 if report["result"]=="PASS" else 1
if __name__=="__main__":raise SystemExit(main())
