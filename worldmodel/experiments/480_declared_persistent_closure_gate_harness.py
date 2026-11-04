"""Focused logical ABI144 declared persistent-closure gate verifier."""
import ctypes as C,importlib.util,json,pathlib,subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/"build-round480/Release/worldmodel_action_filter.dll";MS=16
def load(n,f):
 s=importlib.util.spec_from_file_location(n,R/"experiments"/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
m479=load("r479_for_480","479_multicycle_deficit_trajectory_audit_harness.py");m478=m479.m478;m476=m479.m476
TrajectoryCert=m479.Cert;TrajectorySummary=m479.Summary
class Policy(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","proposal","revision","minimum_suffix","require_no_reopening","reserved0","reserved1")]+[(z,C.c_uint64)for z in("evidence","policy_id","provenance")]
class Result(C.Structure):
 _fields_=[("key",C.c_uint64)]+[(z,C.c_uint32)for z in("qualified","abstained","disposition","observed_suffix","required_suffix","latest_qualified","first_qualification","reopening_count","regression_count","source_class","reserved0","reserved1")]
class Req(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","proposal","revision","reserved0","reserved1","reserved2","reserved3")]+[(z,C.c_uint64)for z in("evidence","gate_id","provenance","expected_trajectory","expected_policy")]+[("trajectory",C.POINTER(TrajectoryCert)),("trajectory_summary",C.POINTER(TrajectorySummary)),("policy",C.POINTER(Policy))]
class Cert(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","accepted","status","complete","revision","cycle_count","stratum_count","qualified_count","abstained_count","collection_qualified","source_valid","summary_match","suffix_recomputed","never_count","recent_count","reopened_count","regressed_count","oscillating_count","convergence","permanent","causal","independence","representative","future_stability","adequacy","reserved0")]+[(z,C.c_uint64)for z in("evidence","gate_id","provenance","trajectory_identity","trajectory_audit_id","persistence_policy_identity","persistence_policy_id","source_policy_identity","source_policy_id")]+[("policy",Policy),("results",Result*MS)]
class Summary(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","status","accepted","complete","proposal","cycle_count","stratum_count","qualified_count","abstained_count","collection_qualified","never_count","recent_count","reopened_count","regressed_count","oscillating_count","convergence","permanent","causal","independence","representative","future_stability","adequacy","collection","scheduling","data_write","controller","runtime","hardware","execution","policy_authorized","safety")]+[(z,C.c_uint64)for z in("gate_id","trajectory_audit_id","persistence_policy_id")]
def clone(x):return type(x).from_buffer_copy(bytes(x))
def identity(lib,x):return m476.identity(lib,x)
def source(lib,gates):
 x=m479.invoke(lib,gates);assert x[0]==0;return x[1],x[2]
def invoke(lib,t,ts,minimum=2,mutate=None):
 tt,ss=clone(t),clone(ts);p=Policy(C.sizeof(Policy),144,1,1,minimum,1,0,0,48001,48002,48003);q=Req(C.sizeof(Req),144,1,1,0,0,0,0,48011,48012,48013,identity(lib,tt),identity(lib,p),C.pointer(tt),C.pointer(ss),C.pointer(p))
 if mutate:mutate(q,tt,ss,p)
 out,s=Cert(),Summary();C.memset(C.byref(out),0xA5,C.sizeof(out));C.memset(C.byref(s),0x5A,C.sizeof(s));before=bytes(out),bytes(s);rc=lib.wm_apply_declared_persistent_closure_gate(C.byref(q),C.byref(out),C.byref(s));return rc,out,s,before,q,tt,ss,p
def rejected(x):return x[0]!=0 and bytes(x[1])==x[3][0] and bytes(x[2])==x[3][1]
def dispositions(x):return sorted(r.disposition for r in x[1].results[:x[1].stratum_count])
def main():
 lib=C.CDLL(str(DLL));lib.wm_apply_declared_persistent_closure_gate.restype=C.c_uint32;g0,_,g1,audit,policy,benign,adverse=m478.fixtures(lib);bk,ak=identity(lib,benign),identity(lib,adverse)
 reg_audit=clone(audit)
 for x in reg_audit.strata[:reg_audit.stratum_count]:
  if x.coverage.key_identity==bk:x.coverage.marginal_numerator,x.coverage.marginal_denominator=0,1
 greg=m476.invoke(lib,reg_audit,policy)[1]
 monotonic=source(lib,[g0,g1,g1]);recent=source(lib,[g0,g0,g1]);reopened=source(lib,[g1,g0,g0]);oscillating=source(lib,[g0,g1,g0]);regressed=source(lib,[g0,greg,greg])
 good=invoke(lib,*monotonic);c,s=good[1],good[2];bykey={r.key:r for r in c.results[:c.stratum_count]};br,ar=bykey[bk],bykey[ak]
 binding=good[0]==0 and c.source_valid==c.summary_match==c.suffix_recomputed==1 and c.trajectory_identity==identity(lib,monotonic[0]) and c.persistence_policy_identity==identity(lib,good[7]) and c.policy.minimum_suffix==2 and c.source_policy_identity==monotonic[0].policy_identity
 qualified=br.qualified==1 and br.abstained==0 and br.disposition==0 and br.observed_suffix==2 and br.required_suffix==2 and br.latest_qualified==1 and br.reopening_count==0
 never=ar.qualified==0 and ar.abstained==1 and ar.disposition==1 and ar.observed_suffix==0 and c.never_count==1
 recent_ok=2 in dispositions(invoke(lib,*recent));reopened_ok=3 in dispositions(invoke(lib,*reopened));oscillating_ok=5 in dispositions(invoke(lib,*oscillating));regressed_ok=4 in dispositions(invoke(lib,*regressed));taxonomy=recent_ok and reopened_ok and oscillating_ok and regressed_ok
 collection=c.qualified_count==1 and c.abstained_count==1 and c.collection_qualified==0 and s.qualified_count==1 and s.abstained_count==1 and s.collection_qualified==0
 bad=[invoke(lib,*monotonic,mutate=lambda q,t,s,p:setattr(q,"reserved0",1)),invoke(lib,*monotonic,minimum=1),invoke(lib,*monotonic,minimum=4),invoke(lib,*monotonic,mutate=lambda q,t,s,p:setattr(q,"expected_trajectory",q.expected_trajectory+1)),invoke(lib,*monotonic,mutate=lambda q,t,s,p:setattr(s,"stalled_count",s.stalled_count+1)),invoke(lib,*monotonic,mutate=lambda q,t,s,p:setattr(t.trajectories[0],"latest_qualified",0)),invoke(lib,*monotonic,mutate=lambda q,t,s,p:t.trajectories[0].qualification_by_cycle.__setitem__(3,1)),invoke(lib,*monotonic,mutate=lambda q,t,s,p:setattr(t.trajectories[t.stratum_count],"key",1)),invoke(lib,*monotonic,mutate=lambda q,t,s,p:setattr(p,"reserved0",1))];refusal=all(rejected(x) for x in bad)
 q=good[4];shared=C.create_string_buffer(max(C.sizeof(Cert),C.sizeof(Summary)));before=bytes(shared);rc=lib.wm_apply_declared_persistent_closure_gate(C.byref(q),C.cast(shared,C.POINTER(Cert)),C.cast(shared,C.POINTER(Summary)));alias_ok=rc==7 and bytes(shared)==before
 authority=not any((c.convergence,c.permanent,c.causal,c.independence,c.representative,c.future_stability,c.adequacy,s.convergence,s.permanent,s.causal,s.independence,s.representative,s.future_stability,s.adequacy,s.collection,s.scheduling,s.data_write,s.controller,s.runtime,s.hardware,s.execution,s.policy_authorized,s.safety))
 deterministic=bytes(c)==bytes(invoke(lib,*monotonic)[1]);metadata=json.loads((R/"build-round480/worldmodel-action-filter-metadata.json").read_text());suite=subprocess.run(["ctest","--test-dir",str(R/"build-round480"),"-C","Release","--output-on-failure"],capture_output=True,text=True);n=suite.stdout.count("   Passed")
 gates={"source_trajectory_summary_and_persistence_policy_content_bound":binding,"two_cycle_uninterrupted_suffix_qualifies_exactly":qualified,"never_qualified_remains_abstained":never,"recent_reopened_regressed_and_oscillating_dispositions_distinguished":taxonomy,"collection_gate_and_counts_exact":collection,"altered_identity_summary_trace_hidden_cycle_hidden_regime_threshold_policy_reserved_and_alias_reject_atomically":refusal and alias_ok,"convergence_permanence_causality_independence_representativeness_future_stability_adequacy_collection_scheduling_write_controller_policy_runtime_hardware_safety_execution_denied":authority,"deterministic_persistence_gate":deterministic,"package_metadata_abi144":metadata.get("package_version")=="1.44.0" and metadata.get("declared_persistent_closure_gate_abi_version")==144,"native_suite_147_of_147":suite.returncode==0 and n==147}
 report={"round":480,"result":"PASS" if all(gates.values()) else "FAIL","gates":gates,"minimum_qualified_suffix_cycles":2,"qualified_regimes":1,"abstained_regimes":1,"dispositions_exercised":["persistently_qualified","never_qualified","qualified_too_recently","reopened","regressed","oscillating"],"claim_boundary":"finite observed suffix only; convergence, permanence, causal improvement, future stability, safety, and execution remain unproven and unauthorized","native_tests":f"{n}/147","execution_authorized":False,"project_complete":False};(R/"data/round-480-declared-persistent-closure-gate.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));return 0 if report["result"]=="PASS" else 1
if __name__=="__main__":raise SystemExit(main())
