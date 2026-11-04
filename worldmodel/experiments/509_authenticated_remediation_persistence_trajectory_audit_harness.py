"""Focused ABI173 finite persistence, regression, and sealed-order verifier."""
import ctypes as C
import importlib.util,json,pathlib,subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/"build-round509/Release/worldmodel_action_filter.dll";S=7;T=8
def load(n,f):
 spec=importlib.util.spec_from_file_location(n,R/"experiments"/f);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
m508=load("r508_for_509","508_authenticated_evidence_remediation_closure_audit_harness.py");m507=m508.m507;m506=m508.m506
class Entry(C.Structure):_fields_=[("index",C.c_uint32),("reserved",C.c_uint32)]+[(n,C.c_uint64) for n in ("cycle_id","time","rem","rem_summary","promotion","promotion_summary")]
class Manifest(C.Structure):_fields_=[(n,C.c_uint32) for n in ("size","abi","proposal","revision","count","minimum","strata","reserved")]+[(n,C.c_uint64) for n in ("evidence","manifest_id","provenance","seal")]+[("cycles",Entry*T)]
class Binding(C.Structure):_fields_=[("rem",C.POINTER(m507.Cert)),("rem_summary",C.POINTER(m507.Summary)),("promotion",C.POINTER(m506.Cert)),("promotion_summary",C.POINTER(m506.Summary))]
class Req(C.Structure):_fields_=[(n,C.c_uint32) for n in ("size","abi","proposal","revision","binding_count","cycle_capacity","stratum_capacity","expected_minimum")]+[(n,C.c_uint64) for n in ("evidence","evaluation_id","provenance","expected_manifest")]+[("manifest",C.POINTER(Manifest)),("bindings",C.POINTER(Binding))]
class Metric(C.Structure):_fields_=[(n,C.c_uint32) for n in ("first_zero","terminal_run","regression","monotone")]
class Row(C.Structure):_fields_=[("index",C.c_uint32),("mask",C.c_uint32)]+[(n,Metric) for n in ("successes","domains","sessions","receipts","policy","promotion")]+[(n,C.c_uint32) for n in ("persistent","late_regression","reserved0","reserved1")]
CERT_U32=("size","abi","accepted","status","complete","abstained","revision","reason","cycles","evaluated_cycles","minimum","strata","evaluated_strata","persistent_count","nonpersistent_count","regressed_count","policy_unchanged","plan_unchanged","novelty_unchanged","arithmetic_complete","family_persistent","valid_positive","valid_negative","training_causality","future_persistence","arbitrary_generalization","robotics_competence","safety","controller","runtime","hardware","execution","policy_authorized","safety_authorized","reserved0","reserved1")
class Cert(C.Structure):_fields_=[(n,C.c_uint32) for n in CERT_U32]+[(n,C.c_uint64) for n in ("evidence","evaluation_id","provenance","manifest_identity","manifest_id","policy_identity","plan_identity","seal")]+[("nonpersistent_indices",C.c_uint32*S),("rows",Row*S)]
SUMMARY_U32=("size","abi","status","accepted","complete","abstained","proposal","reason","cycles","evaluated_cycles","minimum","strata","evaluated_strata","persistent_count","nonpersistent_count","regressed_count","policy_unchanged","plan_unchanged","novelty_unchanged","arithmetic_complete","family_persistent","valid_positive","valid_negative","training_causality","future_persistence","arbitrary_generalization","robotics_competence","safety","execution")
class Summary(C.Structure):_fields_=[(n,C.c_uint32) for n in SUMMARY_U32]+[(n,C.c_uint64) for n in ("evaluation_id","manifest_id","policy_identity","plan_identity")]
def clone(v):return type(v).from_buffer_copy(bytes(v))
def ident(lib,v):return lib.wm_certificate_content_id(C.cast(C.byref(v),C.POINTER(C.c_ubyte)),C.sizeof(v))
def make_cycle(lib,source,cycle,deficits):
 (br,brs),(bp,bps)=source;rr,rs,pp,ps=map(clone,(br,brs,bp,bps));zero=promoted=0;fail=[]
 for i,vals in enumerate(deficits):
  sd,dd,xd,ad=vals;row=rr.rows[i];pr=pp.results[i];block=(1 if sd else 0)|(2 if dd or xd or row.policy_unresolved else 0)|(4 if ad else 0)
  row.success_deficit=sd;row.domain_deficit=dd;row.session_deficit=xd;row.authentication_deficit=ad;row.any_deficit=1 if block else 0;row.blockers=block;row.promotable=0 if block else 1
  row.successes=max(0,row.boundary-sd);row.domains=max(0,row.required_domains-dd);row.sessions=max(0,row.required_sessions-xd);row.authenticated_count=max(0,row.endpoint_count-ad)
  pr.blockers=block;pr.stat_attained=0 if sd else 1;pr.diversity_attained=0 if dd or xd or row.policy_unresolved else 1;pr.authenticated=0 if ad else 1;pr.promotable=row.promotable;pr.authenticated_count=row.authenticated_count
  if block:fail.append(i)
  else:zero+=1;promoted+=1
 rr.zero_count=zero;rr.deficit_count=len(fail);C.memset(rr.deficit_indices,0,C.sizeof(rr.deficit_indices));pp.promoted_count=promoted;pp.blocked_count=len(fail);C.memset(pp.failure_indices,0,C.sizeof(pp.failure_indices))
 for j,i in enumerate(fail):rr.deficit_indices[j]=i;pp.failure_indices[j]=i
 pp.family_promotable=1 if promoted==rr.count else 0;pp.valid_positive=pp.family_promotable;pp.valid_negative=0 if pp.family_promotable else 1
 ps.promoted_count=pp.promoted_count;ps.blocked_count=pp.blocked_count;ps.family_promotable=pp.family_promotable;ps.valid_positive=pp.valid_positive;ps.valid_negative=pp.valid_negative
 pp.evaluation_id=50910+cycle;ps.evaluation_id=pp.evaluation_id;rr.promotion_identity=ident(lib,pp);rr.promotion_id=pp.evaluation_id;rr.evaluation_id=50920+cycle;rr.manifest_identity=ident(lib,rr.rows)
 rs.zero_count=rr.zero_count;rs.deficit_count=rr.deficit_count;rs.promotion_id=rr.promotion_id;rs.evaluation_id=rr.evaluation_id;rs.manifest_identity=rr.manifest_identity
 return rr,rs,pp,ps
