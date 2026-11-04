"""Focused logical ABI119 complete multiaxis coverage-audit join verifier."""
import ctypes as C, importlib.util, json, pathlib, subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/"build-round455/Release/worldmodel_action_filter.dll";MAX=32
def load(n,f):
 s=importlib.util.spec_from_file_location(n,R/"experiments"/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
jmod=load("r453_for_455","453_conformal_uncertainty_join_harness.py");amod=load("r454_for_455","454_held_out_conformal_coverage_audit_harness.py");Join=jmod.Cert;Audit=amod.Cert
class Req(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","proposal","revision","count","reserved0","reserved1","reserved2")]+[(z,C.c_uint64)for z in("evidence","join_id","provenance","expected_join")]+[("expected_audits",C.c_uint64*MAX),("join",C.POINTER(Join)),("audits",C.POINTER(Audit))]
class Cert(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","accepted","status","joined","abstained","revision","count","source","complete","common_context","weakest_defined","reserved0","reserved1")]+[(z,C.c_uint64)for z in("evidence","join_id","provenance","conformal_identity","conformal_id","dataset","split","partition","sensor","embodiment","space","weakest_axis","weakest_audit","weakest_num","weakest_den")]+[("audit_identities",C.c_uint64*MAX),("audit_ids",C.c_uint64*MAX),("bound_identities",C.c_uint64*MAX),("axes",C.c_uint64*MAX),("units",C.c_uint32*MAX),("covered",C.c_uint64*MAX),("trials",C.c_uint64*MAX),("numerators",C.c_uint64*MAX),("denominators",C.c_uint64*MAX)]
class Summary(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","status","accepted","joined","abstained","proposal","count","source","weakest_defined","pooled","confidence","exchangeability","joint_coverage","sensor_calibrated","controller","runtime","hardware","execution","policy","safety")]+[(z,C.c_uint64)for z in("join_id","conformal_id","weakest_axis","weakest_num","weakest_den")]
def identity(lib,x):return amod.identity(lib,x)
def clone(x):return type(x).from_buffer_copy(bytes(x))
def substrate(lib,unsupported=-1):
 e=jmod.envelope(lib);bs=jmod.bounds(lib,e,unsupported=unsupported);j=jmod.call(lib,e,bs)[1];return j,bs
def audit(lib,bound,errors):return amod.call(lib,amod.Bound.from_buffer_copy(bytes(bound)),errors)[1]
def call(lib,j,audits,expected=None,mutate=None):
 n=len(audits);arr=(Audit*n)(*audits)if n else None;q=Req();q.size,q.abi,q.proposal,q.revision,q.count=C.sizeof(Req),119,1,1,n;q.evidence,q.join_id,q.provenance,q.expected_join=45501,45502,45503,identity(lib,j)
 ids=[identity(lib,a)for a in audits]if expected is None else expected
 for i,v in enumerate(ids):q.expected_audits[i]=v
 q.join=C.pointer(j);q.audits=C.cast(arr,C.POINTER(Audit))if arr is not None else C.POINTER(Audit)()
 if mutate:mutate(q)
 out,s=Cert(),Summary();C.memset(C.byref(out),0xA5,C.sizeof(out));C.memset(C.byref(s),0x5A,C.sizeof(s));before=bytes(out),bytes(s);rc=lib.wm_join_multiaxis_coverage_audits(C.byref(q),C.byref(out),C.byref(s));return rc,out,s,before
def rejected(x):return x[0]!=0 and bytes(x[1])==x[3][0] and bytes(x[2])==x[3][1]
def main():
 lib=C.CDLL(str(DLL));lib.wm_join_multiaxis_coverage_audits.restype=C.c_uint32;j,bs=substrate(lib);a0=audit(lib,bs[0],[0.,.1,.2]);a1=audit(lib,bs[1],[0.,.2]);ordered=call(lib,j,[a0,a1]);reversed_join=call(lib,j,[a1,a0]);math_ok=ordered[0]==0 and ordered[1].joined==1 and ordered[1].weakest_axis==a1.axis and (ordered[1].weakest_num,ordered[1].weakest_den)==(1,2) and list(ordered[1].axes)[:2]==list(j.axes)[:2] and bytes(ordered[1])==bytes(reversed_join[1])
 t0=audit(lib,bs[0],[0.,.2]);t1=audit(lib,bs[1],[0.,.2]);tie=call(lib,j,[t1,t0]);tie_ok=tie[1].weakest_axis==min(t0.axis,t1.axis) and (tie[1].weakest_num,tie[1].weakest_den)==(1,2)
 uj,ubs=substrate(lib,unsupported=0);ua0=audit(lib,ubs[0],[]);ua1=audit(lib,ubs[1],[0.]);abstain=call(lib,uj,[ua1,ua0]);abstention=abstain[0]==0 and abstain[1].abstained==1 and not abstain[1].weakest_defined and abstain[1].weakest_axis==0
 bad=[call(lib,j,[a0]),call(lib,j,[a0,a1,a1]),call(lib,j,[a0,a0]),call(lib,j,[a0,a1],expected=[identity(lib,a0)+1,identity(lib,a1)])]
 for field in ("dataset","split","partition","sensor","embodiment","space","source"):
  z=clone(a1);setattr(z,field,getattr(z,field)+1);bad.append(call(lib,j,[a0,z]))
 for field in ("axis","unit","bound_identity","bound_id"):
  z=clone(a1);setattr(z,field,getattr(z,field)+1);bad.append(call(lib,j,[a0,z]))
 forged=clone(a1);forged.numerator=(1<<64)-1;bad.append(call(lib,j,[a0,forged]));forged_count=clone(a1);forged_count.covered+=1;bad.append(call(lib,j,[a0,forged_count]));malformed=clone(a1);malformed.accepted=0;bad.append(call(lib,j,[a0,malformed]));bad.append(call(lib,j,[a0,a1],mutate=lambda q:setattr(q,"reserved0",1)));bad.append(call(lib,j,[a0,a1],mutate=lambda q:q.expected_audits.__setitem__(q.count,1)));bad_join=clone(j);bad_join.accepted=0;bad.append(call(lib,bad_join,[a0,a1]));refusal=all(rejected(x)for x in bad)
 arr=(Audit*2)(a0,a1);q=Req();q.size,q.abi,q.proposal,q.revision,q.count=C.sizeof(Req),119,1,1,2;q.evidence,q.join_id,q.provenance,q.expected_join=1,2,3,identity(lib,j);q.expected_audits[0],q.expected_audits[1]=identity(lib,a0),identity(lib,a1);q.join,q.audits=C.pointer(j),C.cast(arr,C.POINTER(Audit));shared=C.create_string_buffer(max(C.sizeof(Cert),C.sizeof(Summary)));before=bytes(shared);alias=lib.wm_join_multiaxis_coverage_audits(C.byref(q),C.cast(shared,C.POINTER(Cert)),C.cast(shared,C.POINTER(Summary)));alias_ok=alias==7 and bytes(shared)==before
 deterministic=bytes(ordered[1])==bytes(call(lib,j,[a0,a1])[1]);authority=not any((ordered[2].pooled,ordered[2].confidence,ordered[2].exchangeability,ordered[2].joint_coverage,ordered[2].sensor_calibrated,ordered[2].controller,ordered[2].runtime,ordered[2].hardware,ordered[2].execution,ordered[2].policy,ordered[2].safety));metadata=json.loads((R/"build-round455/worldmodel-action-filter-metadata.json").read_text());suite=subprocess.run(["ctest","--test-dir",str(R/"build-round455"),"-C","Release","--output-on-failure"],capture_output=True,text=True);n=suite.stdout.count("   Passed")
 gates={"order_independent_complete_join_preserves_ordered_axes":bool(math_ok),"exact_rational_weakest_axis_and_axis_id_tie_break":bool(tie_ok),"upstream_or_axis_audit_abstention_propagates":bool(abstention),"common_audit_dataset_split_partition_source_sensor_body_space_context":ordered[1].common_context==1,"omission_extra_duplicate_stale_context_axis_unit_bound_forged_math_malformed_tail_reserved_alias_reject_atomically":refusal and alias_ok,"deterministic_receipt":deterministic,"pooling_confidence_exchangeability_joint_coverage_calibration_controller_policy_runtime_hardware_safety_execution_denied":authority,"package_metadata_abi119":metadata.get("package_version")=="1.19.0"and metadata.get("multiaxis_coverage_audit_join_abi_version")==119,"native_suite_122_of_122":suite.returncode==0 and n==122};report={"round":455,"result":"PASS"if all(gates.values())else"FAIL","gates":gates,"refusal_codes":[x[0]for x in bad],"statistical_boundary":"complete per-axis empirical audit join and exact weakest-axis selection only; no pooling, confidence, exchangeability, or joint-coverage claim","native_tests":f"{n}/122","execution_authorized":False,"project_complete":False};(R/"data/round-455-multiaxis-coverage-audit-join.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));return 0 if report["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
