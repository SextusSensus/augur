"""Focused ABI176 common-cause cluster diversity and multiplicity verifier."""
import ctypes as C
import importlib.util,json,pathlib,subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/"build-round512/Release/worldmodel_action_filter.dll";S=7;U=64;A=7
def load(n,f):
 spec=importlib.util.spec_from_file_location(n,R/"experiments"/f);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
m510=load("r510_for_512","510_cross_cycle_evidence_nonreuse_audit_harness.py");m509=m510.m509
class ClusterRow(C.Structure):_fields_=[(n,C.c_uint32) for n in ("index","cycle","stratum","mask","available","reserved0","reserved1","reserved2")]+[(n,C.c_uint64) for n in ("unit","batch","operator","environment","platform","parent","generator","campaign")]
class ClusterManifest(C.Structure):_fields_=[(n,C.c_uint32) for n in ("size","abi","proposal","revision","units","cycles","strata","reserved")]+[(n,C.c_uint64) for n in ("evidence","manifest_id","provenance","seal")]+[("rows",ClusterRow*U)]
class PolicyRow(C.Structure):_fields_=[("index",C.c_uint32),("mask",C.c_uint32),("minimum",C.c_uint32*A),("maximum",C.c_uint32*A),("reserved0",C.c_uint32),("reserved1",C.c_uint32)]
class Policy(C.Structure):_fields_=[(n,C.c_uint32) for n in ("size","abi","proposal","revision","strata","reserved0","reserved1","reserved2")]+[(n,C.c_uint64) for n in ("evidence","policy_id","provenance","seal")]+[("rows",PolicyRow*S)]
class Req(C.Structure):_fields_=[(n,C.c_uint32) for n in ("size","abi","proposal","revision","unit_capacity","stratum_capacity","expected_units","reserved")]+[(n,C.c_uint64) for n in ("evidence","audit_id","provenance","expected_nonreuse","expected_nonreuse_summary","expected_acquisition","expected_nonreuse_policy","expected_nonreuse_semantics","expected_cluster_manifest","expected_cluster_policy","expected_cluster_semantics")]+[("nonreuse",C.POINTER(m510.Cert)),("nonreuse_summary",C.POINTER(m510.Summary)),("acquisition",C.POINTER(m510.Manifest)),("nonreuse_policy",C.POINTER(m510.Policy)),("cluster_manifest",C.POINTER(ClusterManifest)),("cluster_policy",C.POINTER(Policy))]
class Axis(C.Structure):_fields_=[(n,C.c_uint32) for n in ("distinct","maximum_multiplicity","cross_cycle_reuse","minimum","maximum_allowed","met","reserved0","reserved1")]
class Result(C.Structure):_fields_=[(n,C.c_uint32) for n in ("index","mask","units","failed_mask","passed_axes","failed_axes","sufficient","nonreuse_ok","reserved0","reserved1")]+[("axes",Axis*A)]
CERT_U32=("size","abi","accepted","status","complete","abstained","revision","reason","units","evaluated_units","cycles","strata","evaluated_strata","sufficient_count","insufficient_count","simultaneous_count","canonical","one_to_one","arithmetic","family_sufficient","valid_positive","valid_negative","independence","unbiased","causal_sufficiency","training_causality","future_persistence","arbitrary_generalization","robotics_competence","safety","controller","runtime","hardware","execution","policy_authorized","safety_authorized","reserved0","reserved1")
class Cert(C.Structure):_fields_=[(n,C.c_uint32) for n in CERT_U32]+[(n,C.c_uint64) for n in ("evidence","audit_id","provenance","nonreuse_identity","nonreuse_id","acquisition_identity","acquisition_id","nonreuse_policy_identity","nonreuse_policy_id","cluster_manifest_identity","cluster_manifest_id","cluster_policy_identity","cluster_policy_id","seal")]+[("failures",C.c_uint32*S),("results",Result*S)]
SUMMARY_U32=("size","abi","status","accepted","complete","abstained","proposal","reason","units","evaluated_units","cycles","strata","evaluated_strata","sufficient_count","insufficient_count","simultaneous_count","canonical","one_to_one","arithmetic","family_sufficient","valid_positive","valid_negative","independence","unbiased","causal_sufficiency","training_causality","future_persistence","arbitrary_generalization","robotics_competence","safety","execution")
class Summary(C.Structure):_fields_=[(n,C.c_uint32) for n in SUMMARY_U32]+[(n,C.c_uint64) for n in ("audit_id","nonreuse_id","acquisition_id","nonreuse_policy_id","cluster_manifest_id","cluster_policy_id")]
def clone(v):return type(v).from_buffer_copy(bytes(v))
def ident(lib,v):return lib.wm_certificate_content_id(C.cast(C.byref(v),C.POINTER(C.c_ubyte)),C.sizeof(v))
UP={}
def upstream(lib,replay=False):
 if replay not in UP:
  x=m510.invoke(lib,replay=replay);assert x[0]==0 and x[1].complete;UP[replay]=(clone(x[1]),clone(x[2]),clone(x[8]),clone(x[9]))
 return tuple(clone(v) for v in UP[replay])
