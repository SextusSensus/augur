"""Focused logical ABI130 held-out interval-prediction audit verifier."""
import ctypes as C, importlib.util, json, math, pathlib, subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/"build-round466/Release/worldmodel_action_filter.dll";MS=128
def load(n,f):
 s=importlib.util.spec_from_file_location(n,R/"experiments"/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
pmod=load("r465_for_466","465_interval_dynamics_baseline_harness.py");Prediction=pmod.Cert;Transition=pmod.Transition;bmod=pmod.tmod.bmod;Observation=bmod.Cert
class Timing(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","proposal","revision","disjoint","reserved0","reserved1","reserved2")]+[(z,C.c_uint64)for z in("evidence","timing_id","provenance","dataset","training_partition","evaluation_partition","training_transition_identity","clock","anchor_tick","observation_tick","seconds_numerator","ticks_denominator","elapsed_numerator","elapsed_denominator")]
class Channel(C.Structure):
 _fields_=[("entity_id",C.c_uint64)]+[(z,C.c_uint32)for z in("entity_kind","quantity","component","unit","dynamics","relation","reserved0","reserved1")]+[(z,C.c_double)for z in("predicted_nominal","predicted_lower","predicted_upper","observed_nominal","observed_lower","observed_upper","signed_error","absolute_error")]
class Req(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","proposal","revision","reserved0","reserved1","reserved2","reserved3")]+[(z,C.c_uint64)for z in("evidence","audit_id","provenance","expected_prediction","expected_transition","expected_observation","expected_timing")]+[("prediction",C.POINTER(Prediction)),("transition",C.POINTER(Transition)),("observation",C.POINTER(Observation)),("timing",C.POINTER(Timing))]
class Cert(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","accepted","status","complete","revision","channel_count","continuous_count","discrete_count","contained_count","partial_count","disjoint_count","discrete_match_count","discrete_mismatch_count","schema_match","timing_match","disjoint_evaluation","iid","future_coverage","calibrated","causal","model_adequacy","reserved")]+[(z,C.c_uint64)for z in("evidence","audit_id","provenance","prediction_identity","prediction_id","transition_identity","transition_id","observation_identity","observation_id","timing_identity","timing_id","dataset","training_partition","evaluation_partition","candidate","embodiment","space","clock","anchor_tick","observation_tick","horizon_numerator","horizon_denominator","containment_numerator","containment_denominator")]+[("channels",Channel*MS)]
class Summary(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","status","accepted","complete","proposal","channel_count","continuous_count","discrete_count","contained_count","partial_count","disjoint_count","discrete_match_count","discrete_mismatch_count","iid","future_coverage","calibrated","causal","model_adequacy","controller","runtime","hardware","execution","policy","safety")]+[(z,C.c_uint64)for z in("audit_id","candidate","dataset","evaluation_partition","containment_numerator","containment_denominator")]
def identity(lib,x):return pmod.identity(lib,x)
def clone(x):return type(x).from_buffer_copy(bytes(x))
def timing(lib,t,n=1,d=10,ticks=5):return Timing(C.sizeof(Timing),130,1,1,1,0,0,0,46601,46602,46603,46604,46605,46606,identity(lib,t),t.clock,t.after_tick,t.after_tick+ticks,n,d,1,2)
def call(lib,p,t,o,e,expected=None,mutate=None):
 ids=(identity(lib,p),identity(lib,t),identity(lib,o),identity(lib,e))if expected is None else expected
 q=Req(C.sizeof(Req),130,1,1,0,0,0,0,46611,46612,46613,*ids,C.pointer(p),C.pointer(t),C.pointer(o),C.pointer(e))
 if mutate:mutate(q)
 out,s=Cert(),Summary();C.memset(C.byref(out),0xA5,C.sizeof(out));C.memset(C.byref(s),0x5A,C.sizeof(s));before=bytes(out),bytes(s);rc=lib.wm_audit_held_out_dynamics_prediction(C.byref(q),C.byref(out),C.byref(s));return rc,out,s,before
def rejected(z):return z[0]!=0 and bytes(z[1])==z[3][0] and bytes(z[2])==z[3][1]
def observation(lib,p,t,discrete_match=True):
 base,_=bmod.fmod.parents(lib);fresh=bmod.fmod.call(lib,base,bmod.fmod.observation(base,15),bmod.fmod.policy(2,1))[1];snap=bmod.full_snapshot(fresh)
 for i,x in enumerate(p.channels[:p.state_count]):
  y=snap.channels[i]
  if x.dynamics_kind==2:
   y.nominal=y.lower=y.upper=x.predicted_nominal if discrete_match else 1-x.predicted_nominal
  elif i<10:
   w=(x.predicted_upper-x.predicted_lower)/4;y.lower=x.predicted_lower+w;y.upper=x.predicted_upper-w;y.nominal=(y.lower+y.upper)/2
  elif i<14:
   y.lower=x.predicted_upper-.01;y.nominal=x.predicted_upper;y.upper=x.predicted_upper+.01
  else:
   y.lower=x.predicted_upper+.1;y.nominal=x.predicted_upper+.2;y.upper=x.predicted_upper+.3
 return bmod.call(lib,fresh,snap)[1]
def main():
 lib=C.CDLL(str(DLL));lib.wm_audit_held_out_dynamics_prediction.restype=C.c_uint32;t,_=pmod.transitions(lib);h=pmod.horizon(1,2);p=pmod.call(lib,t,h)[1];o=observation(lib,p,t);e=timing(lib,t);good=call(lib,p,t,o,e);c,s=good[1],good[2]
 relations=(c.contained_count,c.partial_count,c.disjoint_count,c.discrete_match_count,c.discrete_mismatch_count)==(10,4,3,1,0) and (c.containment_numerator,c.containment_denominator)==(10,17)
 errors=all(abs(x.signed_error-(x.observed_nominal-x.predicted_nominal))<1e-12 and abs(x.absolute_error-abs(x.signed_error))<1e-12 for x in c.channels[:c.continuous_count])
 lineage=good[0]==0 and c.schema_match==c.timing_match==c.disjoint_evaluation==1 and c.prediction_identity==identity(lib,p) and c.transition_identity==identity(lib,t) and c.observation_identity==identity(lib,o) and c.timing_identity==identity(lib,e) and (c.anchor_tick,c.observation_tick)==(t.after_tick,t.after_tick+5) and (c.horizon_numerator,c.horizon_denominator)==(1,2) and c.training_partition!=c.evaluation_partition
 mismatch=call(lib,p,t,observation(lib,p,t,False),e)[1];discrete=mismatch.discrete_mismatch_count==1 and mismatch.discrete_match_count==0
 ids=(identity(lib,p),identity(lib,t),identity(lib,o),identity(lib,e));bad=[call(lib,p,t,o,e,expected=(ids[0]+1,*ids[1:])),call(lib,p,t,o,e,expected=(ids[0],ids[1]+1,*ids[2:])),call(lib,p,t,o,e,expected=(*ids[:2],ids[2]+1,ids[3])),call(lib,p,t,o,e,expected=(*ids[:3],ids[3]+1)),call(lib,p,t,o,e,mutate=lambda x:setattr(x,"reserved0",1))]
 for field,value in (("disjoint",0),("evaluation_partition",e.training_partition),("training_transition_identity",e.training_transition_identity+1),("clock",e.clock+1),("anchor_tick",e.anchor_tick+1),("observation_tick",e.observation_tick+1),("elapsed_numerator",2),("seconds_numerator",2)):
  z=clone(e);setattr(z,field,value);bad.append(call(lib,p,t,o,z))
 for original,field in ((p,"transition_identity"),(p,"state_count"),(p,"reserved"),(t,"after_tick"),(t,"status"),(o,"clock"),(o,"tick"),(o,"state_count"),(o,"reserved")):
  z=clone(original);setattr(z,field,getattr(z,field)+1);bad.append(call(lib,z,t,o,e)if isinstance(z,Prediction)else call(lib,p,z,o,e)if isinstance(z,Transition)else call(lib,p,t,z,e))
 nan=clone(o);nan.state_channels[0].nominal=math.nan;bad.append(call(lib,p,t,nan,e));tail=clone(o);tail.state_channels[tail.state_count].entity_id=99;bad.append(call(lib,p,t,tail,e));refusal=all(rejected(z)for z in bad)
 q=Req(C.sizeof(Req),130,1,1,0,0,0,0,1,2,3,*ids,C.pointer(p),C.pointer(t),C.pointer(o),C.pointer(e));shared=C.create_string_buffer(max(C.sizeof(Cert),C.sizeof(Summary)));before=bytes(shared);alias=lib.wm_audit_held_out_dynamics_prediction(C.byref(q),C.cast(shared,C.POINTER(Cert)),C.cast(shared,C.POINTER(Summary)));alias_ok=alias==7 and bytes(shared)==before
 authority=not any((s.iid,s.future_coverage,s.calibrated,s.causal,s.model_adequacy,s.controller,s.runtime,s.hardware,s.execution,s.policy,s.safety));deterministic=bytes(c)==bytes(call(lib,p,t,o,e)[1]);metadata=json.loads((R/"build-round466/worldmodel-action-filter-metadata.json").read_text());suite=subprocess.run(["ctest","--test-dir",str(R/"build-round466"),"-C","Release","--output-on-failure"],capture_output=True,text=True);n=suite.stdout.count("   Passed")
 gates={"held_out_contained_partial_disjoint_and_discrete_relations_exact":relations,"continuous_signed_and_absolute_nominal_errors_exact":errors,"prediction_transition_observation_schema_clock_exact_timing_and_disjoint_partitions_bound":lineage,"discrete_mismatch_reported_without_fabricated_continuous_error":discrete,"crossed_tampered_noncanonical_nonfinite_tail_reserved_and_alias_inputs_reject_atomically":refusal and alias_ok,"iid_future_coverage_calibration_causality_adequacy_controller_policy_runtime_hardware_safety_execution_denied":authority,"deterministic_audit":deterministic,"package_metadata_abi130":metadata.get("package_version")=="1.30.0"and metadata.get("held_out_dynamics_prediction_audit_abi_version")==130,"native_suite_133_of_133":suite.returncode==0 and n==133}
 report={"round":466,"result":"PASS"if all(gates.values())else"FAIL","gates":gates,"relation_counts":{"contained":c.contained_count,"partial_overlap":c.partial_count,"disjoint":c.disjoint_count,"discrete_match":c.discrete_match_count},"containment_fraction":"10/17","refusal_codes":[z[0]for z in bad],"claim_boundary":"one exactly timed, declared-disjoint held-out snapshot audits one local interval prediction; IID sampling, future coverage, calibration, causal identification, model adequacy, safety, and execution remain unproven","native_tests":f"{n}/133","execution_authorized":False,"project_complete":False};(R/"data/round-466-held-out-dynamics-prediction-audit.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));return 0 if report["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