def fixture(lib,unavailable=False):
 base=m508.baseline(lib,unavailable)
 if unavailable:return [(*base[0],*base[1])]+fixture(lib,False)[1:]
 d=[[(0,0,0,0),(0,0,0,0),(1,1,1,1),(2,2,2,1)],[(0,0,0,0),(0,0,0,0),(0,0,0,0),(1,1,1,1)],[(0,0,0,0),(0,0,0,0),(0,0,0,0),(0,0,0,0)],[(0,0,0,0),(0,0,0,0),(0,0,0,0),(1,1,1,0)]]
 return [make_cycle(lib,base,i,x) for i,x in enumerate(d)]
def invoke(lib,cycles,cycle_capacity=8,stratum_capacity=7,mutate=None):
 owned=[];bindings=(Binding*len(cycles))();m=Manifest(C.sizeof(Manifest),173,1,1,len(cycles),2,4,0,50901,50902,50903,50904)
 for i,cycle in enumerate(cycles):
  rr,rs,pp,ps=map(clone,cycle);owned.extend((rr,rs,pp,ps));bindings[i]=Binding(C.pointer(rr),C.pointer(rs),C.pointer(pp),C.pointer(ps));m.cycles[i]=Entry(i,0,100+i,1000+i,ident(lib,rr),ident(lib,rs),ident(lib,pp),ident(lib,ps))
 req=Req(C.sizeof(Req),173,1,1,len(cycles),cycle_capacity,stratum_capacity,2,50905,50906,50907,ident(lib,m),C.pointer(m),bindings);out,s=Cert(),Summary();C.memset(C.byref(out),0xA5,C.sizeof(out));C.memset(C.byref(s),0x5A,C.sizeof(s));before=bytes(out),bytes(s)
 if mutate:mutate(req,m,bindings,owned)
 code=lib.wm_audit_authenticated_remediation_persistence_trajectory(C.byref(req),C.byref(out),C.byref(s));return code,out,s,before,req,m,bindings,owned
