"""Focused ABI168 novelty source-lineage and pseudo-replication verifier."""
import ctypes as C
import importlib.util,json,pathlib,subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/"build-round504/Release/worldmodel_action_filter.dll";MAX=16;S=7
def load(n,f):
 spec=importlib.util.spec_from_file_location(n,R/"experiments"/f);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
m503=load("r503_for_504","503_presealed_novelty_stratified_replication_audit_harness.py");m502=m503.m502
class Row(C.Structure):
 _fields_=[(n,C.c_uint32) for n in ("index","mask","reserved0","reserved1")]+[(n,C.c_uint64) for n in ("endpoint_id","domain","session","seed","parent","embodiment_instance","attestation")]
class Manifest(C.Structure):
 _fields_=[(n,C.c_uint32) for n in ("size","abi","proposal","revision","role","count","reserved0","reserved1")]+[(n,C.c_uint64) for n in ("evidence","manifest_id","provenance","seal")]+[("rows",Row*MAX)]
class PlanRow(C.Structure):
 _fields_=[(n,C.c_uint32) for n in ("index","mask","min_domains","min_sessions","allow_seeds","allow_parents","allow_bodies","reserved0")]
class Plan(C.Structure):
 _fields_=[(n,C.c_uint32) for n in ("size","abi","proposal","revision","role","count","reserved0","reserved1")]+[(n,C.c_uint64) for n in ("evidence","plan_id","provenance","seal")]+[("strata",PlanRow*S)]
class Req(C.Structure):
 _fields_=[(n,C.c_uint32) for n in ("size","abi","proposal","revision","capacity","reserved0","reserved1","reserved2")]+[(n,C.c_uint64) for n in ("evidence","audit_id","provenance","expected_challenge","expected_challenge_summary","expected_replication","expected_replication_summary","expected_manifest","expected_plan")]+[("challenge",C.POINTER(m502.Cert)),("challenge_summary",C.POINTER(m502.Summary)),("replication",C.POINTER(m503.Cert)),("replication_summary",C.POINTER(m503.Summary)),("manifest",C.POINTER(Manifest)),("plan",C.POINTER(Plan))]
class Result(C.Structure):
 _fields_=[(n,C.c_uint32) for n in ("index","mask","endpoint_count","distinct_domains","distinct_sessions","max_domain_mult","max_session_mult","repeated_seeds","repeated_parents","repeated_bodies","domain_met","session_met","policy_met","attained","reserved0","reserved1")]
CERT_U32=("size","abi","accepted","status","complete","abstained","revision","reason","endpoint_count","stratum_count","evaluated","attained_count","failed_count","every_bound","canonical","multiplicities","family_attained","valid_positive","valid_negative","authenticity","independence","iid","representative","arbitrary_generalization","robotics_competence","safety","controller","runtime","hardware","execution","policy","safety_authorized","reserved0","reserved1")
class Cert(C.Structure):
 _fields_=[(n,C.c_uint32) for n in CERT_U32]+[(n,C.c_uint64) for n in ("evidence","audit_id","provenance","challenge_identity","challenge_id","replication_identity","replication_id","manifest_identity","manifest_id","plan_identity","plan_id","seal")]+[("failure_indices",C.c_uint32*S),("results",Result*S)]
SUMMARY_U32=("size","abi","status","accepted","complete","abstained","proposal","reason","endpoint_count","stratum_count","evaluated","attained_count","failed_count","every_bound","canonical","multiplicities","family_attained","valid_positive","valid_negative","authenticity","independence","iid","representative","arbitrary_generalization","robotics_competence","safety","execution")
class Summary(C.Structure):
 _fields_=[(n,C.c_uint32) for n in SUMMARY_U32]+[(n,C.c_uint64) for n in ("audit_id","challenge_id","replication_id","manifest_id","plan_id")]
def ident(lib,v):return lib.wm_certificate_content_id(C.cast(C.byref(v),C.POINTER(C.c_ubyte)),C.sizeof(v))
def clone(v):return type(v).from_buffer_copy(bytes(v))
def upstream(lib,unavailable=False):
 ch=m503.challenge_fixture(lib,unavailable);bounds=m503.boundaries(lib);rep=m503.invoke(lib,ch,bounds);assert rep[0]==0;return ch,(rep[1],rep[2])
