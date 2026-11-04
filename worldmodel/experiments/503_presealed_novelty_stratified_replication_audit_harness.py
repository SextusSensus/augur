"""Focused ABI167 exact novelty-stratified replication verifier."""
import ctypes as C
import importlib.util
import json
import pathlib
import subprocess

R=pathlib.Path(__file__).resolve().parents[1]; DLL=R/"build-round503/Release/worldmodel_action_filter.dll"; N=7
def load(name,file):
 spec=importlib.util.spec_from_file_location(name,R/"experiments"/file);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
m502=load("r502_for_503","502_presealed_out_of_design_generalization_challenge_harness.py")
m501=m502.m501;m500=m502.m500
m498=load("r498_for_503","498_exact_binomial_acceptance_boundary_planning_harness.py")

class PlanRow(C.Structure):
 _fields_=[(n,C.c_uint32) for n in ("index","mask","minimum_count","reserved0")]+[(n,C.c_uint64) for n in ("expected_plan","expected_cert","expected_summary")]
class Plan(C.Structure):
 _fields_=[(n,C.c_uint32) for n in ("size","abi","proposal","revision","role","count","reserved0","reserved1")]+[(n,C.c_uint64) for n in ("evidence","plan_id","provenance","seal","family_num","family_den")]+[("strata",PlanRow*N)]
class Binding(C.Structure):
 _fields_=[("plan",C.POINTER(m498.Plan)),("cert",C.POINTER(m498.Cert)),("summary",C.POINTER(m498.Summary))]
class Req(C.Structure):
 _fields_=[(n,C.c_uint32) for n in ("size","abi","proposal","revision","binding_count","capacity","reserved0","reserved1")]+[(n,C.c_uint64) for n in ("evidence","audit_id","provenance","expected_challenge","expected_challenge_summary","expected_plan")]+[("challenge",C.POINTER(m502.Cert)),("challenge_summary",C.POINTER(m502.Summary)),("plan",C.POINTER(Plan)),("bindings",C.POINTER(Binding))]
class Result(C.Structure):
 _fields_=[(n,C.c_uint32) for n in ("index","mask","minimum_count","observed","positive","negative","boundary","attained")]+[(n,C.c_uint64) for n in ("boundary_plan_id","floor_num","floor_den","delta_num","delta_den")]
CERT_U32=("size","abi","accepted","status","complete","abstained","revision","reason","count","evaluated","attained_count","failed_count","every_stratified","replication_met","exact_boundaries","family_budget","family_attained","valid_positive","valid_negative","bernoulli","independence","iid","representative","arbitrary_generalization","robotics_competence","safety","controller","runtime","hardware","execution","policy","safety_authorized","reserved0","reserved1")
class Cert(C.Structure):
 _fields_=[(n,C.c_uint32) for n in CERT_U32]+[(n,C.c_uint64) for n in ("evidence","audit_id","provenance","challenge_identity","challenge_id","plan_identity","plan_id","seal","family_num","family_den")]+[("failure_indices",C.c_uint32*N),("results",Result*N)]
SUMMARY_U32=("size","abi","status","accepted","complete","abstained","proposal","reason","count","evaluated","attained_count","failed_count","every_stratified","replication_met","exact_boundaries","family_budget","family_attained","valid_positive","valid_negative","bernoulli","independence","iid","representative","arbitrary_generalization","robotics_competence","safety","execution")
class Summary(C.Structure):
 _fields_=[(n,C.c_uint32) for n in SUMMARY_U32]+[(n,C.c_uint64) for n in ("audit_id","challenge_id","plan_id","family_num","family_den")]
def ident(lib,v):return lib.wm_certificate_content_id(C.cast(C.byref(v),C.POINTER(C.c_ubyte)),C.sizeof(v))
def clone(v):return type(v).from_buffer_copy(bytes(v))

def joins(lib):
 out=[]
 for i in range(16):
  plan=m500.m499.planning(lib);rep=m500.m499.replication(lib,negative=i in (10,14,15))
  call=m500.m499.invoke(lib,plan,rep,mutate=lambda q,p,pc,ps,r,rs,i=i:(setattr(q,"evidence",503100+i*4),setattr(q,"join_id",503101+i*4),setattr(q,"provenance",503102+i*4),setattr(q,"seal",503103+i*4)))
  assert call[0]==0;out.append((call[1],call[2]))
 return tuple(out)
