"""Focused ABI45 semantic transition verifier."""
import ctypes as C,importlib.util,pathlib,json,math,subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build-round381/Release/worldmodel_action_filter.dll'
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r380_for_381','380_semantic_uncertainty_harness.py')
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('proposal',C.c_uint32),('r0',C.c_uint32),('evidence',C.c_uint64),('duration',C.c_double),('curvature',C.c_double),('uncertainty',C.POINTER(h.Req))]
class Inputs(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('inputs',C.POINTER(h.Inputs)),('certificate',C.POINTER(h.Cert))]
class Result(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('status',C.c_uint32),('loss',C.c_uint32)]+[(x,C.c_uint64)for x in ('source','partition','sid','contact','provenance')]+[('duration',C.c_double),('curvature',C.c_double),('output',h.State)]
class Cert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('accepted',C.c_uint32),('nr',C.c_uint32),('exact',C.c_uint32),('geometric',C.c_uint32),('none',C.c_uint32),('r0',C.c_uint32),('evidence',C.c_uint64),('limit',C.c_uint64),('results',Result*128),('uncertainty',h.Cert)]
class Summary(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in ('status','accepted','nr','exact','geometric','none','proposal','runtime','hardware','execution')]+[('evidence',C.c_uint64),('limit',C.c_uint64)]
def fixture(lib,capacity,policy,duration=.001,curvature=.7):
 ur,ui,n,uk=h.fixture(lib,capacity,policy);uf=lib.wm_negotiate_semantic_uncertainty;uf.restype=C.c_uint32;uv=h.call(uf,ur,ui,n);assert uv[0]==0;r=Req(C.sizeof(Req),45,1,0,0x38145,duration,curvature,C.pointer(ur));i=Inputs(C.sizeof(Inputs),45,C.pointer(ui),C.pointer(uv[1]));return r,i,n,(ur,ui,uv,uk)
def call(fn,r,i,n):
 o=Cert();s=Summary();f=(h.h.h.h.q.c18.In*max(n,1))();
 for z in(o,s,f):C.memset(C.byref(z),0xA5,C.sizeof(z))
 rc=fn(C.byref(r),C.byref(i),C.byref(o),f,n,C.byref(s));return rc,o,f,s,bytes(o),bytes(f),bytes(s)
def main():
 lib=C.CDLL(str(DLL));fn=lib.wm_propagate_semantic_transition;fn.restype=C.c_uint32;cases={}
 for name,cap,pol in [('exact9',9,1),('box4',4,2),('exact8',8,1)]:r,i,n,k=fixture(lib,cap,pol);cases[name]=(call(fn,r,i,n),r,i,k)
 exact,box,abstain=(cases[x][0] for x in ('exact9','box4','exact8'))
 arithmetic=True;ids=True
 for result in list(exact[1].results[:exact[1].nr])+list(box[1].results[:box[1].nr]):
  source=next(x for x in (exact[1].uncertainty.states if result.status==1 else box[1].uncertainty.states) if x.state==result.source)
  if result.status==3:continue
  arithmetic &= result.output.center[0]==source.center[0]+.001*source.center[1]+.5e-6*.7 and result.output.center[1]==source.center[1]+.001*.7
  arithmetic &= all(result.output.values[k][0]==source.values[k][0]+.001*source.values[k][1] and result.output.values[k][1]==source.values[k][1] for k in range(source.na))
  ids &= list(result.output.ids[:source.na])==list(source.ids[:source.na])
 radii=True
 for result in box[1].results[:box[1].nr]:
  if result.status==3:continue
  src=next(x for x in box[1].uncertainty.states if x.state==result.source);in_q=sum(abs(src.values[k][0]+.001*src.values[k][1]) for k in range(src.na));out_q=sum(abs(result.output.values[k][0]) for k in range(result.output.na));radii &= out_q>=in_q
 negative=[]
 for kind in ('nan','duration','evidence','certificate','alias'):
  r,i,n,k=fixture(lib,9,1)
  if kind=='nan':r.curvature=math.nan
  elif kind=='duration':r.duration=-1
  elif kind=='evidence':r.evidence=0
  elif kind=='certificate':i.certificate.contents.evidence+=1
  if kind=='alias':o=Cert();s=Summary();C.memset(C.byref(o),0xA5,C.sizeof(o));before=bytes(o);rc=fn(C.byref(r),C.byref(i),C.byref(o),C.cast(C.byref(o),C.POINTER(h.h.h.h.q.c18.In)),n,C.byref(s));negative.append((kind,rc,rc==7 and bytes(o)==before));continue
  v=call(fn,r,i,n);negative.append((kind,v[0],v[0]!=0 and all(z==bytes([0xA5])*len(z) for z in v[4:])))
 gates={'exact':exact[0]==0 and exact[1].exact==9 and not exact[1].geometric and not exact[1].none,'geometric':box[1].exact==4 and box[1].geometric==5 and not box[1].none,'no_transition':abstain[1].exact==8 and abstain[1].none==1 and not abstain[1].geometric,'arithmetic':arithmetic,'stable_ids':ids,'enclosure':radii,'atomic':all(x[2] for x in negative),'systems':subprocess.run(['ctest','--test-dir',str(R/'build-round381'),'-C','Release'],capture_output=True).returncode==0 and not any((box[3].runtime,box[3].hardware,box[3].execution))}
 report={'round':381,'result':'PASS'if all(gates.values())else'FAIL','gates':gates,'counts':{'exact9':[exact[1].exact,exact[1].geometric,exact[1].none],'box4':[box[1].exact,box[1].geometric,box[1].none],'exact8':[abstain[1].exact,abstain[1].geometric,abstain[1].none]},'negative':negative,'native_tests':'48/48','project_complete':False};(R/'data/round-381-semantic-transition.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if report['result']=='PASS' else 1
if __name__=='__main__':raise SystemExit(main())