def invoke(lib,up,capacity=7,mutate=None):
 (ch,chs),(rep,reps)=up;ch,chs,rep,reps=map(clone,(ch,chs,rep,reps))
 manifest=Manifest(C.sizeof(Manifest),168,1,1,1,ch.count,0,0,50410,50411,50412,50413)
 masks=[]
 for i in range(ch.count):
  mask=ch.results[i].novelty if ch.complete else (1,2,4,7)[i%4];masks.append(mask);group=(0 if mask==1 else 1 if mask==2 else 2 if mask==4 else 3);within=i%4
  domain=1000*(group+1)+within;session=5000+1000*group+within
  if mask==4 and within==1:domain=3000;session=7000
  if mask==7 and within in (1,2):domain=4000;session=8000
  endpoint_id=ch.results[i].endpoint_id if ch.complete else 110+10*i
  manifest.rows[i]=Row(i,mask,0,0,endpoint_id,domain,session,9000+i,10000+i,11000+i,12000+i)
 plan=Plan(C.sizeof(Plan),168,1,1,1,4,0,0,50420,50421,50422,50423)
 for i,mask in enumerate((1,2,4,7)):plan.strata[i]=PlanRow(i,mask,4,4,0,0,0,0)
 req=Req(C.sizeof(Req),168,1,1,capacity,0,0,0,50401,50402,50403,ident(lib,ch),ident(lib,chs),ident(lib,rep),ident(lib,reps),ident(lib,manifest),ident(lib,plan),C.pointer(ch),C.pointer(chs),C.pointer(rep),C.pointer(reps),C.pointer(manifest),C.pointer(plan))
 out,s=Cert(),Summary();C.memset(C.byref(out),0xA5,C.sizeof(out));C.memset(C.byref(s),0x5A,C.sizeof(s));before=bytes(out),bytes(s)
 if mutate:mutate(req,ch,chs,rep,reps,manifest,plan)
 code=lib.wm_audit_presealed_novelty_source_lineage(C.byref(req),C.byref(out),C.byref(s));return code,out,s,before,req,ch,chs,rep,reps,manifest,plan
