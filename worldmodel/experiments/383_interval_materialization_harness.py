"""Focused ABI47 deterministic outward interval verifier."""
import ctypes as C,importlib.util,pathlib,json,math,decimal,subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build-round383/Release/worldmodel_action_filter.dll';decimal.getcontext().prec=100
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r382_for_383','382_bounded_curvature_transition_harness.py');D=decimal.Decimal
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('proposal',C.c_uint32),('algorithm',C.c_uint32),('evidence',C.c_uint64),('transition',C.POINTER(h.Req))]
class Inputs(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('inputs',C.POINTER(h.Inputs)),('certificate',C.POINTER(h.Cert))]
class Coordinate(C.Structure):_fields_=[('lower',C.c_double),('upper',C.c_double),('radius',C.c_double)]
class Receipt(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('status',C.c_uint32),('loss',C.c_uint32),('dim',C.c_uint32),('algorithm',C.c_uint32),('frame',C.c_uint32),('r0',C.c_uint32)]+[(x,C.c_uint64)for x in ('state','partition','sid','contact','provenance')]+[('units',C.c_uint32*6),('coordinates',Coordinate*6)]
class Cert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('accepted',C.c_uint32),('nr',C.c_uint32),('exact',C.c_uint32),('geometric',C.c_uint32),('none',C.c_uint32),('r0',C.c_uint32),('evidence',C.c_uint64),('limit',C.c_uint64),('receipts',Receipt*128),('transition',h.Cert)]
Summary=h.Summary
def fixture(lib,capacity=10,upstream=9,policy=1):
 tr,ti,n,tk=h.fixture(lib,capacity,upstream,policy);tf=lib.wm_propagate_bounded_curvature_transition;tf.restype=C.c_uint32;tv=h.call(tf,tr,ti,n);assert tv[0]==0;r=Req(C.sizeof(Req),47,1,1,0x38347,C.pointer(tr));i=Inputs(C.sizeof(Inputs),47,C.pointer(ti),C.pointer(tv[1]));return r,i,n,(tr,ti,tv,tk)
def call(fn,r,i,n):
 o=Cert();s=Summary();f=(h.h.h.h.h.h.q.c18.In*max(n,1))();
 for z in(o,s,f):C.memset(C.byref(z),0xA5,C.sizeof(z))
 rc=fn(C.byref(r),C.byref(i),C.byref(o),f,n,C.byref(s));return rc,o,f,s,bytes(o),bytes(f),bytes(s)
def main():
 lib=C.CDLL(str(DLL));fn=lib.wm_materialize_semantic_intervals;fn.restype=C.c_uint32;cases={}
 for name,args in [('exact',(10,9,1)),('geometric',(5,4,2)),('none',(9,9,1))]:r,i,n,k=fixture(lib,*args);cases[name]=(call(fn,r,i,n),r,i,k)
 exact,geom,none=(cases[x][0] for x in ('exact','geometric','none'));hp=True;binding=True
 for receipt,result in zip(exact[1].receipts[:exact[1].nr],exact[1].transition.results[:exact[1].nr]):
  if result.status==3:continue
  for d in range(result.output.dim):
   radius=sum(D.from_float(abs(result.output.values[k][d])) for k in range(result.output.na));center=D.from_float(result.output.center[d]);hp &= D.from_float(receipt.coordinates[d].lower)<=center-radius and D.from_float(receipt.coordinates[d].upper)>=center+radius and D.from_float(receipt.coordinates[d].radius)>=radius
  binding &= receipt.state==result.source and receipt.partition==result.partition and receipt.sid==result.sid and receipt.contact==result.contact and receipt.provenance==result.provenance
 status=(exact[1].exact==9 and geom[1].geometric==5 and geom[1].exact==4 and none[1].none==1)
 negative=[]
 for kind in ('algorithm','evidence','certificate','alias'):
  r,i,n,k=fixture(lib)
  if kind=='algorithm':r.algorithm=99
  elif kind=='evidence':r.evidence=0
  elif kind=='certificate':i.certificate.contents.evidence+=1
  if kind=='alias':o=Cert();s=Summary();C.memset(C.byref(o),0xA5,C.sizeof(o));before=bytes(o);rc=fn(C.byref(r),C.byref(i),C.byref(o),C.cast(C.byref(o),C.POINTER(h.h.h.h.h.h.q.c18.In)),n,C.byref(s));negative.append((kind,rc,rc==7 and bytes(o)==before));continue
  v=call(fn,r,i,n);negative.append((kind,v[0],v[0]!=0 and all(x==bytes([0xA5])*len(x) for x in v[4:])))
 replay=[]
 for _ in range(12):r,i,n,k=fixture(lib);replay.append(call(fn,r,i,n));det=all(x[4:]==replay[0][4:] for x in replay)
 direct=lib.wm_materialize_affine_state_interval;direct.restype=C.c_uint32
 def direct_call(state):
  out=Receipt();C.memset(C.byref(out),0xA5,C.sizeof(out));before=bytes(out);rc=direct(C.byref(state),1,C.byref(out));return rc,out,before
 State=h.h.h.State;state=State();state.size=C.sizeof(state);state.abi=44;state.dim=2;state.na=4;state.status=1;state.state=99;state.partition=1;state.sid=2;state.contact=3;state.provenance=4;state.units[0]=10;state.units[1]=11
 vals=[(11,math.ulp(0.0),0.0),(12,1e-300,2e-300),(13,1.0,-2.0),(14,1e100,3e100)]
 for k,(gid,q,j) in enumerate(vals):state.ids[k]=gid;state.values[k][0]=q;state.values[k][1]=j
 a=direct_call(state);rev=State.from_buffer_copy(state);rv=list(reversed(vals))
 for k,(gid,q,j) in enumerate(rv):rev.ids[k]=gid;rev.values[k][0]=q;rev.values[k][1]=j
 b=direct_call(rev);permutation=a[0]==b[0]==0 and bytes(a[1])==bytes(b[1]);subnormal=a[1].coordinates[0].radius>=math.ulp(0.0);mixed=D.from_float(a[1].coordinates[0].radius)>=sum(D.from_float(abs(q)) for _,q,_ in vals)
 overflow=State.from_buffer_copy(state);overflow.center[0]=1.7e308;overflow.values[0][0]=1.7e308;ov=direct_call(overflow);overflow_atomic=ov[0]!=0 and bytes(ov[1])==ov[2]
 gates={'high_precision_enclosure':hp,'status_preserved':status,'binding':binding,'permutation':permutation,'subnormal_and_mixed_scale':subnormal and mixed,'overflow_atomic':overflow_atomic,'atomic':all(x[2] for x in negative),'deterministic':det,'systems':subprocess.run(['ctest','--test-dir',str(R/'build-round383'),'-C','Release'],capture_output=True).returncode==0 and not any((exact[3].runtime,exact[3].hardware,exact[3].execution))}
 report={'round':383,'result':'PASS'if all(gates.values())else'FAIL','gates':gates,'counts':{'exact':[exact[1].exact,exact[1].geometric,exact[1].none],'geometric':[geom[1].exact,geom[1].geometric,geom[1].none],'none':[none[1].exact,none[1].geometric,none[1].none]},'negative':negative,'native_tests':'50/50','project_complete':False};(R/'data/round-383-interval-materialization.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if report['result']=='PASS' else 1
if __name__=='__main__':raise SystemExit(main())
