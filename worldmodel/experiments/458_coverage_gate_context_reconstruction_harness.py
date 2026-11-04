"""Focused logical ABI122 coverage-gate physical-context reconstruction verifier."""
import ctypes as C, importlib.util, json, pathlib, subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/"build-round458/Release/worldmodel_action_filter.dll";MAX=32
def load(n,f):
 s=importlib.util.spec_from_file_location(n,R/"experiments"/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
m=load("r457_for_458","457_coverage_evidence_sufficiency_gate_harness.py");Gate=m.Cert;Bound=m.Bound;AuditJoin=m.m.Join
class Req(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","proposal","revision","reserved0","reserved1","reserved2","reserved3")]+[(z,C.c_uint64)for z in("evidence","reconstruction_id","provenance","expected_gate","expected_bound","expected_audit")]+[("gate",C.POINTER(Gate)),("bound",C.POINTER(Bound)),("audit",C.POINTER(AuditJoin))]
class Cert(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","accepted","status","reconstructed","abstained","revision","count","source","evidence_sufficient","complete_chain","complete_context","iid_proven","reserved")]+[(z,C.c_uint64)for z in("evidence","reconstruction_id","provenance","gate_identity","gate_id","bound_identity","bound_id","audit_identity","audit_id","dataset","split","partition","sensor","embodiment","space","assumption_id","delta_num","delta_den","threshold_num","threshold_den","limiting_axis")]+[("axes",C.c_uint64*MAX),("units",C.c_uint32*MAX),("threshold",C.c_double),("weakest_lower",C.c_double),("margin",C.c_double)]
class Summary(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","status","accepted","reconstructed","abstained","proposal","count","source","evidence_sufficient","complete_chain","complete_context","proposal_compatible","live_state_matched","iid_proven","controller","runtime","hardware","execution","policy","safety")]+[(z,C.c_uint64)for z in("reconstruction_id","gate_id","embodiment","space","limiting_axis")]
def clone(x):return type(x).from_buffer_copy(bytes(x))
def chain(lib,counts=((90,100),(90,100)),threshold=(1,2)):
 a=m.m.make_join(lib,counts);b=m.m.call(lib,a)[1];g=m.call(lib,b,threshold)[1];return g,b,a
def abstained_chain(lib):
 uj,ubs=m.m.m.substrate(lib,unsupported=0);ua=[m.m.m.audit(lib,ubs[0],[]),m.m.m.audit(lib,ubs[1],[0.])];a=m.m.m.call(lib,uj,ua)[1];b=m.m.call(lib,a)[1];g=m.call(lib,b)[1];return g,b,a
def call(lib,g,b,a,expected=None,mutate=None):
 ids=(m.m.m.identity(lib,g),m.m.m.identity(lib,b),m.m.m.identity(lib,a))if expected is None else expected;q=Req();q.size,q.abi,q.proposal,q.revision=C.sizeof(Req),122,1,1;q.evidence,q.reconstruction_id,q.provenance=45801,45802,45803;q.expected_gate,q.expected_bound,q.expected_audit=ids;q.gate,q.bound,q.audit=C.pointer(g),C.pointer(b),C.pointer(a)
 if mutate:mutate(q)
 out,s=Cert(),Summary();C.memset(C.byref(out),0xA5,C.sizeof(out));C.memset(C.byref(s),0x5A,C.sizeof(s));before=bytes(out),bytes(s);rc=lib.wm_reconstruct_coverage_gate_context(C.byref(q),C.byref(out),C.byref(s));return rc,out,s,before
def rejected(x):return x[0]!=0 and bytes(x[1])==x[3][0] and bytes(x[2])==x[3][1]
def main():
 lib=C.CDLL(str(DLL));lib.wm_reconstruct_coverage_gate_context.restype=C.c_uint32;sg,sb,sa=chain(lib);sufficient=call(lib,sg,sb,sa);ig,ib,ia=chain(lib,threshold=(9,10));insufficient=call(lib,ig,ib,ia);ag,ab,aa=abstained_chain(lib);abstain=call(lib,ag,ab,aa);states=sufficient[1].status==1 and sufficient[1].evidence_sufficient and insufficient[1].status==2 and not insufficient[1].evidence_sufficient and abstain[1].status==3 and abstain[1].abstained and all(x[1].reconstructed for x in (sufficient,insufficient,abstain))
 context=sufficient[1].dataset==sa.dataset and sufficient[1].split==sa.split and sufficient[1].partition==sa.partition and sufficient[1].sensor==sa.sensor and sufficient[1].embodiment==sa.embodiment and sufficient[1].space==sa.space and list(sufficient[1].axes)[:sa.count]==list(sa.axes)[:sa.count] and list(sufficient[1].units)[:sa.count]==list(sa.units)[:sa.count]
 lineage=sufficient[1].complete_chain and sufficient[1].gate_identity==m.m.m.identity(lib,sg) and sufficient[1].bound_identity==m.m.m.identity(lib,sb) and sufficient[1].audit_identity==m.m.m.identity(lib,sa) and sufficient[1].assumption_id==sb.assumption_id and (sufficient[1].delta_num,sufficient[1].delta_den)==(sb.delta_num,sb.delta_den) and (sufficient[1].threshold_num,sufficient[1].threshold_den)==(sg.threshold_num,sg.threshold_den)
 xg,xb,xa=chain(lib,counts=((80,100),(80,100)));ids=(m.m.m.identity(lib,sg),m.m.m.identity(lib,sb),m.m.m.identity(lib,sa));bad=[call(lib,sg,sb,sa,expected=(ids[0]+1,ids[1],ids[2])),call(lib,sg,sb,sa,expected=(ids[0],ids[1]+1,ids[2])),call(lib,sg,sb,sa,expected=(ids[0],ids[1],ids[2]+1)),call(lib,sg,xb,sa),call(lib,sg,sb,xa),call(lib,sg,sb,sa,mutate=lambda q:setattr(q,"reserved0",1))]
 for original,field in ((sg,"accepted"),(sg,"margin"),(sb,"lower"),(sb,"join_identity"),(sa,"embodiment"),(sa,"space"),(sa,"dataset")):
  z=clone(original)
  if field=="lower":z.lower[0]+=1e-3
  elif field=="margin":z.margin+=1e-3
  elif field=="accepted":z.accepted=0
  else:setattr(z,field,getattr(z,field)+1)
  bad.append(call(lib,z,sb,sa)if isinstance(z,Gate)else(call(lib,sg,z,sa)if isinstance(z,Bound)else call(lib,sg,sb,z)))
 tail=clone(sa);tail.axes[tail.count]=1;bad.append(call(lib,sg,sb,tail));refusal=all(rejected(x)for x in bad)
 q=Req();q.size,q.abi,q.proposal,q.revision=C.sizeof(Req),122,1,1;q.evidence,q.reconstruction_id,q.provenance=1,2,3;q.expected_gate,q.expected_bound,q.expected_audit=ids;q.gate,q.bound,q.audit=C.pointer(sg),C.pointer(sb),C.pointer(sa);shared=C.create_string_buffer(max(C.sizeof(Cert),C.sizeof(Summary)));before=bytes(shared);alias=lib.wm_reconstruct_coverage_gate_context(C.byref(q),C.cast(shared,C.POINTER(Cert)),C.cast(shared,C.POINTER(Summary)));alias_ok=alias==7 and bytes(shared)==before
 authority=not any((sufficient[2].proposal_compatible,sufficient[2].live_state_matched,sufficient[2].iid_proven,sufficient[2].controller,sufficient[2].runtime,sufficient[2].hardware,sufficient[2].execution,sufficient[2].policy,sufficient[2].safety));deterministic=bytes(sufficient[1])==bytes(call(lib,sg,sb,sa)[1]);metadata=json.loads((R/"build-round458/worldmodel-action-filter-metadata.json").read_text());suite=subprocess.run(["ctest","--test-dir",str(R/"build-round458"),"-C","Release","--output-on-failure"],capture_output=True,text=True);n=suite.stdout.count("   Passed")
 gates={"sufficient_insufficient_abstained_preserved_without_promotion":bool(states),"dataset_split_partition_source_sensor_embodiment_space_axis_unit_reconstructed":bool(context),"complete_gate_bound_audit_identity_and_statistical_lineage":bool(lineage),"stale_crossed_malformed_math_context_tail_reserved_alias_reject_atomically":refusal and alias_ok,"proposal_live_state_iid_controller_policy_runtime_hardware_safety_execution_denied":authority,"deterministic_receipt":deterministic,"package_metadata_abi122":metadata.get("package_version")=="1.22.0"and metadata.get("coverage_gate_context_reconstruction_abi_version")==122,"native_suite_125_of_125":suite.returncode==0 and n==125};report={"round":458,"result":"PASS"if all(gates.values())else"FAIL","gates":gates,"refusal_codes":[x[0]for x in bad],"claim_boundary":"the evidence gate is now bound to a declared physical context; proposal compatibility, live-state relevance, IID truth, safety, and execution remain unproven","native_tests":f"{n}/125","execution_authorized":False,"project_complete":False};(R/"data/round-458-coverage-gate-context-reconstruction.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));return 0 if report["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