def rejected(x):return x[0]!=0 and bytes(x[1])==x[3][0] and bytes(x[2])==x[3][1]
def main():
 lib=C.CDLL(str(DLL));lib.wm_certificate_content_id.restype=C.c_uint64
 for fn in ("wm_plan_exact_binomial_acceptance_boundaries","wm_join_presealed_acceptance_boundary_attainment","wm_audit_presealed_multi_endpoint_acceptance_suite","wm_audit_presealed_factorial_benchmark_coverage","wm_audit_presealed_out_of_design_generalization_challenge","wm_audit_presealed_novelty_stratified_replication","wm_audit_presealed_novelty_source_lineage","wm_audit_presealed_source_attestation_receipts","wm_evaluate_authenticated_novelty_evidence_promotion","wm_derive_authenticated_novelty_evidence_remediation","wm_audit_authenticated_remediation_persistence_trajectory"):getattr(lib,fn).restype=C.c_uint32
 cycles=fixture(lib);good=invoke(lib,cycles);c=good[1]
 exact=good[0]==0 and c.complete and c.persistent_count==3 and c.nonpersistent_count==1 and c.regressed_count==1 and c.rows[2].persistent and c.rows[2].successes.first_zero==1 and c.rows[2].successes.terminal_run==3 and c.rows[3].successes.first_zero==2 and c.rows[3].successes.terminal_run==0 and c.rows[3].successes.regression==1 and not c.rows[3].successes.monotone and c.rows[3].late_regression and not c.family_persistent and c.valid_negative
 unavailable=invoke(lib,fixture(lib,True));capacity=invoke(lib,cycles,cycle_capacity=3);abstain=unavailable[0]==capacity[0]==0 and unavailable[1].reason==1 and capacity[1].reason==2
 def reseal(libcall):
  def f(q,m,b,o):libcall(q,m,b,o);q.expected_manifest=ident(lib,m)
  return f
 bad=[invoke(lib,cycles,mutate=reseal(lambda q,m,b,o:setattr(m.cycles[2],"cycle_id",m.cycles[1].cycle_id))),invoke(lib,cycles,mutate=reseal(lambda q,m,b,o:setattr(m.cycles[3],"time",m.cycles[2].time-1))),invoke(lib,cycles,mutate=lambda q,m,b,o:setattr(q,"binding_count",3)),invoke(lib,cycles,mutate=lambda q,m,b,o:setattr(q,"expected_manifest",q.expected_manifest+1)),invoke(lib,cycles,mutate=reseal(lambda q,m,b,o:setattr(m,"minimum",1))),invoke(lib,cycles,mutate=lambda q,m,b,o:setattr(o[8],"plan_identity",o[8].plan_identity+1)),invoke(lib,cycles,mutate=lambda q,m,b,o:setattr(o[12],"promotion_identity",o[12].promotion_identity+1)),invoke(lib,cycles,mutate=lambda q,m,b,o:setattr(q,"expected_minimum",0))]
 shared=C.create_string_buffer(max(C.sizeof(Cert),C.sizeof(Summary)));before=bytes(shared);alias=lib.wm_audit_authenticated_remediation_persistence_trajectory(C.byref(good[4]),C.cast(shared,C.POINTER(Cert)),C.cast(shared,C.POINTER(Summary)))
 refusal=all(rejected(x) for x in bad) and alias==7 and bytes(shared)==before;deterministic=bytes(c)==bytes(invoke(lib,cycles)[1]);authority=not any(getattr(c,n) for n in ("training_causality","future_persistence","arbitrary_generalization","robotics_competence","safety","controller","runtime","hardware","execution","policy_authorized","safety_authorized"))
 metadata=json.loads((R/"build-round509/worldmodel-action-filter-metadata.json").read_text());tests=subprocess.run(["ctest","--test-dir",str(R/"build-round509"),"-C","Release","--output-on-failure"],capture_output=True,text=True);passed=tests.stdout.count("   Passed")
 gates={"exact_first_zero_terminal_run_monotonicity_and_regression":exact,"late_composed_regression_blocks_persistence_while_embodiment_persists":c.rows[2].persistent==1 and c.rows[3].persistent==0,"upstream_unavailable_and_capacity_abstentions_distinct":abstain,"sealed_order_truncation_threshold_cross_run_identity_reserved_alias_reject":refusal,"byte_deterministic":deterministic,"training_causality_future_persistence_generalization_safety_and_execution_denied":authority,"package_metadata_abi173":metadata.get("package_version")=="1.73.0" and metadata.get("authenticated_remediation_persistence_trajectory_audit_abi_version")==173,"native_suite_176_of_176":tests.returncode==0 and passed==176}
 report={"round":509,"result":"PASS" if all(gates.values()) else "FAIL","gates":gates,"minimum_persistence_cycles":2,"persistent_strata":[0,1,2],"nonpersistent_strata":[3],"composed_success_trajectory":[2,1,0,1],"composed_first_zero_cycle_index":2,"composed_terminal_zero_run":0,"composed_total_regression":1,"native_tests":f"{passed}/176","claim_boundary":"finite observed-cycle persistence only; no training causality, indefinite future persistence, generalization, safety, or execution authority","execution_authorized":False,"project_complete":False}
 (R/"data/round-509-authenticated-remediation-persistence-trajectory-audit.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));return 0 if report["result"]=="PASS" else 1
if __name__=="__main__":raise SystemExit(main())
