"""Focused ABI181 longitudinal cluster-closure trajectory verifier."""
import ctypes as C
import importlib.util,json,pathlib,subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/"build-round517/Release/worldmodel_action_filter.dll";S=7;K=8;A=7
def load(n,f):
 spec=importlib.util.spec_from_file_location(n,R/"experiments"/f);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
m515=load("r515_for_517","515_dependence_cluster_remediation_closure_audit_harness.py");m512=m515.m512
class Cycle(C.Structure):_fields_=[(n,C.c_uint32) for n in ("index","reserved0","reserved1","reserved2")]+[(n,C.c_uint64) for n in ("cycle_id","time","closure_identity","closure_summary_identity","post_identity","post_summary_identity","nonreuse_identity")]
class Manifest(C.Structure):_fields_=[(n,C.c_uint32) for n in ("size","abi","proposal","revision","cycles_count","strata","minimum","reserved")]+[(n,C.c_uint64) for n in ("evidence","manifest_id","provenance","seal")]+[("cycles",Cycle*K)]
class Req(C.Structure):_fields_=[(n,C.c_uint32) for n in ("size","abi","proposal","revision","cycle_capacity","stratum_capacity","reserved0","reserved1")]+[(n,C.c_uint64) for n in ("evidence","audit_id","provenance","expected_manifest","expected_semantics")]+[("manifest",C.POINTER(Manifest)),("closure",C.POINTER(m515.Cert)*K),("closure_summary",C.POINTER(m515.Summary)*K),("post",C.POINTER(m512.Cert)*K),("post_summary",C.POINTER(m512.Summary)*K)]
class Axis(C.Structure):_fields_=[(n,C.c_uint32) for n in ("closure_count","current","maximum","regression","recovered","current_closed","reserved0","reserved1")]
class Result(C.Structure):_fields_=[(n,C.c_uint32) for n in ("index","mask","required_mask","closure_count","current","maximum","regression","recovered","persistent","reserved0","reserved1")]+[("axes",Axis*A)]
CERT_U32=("size","abi","accepted","status","complete","abstained","revision","reason","cycles","evaluated_cycles","strata","evaluated_strata","minimum","persistent_count","nonpersistent_count","regression_count","recovered_count","chronological","distinct_closure","distinct_post","distinct_nonreuse","family_persistent","valid_positive","valid_negative","independence","causal_sufficiency","training_causality","future_persistence","promotion","arbitrary_generalization","robotics_competence","safety","controller","runtime","hardware","execution","policy_authorized","safety_authorized","reserved0","reserved1")
class Cert(C.Structure):_fields_=[(n,C.c_uint32) for n in CERT_U32]+[(n,C.c_uint64) for n in ("evidence","audit_id","provenance","manifest_identity","manifest_id","seal")]+[("failures",C.c_uint32*S),("results",Result*S)]
SUMMARY_U32=("size","abi","status","accepted","complete","abstained","proposal","reason","cycles","evaluated_cycles","strata","evaluated_strata","minimum","persistent_count","nonpersistent_count","regression_count","recovered_count","chronological","distinct_closure","distinct_post","distinct_nonreuse","family_persistent","valid_positive","valid_negative","independence","causal_sufficiency","training_causality","future_persistence","promotion","arbitrary_generalization","robotics_competence","safety","execution")
class Summary(C.Structure):_fields_=[(n,C.c_uint32) for n in SUMMARY_U32]+[("audit_id",C.c_uint64),("manifest_id",C.c_uint64)]
def clone(v):return type(v).from_buffer_copy(bytes(v))
def ident(lib,v):return lib.wm_certificate_content_id(C.cast(C.byref(v),C.POINTER(C.c_ubyte)),C.sizeof(v))
def ident32(lib,v):
 x=C.c_uint32(v);return lib.wm_certificate_content_id(C.cast(C.byref(x),C.POINTER(C.c_ubyte)),4)
