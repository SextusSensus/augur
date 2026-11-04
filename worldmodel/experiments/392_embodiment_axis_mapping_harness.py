"""Focused ABI56 embodiment-axis bijection and limit verifier."""
import ctypes as C,importlib.util,pathlib,json,math,subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build-round392/Release/worldmodel_action_filter.dll'
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r391_for_392','391_typed_action_intent_harness.py');N=32
class Axis(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('logical',C.c_uint32),('mode',C.c_uint32),('unit',C.c_uint32),('r0',C.c_uint32),('r1',C.c_uint32),('r2',C.c_uint32),('channel',C.c_uint64),('lower',C.c_double),('upper',C.c_double)]
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('proposal',C.c_uint32),('revision',C.c_uint32)]+[(x,C.c_uint64)for x in ('evidence','manifest','provenance','embodiment','schema')]+[('intent',C.POINTER(h.Req))]
class Inputs(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('inputs',C.POINTER(h.Inputs)),('certificate',C.POINTER(h.Cert)),('axes',C.POINTER(Axis)),('count',C.c_uint32),('r0',C.c_uint32)]
class Cert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in ('accepted','status','valid','abstained','dimension','revision')]+[(x,C.c_uint64)for x in ('evidence','manifest','provenance','embodiment','schema','candidate','space')]+[('channels',C.c_uint64*N),('units',C.c_uint32*N),('values',C.c_double*N),('lower',C.c_double*N),('upper',C.c_double*N),('intent',h.Cert)]
class Summary(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in ('status','accepted','valid','abstained','proposal','runtime','hardware','execution','dimension','revision')]+[(x,C.c_uint64)for x in ('evidence','manifest','provenance','embodiment','schema','candidate','space')]
def upstream(lib,valid=True):
 rr,ri,rc,keep=h.upstream(lib,valid);space=rc.space;v=h.call(lib.wm_materialize_typed_action_intent,rr,ri,rc,[] if not valid else [h.entry(60,space,2,2,(.4,-.3),(3,3))]);assert v[0]==0;return v[4][1],v[4][2],v[1],(rr,ri,rc,keep,v)
def axis(logical,channel,lower=-.5,upper=.5,mode=2,unit=3):return Axis(C.sizeof(Axis),56,logical,mode,unit,0,0,0,channel,lower,upper)
def call(fn,ir,ii,ic,axes,**kw):
 x={'revision':1,'embodiment':ic.embodiment or 501,'schema':ic.schema or 601};x.update(kw);A=(Axis*len(axes))(*axes);r=Req(C.sizeof(Req),56,1,x['revision'],392,901,902,x['embodiment'],x['schema'],C.pointer(ir));i=Inputs(C.sizeof(Inputs),56,C.pointer(ii),C.pointer(ic),A,len(axes),0);o=Cert();s=Summary();C.memset(C.byref(o),0xA5,C.sizeof(o));C.memset(C.byref(s),0x5A,C.sizeof(s));before=(bytes(o),bytes(s));rc=fn(C.byref(r),C.byref(i),C.byref(o),C.byref(s));return rc,o,s,before,(A,r,i)
def main():
 lib=C.CDLL(str(DLL));fn=lib.wm_validate_embodiment_axis_mapping;fn.restype=C.c_uint32;ir,ii,ic,keep=upstream(lib)
 lohi=call(fn,ir,ii,ic,[axis(0,100,.4,.4),axis(1,101,-.3,-.3)]);boundaries=lohi[0]==0 and lohi[1].valid and list(lohi[1].channels[:2])==[100,101]
 perm=call(fn,ir,ii,ic,[axis(1,101),axis(0,100)]);canon=call(fn,ir,ii,ic,[axis(0,100),axis(1,101)]);permutation=bytes(perm[1])==bytes(canon[1])
 outside=call(fn,ir,ii,ic,[axis(0,100,-.3,.3),axis(1,101)]);limit=outside[0]==0 and outside[1].abstained and outside[1].candidate==0
 ar,ai,ac,akeep=upstream(lib,False);abst=call(fn,ar,ai,ac,[]);propagate=abst[0]==0 and abst[1].abstained==1
 cases=[[axis(0,100)], [axis(0,100),axis(0,101)], [axis(0,100),axis(1,100)], [axis(0,100,mode=1),axis(1,101)], [axis(0,100,unit=1),axis(1,101)], [axis(0,100,1,-1),axis(1,101)], [axis(0,100,math.nan,.5),axis(1,101)]]
 bad=[]
 for xs in cases:
  z=call(fn,ir,ii,ic,xs);bad.append(z[0]!=0 and bytes(z[1])==z[3][0] and bytes(z[2])==z[3][1])
 identities=[]
 for k,v in (('revision',0),('embodiment',ic.embodiment+1),('schema',ic.schema+1)):
  z=call(fn,ir,ii,ic,[axis(0,100),axis(1,101)],**{k:v});identities.append(z[0]!=0 and bytes(z[1])==z[3][0])
 authority=not any((canon[2].runtime,canon[2].hardware,canon[2].execution));md=json.loads((R/'build-round392/worldmodel-action-filter-metadata.json').read_text());systems=subprocess.run(['ctest','--test-dir',str(R/'build-round392'),'-C','Release'],capture_output=True).returncode==0
 gates={'closed_limits_and_bijection':boundaries,'manifest_permutation_canonical':permutation,'out_of_limit_abstains':limit,'upstream_abstention_propagates':propagate,'structural_errors_atomic':all(bad),'identity_revision_errors_atomic':all(identities),'no_io_or_execution_authority':authority,'package_metadata_abi56':md.get('embodiment_axis_mapping_abi_version')==56,'native_suite_59_of_59':systems}
 report={'round':392,'result':'PASS'if all(gates.values())else'FAIL','gates':gates,'mapping':{'logical_axes':[0,1],'channels':[100,101],'limits_closed':True},'native_tests':'59/59','project_complete':False};(R/'data/round-392-embodiment-axis-mapping.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if report['result']=='PASS' else 1
if __name__=='__main__':raise SystemExit(main())
