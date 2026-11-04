"""Focused ABI171 exact authenticated evidence-remediation verifier."""
import ctypes as C
import importlib.util,json,pathlib,subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/"build-round507/Release/worldmodel_action_filter.dll";S=7
def load(n,f):
 spec=importlib.util.spec_from_file_location(n,R/"experiments"/f);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
m506=load("r506_for_507","506_authenticated_novelty_evidence_promotion_gate_harness.py");m505=m506.m505;m504=m506.m504;m503=m506.m503
class Req(C.Structure):
 _fields_=[(n,C.c_uint32) for n in ("size","abi","proposal","revision","capacity","reserved0","reserved1","reserved2")]+[(n,C.c_uint64) for n in ("evidence","evaluation_id","provenance","expected_stat","expected_stat_summary","expected_diversity","expected_diversity_summary","expected_auth","expected_auth_summary","expected_promotion","expected_promotion_summary","expected_plan")]+[("stat",C.POINTER(m503.Cert)),("stat_summary",C.POINTER(m503.Summary)),("diversity",C.POINTER(m504.Cert)),("diversity_summary",C.POINTER(m504.Summary)),("auth",C.POINTER(m505.Cert)),("auth_summary",C.POINTER(m505.Summary)),("promotion",C.POINTER(m506.Cert)),("promotion_summary",C.POINTER(m506.Summary)),("plan",C.POINTER(m504.Plan))]
class Row(C.Structure):
 _fields_=[(n,C.c_uint32) for n in ("index","mask","blockers","promotable","successes","boundary","success_deficit","domains","required_domains","domain_deficit","sessions","required_sessions","session_deficit","policy_unresolved","endpoint_count","authenticated_count","authentication_deficit","any_deficit","reserved0","reserved1")]
CERT_U32=("size","abi","accepted","status","complete","abstained","revision","reason","count","evaluated","zero_count","deficit_count","every_explained","cross_identity","accounting","manifest_complete","acquisition_authorized","training_authorized","training_success","arbitrary_generalization","robotics_competence","safety","controller","runtime","hardware","execution","policy_authorized","safety_authorized","reserved0","reserved1")
class Cert(C.Structure):
 _fields_=[(n,C.c_uint32) for n in CERT_U32]+[(n,C.c_uint64) for n in ("evidence","evaluation_id","provenance","stat_identity","stat_id","diversity_identity","diversity_id","auth_identity","auth_id","promotion_identity","promotion_id","plan_identity","plan_id","seal","manifest_identity")]+[("deficit_indices",C.c_uint32*S),("rows",Row*S)]
SUMMARY_U32=("size","abi","status","accepted","complete","abstained","proposal","reason","count","evaluated","zero_count","deficit_count","every_explained","cross_identity","accounting","manifest_complete","acquisition_authorized","training_authorized","training_success","arbitrary_generalization","robotics_competence","safety","execution")
class Summary(C.Structure):
 _fields_=[(n,C.c_uint32) for n in SUMMARY_U32]+[(n,C.c_uint64) for n in ("evaluation_id","stat_id","diversity_id","auth_id","promotion_id","plan_id","manifest_identity")]
def ident(lib,v):return lib.wm_certificate_content_id(C.cast(C.byref(v),C.POINTER(C.c_ubyte)),C.sizeof(v))
def clone(v):return type(v).from_buffer_copy(bytes(v))
def chain(lib,unavailable=False):
 raw=m504.upstream(lib);line=m504.invoke(lib,raw);assert line[0]==0
 auth=m505.invoke(lib,(line[1],line[2],line[9]),unavailable_index=0 if unavailable else None);assert auth[0]==0
 promotion=m506.invoke(lib,(raw[0],raw[1],(line[1],line[2]),(auth[1],auth[2])));assert promotion[0]==0
 return raw[1],(line[1],line[2]),(auth[1],auth[2]),(promotion[1],promotion[2]),line[10]
def invoke(lib,up,capacity=7,mutate=None):
 stat,div,auth,prom,plan=up;st,sts=map(clone,stat);dv,dvs=map(clone,div);au,aus=map(clone,auth);pr,prs=map(clone,prom);plan=clone(plan)
 req=Req(C.sizeof(Req),171,1,1,capacity,0,0,0,50701,50702,50703,ident(lib,st),ident(lib,sts),ident(lib,dv),ident(lib,dvs),ident(lib,au),ident(lib,aus),ident(lib,pr),ident(lib,prs),ident(lib,plan),C.pointer(st),C.pointer(sts),C.pointer(dv),C.pointer(dvs),C.pointer(au),C.pointer(aus),C.pointer(pr),C.pointer(prs),C.pointer(plan))
 out,s=Cert(),Summary();C.memset(C.byref(out),0xA5,C.sizeof(out));C.memset(C.byref(s),0x5A,C.sizeof(s));before=bytes(out),bytes(s)
 if mutate:mutate(req,st,sts,dv,dvs,au,aus,pr,prs,plan)
 code=lib.wm_derive_authenticated_novelty_evidence_remediation(C.byref(req),C.byref(out),C.byref(s));return code,out,s,before,req,st,sts,dv,dvs,au,aus,pr,prs,plan
