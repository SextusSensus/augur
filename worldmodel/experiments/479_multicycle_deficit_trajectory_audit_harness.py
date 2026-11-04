"""Focused logical ABI143 multicycle deficit-trajectory audit verifier."""
import ctypes as C,importlib.util,json,pathlib,subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/"build-round479/Release/worldmodel_action_filter.dll";MS=16;MC=8
def load(n,f):
 s=importlib.util.spec_from_file_location(n,R/"experiments"/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
m478=load("r478_for_479","478_evidence_deficit_closure_audit_harness.py");m477=m478.m477;m476=m478.m476
Gate=m478.Gate;Manifest=m478.Manifest;Closure=m478.Cert
class Trajectory(C.Structure):
 _fields_=[("key",C.c_uint64)]+[(z,C.c_uint32)for z in("trajectory_class","latest_qualified","first_qualification_cycle","regression_count","reopening_count","qualification_transition_count","longest_consecutive_qualified_run","reserved0")]+[("qualification_by_cycle",C.c_uint32*MC),("source_deficit_sum_by_cycle",C.c_uint64*MC),("coverage_failure_count_by_cycle",C.c_uint32*MC),("adjacent_classification",C.c_uint32*(MC-1))]
class Req(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","proposal","revision","cycle_count","reserved0","reserved1","reserved2")]+[(z,C.c_uint64)for z in("evidence","audit_id","provenance")]+[("expected_gates",C.c_uint64*MC),("expected_manifests",C.c_uint64*(MC-1)),("expected_closures",C.c_uint64*(MC-1)),("gates",C.POINTER(Gate)),("manifests",C.POINTER(Manifest)),("closures",C.POINTER(Closure))]
class Cert(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","accepted","status","complete","revision","cycle_count","stratum_count","pair_count","all_pairs_replayed","policy_match","key_set_match","monotonic_count","improved_count","stalled_count","reopened_count","oscillating_count","regressed_count","permanent","causality","independence","representative","future_stability","adequacy","reserved0")]+[(z,C.c_uint64)for z in("evidence","audit_id","provenance","policy_identity","policy_id")]+[("gate_identities",C.c_uint64*MC),("gate_ids",C.c_uint64*MC),("closure_identities",C.c_uint64*(MC-1)),("closure_ids",C.c_uint64*(MC-1)),("trajectories",Trajectory*MS)]
class Summary(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","status","accepted","complete","proposal","cycle_count","stratum_count","monotonic_count","improved_count","stalled_count","reopened_count","oscillating_count","regressed_count","permanent","causality","independence","representative","future_stability","adequacy","collection","scheduling","data_write","controller","runtime","hardware","execution","policy_authorized","safety")]+[(z,C.c_uint64)for z in("audit_id","policy_id")]
def clone(x):return type(x).from_buffer_copy(bytes(x))
def identity(lib,x):return m476.identity(lib,x)
def chain(lib,gates):
 gs=(Gate*len(gates))(*(clone(x) for x in gates));mans=[];cls=[]
 for i in range(len(gates)-1):
  man=m477.invoke(lib,gs[i])[1];mans.append(man);cls.append(m478.invoke(lib,man,gs[i],gs[i+1])[1])
 return gs,(Manifest*len(mans))(*mans),(Closure*len(cls))(*cls)
def invoke(lib,gates,mutate=None):
 gs,ms,cs=chain(lib,gates);n=len(gates);eg=(C.c_uint64*MC)();em=(C.c_uint64*(MC-1))();ec=(C.c_uint64*(MC-1))()
 for i in range(n):eg[i]=identity(lib,gs[i])
 for i in range(n-1):em[i]=identity(lib,ms[i]);ec[i]=identity(lib,cs[i])
 q=Req(C.sizeof(Req),143,1,1,n,0,0,0,47901,47902,47903,eg,em,ec,gs,ms,cs)
 if mutate:mutate(q,gs,ms,cs)
 out,s=Cert(),Summary();C.memset(C.byref(out),0xA5,C.sizeof(out));C.memset(C.byref(s),0x5A,C.sizeof(s));before=bytes(out),bytes(s)
 rc=lib.wm_audit_multicycle_deficit_trajectory(C.byref(q),C.byref(out),C.byref(s));return rc,out,s,before,q,gs,ms,cs
def rejected(x):return x[0]!=0 and bytes(x[1])==x[3][0] and bytes(x[2])==x[3][1]
def classes(x):return sorted(t.trajectory_class for t in x[1].trajectories[:x[1].stratum_count])
def main():
 lib=C.CDLL(str(DLL));lib.wm_audit_multicycle_deficit_trajectory.restype=C.c_uint32
 g0,_,g1,audit,policy,benign,adverse=m478.fixtures(lib);bk,ak=identity(lib,benign),identity(lib,adverse)
 reg_audit=clone(audit)
 for x in reg_audit.strata[:reg_audit.stratum_count]:
  if x.coverage.key_identity==bk:x.coverage.marginal_numerator,x.coverage.marginal_denominator=0,1
 greg=m476.invoke(lib,reg_audit,policy)[1]
 oscillating=invoke(lib,[g0,g1,g0]);monotonic=invoke(lib,[g0,g1,g1]);stalled=invoke(lib,[g0,g0,g0]);reopened=invoke(lib,[g1,g0,g0]);regressed=invoke(lib,[g0,greg,greg])
 c,s=oscillating[1],oscillating[2];bykey={x.key:x for x in c.trajectories[:c.stratum_count]};bt,at=bykey[bk],bykey[ak]
 trace=oscillating[0]==0 and list(bt.qualification_by_cycle[:3])==[0,1,0] and list(bt.source_deficit_sum_by_cycle[:3])==[2,0,2] and bt.qualification_transition_count==2 and bt.reopening_count==1 and bt.longest_consecutive_qualified_run==1 and bt.trajectory_class==5 and at.trajectory_class==6
 replay=c.all_pairs_replayed==c.policy_match==c.key_set_match==1 and all(c.gate_identities[i]==identity(lib,oscillating[5][i]) for i in range(3)) and all(c.closure_identities[i]==identity(lib,oscillating[7][i]) for i in range(2))
 taxonomy=classes(monotonic)==[1,2] and classes(stalled)==[3,3] and 4 in classes(reopened) and 5 in classes(oscillating) and 6 in classes(regressed)
 counts=(c.monotonic_count,c.improved_count,c.stalled_count,c.reopened_count,c.oscillating_count,c.regressed_count)==(0,0,0,0,1,1)
 bad=[invoke(lib,[g0,g1,g0],lambda q,g,m,c:setattr(q,"reserved0",1)),invoke(lib,[g0,g1,g0],lambda q,g,m,c:setattr(q,"cycle_count",0)),invoke(lib,[g0,g1,g0],lambda q,g,m,c:q.expected_gates.__setitem__(1,q.expected_gates[1]+1))]
 bad += [invoke(lib,[g0,g1,g0],lambda q,g,m,c:q.expected_closures.__setitem__(0,q.expected_closures[1])),invoke(lib,[g0,g1,g0],lambda q,g,m,c:setattr(g[1].policy,"min_environments",3)),invoke(lib,[g0,g1,g0],lambda q,g,m,c:setattr(g[1].strata[0],"key_identity",g[1].strata[0].key_identity+1)),invoke(lib,[g0,g1,g0],lambda q,g,m,c:q.expected_gates.__setitem__(3,1)),invoke(lib,[g0,g1,g0],lambda q,g,m,c:setattr(c[0],"closed_count",c[0].closed_count+1))]
 refusal=all(rejected(x) for x in bad)
 q=oscillating[4];shared=C.create_string_buffer(max(C.sizeof(Cert),C.sizeof(Summary)));before=bytes(shared);rc=lib.wm_audit_multicycle_deficit_trajectory(C.byref(q),C.cast(shared,C.POINTER(Cert)),C.cast(shared,C.POINTER(Summary)));alias_ok=rc==7 and bytes(shared)==before
 authority=not any((c.permanent,c.causality,c.independence,c.representative,c.future_stability,c.adequacy,s.permanent,s.causality,s.independence,s.representative,s.future_stability,s.adequacy,s.collection,s.scheduling,s.data_write,s.controller,s.runtime,s.hardware,s.execution,s.policy_authorized,s.safety))
 deterministic=bytes(c)==bytes(invoke(lib,[g0,g1,g0])[1]);metadata=json.loads((R/"build-round479/worldmodel-action-filter-metadata.json").read_text());suite=subprocess.run(["ctest","--test-dir",str(R/"build-round479"),"-C","Release","--output-on-failure"],capture_output=True,text=True);n=suite.stdout.count("   Passed")
 gates={"all_ordered_gates_and_adjacent_closures_content_bound_and_replayed":replay,"complete_per_cycle_trace_and_metrics_preserved":trace,"all_six_frozen_trajectory_classes_exercised":taxonomy,"collection_counts_exact":counts,"malformed_count_identity_order_policy_key_hidden_tail_changed_closure_reserved_and_alias_reject_atomically":refusal and alias_ok,"causality_independence_representativeness_future_stability_adequacy_collection_scheduling_write_controller_policy_runtime_hardware_safety_execution_denied":authority,"deterministic_multicycle_audit":deterministic,"package_metadata_abi143":metadata.get("package_version")=="1.43.0" and metadata.get("multicycle_deficit_trajectory_audit_abi_version")==143,"native_suite_146_of_146":suite.returncode==0 and n==146}
 report={"round":479,"result":"PASS" if all(gates.values()) else "FAIL","gates":gates,"oscillating_sequence":{"benign":"unqualified -> qualified -> unqualified","adverse":"improved-but-open -> regressed","counts":{"oscillating":1,"regressed":1}},"classes_exercised":["monotonically_closed","improved_but_open","stalled","reopened","oscillating","regressed"],"claim_boundary":"supplied-cycle deficit trajectories only; convergence, permanent closure, causal improvement, future stability, safety, and execution remain unproven and unauthorized","native_tests":f"{n}/146","execution_authorized":False,"project_complete":False};(R/"data/round-479-multicycle-deficit-trajectory-audit.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));return 0 if report["result"]=="PASS" else 1
if __name__=="__main__":raise SystemExit(main())
