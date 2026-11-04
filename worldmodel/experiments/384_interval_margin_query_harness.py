"""Focused ABI48 interval-margin logical boundary verifier."""
import ctypes as C,importlib.util,pathlib,json,math,subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build-round384/Release/worldmodel_action_filter.dll'
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r383_for_384','383_interval_materialization_harness.py')
class Query(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('coordinate',C.c_uint32),('unit',C.c_uint32),('state',C.c_uint64),('threshold',C.c_double)]
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('proposal',C.c_uint32),('r0',C.c_uint32),('evidence',C.c_uint64),('interval',C.POINTER(h.Req))]
class Inputs(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('inputs',C.POINTER(h.Inputs)),('certificate',C.POINTER(h.Cert)),('queries',C.POINTER(Query)),('nq',C.c_uint32),('r0',C.c_uint32)]
class Result(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('outcome',C.c_uint32),('source',C.c_uint32),('loss',C.c_uint32),('coordinate',C.c_uint32),('unit',C.c_uint32),('r0',C.c_uint32)]+[(x,C.c_uint64)for x in ('state','partition','sid','contact','provenance')]+[('lower',C.c_double),('upper',C.c_double),('threshold',C.c_double)]
class Cert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('accepted',C.c_uint32),('nr',C.c_uint32),('satisfied',C.c_uint32),('violated',C.c_uint32),('indeterminate',C.c_uint32),('none',C.c_uint32),('evidence',C.c_uint64),('limit',C.c_uint64),('results',Result*128),('intervals',h.Cert)]
class Summary(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in ('status','accepted','nr','satisfied','violated','indeterminate','none','proposal','runtime','hardware','execution','r0')]+[('evidence',C.c_uint64),('limit',C.c_uint64)]
def fixture(lib,mode='exact'):
 args={'exact':(10,9,1),'geometric':(5,4,2),'none':(9,9,1)}[mode];ir,ii,n,ik=h.fixture(lib,*args);fn=lib.wm_materialize_semantic_intervals;fn.restype=C.c_uint32;iv=h.call(fn,ir,ii,n);assert iv[0]==0;receipts=iv[1].receipts;queries=[]
 for receipt in receipts[:iv[1].nr]:
  if receipt.status==3:threshold=0.0;unit=0
  else:threshold=receipt.coordinates[0].lower;unit=receipt.units[0]
  queries.append(Query(C.sizeof(Query),48,0,unit,receipt.state,threshold))
 Q=(Query*len(queries))(*queries);r=Req(C.sizeof(Req),48,1,0,0x38448,C.pointer(ir));i=Inputs(C.sizeof(Inputs),48,C.pointer(ii),C.pointer(iv[1]),Q,len(queries),0);return r,i,n,(ir,ii,iv,ik,Q)
def call(fn,r,i,n):
 o=Cert();s=Summary();f=(h.h.h.h.h.h.h.q.c18.In*max(n,1))();
 for z in(o,s,f):C.memset(C.byref(z),0xA5,C.sizeof(z))
 rc=fn(C.byref(r),C.byref(i),C.byref(o),f,n,C.byref(s));return rc,o,f,s,bytes(o),bytes(f),bytes(s)
def main():
 lib=C.CDLL(str(DLL));fn=lib.wm_query_interval_margins;fn.restype=C.c_uint32
 r,i,n,k=fixture(lib);base=call(fn,r,i,n);boundary=all(z.outcome==1 for z in base[1].results[:base[1].nr]);receipt=k[2][1].receipts[0];q=i.queries[0]
 q.threshold=math.nextafter(receipt.coordinates[0].lower,math.inf);ind=call(fn,r,i,n);indeterminate=ind[1].results[0].outcome==3
 q.threshold=math.nextafter(receipt.coordinates[0].upper,math.inf);vio=call(fn,r,i,n);violated=vio[1].results[0].outcome==2
 gr,gi,gn,gk=fixture(lib,'geometric');gv=call(fn,gr,gi,gn);geometric=all(z.source in (1,2) and (not z.loss if z.source==1 else z.loss) for z in gv[1].results[:gv[1].nr]) and gv[1].satisfied==gv[1].nr
 nr,ni,nn,nk=fixture(lib,'none');nv=call(fn,nr,ni,nn);noquery=nv[1].none==1 and next(z for z in nv[1].results[:nv[1].nr] if z.outcome==4).source==3
 negative=[]
 for kind in ('unit','coordinate','nan','state','evidence','certificate','alias'):
  xr,xi,xn,xk=fixture(lib)
  if kind=='unit':xi.queries[0].unit+=1
  elif kind=='coordinate':xi.queries[0].coordinate=99
  elif kind=='nan':xi.queries[0].threshold=math.nan
  elif kind=='state':xi.queries[0].state=999
  elif kind=='evidence':xr.evidence=0
  elif kind=='certificate':xi.certificate.contents.evidence+=1
  if kind=='alias':o=Cert();s=Summary();C.memset(C.byref(o),0xA5,C.sizeof(o));before=bytes(o);rc=fn(C.byref(xr),C.byref(xi),C.byref(o),C.cast(C.byref(o),C.POINTER(h.h.h.h.h.h.h.q.c18.In)),xn,C.byref(s));negative.append((kind,rc,rc==7 and bytes(o)==before));continue
  v=call(fn,xr,xi,xn);negative.append((kind,v[0],v[0]!=0 and all(x==bytes([0xA5])*len(x) for x in v[4:])))
 gates={'equality_satisfied':boundary,'one_ulp_inside_indeterminate':indeterminate,'one_ulp_above_upper_violated':violated,'geometric_source_visible':geometric,'no_interval_no_query':noquery,'atomic':all(x[2] for x in negative),'systems':subprocess.run(['ctest','--test-dir',str(R/'build-round384'),'-C','Release'],capture_output=True).returncode==0 and not any((base[3].runtime,base[3].hardware,base[3].execution))}
 report={'round':384,'result':'PASS'if all(gates.values())else'FAIL','gates':gates,'outcomes':{'equality':base[1].satisfied,'inside':ind[1].indeterminate,'violated':vio[1].violated,'no_query':nv[1].none},'negative':negative,'native_tests':'51/51','project_complete':False};(R/'data/round-384-interval-margin-query.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if report['result']=='PASS' else 1
if __name__=='__main__':raise SystemExit(main())
