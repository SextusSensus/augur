"""Focused logical ABI123 coverage-qualified calibrated proposal verifier."""
import ctypes as C, importlib.util, json, math, pathlib, subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/"build-round459/Release/worldmodel_action_filter.dll";MAX=32
def load(n,f):
 s=importlib.util.spec_from_file_location(n,R/"experiments"/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
xmod=load("r458_for_459","458_coverage_gate_context_reconstruction_harness.py");pmod=load("r443_for_459","443_robust_calibrated_axis_transform_harness.py");Context=xmod.Cert;Proposal=pmod.Cert
class Req(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","proposal_only","revision","reserved0","reserved1","reserved2","reserved3")]+[(z,C.c_uint64)for z in("evidence","qualification_id","provenance","expected_context","expected_proposal")]+[("context",C.POINTER(Context)),("proposal",C.POINTER(Proposal))]
class Cert(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","accepted","status","qualified","abstained","revision","reason","mode","count","evidence_sufficient","context_match","live_fresh","reserved")]+[(z,C.c_uint64)for z in("evidence","qualification_id","provenance","context_identity","reconstruction_id","proposal_identity","calibration_id","candidate","robust_context","embodiment","space","live_state","dataset","split","partition","sensor","assumption_id","delta_num","delta_den","threshold_num","threshold_den","limiting_axis")]+[("axes",C.c_uint64*MAX),("units",C.c_uint32*MAX),("values",C.c_double*MAX),("lowers",C.c_double*MAX),("uppers",C.c_double*MAX),("weakest_lower",C.c_double),("margin",C.c_double)]
class Summary(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","status","accepted","qualified","abstained","proposal_only","reason","mode","count","evidence_sufficient","context_match","live_fresh","iid_proven","controller","runtime","hardware","execution","policy","safety")]+[(z,C.c_uint64)for z in("qualification_id","candidate","embodiment","space","live_state","limiting_axis")]
def clone(x):return type(x).from_buffer_copy(bytes(x))
def proposal(lib):
 p=pmod.p;expectation,chance,cvar,tree,keep=p.p.r.f.p.f.p.r435.parents(lib);base=p.p.r.f.p.f.p.r435.call(lib,expectation,chance,cvar,tree)[1];best=p.p.r.f.p.f.p.candidate(base,1,(.1,.2),(.2,.3),4);worse=p.p.r.f.p.f.p.candidate(base,2,(.5,.6),(.7,.8),6);frontier=p.p.r.f.p.f.invoke(lib,[best,worse])[1];selected=p.p.r.f.p.call(lib,frontier)[1];fresh=p.p.r.f.call(lib,selected,(100,110,10))[1];live=p.p.r.call(lib,fresh)[1];action=p.p.call(lib,live,1,[1,2],[.1,-.2],[-1.,-1.],[1.,1.])[1];mapping=p.call(lib,action,list(action.axes[:action.count]),[1]*action.count)[1];return pmod.call(lib,mapping)[1]
def context(lib,p,threshold=(1,2),abstain=False):
 if not abstain:a=xmod.m.m.make_join(lib,((90,100),(90,100)))
 else:
  uj,ubs=xmod.m.m.m.substrate(lib,unsupported=0);ua=[xmod.m.m.m.audit(lib,ubs[0],[]),xmod.m.m.m.audit(lib,ubs[1],[0.])];a=xmod.m.m.m.call(lib,uj,ua)[1]
 a=clone(a);a.embodiment=p.embodiment;a.space=p.space
 for i in range(a.count):a.axes[i]=p.axes[i];a.units[i]=p.target_units[i]
 b=xmod.m.m.call(lib,a)[1];g=xmod.m.call(lib,b,threshold)[1];return xmod.call(lib,g,b,a)[1]
def call(lib,x,p,expected=None,mutate=None):
 ids=(pmod.identity(lib,x),pmod.identity(lib,p))if expected is None else expected;q=Req();q.size,q.abi,q.proposal_only,q.revision=C.sizeof(Req),123,1,1;q.evidence,q.qualification_id,q.provenance=45901,45902,45903;q.expected_context,q.expected_proposal=ids;q.context,q.proposal=C.pointer(x),C.pointer(p)
 if mutate:mutate(q)
 out,s=Cert(),Summary();C.memset(C.byref(out),0xA5,C.sizeof(out));C.memset(C.byref(s),0x5A,C.sizeof(s));before=bytes(out),bytes(s);rc=lib.wm_qualify_calibrated_proposal_by_coverage(C.byref(q),C.byref(out),C.byref(s));return rc,out,s,before
def rejected(z):return z[0]!=0 and bytes(z[1])==z[3][0] and bytes(z[2])==z[3][1]
def main():
 lib=C.CDLL(str(DLL));lib.wm_qualify_calibrated_proposal_by_coverage.restype=C.c_uint32;p=proposal(lib);sx=context(lib,p);qualified=call(lib,sx,p);ix=context(lib,p,(9,10));insufficient=call(lib,ix,p);ax=context(lib,p,abstain=True);unavailable=call(lib,ax,p);ap=clone(p);ap.status=2;ap.valid=0;ap.abstained=1;ap.mode=ap.count=0;ap.candidate=0
 for f in ("axes","source_units","target_units","gains","offsets","values","lowers","uppers"):
  a=getattr(ap,f)
  for i in range(MAX):a[i]=0
 proposal_missing=call(lib,sx,ap);states=qualified[1].qualified and qualified[1].status==1 and insufficient[1].status==2 and insufficient[1].reason==1 and unavailable[1].reason==2 and proposal_missing[1].reason==3 and all(z[1].abstained and z[1].count==0 and not any(z[1].values) for z in (insufficient,unavailable,proposal_missing))
 payload=qualified[1].candidate==p.candidate and qualified[1].robust_context==p.context_identity and qualified[1].live_state==p.live_state_identity and list(qualified[1].axes)[:p.count]==list(p.axes)[:p.count] and list(qualified[1].units)[:p.count]==list(p.target_units)[:p.count] and list(qualified[1].values)[:p.count]==list(p.values)[:p.count]
 lineage=qualified[1].context_match and qualified[1].dataset==sx.dataset and qualified[1].partition==sx.partition and qualified[1].assumption_id==sx.assumption_id and qualified[1].threshold_num==sx.threshold_num and qualified[1].limiting_axis==sx.limiting_axis
 ids=(pmod.identity(lib,sx),pmod.identity(lib,p));bad=[call(lib,sx,p,expected=(ids[0]+1,ids[1])),call(lib,sx,p,expected=(ids[0],ids[1]+1)),call(lib,sx,p,mutate=lambda q:setattr(q,"reserved0",1))]
 for original,field in ((sx,"embodiment"),(sx,"space"),(sx,"axes"),(sx,"units"),(p,"embodiment"),(p,"space"),(p,"axes"),(p,"target_units"),(p,"values"),(p,"accepted")):
  z=clone(original)
  if field in ("axes","units","target_units"):getattr(z,field)[0]+=1
  elif field=="values":z.values[0]=math.nan
  elif field=="accepted":z.accepted=0
  else:setattr(z,field,getattr(z,field)+1)
  bad.append(call(lib,z,p)if isinstance(z,Context)else call(lib,sx,z))
 tail=clone(p);tail.axes[tail.count]=99;bad.append(call(lib,sx,tail));refusal=all(rejected(z)for z in bad)
 q=Req();q.size,q.abi,q.proposal_only,q.revision=C.sizeof(Req),123,1,1;q.evidence,q.qualification_id,q.provenance=1,2,3;q.expected_context,q.expected_proposal=ids;q.context,q.proposal=C.pointer(sx),C.pointer(p);shared=C.create_string_buffer(max(C.sizeof(Cert),C.sizeof(Summary)));before=bytes(shared);alias=lib.wm_qualify_calibrated_proposal_by_coverage(C.byref(q),C.cast(shared,C.POINTER(Cert)),C.cast(shared,C.POINTER(Summary)));alias_ok=alias==7 and bytes(shared)==before
 authority=not any((qualified[2].live_fresh,qualified[2].iid_proven,qualified[2].controller,qualified[2].runtime,qualified[2].hardware,qualified[2].execution,qualified[2].policy,qualified[2].safety));deterministic=bytes(qualified[1])==bytes(call(lib,sx,p)[1]);metadata=json.loads((R/"build-round459/worldmodel-action-filter-metadata.json").read_text());suite=subprocess.run(["ctest","--test-dir",str(R/"build-round459"),"-C","Release","--output-on-failure"],capture_output=True,text=True);n=suite.stdout.count("   Passed")
 gates={"sufficient_matching_conjunction_qualifies_minimax_proposal":bool(qualified[0]==0 and qualified[1].qualified),"insufficient_unavailable_or_proposal_abstention_is_value_empty":bool(states),"candidate_context_live_state_calibration_action_payload_preserved":bool(payload),"statistical_dataset_partition_assumption_threshold_limiting_axis_lineage_preserved":bool(lineage),"stale_body_space_axis_order_unit_value_bounds_tail_reserved_alias_reject_atomically":refusal and alias_ok,"live_fresh_iid_controller_policy_runtime_hardware_safety_execution_denied":authority,"deterministic_receipt":deterministic,"package_metadata_abi123":metadata.get("package_version")=="1.23.0"and metadata.get("coverage_qualified_calibrated_proposal_abi_version")==123,"native_suite_126_of_126":suite.returncode==0 and n==126};report={"round":459,"result":"PASS"if all(gates.values())else"FAIL","gates":gates,"refusal_codes":[z[0]for z in bad],"claim_boundary":"proposal and conditional coverage evidence share physical channels; freshness, IID truth, safety, hardware, policy, and execution remain unproven","native_tests":f"{n}/126","execution_authorized":False,"project_complete":False};(R/"data/round-459-coverage-qualified-calibrated-proposal.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));return 0 if report["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
