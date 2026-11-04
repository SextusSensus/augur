"""Focused ABI183 terminal joint-persistence lineage-renewal verifier."""
import ctypes as C
import importlib.util,json,pathlib,subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/"build-round519/Release/worldmodel_action_filter.dll";S=7
def load(n,f):
 spec=importlib.util.spec_from_file_location(n,R/"experiments"/f);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
m518=load("r518_for_519","518_joint_evidence_cluster_persistence_audit_harness.py");m517=m518.m517;m515=m517.m515;m512=m515.m512;m510=m515.m510;m509=m510.m509
class Result(C.Structure):_fields_=[(n,C.c_uint32) for n in ("index","mask","joint","nonreuse","cluster","eligible","reserved0","reserved1")]
CERT_U32=("size","abi","accepted","status","complete","abstained","revision","reason","strata","evaluated","eligible_count","blocked_count","terminal","terminal_bound","evidence_bound","nonreuse_bound","acquisition_policy_bound","cluster_nonreuse_bound","cluster_bound","semantics","family","valid_positive","valid_negative","independence","causal_sufficiency","training_causality","future_persistence","promotion","arbitrary_generalization","robotics_competence","safety","controller","runtime","hardware","execution","policy_authorized","safety_authorized","reserved0","reserved1")
class Cert(C.Structure):_fields_=[(n,C.c_uint32) for n in CERT_U32]+[(n,C.c_uint64) for n in ("evidence","audit_id","provenance","joint_identity","joint_id","evidence_manifest_identity","evidence_manifest_id","cluster_trajectory_identity","cluster_trajectory_id","alignment_identity","alignment_id","nonreuse_identity","nonreuse_id","cluster_identity","cluster_id","seal")]+[("failures",C.c_uint32*S),("results",Result*S)]
SUMMARY_U32=("size","abi","status","accepted","complete","abstained","proposal","reason","strata","evaluated","eligible_count","blocked_count","terminal","terminal_bound","evidence_bound","nonreuse_bound","acquisition_policy_bound","cluster_nonreuse_bound","cluster_bound","semantics","family","valid_positive","valid_negative","independence","causal_sufficiency","training_causality","future_persistence","promotion","arbitrary_generalization","robotics_competence","safety","execution")
class Summary(C.Structure):_fields_=[(n,C.c_uint32) for n in SUMMARY_U32]+[(n,C.c_uint64) for n in ("audit_id","joint_id","evidence_manifest_id","cluster_trajectory_id","alignment_id","nonreuse_id","cluster_id")]
class Req(C.Structure):_fields_=[(n,C.c_uint32) for n in ("size","abi","proposal","revision","capacity","reserved0","reserved1","reserved2")]+[(n,C.c_uint64) for n in ("evidence","audit_id","provenance","expected_joint","expected_joint_summary","expected_evidence_manifest","expected_cluster_trajectory","expected_alignment","expected_nonreuse","expected_nonreuse_summary","expected_acquisition","expected_nonreuse_policy","expected_nonreuse_semantics","expected_cluster","expected_cluster_summary","expected_cluster_manifest","expected_cluster_policy","expected_cluster_semantics")]+[("joint",C.POINTER(m518.Cert)),("joint_summary",C.POINTER(m518.Summary)),("evidence_manifest",C.POINTER(m518.m509.Manifest)),("cluster_trajectory",C.POINTER(m517.Manifest)),("alignment",C.POINTER(m518.Align)),("nonreuse",C.POINTER(m510.Cert)),("nonreuse_summary",C.POINTER(m510.Summary)),("acquisition",C.POINTER(m510.Manifest)),("nonreuse_policy",C.POINTER(m510.Policy)),("cluster",C.POINTER(m512.Cert)),("cluster_summary",C.POINTER(m512.Summary)),("cluster_manifest",C.POINTER(m512.ClusterManifest)),("cluster_policy",C.POINTER(m512.Policy))]
def clone_as(t,v):return t.from_buffer_copy(bytes(v))
def ident(lib,v):return lib.wm_certificate_content_id(C.cast(C.byref(v),C.POINTER(C.c_ubyte)),C.sizeof(v))
def ident_rows(lib,v):return lib.wm_certificate_content_id(C.cast(C.byref(v.rows),C.POINTER(C.c_ubyte)),C.sizeof(v.rows))
EVIDENCE_CACHE={}
def evidence(lib,kind):
 if kind in EVIDENCE_CACHE:return tuple(type(v).from_buffer_copy(bytes(v)) for v in EVIDENCE_CACHE[kind])
 if kind=="positive":
  base=m509.m508.baseline(lib,False);cycles=[m509.make_cycle(lib,base,i,[(0,0,0,0)]*4) for i in range(4)];x=m509.invoke(lib,cycles)
 else:x=m509.invoke(lib,m509.fixture(lib))
 assert x[0]==0;EVIDENCE_CACHE[kind]=(clone_as(m509.Cert,x[1]),clone_as(m509.Summary,x[2]),clone_as(m509.Manifest,x[5]));return tuple(type(v).from_buffer_copy(bytes(v)) for v in EVIDENCE_CACHE[kind])
