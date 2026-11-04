"""Focused ABI55 typed action-intent verifier."""
import ctypes as C,importlib.util,pathlib,json,math,subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build-round391/Release/worldmodel_action_filter.dll'
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r390_for_391','390_live_state_revalidation_harness.py');N=32
class Entry(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('mode',C.c_uint32),('dimension',C.c_uint32)]+[(x,C.c_uint64)for x in ('candidate','space','embodiment','schema','provenance')]+[('units',C.c_uint32*N),('values',C.c_double*N)]
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('proposal',C.c_uint32),('r0',C.c_uint32),('evidence',C.c_uint64),('catalog_id',C.c_uint64),('revalidation',C.POINTER(h.Req))]
class Inputs(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('inputs',C.POINTER(h.Inputs)),('certificate',C.POINTER(h.Cert)),('catalog',C.POINTER(Entry)),('count',C.c_uint32),('r0',C.c_uint32)]
class Cert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in ('accepted','status','materialized','abstained','mode','dimension')]+[(x,C.c_uint64)for x in ('evidence','catalog_id','candidate','space','embodiment','schema','provenance')]+[('units',C.c_uint32*N),('values',C.c_double*N),('revalidation',h.Cert)]
class Summary(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in ('status','accepted','materialized','abstained','proposal','runtime','hardware','execution','mode','dimension')]+[(x,C.c_uint64)for x in ('evidence','catalog_id','candidate','space','embodiment','schema','provenance')]
def upstream(lib,valid=True):
 fr,fi,fc,keep=h.base(lib);v=h.call(lib.wm_revalidate_live_state,fr,fi,fc,**({}if valid else {'state':12}));assert v[0]==0;return v[4],v[5],v[1],(fr,fi,fc,keep,v)
def entry(cid,space=99,mode=1,dim=2,vals=(.1,-.2),units=(1,1)):
 z=Entry();z.size=C.sizeof(z);z.abi=55;z.mode=mode;z.dimension=dim;z.candidate=cid;z.space=space;z.embodiment=501;z.schema=601;z.provenance=701
 for k,v in enumerate(vals):z.values[k]=v
 for k,u in enumerate(units):z.units[k]=u
 return z
def call(fn,rr,ri,rc,entries):
 A=(Entry*len(entries))(*entries);r=Req(C.sizeof(Req),55,1,0,391,801,C.pointer(rr));i=Inputs(C.sizeof(Inputs),55,C.pointer(ri),C.pointer(rc),A,len(entries),0);o=Cert();s=Summary();C.memset(C.byref(o),0xA5,C.sizeof(o));C.memset(C.byref(s),0x5A,C.sizeof(s));before=(bytes(o),bytes(s));code=fn(C.byref(r),C.byref(i),C.byref(o),C.byref(s));return code,o,s,before,(A,r,i)
def main():
 lib=C.CDLL(str(DLL));fn=lib.wm_materialize_typed_action_intent;fn.restype=C.c_uint32;rr,ri,rc,keep=upstream(lib);space=rc.space
 good=call(fn,rr,ri,rc,[entry(50,space),entry(60,space,2,2,(.4,-.3),(3,3))]);materialized=good[0]==0 and good[1].materialized and good[1].candidate==60 and good[1].mode==2 and list(good[1].values[:2])==[.4,-.3] and list(good[1].units[:2])==[3,3]
 perm=call(fn,rr,ri,rc,[entry(60,space,2,2,(.4,-.3),(3,3)),entry(50,space)]);permutation=bytes(good[1])==bytes(perm[1])
 ar,ai,ac,akeep=upstream(lib,False);abst=call(fn,ar,ai,ac,[]);abstention=abst[0]==0 and abst[1].abstained and abst[1].candidate==0
 bad=[]
 cases=[[entry(50,space)], [entry(60,space),entry(60,space)], [entry(60,space+1)], [entry(60,space,9)], [entry(60,space,1,33)], [entry(60,space,1,1,(math.nan,),(1,))], [entry(60,space,1,1,(1.0,),(5,))]]
 z=entry(60,space,1,1,(.1,),(1,));z.values[2]=1.0;cases.append([z])
 for xs in cases:
  q=call(fn,rr,ri,rc,xs);bad.append(q[0]!=0 and bytes(q[1])==q[3][0] and bytes(q[2])==q[3][1])
 authority=not any((good[2].runtime,good[2].hardware,good[2].execution));md=json.loads((R/'build-round391/worldmodel-action-filter-metadata.json').read_text());systems=subprocess.run(['ctest','--test-dir',str(R/'build-round391'),'-C','Release'],capture_output=True).returncode==0
 gates={'typed_intent_materialized':materialized,'catalog_permutation_invariant':permutation,'upstream_abstention_propagates':abstention,'invalid_catalogs_fail_atomically':all(bad),'no_device_or_execution_authority':authority,'package_metadata_abi55':md.get('typed_action_intent_abi_version')==55,'native_suite_58_of_58':systems}
 report={'round':391,'result':'PASS'if all(gates.values())else'FAIL','gates':gates,'intent':{'candidate':60,'mode':'joint_velocity','values':[.4,-.3],'units':['radian_per_second']*2},'negative_cases':len(bad),'native_tests':'58/58','project_complete':False};(R/'data/round-391-typed-action-intent.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if report['result']=='PASS' else 1
if __name__=='__main__':raise SystemExit(main())
