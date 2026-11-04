"""Focused logical ABI117 complete conformal-bound uncertainty join verifier."""
import ctypes as C, importlib.util, json, pathlib, subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/"build-round453/Release/worldmodel_action_filter.dll";MAX=32
def load(n,f):
 s=importlib.util.spec_from_file_location(n,R/"experiments"/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
u=load("r451_for_453","451_measurement_uncertainty_envelope_harness.py");b=load("r452_for_453","452_split_conformal_measurement_bound_harness.py");Envelope=u.Cert;Bound=b.Cert
class Req(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","proposal","revision","bound_count","reserved0","reserved1","reserved2")]+[(z,C.c_uint64)for z in("evidence","join_id","provenance","envelope_identity")]+[("bound_identities",C.c_uint64*MAX),("envelope",C.POINTER(Envelope)),("bounds",C.POINTER(Bound))]
class Cert(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","accepted","status","evaluated","abstained","revision","source","count","bound_count","all_within","any_ambiguous","any_outside","complete_join","common_context","reserved")]+[(z,C.c_uint64)for z in("evidence","join_id","provenance","envelope_identity","envelope_id","residual_identity","residual_id","dataset","split","sensor","device","session","sequence","candidate","embodiment","space","clock","measured_time")]+[("bound_identities",C.c_uint64*MAX),("bound_ids",C.c_uint64*MAX),("axes",C.c_uint64*MAX),("units",C.c_uint32*MAX),("classification",C.c_uint32*MAX),("observed",C.c_double*MAX),("tolerances",C.c_double*MAX),("conformal_bounds",C.c_double*MAX),("true_lower",C.c_double*MAX),("true_upper",C.c_double*MAX)]
class Summary(C.Structure):
 _fields_=[(z,C.c_uint32)for z in("size","abi","status","accepted","evaluated","abstained","proposal","source","count","bound_count","all_within","any_ambiguous","any_outside","exchangeability","universal_coverage","sensor_calibrated","controller","runtime","hardware","execution","policy","safety")]+[(z,C.c_uint64)for z in("join_id","dataset","split","sensor","candidate")]
def identity(lib,x):return u.identity(lib,x)
def clone(x):return type(x).from_buffer_copy(bytes(x))
def envelope(lib):return u.call(lib,u.residual(lib))[1]
def variant(e,value,status=1):
 z=clone(e);z.observed[0]=value;z.status=status;z.all_within=1 if status==1 else 0;z.any_ambiguous=1 if status==2 else 0;z.any_outside=1 if status==3 else 0;return z
def bounds(lib,e,qs=(.1,.1),unsupported=-1):
 out=[]
 for i,q in enumerate(qs):
  raw=b.call(lib,[q],(1,2))[1] if i!=unsupported else b.call(lib,[1.,2.,3.,4.],(1,10))[1];z=clone(raw);z.source=e.source;z.dataset,z.split,z.sensor=60001,60002,60003;z.embodiment,z.space,z.axis,z.unit=e.embodiment,e.space,e.axes[i],e.units[i];out.append(z)
 return out
def call(lib,e,bs,expected=None,mutate=None):
 n=len(bs);arr=(Bound*n)(*bs)if n else None;ids=[identity(lib,x)for x in bs]if expected is None else expected;q=Req();q.size,q.abi,q.proposal,q.revision,q.bound_count=C.sizeof(Req),117,1,1,n;q.evidence,q.join_id,q.provenance,q.envelope_identity=45301,45302,45303,identity(lib,e)
 for i,v in enumerate(ids):q.bound_identities[i]=v
 q.envelope=C.pointer(e);q.bounds=C.cast(arr,C.POINTER(Bound))if arr is not None else C.POINTER(Bound)()
 if mutate:mutate(q)
 out,s=Cert(),Summary();C.memset(C.byref(out),0xA5,C.sizeof(out));C.memset(C.byref(s),0x5A,C.sizeof(s));before=bytes(out),bytes(s);rc=lib.wm_join_conformal_uncertainty(C.byref(q),C.byref(out),C.byref(s));return rc,out,s,before
def rejected(x):return x[0]!=0 and bytes(x[1])==x[3][0]and bytes(x[2])==x[3][1]
def main():
 lib=C.CDLL(str(DLL));lib.wm_join_conformal_uncertainty.restype=C.c_uint32;base=envelope(lib);within=call(lib,base,bounds(lib,base));boundary=call(lib,base,bounds(lib,base,(.5,.5)));amb_e=variant(base,.4,2);ambiguous=call(lib,amb_e,bounds(lib,amb_e,(.2,.1)));out_e=variant(base,1.,3);outside=call(lib,out_e,bounds(lib,out_e,(.1,.1)));math_ok=within[1].status==1 and boundary[1].status==1 and boundary[1].true_lower[0]==-.5 and boundary[1].true_upper[0]==.5 and ambiguous[1].status==2 and ambiguous[1].classification[0]==2 and outside[1].status==3 and outside[1].classification[0]==3
 unsupported=call(lib,base,bounds(lib,base,unsupported=0));partial=clone(base);partial.status=4;partial.evaluated=0;partial.abstained=1;partial.count=0;partial.candidate=0
 for f in("axes","units","classification","tolerances","observed","error_lower","error_upper","true_lower","true_upper"):
  a=getattr(partial,f)
  for i in range(MAX):a[i]=0
 upstream=call(lib,partial,[]);abstention=unsupported[0]==0 and unsupported[1].abstained and not unsupported[1].count and upstream[0]==0 and upstream[1].abstained
 good_bounds=bounds(lib,base);bad=[call(lib,base,good_bounds[:1]),call(lib,base,good_bounds,expected=[identity(lib,good_bounds[0])+1,identity(lib,good_bounds[1])])]
 for idx,field in ((1,"axis"),(1,"unit"),(1,"dataset"),(1,"split"),(1,"sensor"),(1,"source"),(1,"embodiment"),(1,"space")):
  bs=[clone(x)for x in good_bounds];setattr(bs[idx],field,getattr(bs[idx],field)+1);bad.append(call(lib,base,bs))
 malformed=[clone(x)for x in good_bounds];malformed[0].accepted=0;bad.append(call(lib,base,malformed));bad.append(call(lib,base,good_bounds,mutate=lambda q:setattr(q,"reserved0",1)));bad.append(call(lib,base,good_bounds,mutate=lambda q:q.bound_identities.__setitem__(q.bound_count,1)));refusal=all(rejected(x)for x in bad)
 arr=(Bound*2)(*good_bounds);q=Req();q.size,q.abi,q.proposal,q.revision,q.bound_count=C.sizeof(Req),117,1,1,2;q.evidence,q.join_id,q.provenance,q.envelope_identity=1,2,3,identity(lib,base)
 for i,z in enumerate(good_bounds):q.bound_identities[i]=identity(lib,z)
 q.envelope,q.bounds=C.pointer(base),C.cast(arr,C.POINTER(Bound));shared=C.create_string_buffer(max(C.sizeof(Cert),C.sizeof(Summary)));before=bytes(shared);alias=lib.wm_join_conformal_uncertainty(C.byref(q),C.cast(shared,C.POINTER(Cert)),C.cast(shared,C.POINTER(Summary)));alias_ok=alias==7 and bytes(shared)==before;deterministic=bytes(within[1])==bytes(call(lib,base,bounds(lib,base))[1]);authority=not any((within[2].exchangeability,within[2].universal_coverage,within[2].sensor_calibrated,within[2].controller,within[2].runtime,within[2].hardware,within[2].execution,within[2].policy,within[2].safety));metadata=json.loads((R/"build-round453/worldmodel-action-filter-metadata.json").read_text());suite=subprocess.run(["ctest","--test-dir",str(R/"build-round453"),"-C","Release","--output-on-failure"],capture_output=True,text=True);n=suite.stdout.count("   Passed")
 gates={"within_boundary_ambiguous_outside_symmetric_interval_math":bool(math_ok),"unsupported_bound_or_upstream_abstention_abstains":bool(abstention),"one_bound_per_ordered_axis_and_common_calibration_context":within[1].complete_join and within[1].common_context and within[1].bound_count==base.count,"hash_omission_axis_unit_dataset_split_sensor_source_body_space_malformed_tail_alias_reject_atomically":refusal and alias_ok,"deterministic_receipt":deterministic,"exchangeability_coverage_calibration_controller_policy_runtime_hardware_safety_execution_denied":authority,"package_metadata_abi117":metadata.get("package_version")=="1.17.0"and metadata.get("conformal_uncertainty_join_abi_version")==117,"native_suite_120_of_120":suite.returncode==0 and n==120};report={"round":453,"result":"PASS"if all(gates.values())else"FAIL","gates":gates,"refusal_codes":[x[0]for x in bad],"statistical_boundary":"complete conformal-bound lineage is proven; exchangeability and calibration data truth remain assumptions","native_tests":f"{n}/120","execution_authorized":False,"project_complete":False};(R/"data/round-453-conformal-uncertainty-join.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));return 0 if report["result"]=="PASS"else 1
if __name__=="__main__":raise SystemExit(main())
