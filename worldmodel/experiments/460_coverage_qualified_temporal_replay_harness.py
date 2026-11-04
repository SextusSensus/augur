"""Focused logical ABI124 coverage-qualified timestamp-replay join verifier."""
import ctypes as C, importlib.util, json, math, pathlib, subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/"build-round460/Release/worldmodel_action_filter.dll";MAX=32
def load(n,f):
 s=importlib.util.spec_from_file_location(n,R/"experiments"/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
qmod=load("r459_for_460","459_coverage_qualified_calibrated_proposal_harness.py");rmod=load("r446_for_460","446_timestamp_derived_temporal_replay_harness.py");Qualified=qmod.Cert;Replay=rmod.Cert
class Req(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","proposal","revision","reserved0","reserved1","reserved2","reserved3")]+[(z,C.c_uint64)for z in("evidence","join_id","provenance","expected_qualified","expected_replay")]+[("qualified",C.POINTER(Qualified)),("replay",C.POINTER(Replay))]
class Cert(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","accepted","status","valid","abstained","revision","mode","count","time_unit","coverage_qualified","temporal_feasible","lineage_match","current_freshness")]+[(z,C.c_uint64)for z in("evidence","join_id","provenance","qualified_identity","qualification_id","replay_identity","replay_id","calibration_identity","calibration_id","candidate","robust_context","embodiment","space","live_state","clock","previous_time","live_time","elapsed_ticks","dataset","split","partition","sensor","assumption_id","delta_num","delta_den","threshold_num","threshold_den","limiting_axis")]+[("seconds_per_tick",C.c_double),("duration",C.c_double),("axes",C.c_uint64*MAX),("units",C.c_uint32*MAX),("proposed",C.c_double*MAX),("previous",C.c_double*MAX),("rates",C.c_double*MAX),("feasible_lower",C.c_double*MAX),("feasible_upper",C.c_double*MAX),("weakest_lower",C.c_double),("margin",C.c_double)]
class Summary(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","status","accepted","valid","abstained","proposal","mode","count","coverage_qualified","temporal_feasible","current_freshness","iid_proven","controller","runtime","hardware","execution","policy","safety")]+[(z,C.c_uint64)for z in("join_id","candidate","embodiment","space","live_state","clock","live_time")]
def clone(x):return type(x).from_buffer_copy(bytes(x))
def parents(lib):
 p=qmod.proposal(lib);x=qmod.context(lib,p);qualified=qmod.call(lib,x,p)[1];live,mapping,cal=rmod.chain(lib);assert qmod.pmod.identity(lib,p)==rmod.identity(lib,cal);prev=rmod.previous(cal,live,[0.]*cal.count);rates=[abs(v)+1 for v in cal.values[:cal.count]];replay=rmod.call(lib,prev,cal,mapping,live,rates)[1];infeasible=rmod.call(lib,prev,cal,mapping,live,[abs(v)*.5 for v in cal.values[:cal.count]])[1];return qualified,replay,infeasible
def call(lib,q,r,expected=None,mutate=None):
 ids=(qmod.pmod.identity(lib,q),rmod.identity(lib,r))if expected is None else expected;x=Req();x.size,x.abi,x.proposal,x.revision=C.sizeof(Req),124,1,1;x.evidence,x.join_id,x.provenance=46001,46002,46003;x.expected_qualified,x.expected_replay=ids;x.qualified,x.replay=C.pointer(q),C.pointer(r)
 if mutate:mutate(x)
 out,s=Cert(),Summary();C.memset(C.byref(out),0xA5,C.sizeof(out));C.memset(C.byref(s),0x5A,C.sizeof(s));before=bytes(out),bytes(s);rc=lib.wm_join_coverage_qualified_temporal_replay(C.byref(x),C.byref(out),C.byref(s));return rc,out,s,before
def rejected(z):return z[0]!=0 and bytes(z[1])==z[3][0] and bytes(z[2])==z[3][1]
def empty_qualified(q,reason,evidence):
 z=clone(q);z.status=2;z.qualified=0;z.abstained=1;z.reason=reason;z.evidence_sufficient=evidence;z.mode=z.count=0;z.candidate=0
 for f in ("axes","units","values","lowers","uppers"):
  a=getattr(z,f)
  for i in range(MAX):a[i]=0
 return z
def main():
 lib=C.CDLL(str(DLL));lib.wm_join_coverage_qualified_temporal_replay.restype=C.c_uint32;q,r,bad_replay=parents(lib);valid=call(lib,q,r);temporal_abstain=call(lib,q,bad_replay);evidence_abstain=call(lib,empty_qualified(q,1,0),r);proposal_abstain=call(lib,empty_qualified(q,3,1),r);states=valid[1].valid and valid[1].coverage_qualified and valid[1].temporal_feasible and all(z[1].abstained and z[1].count==0 and not any(z[1].proposed) for z in (temporal_abstain,evidence_abstain,proposal_abstain))
 temporal=valid[1].clock==r.clock and valid[1].previous_time==r.previous_time and valid[1].live_time==r.live_time and valid[1].elapsed_ticks==r.elapsed_ticks and valid[1].duration==r.duration and list(valid[1].rates)[:r.count]==list(r.rates)[:r.count] and list(valid[1].feasible_lower)[:r.count]==list(r.feasible_lower)[:r.count]
 lineage=valid[1].calibration_identity==q.proposal_identity==r.calibration_identity and valid[1].candidate==q.candidate==r.candidate and valid[1].robust_context==q.robust_context==r.context_identity and valid[1].dataset==q.dataset and valid[1].assumption_id==q.assumption_id and valid[1].threshold_num==q.threshold_num
 ids=(qmod.pmod.identity(lib,q),rmod.identity(lib,r));bad=[call(lib,q,r,expected=(ids[0]+1,ids[1])),call(lib,q,r,expected=(ids[0],ids[1]+1)),call(lib,q,r,mutate=lambda x:setattr(x,"reserved0",1))]
 for original,field in ((q,"proposal_identity"),(q,"candidate"),(q,"robust_context"),(q,"embodiment"),(q,"space"),(q,"live_state"),(q,"axes"),(q,"units"),(q,"values"),(r,"calibration_identity"),(r,"candidate"),(r,"context_identity"),(r,"target_embodiment"),(r,"target_space"),(r,"live_state"),(r,"clock_verified"),(r,"time_monotonic"),(r,"duration"),(r,"axes"),(r,"units"),(r,"proposed"),(r,"feasible_lower"),(r,"accepted")):
  z=clone(original)
  if field in ("axes","units"):getattr(z,field)[0]+=1
  elif field in ("values","proposed"):getattr(z,field)[0]=math.nan
  elif field=="feasible_lower":z.feasible_lower[0]=z.feasible_upper[0]+1
  elif field=="accepted":z.accepted=0
  elif field in ("clock_verified","time_monotonic"):setattr(z,field,0)
  elif field=="duration":z.duration+=1
  else:setattr(z,field,getattr(z,field)+1)
  bad.append(call(lib,z,r)if isinstance(z,Qualified)else call(lib,q,z))
 tail=clone(r);tail.axes[tail.count]=99;bad.append(call(lib,q,tail));refusal=all(rejected(z)for z in bad)
 x=Req();x.size,x.abi,x.proposal,x.revision=C.sizeof(Req),124,1,1;x.evidence,x.join_id,x.provenance=1,2,3;x.expected_qualified,x.expected_replay=ids;x.qualified,x.replay=C.pointer(q),C.pointer(r);shared=C.create_string_buffer(max(C.sizeof(Cert),C.sizeof(Summary)));before=bytes(shared);alias=lib.wm_join_coverage_qualified_temporal_replay(C.byref(x),C.cast(shared,C.POINTER(Cert)),C.cast(shared,C.POINTER(Summary)));alias_ok=alias==7 and bytes(shared)==before
 authority=not any((valid[2].current_freshness,valid[2].iid_proven,valid[2].controller,valid[2].runtime,valid[2].hardware,valid[2].execution,valid[2].policy,valid[2].safety));deterministic=bytes(valid[1])==bytes(call(lib,q,r)[1]);metadata=json.loads((R/"build-round460/worldmodel-action-filter-metadata.json").read_text());suite=subprocess.run(["ctest","--test-dir",str(R/"build-round460"),"-C","Release","--output-on-failure"],capture_output=True,text=True);n=suite.stdout.count("   Passed")
 gates={"coverage_qualified_and_temporally_feasible_conjunction":bool(valid[0]==0 and valid[1].valid),"coverage_proposal_or_temporal_abstention_is_value_empty":bool(states),"timestamp_clock_duration_slew_and_feasible_intervals_preserved":bool(temporal),"calibration_candidate_context_body_space_live_state_and_statistical_lineage_match":bool(lineage),"stale_crossed_time_clock_axis_unit_value_interval_tail_reserved_alias_reject_atomically":refusal and alias_ok,"current_freshness_iid_controller_policy_runtime_hardware_safety_execution_denied":authority,"deterministic_receipt":deterministic,"package_metadata_abi124":metadata.get("package_version")=="1.24.0"and metadata.get("coverage_qualified_temporal_replay_abi_version")==124,"native_suite_127_of_127":suite.returncode==0 and n==127};report={"round":460,"result":"PASS"if all(gates.values())else"FAIL","gates":gates,"refusal_codes":[z[0]for z in bad],"claim_boundary":"coverage-qualified proposal passed timestamp-derived slew replay at the recorded sample time; current freshness, IID truth, safety, and execution remain unproven","native_tests":f"{n}/127","execution_authorized":False,"project_complete":False};(R/"data/round-460-coverage-qualified-temporal-replay.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));return 0 if report["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