def inputs(lib,shared=True,unavailable=False,replay=False):
 nc,ns,am,np=upstream(lib,replay);cm=ClusterManifest(C.sizeof(ClusterManifest),176,1,1,am.units,am.cycles,am.strata,0,51201,51202,51203,51204);cp=Policy(C.sizeof(Policy),176,1,1,am.strata,0,0,0,51205,51206,51207,51208)
 for s in range(am.strata):
  cp.rows[s].index=s;cp.rows[s].mask=nc.results[s].mask
  for a in range(A):cp.rows[s].minimum[a]=am.cycles;cp.rows[s].maximum[a]=1
 for k in range(am.units):
  u=am.rows[k];base=100000+k*10;parent=900001 if shared and u.stratum==3 else base+5;generator=900002 if shared and u.stratum==3 else base+6
  cm.rows[k]=ClusterRow(k,u.cycle,u.stratum,u.mask,0 if unavailable and k==0 else 1,0,0,0,u.unit,base+1,base+2,base+3,base+4,parent,generator,base+7)
 return nc,ns,am,np,cm,cp
def invoke(lib,shared=True,unavailable=False,unit_capacity=64,mutate=None,replay=False):
 nc,ns,am,np,cm,cp=inputs(lib,shared,unavailable,replay);q=Req(C.sizeof(Req),176,1,1,unit_capacity,7,am.units,0,51209,51210,51211,ident(lib,nc),ident(lib,ns),ident(lib,am),ident(lib,np),ident(lib,np.rows),ident(lib,cm),ident(lib,cp),ident(lib,cp.rows),C.pointer(nc),C.pointer(ns),C.pointer(am),C.pointer(np),C.pointer(cm),C.pointer(cp));out,s=Cert(),Summary();C.memset(C.byref(out),0xA5,C.sizeof(out));C.memset(C.byref(s),0x5A,C.sizeof(s));before=bytes(out),bytes(s)
 if mutate:mutate(q,nc,ns,am,np,cm,cp)
 code=lib.wm_audit_cross_cycle_dependence_clusters(C.byref(q),C.byref(out),C.byref(s));return code,out,s,before,q,nc,ns,am,np,cm,cp
