"""Focused ABI169 trust-relative source-attestation receipt verifier."""
import ctypes as C
import importlib.util,json,pathlib,subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/"build-round505/Release/worldmodel_action_filter.dll";MAX=16;S=7
def load(n,f):
 spec=importlib.util.spec_from_file_location(n,R/"experiments"/f);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
m504=load("r504_for_505","504_presealed_novelty_source_lineage_audit_harness.py")
class Entity(C.Structure):
 _fields_=[(n,C.c_uint32) for n in ("index","role","trusted","active","reserved0","reserved1","reserved2","reserved3")]+[(n,C.c_uint64) for n in ("entity_id","valid_from","valid_until","authority")]
class Registry(C.Structure):
 _fields_=[(n,C.c_uint32) for n in ("size","abi","proposal","revision","count","reserved0","reserved1","reserved2")]+[(n,C.c_uint64) for n in ("evidence","registry_id","provenance","seal","evaluation_time")]+[("entities",Entity*MAX)]
class Receipt(C.Structure):
 _fields_=[(n,C.c_uint32) for n in ("index","mask","method","reserved0")]+[(n,C.c_uint64) for n in ("receipt_id","issuer_id","verifier_id","subject","verification_time","valid_from","valid_until","expected_cert","expected_summary")]
class Manifest(C.Structure):
 _fields_=[(n,C.c_uint32) for n in ("size","abi","proposal","revision","count","reserved0","reserved1","reserved2")]+[(n,C.c_uint64) for n in ("evidence","manifest_id","provenance","seal")]+[("rows",Receipt*MAX)]
VC_U32=("size","abi","accepted","status","complete","abstained","method","signature_checked","validity_checked","positive","negative","reason","physical_truth","independence","representative","safety","execution","reserved0","reserved1")
class VCert(C.Structure):
 _fields_=[(n,C.c_uint32) for n in VC_U32]+[(n,C.c_uint64) for n in ("evidence","verification_id","provenance","receipt_identity","receipt_id","issuer_id","verifier_id","subject","verification_time","valid_from","valid_until","seal")]
VS_U32=("size","abi","status","accepted","complete","abstained","positive","negative","reason","physical_truth","independence","representative","safety","execution")
class VSummary(C.Structure):
 _fields_=[(n,C.c_uint32) for n in VS_U32]+[(n,C.c_uint64) for n in ("verification_id","receipt_id","issuer_id","verifier_id")]
class Binding(C.Structure):_fields_=[("cert",C.POINTER(VCert)),("summary",C.POINTER(VSummary))]
class Req(C.Structure):
 _fields_=[(n,C.c_uint32) for n in ("size","abi","proposal","revision","binding_count","capacity","reserved0","reserved1")]+[(n,C.c_uint64) for n in ("evidence","audit_id","provenance","expected_lineage","expected_lineage_summary","expected_source_manifest","expected_registry","expected_receipts")]+[("lineage",C.POINTER(m504.Cert)),("lineage_summary",C.POINTER(m504.Summary)),("source_manifest",C.POINTER(m504.Manifest)),("registry",C.POINTER(Registry)),("receipts",C.POINTER(Manifest)),("bindings",C.POINTER(Binding))]
class EndpointResult(C.Structure):
 _fields_=[(n,C.c_uint32) for n in ("index","mask","authenticated","unauthenticated","issuer_registered","issuer_trusted","verifier_registered","verifier_trusted","receipt_current","verification_positive","reserved0","reserved1")]+[(n,C.c_uint64) for n in ("receipt_id","issuer_id","verifier_id","source_attestation")]
class StratumResult(C.Structure):_fields_=[(n,C.c_uint32) for n in ("index","mask","endpoint_count","authenticated_count","unauthenticated_count","all_authenticated","reserved0","reserved1")]
CERT_U32=("size","abi","accepted","status","complete","abstained","revision","reason","endpoint_count","evaluated","authenticated_count","unauthenticated_count","stratum_count","authenticated_strata","failed_strata","every_receipted","registry_complete","family_attained","valid_positive","valid_negative","physical_truth","independence","representative","arbitrary_generalization","robotics_competence","safety","controller","runtime","hardware","execution","policy","safety_authorized","reserved0","reserved1")
class Cert(C.Structure):
 _fields_=[(n,C.c_uint32) for n in CERT_U32]+[(n,C.c_uint64) for n in ("evidence","audit_id","provenance","lineage_identity","lineage_id","source_manifest_identity","source_manifest_id","registry_identity","registry_id","receipt_manifest_identity","receipt_manifest_id","seal")]+[("failure_indices",C.c_uint32*MAX),("endpoint_results",EndpointResult*MAX),("stratum_results",StratumResult*S)]