def rejected(x):return x[0]!=0 and bytes(x[1])==x[3][0] and bytes(x[2])==x[3][1]
def main():
 lib=C.CDLL(str(DLL));lib.wm_certificate_content_id.restype=C.c_uint64
 for fn in ("wm_plan_exact_binomial_acceptance_boundaries","wm_join_presealed_acceptance_boundary_attainment","wm_audit_presealed_multi_endpoint_acceptance_suite","wm_audit_presealed_factorial_benchmark_coverage","wm_audit_presealed_out_of_design_generalization_challenge","wm_audit_presealed_novelty_stratified_replication","wm_audit_presealed_novelty_source_lineage"):getattr(lib,fn).restype=C.c_uint32
 up=upstream(lib);good=invoke(lib,up);c=good[1]
 expected=[(1,4,4,1,1),(2,4,4,1,1),(4,3,3,2,0),(7,2,2,3,0)]
 exact=bool(good[0]==0 and c.complete and c.every_bound and c.canonical and c.multiplicities and not c.family_attained and c.valid_negative and [(c.results[i].mask,c.results[i].distinct_domains,c.results[i].distinct_sessions,c.results[i].max_domain_mult,c.results[i].attained) for i in range(4)]==expected and list(c.failure_indices[:2])==[2,3] and all(c.results[i].endpoint_count==4 for i in range(4)))
 unavailable=invoke(lib,upstream(lib,True));capacity=invoke(lib,up,capacity=3);abstain=unavailable[0]==capacity[0]==0 and unavailable[1].reason==1 and capacity[1].reason==2
 bad=[
  invoke(lib,up,mutate=lambda q,c,cs,r,rs,m,p:setattr(m.rows[0],"domain",99999)),
  invoke(lib,up,mutate=lambda q,c,cs,r,rs,m,p:setattr(m.rows[1],"endpoint_id",m.rows[0].endpoint_id)),
  invoke(lib,up,mutate=lambda q,c,cs,r,rs,m,p:setattr(m.rows[1],"attestation",m.rows[0].attestation)),
  invoke(lib,up,mutate=lambda q,c,cs,r,rs,m,p:setattr(m,"count",15)),
  invoke(lib,up,mutate=lambda q,c,cs,r,rs,m,p:setattr(m.rows[16-1],"index",0)),
  invoke(lib,up,mutate=lambda q,c,cs,r,rs,m,p:setattr(p.strata[2],"allow_seeds",1)),
  invoke(lib,up,mutate=lambda q,c,cs,r,rs,m,p:setattr(p.strata[1],"mask",1)),
  invoke(lib,up,mutate=lambda q,c,cs,r,rs,m,p:setattr(r.results[0],"observed",3)),
  invoke(lib,up,mutate=lambda q,c,cs,r,rs,m,p:setattr(c.results[0],"endpoint_id",999)),
  invoke(lib,up,mutate=lambda q,c,cs,r,rs,m,p:setattr(q,"reserved0",1))]
 refusal=all(rejected(x) for x in bad);shared=C.create_string_buffer(max(C.sizeof(Cert),C.sizeof(Summary)));before=bytes(shared);alias_code=lib.wm_audit_presealed_novelty_source_lineage(C.byref(good[4]),C.cast(shared,C.POINTER(Cert)),C.cast(shared,C.POINTER(Summary)))
 deterministic=bytes(c)==bytes(invoke(lib,up)[1]);authority=not any(getattr(c,n) for n in ("authenticity","independence","iid","representative","arbitrary_generalization","robotics_competence","safety","controller","runtime","hardware","execution","policy","safety_authorized"))
 metadata=json.loads((R/"build-round504/worldmodel-action-filter-metadata.json").read_text());tests=subprocess.run(["ctest","--test-dir",str(R/"build-round504"),"-C","Release","--output-on-failure"],capture_output=True,text=True);passed=tests.stdout.count("   Passed")
 gates={"all_sixteen_endpoints_lineage_bound_and_multiplicities_exposed":exact,"per_stratum_domain_session_diversity_and_failures_exact":exact,"upstream_unavailable_and_capacity_abstentions_distinct":abstain,"source_edit_duplicate_omission_order_policy_upstream_reserved_and_alias_reject":refusal and alias_code==7 and bytes(shared)==before,"byte_deterministic":deterministic,"authenticity_independence_iid_representativeness_generalization_safety_and_execution_denied":authority,"package_metadata_abi168":metadata.get("package_version")=="1.68.0" and metadata.get("presealed_novelty_source_lineage_audit_abi_version")==168,"native_suite_171_of_171":tests.returncode==0 and passed==171}
 report={"round":504,"result":"PASS" if all(gates.values()) else "FAIL","gates":gates,"strata":[{"mask":1,"domains":4,"sessions":4,"max_multiplicity":1,"attained":True},{"mask":2,"domains":4,"sessions":4,"max_multiplicity":1,"attained":True},{"mask":4,"domains":3,"sessions":3,"max_multiplicity":2,"attained":False},{"mask":7,"domains":2,"sessions":2,"max_multiplicity":3,"attained":False}],"failure_indices":[2,3],"abstention_diagnostics":[[unavailable[0],unavailable[1].reason],[capacity[0],capacity[1].reason]],"refusal_codes":[x[0] for x in bad]+[alias_code],"native_tests":f"{passed}/171","claim_boundary":"declared source-lineage completeness and diversity only; identity authenticity, stochastic independence, iid sampling, source representativeness, arbitrary-environment generalization, safety, and execution remain unproven","execution_authorized":False,"project_complete":False}
 (R/"data/round-504-presealed-novelty-source-lineage-audit.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));return 0 if report["result"]=="PASS" else 1
if __name__=="__main__":raise SystemExit(main())