def challenge_fixture(lib,unavailable=False):
 first,second,negative=m500.join_fixtures(lib);fourth=m501.fourth_join(lib)
 train=((100,300,500),(100,400,500),(200,300,500),(200,400,500))
 cov=m501.invoke(lib,m501.suite(lib,(first,second,fourth,negative),train));assert cov[0]==0
 tuples=((900,300,500),(901,300,500),(902,300,500),(903,300,500),
         (100,900,500),(100,901,500),(100,902,500),(100,903,500),
         (100,300,900),(100,300,901),(100,300,902),(100,300,903),
         (904,904,904),(905,905,905),(906,906,906),(907,907,907))
 masks=(1,)*4+(2,)*4+(4,)*4+(7,)*4
 if unavailable:
  js=(first,m500.unavailable_join(lib));ts=tuples[:2];ms=masks[:2]
 else:js=joins(lib);ts=tuples;ms=masks
 su=m502.challenge_suite(lib,js,ts)
 call=m502.invoke(lib,(cov[5],cov[1],cov[2]),su,ts,ms);assert call[0]==0
 return call[1],call[2]
def boundaries(lib):
 out=[]
 for i in range(4):
  def mutate(q,p,i=i):
   q.evidence=503300+i*8;q.evaluation_id=503301+i*8;q.provenance=503302+i*8
   p.evidence=503303+i*8;p.plan_id=503304+i*8;p.provenance=503305+i*8;p.seal=503306+i*8
   q.expected_plan=ident(lib,p)
  call=m498.invoke(lib,trials=(4,),floor=(1,2),delta=(1,8),mutate=mutate)
  assert call[0]==0 and call[1].complete and call[1].rows[0].minimum_covered==4
  out.append((call[5],call[1],call[2]))
 return out
def invoke(lib,challenge,bounds,capacity=7,mutate=None):
 ch,chs=map(clone,challenge);bs=[tuple(clone(x) for x in t) for t in bounds]
 plan=Plan(C.sizeof(Plan),167,1,1,1,4,0,0,50310,50311,50312,50313,4,8)
 for i,(mask,b) in enumerate(zip((1,2,4,7),bs)):plan.strata[i]=PlanRow(i,mask,4,0,ident(lib,b[0]),ident(lib,b[1]),ident(lib,b[2]))
 bindings=(Binding*4)()
 for i,b in enumerate(bs):bindings[i]=Binding(C.pointer(b[0]),C.pointer(b[1]),C.pointer(b[2]))
 req=Req(C.sizeof(Req),167,1,1,4,capacity,0,0,50301,50302,50303,ident(lib,ch),ident(lib,chs),ident(lib,plan),C.pointer(ch),C.pointer(chs),C.pointer(plan),bindings)
 out,s=Cert(),Summary();C.memset(C.byref(out),0xA5,C.sizeof(out));C.memset(C.byref(s),0x5A,C.sizeof(s));before=bytes(out),bytes(s)
 if mutate:mutate(req,ch,chs,plan,bindings,bs)
 code=lib.wm_audit_presealed_novelty_stratified_replication(C.byref(req),C.byref(out),C.byref(s))
 return code,out,s,before,req,ch,chs,plan,bindings,bs