def rejected(x):return x[0]!=0 and bytes(x[1])==x[3][0] and bytes(x[2])==x[3][1]
def main():
 lib=C.CDLL(str(DLL));lib.wm_certificate_content_id.restype=C.c_uint64
 for fn in ("wm_plan_exact_binomial_acceptance_boundaries","wm_join_presealed_acceptance_boundary_attainment","wm_audit_presealed_multi_endpoint_acceptance_suite","wm_audit_presealed_factorial_benchmark_coverage","wm_audit_presealed_out_of_design_generalization_challenge","wm_audit_presealed_novelty_stratified_replication","wm_audit_presealed_novelty_source_lineage","wm_audit_presealed_source_attestation_receipts","wm_evaluate_authenticated_novelty_evidence_promotion","wm_derive_authenticated_novelty_evidence_remediation","wm_audit_authenticated_remediation_persistence_trajectory","wm_audit_cross_cycle_evidence_nonreuse","wm_audit_cross_cycle_dependence_clusters"):getattr(lib,fn).restype=C.c_uint32
 good=invoke(lib);c=good[1];z=c.results[3];exact=good[0]==0 and c.complete and c.sufficient_count==3 and c.insufficient_count==1 and c.simultaneous_count==1 and not c.family_sufficient and c.valid_negative and z.failed_mask==48 and z.failed_axes==2 and z.axes[4].distinct==1 and z.axes[4].maximum_multiplicity==4 and z.axes[4].cross_cycle_reuse==3 and z.axes[5].distinct==1 and z.axes[5].maximum_multiplicity==4 and z.nonreuse_ok and all(c.results[i].sufficient for i in range(3))
 independent=invoke(lib,shared=False);control=independent[0]==0 and independent[1].family_sufficient and independent[1].sufficient_count==4 and all(independent[1].results[s].axes[a].distinct==4 for s in range(4) for a in range(A))
 unavailable=invoke(lib,unavailable=True);capacity=invoke(lib,unit_capacity=8);abstain=unavailable[0]==capacity[0]==0 and unavailable[1].reason==1 and capacity[1].reason==2
 def reseal_m(f):
  def x(q,nc,ns,am,np,cm,cp):f(q,nc,ns,am,np,cm,cp);q.expected_cluster_manifest=ident(lib,cm)
  return x
 def reseal_p(f):
  def x(q,nc,ns,am,np,cm,cp):f(q,nc,ns,am,np,cm,cp);q.expected_cluster_policy=ident(lib,cp)
  return x
 bad=[invoke(lib,mutate=reseal_m(lambda q,nc,ns,am,np,cm,cp:setattr(cm,"units",15))),invoke(lib,mutate=reseal_m(lambda q,nc,ns,am,np,cm,cp:setattr(cm.rows[4],"index",3))),invoke(lib,mutate=reseal_m(lambda q,nc,ns,am,np,cm,cp:setattr(cm.rows[4],"unit",cm.rows[4].unit+1))),invoke(lib,mutate=reseal_p(lambda q,nc,ns,am,np,cm,cp:cp.rows[3].minimum.__setitem__(4,1))),invoke(lib,mutate=lambda q,nc,ns,am,np,cm,cp:setattr(q,"expected_nonreuse",q.expected_nonreuse+1)),invoke(lib,mutate=lambda q,nc,ns,am,np,cm,cp:setattr(nc,"manifest_identity",nc.manifest_identity+1)),invoke(lib,mutate=lambda q,nc,ns,am,np,cm,cp:setattr(q,"reserved",1))]
 sharedbuf=C.create_string_buffer(max(C.sizeof(Cert),C.sizeof(Summary)));before=bytes(sharedbuf);alias=lib.wm_audit_cross_cycle_dependence_clusters(C.byref(good[4]),C.cast(sharedbuf,C.POINTER(Cert)),C.cast(sharedbuf,C.POINTER(Summary)));refusal=all(rejected(x) for x in bad) and alias==7 and bytes(sharedbuf)==before
 deterministic=bytes(c)==bytes(invoke(lib)[1]);authority=not any(getattr(c,n) for n in ("independence","unbiased","causal_sufficiency","training_causality","future_persistence","arbitrary_generalization","robotics_competence","safety","controller","runtime","hardware","execution","policy_authorized","safety_authorized"))
 metadata=json.loads((R/"build-round512/worldmodel-action-filter-metadata.json").read_text());tests=subprocess.run(["ctest","--test-dir",str(R/"build-round512"),"-C","Release","--output-on-failure"],capture_output=True,text=True);passed=tests.stdout.count("   Passed")
 gates={"exact_seven_axis_distinct_multiplicity_and_cross_cycle_reuse_arithmetic":exact,"unique_units_still_expose_shared_parent_and_generator_clusters":z.nonreuse_ok and z.failed_mask==48,"fully_distinct_cluster_control_passes_all_axes":control,"cluster_lineage_unavailable_and_capacity_abstentions_distinct":abstain,"omission_duplication_unit_threshold_cross_run_identity_reserved_alias_reject":refusal,"byte_deterministic":deterministic,"independence_unbiased_causal_sufficiency_training_future_generalization_safety_execution_denied":authority,"package_metadata_abi176":metadata.get("package_version")=="1.76.0" and metadata.get("cross_cycle_dependence_cluster_audit_abi_version")==176,"native_suite_179_of_179":tests.returncode==0 and passed==179}
 report={"round":512,"result":"PASS" if all(gates.values()) else "FAIL","gates":gates,"sufficient_strata":[0,1,2],"insufficient_strata":[3],"composed_failed_axis_mask":z.failed_mask,"composed_failed_axes":["parent_dataset","generator_process"],"composed_parent_clusters":{"distinct":z.axes[4].distinct,"maximum_multiplicity":z.axes[4].maximum_multiplicity,"cross_cycle_reuse":z.axes[4].cross_cycle_reuse},"composed_generator_clusters":{"distinct":z.axes[5].distinct,"maximum_multiplicity":z.axes[5].maximum_multiplicity,"cross_cycle_reuse":z.axes[5].cross_cycle_reuse},"native_tests":f"{passed}/179","claim_boundary":"declared finite cluster accounting only; no statistical independence, unbiased sampling, causal sufficiency, training causality, future persistence, generalization, safety, or execution authority","execution_authorized":False,"project_complete":False}
 (R/"data/round-512-cross-cycle-dependence-cluster-audit.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));return 0 if report["result"]=="PASS" else 1
if __name__=="__main__":raise SystemExit(main())