def rejected(x):return x[0]!=0 and bytes(x[1])==x[3][0] and bytes(x[2])==x[3][1]
def main():
 lib=C.CDLL(str(DLL));lib.wm_certificate_content_id.restype=C.c_uint64
 for fn in ("wm_plan_exact_binomial_acceptance_boundaries","wm_join_presealed_acceptance_boundary_attainment","wm_audit_presealed_multi_endpoint_acceptance_suite","wm_audit_presealed_factorial_benchmark_coverage","wm_audit_presealed_out_of_design_generalization_challenge","wm_audit_presealed_novelty_stratified_replication","wm_audit_presealed_novelty_source_lineage","wm_audit_presealed_source_attestation_receipts","wm_evaluate_authenticated_novelty_evidence_promotion","wm_derive_authenticated_novelty_evidence_remediation"):getattr(lib,fn).restype=C.c_uint32
 up=chain(lib);good=invoke(lib,up);c=good[1]
 expected=[(1,0,0,0,0,0,0,0),(2,0,0,0,0,0,0,0),(4,7,1,1,1,1,0,1),(7,7,2,2,2,1,0,1)]
 exact=bool(good[0]==0 and c.complete and c.every_explained and c.cross_identity and c.accounting and c.manifest_complete and c.manifest_identity and c.zero_count==2 and c.deficit_count==2 and list(c.deficit_indices[:2])==[2,3] and [(c.rows[i].mask,c.rows[i].blockers,c.rows[i].success_deficit,c.rows[i].domain_deficit,c.rows[i].session_deficit,c.rows[i].authentication_deficit,c.rows[i].policy_unresolved,c.rows[i].any_deficit) for i in range(4)]==expected)
 unavailable=invoke(lib,chain(lib,True));capacity=invoke(lib,up,capacity=3);abstain=unavailable[0]==capacity[0]==0 and unavailable[1].reason==1 and capacity[1].reason==2
 bad=[
  invoke(lib,up,mutate=lambda q,s,ss,d,ds,a,ass,p,ps,pl:setattr(pl.strata[2],"min_domains",3)),
  invoke(lib,up,mutate=lambda q,s,ss,d,ds,a,ass,p,ps,pl:setattr(pl,"count",3)),
  invoke(lib,up,mutate=lambda q,s,ss,d,ds,a,ass,p,ps,pl:setattr(s.results[2],"positive",4)),
  invoke(lib,up,mutate=lambda q,s,ss,d,ds,a,ass,p,ps,pl:setattr(d.results[2],"distinct_domains",4)),
  invoke(lib,up,mutate=lambda q,s,ss,d,ds,a,ass,p,ps,pl:setattr(a.stratum_results[2],"authenticated_count",4)),
  invoke(lib,up,mutate=lambda q,s,ss,d,ds,a,ass,p,ps,pl:setattr(p.results[2],"blockers",0)),
  invoke(lib,up,mutate=lambda q,s,ss,d,ds,a,ass,p,ps,pl:setattr(d,"replication_identity",d.replication_identity+1)),
  invoke(lib,up,mutate=lambda q,s,ss,d,ds,a,ass,p,ps,pl:setattr(a,"lineage_identity",a.lineage_identity+1)),
  invoke(lib,up,mutate=lambda q,s,ss,d,ds,a,ass,p,ps,pl:setattr(q,"expected_plan",q.expected_plan+1)),
  invoke(lib,up,mutate=lambda q,s,ss,d,ds,a,ass,p,ps,pl:setattr(q,"reserved0",1))]
 refusal=all(rejected(x) for x in bad);shared=C.create_string_buffer(max(C.sizeof(Cert),C.sizeof(Summary)));before=bytes(shared);alias_code=lib.wm_derive_authenticated_novelty_evidence_remediation(C.byref(good[4]),C.cast(shared,C.POINTER(Cert)),C.cast(shared,C.POINTER(Summary)))
 deterministic=bytes(c)==bytes(invoke(lib,up)[1]);authority=not any(getattr(c,n) for n in ("acquisition_authorized","training_authorized","training_success","arbitrary_generalization","robotics_competence","safety","controller","runtime","hardware","execution","policy_authorized","safety_authorized"))
 metadata=json.loads((R/"build-round507/worldmodel-action-filter-metadata.json").read_text());tests=subprocess.run(["ctest","--test-dir",str(R/"build-round507"),"-C","Release","--output-on-failure"],capture_output=True,text=True);passed=tests.stdout.count("   Passed")
 gates={"exact_statistical_domain_session_authentication_deficits_derived":exact,"every_blocker_explained_zero_and_blocked_strata_preserved":exact,"upstream_unavailable_and_capacity_abstentions_distinct":abstain,"plan_weakening_omission_upstream_deficit_fabrication_cross_run_edit_reserved_alias_reject":refusal and alias_code==7 and bytes(shared)==before,"byte_deterministic_and_manifest_identity_stable":deterministic,"acquisition_training_success_generalization_safety_and_execution_denied":authority,"package_metadata_abi171":metadata.get("package_version")=="1.71.0" and metadata.get("authenticated_novelty_evidence_remediation_manifest_abi_version")==171,"native_suite_174_of_174":tests.returncode==0 and passed==174}
 report={"round":507,"result":"PASS" if all(gates.values()) else "FAIL","gates":gates,"strata":[{"mask":1,"deficits":[0,0,0,0]},{"mask":2,"deficits":[0,0,0,0]},{"mask":4,"deficits":[1,1,1,1]},{"mask":7,"deficits":[2,2,2,1]}],"deficit_order":["statistical_successes","source_domains","source_sessions","authenticated_receipts"],"remediation_manifest_identity":int(c.manifest_identity),"abstention_diagnostics":[[unavailable[0],unavailable[1].reason],[capacity[0],capacity[1].reason]],"refusal_codes":[x[0] for x in bad]+[alias_code],"native_tests":f"{passed}/174","claim_boundary":"deterministic deficit accounting only; data acquisition, training, success, generalization, safety, and execution remain unauthorized and unproven","execution_authorized":False,"project_complete":False}
 (R/"data/round-507-authenticated-novelty-evidence-remediation-manifest.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));return 0 if report["result"]=="PASS" else 1
if __name__=="__main__":raise SystemExit(main())
