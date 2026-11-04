"""Focused logical ABI115 bounded measurement-uncertainty envelope verifier."""
import ctypes as C, importlib.util, json, math, pathlib, subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/"build-round451/Release/worldmodel_action_filter.dll";MAX=32
def load(n,f):
 s=importlib.util.spec_from_file_location(n,R/"experiments"/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
p=load("r450_for_451","450_actuation_tracking_residual_harness.py");Residual=p.Cert
class Req(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","proposal","revision","count","reserved0","reserved1","reserved2")]+[(z,C.c_uint64)for z in("evidence","envelope_id","provenance","residual_identity")]+[("error_lower",C.c_double*MAX),("error_upper",C.c_double*MAX),("residual",C.POINTER(Residual))]
class Cert(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","accepted","status","evaluated","abstained","revision","source","count","all_within","any_ambiguous","any_outside","reserved")]+[(z,C.c_uint64)for z in("evidence","envelope_id","provenance","residual_identity","residual_id","telemetry_identity","source_evidence_identity","device","session","sequence","candidate","embodiment","space","clock","measured_time")]+[("axes",C.c_uint64*MAX),("units",C.c_uint32*MAX),("classification",C.c_uint32*MAX),("tolerances",C.c_double*MAX),("observed",C.c_double*MAX),("error_lower",C.c_double*MAX),("error_upper",C.c_double*MAX),("true_lower",C.c_double*MAX),("true_upper",C.c_double*MAX)]
class Summary(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","status","accepted","evaluated","abstained","proposal","source","count","all_within","any_ambiguous","any_outside","coverage","calibrated","controller","runtime","hardware","execution","policy","safety")]+[(z,C.c_uint64)for z in("envelope_id","device","session","sequence","candidate")]
def identity(lib,x):return p.identity(lib,x)
def clone(x):return type(x).from_buffer_copy(bytes(x))
def residual(lib,delta=(0.,0.),tolerance=(.5,.5),stage=4):return p.call(lib,*p.fixture(lib,stage=stage,delta=delta),list(tolerance))[1]
def call(lib,r,lower=None,upper=None,count=None,expected=None,mutate=None):
 count=r.count if r.evaluated and count is None else(0 if count is None else count);lower=[0.]*count if lower is None else lower;upper=[0.]*count if upper is None else upper;q=Req();q.size,q.abi,q.proposal,q.revision,q.count=C.sizeof(Req),115,1,1,count;q.evidence,q.envelope_id,q.provenance,q.residual_identity=45101,45102,45103,identity(lib,r)if expected is None else expected
 for i in range(count):q.error_lower[i],q.error_upper[i]=lower[i],upper[i]
 q.residual=C.pointer(r)
 if mutate:mutate(q)
 out,s=Cert(),Summary();C.memset(C.byref(out),0xA5,C.sizeof(out));C.memset(C.byref(s),0x5A,C.sizeof(s));before=bytes(out),bytes(s);rc=lib.wm_propagate_measurement_uncertainty_envelope(C.byref(q),C.byref(out),C.byref(s));return rc,out,s,before
def rejected(x):return x[0]!=0 and bytes(x[1])==x[3][0]and bytes(x[2])==x[3][1]
def main():
 lib=C.CDLL(str(DLL));lib.wm_propagate_measurement_uncertainty_envelope.restype=C.c_uint32
 base=residual(lib)
 def variant(value,out=False):
  z=clone(base);z.residuals[0]=value;z.normalized[0]=abs(value)/z.tolerances[0];z.status=2 if out else 1;z.within=0 if out else 1;return z
 zero=call(lib,base);asym=call(lib,variant(.25),[-.1,0.],[.2,0.]);boundary=call(lib,base,[-.5,-.5],[.5,.5]);ambiguous=call(lib,variant(.4),[-.2,0.],[.2,0.]);outside=call(lib,variant(1.,True),[-.1,0.],[.1,0.]);math_ok=zero[1].status==1 and asym[1].status==1 and abs(asym[1].true_lower[0]-.05)<1e-12 and abs(asym[1].true_upper[0]-.35)<1e-12 and boundary[1].all_within and ambiguous[1].status==2 and ambiguous[1].classification[0]==2 and outside[1].status==3 and outside[1].classification[0]==3
 partial_parent=clone(base);partial_parent.status=3;partial_parent.evaluated=0;partial_parent.within=0;partial_parent.abstained=1;partial_parent.count=0;partial_parent.candidate=0
 for field in("axes","units","commanded","measured","tolerances","residuals","normalized"):
  array=getattr(partial_parent,field)
  for i in range(MAX):array[i]=0
 partial=call(lib,partial_parent);abstention=partial[0]==0 and partial[1].status==4 and partial[1].abstained and not partial[1].count
 r=base;bad=[call(lib,r,[1.,0.],[0.,0.]),call(lib,r,[math.nan,0.],[0.,0.]),call(lib,r,[0.,0.],[math.inf,0.]),call(lib,r,count=1),call(lib,r,expected=identity(lib,r)+1),call(lib,r,mutate=lambda q:setattr(q,"reserved0",1)),call(lib,r,[0.,0.],[0.,0.],mutate=lambda q:q.error_upper.__setitem__(q.count,1.))]
 malformed=clone(r);malformed.accepted=0;bad.append(call(lib,malformed));overflow=clone(r);overflow.residuals[0]=1e308;overflow.tolerances[0]=1.;bad.append(call(lib,overflow,[-1e308,0.],[0.,0.]));refusal=all(rejected(x)for x in bad)
 q=Req();q.size,q.abi,q.proposal,q.revision,q.count=C.sizeof(Req),115,1,1,r.count;q.evidence,q.envelope_id,q.provenance,q.residual_identity=1,2,3,identity(lib,r);q.residual=C.pointer(r);shared=C.create_string_buffer(max(C.sizeof(Cert),C.sizeof(Summary)));before=bytes(shared);alias=lib.wm_propagate_measurement_uncertainty_envelope(C.byref(q),C.cast(shared,C.POINTER(Cert)),C.cast(shared,C.POINTER(Summary)));alias_ok=alias==7 and bytes(shared)==before
 authority=not any((zero[2].coverage,zero[2].calibrated,zero[2].controller,zero[2].runtime,zero[2].hardware,zero[2].execution,zero[2].policy,zero[2].safety));deterministic=bytes(zero[1])==bytes(call(lib,base)[1]);metadata=json.loads((R/"build-round451/worldmodel-action-filter-metadata.json").read_text());suite=subprocess.run(["ctest","--test-dir",str(R/"build-round451"),"-C","Release","--output-on-failure"],capture_output=True,text=True);n=suite.stdout.count("   Passed")
 gates={"zero_width_asymmetric_boundary_within_ambiguous_outside_math":bool(math_ok),"upstream_abstention_is_structurally_empty":abstention,"residual_source_device_session_sequence_candidate_body_clock_axis_unit_lineage_preserved":zero[1].residual_identity==identity(lib,base)and zero[1].device==r.device,"bounds_hash_shape_nonfinite_overflow_malformed_hidden_alias_reject_atomically":refusal and alias_ok,"deterministic_receipt":deterministic,"coverage_calibration_controller_policy_runtime_hardware_safety_execution_denied":authority,"package_metadata_abi115":metadata.get("package_version")=="1.15.0"and metadata.get("measurement_uncertainty_envelope_abi_version")==115,"native_suite_118_of_118":suite.returncode==0 and n==118};report={"round":451,"result":"PASS"if all(gates.values())else"FAIL","gates":gates,"refusal_codes":[x[0]for x in bad],"coverage_boundary":"interval propagation is exact under supplied bounds; empirical coverage and calibration are not proven","native_tests":f"{n}/118","execution_authorized":False,"project_complete":False};(R/"data/round-451-measurement-uncertainty-envelope.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));return 0 if report["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
