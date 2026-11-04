"""Focused ABI157 held-out interventional residual coverage verifier."""
import ctypes as C, importlib.util, json, pathlib, subprocess

R=pathlib.Path(__file__).resolve().parents[1]; DLL=R/"build-round493/Release/worldmodel_action_filter.dll"; MX=64; MS=16
def load(n,f):
 s=importlib.util.spec_from_file_location(n,R/"experiments"/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
m492=load("r492_for_493","492_interventional_effect_prediction_calibration_harness.py"); Cal=m492.Cert; CalSummary=m492.Summary
class Sample(C.Structure):
 _fields_=[("role",C.c_uint32),("cell",C.c_uint32),("assignment",C.c_uint32),("reserved0",C.c_uint32)]+[(x,C.c_uint64)for x in("episode","source","observation","state","fit_partition","cal_partition","held_partition","embodiment","space","horizon_num","horizon_den","expected")]+[("calibration",C.POINTER(Cal)),("summary",C.POINTER(CalSummary))]
class SampleResult(C.Structure):
 _fields_=[(x,C.c_uint32)for x in("canonical_index","input_index","role","covered")]+[(x,C.c_uint64)for x in("episode","source","observation","state","calibration_identity","audit_identity","action_transition","reference_transition")]+[("residual_num",C.c_int64),("residual_den",C.c_uint64),("absolute_num",C.c_uint64),("absolute_den",C.c_uint64)]
class Stratum(C.Structure):
 _fields_=[(x,C.c_uint32)for x in("domain","assignment","entity_kind","quantity","component","unit","calibration_count","held_count","rank","covered_count","complete","reserved0")]+[(x,C.c_uint64)for x in("model","regime","embodiment","space","horizon_num","horizon_den","entity","bound_num","bound_den","coverage_num","coverage_den")]
class Req(C.Structure):
 _fields_=[(x,C.c_uint32)for x in("size","abi","proposal","revision","sample_count","minimum_calibration","minimum_held","reserved0")]+[(x,C.c_uint64)for x in("evidence","audit_id","provenance","alpha_num","alpha_den")]+[("samples",C.POINTER(Sample))]
class Cert(C.Structure):
 _fields_=[(x,C.c_uint32)for x in("size","abi","accepted","status","audited","abstained","revision","reason","sample_count","stratum_count","minimum_calibration","minimum_held","canonical_order","unique_lineage","partition_isolation","exact_rational","every_complete","finite_audit","exchangeability_assumed","exchangeability_proven","iid_proven","guaranteed_coverage","future_calibration","population_transport","universal_causal","model_truth","objective_valid","safety","controller","runtime","hardware","execution","policy","safety_authorized","reserved0","reserved1")]+[(x,C.c_uint64)for x in("evidence","audit_id","provenance","alpha_num","alpha_den","collection_identity")]+[("samples",SampleResult*MX),("strata",Stratum*MS)]
class Summary(C.Structure):
 _fields_=[(x,C.c_uint32)for x in("size","abi","status","accepted","audited","abstained","proposal","reason","sample_count","stratum_count","every_complete","finite_audit","exchangeability_proven","guaranteed_coverage","future_calibration","population_transport","universal_causal","model_truth","objective_valid","safety","controller","runtime","hardware","execution","policy","safety_authorized")]+[(x,C.c_uint64)for x in("audit_id","alpha_num","alpha_den","collection_identity")]
def clone(x):return type(x).from_buffer_copy(bytes(x))
def identity(lib,x):return lib.wm_certificate_content_id(C.cast(C.byref(x),C.POINTER(C.c_ubyte)),C.sizeof(x))
def seed(lib):
 f=m492.base(lib);g=m492.invoke(lib,*f);assert g[0]==0 and g[1].calibrated
 return g[1],g[2]
def make_cal(lib,base,base_summary,i,residual,available=True,model=900):
 c,s=clone(base),clone(base_summary);c.evidence=493100+i;c.calibration_id=493200+i;c.provenance=493300+i;c.audit_identity=493400+i;c.audit_id=493500+i;c.action_identity=493600+i;c.action_id=493700+i;c.reference_identity=493800+i;c.reference_id=493900+i;c.correspondence_identity=494000+i;c.correspondence_id=494100+i
 c.required=c.supplied=c.aligned=c.within_count=1
 for j in range(1,len(c.results)):C.memset(C.byref(c.results[j]),0,C.sizeof(c.results[j]))
 r=c.results[0];r.stratum_id=77;r.entity=700;r.entity_kind=1;r.quantity=2;r.component=0;r.unit=3;r.bits=0;r.domain=1;r.within=1;r.model=model;r.regime=800;r.initial_state=495000+i;r.action_transition=496000+i;r.reference_transition=497000+i;r.observed_num=residual;r.observed_den=1;r.predicted_num=0;r.predicted_den=1;r.predicted_lower=0;r.predicted_upper=0;r.interval_den=1;r.residual_num=residual;r.residual_den=1;r.tolerance_num=10;r.tolerance_den=1
 if not available:c.status=2;c.calibrated=0;c.abstained=1;c.reason=1;c.finite_calibration=0
 for n in("status","accepted","calibrated","abstained","reason","required","supplied","aligned","within_count","endpoint_exact","rational_exact","every_aligned","every_within","finite_calibration"):setattr(s,n,getattr(c,n))
 s.calibration_id=c.calibration_id;s.audit_id=c.audit_id;s.action_id=c.action_id;s.reference_id=c.reference_id;s.correspondence_id=c.correspondence_id
 return c,s
def make_samples(lib,available=True):
 b,z=seed(lib);residuals=[1,2,2,2,4];cs=[];ss=[]
 for i,r in enumerate(residuals):c,s=make_cal(lib,b,z,i,r,available or i!=0);cs.append(c);ss.append(s)
 rows=[]
 for i in range(5):
  role=1 if i<3 else 2;offset=100 if role==1 else 200
  rows.append(Sample(role,0,1,0,5000+i,5100+i,5200+i,5300+i,offset,offset+1,offset+2,5400,5500,1,1,identity(lib,cs[i]),C.pointer(cs[i]),C.pointer(ss[i])))
 return cs,ss,rows
def clone_bundle(lib,cs,ss,rows):
 cc=[clone(x) for x in cs];zz=[clone(x) for x in ss];rr=[]
 for i,x in enumerate(rows):
  y=clone(x);y.calibration=C.pointer(cc[i]);y.summary=C.pointer(zz[i]);y.expected=identity(lib,cc[i]);rr.append(y)
 return cc,zz,rr
def invoke(lib,rows,mincal=3,minheld=2,alpha=(1,2),mutate=None):
 a=(Sample*len(rows))(*rows);q=Req(C.sizeof(Req),157,1,1,len(rows),mincal,minheld,0,49301,49302,49303,alpha[0],alpha[1],a);o,z=Cert(),Summary();C.memset(C.byref(o),0xA5,C.sizeof(o));C.memset(C.byref(z),0x5A,C.sizeof(z));before=bytes(o),bytes(z)
 if mutate:mutate(q,a)
 rc=lib.wm_audit_held_out_interventional_residual_coverage(C.byref(q),C.byref(o),C.byref(z));return rc,o,z,before,q,a
def rejected(x):return x[0]!=0 and bytes(x[1])==x[3][0] and bytes(x[2])==x[3][1]
def main():
 lib=C.CDLL(str(DLL));lib.wm_certificate_content_id.restype=C.c_uint64;lib.wm_audit_held_out_interventional_residual_coverage.restype=C.c_uint32
 cs,ss,rows=make_samples(lib);good=invoke(lib,rows);c,s=good[1],good[2]
 exact=good[0]==0 and c.status==c.audited==c.finite_audit==1 and c.stratum_count==1 and c.every_complete and (c.strata[0].calibration_count,c.strata[0].held_count,c.strata[0].rank,c.strata[0].bound_num,c.strata[0].bound_den,c.strata[0].covered_count,c.strata[0].coverage_num,c.strata[0].coverage_den)==(3,2,2,2,1,1,1,2)
 miss_reported=exact and [x.covered for x in c.samples[:5] if x.role==2]==[1,0]
 perm=invoke(lib,list(reversed(rows)));permutation=perm[0]==0 and bytes(perm[1])==bytes(c) and bytes(perm[2])==bytes(s)
 contamination=invoke(lib,rows,mutate=lambda q,a:setattr(a[3],"fit_partition",a[0].fit_partition))
 rank=invoke(lib,rows,mincal=4);held=invoke(lib,rows,minheld=3)
 incomplete_rows=[clone(x) for x in rows];incomplete_rows[4].calibration.contents.results[0].model=901;incomplete_rows[4].expected=identity(lib,incomplete_rows[4].calibration.contents);incomplete=invoke(lib,incomplete_rows)
 unavailable_cs,unavailable_ss,unavailable_rows=clone_bundle(lib,cs,ss,rows);uc=unavailable_cs[0];us=unavailable_ss[0];uc.status=2;uc.calibrated=0;uc.abstained=1;uc.reason=1;uc.finite_calibration=0
 for n in("status","calibrated","abstained","reason","finite_calibration"):setattr(us,n,getattr(uc,n))
 unavailable_rows[0].expected=identity(lib,uc);unavailable=invoke(lib,unavailable_rows)
 abstentions=all(x[0]==0 and x[1].abstained for x in (unavailable,contamination,rank,held,incomplete)) and [x[1].reason for x in (unavailable,contamination,rank,held,incomplete)]==[1,2,3,4,5]
 duplicate_cs,duplicate_ss,duplicate_rows=clone_bundle(lib,cs,ss,rows);duplicate_rows[4].calibration.contents.audit_identity=duplicate_rows[3].calibration.contents.audit_identity;duplicate_rows[4].expected=identity(lib,duplicate_rows[4].calibration.contents)
 bad=[invoke(lib,duplicate_rows),invoke(lib,rows,alpha=(0,1)),invoke(lib,rows,alpha=(1,1)),invoke(lib,rows,alpha=(2,4)),invoke(lib,rows,mutate=lambda q,a:setattr(q,"reserved0",1)),invoke(lib,rows,mutate=lambda q,a:setattr(a[0].summary.contents,"aligned",99))]
 refusal=all(rejected(x) for x in bad)
 q=good[4];shared=C.create_string_buffer(max(C.sizeof(Cert),C.sizeof(Summary)));before=bytes(shared);alias_rc=lib.wm_audit_held_out_interventional_residual_coverage(C.byref(q),C.cast(shared,C.POINTER(Cert)),C.cast(shared,C.POINTER(Summary)));alias=alias_rc==7 and bytes(shared)==before
 authority=not any(getattr(c,n) for n in("exchangeability_proven","iid_proven","guaranteed_coverage","future_calibration","population_transport","universal_causal","model_truth","objective_valid","safety","controller","runtime","hardware","execution","policy","safety_authorized"))
 metadata=json.loads((R/"build-round493/worldmodel-action-filter-metadata.json").read_text())
 suite=subprocess.run(["ctest","--test-dir",str(R/"build-round493"),"-C","Release","--output-on-failure"],capture_output=True,text=True);n=suite.stdout.count("   Passed")
 gates={"abi156_audit_transition_and_episode_lineage_content_bound":bool(c.unique_lineage and all(x.calibration_identity and x.audit_identity and x.action_transition and x.reference_transition for x in c.samples[:5])),"exact_split_conformal_rank_bound_and_held_out_coverage":exact,"held_out_miss_reported_without_retuning":miss_reported,"calibration_and_held_out_partitions_isolated":bool(c.partition_isolation),"input_permutation_and_equal_residual_ties_byte_deterministic":permutation,"five_accepted_abstentions_are_distinct":abstentions,"duplicate_relabel_alpha_summary_reserved_and_alias_reject_atomically":refusal and alias,"exchangeability_future_transport_causality_model_objective_safety_and_authority_denied":authority,"package_metadata_abi157":metadata.get("package_version")=="1.57.0" and metadata.get("held_out_interventional_residual_coverage_audit_abi_version")==157,"native_suite_160_of_160":suite.returncode==0 and n==160}
 report={"round":493,"result":"PASS" if all(gates.values()) else "FAIL","gates":gates,"calibration_absolute_residuals":["1/1","2/1","2/1"],"held_out_absolute_residuals":["2/1","4/1"],"alpha":"1/2","rank":2,"bound":"2/1","held_out_coverage":"1/2","abstention_diagnostics":[[x[0],x[1].reason] for x in (unavailable,contamination,rank,held,incomplete)],"refusal_codes":[x[0] for x in bad]+[alias_rc],"native_tests":f"{n}/160","claim_boundary":"finite observed held-out coverage only; exchangeability, guaranteed conformal or future coverage, transport, universal causality, model truth, safety, and execution remain unproven and unauthorized","execution_authorized":False,"project_complete":False};(R/"data/round-493-held-out-interventional-residual-coverage-audit.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));return 0 if report["result"]=="PASS" else 1
if __name__=="__main__":raise SystemExit(main())