CACHE={}
def sequence(lib,modes=("replace","replace","replace","replace"),unavailable_index=-1,trajectory=None):
 if trajectory is not None:
  rows=[]
  for k,mode in enumerate(modes):
   x=m515.invoke(lib,mode=mode,unavailable=k==unavailable_index,cycle_tag=k+1,trajectory=trajectory);assert x[0]==0;rows.append((clone(x[1]),clone(x[2]),clone(x[9]),clone(x[10])))
  return rows
 key=(modes,unavailable_index)
 if key not in CACHE:
  rows=[]
  for k,mode in enumerate(modes):
   x=m515.invoke(lib,mode=mode,unavailable=k==unavailable_index,cycle_tag=k+1);assert x[0]==0;rows.append((clone(x[1]),clone(x[2]),clone(x[9]),clone(x[10])))
  CACHE[key]=rows
 return [(clone(a),clone(b),clone(c),clone(d)) for a,b,c,d in CACHE[key]]
def invoke(lib,modes=("replace","replace","replace","replace"),unavailable_index=-1,cycle_capacity=8,mutate=None,trajectory=None):
 rows=sequence(lib,modes,unavailable_index,trajectory);m=Manifest(C.sizeof(Manifest),181,1,1,len(rows),rows[0][0].strata,4,0,51701,51702,51703,51704)
 q=Req();q.size=C.sizeof(Req);q.abi=181;q.proposal=1;q.revision=1;q.cycle_capacity=cycle_capacity;q.stratum_capacity=7;q.evidence=51705;q.audit_id=51706;q.provenance=51707;q.manifest=C.pointer(m)
 for k,(cc,cs,pc,ps) in enumerate(rows):
  m.cycles[k]=Cycle(k,0,0,0,1000+k,10000+k,ident(lib,cc),ident(lib,cs),ident(lib,pc),ident(lib,ps),pc.nonreuse_identity);q.closure[k]=C.pointer(cc);q.closure_summary[k]=C.pointer(cs);q.post[k]=C.pointer(pc);q.post_summary[k]=C.pointer(ps)
 q.expected_manifest=ident(lib,m);q.expected_semantics=ident32(lib,m.minimum);out,s=Cert(),Summary();C.memset(C.byref(out),0xA5,C.sizeof(out));C.memset(C.byref(s),0x5A,C.sizeof(s));before=bytes(out),bytes(s)
 if mutate:mutate(q,m,rows)
 code=lib.wm_audit_cluster_closure_persistence_trajectory(C.byref(q),C.byref(out),C.byref(s));return code,out,s,before,q,m,rows
