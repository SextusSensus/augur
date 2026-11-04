"""Focused logical ABI134 multi-observation final-coverage verifier."""
import ctypes as C, importlib.util, json, math, pathlib, subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/"build-round470/Release/worldmodel_action_filter.dll";MA=32;MS=128
def load(n,f):
 s=importlib.util.spec_from_file_location(n,R/"experiments"/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
fmod=load("r469_for_470","469_final_partition_conformal_dynamics_audit_harness.py");Final=fmod.Cert;Timing=fmod.Timing
class Channel(C.Structure):
 _fields_=[("entity_id",C.c_uint64)]+[(z,C.c_uint32)for z in("entity_kind","quantity","component","unit","dynamics","reserved0","reserved1","reserved2")]+[(z,C.c_uint64)for z in("observation_count","contained_count","partial_count","disjoint_count","discrete_match_count","discrete_mismatch_count")]+[(z,C.c_double)for z in("absolute_error_sum","mean_absolute_error","empirical_containment")]
class Req(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","proposal","revision","count","reserved0","reserved1","reserved2")]+[(z,C.c_uint64)for z in("evidence","aggregation_id","provenance")]+[("expected_audits",C.c_uint64*MA),("expected_timings",C.c_uint64*MA),("audits",C.POINTER(Final)),("timings",C.POINTER(Timing))]
class Cert(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","accepted","status","complete","revision","count","channel_count","continuous_count","discrete_count","schema_match","timing_match","shared_calibration","observations_unique","nonreuse_verified","canonical_order","marginal_simultaneous_distinguished","finite_arithmetic","exchangeability_assumed","exchangeability_observed","exchangeability_proven","confidence_bound","future_coverage","shift_robustness","causal","model_adequacy","reserved")]+[(z,C.c_uint64)for z in("evidence","aggregation_id","provenance","calibration_identity","calibration_id","collection_identity","fitting_partition","calibration_partition","final_partition","embodiment","space","clock","seconds_numerator","ticks_denominator","horizon_numerator","horizon_denominator","continuous_observations","discrete_observations","contained_count","partial_count","disjoint_count","discrete_match_count","discrete_mismatch_count","marginal_numerator","marginal_denominator","simultaneous_count","simultaneous_observations","simultaneous_numerator","simultaneous_denominator")]+[(z,C.c_double)for z in("absolute_error_sum","mean_absolute_error","marginal_containment","simultaneous_containment")]+[("channels",Channel*MS)]
class Summary(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","status","accepted","complete","proposal","count","channel_count","continuous_count","discrete_count","exchangeability_assumed","exchangeability_observed","exchangeability_proven","confidence_bound","future_coverage","shift_robustness","causal","model_adequacy","controller","runtime","hardware","execution","policy","safety")]+[(z,C.c_uint64)for z in("aggregation_id","calibration_id","final_partition","marginal_numerator","marginal_denominator","simultaneous_numerator","simultaneous_denominator")]
def identity(lib,x):return fmod.identity(lib,x)
def clone(x):return type(x).from_buffer_copy(bytes(x))
def final_items(lib):
 cal,p,t,o,tim,w,calitems=fmod.fixtures(lib);items=[]
 for k,mode in enumerate(("mixed","contained","mostly_disjoint")):
  oo=clone(o);oo.evidence+=k*100;oo.binding_id+=k*100;oo.provenance+=k*100
  if mode!="mixed":
   for i,x in enumerate(cal.channels[:cal.channel_count]):
    y=oo.state_channels[i]
    if x.dynamics==2:y.nominal=y.lower=y.upper=x.inflated_nominal if mode=="contained" else 1-x.inflated_nominal
    elif mode=="contained":y.lower=x.inflated_lower;y.nominal=x.inflated_nominal;y.upper=x.inflated_upper
    elif i<5:y.lower=x.inflated_lower;y.nominal=x.inflated_nominal;y.upper=x.inflated_upper
    else:y.lower=x.inflated_upper+.1;y.nominal=x.inflated_upper+.2;y.upper=x.inflated_upper+.3
  tt=clone(tim);tt.evidence+=k*100;tt.timing_id+=k*100;tt.provenance+=k*100
  ww=clone(w);ww.evidence+=k*100;ww.witness_id+=k*100;ww.provenance+=k*100;ww.observation_identity=identity(lib,oo)
  a=fmod.invoke(lib,cal,p,t,oo,tt,ww,calitems)[1];items.append((a,tt))
 return sorted(items,key=lambda z:identity(lib,z[0]))
def invoke(lib,items,mutate=None):
 aa=(Final*len(items))(*(z[0] for z in items));tt=(Timing*len(items))(*(z[1] for z in items));q=Req();q.size,q.abi,q.proposal,q.revision,q.count=C.sizeof(Req),134,1,1,len(items);q.evidence,q.aggregation_id,q.provenance=47001,47002,47003
 for i,(a,t) in enumerate(items):q.expected_audits[i]=identity(lib,a);q.expected_timings[i]=identity(lib,t)
 q.audits,q.timings=aa,tt
 if mutate:mutate(q,aa,tt)
 out,s=Cert(),Summary();C.memset(C.byref(out),0xA5,C.sizeof(out));C.memset(C.byref(s),0x5A,C.sizeof(s));before=bytes(out),bytes(s);rc=lib.wm_aggregate_multi_observation_final_coverage(C.byref(q),C.byref(out),C.byref(s));return rc,out,s,before
def rejected(z):return z[0]!=0 and bytes(z[1])==z[3][0] and bytes(z[2])==z[3][1]
def resort(lib,items):return sorted(items,key=lambda z:identity(lib,z[0]))
def main():
 lib=C.CDLL(str(DLL));lib.wm_aggregate_multi_observation_final_coverage.restype=C.c_uint32;items=final_items(lib);good=invoke(lib,items);c,s=good[1],good[2]
 counts=good[0]==0 and (c.count,c.channel_count,c.continuous_count,c.discrete_count)==(3,18,17,1) and (c.contained_count,c.partial_count,c.disjoint_count)==(34,3,14) and (c.discrete_match_count,c.discrete_mismatch_count)==(1,2) and (c.continuous_observations,c.discrete_observations)==(51,3)
 fractions=(c.marginal_numerator,c.marginal_denominator,c.simultaneous_count,c.simultaneous_observations,c.simultaneous_numerator,c.simultaneous_denominator)==(2,3,1,3,1,3) and abs(c.marginal_containment-2/3)<1e-12 and abs(c.simultaneous_containment-1/3)<1e-12 and c.marginal_simultaneous_distinguished==1
 expected_sum=sum(x.absolute_error for a,_ in items for x in a.channels[:a.channel_count] if x.dynamics==1);errors=abs(c.absolute_error_sum-expected_sum)<1e-12 and abs(c.mean_absolute_error-expected_sum/51)<1e-12 and all(z.observation_count==3 and (z.dynamics==2 or abs(z.mean_absolute_error-z.absolute_error_sum/3)<1e-12) for z in c.channels[:c.channel_count])
 a0,t0=items[0];lineage=c.schema_match==c.timing_match==c.shared_calibration==c.observations_unique==c.nonreuse_verified==c.canonical_order==c.finite_arithmetic==1 and c.calibration_identity==a0.calibration_identity and c.collection_identity==a0.collection_identity and (c.fitting_partition,c.calibration_partition,c.final_partition)==(46605,46606,46807) and (c.embodiment,c.space,c.clock)==(a0.embodiment,a0.space,a0.clock) and (c.seconds_numerator,c.ticks_denominator,c.horizon_numerator,c.horizon_denominator)==(1,10,1,2)
 bad=[invoke(lib,items,lambda q,a,t:setattr(q,"reserved0",1)),invoke(lib,items,lambda q,a,t:q.expected_audits.__setitem__(0,q.expected_audits[0]+1)),invoke(lib,items,lambda q,a,t:q.expected_timings.__setitem__(0,q.expected_timings[0]+1)),invoke(lib,items,lambda q,a,t:q.expected_audits.__setitem__(q.count,99)),invoke(lib,list(reversed(items)))]
 dup=[(clone(a),clone(t)) for a,t in items];dup[1]=(clone(dup[0][0]),clone(dup[1][1]));dup[1][0].audit_id+=99;bad.append(invoke(lib,resort(lib,dup)))
 dupobs=[(clone(a),clone(t)) for a,t in items];dupobs[1][0].observation_identity=dupobs[0][0].observation_identity;bad.append(invoke(lib,resort(lib,dupobs)))
 for target,field in (("audit","calibration_identity"),("audit","collection_identity"),("audit","fitting_partition"),("audit","final_partition"),("audit","embodiment"),("audit","space"),("audit","clock"),("audit","horizon_numerator"),("channel","unit"),("channel","relation"),("timing","seconds_numerator"),("timing","prediction_identity")):
  z=[(clone(a),clone(t)) for a,t in items]
  obj=z[0][0].channels[0] if target=="channel" else z[0][0] if target=="audit" else z[0][1];setattr(obj,field,getattr(obj,field)+1);bad.append(invoke(lib,resort(lib,z)))
 malformed=[(clone(a),clone(t)) for a,t in items];malformed[0][0].contained_count+=1;bad.append(invoke(lib,resort(lib,malformed)));nan=[(clone(a),clone(t)) for a,t in items];nan[0][0].channels[0].absolute_error=math.nan;bad.append(invoke(lib,resort(lib,nan)));tail=[(clone(a),clone(t)) for a,t in items];tail[0][0].channels[tail[0][0].channel_count].entity_id=99;bad.append(invoke(lib,resort(lib,tail)));refusal=all(rejected(z)for z in bad)
 aa=(Final*3)(*(z[0] for z in items));tt=(Timing*3)(*(z[1] for z in items));q=Req();q.size,q.abi,q.proposal,q.revision,q.count=C.sizeof(Req),134,1,1,3;q.evidence,q.aggregation_id,q.provenance=1,2,3
 for i in range(3):q.expected_audits[i]=identity(lib,aa[i]);q.expected_timings[i]=identity(lib,tt[i])
 q.audits,q.timings=aa,tt;shared=C.create_string_buffer(max(C.sizeof(Cert),C.sizeof(Summary)));before=bytes(shared);alias=lib.wm_aggregate_multi_observation_final_coverage(C.byref(q),C.cast(shared,C.POINTER(Cert)),C.cast(shared,C.POINTER(Summary)));alias_ok=alias==7 and bytes(shared)==before
 authority=s.exchangeability_assumed==1 and not any((s.exchangeability_observed,s.exchangeability_proven,s.confidence_bound,s.future_coverage,s.shift_robustness,s.causal,s.model_adequacy,s.controller,s.runtime,s.hardware,s.execution,s.policy,s.safety));deterministic=bytes(c)==bytes(invoke(lib,items)[1]);metadata=json.loads((R/"build-round470/worldmodel-action-filter-metadata.json").read_text());suite=subprocess.run(["ctest","--test-dir",str(R/"build-round470"),"-C","Release","--output-on-failure"],capture_output=True,text=True);n=suite.stdout.count("   Passed")
 gates={"three_unique_final_audits_aggregate_exact_complete_relation_counts":counts,"marginal_two_thirds_and_simultaneous_one_third_fractions_distinguished":fractions,"finite_per_channel_and_overall_nominal_error_summaries_exact":errors,"shared_calibration_collection_partition_schema_body_space_clock_scale_and_horizon_lineage_preserved":bool(lineage),"duplicates_mixed_lineage_crossed_schema_timing_malformed_nonfinite_tail_reserved_and_alias_inputs_reject_atomically":refusal and alias_ok,"exchangeability_confidence_future_coverage_shift_robustness_causality_adequacy_controller_policy_runtime_hardware_safety_execution_denied":authority,"canonical_aggregation_is_deterministic":deterministic,"package_metadata_abi134":metadata.get("package_version")=="1.34.0"and metadata.get("multi_observation_final_coverage_audit_abi_version")==134,"native_suite_137_of_137":suite.returncode==0 and n==137}
 report={"round":470,"result":"PASS"if all(gates.values())else"FAIL","gates":gates,"final_observations":3,"marginal_containment":"34/51 = 2/3","simultaneous_containment":"1/3","relation_counts":{"contained":c.contained_count,"partial_overlap":c.partial_count,"disjoint":c.disjoint_count,"discrete_match":c.discrete_match_count,"discrete_mismatch":c.discrete_mismatch_count},"refusal_codes":[z[0]for z in bad],"claim_boundary":"finite final-set marginal and simultaneous frequencies are exact; exchangeability, confidence, future coverage, shift robustness, causal validity, model adequacy, safety, and execution remain unproven","native_tests":f"{n}/137","execution_authorized":False,"project_complete":False};(R/"data/round-470-multi-observation-final-coverage-audit.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));return 0 if report["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