def policy_for(nc,am):
 cp=m512.Policy(C.sizeof(m512.Policy),176,1,1,am.strata,0,0,0,51205,51206,51207,51208)
 for s in range(am.strata):
  cp.rows[s].index=s;cp.rows[s].mask=nc.results[s].mask
  for a in range(7):cp.rows[s].minimum[a]=am.cycles;cp.rows[s].maximum[a]=1
 return cp
CHAIN_CACHE={}
def chain(lib,kind="positive",unavailable_terminal=False):
 key=(kind,unavailable_terminal)
 if key in CHAIN_CACHE:return tuple(type(v).from_buffer_copy(bytes(v)) for v in CHAIN_CACHE[key])
 print(f"constructing {kind} terminal-unavailable={unavailable_terminal} evidence",flush=True)
 trajectory=evidence(lib,kind);kx=m517.invoke(lib,unavailable_index=3 if unavailable_terminal else -1,trajectory=trajectory);assert kx[0]==0
 print(f"constructed {kind} cluster trajectory",flush=True)
 kc,ks,km=kx[1],kx[2],kx[5]
 tx=m515.post_cluster(lib,"replace",unavailable_terminal,True,4,trajectory);cc,cs,cm,acq,nc,ns,np=tx[:7];cp=policy_for(nc,acq)
 ec=clone_as(m518.m509.Cert,trajectory[0]);es=clone_as(m518.m509.Summary,trajectory[1]);em=clone_as(m518.m509.Manifest,trajectory[2])
 am=m518.Align(C.sizeof(m518.Align),182,1,1,em.count,em.strata,0,0,51901,51902,51903,51904)
 for k in range(em.count):am.cycles[k]=m518.AlignRow(k,0,0,0,3000+k,30000+k,em.cycles[k].cycle_id,km.cycles[k].cycle_id,km.cycles[k].nonreuse_identity)
 jq=m518.Req(C.sizeof(m518.Req),182,1,1,8,7,0,0,51905,51906,51907,ident(lib,ec),ident(lib,es),ident(lib,em),ident(lib,kc),ident(lib,ks),ident(lib,km),ident(lib,am),C.pointer(ec),C.pointer(es),C.pointer(em),C.pointer(kc),C.pointer(ks),C.pointer(km),C.pointer(am));jc,js=m518.Cert(),m518.Summary();assert lib.wm_audit_joint_evidence_cluster_persistence(C.byref(jq),C.byref(jc),C.byref(js))==0
 print(f"constructed {kind} joint lineage",flush=True)
 CHAIN_CACHE[key]=(jc,js,em,km,am,nc,ns,acq,np,cc,cs,cm,cp)
 return tuple(type(v).from_buffer_copy(bytes(v)) for v in CHAIN_CACHE[key])
def invoke(lib,kind="positive",unavailable_terminal=False,capacity=7,mutate=None,source=None):
 vals=list(chain(lib,kind,unavailable_terminal) if source is None else source);jc,js,em,km,am,nc,ns,acq,np,cc,cs,cm,cp=vals
 q=Req(C.sizeof(Req),183,1,1,capacity,0,0,0,51908,51909,51910,ident(lib,jc),ident(lib,js),ident(lib,em),ident(lib,km),ident(lib,am),ident(lib,nc),ident(lib,ns),ident(lib,acq),ident(lib,np),ident_rows(lib,np),ident(lib,cc),ident(lib,cs),ident(lib,cm),ident(lib,cp),ident_rows(lib,cp),C.pointer(jc),C.pointer(js),C.pointer(em),C.pointer(km),C.pointer(am),C.pointer(nc),C.pointer(ns),C.pointer(acq),C.pointer(np),C.pointer(cc),C.pointer(cs),C.pointer(cm),C.pointer(cp));out,s=Cert(),Summary();C.memset(C.byref(out),0xA5,C.sizeof(out));C.memset(C.byref(s),0x5A,C.sizeof(s));before=bytes(out),bytes(s)
 if mutate:mutate(q,vals)
 code=lib.wm_verify_terminal_joint_persistence_lineage_renewal(C.byref(q),C.byref(out),C.byref(s));return code,out,s,before,q,vals
