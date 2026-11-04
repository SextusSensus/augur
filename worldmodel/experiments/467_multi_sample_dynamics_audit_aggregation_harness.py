"""Focused logical ABI131 finite multi-sample dynamics-audit verifier."""
import ctypes as C, importlib.util, json, math, pathlib, subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/"build-round467/Release/worldmodel_action_filter.dll";MAX_A=32;MAX_S=128
def load(n,f):
 s=importlib.util.spec_from_file_location(n,R/"experiments"/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
qmod=load("r466_for_467","466_held_out_dynamics_prediction_audit_harness.py");Audit=qmod.Cert;Timing=qmod.Timing
class Channel(C.Structure):
 _fields_=[("entity_id",C.c_uint64)]+[(z,C.c_uint32)for z in("entity_kind","quantity","component","unit","dynamics","reserved0","reserved1","reserved2")]+[(z,C.c_uint64)for z in("observation_count","contained_count","partial_count","disjoint_count","discrete_match_count","discrete_mismatch_count")]+[(z,C.c_double)for z in("absolute_error_sum","mean_absolute_error","empirical_containment")]
class Req(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","proposal","revision","audit_count","reserved0","reserved1","reserved2")]+[(z,C.c_uint64)for z in("evidence","aggregation_id","provenance")]+[("expected_audits",C.c_uint64*MAX_A),("expected_timings",C.c_uint64*MAX_A),("audits",C.POINTER(Audit)),("timings",C.POINTER(Timing))]
class Cert(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","accepted","status","complete","revision","audit_count","channel_count","continuous_count","discrete_count","schema_match","exact_timing_match","disjoint_evaluation","duplicate_free","canonical_order","micro_macro_distinguished","finite_arithmetic","iid","exchangeability","confidence","future_coverage","calibrated","causal","model_adequacy","reserved")]+[(z,C.c_uint64)for z in("evidence","aggregation_id","provenance","dataset","evaluation_partition","embodiment","space","clock","seconds_numerator","ticks_denominator","horizon_numerator","horizon_denominator","continuous_observations","discrete_observations","contained_count","partial_count","disjoint_count","discrete_match_count","discrete_mismatch_count","containment_numerator","containment_denominator")]+[(z,C.c_double)for z in("absolute_error_sum","micro_mae","macro_mae","micro_containment","macro_containment")]+[("channels",Channel*MAX_S)]
class Summary(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","status","accepted","complete","proposal","audit_count","channel_count","continuous_count","discrete_count","iid","exchangeability","confidence","future_coverage","calibrated","causal","model_adequacy","controller","runtime","hardware","execution","policy","safety")]+[(z,C.c_uint64)for z in("aggregation_id","dataset","evaluation_partition","continuous_observations","containment_numerator","containment_denominator")]+[(z,C.c_double)for z in("micro_mae","macro_mae")]
def identity(lib,x):return qmod.identity(lib,x)
def clone(x):return type(x).from_buffer_copy(bytes(x))
def make_observation(lib,p,mode,discrete_match=True):
 bmod=qmod.bmod;base,_=bmod.fmod.parents(lib);fresh=bmod.fmod.call(lib,base,bmod.fmod.observation(base,15),bmod.fmod.policy(2,1))[1];snap=bmod.full_snapshot(fresh)
 for i,x in enumerate(p.channels[:p.state_count]):
  y=snap.channels[i]
  if x.dynamics_kind==2:y.nominal=y.lower=y.upper=x.predicted_nominal if discrete_match else 1-x.predicted_nominal
  elif mode=="contained":y.lower=x.predicted_lower;y.upper=x.predicted_upper;y.nominal=x.predicted_nominal
  elif mode=="disjoint":y.lower=x.predicted_upper+.1;y.nominal=x.predicted_upper+.2;y.upper=x.predicted_upper+.3
  elif i<10:y.lower=x.predicted_lower+(x.predicted_upper-x.predicted_lower)/4;y.upper=x.predicted_upper-(x.predicted_upper-x.predicted_lower)/4;y.nominal=(y.lower+y.upper)/2
  elif i<14:y.lower=x.predicted_upper-.01;y.nominal=x.predicted_upper;y.upper=x.predicted_upper+.01
  else:y.lower=x.predicted_upper+.1;y.nominal=x.predicted_upper+.2;y.upper=x.predicted_upper+.3
 return bmod.call(lib,fresh,snap)[1]
def fixtures(lib):
 t,_=qmod.pmod.transitions(lib);p=qmod.pmod.call(lib,t,qmod.pmod.horizon(1,2))[1];items=[]
 for k,(mode,match) in enumerate((("mixed",True),("contained",True),("disjoint",False))):
  o=make_observation(lib,p,mode,match);e=qmod.timing(lib,t);e.evidence+=k*10;e.timing_id+=k*10;e.provenance+=k*10;a=qmod.call(lib,p,t,o,e)[1];items.append((a,e))
 return sorted(items,key=lambda z:identity(lib,z[0]))
def invoke(lib,items,mutate=None):
 aa=(Audit*len(items))(*(z[0] for z in items));tt=(Timing*len(items))(*(z[1] for z in items));q=Req();q.size,q.abi,q.proposal,q.revision,q.audit_count=C.sizeof(Req),131,1,1,len(items);q.evidence,q.aggregation_id,q.provenance=46701,46702,46703
 for i,(a,t) in enumerate(items):q.expected_audits[i]=identity(lib,a);q.expected_timings[i]=identity(lib,t)
 q.audits,q.timings=aa,tt
 if mutate:mutate(q,aa,tt)
 out,s=Cert(),Summary();C.memset(C.byref(out),0xA5,C.sizeof(out));C.memset(C.byref(s),0x5A,C.sizeof(s));before=bytes(out),bytes(s);rc=lib.wm_aggregate_multi_sample_dynamics_audits(C.byref(q),C.byref(out),C.byref(s));return rc,out,s,before
def rejected(z):return z[0]!=0 and bytes(z[1])==z[3][0] and bytes(z[2])==z[3][1]
def resort(lib,items):return sorted(items,key=lambda z:identity(lib,z[0]))
def main():
 lib=C.CDLL(str(DLL));lib.wm_aggregate_multi_sample_dynamics_audits.restype=C.c_uint32;items=fixtures(lib);good=invoke(lib,items);c,s=good[1],good[2]
 counts=good[0]==0 and (c.audit_count,c.channel_count,c.continuous_count,c.discrete_count)==(3,18,17,1) and (c.contained_count,c.partial_count,c.disjoint_count)==(27,4,20) and (c.discrete_match_count,c.discrete_mismatch_count)==(2,1) and (c.containment_numerator,c.containment_denominator)==(9,17) and (c.continuous_observations,c.discrete_observations)==(51,3)
 expected_sum=sum(x.absolute_error for a,_ in items for x in a.channels[:a.channel_count] if x.dynamics==1);micro=expected_sum/51;macro=sum(sum(x.absolute_error for x in a.channels[:a.channel_count] if x.dynamics==1)/17 for a,_ in items)/3
 errors=abs(c.absolute_error_sum-expected_sum)<1e-12 and abs(c.micro_mae-micro)<1e-12 and abs(c.macro_mae-macro)<1e-12 and abs(c.micro_containment-9/17)<1e-12 and abs(c.macro_containment-9/17)<1e-12 and c.micro_macro_distinguished==1
 per_channel=all(z.observation_count==3 and (z.dynamics==2 or abs(z.mean_absolute_error-z.absolute_error_sum/3)<1e-12) for z in c.channels[:c.channel_count])
 lineage=c.schema_match==c.exact_timing_match==c.disjoint_evaluation==c.duplicate_free==c.canonical_order==c.finite_arithmetic==1 and (c.dataset,c.evaluation_partition,c.clock,c.seconds_numerator,c.ticks_denominator,c.horizon_numerator,c.horizon_denominator)==(46604,46606,items[0][1].clock,1,10,1,2)
 bad=[]
 bad.append(invoke(lib,items,lambda q,a,t:setattr(q,"reserved0",1)));bad.append(invoke(lib,items,lambda q,a,t:q.expected_audits.__setitem__(0,q.expected_audits[0]+1)));bad.append(invoke(lib,items,lambda q,a,t:q.expected_timings.__setitem__(0,q.expected_timings[0]+1)));bad.append(invoke(lib,items,lambda q,a,t:q.expected_audits.__setitem__(q.audit_count,99)));bad.append(invoke(lib,list(reversed(items))))
 dup=[(clone(a),clone(t)) for a,t in items];dup[1]=(clone(dup[0][0]),clone(dup[1][1]));dup[1][0].audit_id+=100;dup=resort(lib,dup);bad.append(invoke(lib,dup))
 reused=[(clone(a),clone(t)) for a,t in items];reused[0][0].observation_identity=reused[0][0].transition_identity;reused=resort(lib,reused);bad.append(invoke(lib,reused))
 for target,field in (("audit","dataset"),("audit","embodiment"),("audit","space"),("audit","clock"),("audit","horizon_numerator"),("channel","unit"),("channel","entity_id"),("timing","seconds_numerator")):
  z=[(clone(a),clone(t)) for a,t in items]
  if target=="audit":setattr(z[0][0],field,getattr(z[0][0],field)+1)
  elif target=="channel":setattr(z[0][0].channels[0],field,getattr(z[0][0].channels[0],field)+1)
  else:setattr(z[0][1],field,getattr(z[0][1],field)+1)
  bad.append(invoke(lib,resort(lib,z)))
 malformed=[(clone(a),clone(t)) for a,t in items];malformed[0][0].contained_count+=1;bad.append(invoke(lib,resort(lib,malformed)));nonfinite=[(clone(a),clone(t)) for a,t in items];nonfinite[0][0].channels[0].absolute_error=math.nan;bad.append(invoke(lib,resort(lib,nonfinite)));tail=[(clone(a),clone(t)) for a,t in items];tail[0][0].channels[tail[0][0].channel_count].entity_id=99;bad.append(invoke(lib,resort(lib,tail)));refusal=all(rejected(z) for z in bad)
 aa=(Audit*3)(*(z[0] for z in items));tt=(Timing*3)(*(z[1] for z in items));q=Req();q.size,q.abi,q.proposal,q.revision,q.audit_count=C.sizeof(Req),131,1,1,3;q.evidence,q.aggregation_id,q.provenance=1,2,3
 for i in range(3):q.expected_audits[i]=identity(lib,aa[i]);q.expected_timings[i]=identity(lib,tt[i])
 q.audits,q.timings=aa,tt;shared=C.create_string_buffer(max(C.sizeof(Cert),C.sizeof(Summary)));before=bytes(shared);alias=lib.wm_aggregate_multi_sample_dynamics_audits(C.byref(q),C.cast(shared,C.POINTER(Cert)),C.cast(shared,C.POINTER(Summary)));alias_ok=alias==7 and bytes(shared)==before
 authority=not any((s.iid,s.exchangeability,s.confidence,s.future_coverage,s.calibrated,s.causal,s.model_adequacy,s.controller,s.runtime,s.hardware,s.execution,s.policy,s.safety));deterministic=bytes(c)==bytes(invoke(lib,items)[1]);metadata=json.loads((R/"build-round467/worldmodel-action-filter-metadata.json").read_text());suite=subprocess.run(["ctest","--test-dir",str(R/"build-round467"),"-C","Release","--output-on-failure"],capture_output=True,text=True);n=suite.stdout.count("   Passed")
 gates={"three_audits_aggregate_exact_complete_relation_counts":counts,"micro_macro_error_and_empirical_containment_are_separately_reported":errors,"per_channel_counts_and_mean_absolute_errors_preserved":per_channel,"dataset_partition_schema_body_space_clock_scale_and_horizon_lineage_match":lineage,"duplicate_reuse_crossed_mixed_noncanonical_nonfinite_tail_reserved_and_alias_inputs_reject_atomically":refusal and alias_ok,"iid_exchangeability_confidence_future_coverage_calibration_causality_adequacy_controller_policy_runtime_hardware_safety_execution_denied":authority,"canonical_aggregation_is_deterministic":deterministic,"package_metadata_abi131":metadata.get("package_version")=="1.31.0"and metadata.get("multi_sample_dynamics_audit_abi_version")==131,"native_suite_134_of_134":suite.returncode==0 and n==134}
 report={"round":467,"result":"PASS"if all(gates.values())else"FAIL","gates":gates,"audit_count":3,"continuous_observations":51,"relation_counts":{"contained":c.contained_count,"partial_overlap":c.partial_count,"disjoint":c.disjoint_count,"discrete_match":c.discrete_match_count,"discrete_mismatch":c.discrete_mismatch_count},"empirical_containment":"9/17","refusal_codes":[z[0]for z in bad],"claim_boundary":"a finite canonical collection is summarized exactly; IID sampling, exchangeability, confidence, future coverage, calibration, causal identification, model adequacy, safety, and execution remain unproven","native_tests":f"{n}/134","execution_authorized":False,"project_complete":False};(R/"data/round-467-multi-sample-dynamics-audit-aggregation.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));return 0 if report["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
