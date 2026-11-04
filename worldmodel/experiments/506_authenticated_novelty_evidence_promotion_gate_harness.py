"""Focused ABI170 fail-closed novelty evidence-promotion verifier."""
import ctypes as C
import importlib.util,json,pathlib,subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/"build-round506/Release/worldmodel_action_filter.dll";S=7
def load(n,f):
 spec=importlib.util.spec_from_file_location(n,R/"experiments"/f);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
m505=load("r505_for_506","505_presealed_source_attestation_receipt_audit_harness.py");m504=m505.m504;m503=m504.m503;m502=m503.m502
class PolicyRow(C.Structure):_fields_=[(n,C.c_uint32) for n in ("index","mask","layers","reserved0")]
class Policy(C.Structure):
 _fields_=[(n,C.c_uint32) for n in ("size","abi","proposal","revision","count","reserved0","reserved1","reserved2")]+[(n,C.c_uint64) for n in ("evidence","policy_id","provenance","seal")]+[("strata",PolicyRow*S)]
class Req(C.Structure):
 _fields_=[(n,C.c_uint32) for n in ("size","abi","proposal","revision","capacity","reserved0","reserved1","reserved2")]+[(n,C.c_uint64) for n in ("evidence","evaluation_id","provenance","expected_challenge","expected_challenge_summary","expected_stat","expected_stat_summary","expected_diversity","expected_diversity_summary","expected_auth","expected_auth_summary","expected_policy")]+[("challenge",C.POINTER(m502.Cert)),("challenge_summary",C.POINTER(m502.Summary)),("stat",C.POINTER(m503.Cert)),("stat_summary",C.POINTER(m503.Summary)),("diversity",C.POINTER(m504.Cert)),("diversity_summary",C.POINTER(m504.Summary)),("auth",C.POINTER(m505.Cert)),("auth_summary",C.POINTER(m505.Summary)),("policy",C.POINTER(Policy))]
class Result(C.Structure):
 _fields_=[(n,C.c_uint32) for n in ("index","mask","layers","blockers","stat_attained","diversity_attained","authenticated","promotable","endpoint_count","authenticated_count","reserved0","reserved1")]
CERT_U32=("size","abi","accepted","status","complete","abstained","revision","reason","count","evaluated","promoted_count","blocked_count","all_layers","cross_identity","accounting","family_promotable","valid_positive","valid_negative","arbitrary_generalization","robotics_competence","physical_truth","safety","controller","runtime","hardware","execution","policy_authorized","safety_authorized","reserved0","reserved1")
class Cert(C.Structure):
 _fields_=[(n,C.c_uint32) for n in CERT_U32]+[(n,C.c_uint64) for n in ("evidence","evaluation_id","provenance","challenge_identity","challenge_id","stat_identity","stat_id","diversity_identity","diversity_id","auth_identity","auth_id","policy_identity","policy_id","seal")]+[("failure_indices",C.c_uint32*S),("results",Result*S)]
SUMMARY_U32=("size","abi","status","accepted","complete","abstained","proposal","reason","count","evaluated","promoted_count","blocked_count","all_layers","cross_identity","accounting","family_promotable","valid_positive","valid_negative","arbitrary_generalization","robotics_competence","physical_truth","safety","execution")
class Summary(C.Structure):_fields_=[(n,C.c_uint32) for n in SUMMARY_U32]+[(n,C.c_uint64) for n in ("evaluation_id","challenge_id","stat_id","diversity_id","auth_id","policy_id")]
def ident(lib,v):return lib.wm_certificate_content_id(C.cast(C.byref(v),C.POINTER(C.c_ubyte)),C.sizeof(v))
def clone(v):return type(v).from_buffer_copy(bytes(v))
def chain(lib,auth_unavailable=False):
 raw=m504.upstream(lib);line=m504.invoke(lib,raw);assert line[0]==0 and line[1].complete
 auth=m505.invoke(lib,(line[1],line[2],line[9]),unavailable_index=0 if auth_unavailable else None);assert auth[0]==0
 return raw[0],raw[1],(line[1],line[2]),(auth[1],auth[2])
def invoke(lib,up,capacity=7,mutate=None):
 (ch,chs),(st,sts),(dv,dvs),(au,aus)=[tuple(clone(x) for x in pair) for pair in up]
 policy=Policy(C.sizeof(Policy),170,1,1,4,0,0,0,50610,50611,50612,50613)
 for i,mask in enumerate((1,2,4,7)):policy.strata[i]=PolicyRow(i,mask,7,0)
 req=Req(C.sizeof(Req),170,1,1,capacity,0,0,0,50601,50602,50603,ident(lib,ch),ident(lib,chs),ident(lib,st),ident(lib,sts),ident(lib,dv),ident(lib,dvs),ident(lib,au),ident(lib,aus),ident(lib,policy),C.pointer(ch),C.pointer(chs),C.pointer(st),C.pointer(sts),C.pointer(dv),C.pointer(dvs),C.pointer(au),C.pointer(aus),C.pointer(policy))
 out,s=Cert(),Summary();C.memset(C.byref(out),0xA5,C.sizeof(out));C.memset(C.byref(s),0x5A,C.sizeof(s));before=bytes(out),bytes(s)
 if mutate:mutate(req,ch,chs,st,sts,dv,dvs,au,aus,policy)
 code=lib.wm_evaluate_authenticated_novelty_evidence_promotion(C.byref(req),C.byref(out),C.byref(s));return code,out,s,before,req,ch,chs,st,sts,dv,dvs,au,aus,policy
