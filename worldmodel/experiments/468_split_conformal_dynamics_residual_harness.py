"""Focused logical ABI132 split-conformal dynamics residual verifier."""
import ctypes as C, importlib.util, json, math, pathlib, subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/"build-round468/Release/worldmodel_action_filter.dll";MA=32;MS=128
def load(n,f):
 s=importlib.util.spec_from_file_location(n,R/"experiments"/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
amod=load("r467_for_468","467_multi_sample_dynamics_audit_aggregation_harness.py");qmod=amod.qmod;Prediction=qmod.Prediction;Audit=qmod.Cert;Timing=qmod.Timing
class Policy(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","proposal","revision","exchangeability_assumed","reserved0","reserved1","reserved2")]+[(z,C.c_uint64)for z in("evidence","policy_id","provenance","fitting_partition","calibration_partition","final_partition","alpha_numerator","alpha_denominator")]
class Channel(C.Structure):
 _fields_=[("entity_id",C.c_uint64)]+[(z,C.c_uint32)for z in("entity_kind","quantity","component","unit","dynamics","radius_applicable","sample_count","rank","calibration_contained","reserved0","reserved1","reserved2")]+[(z,C.c_double)for z in("radius","original_nominal","original_lower","original_upper","inflated_nominal","inflated_lower","inflated_upper")]
class Req(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","proposal","revision","count","reserved0","reserved1","reserved2")]+[(z,C.c_uint64)for z in("evidence","calibration_id","provenance","expected_prediction","expected_policy")]+[("expected_audits",C.c_uint64*MA),("expected_timings",C.c_uint64*MA),("prediction",C.POINTER(Prediction)),("policy",C.POINTER(Policy)),("audits",C.POINTER(Audit)),("timings",C.POINTER(Timing))]
class Cert(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","accepted","status","complete","revision","count","channel_count","continuous_count","discrete_count","schema_match","timing_match","partition_isolation","duplicate_free","canonical_order","rank_math","directed_rounding","discrete_preserved","exchangeability_assumed","exchangeability_observed","exchangeability_proven","future_coverage","simultaneous_coverage","causal","model_adequacy","reserved")]+[(z,C.c_uint64)for z in("evidence","calibration_id","provenance","prediction_identity","prediction_id","policy_identity","policy_id","audit_collection_identity","timing_collection_identity","fitting_partition","calibration_partition","final_partition","embodiment","space","clock","seconds_numerator","ticks_denominator","horizon_numerator","horizon_denominator","alpha_numerator","alpha_denominator","rank")]+[("channels",Channel*MS)]
class Summary(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","status","accepted","complete","proposal","count","channel_count","continuous_count","discrete_count","exchangeability_assumed","exchangeability_observed","exchangeability_proven","future_coverage","simultaneous_coverage","causal","model_adequacy","controller","runtime","hardware","execution","policy","safety")]+[(z,C.c_uint64)for z in("calibration_id","prediction_id","fitting_partition","calibration_partition","final_partition","alpha_numerator","alpha_denominator","rank")]
def identity(lib,x):return qmod.identity(lib,x)
def clone(x):return type(x).from_buffer_copy(bytes(x))
def policy(an=1,ad=4):return Policy(C.sizeof(Policy),132,1,1,1,0,0,0,46801,46802,46803,46605,46606,46807,an,ad)
def fixtures(lib):
 items=amod.fixtures(lib);t,_=qmod.pmod.transitions(lib);p=qmod.pmod.call(lib,t,qmod.pmod.horizon(1,2))[1];return p,items
def invoke(lib,p,pol,items,mutate=None):
 aa=(Audit*len(items))(*(z[0] for z in items));tt=(Timing*len(items))(*(z[1] for z in items));q=Req();q.size,q.abi,q.proposal,q.revision,q.count=C.sizeof(Req),132,1,1,len(items);q.evidence,q.calibration_id,q.provenance=46811,46812,46813;q.expected_prediction=identity(lib,p);q.expected_policy=identity(lib,pol)
 for i,(a,t) in enumerate(items):q.expected_audits[i]=identity(lib,a);q.expected_timings[i]=identity(lib,t)
 q.prediction,q.policy,q.audits,q.timings=C.pointer(p),C.pointer(pol),aa,tt
 if mutate:mutate(q,aa,tt)
 out,s=Cert(),Summary();C.memset(C.byref(out),0xA5,C.sizeof(out));C.memset(C.byref(s),0x5A,C.sizeof(s));before=bytes(out),bytes(s);rc=lib.wm_calibrate_split_conformal_dynamics_residual(C.byref(q),C.byref(out),C.byref(s));return rc,out,s,before
def rejected(z):return z[0]!=0 and bytes(z[1])==z[3][0] and bytes(z[2])==z[3][1]
def resort(lib,items):return sorted(items,key=lambda z:identity(lib,z[0]))
def main():
 lib=C.CDLL(str(DLL));lib.wm_calibrate_split_conformal_dynamics_residual.restype=C.c_uint32;p,items=fixtures(lib);pol=policy();good=invoke(lib,p,pol,items);c,s=good[1],good[2]
 rank=good[0]==0 and c.rank==3 and (c.alpha_numerator,c.alpha_denominator)==(1,4) and c.rank_math==1 and c.count==3
 residuals=[]
 for i,x in enumerate(p.channels[:p.state_count]):
  if x.dynamics_kind==1:
   scores=sorted(max(0,a.channels[i].predicted_lower-a.channels[i].observed_lower,a.channels[i].observed_upper-a.channels[i].predicted_upper) for a,_ in items);residuals.append(abs(c.channels[i].radius-scores[2])<1e-12 and c.channels[i].calibration_contained>=3)
 radii=all(residuals) and len(residuals)==17
 outward=all(z.inflated_lower<z.original_lower-z.radius or z.inflated_lower==math.nextafter(z.original_lower-z.radius,-math.inf) for z in c.channels[:c.continuous_count]) and all(z.inflated_upper==math.nextafter(z.original_upper+z.radius,math.inf) and z.inflated_nominal==z.original_nominal for z in c.channels[:c.continuous_count]) and c.directed_rounding==1
 d=[z for z in c.channels[:c.channel_count] if z.dynamics==2][0];discrete=d.radius_applicable==0 and d.sample_count==d.rank==d.calibration_contained==0 and d.radius==0 and (d.inflated_nominal,d.inflated_lower,d.inflated_upper)==(d.original_nominal,d.original_lower,d.original_upper) and c.discrete_preserved==1
 lineage=bool(c.schema_match==c.timing_match==c.partition_isolation==c.duplicate_free==c.canonical_order==1 and (c.fitting_partition,c.calibration_partition,c.final_partition)==(46605,46606,46807) and (c.embodiment,c.space,c.clock)==(p.embodiment,p.space,p.clock) and (c.seconds_numerator,c.ticks_denominator,c.horizon_numerator,c.horizon_denominator)==(1,10,1,2) and c.prediction_identity==identity(lib,p) and c.policy_identity==identity(lib,pol) and c.audit_collection_identity and c.timing_collection_identity)
 bad=[invoke(lib,p,pol,items,lambda q,a,t:setattr(q,"reserved0",1)),invoke(lib,p,pol,items,lambda q,a,t:setattr(q,"expected_prediction",q.expected_prediction+1)),invoke(lib,p,pol,items,lambda q,a,t:setattr(q,"expected_policy",q.expected_policy+1)),invoke(lib,p,pol,items,lambda q,a,t:q.expected_audits.__setitem__(0,q.expected_audits[0]+1)),invoke(lib,p,pol,items,lambda q,a,t:q.expected_timings.__setitem__(0,q.expected_timings[0]+1)),invoke(lib,p,pol,items,lambda q,a,t:q.expected_audits.__setitem__(q.count,99)),invoke(lib,p,pol,list(reversed(items))),invoke(lib,p,policy(1,10),items),invoke(lib,p,policy(2,8),items)]
 for field,value in (("exchangeability_assumed",0),("calibration_partition",46605),("final_partition",46606),("reserved0",1)):
  z=clone(pol);setattr(z,field,value);bad.append(invoke(lib,p,z,items))
 dup=[(clone(a),clone(t)) for a,t in items];dup[1]=(clone(dup[0][0]),clone(dup[1][1]));dup[1][0].audit_id+=99;bad.append(invoke(lib,p,pol,resort(lib,dup)))
 reused=[(clone(a),clone(t)) for a,t in items];reused[0][0].observation_identity=reused[0][0].transition_identity;bad.append(invoke(lib,p,pol,resort(lib,reused)))
 for target,field in (("prediction","embodiment"),("prediction","horizon_num"),("audit","space"),("audit","training_partition"),("audit","evaluation_partition"),("channel","unit"),("timing","seconds_numerator")):
  pp=clone(p);zz=[(clone(a),clone(t)) for a,t in items]
  if target=="prediction":setattr(pp,field,getattr(pp,field)+1)
  elif target=="audit":setattr(zz[0][0],field,getattr(zz[0][0],field)+1)
  elif target=="channel":setattr(zz[0][0].channels[0],field,getattr(zz[0][0].channels[0],field)+1)
  else:setattr(zz[0][1],field,getattr(zz[0][1],field)+1)
  bad.append(invoke(lib,pp,pol,resort(lib,zz)))
 nan=[(clone(a),clone(t)) for a,t in items];nan[0][0].channels[0].observed_lower=math.nan;bad.append(invoke(lib,p,pol,resort(lib,nan)));overflow=[(clone(a),clone(t)) for a,t in items];overflow[0][0].channels[0].observed_lower=-1.7976931348623157e308;bad.append(invoke(lib,p,pol,resort(lib,overflow)));tail=[(clone(a),clone(t)) for a,t in items];tail[0][0].channels[tail[0][0].channel_count].entity_id=99;bad.append(invoke(lib,p,pol,resort(lib,tail)));refusal=all(rejected(z)for z in bad)
 aa=(Audit*3)(*(z[0] for z in items));tt=(Timing*3)(*(z[1] for z in items));q=Req();q.size,q.abi,q.proposal,q.revision,q.count=C.sizeof(Req),132,1,1,3;q.evidence,q.calibration_id,q.provenance=1,2,3;q.expected_prediction=identity(lib,p);q.expected_policy=identity(lib,pol)
 for i in range(3):q.expected_audits[i]=identity(lib,aa[i]);q.expected_timings[i]=identity(lib,tt[i])
 q.prediction,q.policy,q.audits,q.timings=C.pointer(p),C.pointer(pol),aa,tt;shared=C.create_string_buffer(max(C.sizeof(Cert),C.sizeof(Summary)));before=bytes(shared);alias=lib.wm_calibrate_split_conformal_dynamics_residual(C.byref(q),C.cast(shared,C.POINTER(Cert)),C.cast(shared,C.POINTER(Summary)));alias_ok=alias==7 and bytes(shared)==before
 assumptions=s.exchangeability_assumed==1 and not any((s.exchangeability_observed,s.exchangeability_proven,s.future_coverage,s.simultaneous_coverage,s.causal,s.model_adequacy,s.controller,s.runtime,s.hardware,s.execution,s.policy,s.safety));deterministic=bytes(c)==bytes(invoke(lib,p,pol,items)[1]);metadata=json.loads((R/"build-round468/worldmodel-action-filter-metadata.json").read_text());suite=subprocess.run(["ctest","--test-dir",str(R/"build-round468"),"-C","Release","--output-on-failure"],capture_output=True,text=True);n=suite.stdout.count("   Passed")
 gates={"exact_finite_sample_split_conformal_rank_is_three":rank,"per_channel_interval_residual_order_statistics_are_exact":radii,"continuous_intervals_expand_outward_with_directed_rounding":outward,"discrete_contact_semantics_preserved_without_radius":discrete,"prediction_policy_calibration_collection_schema_partition_clock_scale_and_horizon_lineage_preserved":lineage,"rank_unavailable_partition_reuse_duplicate_crossed_noncanonical_nonfinite_overflow_tail_reserved_and_alias_inputs_reject_atomically":refusal and alias_ok,"exchangeability_is_assumed_not_observed_or_proven_and_all_future_coverage_authority_denied":assumptions,"deterministic_calibration":deterministic,"package_metadata_abi132":metadata.get("package_version")=="1.32.0"and metadata.get("split_conformal_dynamics_residual_abi_version")==132,"native_suite_135_of_135":suite.returncode==0 and n==135}
 report={"round":468,"result":"PASS"if all(gates.values())else"FAIL","gates":gates,"calibration_samples":3,"alpha":"1/4","order_statistic_rank":c.rank,"continuous_channels":c.continuous_count,"refusal_codes":[z[0]for z in bad],"claim_boundary":"split-conformal interval inflation is computed exactly; exchangeability is declared but not observed or proven, so future marginal and simultaneous coverage, causal validity, model adequacy, safety, and execution remain unproven","native_tests":f"{n}/135","execution_authorized":False,"project_complete":False};(R/"data/round-468-split-conformal-dynamics-residual.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));return 0 if report["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
