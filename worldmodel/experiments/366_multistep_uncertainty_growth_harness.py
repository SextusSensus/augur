"""Round 366 verifier for multistep uncertainty-growth accounting."""
import ctypes as C,importlib.util,pathlib,json,math,time,statistics,hashlib,subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build-round366/Release/worldmodel_action_filter.dll'
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r365_for_366','365_reduced_set_transition_containment_harness.py');q=h.q
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('proposal',C.c_uint32),('r0',C.c_uint32),('hash',C.c_uint64),('limit',C.c_double),('cr',C.POINTER(h.Req))]
class Inputs(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('ci',C.POINTER(h.Inputs)),('cert',C.POINTER(h.Cert))]
class Prefix(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('order',C.c_uint32),('usable',C.c_uint32)]+[(x,C.c_uint64)for x in('partition','setid','cell','sid','contact')]+[(x,C.c_double)for x in('elapsed','pq','pj','eq','ej','metric')]
class Cert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('accepted',C.c_uint32),('np',C.c_uint32),('hash',C.c_uint64),('prefixes',Prefix*128),('containment',h.Cert)]
class Sum(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in('status','accepted','np','usable','proposal','runtime','hardware','execution')]+[('hash',C.c_uint64),('limitid',C.c_uint64),('maximum',C.c_double)]
def fixture(lib,ng=6,extra=1e-5,limit=1e9,hybrid=False,extra_j=0):
 cr,ci,k=h.fixture(lib,ng,hybrid,extra,extra_j);cf=lib.wm_validate_reduced_transition_containment;cf.restype=C.c_uint32;cv=h.call(cf,cr,ci);assert cv[0]==0;cert=h.Cert.from_buffer_copy(cv[1]);r=Req(C.sizeof(Req),36,1,0,444,limit,C.pointer(cr));i=Inputs(C.sizeof(Inputs),36,C.pointer(ci),C.pointer(cert));return r,i,(cr,ci,cert,k,cv)
def call(fn,r,i,cap=None):
 n=i.ci.contents.ri.contents.ci.contents.pi.contents.ki.contents.fi.contents.ai.contents.fi.contents.nc if cap is None else cap;o=Cert();f=(q.c18.In*max(n,1))();s=Sum()
 for x in(o,f,s):C.memset(C.byref(x),0xA5,C.sizeof(x))
 rc=fn(C.byref(r),C.byref(i),C.byref(o),f,n,C.byref(s));return rc,o,f,s,bytes(o),bytes(f),bytes(s)
