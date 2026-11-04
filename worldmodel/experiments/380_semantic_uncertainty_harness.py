"""ABI44 native semantic uncertainty negotiation verifier."""
import ctypes as C,importlib.util,pathlib,json,subprocess,hashlib,time,statistics
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build-round380/Release/worldmodel_action_filter.dll'
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r378_for_380','378_nine_axis_projection_harness.py')
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('proposal',C.c_uint32),('policy',C.c_uint32),('capacity',C.c_uint32),('r0',C.c_uint32),('r1',C.c_uint32),('r2',C.c_uint32),('evidence',C.c_uint64),('projection',C.POINTER(h.Req))]
class Inputs(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('inputs',C.POINTER(h.Inputs)),('certificate',C.POINTER(h.Cert))]
class State(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('dim',C.c_uint32),('na',C.c_uint32),('status',C.c_uint32),('loss',C.c_uint32),('frame',C.c_uint32),('r0',C.c_uint32)]+[(x,C.c_uint64)for x in ('state','partition','sid','contact','provenance')]+[('center',C.c_double*6),('units',C.c_uint32*6),('ids',C.c_uint64*16),('values',(C.c_double*6)*16)]
class Receipt(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('status',C.c_uint32),('loss',C.c_uint32),('state',C.c_uint64),('nin',C.c_uint32),('nout',C.c_uint32),('kept',C.c_uint32),('discarded',C.c_uint32),('kept_ids',C.c_uint64*16),('discarded_ids',C.c_uint64*16),('replacement_ids',C.c_uint64*6),('rin',C.c_double*6),('rout',C.c_double*6),('replacement',C.c_double*6)]
class Cert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('accepted',C.c_uint32),('ns',C.c_uint32),('exact',C.c_uint32),('coarsened',C.c_uint32),('abstained',C.c_uint32),('r0',C.c_uint32),('evidence',C.c_uint64),('limit',C.c_uint64),('states',State*128),('receipts',Receipt*128),('projection',h.Cert)]
class Summary(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in ('status','accepted','ns','exact','coarsened','abstained','proposal','runtime','hardware','execution')]+[('evidence',C.c_uint64),('limit',C.c_uint64)]
def fixture(lib,capacity=9,policy=1):
 rf=lib.wm_reconstruct_full_lineage_mesh;rf.restype=C.c_uint32;rr,ri,n,nested_keep=h.h.fixture(lib);base=h.h.invoke(rf,rr,ri,n)[1];pr=h.Req(C.sizeof(h.Req),43,1,0,0x37843,C.pointer(rr));pi=h.Inputs(C.sizeof(h.Inputs),43,C.pointer(ri),C.pointer(base));po=h.Cert();ps=h.Summary();f=(h.h.h.q.c18.In*n)();pf=lib.wm_project_nine_axis_semantics;pf.restype=C.c_uint32;assert pf(C.byref(pr),C.byref(pi),C.byref(po),f,n,C.byref(ps))==0;r=Req(C.sizeof(Req),44,1,policy,capacity,0,0,0,0x38044,C.pointer(pr));i=Inputs(C.sizeof(Inputs),44,C.pointer(pi),C.pointer(po));return r,i,n,(rr,ri,base,pr,pi,po,nested_keep)
def call(fn,r,i,n):
 o=Cert();s=Summary();f=(h.h.h.q.c18.In*max(n,1))();
 for z in(o,s,f):C.memset(C.byref(z),0xA5,C.sizeof(z))
 rc=fn(C.byref(r),C.byref(i),C.byref(o),f,n,C.byref(s));return rc,o,f,s,bytes(o),bytes(f),bytes(s)
def main():
 lib=C.CDLL(str(DLL));fn=lib.wm_negotiate_semantic_uncertainty;fn.restype=C.c_uint32
 valid={};
 for name,cap,policy in [('exact9',9,1),('exact8',8,1),('box4',4,2)]:
  r,i,n,k=fixture(lib,cap,policy);valid[name]=call(fn,r,i,n)
 e9,e8,b4=(valid[x] for x in ('exact9','exact8','box4'))
 geometry=all(q.rout[d]>=q.rin[d] for q in b4[1].receipts[:b4[1].ns] for d in range(2))
 receipts=all(q.discarded==len(set(q.discarded_ids[:q.discarded])) and q.kept+q.discarded==q.nin for q in b4[1].receipts[:b4[1].ns])
 statuses=all(sum((z.status==1,z.status==2,z.status==3))==1 for z in b4[1].states[:b4[1].ns])
 negative=[]
 for kind in ('policy','capacity','evidence','certificate','alias'):
  r,i,n,k=fixture(lib)
  if kind=='policy':r.policy=99
  elif kind=='capacity':r.capacity=0
  elif kind=='evidence':r.evidence=0
  elif kind=='certificate':i.certificate.contents.evidence+=1
  if kind=='alias':
   o=Cert();s=Summary();C.memset(C.byref(o),0xA5,C.sizeof(o));before=bytes(o);rc=fn(C.byref(r),C.byref(i),C.byref(o),C.cast(C.byref(o),C.POINTER(h.h.h.q.c18.In)),n,C.byref(s));negative.append((kind,rc,rc==7 and bytes(o)==before));continue
  v=call(fn,r,i,n);negative.append((kind,v[0],v[0]!=0 and all(x==bytes([0xA5])*len(x) for x in v[4:])))
 replay=[call(fn,*fixture(lib)[:3]) for _ in range(12)];det=all(x[4:]==replay[0][4:] for x in replay);meta=json.loads((R/'build-round380/worldmodel-action-filter-metadata.json').read_text());ct=subprocess.run(['ctest','--test-dir',str(R/'build-round380'),'-C','Release'],capture_output=True,text=True);source=(R/'native/worldmodel_semantic_uncertainty.cpp').read_bytes();times=[]
 for _ in range(24):r,i,n,k=fixture(lib,4,2);t=time.perf_counter_ns();call(fn,r,i,n);times.append(time.perf_counter_ns()-t)
 gates={'exact9':e9[0]==0 and e9[1].exact==9 and not e9[1].coarsened and not e9[1].abstained,'exact8':e8[1].exact==8 and e8[1].abstained==1 and not e8[1].coarsened,'box4':b4[1].exact==4 and b4[1].coarsened==5 and not b4[1].abstained,'geometry':geometry,'receipts':receipts,'exclusive':statuses,'atomic':all(x[2] for x in negative),'systems':det and ct.returncode==0 and '47/47' in ct.stdout and meta['package_version']=='0.44.0' and meta['semantic_uncertainty_abi_version']==44 and not any((b4[3].runtime,b4[3].hardware,b4[3].execution)) and all(x not in source.decode() for x in ('new ','malloc(','calloc(','free('))}
 report={'round':380,'result':'PASS'if all(gates.values())else'FAIL','gates':gates,'counts':{'exact9':[e9[1].exact,e9[1].coarsened,e9[1].abstained],'exact8':[e8[1].exact,e8[1].coarsened,e8[1].abstained],'box4':[b4[1].exact,b4[1].coarsened,b4[1].abstained]},'negative':negative,'timing_ns':{'median':int(statistics.median(times)),'maximum':max(times),'wcet':False},'source_sha256':hashlib.sha256(source).hexdigest(),'project_complete':False};(R/'data/round-380-semantic-uncertainty.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if report['result']=='PASS' else 1
if __name__=='__main__':raise SystemExit(main())