def rejected(x):return x[0]!=0 and bytes(x[1])==x[3][0] and bytes(x[2])==x[3][1]
def main():
 lib=C.CDLL(str(DLL));lib.wm_certificate_content_id.restype=C.c_uint64
 for fn in ("wm_plan_exact_binomial_acceptance_boundaries","wm_join_presealed_acceptance_boundary_attainment","wm_audit_presealed_multi_endpoint_acceptance_suite","wm_audit_presealed_factorial_benchmark_coverage","wm_audit_presealed_out_of_design_generalization_challenge","wm_audit_presealed_novelty_stratified_replication"):getattr(lib,fn).restype=C.c_uint32
 challenge=challenge_fixture(lib);bounds=boundaries(lib);good=invoke(lib,challenge,bounds);c=good[1]
 exact=bool(good[0]==0 and c.complete and c.every_stratified and c.replication_met and c.exact_boundaries and c.family_budget and not c.family_attained and c.valid_negative and [(c.results[i].mask,c.results[i].observed,c.results[i].positive,c.results[i].boundary,c.results[i].attained) for i in range(4)]==[(1,4,4,4,1),(2,4,4,4,1),(4,4,3,4,0),(7,4,2,4,0)] and list(c.failure_indices[:2])==[2,3])
 unavailable=invoke(lib,challenge_fixture(lib,True),bounds);capacity=invoke(lib,challenge,bounds,capacity=3)
 abstain=unavailable[0]==capacity[0]==0 and unavailable[1].reason==1 and capacity[1].reason==2
 bad=[
  invoke(lib,challenge,bounds,mutate=lambda q,c,cs,p,b,bs:setattr(p,"family_num",3)),
  invoke(lib,challenge,bounds,mutate=lambda q,c,cs,p,b,bs:setattr(p.strata[1],"mask",1)),
  invoke(lib,challenge,bounds,mutate=lambda q,c,cs,p,b,bs:setattr(p,"count",3)),
  invoke(lib,challenge,bounds,mutate=lambda q,c,cs,p,b,bs:setattr(p.strata[4],"mask",6)),
  invoke(lib,challenge,bounds,mutate=lambda q,c,cs,p,b,bs:setattr(q,"binding_count",3)),
  invoke(lib,challenge,bounds,mutate=lambda q,c,cs,p,b,bs:setattr(b[0],"plan",C.pointer(bs[1][0]))),
  invoke(lib,challenge,bounds,mutate=lambda q,c,cs,p,b,bs:setattr(bs[0][1],"plan_id",bs[0][1].plan_id+1)),
  invoke(lib,challenge,bounds,mutate=lambda q,c,cs,p,b,bs:setattr(c.results[0],"novelty",2)),
  invoke(lib,challenge,bounds,mutate=lambda q,c,cs,p,b,bs:setattr(q,"reserved0",1))]
 refusal=all(rejected(x) for x in bad)
 shared=C.create_string_buffer(max(C.sizeof(Cert),C.sizeof(Summary)));before=bytes(shared)
 alias_code=lib.wm_audit_presealed_novelty_stratified_replication(C.byref(good[4]),C.cast(shared,C.POINTER(Cert)),C.cast(shared,C.POINTER(Summary)))
 deterministic=bytes(c)==bytes(invoke(lib,challenge,bounds)[1]);authority=not any(getattr(c,n) for n in ("bernoulli","independence","iid","representative","arbitrary_generalization","robotics_competence","safety","controller","runtime","hardware","execution","policy","safety_authorized"))
 metadata=json.loads((R/"build-round503/worldmodel-action-filter-metadata.json").read_text());tests=subprocess.run(["ctest","--test-dir",str(R/"build-round503"),"-C","Release","--output-on-failure"],capture_output=True,text=True);passed=tests.stdout.count("   Passed")
 gates={"four_novelty_strata_replicated_and_exact_boundaries_bound":exact,"family_error_budget_exact_and_mixed_attainment_preserved":exact,"challenge_unavailable_and_capacity_abstentions_distinct":abstain,"overspend_duplicate_missing_hidden_binding_edit_upstream_edit_reserved_and_alias_reject":refusal and alias_code==7 and bytes(shared)==before,"byte_deterministic":deterministic,"sampling_iid_representativeness_generalization_competence_safety_and_execution_denied":authority,"package_metadata_abi167":metadata.get("package_version")=="1.67.0" and metadata.get("presealed_novelty_stratified_replication_audit_abi_version")==167,"native_suite_170_of_170":tests.returncode==0 and passed==170}
 report={"round":503,"result":"PASS" if all(gates.values()) else "FAIL","gates":gates,"strata":[{"mask":1,"successes":"4/4","boundary":4,"attained":True},{"mask":2,"successes":"4/4","boundary":4,"attained":True},{"mask":4,"successes":"3/4","boundary":4,"attained":False},{"mask":7,"successes":"2/4","boundary":4,"attained":False}],"family_delta":"4/8","failure_indices":[2,3],"abstention_diagnostics":[[unavailable[0],unavailable[1].reason],[capacity[0],capacity[1].reason]],"refusal_codes":[x[0] for x in bad]+[alias_code],"native_tests":f"{passed}/170","claim_boundary":"exact finite-sample novelty-stratum boundaries only; sampling assumptions, representative deployment populations, arbitrary-environment generalization, competence, safety, and execution remain unproven","execution_authorized":False,"project_complete":False}
 (R/"data/round-503-presealed-novelty-stratified-replication-audit.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));return 0 if report["result"]=="PASS" else 1
if __name__=="__main__":raise SystemExit(main())
