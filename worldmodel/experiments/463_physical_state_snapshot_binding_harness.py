"""Focused logical ABI127 typed physical-state snapshot binding verifier."""
import ctypes as C, importlib.util, json, math, pathlib, subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/"build-round463/Release/worldmodel_action_filter.dll";MAX_STATE=128;MAX_ACTION=32
def load(n,f):
 s=importlib.util.spec_from_file_location(n,R/"experiments"/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
fmod=load("r462_for_463","462_exact_current_time_freshness_harness.py");Fresh=fmod.Cert
class Channel(C.Structure):
 _fields_=[("entity_id",C.c_uint64)]+[(z,C.c_uint32)for z in("entity_kind","quantity","component","unit","reserved0","reserved1")]+[(z,C.c_double)for z in("nominal","lower","upper")]
class Snapshot(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","proposal","revision","count","reserved0","reserved1","reserved2")]+[(z,C.c_uint64)for z in("evidence","snapshot_id","provenance","live_state","embodiment","space","clock","tick")]+[("channels",Channel*MAX_STATE)]
class Req(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","proposal","revision","reserved0","reserved1","reserved2","reserved3")]+[(z,C.c_uint64)for z in("evidence","binding_id","provenance","expected_fresh","expected_snapshot")]+[("fresh",C.POINTER(Fresh)),("snapshot",C.POINTER(Snapshot))]
class Cert(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","accepted","status","bound","current","expired","abstained","revision","mode","action_count","state_count","joint_count","object_count","contact_count","canonical","intervals","dimensions","sensor_calibration","estimator_correctness","environment_complete","causality","reserved")]+[(z,C.c_uint64)for z in("evidence","binding_id","provenance","fresh_identity","freshness_id","snapshot_identity","snapshot_id","candidate","context","live_state","embodiment","space","clock","tick","dataset","split","partition","sensor","assumption","delta_num","delta_den","threshold_num","threshold_den","limiting_axis")]+[("state_channels",Channel*MAX_STATE),("action_axes",C.c_uint64*MAX_ACTION),("action_units",C.c_uint32*MAX_ACTION),("proposed",C.c_double*MAX_ACTION),("lower",C.c_double*MAX_ACTION),("upper",C.c_double*MAX_ACTION),("weakest",C.c_double),("margin",C.c_double)]
class Summary(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","status","accepted","bound","current","expired","abstained","proposal","action_count","state_count","joint_count","object_count","contact_count","sensor_calibration","estimator_correctness","environment_complete","causality","controller","runtime","hardware","execution","policy","safety")]+[(z,C.c_uint64)for z in("binding_id","candidate","live_state","embodiment","space","clock","tick")]
def identity(lib,x):return fmod.identity(lib,x)
def clone(x):return type(x).from_buffer_copy(bytes(x))
def ch(eid,kind,q,component,unit,value,width=.1):return Channel(eid,kind,q,component,unit,0,0,value,value-width,value+width)
def full_snapshot(f):
 s=Snapshot();s.size,s.abi,s.proposal,s.revision=C.sizeof(Snapshot),127,1,1;s.evidence,s.snapshot_id,s.provenance=46301,46302,46303;s.live_state,s.embodiment,s.space,s.clock,s.tick=f.live_state,f.embodiment,f.space,f.clock,f.current_tick
 rows=[ch(10,1,1,0,1,.2),ch(10,1,2,0,3,.4)]
 rows += [ch(20,2,3,i,2,v) for i,v in enumerate((1.,2.,3.))]
 rows += [ch(20,2,4,i,5,v,.01) for i,v in enumerate((0.,0.,0.,1.))]
 rows += [ch(20,2,5,i,4,v) for i,v in enumerate((.1,.2,.3))]
 rows += [ch(20,2,6,i,3,v) for i,v in enumerate((.4,.5,.6))]
 rows += [ch(30,3,7,0,2,.01,.01),ch(30,3,8,0,6,5.,1.),ch(30,3,9,0,7,1.,0.)]
 s.count=len(rows)
 for i,x in enumerate(rows):s.channels[i]=x
 return s
def call(lib,f,s,expected=None,mutate=None):
 ids=(identity(lib,f),identity(lib,s))if expected is None else expected;q=Req(C.sizeof(Req),127,1,1,0,0,0,0,46311,46312,46313,ids[0],ids[1],C.pointer(f),C.pointer(s))
 if mutate:mutate(q)
 out,z=Cert(),Summary();C.memset(C.byref(out),0xA5,C.sizeof(out));C.memset(C.byref(z),0x5A,C.sizeof(z));before=bytes(out),bytes(z);rc=lib.wm_bind_physical_state_snapshot(C.byref(q),C.byref(out),C.byref(z));return rc,out,z,before
def rejected(z):return z[0]!=0 and bytes(z[1])==z[3][0] and bytes(z[2])==z[3][1]
def freshness(lib):
 p,abstained=fmod.parents(lib);fresh=fmod.call(lib,p,fmod.observation(p,5),fmod.policy())[1];expired=fmod.call(lib,p,fmod.observation(p,6),fmod.policy())[1];upstream=fmod.call(lib,abstained,fmod.observation(abstained,5),fmod.policy())[1];return fresh,expired,upstream
def main():
 lib=C.CDLL(str(DLL));lib.wm_bind_physical_state_snapshot.restype=C.c_uint32;fresh,expired,upstream=freshness(lib);s=full_snapshot(fresh);good=call(lib,fresh,s);expired_s=full_snapshot(expired);expired_z=call(lib,expired,expired_s);upstream_s=full_snapshot(upstream);upstream_z=call(lib,upstream,upstream_s)
 typed=good[0]==0 and good[1].bound and good[1].current and good[1].state_count==18 and (good[1].joint_count,good[1].object_count,good[1].contact_count)==(2,13,3) and {x.quantity for x in good[1].state_channels[:good[1].state_count]}==set(range(1,10))
 intervals=all(x.lower<=x.nominal<=x.upper for x in good[1].state_channels[:good[1].state_count]) and good[1].canonical and good[1].intervals and good[1].dimensions
 lineage=good[1].fresh_identity==identity(lib,fresh) and good[1].snapshot_identity==identity(lib,s) and good[1].live_state==fresh.live_state and good[1].embodiment==fresh.embodiment and good[1].space==fresh.space and good[1].clock==fresh.clock and good[1].tick==fresh.current_tick and good[1].dataset==fresh.dataset
 payload=good[1].candidate==fresh.candidate and list(good[1].action_axes[:good[1].action_count])==list(fresh.axes[:fresh.count]) and list(good[1].proposed[:good[1].action_count])==list(fresh.proposed[:fresh.count])
 propagation=expired_z[1].expired and expired_z[1].bound and expired_z[1].action_count==0 and not any(expired_z[1].proposed) and upstream_z[1].abstained and upstream_z[1].bound and upstream_z[1].action_count==0 and not any(upstream_z[1].proposed)
 ids=(identity(lib,fresh),identity(lib,s));bad=[call(lib,fresh,s,expected=(ids[0]+1,ids[1])),call(lib,fresh,s,expected=(ids[0],ids[1]+1)),call(lib,fresh,s,mutate=lambda x:setattr(x,"reserved0",1))]
 for field in ("live_state","embodiment","space","clock","tick","reserved0"):
  z=clone(s);setattr(z,field,getattr(z,field)+1);bad.append(call(lib,fresh,z))
 for index,field,value in ((0,"entity_id",0),(0,"entity_kind",4),(0,"quantity",3),(0,"component",1),(0,"unit",6),(0,"nominal",math.nan),(0,"lower",1.),(0,"reserved0",1),(1,"entity_id",9)):
  z=clone(s);setattr(z.channels[index],field,value);bad.append(call(lib,fresh,z))
 duplicate=clone(s);duplicate.channels[1]=duplicate.channels[0];bad.append(call(lib,fresh,duplicate));unordered=clone(s);a=clone(unordered.channels[0]);unordered.channels[0]=unordered.channels[1];unordered.channels[1]=a;bad.append(call(lib,fresh,unordered));tail=clone(s);tail.channels[tail.count].entity_id=99;bad.append(call(lib,fresh,tail));refusal=all(rejected(z)for z in bad)
 req=Req(C.sizeof(Req),127,1,1,0,0,0,0,1,2,3,ids[0],ids[1],C.pointer(fresh),C.pointer(s));shared=C.create_string_buffer(max(C.sizeof(Cert),C.sizeof(Summary)));before_bytes=bytes(shared);alias=lib.wm_bind_physical_state_snapshot(C.byref(req),C.cast(shared,C.POINTER(Cert)),C.cast(shared,C.POINTER(Summary)));alias_ok=alias==7 and bytes(shared)==before_bytes
 authority=not any((good[2].sensor_calibration,good[2].estimator_correctness,good[2].environment_complete,good[2].causality,good[2].controller,good[2].runtime,good[2].hardware,good[2].execution,good[2].policy,good[2].safety));deterministic=bytes(good[1])==bytes(call(lib,fresh,s)[1]);metadata=json.loads((R/"build-round463/worldmodel-action-filter-metadata.json").read_text());suite=subprocess.run(["ctest","--test-dir",str(R/"build-round463"),"-C","Release","--output-on-failure"],capture_output=True,text=True);n=suite.stdout.count("   Passed")
 gates={"joint_object_pose_twist_and_contact_channels_are_typed":bool(typed),"canonical_order_units_and_nominal_uncertainty_intervals_hold":bool(intervals),"freshness_snapshot_state_body_space_clock_tick_and_statistics_match":bool(lineage),"current_minimax_action_payload_preserved":bool(payload),"expired_and_upstream_abstained_never_promoted_and_actions_empty":bool(propagation),"stale_crossed_duplicate_unordered_dimension_nonfinite_interval_tail_reserved_alias_reject_atomically":refusal and alias_ok,"sensor_calibration_estimator_completeness_causality_controller_policy_runtime_hardware_safety_execution_denied":authority,"deterministic_receipt":deterministic,"package_metadata_abi127":metadata.get("package_version")=="1.27.0"and metadata.get("physical_state_snapshot_binding_abi_version")==127,"native_suite_130_of_130":suite.returncode==0 and n==130}
 report={"round":463,"result":"PASS"if all(gates.values())else"FAIL","gates":gates,"refusal_codes":[z[0]for z in bad],"claim_boundary":"a typed nonvisual physical snapshot shares the fresh proposal lineage; sensor truth, estimator correctness, completeness, causality, safety, and execution remain unproven","native_tests":f"{n}/130","execution_authorized":False,"project_complete":False};(R/"data/round-463-physical-state-snapshot-binding.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));return 0 if report["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
