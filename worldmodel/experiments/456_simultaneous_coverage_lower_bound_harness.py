"""Focused logical ABI120 simultaneous per-axis Hoeffding-bound verifier."""
import ctypes as C, importlib.util, json, math, pathlib, subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/"build-round456/Release/worldmodel_action_filter.dll";MAX=32
def load(n,f):
 s=importlib.util.spec_from_file_location(n,R/"experiments"/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
m=load("r455_for_456","455_multiaxis_coverage_audit_join_harness.py");Join=m.Cert
class Req(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","proposal","revision","iid_assumed","reserved0","reserved1","reserved2")]+[(z,C.c_uint64)for z in("evidence","bound_id","provenance","assumption_id","assumption_evidence","delta_num","delta_den","expected_join")]+[("join",C.POINTER(Join))]
class Cert(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","accepted","status","bounded","abstained","revision","count","source","method","simultaneous_conditional","iid_assumed","iid_proven","cross_axis_independence","reserved0","reserved1")]+[(z,C.c_uint64)for z in("evidence","bound_id","provenance","assumption_id","assumption_evidence","join_identity","join_id","delta_num","delta_den","weakest_axis")]+[("axes",C.c_uint64*MAX),("covered",C.c_uint64*MAX),("trials",C.c_uint64*MAX),("empirical",C.c_double*MAX),("radii",C.c_double*MAX),("lower",C.c_double*MAX),("delta",C.c_double),("confidence",C.c_double),("weakest_lower",C.c_double)]
class Summary(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","status","accepted","bounded","abstained","proposal","count","method","simultaneous_conditional","iid_assumed","iid_proven","cross_axis_independence","shift_robust","joint_coverage","sensor_calibrated","controller","runtime","hardware","execution","policy","safety")]+[(z,C.c_uint64)for z in("bound_id","assumption_id","weakest_axis")]+[("delta",C.c_double),("confidence",C.c_double),("weakest_lower",C.c_double)]
def clone(x):return type(x).from_buffer_copy(bytes(x))
def make_join(lib,counts):
 j,bs=m.substrate(lib);audits=[]
 for b,(covered,total) in zip(bs,counts):audits.append(m.audit(lib,b,[0.]*covered+[1.0]*(total-covered)))
 return m.call(lib,j,audits)[1]
def one_axis(j):
 z=clone(j);z.count=1
 for f in ("audit_identities","audit_ids","bound_identities","axes","units","covered","trials","numerators","denominators"):
  a=getattr(z,f)
  for i in range(1,MAX):a[i]=0
 z.weakest_axis=z.axes[0];z.weakest_audit=z.audit_ids[0];z.weakest_num=z.numerators[0];z.weakest_den=z.denominators[0];return z
def call(lib,j,delta=(1,20),mutate=None,expected=None):
 q=Req();q.size,q.abi,q.proposal,q.revision,q.iid_assumed=C.sizeof(Req),120,1,1,1;q.evidence,q.bound_id,q.provenance,q.assumption_id,q.assumption_evidence=45601,45602,45603,45604,45605;q.delta_num,q.delta_den=delta;q.expected_join=m.identity(lib,j)if expected is None else expected;q.join=C.pointer(j)
 if mutate:mutate(q)
 out,s=Cert(),Summary();C.memset(C.byref(out),0xA5,C.sizeof(out));C.memset(C.byref(s),0x5A,C.sizeof(s));before=bytes(out),bytes(s);rc=lib.wm_bound_simultaneous_axis_coverage(C.byref(q),C.byref(out),C.byref(s));return rc,out,s,before
def rejected(x):return x[0]!=0 and bytes(x[1])==x[3][0] and bytes(x[2])==x[3][1]
def main():
 lib=C.CDLL(str(DLL));lib.wm_bound_simultaneous_axis_coverage.restype=C.c_uint32
 j=make_join(lib,[(90,100),(80,100)]);standard=call(lib,j);logterm=math.log(2/(1/20));expected=[max(0,c/n-math.sqrt(logterm/(2*n)))for c,n in ((90,100),(80,100))];analytic=standard[0]==0 and all(abs(standard[1].lower[i]-expected[i])<1e-15 for i in range(2)) and standard[1].weakest_axis==j.axes[1] and abs(standard[1].delta-.05)<1e-15 and abs(standard[1].confidence-.95)<1e-15
 clipped=call(lib,make_join(lib,[(1,1),(1,1)]));zero_clip=clipped[1].lower[0]==0. and clipped[1].lower[1]==0. and clipped[1].weakest_axis==min(clipped[1].axes[0],clipped[1].axes[1])
 success=call(lib,make_join(lib,[(90,100),(80,100)]));monotonic_success=success[1].lower[0]>success[1].lower[1]
 samples=call(lib,make_join(lib,[(8,10),(80,100)]));monotonic_sample=samples[1].lower[1]>samples[1].lower[0]
 one=call(lib,one_axis(j));bonferroni=standard[1].radii[0]>one[1].radii[0] and standard[1].lower[0]<one[1].lower[0]
 uj,ubs=m.substrate(lib,unsupported=0);ua=[m.audit(lib,ubs[0],[]),m.audit(lib,ubs[1],[0.])];abstain=call(lib,m.call(lib,uj,ua)[1]);abstention=abstain[0]==0 and abstain[1].abstained and not abstain[1].simultaneous_conditional and abstain[1].weakest_axis==0
 bad=[call(lib,j,(0,1)),call(lib,j,(1,1)),call(lib,j,(2,40)),call(lib,j,mutate=lambda q:setattr(q,"iid_assumed",0)),call(lib,j,mutate=lambda q:setattr(q,"assumption_id",0)),call(lib,j,mutate=lambda q:setattr(q,"assumption_evidence",0)),call(lib,j,expected=m.identity(lib,j)+1),call(lib,j,mutate=lambda q:setattr(q,"reserved0",1))]
 malformed=clone(j);malformed.accepted=0;bad.append(call(lib,malformed));forged=clone(j);forged.numerators[0]+=1;bad.append(call(lib,forged));hidden=clone(j);hidden.axes[hidden.count]=1;bad.append(call(lib,hidden));refusal=all(rejected(x)for x in bad)
 q=Req();q.size,q.abi,q.proposal,q.revision,q.iid_assumed=C.sizeof(Req),120,1,1,1;q.evidence,q.bound_id,q.provenance,q.assumption_id,q.assumption_evidence=1,2,3,4,5;q.delta_num,q.delta_den=1,20;q.expected_join=m.identity(lib,j);q.join=C.pointer(j);shared=C.create_string_buffer(max(C.sizeof(Cert),C.sizeof(Summary)));before=bytes(shared);alias=lib.wm_bound_simultaneous_axis_coverage(C.byref(q),C.cast(shared,C.POINTER(Cert)),C.cast(shared,C.POINTER(Summary)));alias_ok=alias==7 and bytes(shared)==before
 deterministic=bytes(standard[1])==bytes(call(lib,j)[1]);boundary=standard[1].simultaneous_conditional and standard[1].iid_assumed and not standard[1].iid_proven and not standard[1].cross_axis_independence;authority=not any((standard[2].shift_robust,standard[2].joint_coverage,standard[2].sensor_calibrated,standard[2].controller,standard[2].runtime,standard[2].hardware,standard[2].execution,standard[2].policy,standard[2].safety));metadata=json.loads((R/"build-round456/worldmodel-action-filter-metadata.json").read_text());suite=subprocess.run(["ctest","--test-dir",str(R/"build-round456"),"-C","Release","--output-on-failure"],capture_output=True,text=True);n=suite.stdout.count("   Passed")
 gates={"analytic_hoeffding_bonferroni_formula":bool(analytic),"zero_clipping_and_axis_id_tie_break":bool(zero_clip),"lower_bound_monotone_in_successes_at_fixed_trials":bool(monotonic_success),"lower_bound_improves_with_trials_at_fixed_empirical_rate":bool(monotonic_sample),"bonferroni_multiaxis_more_conservative_than_single_axis":bool(bonferroni),"upstream_abstention_propagates_without_bound":bool(abstention),"canonical_delta_assumption_lineage_hash_malformed_math_tail_reserved_alias_reject_atomically":refusal and alias_ok,"conditional_iid_boundary_and_no_cross_axis_independence_requirement":bool(boundary),"shift_joint_coverage_calibration_controller_policy_runtime_hardware_safety_execution_denied":authority,"deterministic_receipt":deterministic,"package_metadata_abi120":metadata.get("package_version")=="1.20.0"and metadata.get("simultaneous_coverage_lower_bound_abi_version")==120,"native_suite_123_of_123":suite.returncode==0 and n==123};report={"round":456,"result":"PASS"if all(gates.values())else"FAIL","gates":gates,"refusal_codes":[x[0]for x in bad],"statistical_boundary":"simultaneous marginal lower bounds are valid only conditional on declared within-axis IID Bernoulli trials; the ABI records but does not prove that assumption","native_tests":f"{n}/123","execution_authorized":False,"project_complete":False};(R/"data/round-456-simultaneous-coverage-lower-bound.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));return 0 if report["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