def rejected(x):return x[0]!=0 and bytes(x[1])==x[3][0] and bytes(x[2])==x[3][1]
def main():
 lib=C.CDLL(str(DLL));lib.wm_certificate_content_id.restype=C.c_uint64
 for fn in ("wm_plan_exact_binomial_acceptance_boundaries","wm_join_presealed_acceptance_boundary_attainment","wm_audit_presealed_multi_endpoint_acceptance_suite","wm_audit_presealed_factorial_benchmark_coverage","wm_audit_presealed_out_of_design_generalization_challenge","wm_audit_presealed_novelty_stratified_replication","wm_audit_presealed_novelty_source_lineage","wm_audit_presealed_source_attestation_receipts","wm_evaluate_authenticated_novelty_evidence_promotion"):getattr(lib,fn).restype=C.c_uint32
 up=chain(lib);good=invoke(lib,up);c=good[1]
 exact=bool(good[0]==0 and c.complete and c.all_layers and c.cross_identity and c.accounting and not c.family_promotable and c.valid_negative and [(c.results[i].mask,c.results[i].stat_attained,c.results[i].diversity_attained,c.results[i].authenticated,c.results[i].blockers,c.results[i].promotable) for i in range(4)]==[(1,1,1,1,0,1),(2,1,1,1,0,1),(4,0,0,0,7,0),(7,0,0,0,7,0)] and list(c.failure_indices[:2])==[2,3])
 unavailable=invoke(lib,chain(lib,True));capacity=invoke(lib,up,capacity=3);abstain=unavailable[0]==capacity[0]==0 and unavailable[1].reason==1 and capacity[1].reason==2
 bad=[
  invoke(lib,up,mutate=lambda q,c,cs,s,ss,d,ds,a,ass,p:setattr(p.strata[0],"layers",6)),
  invoke(lib,up,mutate=lambda q,c,cs,s,ss,d,ds,a,ass,p:setattr(p,"count",3)),
  invoke(lib,up,mutate=lambda q,c,cs,s,ss,d,ds,a,ass,p:setattr(p.strata[1],"mask",1)),
  invoke(lib,up,mutate=lambda q,c,cs,s,ss,d,ds,a,ass,p:setattr(s.results[2],"attained",1)),
  invoke(lib,up,mutate=lambda q,c,cs,s,ss,d,ds,a,ass,p:setattr(d.results[2],"attained",1)),
  invoke(lib,up,mutate=lambda q,c,cs,s,ss,d,ds,a,ass,p:setattr(a.stratum_results[2],"all_authenticated",1)),
  invoke(lib,up,mutate=lambda q,c,cs,s,ss,d,ds,a,ass,p:setattr(d,"challenge_identity",d.challenge_identity+1)),
  invoke(lib,up,mutate=lambda q,c,cs,s,ss,d,ds,a,ass,p:setattr(a,"lineage_identity",a.lineage_identity+1)),
  invoke(lib,up,mutate=lambda q,c,cs,s,ss,d,ds,a,ass,p:setattr(c,"count",15)),
  invoke(lib,up,mutate=lambda q,c,cs,s,ss,d,ds,a,ass,p:setattr(q,"reserved0",1))]
 refusal=all(rejected(x) for x in bad);shared=C.create_string_buffer(max(C.sizeof(Cert),C.sizeof(Summary)));before=bytes(shared);alias_code=lib.wm_evaluate_authenticated_novelty_evidence_promotion(C.byref(good[4]),C.cast(shared,C.POINTER(Cert)),C.cast(shared,C.POINTER(Summary)))
 deterministic=bytes(c)==bytes(invoke(lib,up)[1]);authority=not any(getattr(c,n) for n in ("arbitrary_generalization","robotics_competence","physical_truth","safety","controller","runtime","hardware","execution","policy_authorized","safety_authorized"))
 metadata=json.loads((R/"build-round506/worldmodel-action-filter-metadata.json").read_text());tests=subprocess.run(["ctest","--test-dir",str(R/"build-round506"),"-C","Release","--output-on-failure"],capture_output=True,text=True);passed=tests.stdout.count("   Passed")
 gates={"abi166_through_169_cross_layer_lineage_and_accounting_bound":exact,"all_three_required_layers_and_exact_blocker_masks_preserved":exact,"upstream_unavailable_and_capacity_abstentions_distinct":abstain,"policy_weakening_omission_duplicate_result_substitution_cross_run_edit_reserved_alias_reject":refusal and alias_code==7 and bytes(shared)==before,"byte_deterministic":deterministic,"generalization_competence_physical_truth_safety_and_execution_denied":authority,"package_metadata_abi170":metadata.get("package_version")=="1.70.0" and metadata.get("authenticated_novelty_evidence_promotion_gate_abi_version")==170,"native_suite_173_of_173":tests.returncode==0 and passed==173}
 report={"round":506,"result":"PASS" if all(gates.values()) else "FAIL","gates":gates,"strata":[{"mask":1,"blockers":0,"promotable":True},{"mask":2,"blockers":0,"promotable":True},{"mask":4,"blockers":7,"promotable":False},{"mask":7,"blockers":7,"promotable":False}],"failure_indices":[2,3],"family_promotable":False,"abstention_diagnostics":[[unavailable[0],unavailable[1].reason],[capacity[0],capacity[1].reason]],"refusal_codes":[x[0] for x in bad]+[alias_code],"native_tests":f"{passed}/173","claim_boundary":"fail-closed conjunction for one finite authenticated evidence package only; arbitrary environments, general competence, physical truth, safety, and execution remain unproven","execution_authorized":False,"project_complete":False}
 (R/"data/round-506-authenticated-novelty-evidence-promotion-gate.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));return 0 if report["result"]=="PASS" else 1
if __name__=="__main__":raise SystemExit(main())