SUMMARY_U32=("size","abi","status","accepted","complete","abstained","proposal","reason","endpoint_count","evaluated","authenticated_count","unauthenticated_count","stratum_count","authenticated_strata","failed_strata","every_receipted","registry_complete","family_attained","valid_positive","valid_negative","physical_truth","independence","representative","arbitrary_generalization","robotics_competence","safety","execution")
class Summary(C.Structure):_fields_=[(n,C.c_uint32) for n in SUMMARY_U32]+[(n,C.c_uint64) for n in ("audit_id","lineage_id","source_manifest_id","registry_id","receipt_manifest_id")]
def ident(lib,v):return lib.wm_certificate_content_id(C.cast(C.byref(v),C.POINTER(C.c_ubyte)),C.sizeof(v))
def prefix_ident(lib,v,size):
 b=(C.c_ubyte*size).from_buffer_copy(bytes(v)[:size]);return lib.wm_certificate_content_id(b,size)
def clone(v):return type(v).from_buffer_copy(bytes(v))
def upstream(lib):
 raw=m504.upstream(lib);call=m504.invoke(lib,raw);assert call[0]==0 and call[1].complete;return call[1],call[2],call[9]
def invoke(lib,up,capacity=16,unavailable_index=None,mutate=None):
 lineage,lineage_summary,source=map(clone,up)
 registry=Registry(C.sizeof(Registry),169,1,1,3,0,0,0,50510,50511,50512,50513,1000)
 registry.entities[0]=Entity(0,1,1,1,0,0,0,0,100,1,2000,50100)
 registry.entities[1]=Entity(1,1,0,1,0,0,0,0,102,1,2000,50102)
 registry.entities[2]=Entity(2,2,1,1,0,0,0,0,200,1,2000,50200)
 receipts=Manifest(C.sizeof(Manifest),169,1,1,source.count,0,0,0,50520,50521,50522,50523)
 for i in range(source.count):
  issuer=102 if i==15 else 100;until=900 if i==8 else 1500
  receipts.rows[i]=Receipt(i,source.rows[i].mask,1,0,source.rows[i].attestation,issuer,200,ident(lib,source.rows[i]),800,1,until,0,0)
 certs=[];summaries=[]
 for i in range(source.count):
  x=receipts.rows[i];abstained=i==unavailable_index;positive=not abstained and i not in (8,15);negative=not abstained and not positive
  cert=VCert(C.sizeof(VCert),169,1,2 if abstained else 1,0 if abstained else 1,1 if abstained else 0,1,0 if abstained else 1,0 if abstained else 1,1 if positive else 0,1 if negative else 0,1 if abstained else 0,0,0,0,0,0,0,0,505100+i*4,505101+i*4,505102+i*4,prefix_ident(lib,x,Receipt.expected_cert.offset),x.receipt_id,x.issuer_id,x.verifier_id,x.subject,x.verification_time,x.valid_from,x.valid_until,505103+i*4)
  summary=VSummary(C.sizeof(VSummary),169,cert.status,1,cert.complete,cert.abstained,cert.positive,cert.negative,cert.reason,0,0,0,0,0,cert.verification_id,cert.receipt_id,cert.issuer_id,cert.verifier_id)
  certs.append(cert);summaries.append(summary);receipts.rows[i].expected_cert=ident(lib,cert);receipts.rows[i].expected_summary=ident(lib,summary)
 bindings=(Binding*source.count)()
 for i in range(source.count):bindings[i]=Binding(C.pointer(certs[i]),C.pointer(summaries[i]))
 req=Req(C.sizeof(Req),169,1,1,source.count,capacity,0,0,50501,50502,50503,ident(lib,lineage),ident(lib,lineage_summary),ident(lib,source),ident(lib,registry),ident(lib,receipts),C.pointer(lineage),C.pointer(lineage_summary),C.pointer(source),C.pointer(registry),C.pointer(receipts),bindings)
 out,s=Cert(),Summary();C.memset(C.byref(out),0xA5,C.sizeof(out));C.memset(C.byref(s),0x5A,C.sizeof(s));before=bytes(out),bytes(s)
 if mutate:mutate(req,lineage,lineage_summary,source,registry,receipts,bindings,certs,summaries)
 code=lib.wm_audit_presealed_source_attestation_receipts(C.byref(req),C.byref(out),C.byref(s));return code,out,s,before,req,lineage,lineage_summary,source,registry,receipts,bindings,certs,summaries
