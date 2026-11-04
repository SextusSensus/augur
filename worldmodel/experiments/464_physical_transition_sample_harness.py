"""Focused logical ABI128 physical-transition training sample verifier."""
import ctypes as C, importlib.util, json, math, pathlib, subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/"build-round464/Release/worldmodel_action_filter.dll";MS=128;MA=32
def load(n,f):
 s=importlib.util.spec_from_file_location(n,R/"experiments"/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
bmod=load("r463_for_464","463_physical_state_snapshot_binding_harness.py");Binding=bmod.Cert
class Action(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","proposal","revision","source","count","reserved0","reserved1")]+[(z,C.c_uint64)for z in("evidence","action_id","provenance","candidate","embodiment","space","clock","start_tick","end_tick")]+[("axes",C.c_uint64*MA),("units",C.c_uint32*MA),("values",C.c_double*MA),("lower",C.c_double*MA),("upper",C.c_double*MA)]
class Timing(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","proposal","revision","reserved0","reserved1")]+[(z,C.c_uint64)for z in("evidence","timing_id","provenance","clock","before_tick","after_tick","seconds_num","ticks_den","elapsed_num","elapsed_den")]
class Delta(C.Structure):
 _fields_=[("entity_id",C.c_uint64)]+[(z,C.c_uint32)for z in("entity_kind","quantity","component","unit","reserved0","reserved1")]+[(z,C.c_double)for z in("before_nominal","before_lower","before_upper","after_nominal","after_lower","after_upper","delta_nominal","delta_lower","delta_upper")]
class Req(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","proposal","revision","reserved0","reserved1","reserved2","reserved3")]+[(z,C.c_uint64)for z in("evidence","sample_id","provenance","expected_before","expected_after","expected_action","expected_timing")]+[("before",C.POINTER(Binding)),("after",C.POINTER(Binding)),("action",C.POINTER(Action)),("timing",C.POINTER(Timing))]
class Cert(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","accepted","status","valid","unavailable","revision","source","state_count","action_count","schema_match","timing_match","action_match","interval_math","action_authenticity","causality","dynamics_validated","representative","reserved")]+[(z,C.c_uint64)for z in("evidence","sample_id","provenance","before_identity","before_id","after_identity","after_id","action_identity","action_id","timing_identity","timing_id","before_live_state","after_live_state","candidate","embodiment","space","clock","before_tick","after_tick","elapsed_ticks","seconds_num","ticks_den","elapsed_num","elapsed_den")]+[("states",Delta*MS),("action_axes",C.c_uint64*MA),("action_units",C.c_uint32*MA),("action_values",C.c_double*MA),("action_lower",C.c_double*MA),("action_upper",C.c_double*MA)]
class Summary(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","status","accepted","valid","unavailable","proposal","source","state_count","action_count","action_authenticity","causality","dynamics_validated","representative","controller","runtime","hardware","execution","policy","safety")]+[(z,C.c_uint64)for z in("sample_id","candidate","embodiment","space","clock","before_tick","after_tick","elapsed_num","elapsed_den")]
def identity(lib,x):return bmod.identity(lib,x)
def clone(x):return type(x).from_buffer_copy(bytes(x))
def action(before,after,source=2):
 a=Action();a.size,a.abi,a.proposal,a.revision,a.source,a.count=C.sizeof(Action),128,1,1,source,before.action_count;a.evidence,a.action_id,a.provenance=46401,46402,46403;a.candidate,a.embodiment,a.space,a.clock,a.start_tick,a.end_tick=before.candidate,before.embodiment,before.space,before.clock,before.tick,after.tick
 for i in range(a.count):a.axes[i],a.units[i],a.values[i],a.lower[i],a.upper[i]=before.action_axes[i],before.action_units[i],before.proposed[i],before.proposed[i]-.05,before.proposed[i]+.05
 return a
def timing(before,after):
 elapsed=after.tick-before.tick;num,den=elapsed,10;g=math.gcd(num,den);return Timing(C.sizeof(Timing),128,1,1,0,0,46411,46412,46413,before.clock,before.tick,after.tick,1,10,num//g,den//g)
def call(lib,b,a,u,t,expected=None,mutate=None):
 ids=(identity(lib,b),identity(lib,a),identity(lib,u),identity(lib,t))if expected is None else expected;q=Req(C.sizeof(Req),128,1,1,0,0,0,0,46421,46422,46423,*ids,C.pointer(b),C.pointer(a),C.pointer(u),C.pointer(t))
 if mutate:mutate(q)
 out,s=Cert(),Summary();C.memset(C.byref(out),0xA5,C.sizeof(out));C.memset(C.byref(s),0x5A,C.sizeof(s));before_bytes=bytes(out),bytes(s);rc=lib.wm_build_physical_transition_sample(C.byref(q),C.byref(out),C.byref(s));return rc,out,s,before_bytes
def rejected(z):return z[0]!=0 and bytes(z[1])==z[3][0] and bytes(z[2])==z[3][1]
def bindings(lib):
 p,abstained=bmod.fmod.parents(lib);f0=bmod.fmod.call(lib,p,bmod.fmod.observation(p,5),bmod.fmod.policy(2,1))[1];f1=bmod.fmod.call(lib,p,bmod.fmod.observation(p,10),bmod.fmod.policy(2,1))[1];s0=bmod.full_snapshot(f0);s1=bmod.full_snapshot(f1)
 for i in range(s1.count):
  if s1.channels[i].quantity!=9:s1.channels[i].nominal+=.25;s1.channels[i].lower+=.25;s1.channels[i].upper+=.25
 b0=bmod.call(lib,f0,s0)[1];b1=bmod.call(lib,f1,s1)[1];expired_f=bmod.fmod.call(lib,p,bmod.fmod.observation(p,6),bmod.fmod.policy())[1];expired_s=bmod.full_snapshot(expired_f);expired=bmod.call(lib,expired_f,expired_s)[1];return b0,b1,expired
def main():
 lib=C.CDLL(str(DLL));lib.wm_build_physical_transition_sample.restype=C.c_uint32;b,a,expired=bindings(lib);u=action(b,a);t=timing(b,a);good=call(lib,b,a,u,t);sources=[call(lib,b,a,action(b,a,k),t) for k in range(1,5)];unavailable=call(lib,b,expired,action(b,expired),timing(b,expired))
 math_ok=good[0]==0 and good[1].valid and good[1].state_count==18 and good[1].elapsed_num==1 and good[1].elapsed_den==2 and abs(good[1].states[0].delta_nominal-.25)<1e-12 and abs(good[1].states[0].delta_lower-.05)<1e-12 and abs(good[1].states[0].delta_upper-.45)<1e-12
 source_ok=[z[1].source for z in sources]==[1,2,3,4] and all(z[1].valid for z in sources)
 schema=good[1].schema_match and good[1].timing_match and good[1].action_match and all((x.entity_id,x.entity_kind,x.quantity,x.component,x.unit)==(b.state_channels[i].entity_id,b.state_channels[i].entity_kind,b.state_channels[i].quantity,b.state_channels[i].component,b.state_channels[i].unit) for i,x in enumerate(good[1].states[:good[1].state_count]))
 action_ok=good[1].candidate==b.candidate and list(good[1].action_axes[:good[1].action_count])==list(u.axes[:u.count]) and list(good[1].action_values[:good[1].action_count])==list(u.values[:u.count])
 empty=unavailable[0]==0 and unavailable[1].unavailable and unavailable[1].state_count==0 and unavailable[1].action_count==0 and unavailable[1].candidate==0 and not any(unavailable[1].action_values)
 ids=(identity(lib,b),identity(lib,a),identity(lib,u),identity(lib,t));bad=[call(lib,b,a,u,t,expected=(ids[0]+1,ids[1],ids[2],ids[3])),call(lib,b,a,u,t,expected=(ids[0],ids[1]+1,ids[2],ids[3])),call(lib,b,a,u,t,expected=(ids[0],ids[1],ids[2]+1,ids[3])),call(lib,b,a,u,t,expected=(ids[0],ids[1],ids[2],ids[3]+1)),call(lib,b,a,u,t,mutate=lambda x:setattr(x,"reserved0",1))]
 for original,field in ((a,"embodiment"),(a,"space"),(a,"clock"),(a,"tick"),(a,"state_channels"),(u,"candidate"),(u,"embodiment"),(u,"clock"),(u,"start_tick"),(u,"end_tick"),(u,"axes"),(u,"units"),(u,"values"),(u,"lower"),(u,"reserved0"),(t,"clock"),(t,"before_tick"),(t,"after_tick"),(t,"seconds_num"),(t,"ticks_den"),(t,"elapsed_num"),(t,"elapsed_den"),(t,"reserved0")):
  z=clone(original)
  if field=="state_channels":z.state_channels[0].unit=6
  elif field in ("axes","units"):getattr(z,field)[0]+=1
  elif field=="values":z.values[0]=math.nan
  elif field=="lower":z.lower[0]=z.upper[0]+1
  elif field=="start_tick":z.start_tick=b.tick-1
  elif field=="end_tick":z.end_tick=a.tick+1
  else:setattr(z,field,getattr(z,field)+1)
  bad.append(call(lib,b,z,u,t)if isinstance(z,Binding)else(call(lib,b,a,z,t)if isinstance(z,Action)else call(lib,b,a,u,z)))
 tail=clone(u);tail.axes[tail.count]=99;bad.append(call(lib,b,a,tail,t));overflow=clone(a);overflow.state_channels[0].nominal=1.7e308;overflow.state_channels[0].lower=1.7e308;overflow.state_channels[0].upper=1.7e308;under=clone(b);under.state_channels[0].nominal=-1.7e308;under.state_channels[0].lower=-1.7e308;under.state_channels[0].upper=-1.7e308;bad.append(call(lib,under,overflow,u,t));refusal=all(rejected(z)for z in bad)
 req=Req(C.sizeof(Req),128,1,1,0,0,0,0,1,2,3,*ids,C.pointer(b),C.pointer(a),C.pointer(u),C.pointer(t));shared=C.create_string_buffer(max(C.sizeof(Cert),C.sizeof(Summary)));before_bytes=bytes(shared);alias=lib.wm_build_physical_transition_sample(C.byref(req),C.cast(shared,C.POINTER(Cert)),C.cast(shared,C.POINTER(Summary)));alias_ok=alias==7 and bytes(shared)==before_bytes
 authority=not any((good[2].action_authenticity,good[2].causality,good[2].dynamics_validated,good[2].representative,good[2].controller,good[2].runtime,good[2].hardware,good[2].execution,good[2].policy,good[2].safety));deterministic=bytes(good[1])==bytes(call(lib,b,a,u,t)[1]);metadata=json.loads((R/"build-round464/worldmodel-action-filter-metadata.json").read_text());suite=subprocess.run(["ctest","--test-dir",str(R/"build-round464"),"-C","Release","--output-on-failure"],capture_output=True,text=True);n=suite.stdout.count("   Passed")
 gates={"exact_elapsed_time_and_conservative_interval_delta_math":bool(math_ok),"commanded_measured_simulated_and_virtual_sources_preserved":bool(source_ok),"identical_canonical_state_schema_and_timing_are_bound":bool(schema),"typed_action_candidate_axes_units_values_and_intervals_preserved":bool(action_ok),"noncurrent_parent_produces_typed_empty_transition":bool(empty),"crossed_schema_time_action_nonfinite_overflow_tail_reserved_alias_reject_atomically":refusal and alias_ok,"action_authenticity_causality_dynamics_representativeness_controller_policy_runtime_hardware_safety_execution_denied":authority,"deterministic_sample":deterministic,"package_metadata_abi128":metadata.get("package_version")=="1.28.0"and metadata.get("physical_transition_sample_abi_version")==128,"native_suite_131_of_131":suite.returncode==0 and n==131}
 report={"round":464,"result":"PASS"if all(gates.values())else"FAIL","gates":gates,"refusal_codes":[z[0]for z in bad],"claim_boundary":"paired state change, exact timing, and action co-occurrence form a training sample; authenticity, causal attribution, dynamics validity, representativeness, safety, and execution remain unproven","native_tests":f"{n}/131","execution_authorized":False,"project_complete":False};(R/"data/round-464-physical-transition-sample.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));return 0 if report["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