def rejected(x):return x[0]!=0 and bytes(x[1])==x[3][0] and bytes(x[2])==x[3][1]
def main():
 lib=C.CDLL(str(DLL));lib.wm_certificate_content_id.restype=C.c_uint64
 names=("wm_plan_exact_binomial_acceptance_boundaries","wm_join_presealed_acceptance_boundary_attainment","wm_audit_presealed_multi_endpoint_acceptance_suite","wm_audit_presealed_factorial_benchmark_coverage","wm_audit_presealed_out_of_design_generalization_challenge","wm_audit_presealed_novelty_stratified_replication","wm_audit_presealed_novelty_source_lineage","wm_audit_presealed_source_attestation_receipts","wm_evaluate_authenticated_novelty_evidence_promotion","wm_derive_authenticated_novelty_evidence_remediation","wm_audit_authenticated_remediation_persistence_trajectory","wm_audit_cross_cycle_evidence_nonreuse","wm_audit_cross_cycle_dependence_clusters","wm_derive_dependence_cluster_remediation_manifest","wm_audit_dependence_cluster_remediation_closure","wm_audit_cluster_closure_persistence_trajectory","wm_audit_joint_evidence_cluster_persistence","wm_verify_terminal_joint_persistence_lineage_renewal")
 for fn in names:getattr(lib,fn).restype=C.c_uint32
 good=invoke(lib);c=good[1];positive=good[0]==0 and c.complete and c.family and c.eligible_count==4 and c.terminal==3 and all(c.results[i].eligible for i in range(4)) and all(getattr(c,n) for n in ("terminal_bound","evidence_bound","nonreuse_bound","acquisition_policy_bound","cluster_nonreuse_bound","cluster_bound","semantics"))
 neg=invoke(lib,"negative");n=neg[1];negative=bool(neg[0]==0 and n.complete and not n.family and n.blocked_count==1 and n.valid_negative)
 unavailable=invoke(lib,unavailable_terminal=True);capacity=invoke(lib,capacity=3);abstain=unavailable[0]==capacity[0]==0 and unavailable[1].reason==1 and capacity[1].reason==2
 old=list(chain(lib,"negative"));old[0]=good[5][0];old[1]=good[5][1];old_lineage=invoke(lib,source=old)
 def reseal(i,field):
  def f(q,v):setattr(v[i],field,getattr(v[i],field)+1);setattr(q,("expected_nonreuse" if i==5 else "expected_cluster"),ident(lib,v[i]))
  return f
 bad=[old_lineage,invoke(lib,mutate=lambda q,v:setattr(q,"expected_joint",q.expected_joint+1)),invoke(lib,mutate=lambda q,v:setattr(v[4].cycles[3],"nonreuse_identity",v[4].cycles[2].nonreuse_identity)),invoke(lib,mutate=reseal(5,"trajectory_manifest_identity")),invoke(lib,mutate=reseal(9,"nonreuse_identity")),invoke(lib,mutate=lambda q,v:setattr(q,"reserved0",1))]
 buf=C.create_string_buffer(max(C.sizeof(Cert),C.sizeof(Summary)));before=bytes(buf);alias=lib.wm_verify_terminal_joint_persistence_lineage_renewal(C.byref(good[4]),C.cast(buf,C.POINTER(Cert)),C.cast(buf,C.POINTER(Summary)));refusal=all(rejected(x) for x in bad) and alias==7 and bytes(buf)==before
 deterministic=bytes(c)==bytes(invoke(lib)[1]);authority=not any(getattr(c,n) for n in ("independence","causal_sufficiency","training_causality","future_persistence","promotion","arbitrary_generalization","robotics_competence","safety","controller","runtime","hardware","execution","policy_authorized","safety_authorized"))
 metadata=json.loads((R/"build-round519/worldmodel-action-filter-metadata.json").read_text());tests=subprocess.run(["ctest","--test-dir",str(R/"build-round519"),"-C","Release","--output-on-failure"],capture_output=True,text=True);passed=tests.stdout.count("   Passed")
 gates={"positive_joint_trajectory_renews_only_with_exact_terminal_lineage":positive,"complete_negative_blocks_renewal":negative,"upstream_unavailable_and_capacity_abstentions_distinct":abstain,"old_lineage_identity_alignment_nonreuse_cluster_reserved_alias_reject":refusal,"byte_deterministic":deterministic,"causality_future_promotion_generalization_safety_execution_denied":authority,"package_metadata_abi183":metadata.get("package_version")=="1.83.0" and metadata.get("terminal_joint_persistence_lineage_renewal_abi_version")==183,"native_suite_186_of_186":tests.returncode==0 and passed==186}
 report={"round":519,"result":"PASS" if all(gates.values()) else "FAIL","gates":gates,"positive":{"terminal_cycle":c.terminal,"renewal_eligible_strata":c.eligible_count},"negative":{"renewal_blocked_strata":n.blocked_count},"native_tests":f"{passed}/186","claim_boundary":"finite terminal lineage renewal eligibility only; no causal training effect, indefinite future persistence, action promotion, generalization, safety, or execution authority","execution_authorized":False,"project_complete":False}
 (R/"data/round-519-terminal-joint-persistence-lineage-renewal.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));return 0 if report["result"]=="PASS" else 1
if __name__=="__main__":raise SystemExit(main())
