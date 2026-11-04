"""Focused logical ABI142 evidence-deficit closure verifier."""
import ctypes as C,importlib.util,json,pathlib,subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/"build-round478/Release/worldmodel_action_filter.dll";MS=16
def load(n,f):
 s=importlib.util.spec_from_file_location(n,R/"experiments"/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
m477=load("r477_for_478","477_evidence_acquisition_deficit_manifest_harness.py");m476=m477.m;Gate=m476.Cert;Manifest=m477.Cert;Stratum=m476.Result
class Result(C.Structure):
 _fields_=[("key_identity",C.c_uint64)]+[(z,C.c_uint32)for z in("prior_qualified","later_qualified","classification","reserved0")]+[(z,C.c_uint64)for z in("prior_source_deficit_sum","later_source_deficit_sum")]+[(z,C.c_uint32)for z in("prior_coverage_failures","later_coverage_failures","causality","reserved1")]+[("prior",Stratum),("later",Stratum)]
class Req(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","proposal","revision","reserved0","reserved1","reserved2","reserved3")]+[(z,C.c_uint64)for z in("evidence","audit_id","provenance","expected_manifest","expected_prior_gate","expected_later_gate")]+[("manifest",C.POINTER(Manifest)),("prior_gate",C.POINTER(Gate)),("later_gate",C.POINTER(Gate))]
class Cert(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","accepted","status","complete","revision","stratum_count","closed_count","improved_count","unchanged_count","regressed_count","manifest_replay","later_valid","policy_match","key_set_match","causality","independence","representative","future_coverage","model_adequacy","reserved")]+[(z,C.c_uint64)for z in("evidence","audit_id","provenance","manifest_identity","manifest_id","prior_gate_identity","prior_gate_id","later_gate_identity","later_gate_id","policy_identity","policy_id")]+[("results",Result*MS)]
class Summary(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","status","accepted","complete","proposal","stratum_count","closed_count","improved_count","unchanged_count","regressed_count","causality","independence","representative","future_coverage","model_adequacy","collection","scheduling","data_write","controller","runtime","hardware","execution","policy_authorized","safety")]+[(z,C.c_uint64)for z in("audit_id","manifest_id","prior_gate_id","later_gate_id","policy_id")]
def identity(lib,x):return m476.identity(lib,x)
def clone(x):return type(x).from_buffer_copy(bytes(x))
def fixtures(lib):
 audit,p,benign,adverse=m476.fixture(lib);prior=m476.invoke(lib,audit,p)[1];manifest=m477.invoke(lib,prior)[1];later_audit=clone(audit)
 for x in later_audit.strata[:later_audit.stratum_count]:
  if x.coverage.key_identity==identity(lib,benign):x.unique_environments=x.unique_sessions=2
  else:x.coverage.marginal_numerator,x.coverage.marginal_denominator=4,5
 later=m476.invoke(lib,later_audit,p)[1];return prior,manifest,later,audit,p,benign,adverse
def invoke(lib,m,p,l,mutate=None):
 mm,pp,ll=clone(m),clone(p),clone(l);q=Req(C.sizeof(Req),142,1,1,0,0,0,0,47801,47802,47803,identity(lib,mm),identity(lib,pp),identity(lib,ll),C.pointer(mm),C.pointer(pp),C.pointer(ll))
 if mutate:mutate(q,mm,pp,ll)
 out,s=Cert(),Summary();C.memset(C.byref(out),0xA5,C.sizeof(out));C.memset(C.byref(s),0x5A,C.sizeof(s));before=bytes(out),bytes(s);rc=lib.wm_audit_evidence_deficit_closure(C.byref(q),C.byref(out),C.byref(s));return rc,out,s,before
def rejected(x):return x[0]!=0 and bytes(x[1])==x[3][0] and bytes(x[2])==x[3][1]
def main():
 lib=C.CDLL(str(DLL));lib.wm_audit_evidence_deficit_closure.restype=C.c_uint32;prior,manifest,later,audit,p,benign,adverse=fixtures(lib);good=invoke(lib,manifest,prior,later);c,s=good[1],good[2];bk,ak=identity(lib,benign),identity(lib,adverse);bykey={x.key_identity:x for x in c.results[:c.stratum_count]}
 binding=good[0]==0 and c.manifest_replay==c.later_valid==c.policy_match==c.key_set_match==1 and c.manifest_identity==identity(lib,manifest) and c.prior_gate_identity==identity(lib,prior) and c.later_gate_identity==identity(lib,later) and c.policy_identity==prior.policy_identity
 closed=bykey[bk].classification==1 and bykey[bk].prior_qualified==0 and bykey[bk].later_qualified==1 and bykey[bk].prior_source_deficit_sum==2 and bykey[bk].later_source_deficit_sum==0 and bykey[bk].prior_coverage_failures==bykey[bk].later_coverage_failures==0
 improved=bykey[ak].classification==2 and bykey[ak].prior_qualified==bykey[ak].later_qualified==0 and bykey[ak].prior_source_deficit_sum==bykey[ak].later_source_deficit_sum==0 and bykey[ak].prior_coverage_failures==2 and bykey[ak].later_coverage_failures==1
 counts=c.stratum_count==2 and (c.closed_count,c.improved_count,c.unchanged_count,c.regressed_count)==(1,1,0,0)
 unchanged=invoke(lib,manifest,prior,prior);unchanged_ok=unchanged[0]==0 and unchanged[1].unchanged_count==2
 reg_audit=clone(audit)
 for x in reg_audit.strata[:reg_audit.stratum_count]:
  if x.coverage.key_identity==bk:x.coverage.marginal_numerator,x.coverage.marginal_denominator=0,1
 reg_gate=m476.invoke(lib,reg_audit,p)[1];reg=invoke(lib,manifest,prior,reg_gate);regression_ok=reg[0]==0 and reg[1].regressed_count==1 and reg[1].unchanged_count==1
 bad=[invoke(lib,manifest,prior,later,lambda q,m,p,l:setattr(q,"reserved0",1)),invoke(lib,manifest,prior,later,lambda q,m,p,l:setattr(q,"expected_manifest",q.expected_manifest+1)),invoke(lib,manifest,prior,later,lambda q,m,p,l:setattr(m.entries[0],"environment_deficit",2)),invoke(lib,manifest,prior,later,lambda q,m,p,l:setattr(l,"exploratory",1)),invoke(lib,manifest,prior,later,lambda q,m,p,l:setattr(l.policy,"min_environments",3)),invoke(lib,manifest,prior,later,lambda q,m,p,l:setattr(l.strata[0],"key_identity",l.strata[0].key_identity+1)),invoke(lib,manifest,prior,later,lambda q,m,p,l:setattr(l.strata[l.stratum_count],"key_identity",1))];refusal=all(rejected(x)for x in bad)
 q=Req(C.sizeof(Req),142,1,1,0,0,0,0,1,2,3,identity(lib,manifest),identity(lib,prior),identity(lib,later),C.pointer(manifest),C.pointer(prior),C.pointer(later));shared=C.create_string_buffer(max(C.sizeof(Cert),C.sizeof(Summary)));before=bytes(shared);rc=lib.wm_audit_evidence_deficit_closure(C.byref(q),C.cast(shared,C.POINTER(Cert)),C.cast(shared,C.POINTER(Summary)));alias_ok=rc==7 and bytes(shared)==before
 authority=not any((s.causality,s.independence,s.representative,s.future_coverage,s.model_adequacy,s.collection,s.scheduling,s.data_write,s.controller,s.runtime,s.hardware,s.execution,s.policy_authorized,s.safety));deterministic=bytes(c)==bytes(invoke(lib,manifest,prior,later)[1]);metadata=json.loads((R/"build-round478/worldmodel-action-filter-metadata.json").read_text());suite=subprocess.run(["ctest","--test-dir",str(R/"build-round478"),"-C","Release","--output-on-failure"],capture_output=True,text=True);n=suite.stdout.count("   Passed")
 gates={"prior_manifest_replayed_later_gate_validated_policy_and_key_set_exact":binding,"benign_structural_deficit_closes_exactly":closed,"adverse_coverage_deficit_improves_but_remains_open":improved,"collection_classification_counts_exact":counts,"unchanged_comparison_classifies_both_regimes_unchanged":unchanged_ok,"worsened_coverage_classifies_regression":regression_ok,"changed_policy_key_manifest_exploratory_hidden_tail_reserved_and_alias_inputs_reject_atomically":refusal and alias_ok,"intervention_causality_independence_representativeness_future_adequacy_collection_scheduling_write_controller_policy_runtime_hardware_safety_execution_denied":authority,"deterministic_closure_audit":deterministic,"package_metadata_abi142":metadata.get("package_version")=="1.42.0"and metadata.get("evidence_deficit_closure_audit_abi_version")==142,"native_suite_145_of_145":suite.returncode==0 and n==145}
 report={"round":478,"result":"PASS"if all(gates.values())else"FAIL","gates":gates,"closed":1,"improved_but_open":1,"unchanged":0,"regressed":0,"benign":"source deficits 2 -> 0; qualified","adverse":"coverage failures 2 -> 1; still abstained","refusal_codes":[x[0]for x in bad],"claim_boundary":"compatible before/after deficit changes are described; intervention causality, evidence truth, generalization, safety, collection, and execution remain unproven and unauthorized","native_tests":f"{n}/145","execution_authorized":False,"project_complete":False};(R/"data/round-478-evidence-deficit-closure-audit.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));return 0 if report["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
