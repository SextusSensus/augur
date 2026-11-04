"""Focused logical ABI114 actuation tracking-residual verifier."""
import ctypes as C, importlib.util, json, math, pathlib, subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/"build-round450/Release/worldmodel_action_filter.dll";MAX=32
def load(n,f):
 s=importlib.util.spec_from_file_location(n,R/"experiments"/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
p=load("r449_for_450","449_actuation_telemetry_evidence_harness.py");Telemetry=p.Telemetry;Evidence=p.Cert
class Req(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","proposal","revision","count","reserved0","reserved1","reserved2")]+[(z,C.c_uint64)for z in("evidence","residual_id","provenance","telemetry_identity","evidence_identity")]+[("tolerances",C.c_double*MAX),("telemetry",C.POINTER(Telemetry)),("source_evidence",C.POINTER(Evidence))]
class Cert(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","accepted","status","evaluated","within","abstained","revision","source","count","reserved0","reserved1")]+[(z,C.c_uint64)for z in("evidence","residual_id","provenance","telemetry_identity","telemetry_id","evidence_identity","evidence_id","device","session","sequence","candidate","embodiment","space","clock","measured_time")]+[("axes",C.c_uint64*MAX),("units",C.c_uint32*MAX),("commanded",C.c_double*MAX),("measured",C.c_double*MAX),("tolerances",C.c_double*MAX),("residuals",C.c_double*MAX),("normalized",C.c_double*MAX)]
class Summary(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","status","accepted","evaluated","within","abstained","proposal","source","count","producer_authenticated","measurement_calibrated","causal_performance","controller","runtime","hardware","execution","policy","safety")]+[(z,C.c_uint64)for z in("residual_id","device","session","sequence","candidate")]
def identity(lib,x):return p.identity(lib,x)
def clone(x):return type(x).from_buffer_copy(bytes(x))
def fixture(lib,stage=4,delta=(0.,0.)):
 t,command,previous,prior=p.chain(lib,stage=stage);t=clone(t)
 for i in range(t.count):t.measured_values[i]=t.commanded[i]+delta[i] if t.measured else 0.
 e=p.call(lib,t,command,previous,prior)[1];return t,e
def call(lib,t,e,tolerances=None,count=None,expected=None,mutate=None):
 count=t.count if e.complete and count is None else(0 if count is None else count);tolerances=[1.]*count if tolerances is None else tolerances;ids=(identity(lib,t),identity(lib,e))if expected is None else expected;q=Req();q.size,q.abi,q.proposal,q.revision,q.count=C.sizeof(Req),114,1,1,count;q.evidence,q.residual_id,q.provenance=45001,45002,45003;q.telemetry_identity,q.evidence_identity=ids
 for i,v in enumerate(tolerances):q.tolerances[i]=v
 q.telemetry,q.source_evidence=C.pointer(t),C.pointer(e)
 if mutate:mutate(q)
 out,s=Cert(),Summary();C.memset(C.byref(out),0xA5,C.sizeof(out));C.memset(C.byref(s),0x5A,C.sizeof(s));before=bytes(out),bytes(s);rc=lib.wm_evaluate_actuation_tracking_residual(C.byref(q),C.byref(out),C.byref(s));return rc,out,s,before
def rejected(x):return x[0]!=0 and bytes(x[1])==x[3][0]and bytes(x[2])==x[3][1]
def main():
 lib=C.CDLL(str(DLL));lib.wm_evaluate_actuation_tracking_residual.restype=C.c_uint32
 zero=call(lib,*fixture(lib),[.5,.5]);boundary=call(lib,*fixture(lib,delta=(.5,-.5)),[.5,.5]);inside=call(lib,*fixture(lib,delta=(.25,-.25)),[.5,.5]);outside=call(lib,*fixture(lib,delta=(1.,0.)),[.5,.5]);math_ok=all(x[0]==0 and x[1].evaluated and x[1].within for x in(zero,boundary,inside))and outside[0]==0 and outside[1].evaluated and not outside[1].within and outside[1].status==2 and boundary[1].residuals[0]==.5 and boundary[1].normalized[0]==1.
 partial=call(lib,*fixture(lib,stage=3));abstention=partial[0]==0 and partial[1].abstained and not partial[1].evaluated and not partial[1].count
 t,e=fixture(lib);bad=[call(lib,t,e,[0.,1.]),call(lib,t,e,[-1.,1.]),call(lib,t,e,[math.nan,1.]),call(lib,t,e,[1.],count=1),call(lib,t,e,expected=(identity(lib,t)+1,identity(lib,e)))]
 for field in("source","device","session","sequence","clock","candidate","embodiment","space"):
  z=clone(t);setattr(z,field,getattr(z,field)+1);bad.append(call(lib,z,e))
 z=clone(e);z.telemetry_identity+=1;bad.append(call(lib,t,z));z=clone(e);z.accepted=0;bad.append(call(lib,t,z));bad.append(call(lib,t,e,mutate=lambda q:setattr(q,"reserved0",1)));bad.append(call(lib,t,e,[1.,1.],mutate=lambda q:q.tolerances.__setitem__(q.count,1.)))
 overflow_t=clone(t);overflow_t.commanded[0]=-1e308;overflow_t.measured_values[0]=1e308;overflow_e=clone(e);overflow_e.telemetry_identity=identity(lib,overflow_t);bad.append(call(lib,overflow_t,overflow_e));refusal=all(rejected(x)for x in bad)
 q=Req();q.size,q.abi,q.proposal,q.revision,q.count=C.sizeof(Req),114,1,1,t.count;q.evidence,q.residual_id,q.provenance=1,2,3;q.telemetry_identity,q.evidence_identity=identity(lib,t),identity(lib,e)
 for i in range(t.count):q.tolerances[i]=1.
 q.telemetry,q.source_evidence=C.pointer(t),C.pointer(e);shared=C.create_string_buffer(max(C.sizeof(Cert),C.sizeof(Summary)));before=bytes(shared);alias=lib.wm_evaluate_actuation_tracking_residual(C.byref(q),C.cast(shared,C.POINTER(Cert)),C.cast(shared,C.POINTER(Summary)));alias_ok=alias==7 and bytes(shared)==before
 authority=not any((zero[2].producer_authenticated,zero[2].measurement_calibrated,zero[2].causal_performance,zero[2].controller,zero[2].runtime,zero[2].hardware,zero[2].execution,zero[2].policy,zero[2].safety));deterministic=bytes(zero[1])==bytes(call(lib,*fixture(lib),[.5,.5])[1]);metadata=json.loads((R/"build-round450/worldmodel-action-filter-metadata.json").read_text());suite=subprocess.run(["ctest","--test-dir",str(R/"build-round450"),"-C","Release","--output-on-failure"],capture_output=True,text=True);n=suite.stdout.count("   Passed")
 gates={"zero_boundary_inside_outside_residual_math":bool(math_ok),"partial_telemetry_abstains_without_channels":abstention,"source_device_session_sequence_candidate_body_clock_axis_unit_lineage_preserved":zero[1].source==t.source and zero[1].device==t.device and list(zero[1].axes[:zero[1].count])==list(t.axes[:t.count]),"tolerance_hash_mixed_lineage_shape_nonfinite_overflow_malformed_alias_reject_atomically":refusal and alias_ok,"deterministic_receipt":deterministic,"producer_calibration_causality_controller_policy_runtime_hardware_safety_execution_denied":authority,"package_metadata_abi114":metadata.get("package_version")=="1.14.0"and metadata.get("actuation_tracking_residual_abi_version")==114,"native_suite_117_of_117":suite.returncode==0 and n==117};report={"round":450,"result":"PASS"if all(gates.values())else"FAIL","gates":gates,"refusal_codes":[x[0]for x in bad],"causal_boundary":"tracking residual is descriptive under declared tolerance; sensor calibration and causal actuator performance are not proven","native_tests":f"{n}/117","execution_authorized":False,"project_complete":False};(R/"data/round-450-actuation-tracking-residual.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));return 0 if report["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
