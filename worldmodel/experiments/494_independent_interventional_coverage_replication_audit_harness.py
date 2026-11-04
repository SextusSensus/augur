"""Focused ABI158 independent interventional-coverage replication verifier."""
import ctypes as C,importlib.util,json,pathlib,subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/"build-round494/Release/worldmodel_action_filter.dll";MB=16;MS=16;MC=256
def load(n,f):
 s=importlib.util.spec_from_file_location(n,R/"experiments"/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
m493=load("r493_for_494","493_held_out_interventional_residual_coverage_audit_harness.py");Audit=m493.Cert;AuditSummary=m493.Summary
class Batch(C.Structure):
 _fields_=[(x,C.c_uint32)for x in("revision","reserved0","reserved1","reserved2")]+[(x,C.c_uint64)for x in("batch_id","site","session","source_family","time_block","seal","acquisition_partition","fit_partition","cal_partition","held_partition","expected")]+[("audit",C.POINTER(Audit)),("summary",C.POINTER(AuditSummary))]
class Contribution(C.Structure):
 _fields_=[(x,C.c_uint32)for x in("canonical_index","stratum_index","meets_floor","reserved0")]+[(x,C.c_uint64)for x in("batch_id","source_family","audit_identity","bound_num","bound_den","covered","held","coverage_num","coverage_den")]
class Stratum(C.Structure):
 _fields_=[(x,C.c_uint32)for x in("domain","assignment","entity_kind","quantity","component","unit","batch_count","source_count","every_meets","replicated","reserved0","reserved1")]+[(x,C.c_uint64)for x in("model","regime","embodiment","space","horizon_num","horizon_den","entity","pooled_covered","pooled_held","pooled_num","pooled_den","min_num","min_den","max_num","max_den")]
class Req(C.Structure):
 _fields_=[(x,C.c_uint32)for x in("size","abi","proposal","revision","batch_count","minimum_batches","minimum_sources","reserved0")]+[(x,C.c_uint64)for x in("evidence","audit_id","provenance","floor_num","floor_den")]+[("batches",C.POINTER(Batch))]
class Cert(C.Structure):
 _fields_=[(x,C.c_uint32)for x in("size","abi","accepted","status","audited","abstained","revision","reason","batch_count","stratum_count","contribution_count","minimum_batches","minimum_sources","canonical_order","unique_lineage","declared_disjoint","exact_counts","every_replicated","every_meets","finite_audit","source_independence","representative","future_coverage","guaranteed_coverage","transport","universal_causal","model_truth","objective_valid","safety","controller","runtime","hardware","execution","policy","safety_authorized","reserved0","reserved1")]+[(x,C.c_uint64)for x in("evidence","audit_id","provenance","floor_num","floor_den","collection")]+[("contributions",Contribution*MC),("strata",Stratum*MS)]
class Summary(C.Structure):
 _fields_=[(x,C.c_uint32)for x in("size","abi","status","accepted","audited","abstained","proposal","reason","batch_count","stratum_count","contribution_count","every_replicated","every_meets","finite_audit","source_independence","representative","future_coverage","guaranteed_coverage","transport","universal_causal","model_truth","objective_valid","safety","controller","runtime","hardware","execution","policy","safety_authorized")]+[(x,C.c_uint64)for x in("audit_id","floor_num","floor_den","collection")]
def clone(x):return type(x).from_buffer_copy(bytes(x))
def identity(lib,x):return lib.wm_certificate_content_id(C.cast(C.byref(x),C.POINTER(C.c_ubyte)),C.sizeof(x))
def seed(lib):
 cs,ss,rows=m493.make_samples(lib);x=m493.invoke(lib,rows);assert x[0]==0 and x[1].audited;return x[1],x[2]
def coverage(lib,base,summary,index,all_covered=False,available=True):
 c,s=clone(base),clone(summary);off=10000*index;c.evidence+=off;c.audit_id+=off;c.provenance+=off;c.collection_identity+=off
 for x in c.samples[:c.sample_count]:
  x.episode+=off;x.source+=off;x.observation+=off;x.state+=off;x.calibration_identity+=off;x.audit_identity+=off;x.action_transition+=off;x.reference_transition+=off
 if all_covered:
  held=[x for x in c.samples[:c.sample_count] if x.role==2];held[-1].residual_num=2;held[-1].absolute_num=2;held[-1].covered=1;z=c.strata[0];z.covered_count=2;z.coverage_num=1;z.coverage_den=1
 if not available:c.status=2;c.audited=0;c.abstained=1;c.reason=1;c.finite_audit=0
 for n in("status","accepted","audited","abstained","reason","sample_count","stratum_count","every_complete","finite_audit"):setattr(s,n,getattr(c,n))
 s.audit_id=c.audit_id;s.alpha_num=c.alpha_num;s.alpha_den=c.alpha_den;s.collection_identity=c.collection_identity
 return c,s
def batches(lib):
 b,z=seed(lib);c0,s0=coverage(lib,b,z,0);c1,s1=coverage(lib,b,z,1,True);cs=[c0,c1];ss=[s0,s1];rows=[]
 for i in range(2):rows.append(Batch(1,0,0,0,49410+i,1+i,49420+i,49430+i,49440+i,49450+i,49460+i,49470+i*10,49471+i*10,49472+i*10,identity(lib,cs[i]),C.pointer(cs[i]),C.pointer(ss[i])))
 return cs,ss,rows
def clone_bundle(lib,cs,ss,rows):
 cc=[clone(x)for x in cs];zz=[clone(x)for x in ss];rr=[]
 for i,x in enumerate(rows):y=clone(x);y.audit=C.pointer(cc[i]);y.summary=C.pointer(zz[i]);y.expected=identity(lib,cc[i]);rr.append(y)
 return cc,zz,rr
def invoke(lib,rows,minb=2,mins=2,floor=(1,2),mutate=None):
 a=(Batch*len(rows))(*rows);q=Req(C.sizeof(Req),158,1,1,len(rows),minb,mins,0,49401,49402,49403,floor[0],floor[1],a);o,z=Cert(),Summary();C.memset(C.byref(o),0xA5,C.sizeof(o));C.memset(C.byref(z),0x5A,C.sizeof(z));before=bytes(o),bytes(z)
 if mutate:mutate(q,a)
 rc=lib.wm_audit_independent_interventional_coverage_replication(C.byref(q),C.byref(o),C.byref(z));return rc,o,z,before,q,a
def rejected(x):return x[0]!=0 and bytes(x[1])==x[3][0] and bytes(x[2])==x[3][1]
def main():
 lib=C.CDLL(str(DLL));lib.wm_certificate_content_id.restype=C.c_uint64;lib.wm_audit_independent_interventional_coverage_replication.restype=C.c_uint32
 cs,ss,rows=batches(lib);good=invoke(lib,rows);c,s=good[1],good[2];z=c.strata[0]
 exact=good[0]==0 and c.status==c.audited==c.finite_audit==1 and c.stratum_count==1 and c.contribution_count==2 and (z.batch_count,z.source_count,z.pooled_covered,z.pooled_held,z.pooled_num,z.pooled_den,z.min_num,z.min_den,z.max_num,z.max_den)==(2,2,3,4,3,4,1,2,1,1)
 below=invoke(lib,rows,floor=(3,4));negative=below[0]==0 and below[1].audited and not below[1].every_meets and [x.meets_floor for x in below[1].contributions[:2]]==[0,1]
 perm=invoke(lib,list(reversed(rows)));deterministic=perm[0]==0 and bytes(perm[1])==bytes(c) and bytes(perm[2])==bytes(s)
 one=invoke(lib,[rows[0]]);same_source=invoke(lib,rows,mutate=lambda q,a:setattr(a[1],"source_family",a[0].source_family));contamination=invoke(lib,rows,mutate=lambda q,a:setattr(a[1],"session",a[0].session))
 ic,isum,ir=clone_bundle(lib,cs,ss,rows);ir[1].audit.contents.strata[0].model+=1;ir[1].expected=identity(lib,ir[1].audit.contents);incomplete=invoke(lib,ir)
 uc,us,ur=clone_bundle(lib,cs,ss,rows);u=ur[0].audit.contents;uz=ur[0].summary.contents;u.status=2;u.audited=0;u.abstained=1;u.reason=1;u.finite_audit=0
 for n in("status","audited","abstained","reason","finite_audit"):setattr(uz,n,getattr(u,n))
 ur[0].expected=identity(lib,u);unavailable=invoke(lib,ur)
 abstentions=all(x[0]==0 and x[1].abstained for x in(unavailable,one,same_source,incomplete,contamination)) and [x[1].reason for x in(unavailable,one,same_source,incomplete,contamination)]==[1,2,3,4,5]
 dc,ds,dr=clone_bundle(lib,cs,ss,rows);dr[1].audit.contents.samples[0].episode=dr[0].audit.contents.samples[0].episode;dr[1].expected=identity(lib,dr[1].audit.contents)
 bad=[invoke(lib,dr),invoke(lib,rows,floor=(2,4)),invoke(lib,rows,mutate=lambda q,a:setattr(q,"reserved0",1)),invoke(lib,rows,mutate=lambda q,a:setattr(a[0].summary.contents,"contribution_count",99) if hasattr(a[0].summary.contents,"contribution_count") else setattr(a[0].summary.contents,"stratum_count",99)),invoke(lib,rows,mutate=lambda q,a:setattr(a[0].audit.contents.strata[0],"coverage_num",2))]
 refusal=all(rejected(x)for x in bad);q=good[4];shared=C.create_string_buffer(max(C.sizeof(Cert),C.sizeof(Summary)));before=bytes(shared);alias_rc=lib.wm_audit_independent_interventional_coverage_replication(C.byref(q),C.cast(shared,C.POINTER(Cert)),C.cast(shared,C.POINTER(Summary)));alias=alias_rc==7 and bytes(shared)==before
 authority=not any(getattr(c,n)for n in("source_independence","representative","future_coverage","guaranteed_coverage","transport","universal_causal","model_truth","objective_valid","safety","controller","runtime","hardware","execution","policy","safety_authorized"));metadata=json.loads((R/"build-round494/worldmodel-action-filter-metadata.json").read_text());suite=subprocess.run(["ctest","--test-dir",str(R/"build-round494"),"-C","Release","--output-on-failure"],capture_output=True,text=True);n=suite.stdout.count("   Passed")
 gates={"abi157_batches_and_embedded_physical_lineage_content_bound":bool(c.unique_lineage and all(x.audit_identity for x in c.contributions[:2])),"exact_per_batch_pooled_and_heterogeneity_fractions":exact,"below_floor_batch_preserved_as_negative_replication":negative,"batch_permutation_byte_deterministic":deterministic,"five_replication_abstentions_distinct":abstentions,"duplicate_noncanonical_floor_summary_fraction_reserved_and_alias_reject_atomically":refusal and alias,"independence_representativeness_future_transport_causality_model_safety_and_authority_denied":authority,"package_metadata_abi158":metadata.get("package_version")=="1.58.0" and metadata.get("independent_interventional_coverage_replication_audit_abi_version")==158,"native_suite_161_of_161":suite.returncode==0 and n==161}
 report={"round":494,"result":"PASS"if all(gates.values())else"FAIL","gates":gates,"batch_coverages":["1/2","1/1"],"pooled_coverage":"3/4","minimum_batch_coverage":"1/2","maximum_batch_coverage":"1/1","coverage_floor":"1/2","negative_replication_floor":"3/4","abstention_diagnostics":[[x[0],x[1].reason]for x in(unavailable,one,same_source,incomplete,contamination)],"refusal_codes":[x[0]for x in bad]+[alias_rc],"native_tests":f"{n}/161","claim_boundary":"finite declared-independent replication only; statistical independence, representativeness, future or guaranteed coverage, transport, causality, safety, and execution remain unproven and unauthorized","execution_authorized":False,"project_complete":False};(R/"data/round-494-independent-interventional-coverage-replication-audit.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));return 0 if report["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
