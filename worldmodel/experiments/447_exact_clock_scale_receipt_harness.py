"""Focused logical ABI111 exact rational clock-scale receipt verifier."""
import ctypes as C, importlib.util, json, math, pathlib, subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/"build-round447/Release/worldmodel_action_filter.dll"
def load(n,f):
 s=importlib.util.spec_from_file_location(n,R/"experiments"/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
p=load("r446_for_447","446_timestamp_derived_temporal_replay_harness.py");Replay=p.Cert
class Scale(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","proposal","revision","reserved0","reserved1")]+[(z,C.c_uint64)for z in("evidence","scale_id","provenance","clock","numerator","denominator")]
class Req(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","proposal","revision","reserved0","reserved1")]+[(z,C.c_uint64)for z in("evidence","receipt_id","provenance","scale_identity","replay_identity")]+[("scale",C.POINTER(Scale)),("replay",C.POINTER(Replay))]
class Cert(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","accepted","status","feasible","abstained","revision","canonical","clock_match","duration_match","reserved")]+[(z,C.c_uint64)for z in("evidence","receipt_id","provenance","scale_identity","scale_id","replay_identity","replay_id","clock","numerator","denominator","elapsed_ticks","elapsed_numerator","elapsed_denominator","candidate","context_identity","source_embodiment","source_space","target_embodiment","target_space","live_state")]
class Summary(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","status","accepted","feasible","abstained","proposal","limiter","controller","runtime","hardware","execution","policy","safety")]+[(z,C.c_uint64)for z in("receipt_id","candidate","clock","live_state")]
def identity(lib,x):return p.identity(lib,x)
def clone(x):return type(x).from_buffer_copy(bytes(x))
def scale(clock,n=1,d=10,mutate=None):
 s=Scale(C.sizeof(Scale),111,1,1,0,0,44701,44702,44703,clock,n,d)
 if mutate:mutate(s)
 return s
def replay(lib,sample=100,seconds=.1,stale=False,rates=None,values=None):
 live,mapping,cal=p.chain(lib,stale);prev=p.previous(cal,live,values=values,sample_time=sample,scale=seconds);return p.call(lib,prev,cal,mapping,live,rates)[1]
def call(lib,s,r,expected=None,mutate=None):
 ids=(identity(lib,s),identity(lib,r))if expected is None else expected;q=Req(C.sizeof(Req),111,1,1,0,0,44711,44712,44713,ids[0],ids[1],C.pointer(s),C.pointer(r));
 if mutate:mutate(q)
 out,z=Cert(),Summary();C.memset(C.byref(out),0xA5,C.sizeof(out));C.memset(C.byref(z),0x5A,C.sizeof(z));before=bytes(out),bytes(z);rc=lib.wm_verify_exact_clock_scale(C.byref(q),C.byref(out),C.byref(z));return rc,out,z,before
def rejected(x):return x[0]!=0 and bytes(x[1])==x[3][0]and bytes(x[2])==x[3][1]
def main():
 lib=C.CDLL(str(DLL));lib.wm_verify_exact_clock_scale.restype=C.c_uint32
 integral_r=replay(lib,100,.1);integral_s=scale(integral_r.clock,1,10);integral=call(lib,integral_s,integral_r)
 fractional_r=replay(lib,107,.1);fractional_s=scale(fractional_r.clock,1,10);fractional=call(lib,fractional_s,fractional_r)
 top=(1<<64)-1;boundary_r=replay(lib,109,float(top));boundary_s=scale(boundary_r.clock,top,1);boundary=call(lib,boundary_s,boundary_r)
 exact_ok=integral[0]==0 and integral[1].elapsed_numerator==1 and integral[1].elapsed_denominator==1 and fractional[0]==0 and fractional[1].elapsed_numerator==3 and fractional[1].elapsed_denominator==10 and boundary[0]==0 and boundary[1].elapsed_numerator==top
 infeasible_r=replay(lib,100,.1,rates=[.01,.01],values=[0.,0.]);infeasible=call(lib,integral_s,infeasible_r);stale_r=replay(lib,100,.1,True);stale_s=scale(stale_r.clock);stale=call(lib,stale_s,stale_r);abstention_ok=all(x[0]==0 and x[1].abstained and not x[1].candidate for x in(infeasible,stale))
 overflow_r=replay(lib,100,float(top));overflow_s=scale(overflow_r.clock,top,1)
 bad=[call(lib,scale(integral_r.clock,2,20),integral_r),call(lib,scale(integral_r.clock,0,1),integral_r),call(lib,scale(integral_r.clock,1,0),integral_r),call(lib,scale(integral_r.clock+1),integral_r),call(lib,integral_s,integral_r,expected=(identity(lib,integral_s)+1,identity(lib,integral_r))),call(lib,overflow_s,overflow_r)]
 malformed=clone(integral_r);malformed.accepted=0;bad.append(call(lib,integral_s,malformed));wrong_duration=clone(integral_r);wrong_duration.duration+=1.;bad.append(call(lib,integral_s,wrong_duration));wrong_ticks=clone(integral_r);wrong_ticks.elapsed_ticks+=1;bad.append(call(lib,integral_s,wrong_ticks));bad.append(call(lib,integral_s,integral_r,mutate=lambda q:setattr(q,"reserved0",1)));refusal_ok=all(rejected(x)for x in bad)
 q=Req(C.sizeof(Req),111,1,1,0,0,1,2,3,identity(lib,integral_s),identity(lib,integral_r),C.pointer(integral_s),C.pointer(integral_r));shared=C.create_string_buffer(max(C.sizeof(Cert),C.sizeof(Summary)));before=bytes(shared);alias=lib.wm_verify_exact_clock_scale(C.byref(q),C.cast(shared,C.POINTER(Cert)),C.cast(shared,C.POINTER(Summary)));alias_ok=alias==7 and bytes(shared)==before
 deterministic=bytes(integral[1])==bytes(call(lib,integral_s,integral_r)[1]);authority=not any((integral[2].limiter,integral[2].controller,integral[2].runtime,integral[2].hardware,integral[2].execution,integral[2].policy,integral[2].safety));metadata=json.loads((R/"build-round447/worldmodel-action-filter-metadata.json").read_text());suite=subprocess.run(["ctest","--test-dir",str(R/"build-round447"),"-C","Release","--output-on-failure"],capture_output=True,text=True);n=suite.stdout.count("   Passed")
 gates={"integral_fractional_and_boundary_exact_reduction":exact_ok,"feasibility_and_upstream_abstention_preserved":abstention_ok,"canonical_hash_clock_duration_overflow_malformed_reserved_alias_reject_atomically":refusal_ok and alias_ok,"mapping_candidate_context_state_lineage_preserved":integral[1].source_embodiment==integral_r.source_embodiment and integral[1].target_embodiment==integral_r.target_embodiment and integral[1].context_identity==integral_r.context_identity and integral[1].live_state==integral_r.live_state,"deterministic_receipt":deterministic,"limiter_controller_policy_runtime_hardware_safety_execution_denied":authority,"package_metadata_abi111":metadata.get("package_version")=="1.11.0"and metadata.get("exact_clock_scale_receipt_abi_version")==111,"native_suite_114_of_114":suite.returncode==0 and n==114};report={"round":447,"result":"PASS"if all(gates.values())else"FAIL","gates":gates,"refusal_codes":[x[0]for x in bad],"calibration_truth_boundary":"the exact rational receipt is internally verified but its physical calibration truth is external","native_tests":f"{n}/114","execution_authorized":False,"project_complete":False};(R/"data/round-447-exact-clock-scale-receipt.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));return 0 if report["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
