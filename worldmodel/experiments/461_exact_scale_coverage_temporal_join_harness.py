"""Focused logical ABI125 exact-scale coverage-temporal join verifier."""
import ctypes as C, importlib.util, json, pathlib, subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/"build-round461/Release/worldmodel_action_filter.dll";MAX=32
def load(n,f):
 s=importlib.util.spec_from_file_location(n,R/"experiments"/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
tmod=load("r460_for_461","460_coverage_qualified_temporal_replay_harness.py");emod=load("r447_for_461","447_exact_clock_scale_receipt_harness.py");Temporal=tmod.Cert;Exact=emod.Cert
class Req(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","proposal","revision","reserved0","reserved1","reserved2","reserved3")]+[(z,C.c_uint64)for z in("evidence","join_id","provenance","expected_temporal","expected_exact")]+[("temporal",C.POINTER(Temporal)),("exact",C.POINTER(Exact))]
class Cert(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","accepted","status","valid","abstained","revision","mode","count","time_unit","coverage_qualified","temporal_feasible","exact_verified","current_freshness","oscillator_truth","reserved")]+[(z,C.c_uint64)for z in("evidence","join_id","provenance","temporal_identity","temporal_join_id","exact_identity","exact_id","scale_identity","scale_id","replay_identity","replay_id","calibration_identity","calibration_id","candidate","context","embodiment","space","live_state","clock","previous_time","live_time","elapsed_ticks","seconds_num","ticks_den","elapsed_num","elapsed_den","dataset","split","partition","sensor","assumption","delta_num","delta_den","threshold_num","threshold_den","limiting_axis")]+[("axes",C.c_uint64*MAX),("units",C.c_uint32*MAX),("proposed",C.c_double*MAX),("previous",C.c_double*MAX),("rates",C.c_double*MAX),("lower",C.c_double*MAX),("upper",C.c_double*MAX),("weakest",C.c_double),("margin",C.c_double)]
class Summary(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","status","accepted","valid","abstained","proposal","mode","count","exact_verified","current_freshness","oscillator_truth","iid","controller","runtime","hardware","execution","policy","safety")]+[(z,C.c_uint64)for z in("join_id","candidate","embodiment","space","live_state","clock","live_time","elapsed_num","elapsed_den")]
def identity(lib,x):return tmod.rmod.identity(lib,x)
def clone(x):return type(x).from_buffer_copy(bytes(x))
def call(lib,t,e,expected=None,mutate=None):
 ids=(identity(lib,t),identity(lib,e))if expected is None else expected;q=Req(C.sizeof(Req),125,1,1,0,0,0,0,46101,46102,46103,ids[0],ids[1],C.pointer(t),C.pointer(e))
 if mutate:mutate(q)
 out,s=Cert(),Summary();C.memset(C.byref(out),0xA5,C.sizeof(out));C.memset(C.byref(s),0x5A,C.sizeof(s));before=bytes(out),bytes(s);rc=lib.wm_join_exact_scale_coverage_temporal(C.byref(q),C.byref(out),C.byref(s));return rc,out,s,before
def rejected(z):return z[0]!=0 and bytes(z[1])==z[3][0] and bytes(z[2])==z[3][1]
def receipt(lib,replay):
 compatible=emod.Replay.from_buffer_copy(bytes(replay));s=emod.scale(compatible.clock,1,10);return emod.call(lib,s,compatible)[1]
def main():
 lib=C.CDLL(str(DLL));lib.wm_join_exact_scale_coverage_temporal.restype=C.c_uint32;q,r,bad_r=tmod.parents(lib);t=tmod.call(lib,q,r)[1];e=receipt(lib,r);good=call(lib,t,e)
 bad_t=tmod.call(lib,q,bad_r)[1];bad_e=receipt(lib,bad_r);temporal_abstain=call(lib,bad_t,bad_e)
 qempty=tmod.empty_qualified(q,1,0);qempty_t=tmod.call(lib,qempty,r)[1];coverage_abstain=call(lib,qempty_t,e)
 exact_math=good[0]==0 and good[1].valid and good[1].exact_verified and good[1].seconds_num==1 and good[1].ticks_den==10 and good[1].elapsed_num==1 and good[1].elapsed_den==1
 empty=all(z[0]==0 and z[1].abstained and z[1].count==0 and z[1].candidate==0 and not any(z[1].proposed) for z in (temporal_abstain,coverage_abstain))
 lineage=good[1].replay_identity==t.replay_identity==e.replay_identity and good[1].replay_id==t.replay_id==e.replay_id and good[1].candidate==t.candidate==e.candidate and good[1].context==t.robust_context==e.context_identity and good[1].clock==t.clock==e.clock and good[1].elapsed_ticks==t.elapsed_ticks==e.elapsed_ticks and good[1].dataset==t.dataset
 payload=list(good[1].axes[:good[1].count])==list(t.axes[:t.count]) and list(good[1].proposed[:good[1].count])==list(t.proposed[:t.count]) and list(good[1].lower[:good[1].count])==list(t.feasible_lower[:t.count])
 ids=(identity(lib,t),identity(lib,e));bad=[call(lib,t,e,expected=(ids[0]+1,ids[1])),call(lib,t,e,expected=(ids[0],ids[1]+1)),call(lib,t,e,mutate=lambda x:setattr(x,"reserved0",1))]
 for original,field in ((t,"replay_identity"),(t,"replay_id"),(t,"robust_context"),(t,"embodiment"),(t,"space"),(t,"live_state"),(t,"clock"),(t,"elapsed_ticks"),(t,"duration"),(t,"axes"),(e,"replay_identity"),(e,"replay_id"),(e,"context_identity"),(e,"target_embodiment"),(e,"target_space"),(e,"live_state"),(e,"clock"),(e,"elapsed_ticks"),(e,"numerator"),(e,"denominator"),(e,"elapsed_numerator"),(e,"elapsed_denominator"),(e,"accepted")):
  z=clone(original)
  if field=="axes":z.axes[0]+=1
  elif field=="accepted":z.accepted=0
  elif field=="duration":z.duration+=1
  else:setattr(z,field,getattr(z,field)+1)
  bad.append(call(lib,z,e)if isinstance(z,Temporal)else call(lib,t,z))
 tail=clone(t);tail.axes[tail.count]=99;bad.append(call(lib,tail,e));refusal=all(rejected(z)for z in bad)
 req=Req(C.sizeof(Req),125,1,1,0,0,0,0,1,2,3,ids[0],ids[1],C.pointer(t),C.pointer(e));shared=C.create_string_buffer(max(C.sizeof(Cert),C.sizeof(Summary)));before=bytes(shared);alias=lib.wm_join_exact_scale_coverage_temporal(C.byref(req),C.cast(shared,C.POINTER(Cert)),C.cast(shared,C.POINTER(Summary)));alias_ok=alias==7 and bytes(shared)==before
 authority=not any((good[2].current_freshness,good[2].oscillator_truth,good[2].iid,good[2].controller,good[2].runtime,good[2].hardware,good[2].execution,good[2].policy,good[2].safety));deterministic=bytes(good[1])==bytes(call(lib,t,e)[1]);metadata=json.loads((R/"build-round461/worldmodel-action-filter-metadata.json").read_text());suite=subprocess.run(["ctest","--test-dir",str(R/"build-round461"),"-C","Release","--output-on-failure"],capture_output=True,text=True);n=suite.stdout.count("   Passed")
 gates={"exact_reduced_duration_for_same_replay":bool(exact_math),"either_upstream_abstention_is_value_empty":bool(empty),"replay_candidate_context_body_space_live_state_clock_tick_and_statistics_match":bool(lineage),"qualified_action_and_feasible_intervals_preserved":bool(payload),"stale_crossed_noncanonical_overflow_math_tail_reserved_alias_reject_atomically":refusal and alias_ok,"current_freshness_oscillator_iid_controller_policy_runtime_hardware_safety_execution_denied":authority,"deterministic_receipt":deterministic,"package_metadata_abi125":metadata.get("package_version")=="1.25.0"and metadata.get("exact_scale_coverage_temporal_join_abi_version")==125,"native_suite_128_of_128":suite.returncode==0 and n==128}
 report={"round":461,"result":"PASS"if all(gates.values())else"FAIL","gates":gates,"refusal_codes":[z[0]for z in bad],"claim_boundary":"exact rational duration is proven for the same recorded replay; current freshness, physical oscillator truth, IID truth, safety, and execution remain unproven","native_tests":f"{n}/128","execution_authorized":False,"project_complete":False};(R/"data/round-461-exact-scale-coverage-temporal-join.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));return 0 if report["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