def rejected(x):return x[0]!=0 and bytes(x[1])==x[3][0] and bytes(x[2])==x[3][1]
def main():
 lib=C.CDLL(str(DLL));lib.wm_certificate_content_id.restype=C.c_uint64
 for fn in ("wm_plan_exact_binomial_acceptance_boundaries","wm_join_presealed_acceptance_boundary_attainment","wm_audit_presealed_multi_endpoint_acceptance_suite","wm_audit_presealed_factorial_benchmark_coverage","wm_audit_presealed_out_of_design_generalization_challenge","wm_audit_presealed_novelty_stratified_replication","wm_audit_presealed_novelty_source_lineage","wm_audit_presealed_source_attestation_receipts"):getattr(lib,fn).restype=C.c_uint32
 up=upstream(lib);good=invoke(lib,up);c=good[1]
 exact=bool(good[0]==0 and c.complete and c.every_receipted and c.registry_complete and not c.family_attained and c.valid_negative and c.authenticated_count==14 and c.unauthenticated_count==2 and list(c.failure_indices[:2])==[8,15] and [(c.stratum_results[i].mask,c.stratum_results[i].authenticated_count,c.stratum_results[i].unauthenticated_count,c.stratum_results[i].all_authenticated) for i in range(4)]==[(1,4,0,1),(2,4,0,1),(4,3,1,0),(7,3,1,0)] and not c.endpoint_results[8].receipt_current and c.endpoint_results[15].issuer_registered and not c.endpoint_results[15].issuer_trusted)
 unavailable=invoke(lib,up,unavailable_index=0);capacity=invoke(lib,up,capacity=15);abstain=unavailable[0]==capacity[0]==0 and unavailable[1].reason==1 and capacity[1].reason==2
 bad=[
  invoke(lib,up,mutate=lambda q,l,ls,s,r,m,b,c,ss:setattr(m.rows[0],"subject",m.rows[1].subject)),
  invoke(lib,up,mutate=lambda q,l,ls,s,r,m,b,c,ss:setattr(m.rows[1],"receipt_id",m.rows[0].receipt_id)),
  invoke(lib,up,mutate=lambda q,l,ls,s,r,m,b,c,ss:setattr(m.rows[0],"issuer_id",999)),
  invoke(lib,up,mutate=lambda q,l,ls,s,r,m,b,c,ss:setattr(m.rows[0],"verifier_id",999)),
  invoke(lib,up,mutate=lambda q,l,ls,s,r,m,b,c,ss:setattr(r,"evaluation_time",2001)),
  invoke(lib,up,mutate=lambda q,l,ls,s,r,m,b,c,ss:setattr(c[0],"positive",0)),
  invoke(lib,up,mutate=lambda q,l,ls,s,r,m,b,c,ss:setattr(b[0],"cert",C.pointer(c[1]))),
  invoke(lib,up,mutate=lambda q,l,ls,s,r,m,b,c,ss:setattr(m,"count",15)),
  invoke(lib,up,mutate=lambda q,l,ls,s,r,m,b,c,ss:setattr(s.rows[0],"attestation",999)),
  invoke(lib,up,mutate=lambda q,l,ls,s,r,m,b,c,ss:setattr(q,"reserved0",1))]
 refusal=all(rejected(x) for x in bad);shared=C.create_string_buffer(max(C.sizeof(Cert),C.sizeof(Summary)));before=bytes(shared);alias_code=lib.wm_audit_presealed_source_attestation_receipts(C.byref(good[4]),C.cast(shared,C.POINTER(Cert)),C.cast(shared,C.POINTER(Summary)))
 deterministic=bytes(c)==bytes(invoke(lib,up)[1]);authority=not any(getattr(c,n) for n in ("physical_truth","independence","representative","arbitrary_generalization","robotics_competence","safety","controller","runtime","hardware","execution","policy","safety_authorized"))
 metadata=json.loads((R/"build-round505/worldmodel-action-filter-metadata.json").read_text());tests=subprocess.run(["ctest","--test-dir",str(R/"build-round505"),"-C","Release","--output-on-failure"],capture_output=True,text=True);passed=tests.stdout.count("   Passed")
 gates={"sixteen_receipt_subjects_and_verification_lineages_content_bound":exact,"trusted_current_positive_and_expired_untrusted_failures_preserved":exact,"verification_unavailable_and_capacity_abstentions_distinct":abstain,"subject_replay_unknown_authority_registry_cert_binding_omission_source_edit_reserved_alias_reject":refusal and alias_code==7 and bytes(shared)==before,"byte_deterministic":deterministic,"physical_truth_independence_representativeness_generalization_safety_and_execution_denied":authority,"package_metadata_abi169":metadata.get("package_version")=="1.69.0" and metadata.get("presealed_source_attestation_receipt_audit_abi_version")==169,"native_suite_172_of_172":tests.returncode==0 and passed==172}
 report={"round":505,"result":"PASS" if all(gates.values()) else "FAIL","gates":gates,"authenticated_endpoints":14,"unauthenticated_failure_indices":[8,15],"failure_reasons":{"8":"expired receipt","15":"registered but untrusted issuer"},"strata_authenticated":["4/4","4/4","3/4","3/4"],"abstention_diagnostics":[[unavailable[0],unavailable[1].reason],[capacity[0],capacity[1].reason]],"refusal_codes":[x[0] for x in bad]+[alias_code],"native_tests":f"{passed}/172","claim_boundary":"authentication relative to a sealed trust registry and external verification certificates only; issuer honesty, objective physical truth, stochastic independence, representativeness, generalization, safety, and execution remain unproven","execution_authorized":False,"project_complete":False}
 (R/"data/round-505-presealed-source-attestation-receipt-audit.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));return 0 if report["result"]=="PASS" else 1
if __name__=="__main__":raise SystemExit(main())
