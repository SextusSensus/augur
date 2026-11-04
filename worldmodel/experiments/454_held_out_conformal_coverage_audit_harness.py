"""Focused logical ABI118 held-out conformal coverage-audit verifier."""
import ctypes as C, importlib.util, json, math, pathlib, subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/"build-round454/Release/worldmodel_action_filter.dll";MAX=256
def load(n,f):
 s=importlib.util.spec_from_file_location(n,R/"experiments"/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
b=load("r452_for_454","452_split_conformal_measurement_bound_harness.py");Bound=b.Cert
class Req(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","proposal","revision","count","source","unit","reserved0","reserved1","reserved2")]+[(z,C.c_uint64)for z in("evidence","audit_id","provenance","dataset","split","partition","sensor","embodiment","space","axis","expected_bound")]+[("errors",C.c_double*MAX),("bound",C.POINTER(Bound))]
class Cert(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","accepted","status","audited","abstained","revision","count","source","unit","disjoint","context_match","reserved0","reserved1")]+[(z,C.c_uint64)for z in("evidence","audit_id","provenance","dataset","split","partition","bound_identity","bound_id","calibration_partition","training_partition","sensor","embodiment","space","axis","covered","trials","numerator","denominator")]+[("tested_bound",C.c_double),("errors",C.c_double*MAX)]
class Summary(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","status","accepted","audited","abstained","proposal","count","source","unit","confidence_interval","exchangeability","future_coverage","sensor_calibrated","controller","runtime","hardware","execution","policy","safety")]+[(z,C.c_uint64)for z in("audit_id","bound_id","covered","trials","numerator","denominator")]
def identity(lib,x):
 lib.wm_certificate_content_id.argtypes=[C.POINTER(C.c_ubyte),C.c_size_t];lib.wm_certificate_content_id.restype=C.c_uint64
 return lib.wm_certificate_content_id(C.cast(C.byref(x),C.POINTER(C.c_ubyte)),C.sizeof(x))
def clone(x):return type(x).from_buffer_copy(bytes(x))
def call(lib,bound,errors,mutate=None,expected=None):
 q=Req();q.size,q.abi,q.proposal,q.revision,q.count,q.source,q.unit=C.sizeof(Req),118,1,1,len(errors),bound.source,bound.unit;q.evidence,q.audit_id,q.provenance=45401,45402,45403;q.dataset,q.split,q.partition=bound.dataset,bound.split,45404;q.sensor,q.embodiment,q.space,q.axis=bound.sensor,bound.embodiment,bound.space,bound.axis;q.expected_bound=identity(lib,bound)if expected is None else expected
 for i,v in enumerate(errors):q.errors[i]=v
 q.bound=C.pointer(bound)
 if mutate:mutate(q)
 out,s=Cert(),Summary();C.memset(C.byref(out),0xA5,C.sizeof(out));C.memset(C.byref(s),0x5A,C.sizeof(s));before=bytes(out),bytes(s);rc=lib.wm_audit_held_out_conformal_coverage(C.byref(q),C.byref(out),C.byref(s));return rc,out,s,before
def rejected(x):return x[0]!=0 and bytes(x[1])==x[3][0] and bytes(x[2])==x[3][1]
def main():
 lib=C.CDLL(str(DLL));lib.wm_audit_held_out_conformal_coverage.restype=C.c_uint32
 calibrated=b.call(lib,[1.,2.],(1,2))[1];zero=call(lib,calibrated,[3.,4.]);partial=call(lib,calibrated,[1.,2.,3.,4.]);boundary=call(lib,calibrated,[2.,2.]);full=call(lib,calibrated,[0.,1.]);math_ok=zero[1].covered==0 and zero[1].trials==2 and (zero[1].numerator,zero[1].denominator)==(0,1) and partial[1].covered==2 and partial[1].trials==4 and (partial[1].numerator,partial[1].denominator)==(1,2) and boundary[1].covered==2 and boundary[1].tested_bound==2. and (full[1].numerator,full[1].denominator)==(1,1)
 unsupported=b.call(lib,[1.,2.,3.,4.],(1,10))[1];abstain=call(lib,unsupported,[]);abstention=abstain[0]==0 and abstain[1].abstained==1 and abstain[1].audited==0 and abstain[1].trials==0 and abstain[1].denominator==0
 sources=[]
 for source in (1,2,3):
  z=b.call(lib,[1.,2.],(1,2),source=source)[1];sources.append(call(lib,z,[1.])[1].source==source)
 bad=[call(lib,calibrated,[1.],expected=identity(lib,calibrated)+1),call(lib,calibrated,[1.],mutate=lambda q:setattr(q,"partition",calibrated.training_partition)),call(lib,calibrated,[1.],mutate=lambda q:setattr(q,"partition",calibrated.calibration_partition))]
 for field in ("dataset","split","source","unit","sensor","embodiment","space","axis"):
  bad.append(call(lib,calibrated,[1.],mutate=lambda q,f=field:setattr(q,f,getattr(q,f)+1)))
 bad += [call(lib,calibrated,[]),call(lib,calibrated,[-1.]),call(lib,calibrated,[math.nan]),call(lib,calibrated,[math.inf]),call(lib,calibrated,[1.],mutate=lambda q:q.errors.__setitem__(q.count,1.)),call(lib,calibrated,[1.],mutate=lambda q:setattr(q,"reserved0",1)),call(lib,calibrated,[1.],mutate=lambda q:setattr(q,"audit_id",0)),call(lib,unsupported,[1.])]
 malformed=clone(calibrated);malformed.accepted=0;bad.append(call(lib,malformed,[1.]));refusal=all(rejected(x)for x in bad)
 q=Req();q.size,q.abi,q.proposal,q.revision,q.count,q.source,q.unit=C.sizeof(Req),118,1,1,1,calibrated.source,calibrated.unit;q.evidence,q.audit_id,q.provenance=1,2,3;q.dataset,q.split,q.partition=calibrated.dataset,calibrated.split,99;q.sensor,q.embodiment,q.space,q.axis=calibrated.sensor,calibrated.embodiment,calibrated.space,calibrated.axis;q.expected_bound=identity(lib,calibrated);q.errors[0]=1.;q.bound=C.pointer(calibrated)
 shared=C.create_string_buffer(max(C.sizeof(Cert),C.sizeof(Summary)));before=bytes(shared);alias=lib.wm_audit_held_out_conformal_coverage(C.byref(q),C.cast(shared,C.POINTER(Cert)),C.cast(shared,C.POINTER(Summary)));alias_ok=alias==7 and bytes(shared)==before
 deterministic=bytes(partial[1])==bytes(call(lib,calibrated,[1.,2.,3.,4.])[1]);authority=not any((partial[2].confidence_interval,partial[2].exchangeability,partial[2].future_coverage,partial[2].sensor_calibrated,partial[2].controller,partial[2].runtime,partial[2].hardware,partial[2].execution,partial[2].policy,partial[2].safety));metadata=json.loads((R/"build-round454/worldmodel-action-filter-metadata.json").read_text());suite=subprocess.run(["ctest","--test-dir",str(R/"build-round454"),"-C","Release","--output-on-failure"],capture_output=True,text=True);n=suite.stdout.count("   Passed")
 gates={"zero_partial_boundary_full_exact_count_and_reduced_fraction_math":bool(math_ok),"unsupported_bound_abstains_without_fabricated_trials":bool(abstention),"hardware_simulation_virtual_source_preserved":all(sources),"audit_disjoint_from_training_and_calibration_with_common_context":partial[1].disjoint==1 and partial[1].context_match==1,"hash_partition_dataset_split_source_sensor_body_space_axis_unit_numeric_tail_reserved_zero_id_malformed_alias_reject_atomically":refusal and alias_ok,"deterministic_receipt":deterministic,"confidence_exchangeability_future_coverage_calibration_controller_policy_runtime_hardware_safety_execution_denied":authority,"package_metadata_abi118":metadata.get("package_version")=="1.18.0" and metadata.get("held_out_conformal_coverage_audit_abi_version")==118,"native_suite_121_of_121":suite.returncode==0 and n==121};report={"round":454,"result":"PASS"if all(gates.values())else"FAIL","gates":gates,"refusal_codes":[x[0]for x in bad],"statistical_boundary":"exact empirical coverage on the supplied disjoint audit sample only; no confidence interval, exchangeability proof, or future-coverage guarantee","native_tests":f"{n}/121","execution_authorized":False,"project_complete":False};(R/"data/round-454-held-out-conformal-coverage-audit.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));return 0 if report["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