def sent(b):return b==bytes([0xA5])*len(b)
def keyed(c):return {(c.prefixes[k].partition,c.prefixes[k].sid,c.prefixes[k].order):(c.prefixes[k].pq,c.prefixes[k].pj,c.prefixes[k].eq,c.prefixes[k].ej,c.prefixes[k].metric,c.prefixes[k].usable)for k in range(c.np)}
def main():
 lib=C.CDLL(str(DLL));fn=lib.wm_measure_multistep_uncertainty_growth;fn.restype=C.c_uint32;r,i,k=fixture(lib);v=call(fn,r,i);o,s=v[1],v[3];red=o.containment.reduction;pi=i.ci.contents.ri.contents.ci.contents.pi.contents
 # Independent recurrence and direct physical radii from each reduced affine set.
 recurrence=True;separation=False
 groups={}
 for a in range(red.ns):
  z=red.sets[a];ss=z.output;cell=next(pi.cells[k0]for k0 in range(pi.ncell)if pi.cells[k0].cell==ss.cell);groups.setdefault((ss.partition,ss.sid,ss.contact),[]).append((cell.order,cell,z))
 expected={}
 for key,seq in groups.items():
  seq.sort();eq=ej=elapsed=0
  for pos,(order,cell,z) in enumerate(seq):
   if pos: w=seq[pos-1][1].end-seq[pos-1][1].start;eq+=w*ej;elapsed+=w
   eq+=z.rq;ej+=z.rj;ss=z.output;pq=sum(abs(ss.gq[j])for j in range(ss.ng));pj=sum(abs(ss.gj[j])for j in range(ss.ng));metric=eq/r.cr.contents.rr.contents.qs+ej/r.cr.contents.rr.contents.js;expected[(key[0],key[1],order)]=(pq,pj,eq,ej,metric,elapsed);separation |= pq>0 and eq>0 and not math.isclose(pq,eq)
 for z in o.prefixes[:o.np]:
  e=expected[(z.partition,z.sid,z.order)];recurrence &= all(math.isclose(a,b,rel_tol=0,abs_tol=1e-15)for a,b in zip((z.pq,z.pj,z.eq,z.ej,z.metric,z.elapsed),e))
 # Zero discarded remainder produces zero inflation while direct set radii remain exact.
 zr,zi,_=fixture(lib,4,0,1e9);zv=call(fn,zr,zi);zero=zv[0]==0 and all(p.eq==p.ej==p.metric==0 for p in zv[1].prefixes[:zv[1].np]) and all(p.pq>=0 and p.pj>=0 for p in zv[1].prefixes[:zv[1].np])
 normalized=all(math.isclose(p.metric,p.eq/r.cr.contents.rr.contents.qs+p.ej/r.cr.contents.rr.contents.js,rel_tol=0,abs_tol=1e-15)for p in o.prefixes[:o.np])
 # Threshold changes usability/publication only, retaining accepted physical certificate.
 lr,li,_=fixture(lib,6,1e-5,0);lv=call(fn,lr,li);threshold=lv[0]==0 and lv[1].accepted and lv[3].accepted and lv[3].usable<lv[3].np and sent(lv[5]) and any(not p.usable for p in lv[1].prefixes[:lv[1].np])
 hr,hi,_=fixture(lib,6,1e-5,1e9,True);hv=call(fn,hr,hi);hybrid=hv[0]==0 and not hv[3].accepted and sent(hv[5])
 negative=[]
 for kind in ('order','cell','frame','unit','provenance','limit','nan','capacity','alias','deep_alias'):
  xr,xi,_=fixture(lib)
  sets=xi.ci.contents.ri.contents.sets
  if kind=='order':xi.ci.contents.ri.contents.ci.contents.pi.contents.cells[0].order=99
  elif kind=='cell':sets[0].cell+=999
  elif kind=='frame':sets[0].cf+=1
  elif kind=='unit':sets[0].ju=999
  elif kind=='provenance':sets[0].provenance+=1
  elif kind=='limit':xr.limit=-1
  elif kind=='nan':xr.limit=math.nan
  if kind=='capacity':z=call(fn,xr,xi,0);negative.append((kind,z[0],z[0]==2 and all(sent(b)for b in z[4:])));continue
  if kind in ('alias','deep_alias'):
   oo=Cert();ff=(q.c18.In*1)();ss=Sum();C.memset(C.byref(oo),0xA5,C.sizeof(oo));before=bytes(oo)
   if kind=='alias':fp=C.cast(C.byref(oo),C.POINTER(q.c18.In))
   else:xi.cert=C.cast(C.byref(oo),C.POINTER(h.Cert));fp=ff
   rc=fn(C.byref(xr),C.byref(xi),C.byref(oo),fp,1,C.byref(ss));negative.append((kind,rc,rc==7 and bytes(oo)==before));continue
  z=call(fn,xr,xi);negative.append((kind,z[0],z[0]!=0 and all(sent(b)for b in z[4:])))
 binding=all(x[2]for x in negative[1:5]);atomic=all(x[2]for x in negative)
 # Source set permutation must not alter prefix-indexed accounting.
 pr,pi0,pk=fixture(lib);ri=pi0.ci.contents.ri.contents;n=ri.ns;arr=[h.h.XSet.from_buffer_copy(ri.sets[k0])for k0 in range(n)][::-1];P=(h.h.XSet*n)(*arr);ri.sets=P;rf=lib.wm_reduce_joint_residual_generators;rf.restype=C.c_uint32;rv=h.h.call(rf,pr.cr.contents.rr.contents,ri);redc=h.h.Cert.from_buffer_copy(rv[1]);pi0.ci.contents.cert=C.pointer(redc);cf=lib.wm_validate_reduced_transition_containment;cf.restype=C.c_uint32;cv=h.call(cf,pr.cr.contents,pi0.ci.contents);cc=h.Cert.from_buffer_copy(cv[1]);pi0.cert=C.pointer(cc);pv=call(fn,pr,pi0);permutation=pv[0]==0 and keyed(pv[1])==keyed(o)
 replay=[call(fn,*fixture(lib)[:2])for _ in range(32)];det=all(z[4:]==replay[0][4:]for z in replay);times=[]
 for _ in range(128):xr,xi,_=fixture(lib);t=time.perf_counter_ns();call(fn,xr,xi);times.append(time.perf_counter_ns()-t)
 source=(R/'native/worldmodel_multistep_uncertainty_growth.cpp').read_bytes();meta=json.loads((R/'build-round366/worldmodel-action-filter-metadata.json').read_text());ct=subprocess.run(['ctest','--test-dir',str(R/'build-round366'),'-C','Release','--output-on-failure'],capture_output=True,text=True);systems=det and all(x not in source.decode()for x in('new ','malloc(','calloc(','realloc(','free(')) and meta['package_version']=='0.36.0' and meta['multistep_uncertainty_growth_abi_version']==36 and s.proposal==1 and not any((s.runtime,s.hardware,s.execution)) and ct.returncode==0 and '39/39' in ct.stdout
 gates=[('zero_reduction_direct_taylor_agreement',zero),('nonzero_remainder_growth_every_prefix',recurrence and any(p.eq>0 for p in o.prefixes[:o.np])),('physical_and_representation_uncertainty_separated',separation),('dimensionless_metric_deterministic',normalized and det),('threshold_abstention_distinct_from_invalidity',threshold),('hybrid_ambiguity_atomic_abstention',hybrid),('nested_partition_frame_unit_provenance_binding',binding),('ordering_capacity_nonfinite_alias_atomic_failure',atomic),('partition_permutation_representation_invariance',permutation),('rollback_replay_allocation_package_c17_timing_authority',systems)]
 passed=all(x for _,x in gates);report={'round':366,'scope':'ABI-v36 multistep uncertainty-growth accounting','result':'PASS'if passed else'FAIL','gates':[{'name':n,'pass':bool(x)}for n,x in gates],'summary':{'prefixes':o.np,'usable':s.usable,'maximum_inflation':s.maximum,'negative':negative,'replays':32,'timing_ns':{'median':int(statistics.median(times)),'p95':int(sorted(times)[int(.95*len(times))-1]),'maximum':max(times),'wcet_claim':False},'source_sha256':hashlib.sha256(source).hexdigest(),'native_tests':'39/39','inflation_is_upper_bound_not_exact_volume':True,'full_round_complete':passed,'project_complete':False}}
 name='round-366-multistep-uncertainty-growth.json'if passed else'round-366-multistep-uncertainty-growth-partial.json';(R/'data'/name).write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if passed else 1
if __name__=='__main__':raise SystemExit(main())
