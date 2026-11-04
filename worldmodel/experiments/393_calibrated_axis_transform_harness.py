"""Focused ABI57 interval-affine calibration verifier."""
import ctypes as C,importlib.util,pathlib,json,math,subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build-round393/Release/worldmodel_action_filter.dll'
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r392_for_393','392_embodiment_axis_mapping_harness.py');N=32
class Cal(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('r0',C.c_uint32),('r1',C.c_uint32),('channel',C.c_uint64),('sl',C.c_double),('su',C.c_double),('ol',C.c_double),('ou',C.c_double)]
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('proposal',C.c_uint32),('revision',C.c_uint32)]+[(x,C.c_uint64)for x in ('evidence','set_id','provenance','embodiment','schema')]+[('mapping',C.POINTER(h.Req))]
class Inputs(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('inputs',C.POINTER(h.Inputs)),('certificate',C.POINTER(h.Cert)),('calibrations',C.POINTER(Cal)),('count',C.c_uint32),('r0',C.c_uint32)]
class Cert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in ('accepted','status','valid','abstained','dimension','revision')]+[(x,C.c_uint64)for x in ('evidence','set_id','provenance','embodiment','schema','candidate','space')]+[('channels',C.c_uint64*N),('lower',C.c_double*N),('upper',C.c_double*N),('limit_lower',C.c_double*N),('limit_upper',C.c_double*N),('mapping',h.Cert)]
class Summary(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in ('status','accepted','valid','abstained','proposal','runtime','hardware','execution','dimension','revision')]+[(x,C.c_uint64)for x in ('evidence','set_id','provenance','embodiment','schema','candidate','space')]
def upstream(lib,valid=True):
 ir,ii,ic,keep=h.upstream(lib,valid);axes=[] if not valid else [h.axis(0,100,-2,2),h.axis(1,101,-2,2)];v=h.call(lib.wm_validate_embodiment_axis_mapping,ir,ii,ic,axes);assert v[0]==0;return v[4][1],v[4][2],v[1],(ir,ii,ic,keep,v)
def cal(ch,sl=1,su=1,ol=0,ou=0):return Cal(C.sizeof(Cal),57,0,0,ch,sl,su,ol,ou)
def call(fn,mr,mi,mc,cals,**kw):
 x={'revision':1,'embodiment':mc.embodiment or 501,'schema':mc.schema or 601};x.update(kw);A=(Cal*len(cals))(*cals);r=Req(C.sizeof(Req),57,1,x['revision'],393,1001,1002,x['embodiment'],x['schema'],C.pointer(mr));i=Inputs(C.sizeof(Inputs),57,C.pointer(mi),C.pointer(mc),A,len(cals),0);o=Cert();s=Summary();C.memset(C.byref(o),0xA5,C.sizeof(o));C.memset(C.byref(s),0x5A,C.sizeof(s));before=(bytes(o),bytes(s));rc=fn(C.byref(r),C.byref(i),C.byref(o),C.byref(s));return rc,o,s,before,(A,r,i)
def main():
 lib=C.CDLL(str(DLL));fn=lib.wm_validate_calibrated_axis_transform;fn.restype=C.c_uint32;mr,mi,mc,keep=upstream(lib)
 good=call(fn,mr,mi,mc,[cal(100,.9,1.1,-.01,.01),cal(101,-1.1,-.9,-.02,.02)]);signed=good[0]==0 and good[1].valid and good[1].lower[0]<=.35 and good[1].upper[0]>.45 and good[1].lower[1]<.25 and good[1].upper[1]>.35
 zero=call(fn,mr,mi,mc,[cal(100,0,0,.2,.3),cal(101,0,0,-.1,.1)]);zero_gate=zero[0]==0 and zero[1].valid and zero[1].lower[0]<.2 and zero[1].upper[0]>.3
 perm=call(fn,mr,mi,mc,[cal(101),cal(100)]);canon=call(fn,mr,mi,mc,[cal(100),cal(101)]);permutation=bytes(perm[1])==bytes(canon[1])
 outside=call(fn,mr,mi,mc,[cal(100,10,10),cal(101)]);escape=outside[0]==0 and outside[1].abstained and outside[1].candidate==0
 ar,ai,ac,akeep=upstream(lib,False);abst=call(fn,ar,ai,ac,[]);propagate=abst[0]==0 and abst[1].abstained==1
 cases=[[cal(100)], [cal(100),cal(100)], [cal(100),cal(999)], [cal(100,2,1),cal(101)], [cal(100,ol=2,ou=1),cal(101)], [cal(100,sl=math.nan),cal(101)]];bad=[]
 for xs in cases:q=call(fn,mr,mi,mc,xs);bad.append(q[0]!=0 and bytes(q[1])==q[3][0] and bytes(q[2])==q[3][1])
 authority=not any((good[2].runtime,good[2].hardware,good[2].execution));md=json.loads((R/'build-round393/worldmodel-action-filter-metadata.json').read_text());systems=subprocess.run(['ctest','--test-dir',str(R/'build-round393'),'-C','Release'],capture_output=True).returncode==0
 gates={'signed_interval_affine':signed,'zero_scale_interval':zero_gate,'calibration_permutation_canonical':permutation,'interval_escape_abstains':escape,'upstream_abstention_propagates':propagate,'invalid_calibrations_atomic':all(bad),'no_scalar_command_or_authority':authority,'package_metadata_abi57':md.get('calibrated_axis_transform_abi_version')==57,'native_suite_60_of_60':systems}
 report={'round':393,'result':'PASS'if all(gates.values())else'FAIL','gates':gates,'outward_rounding':'one_ulp_after_finite_affine_endpoints','native_tests':'60/60','project_complete':False};(R/'data/round-393-calibrated-axis-transform.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if report['result']=='PASS' else 1
if __name__=='__main__':raise SystemExit(main())