def rejected(x):return x[0]!=0 and bytes(x[1])==x[3][0] and bytes(x[2])==x[3][1]
def main():
 lib=C.CDLL(str(DLL));lib.wm_certificate_content_id.restype=C.c_uint64
 for fn in ("wm_plan_exact_binomial_acceptance_boundaries","wm_join_presealed_acceptance_boundary_attainment","wm_audit_presealed_multi_endpoint_acceptance_suite","wm_audit_presealed_factorial_benchmark_coverage","wm_audit_presealed_out_of_design_generalization_challenge","wm_audit_presealed_novelty_stratified_replication","wm_audit_presealed_novelty_source_lineage","wm_audit_presealed_source_attestation_receipts","wm_evaluate_authenticated_novelty_evidence_promotion","wm_derive_authenticated_novelty_evidence_remediation","wm_audit_authenticated_remediation_persistence_trajectory","wm_audit_cross_cycle_evidence_nonreuse","wm_audit_cross_cycle_dependence_clusters","wm_derive_dependence_cluster_remediation_manifest","wm_audit_dependence_cluster_remediation_closure","wm_audit_cluster_closure_persistence_trajectory"):getattr(lib,fn).restype=C.c_uint32
 good=invoke(lib);c=good[1];z=c.results[3];positive=good[0]==0 and c.complete and c.family_persistent and c.persistent_count==4 and c.cycles==4 and c.distinct_closure and c.distinct_post and c.distinct_nonreuse and z.required_mask==48 and z.current==4 and z.maximum==4 and not z.regression and z.persistent and z.axes[4].current==4 and z.axes[5].current==4
 reg=invoke(lib,modes=("replace","replace","partial","replace"));n=reg[1];w=n.results[3];negative=reg[0]==0 and n.complete and not n.family_persistent and n.nonpersistent_count==1 and n.regression_count==1 and n.recovered_count==1 and w.current==1 and w.maximum==2 and w.regression and w.recovered and not w.persistent and w.axes[4].current==4 and not w.axes[4].regression and w.axes[5].current==1 and w.axes[5].maximum==2 and w.axes[5].regression and w.axes[5].recovered
 unavailable=invoke(lib,unavailable_index=2);capacity=invoke(lib,cycle_capacity=3);abstain=unavailable[0]==capacity[0]==0 and unavailable[1].reason==1 and capacity[1].reason==2
 def reseal(f):
  def x(q,m,rows):f(q,m,rows);q.expected_manifest=ident(lib,m)
  return x
 def replay(q,m,rows):m.cycles[1].closure_identity=m.cycles[0].closure_identity;m.cycles[1].closure_summary_identity=m.cycles[0].closure_summary_identity;q.closure[1]=q.closure[0];q.closure_summary[1]=q.closure_summary[0];q.expected_manifest=ident(lib,m)
 bad=[invoke(lib,mutate=replay),invoke(lib,mutate=reseal(lambda q,m,rows:setattr(m.cycles[2],"time",m.cycles[1].time))),invoke(lib,mutate=reseal(lambda q,m,rows:setattr(m,"minimum",1))),invoke(lib,mutate=lambda q,m,rows:setattr(q,"expected_manifest",q.expected_manifest+1)),invoke(lib,mutate=lambda q,m,rows:setattr(rows[2][0].results[3],"required_mask",16)),invoke(lib,mutate=lambda q,m,rows:setattr(q,"reserved0",1))]
 buf=C.create_string_buffer(max(C.sizeof(Cert),C.sizeof(Summary)));before=bytes(buf);alias=lib.wm_audit_cluster_closure_persistence_trajectory(C.byref(good[4]),C.cast(buf,C.POINTER(Cert)),C.cast(buf,C.POINTER(Summary)));refusal=all(rejected(v) for v in bad) and alias==7 and bytes(buf)==before
 deterministic=bytes(c)==bytes(invoke(lib)[1]);authority=not any(getattr(c,n) for n in ("independence","causal_sufficiency","training_causality","future_persistence","promotion","arbitrary_generalization","robotics_competence","safety","controller","runtime","hardware","execution","policy_authorized","safety_authorized"))
 metadata=json.loads((R/"build-round517/worldmodel-action-filter-metadata.json").read_text());tests=subprocess.run(["ctest","--test-dir",str(R/"build-round517"),"-C","Release","--output-on-failure"],capture_output=True,text=True);passed=tests.stdout.count("   Passed")
 gates={"four_fresh_cycles_attain_observed_persistent_closure":positive,"generator_regression_recovery_and_consecutive_runs_exact":negative,"parent_axis_remains_persistent_during_generator_regression":w.axes[4].current==4 and not w.axes[4].regression,"duplicate_certificate_repackaging_rejected":rejected(bad[0]),"unavailable_cycle_and_capacity_abstentions_distinct":abstain,"chronology_threshold_identity_mask_reserved_alias_reject":refusal,"byte_deterministic":deterministic,"independence_training_future_promotion_generalization_safety_execution_denied":authority,"package_metadata_abi181":metadata.get("package_version")=="1.81.0" and metadata.get("cluster_closure_persistence_trajectory_audit_abi_version")==181,"native_suite_184_of_184":tests.returncode==0 and passed==184}
 report={"round":517,"result":"PASS" if all(gates.values()) else "FAIL","gates":gates,"positive":{"cycles":4,"current_consecutive_closure":z.current,"required_axis_mask":z.required_mask},"regression_recovery":{"cycle_pattern":["closed","closed","generator_regression","recovered"],"full_current_run":w.current,"full_maximum_run":w.maximum,"parent_current_run":w.axes[4].current,"generator_current_run":w.axes[5].current,"generator_maximum_run":w.axes[5].maximum},"native_tests":f"{passed}/184","claim_boundary":"observed finite closure persistence only; no statistical independence, causal training effect, indefinite future persistence, promotion, generalization, safety, or execution authority","execution_authorized":False,"project_complete":False}
 (R/"data/round-517-cluster-closure-persistence-trajectory-audit.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));return 0 if report["result"]=="PASS" else 1
if __name__=="__main__":raise SystemExit(main())
