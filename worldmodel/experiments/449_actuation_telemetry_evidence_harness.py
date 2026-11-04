"""Focused logical ABI113 staged actuation-telemetry evidence verifier."""
import ctypes as C, importlib.util, json, math, pathlib, subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/"build-round449/Release/worldmodel_action_filter.dll";MAX=32
def load(n,f):
 s=importlib.util.spec_from_file_location(n,R/"experiments"/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
p=load("r448_for_449","448_previous_command_provenance_harness.py");Previous=p.Previous;Prior=p.Proposal;Provenance=p.Cert
class Telemetry(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","proposal","revision","source","transmitted","accepted_device","attempted","measured","count","reserved0","reserved1")]+[(z,C.c_uint64)for z in("evidence","telemetry_id","provenance","device","session","sequence","clock","transmitted_time","accepted_time","attempted_time","measured_time","candidate","embodiment","space")]+[("axes",C.c_uint64*MAX),("units",C.c_uint32*MAX),("commanded",C.c_double*MAX),("measured_values",C.c_double*MAX)]
class Req(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","proposal","revision","reserved0","reserved1")]+[(z,C.c_uint64)for z in("evidence","evidence_id","provenance","telemetry_identity","command_identity","previous_identity","prior_identity")]+[("telemetry",C.POINTER(Telemetry)),("command",C.POINTER(Provenance)),("previous",C.POINTER(Previous)),("prior",C.POINTER(Prior))]
class Cert(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","accepted","status","complete","abstained","revision","source","transmitted","accepted_device","attempted","measured","stage_order","command_match","source_preserved","reserved")]+[(z,C.c_uint64)for z in("evidence","evidence_id","provenance","telemetry_identity","telemetry_id","command_identity","command_id","previous_identity","previous_id","prior_identity","prior_id","device","session","sequence","clock","candidate","embodiment","space","live_state","transmitted_time","accepted_time","attempted_time","measured_time")]
class Summary(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","status","accepted","complete","abstained","proposal","source","transmitted","accepted_device","attempted","measured","producer_authenticated","measurement_calibrated","controller","runtime","hardware","execution","policy","safety")]+[(z,C.c_uint64)for z in("evidence_id","device","session","sequence","candidate")]
def identity(lib,x):return p.identity(lib,x)
def clone(x):return type(x).from_buffer_copy(bytes(x))
def telemetry(previous,prior,source=1,stage=4,mutate=None):
 t=Telemetry();t.size,t.abi,t.proposal,t.revision,t.source=C.sizeof(Telemetry),113,1,1,source;t.transmitted,t.accepted_device,t.attempted,t.measured=[int(stage>=i)for i in range(1,5)];t.count=previous.count;t.evidence,t.telemetry_id,t.provenance=44901,44902,44903;t.device,t.session,t.sequence,t.clock=44904,44905,44906,previous.clock;t.transmitted_time=previous.sample_time+1 if t.transmitted else 0;t.accepted_time=previous.sample_time+2 if t.accepted_device else 0;t.attempted_time=previous.sample_time+3 if t.attempted else 0;t.measured_time=previous.sample_time+4 if t.measured else 0;t.candidate,t.embodiment,t.space=prior.candidate,previous.embodiment,previous.space
 for i in range(t.count):t.axes[i],t.units[i],t.commanded[i]=previous.axes[i],previous.units[i],previous.values[i];t.measured_values[i]=previous.values[i] if t.measured else 0.
 if mutate:mutate(t)
 return t
def chain(lib,stale=False,source=1,stage=4):
 previous,prior,replay,exact=p.chain(lib,stale=stale);command=p.call(lib,previous,prior,replay,exact)[1];return telemetry(previous,prior,source,0 if stale else stage),command,previous,prior
def call(lib,t,c,previous,prior,expected=None,mutate=None):
 ids=[identity(lib,x)for x in(t,c,previous,prior)]if expected is None else expected;q=Req(C.sizeof(Req),113,1,1,0,0,44911,44912,44913,*ids,C.pointer(t),C.pointer(c),C.pointer(previous),C.pointer(prior));
 if mutate:mutate(q)
 out,s=Cert(),Summary();C.memset(C.byref(out),0xA5,C.sizeof(out));C.memset(C.byref(s),0x5A,C.sizeof(s));before=bytes(out),bytes(s);rc=lib.wm_ingest_actuation_telemetry_evidence(C.byref(q),C.byref(out),C.byref(s));return rc,out,s,before
def rejected(x):return x[0]!=0 and bytes(x[1])==x[3][0]and bytes(x[2])==x[3][1]
def main():
 lib=C.CDLL(str(DLL));lib.wm_ingest_actuation_telemetry_evidence.restype=C.c_uint32
 complete=[call(lib,*chain(lib,source=s))for s in(1,2,3)];sources_ok=all(x[0]==0 and x[1].complete and x[1].source==i+1 and x[1].source_preserved for i,x in enumerate(complete));partial=[call(lib,*chain(lib,stage=s))for s in range(4)];stale=call(lib,*chain(lib,stale=True));partial_ok=all(x[0]==0 and x[1].abstained and not x[1].complete for x in partial+[stale])
 t,c,previous,prior=chain(lib);bad=[call(lib,t,c,previous,prior,expected=[identity(lib,t)+1,identity(lib,c),identity(lib,previous),identity(lib,prior)])]
 def altered(field,delta=1):z=clone(t);setattr(z,field,getattr(z,field)+delta);return call(lib,z,c,previous,prior)
 bad += [altered("source",3),altered("candidate"),altered("embodiment"),altered("space"),altered("clock"),altered("count",-1),altered("transmitted_time",10)]
 for field in("axes","units","commanded"):
  z=clone(t);getattr(z,field)[0]+=1;bad.append(call(lib,z,c,previous,prior))
 z=clone(t);z.measured_values[0]=math.nan;bad.append(call(lib,z,c,previous,prior));z=clone(t);z.accepted_device=0;bad.append(call(lib,z,c,previous,prior));z=clone(t);z.accepted_time=z.transmitted_time-1;bad.append(call(lib,z,c,previous,prior));z=clone(t);z.axes[z.count]=99;bad.append(call(lib,z,c,previous,prior));malformed=clone(c);malformed.accepted=0;bad.append(call(lib,t,malformed,previous,prior));bad.append(call(lib,t,c,previous,prior,mutate=lambda q:setattr(q,"reserved0",1)));refusal=all(rejected(x)for x in bad)
 q=Req(C.sizeof(Req),113,1,1,0,0,1,2,3,*[identity(lib,x)for x in(t,c,previous,prior)],C.pointer(t),C.pointer(c),C.pointer(previous),C.pointer(prior));shared=C.create_string_buffer(max(C.sizeof(Cert),C.sizeof(Summary)));before=bytes(shared);alias=lib.wm_ingest_actuation_telemetry_evidence(C.byref(q),C.cast(shared,C.POINTER(Cert)),C.cast(shared,C.POINTER(Summary)));alias_ok=alias==7 and bytes(shared)==before
 good=complete[0];authority=not any((good[2].producer_authenticated,good[2].measurement_calibrated,good[2].controller,good[2].runtime,good[2].hardware,good[2].execution,good[2].policy,good[2].safety));deterministic=bytes(good[1])==bytes(call(lib,*chain(lib))[1]);metadata=json.loads((R/"build-round449/worldmodel-action-filter-metadata.json").read_text());suite=subprocess.run(["ctest","--test-dir",str(R/"build-round449"),"-C","Release","--output-on-failure"],capture_output=True,text=True);n=suite.stdout.count("   Passed")
 gates={"hardware_simulation_virtual_sources_preserved":sources_ok,"missing_or_partial_stages_abstain":partial_ok,"command_provenance_and_exact_channels_bound":good[1].command_identity==identity(lib,c)and good[1].previous_identity==identity(lib,previous)and good[1].prior_identity==identity(lib,prior),"hash_source_candidate_body_clock_stage_shape_axis_unit_value_nonfinite_malformed_alias_reject_atomically":refusal and alias_ok,"deterministic_receipt":deterministic,"producer_calibration_controller_policy_runtime_hardware_safety_execution_denied":authority,"package_metadata_abi113":metadata.get("package_version")=="1.13.0"and metadata.get("actuation_telemetry_evidence_abi_version")==113,"native_suite_116_of_116":suite.returncode==0 and n==116};report={"round":449,"result":"PASS"if all(gates.values())else"FAIL","gates":gates,"refusal_codes":[x[0]for x in bad],"truth_boundary":"reported telemetry stages are structurally consistent but producer authenticity and physical truth are not established","native_tests":f"{n}/116","execution_authorized":False,"project_complete":False};(R/"data/round-449-actuation-telemetry-evidence.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));return 0 if report["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
