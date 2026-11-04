"""Focused logical ABI126 exact current-time freshness verifier."""
import ctypes as C, importlib.util, json, math, pathlib, subprocess
from fractions import Fraction
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/"build-round462/Release/worldmodel_action_filter.dll";MAX=32
def load(n,f):
 s=importlib.util.spec_from_file_location(n,R/"experiments"/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
pmod=load("r461_for_462","461_exact_scale_coverage_temporal_join_harness.py");Parent=pmod.Cert
class Observation(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","proposal","revision","reserved0","reserved1")]+[(z,C.c_uint64)for z in("evidence","observation_id","provenance","clock","current_tick")]
class Policy(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","proposal","revision","reserved0","reserved1")]+[(z,C.c_uint64)for z in("evidence","policy_id","provenance","maximum_num","maximum_den")]
class Req(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","proposal","revision","reserved0","reserved1","reserved2","reserved3")]+[(z,C.c_uint64)for z in("evidence","freshness_id","provenance","expected_parent","expected_observation","expected_policy")]+[("parent",C.POINTER(Parent)),("observation",C.POINTER(Observation)),("policy",C.POINTER(Policy))]
class Cert(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","accepted","status","current","expired","abstained","revision","mode","count","time_unit","clock_match","exact_age","threshold_match","authenticity","oscillator_truth","iid","reserved")]+[(z,C.c_uint64)for z in("evidence","freshness_id","provenance","parent_identity","parent_join_id","observation_identity","observation_id","policy_identity","policy_id","candidate","context","embodiment","space","live_state","clock","live_time","current_tick","age_ticks","seconds_num","ticks_den","age_num","age_den","maximum_num","maximum_den","dataset","split","partition","sensor","assumption","delta_num","delta_den","threshold_num","threshold_den","limiting_axis")]+[("axes",C.c_uint64*MAX),("units",C.c_uint32*MAX),("proposed",C.c_double*MAX),("previous",C.c_double*MAX),("rates",C.c_double*MAX),("lower",C.c_double*MAX),("upper",C.c_double*MAX),("weakest",C.c_double),("margin",C.c_double)]
class Summary(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","status","accepted","current","expired","abstained","proposal","mode","count","exact_age","authenticity","oscillator_truth","iid","controller","runtime","hardware","execution","policy","safety")]+[(z,C.c_uint64)for z in("freshness_id","candidate","embodiment","space","live_state","clock","live_time","current_tick","age_num","age_den")]
def identity(lib,x):return pmod.identity(lib,x)
def clone(x):return type(x).from_buffer_copy(bytes(x))
def observation(parent,delta=5,clock=None):return Observation(C.sizeof(Observation),126,1,1,0,0,46201,46202,46203,parent.clock if clock is None else clock,parent.live_time+delta)
def policy(n=1,d=2):return Policy(C.sizeof(Policy),126,1,1,0,0,46211,46212,46213,n,d)
def call(lib,p,o,m,expected=None,mutate=None):
 ids=(identity(lib,p),identity(lib,o),identity(lib,m))if expected is None else expected;q=Req(C.sizeof(Req),126,1,1,0,0,0,0,46221,46222,46223,ids[0],ids[1],ids[2],C.pointer(p),C.pointer(o),C.pointer(m))
 if mutate:mutate(q)
 out,s=Cert(),Summary();C.memset(C.byref(out),0xA5,C.sizeof(out));C.memset(C.byref(s),0x5A,C.sizeof(s));before=bytes(out),bytes(s);rc=lib.wm_evaluate_exact_current_time_freshness(C.byref(q),C.byref(out),C.byref(s));return rc,out,s,before
def rejected(z):return z[0]!=0 and bytes(z[1])==z[3][0] and bytes(z[2])==z[3][1]
def parents(lib):
 q,r,bad_r=pmod.tmod.parents(lib);t=pmod.tmod.call(lib,q,r)[1];e=pmod.receipt(lib,r);valid=pmod.call(lib,t,e)[1];bt=pmod.tmod.call(lib,q,bad_r)[1];be=pmod.receipt(lib,bad_r);abstained=pmod.call(lib,bt,be)[1];return valid,abstained
def main():
 lib=C.CDLL(str(DLL));lib.wm_evaluate_exact_current_time_freshness.restype=C.c_uint32;p,abstained=parents(lib);below=call(lib,p,observation(p,4),policy());boundary=call(lib,p,observation(p,5),policy());above=call(lib,p,observation(p,6),policy());zero=call(lib,p,observation(p,0),policy(0,1));upstream=call(lib,abstained,observation(abstained,5),policy())
 exact=below[1].current and below[1].age_num==2 and below[1].age_den==5 and boundary[1].current and boundary[1].age_num==1 and boundary[1].age_den==2 and above[1].expired and above[1].age_num==3 and above[1].age_den==5 and zero[1].current and zero[1].age_num==0 and zero[1].age_den==1
 rational_sweep=True
 for ticks in range(21):
  for numerator in range(11):
   for denominator in range(1,11):
    if math.gcd(numerator,denominator)!=1:continue
    z=call(lib,p,observation(p,ticks),policy(numerator,denominator));expected=Fraction(ticks,10)<=Fraction(numerator,denominator)
    rational_sweep &= z[0]==0 and bool(z[1].current)==expected and bool(z[1].expired)==(not expected)
 empty=above[1].count==0 and above[1].candidate==0 and not any(above[1].proposed) and upstream[1].abstained and upstream[1].count==0 and upstream[1].candidate==0 and not any(upstream[1].proposed)
 payload=boundary[1].candidate==p.candidate and boundary[1].context==p.context and boundary[1].embodiment==p.embodiment and boundary[1].space==p.space and boundary[1].live_state==p.live_state and list(boundary[1].axes[:boundary[1].count])==list(p.axes[:p.count]) and list(boundary[1].proposed[:boundary[1].count])==list(p.proposed[:p.count])
 lineage=boundary[1].parent_identity==identity(lib,p) and boundary[1].clock==p.clock and boundary[1].live_time==p.live_time and boundary[1].seconds_num==p.seconds_num and boundary[1].ticks_den==p.ticks_den and boundary[1].dataset==p.dataset and boundary[1].assumption==p.assumption
 o=observation(p);m=policy();ids=(identity(lib,p),identity(lib,o),identity(lib,m));bad=[call(lib,p,o,m,expected=(ids[0]+1,ids[1],ids[2])),call(lib,p,o,m,expected=(ids[0],ids[1]+1,ids[2])),call(lib,p,o,m,expected=(ids[0],ids[1],ids[2]+1)),call(lib,p,o,m,mutate=lambda x:setattr(x,"reserved0",1))]
 for original,field in ((p,"clock"),(p,"live_time"),(p,"seconds_num"),(p,"ticks_den"),(p,"elapsed_num"),(p,"elapsed_den"),(p,"axes"),(o,"clock"),(o,"current_tick"),(o,"reserved0"),(m,"maximum_num"),(m,"maximum_den"),(m,"reserved0")):
  z=clone(original)
  if field=="axes":z.axes[0]+=1
  elif isinstance(z,Observation) and field=="current_tick":z.current_tick=p.live_time-1
  elif field=="maximum_num":z.maximum_num=2
  elif field=="maximum_den":z.maximum_den=0
  else:setattr(z,field,getattr(z,field)+1)
  bad.append(call(lib,z,o,m)if isinstance(z,Parent)else(call(lib,p,z,m)if isinstance(z,Observation)else call(lib,p,o,z)))
 tail=clone(p);tail.axes[tail.count]=99;bad.append(call(lib,tail,o,m));refusal=all(rejected(z)for z in bad)
 req=Req(C.sizeof(Req),126,1,1,0,0,0,0,1,2,3,ids[0],ids[1],ids[2],C.pointer(p),C.pointer(o),C.pointer(m));shared=C.create_string_buffer(max(C.sizeof(Cert),C.sizeof(Summary)));before_bytes=bytes(shared);alias=lib.wm_evaluate_exact_current_time_freshness(C.byref(req),C.cast(shared,C.POINTER(Cert)),C.cast(shared,C.POINTER(Summary)));alias_ok=alias==7 and bytes(shared)==before_bytes
 authority=not any((boundary[2].authenticity,boundary[2].oscillator_truth,boundary[2].iid,boundary[2].controller,boundary[2].runtime,boundary[2].hardware,boundary[2].execution,boundary[2].policy,boundary[2].safety));deterministic=bytes(boundary[1])==bytes(call(lib,p,observation(p,5),policy())[1]);metadata=json.loads((R/"build-round462/worldmodel-action-filter-metadata.json").read_text());suite=subprocess.run(["ctest","--test-dir",str(R/"build-round462"),"-C","Release","--output-on-failure"],capture_output=True,text=True);n=suite.stdout.count("   Passed")
 gates={"zero_below_exact_boundary_and_strictly_expired_exact_math":bool(exact),"continued_fraction_comparison_matches_exact_sweep":bool(rational_sweep),"expired_and_upstream_abstained_are_distinct_and_value_empty":bool(empty),"current_proposal_payload_context_body_space_and_live_state_preserved":bool(payload),"clock_scale_observation_policy_and_statistical_lineage_preserved":bool(lineage),"stale_crossed_clock_backward_time_noncanonical_math_tail_reserved_alias_reject_atomically":refusal and alias_ok,"observation_authenticity_oscillator_iid_controller_policy_runtime_hardware_safety_execution_denied":authority,"deterministic_receipt":deterministic,"package_metadata_abi126":metadata.get("package_version")=="1.26.0"and metadata.get("exact_current_time_freshness_abi_version")==126,"native_suite_129_of_129":suite.returncode==0 and n==129}
 report={"round":462,"result":"PASS"if all(gates.values())else"FAIL","gates":gates,"refusal_codes":[z[0]for z in bad],"claim_boundary":"freshness is exact only relative to caller-supplied current tick, clock scale, and maximum age; observation authenticity, physical clock truth, safety, and execution remain unproven","native_tests":f"{n}/129","execution_authorized":False,"project_complete":False};(R/"data/round-462-exact-current-time-freshness.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));return 0 if report["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
