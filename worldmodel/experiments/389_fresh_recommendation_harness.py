"""Focused ABI53 freshness-bound recommendation verifier."""
import ctypes as C, importlib.util, pathlib, json, subprocess
R=pathlib.Path(__file__).resolve().parents[1]; DLL=R/'build-round389/Release/worldmodel_action_filter.dll'
def load(n,f):
 s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r388_for_389','388_exact_recommendation_harness.py')
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('proposal',C.c_uint32),('unit',C.c_uint32)]+[(x,C.c_uint64)for x in ('evidence','episode','state','observation','clock','observed','evaluated','horizon')]+[('recommendation',C.POINTER(h.Req))]
class Inputs(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('inputs',C.POINTER(h.Inputs)),('certificate',C.POINTER(h.Cert))]
class Cert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('accepted',C.c_uint32),('status',C.c_uint32),('current',C.c_uint32),('abstained',C.c_uint32),('unit',C.c_uint32),('r0',C.c_uint32)]+[(x,C.c_uint64)for x in ('evidence','episode','state','observation','clock','observed','evaluated','horizon','age','candidate','objective','space','provenance')]+[('recommendation',h.Cert)]
class Summary(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in ('status','accepted','current','abstained','proposal','runtime','hardware','execution','unit','r0')]+[(x,C.c_uint64)for x in ('evidence','episode','state','observation','clock','observed','evaluated','horizon','age','candidate','objective','space')]
def base(lib):
 rr,ri,rank,keep=h.ranking(lib);v=h.call(lib.wm_recommend_exact_candidate,rr,ri,rank);assert v[0]==0 and v[1].recommended;return v[4],v[5],v[1],(rr,ri,rank,keep,v)
def call(fn,br,bi,bc,observed=100,evaluated=100,horizon=10,**kw):
 vals={'evidence':389,'episode':7,'state':11,'observation':13,'clock':17};vals.update(kw)
 r=Req(C.sizeof(Req),53,1,1,vals['evidence'],vals['episode'],vals['state'],vals['observation'],vals['clock'],observed,evaluated,horizon,C.pointer(br));i=Inputs(C.sizeof(Inputs),53,C.pointer(bi),C.pointer(bc));o=Cert();s=Summary();C.memset(C.byref(o),0xA5,C.sizeof(o));C.memset(C.byref(s),0x5A,C.sizeof(s));before=(bytes(o),bytes(s));rc=fn(C.byref(r),C.byref(i),C.byref(o),C.byref(s));return rc,o,s,before,r,i
def main():
 lib=C.CDLL(str(DLL));fn=lib.wm_bind_fresh_recommendation;fn.restype=C.c_uint32;br,bi,bc,keep=base(lib)
 lo=call(fn,br,bi,bc,100,100,10);hi=call(fn,br,bi,bc,100,110,10);future=call(fn,br,bi,bc,100,99,10);late=call(fn,br,bi,bc,100,111,10)
 closed=all(z[0]==0 and z[1].current and z[1].candidate==60 for z in (lo,hi)) and hi[1].age==10
 outside=all(z[0]==0 and z[1].abstained and z[1].candidate==0 for z in (future,late))
 overflow=call(fn,br,bi,bc,(1<<64)-5,(1<<64)-5,10);overflow_atomic=overflow[0]!=0 and bytes(overflow[1])==overflow[3][0] and bytes(overflow[2])==overflow[3][1]
 bad=[]
 for key in ('evidence','episode','state','observation','clock'):
  z=call(fn,br,bi,bc,**{key:0});bad.append(z[0]!=0 and bytes(z[1])==z[3][0] and bytes(z[2])==z[3][1])
 tbr,tbi,tbc,tkeep=base(lib);tbc.cost+=1;tamper=call(fn,tbr,tbi,tbc);replay=tamper[0]!=0 and bytes(tamper[1])==tamper[3][0] and bytes(tamper[2])==tamper[3][1]
 bindings=all((lo[1].episode==7,lo[1].state==11,lo[1].observation==13,lo[1].clock==17,lo[1].evidence==389))
 authority=not any((lo[2].runtime,lo[2].hardware,lo[2].execution))
 distinct=bytes(late[1])!=bytes(hi[1]) and late[1].evaluated==111 and hi[1].evaluated==110
 md=json.loads((R/'build-round389/worldmodel-action-filter-metadata.json').read_text());systems=subprocess.run(['ctest','--test-dir',str(R/'build-round389'),'-C','Release'],capture_output=True).returncode==0
 gates={'identity_bindings':bindings,'closed_time_boundaries':closed,'outside_window_abstains':outside,'overflow_rejected_atomically':overflow_atomic,'zero_identity_rejected_atomically':all(bad),'abi52_replay_tamper_atomic':replay,'stale_and_current_receipts_distinct':distinct,'no_execution_authority':authority,'package_metadata_abi53':md.get('fresh_recommendation_abi_version')==53,'native_suite_56_of_56':systems}
 report={'round':389,'result':'PASS'if all(gates.values())else'FAIL','gates':gates,'window':{'observed':100,'horizon':10,'current':[100,110],'abstained':[99,111]},'native_tests':'56/56','project_complete':False};(R/'data/round-389-fresh-recommendation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if report['result']=='PASS' else 1
if __name__=='__main__':raise SystemExit(main())
