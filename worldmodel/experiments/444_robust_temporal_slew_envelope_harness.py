"""Focused logical ABI108 robust temporal slew-envelope verifier."""
import ctypes as C, importlib.util, json, math, pathlib, subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/"build-round444/Release/worldmodel_action_filter.dll";MAX=32
def load(n,f):
 s=importlib.util.spec_from_file_location(n,R/"experiments"/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
p=load("r443_for_444","443_robust_calibrated_axis_transform_harness.py");Calibration=p.Cert
class Req(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","proposal","revision","count","time_unit","reserved0","reserved1")]
 _fields_ += [(z,C.c_uint64)for z in("evidence","envelope_id","provenance","previous_state","previous_identity","previous_clock","current_clock","calibration_identity","candidate","embodiment","space","live_state")]+[("duration",C.c_double),("axes",C.c_uint64*MAX),("units",C.c_uint32*MAX),("previous",C.c_double*MAX),("rates",C.c_double*MAX),("calibration",C.POINTER(Calibration))]
class Cert(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","accepted","status","feasible","abstained","revision","mode","count","time_unit","reserved0","reserved1")]
 _fields_ += [(z,C.c_uint64)for z in("evidence","envelope_id","provenance","previous_state","previous_identity","previous_clock","current_clock","calibration_identity","calibration_id","candidate","context_identity","embodiment","space","live_state")]+[("duration",C.c_double),("axes",C.c_uint64*MAX),("units",C.c_uint32*MAX),("proposed",C.c_double*MAX),("previous",C.c_double*MAX),("rates",C.c_double*MAX),("reachable_lower",C.c_double*MAX),("reachable_upper",C.c_double*MAX),("feasible_lower",C.c_double*MAX),("feasible_upper",C.c_double*MAX)]
class Summary(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","status","accepted","feasible","abstained","proposal","mode","count","limiter","controller","runtime","hardware","execution","policy","safety")]+[(z,C.c_uint64)for z in("envelope_id","candidate","embodiment","space","live_state")]
def identity(lib,x):return p.identity(lib,x)
def call(lib,c,previous=None,rates=None,duration=1.,count=None,expected=None,candidate=None,embodiment=None,space=None,live_state=None,clocks=(77,77),mutate=None):
 count=c.count if count is None else count;previous=previous if previous is not None else list(c.values[:count]);rates=rates if rates is not None else [0.]*count;expected=identity(lib,c)if expected is None else expected;candidate=c.candidate if candidate is None else candidate;embodiment=c.embodiment if embodiment is None else embodiment;space=c.space if space is None else space;live_state=c.live_state_identity if live_state is None else live_state
 q=Req();q.size,q.abi,q.proposal,q.revision,q.count,q.time_unit=C.sizeof(Req),108,1,1,count,1;q.evidence,q.envelope_id,q.provenance,q.previous_state,q.previous_identity=44401,44402,44403,44404,44405;q.previous_clock,q.current_clock=clocks;q.calibration_identity,q.candidate,q.embodiment,q.space,q.live_state=expected,candidate,embodiment,space,live_state;q.duration=duration
 for i in range(count):q.axes[i],q.units[i],q.previous[i],q.rates[i]=c.axes[i],c.target_units[i],previous[i],rates[i]
 q.calibration=C.pointer(c)
 if mutate:mutate(q)
 out,s=Cert(),Summary();C.memset(C.byref(out),0xA5,C.sizeof(out));C.memset(C.byref(s),0x5A,C.sizeof(s));before=bytes(out),bytes(s);rc=lib.wm_evaluate_robust_temporal_slew_envelope(C.byref(q),C.byref(out),C.byref(s));return rc,out,s,before
def rejected(x):return x[0]!=0 and bytes(x[1])==x[3][0] and bytes(x[2])==x[3][1]
def clone(x):return type(x).from_buffer_copy(bytes(x))
def main():
 lib=C.CDLL(str(DLL));lib.wm_evaluate_robust_temporal_slew_envelope.restype=C.c_uint32
 expectation,chance,cvar,tree,keep=p.p.p.r.f.p.f.p.r435.parents(lib);base=p.p.p.r.f.p.f.p.r435.call(lib,expectation,chance,cvar,tree)[1];best=p.p.p.r.f.p.f.p.candidate(base,1,(.1,.2),(.2,.3),4);worse=p.p.p.r.f.p.f.p.candidate(base,2,(.5,.6),(.7,.8),6);frontier=p.p.p.r.f.p.f.invoke(lib,[best,worse])[1];proposal=p.p.p.r.f.p.call(lib,frontier)[1];fresh=p.p.p.r.f.call(lib,proposal,(100,110,10))[1];live=p.p.p.r.call(lib,fresh)[1]
 fixtures=[(1,[1,2],[.1,-.2],[-1.,-1.],[1.,1.]),(2,[3,4],[.2,-.3],[-2.,-2.],[2.,2.]),(3,[5,5],[1.,-1.],[-5.,-5.],[5.,5.]),(4,[6],[.4],[0.],[1.])]
 actions=[p.p.p.call(lib,live,*x)[1]for x in fixtures];maps=[p.p.call(lib,a,list(a.axes[:a.count]),[1]*a.count)[1]for a in actions];calibrations=[p.call(lib,m)[1]for m in maps]
 cases=[]
 for c in calibrations:
  values=list(c.values[:c.count]);zero=call(lib,c,values,[0.]*c.count);prev=[0.]*c.count;boundary_rates=[abs(v)for v in values];boundary=call(lib,c,prev,boundary_rates);interior=call(lib,c,prev,[x+1. for x in boundary_rates]);infeasible=call(lib,c,prev,[x*.5 for x in boundary_rates]);cases.append((c,zero,boundary,interior,infeasible))
 math_ok=True
 for c,z,b,i,n in cases:
  math_ok &= all(x[0]==0 and x[1].feasible and list(x[1].proposed[:x[1].count])==list(c.values[:c.count])for x in(z,b,i)) and n[0]==0 and n[1].abstained and list(n[1].proposed[:n[1].count])==list(c.values[:c.count])
  for k in range(c.count):math_ok &= b[1].reachable_upper[k]>=c.values[k] and b[1].feasible_lower[k]<=c.values[k]<=b[1].feasible_upper[k]
 stale_live=p.p.p.r.call(lib,p.p.p.r.f.call(lib,proposal,(100,111,10))[1])[1];abstain_action=p.p.p.call(lib,stale_live,0,candidate=0)[1];abstain_map=p.p.call(lib,abstain_action,[],[],candidate=0)[1];abstain_cal=p.call(lib,abstain_map,candidate=0)[1];abstention=call(lib,abstain_cal,candidate=0)
 abstention_ok=abstention[0]==0 and abstention[1].abstained and not abstention[1].count
 c=calibrations[0];vals=list(c.values[:c.count]);rates=[1.]*c.count
 bad=[call(lib,c,expected=identity(lib,c)+1),call(lib,c,candidate=c.candidate+1),call(lib,c,embodiment=c.embodiment+1),call(lib,c,space=c.space+1),call(lib,c,live_state=c.live_state_identity+1),call(lib,c,clocks=(1,2)),call(lib,c,duration=0.),call(lib,c,duration=-1.),call(lib,c,duration=math.nan),call(lib,c,vals,[-1.,1.]),call(lib,c,vals,[math.nan,1.]),call(lib,c,[math.nan,0.],rates),call(lib,c,[0.,0.],[1e308,1.],duration=2.),call(lib,c,count=1),call(lib,abstain_cal,[0.],[0.],candidate=0,count=1)]
 bad.append(call(lib,c,mutate=lambda q:q.axes.__setitem__(0,q.axes[0]+1)));bad.append(call(lib,c,mutate=lambda q:q.units.__setitem__(0,q.units[0]+1)));bad.append(call(lib,c,mutate=lambda q:(q.axes.__setitem__(q.count,99),q.units.__setitem__(q.count,1),q.rates.__setitem__(q.count,1.))))
 malformed=clone(c);malformed.valid=0;bad.append(call(lib,malformed));refusal_codes=[x[0]for x in bad];refusal_ok=all(rejected(x)for x in bad)
 q=Req();q.size,q.abi,q.proposal,q.revision,q.count,q.time_unit=C.sizeof(Req),108,1,1,c.count,1;q.evidence,q.envelope_id,q.provenance,q.previous_state,q.previous_identity=1,2,3,4,5;q.previous_clock=q.current_clock=6;q.calibration_identity,q.candidate,q.embodiment,q.space,q.live_state=identity(lib,c),c.candidate,c.embodiment,c.space,c.live_state_identity;q.duration=1.
 for k in range(c.count):q.axes[k],q.units[k],q.previous[k]=c.axes[k],c.target_units[k],c.values[k]
 q.calibration=C.pointer(c);shared=C.create_string_buffer(max(C.sizeof(Cert),C.sizeof(Summary)));before_alias=bytes(shared);alias_rc=lib.wm_evaluate_robust_temporal_slew_envelope(C.byref(q),C.cast(shared,C.POINTER(Cert)),C.cast(shared,C.POINTER(Summary)));alias_ok=alias_rc==7 and bytes(shared)==before_alias
 deterministic=bytes(cases[0][1][1])==bytes(call(lib,calibrations[0])[1]);authority=not any((cases[0][1][2].limiter,cases[0][1][2].controller,cases[0][1][2].runtime,cases[0][1][2].hardware,cases[0][1][2].execution,cases[0][1][2].policy,cases[0][1][2].safety));metadata=json.loads((R/"build-round444/worldmodel-action-filter-metadata.json").read_text());suite=subprocess.run(["ctest","--test-dir",str(R/"build-round444"),"-C","Release","--output-on-failure"],capture_output=True,text=True);count=suite.stdout.count("   Passed")
 gates={"zero_change_boundary_interior_infeasible_all_modes":math_ok,"upstream_abstention_is_structurally_empty":abstention_ok,"identity_clock_duration_rate_arithmetic_tail_malformed_alias_reject_atomically":refusal_ok and alias_ok,"deterministic_unclipped_receipt":deterministic,"limiter_controller_policy_runtime_hardware_safety_execution_denied":authority,"package_metadata_abi108":metadata.get("package_version")=="1.8.0"and metadata.get("robust_temporal_slew_envelope_abi_version")==108,"native_suite_111_of_111":suite.returncode==0 and count==111}
 report={"round":444,"result":"PASS"if all(gates.values())else"FAIL","gates":gates,"refusal_codes":refusal_codes,"clock_lineage_limitation":"current and previous clock IDs are caller declarations because ABI107 does not carry upstream clock identity","proposal_clipped":False,"native_tests":f"{count}/111","execution_authorized":False,"project_complete":False};(R/"data/round-444-robust-temporal-slew-envelope.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));return 0 if report["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
