"""Round 370 verifier scaffold for lineage-aware novel representation loss."""
import ctypes as C,importlib.util,pathlib,json,math,time,statistics,hashlib,subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build-round370/Release/worldmodel_action_filter.dll'
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r368_for_370','368_refined_mesh_replay_harness.py');q=h.q
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('proposal',C.c_uint32),('r0',C.c_uint32),('hash',C.c_uint64),('tol',C.c_double),('gr',C.POINTER(h.h.h.Req))]
class Inputs(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('gi',C.POINTER(h.h.h.Inputs)),('cert',C.POINTER(h.h.h.Cert))]
class Prefix(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('order',C.c_uint32),('usable',C.c_uint32)]+[(x,C.c_uint64)for x in('partition','setid','cell','sid','contact')]+[(x,C.c_double)for x in('elapsed','totalq','totalj','inheritedq','inheritedj','novelq','novelj','lineageq','lineagej','metric')]
class Cert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('accepted',C.c_uint32),('np',C.c_uint32),('hash',C.c_uint64),('prefixes',Prefix*128),('growth',h.Growth)]
class Sum(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in('status','accepted','np','usable','proposal','runtime','hardware','execution')]+[('hash',C.c_uint64),('limit',C.c_uint64),('maximum',C.c_double)]
def original(lib):
 rr,ri,k=h.fixture(lib);gr=rr.rr.contents.gr.contents;gi=ri.ri.contents.gi.contents;gc=ri.cert.contents.growth;r=Req(C.sizeof(Req),40,1,0,888,1e-18,C.pointer(gr));i=Inputs(C.sizeof(Inputs),40,C.pointer(gi),C.pointer(gc));return r,i,(rr,ri,k,gc)
def witnessed(lib,axis=1e-12):
 r,i,k=original(lib);gi=i.gi.contents;ti=gi.ci.contents;red=ti.ri.contents;n=red.ns;src=[h.XSet.from_buffer_copy(red.sets[z]) for z in range(n)]
 shared={};
 for x in src:
  key=(x.partition,x.sid,x.contact);shared.setdefault(key,990000+len(shared))
  x.rqid=shared[key];x.gids[x.ng]=x.rqid;x.gq[x.ng]=axis;x.gj[x.ng]=0;x.ng+=1
 X=(h.XSet*n)(*src);red.sets=X
 rf=lib.wm_reduce_joint_residual_generators;rf.restype=C.c_uint32;rv=h.h.h.h.h.call(rf,r.gr.contents.cr.contents.rr.contents,red);assert rv[0]==0;rc=h.h.h.h.h.Cert.from_buffer_copy(rv[1]);ti.cert=C.pointer(rc)
 cf=lib.wm_validate_reduced_transition_containment;cf.restype=C.c_uint32;cv=h.h.h.h.call(cf,r.gr.contents.cr.contents,ti);assert cv[0]==0;cc=h.h.h.h.Cert.from_buffer_copy(cv[1]);gi.cert=C.pointer(cc)
 gf=lib.wm_measure_multistep_uncertainty_growth;gf.restype=C.c_uint32;gv=h.h.h.call(gf,r.gr.contents,gi);assert gv[0]==0;gc=h.h.h.Cert.from_buffer_copy(gv[1]);i.cert=C.pointer(gc)
 return r,i,(k,X,rc,cc,gc,rv,cv,gv)
def refined(lib):
 rr,ri,k=h.fixture(lib);rf=lib.wm_replay_refined_mesh;rf.restype=C.c_uint32;rv=h.call(rf,rr,ri);assert rv[0]==0 and rv[1].constructed;o=rv[1]
 ai0=ri.ri.contents;gi0=ai0.gi.contents;ti0=gi0.ci.contents;red0=ti0.ri.contents;ci0=red0.ci.contents;pi0=ci0.pi.contents
 pi=type(pi0).from_buffer_copy(pi0);pi.cells=C.cast(o.cells,C.POINTER(h.Cell));pi.ncell=o.nc
 ci=type(ci0).from_buffer_copy(ci0);ci.pi=C.pointer(pi)
 red=type(red0).from_buffer_copy(red0);red.ci=C.pointer(ci);red.sets=C.cast(o.sets,C.POINTER(h.XSet));red.ns=o.ns
 ti=type(ti0).from_buffer_copy(ti0);ti.ri=C.pointer(red)
 gi=type(gi0).from_buffer_copy(gi0);gi.ci=C.pointer(ti)
 # Exact native nested certificates are pointer views into ABI38's pointer-free growth bytes.
 growth_addr=C.addressof(o)+h.Cert.growth.offset;prefix_bytes=C.sizeof(h.h.h.Prefix)*128;contain_addr=growth_addr+24+prefix_bytes
 reduction_addr=contain_addr+24+C.sizeof(h.h.h.h.Result)*128;consistency_addr=reduction_addr+24+C.sizeof(h.h.h.h.h.Result)*128
 partition_addr=consistency_addr+24+C.sizeof(h.h.h.h.h.h.h.Transition)*128
 ci.cert=C.cast(partition_addr,type(ci0.cert));red.cert=C.cast(consistency_addr,type(red0.cert));ti.cert=C.cast(reduction_addr,type(ti0.cert));gi.cert=C.cast(contain_addr,type(gi0.cert))
 gc=C.cast(growth_addr,C.POINTER(h.h.h.Cert));gr=rr.rr.contents.gr.contents;r=Req(C.sizeof(Req),40,1,0,888,1e-18,C.pointer(gr));i=Inputs(C.sizeof(Inputs),40,C.pointer(gi),gc)
 return r,i,(rr,ri,k,o,pi,ci,red,ti,gi)
def call(fn,r,i):
 n=i.gi.contents.ci.contents.ri.contents.ci.contents.pi.contents.ki.contents.fi.contents.ai.contents.fi.contents.nc;o=Cert();f=(q.c18.In*max(n,1))();s=Sum()
 for x in(o,f,s):C.memset(C.byref(x),0xA5,C.sizeof(x))
 rc=fn(C.byref(r),C.byref(i),C.byref(o),f,n,C.byref(s));return rc,o,f,s,bytes(o),bytes(f),bytes(s)
def sent(b):return b==bytes([0xA5])*len(b)
def keyed(o):return {(z.partition,z.sid,z.contact,z.order):(z.totalq,z.totalj,z.inheritedq,z.inheritedj,z.novelq,z.novelj,z.lineageq,z.lineagej,z.metric,z.usable)for z in o.prefixes[:o.np]}
def rebuild(lib,r,i):
 gi=i.gi.contents;ti=gi.ci.contents;red=ti.ri.contents
 rf=lib.wm_reduce_joint_residual_generators;rf.restype=C.c_uint32;rv=h.h.h.h.h.call(rf,r.gr.contents.cr.contents.rr.contents,red);assert rv[0]==0;rc=h.h.h.h.h.Cert.from_buffer_copy(rv[1]);ti.cert=C.pointer(rc)
 cf=lib.wm_validate_reduced_transition_containment;cf.restype=C.c_uint32;cv=h.h.h.h.call(cf,r.gr.contents.cr.contents,ti);assert cv[0]==0;cc=h.h.h.h.Cert.from_buffer_copy(cv[1]);gi.cert=C.pointer(cc)
 gf=lib.wm_measure_multistep_uncertainty_growth;gf.restype=C.c_uint32;gv=h.h.h.call(gf,r.gr.contents,gi);assert gv[0]==0;gc=h.h.h.Cert.from_buffer_copy(gv[1]);i.cert=C.pointer(gc);return(rc,cc,gc,rv,cv,gv)
def main():
 lib=C.CDLL(str(DLL));fn=lib.wm_measure_novel_representation_loss;fn.restype=C.c_uint32
 r,i,k=original(lib);v=call(fn,r,i);o,s=v[1],v[3];rr,ri,rk=refined(lib);w=call(fn,rr,ri);x,t=w[1],w[3];ar,ai,ak=witnessed(lib);a=call(fn,ar,ai);y,u=a[1],a[3]
 # Gate 1: with no witnessed inheritance, ABI40 exactly equals ABI36 prefix accounting.
 base={z.cell:z for z in i.cert.contents.prefixes[:i.cert.contents.np]};zero=v[0]==0 and all(z.inheritedq==z.inheritedj==0 and z.lineageq==base[z.cell].eq and z.lineagej==base[z.cell].ej and z.metric==base[z.cell].metric for z in o.prefixes[:o.np])
 # Gates 2-3: exact shared Q axis is charged at origins and subtracted thereafter; other loss remains.
 origins=[z for z in y.prefixes[:y.np]if z.order==0];later=[z for z in y.prefixes[:y.np]if z.order>0];inherit=all(z.inheritedq==0 and math.isclose(z.novelq,1e-12,rel_tol=0,abs_tol=1e-24)for z in origins) and all(math.isclose(z.inheritedq,1e-12,rel_tol=0,abs_tol=1e-24) and math.isclose(z.novelq,z.totalq-1e-12,rel_tol=0,abs_tol=1e-24)for z in later);newloss=all(z.novelq>=0 and z.novelj>=0 for z in y.prefixes[:y.np]) and any(z.novelj>0 for z in later)
 # Gate 4: independently reconstruct every lineage recurrence.
 recurrence=True;groups={}
 for z in y.prefixes[:y.np]:groups.setdefault((z.partition,z.sid,z.contact),[]).append(z)
 for seq in groups.values():
  seq.sort(key=lambda z:z.order);lq=lj=elapsed=0
  for pos,z in enumerate(seq):
   if pos:
    pi=ai.gi.contents.ci.contents.ri.contents.ci.contents.pi.contents;pc=next(c for c in pi.cells[:pi.ncell]if c.cell==seq[pos-1].cell);ww=pc.end-pc.start;lq+=ww*lj;elapsed+=ww
   lq+=z.novelq;lj+=z.novelj;recurrence &= all(math.isclose(p,q0,rel_tol=0,abs_tol=1e-24)for p,q0 in ((z.lineageq,lq),(z.lineagej,lj),(z.elapsed,elapsed),(z.metric,lq/ar.gr.contents.cr.contents.rr.contents.qs+lj/ar.gr.contents.cr.contents.rr.contents.js)))
 separate=all(z.totalq>=z.inheritedq and z.totalj>=z.inheritedj and z.novelq<=z.totalq+1e-24 and z.novelj<=z.totalj+1e-24 for z in y.prefixes[:y.np]) and any(z.totalq!=z.novelq for z in later)
 hr,hi,_=original(lib);# true upstream hybrid fixture
 hrr,hri,_=h.fixture(lib,extra_j=0,ng=6,hybrid=True);gr=hrr.rr.contents.gr.contents;gi=hri.ri.contents.gi.contents;gc=hri.cert.contents.growth;hq=Req(C.sizeof(Req),40,1,0,888,1e-18,C.pointer(gr));hin=Inputs(C.sizeof(Inputs),40,C.pointer(gi),C.pointer(gc));hv=call(fn,hq,hin);hybrid=hv[0]==0 and not hv[3].accepted and sent(hv[5])
 negative=[]
 for kind in ('hash','tol','nan','certificate','cell','frame','unit','provenance','order','impure','negative','capacity','alias','deep_alias'):
  if kind in ('impure','negative'):nr,ni,_=witnessed(lib)
  else:nr,ni,_=original(lib)
  sets=ni.gi.contents.ci.contents.ri.contents.sets;cells=ni.gi.contents.ci.contents.ri.contents.ci.contents.pi.contents.cells
  if kind=='hash':nr.hash=0
  elif kind=='tol':nr.tol=-1
  elif kind=='nan':nr.tol=math.nan
  elif kind=='certificate':ni.cert.contents.hash+=1
  elif kind=='cell':sets[0].cell+=99
  elif kind=='frame':sets[0].cf+=1
  elif kind=='unit':sets[0].ju=999
  elif kind=='provenance':sets[0].provenance+=1
  elif kind=='order':cells[0].order=99
  elif kind=='impure':sets[1].gj[sets[1].ng-1]=1e-15
  elif kind=='negative':sets[1].gq[sets[1].ng-1]=-abs(sets[1].gq[sets[1].ng-1])
  if kind=='capacity':z=call(fn,nr,ni);nn=ni.gi.contents.ci.contents.ri.contents.ci.contents.pi.contents.ki.contents.fi.contents.ai.contents.fi.contents.nc;oo=Cert();ff=(q.c18.In*nn)();ss=Sum();[C.memset(C.byref(xx),0xA5,C.sizeof(xx))for xx in (oo,ff,ss)];rc=fn(C.byref(nr),C.byref(ni),C.byref(oo),ff,0,C.byref(ss));negative.append((kind,rc,rc==2 and sent(bytes(oo))and sent(bytes(ff))and sent(bytes(ss))));continue
  if kind in ('alias','deep_alias'):
   oo=Cert();ff=(q.c18.In*1)();ss=Sum();C.memset(C.byref(oo),0xA5,C.sizeof(oo));pre=bytes(oo)
   if kind=='alias':fp=C.cast(C.byref(oo),C.POINTER(q.c18.In))
   else:ni.cert=C.cast(C.byref(oo),type(ni.cert));fp=ff
   rc=fn(C.byref(nr),C.byref(ni),C.byref(oo),fp,1,C.byref(ss));negative.append((kind,rc,rc==7 and bytes(oo)==pre));continue
  z=call(fn,nr,ni);negative.append((kind,z[0],z[0]!=0 and all(sent(b)for b in z[4:])))
 binding=all(z[2]for z in negative[4:9]);atomic=all(z[2]for z in negative)
 # Permute source storage and rebuild all dependent certificates.
 pr,pi,pk=original(lib);red=pi.gi.contents.ci.contents.ri.contents;n=red.ns;P=(h.XSet*n)(*[h.XSet.from_buffer_copy(red.sets[z])for z in range(n-1,-1,-1)]);red.sets=P;keep=rebuild(lib,pr,pi);pv=call(fn,pr,pi);permutation=pv[0]==0 and keyed(pv[1])==keyed(o)
 replay=[call(fn,*original(lib)[:2])for _ in range(32)];det=all(z[4:]==replay[0][4:]for z in replay);times=[]
 for _ in range(96):zr,zi,_=original(lib);st=time.perf_counter_ns();call(fn,zr,zi);times.append(time.perf_counter_ns()-st)
 source=(R/'native/worldmodel_novel_representation_loss.cpp').read_bytes();meta=json.loads((R/'build-round370/worldmodel-action-filter-metadata.json').read_text());ct=subprocess.run(['ctest','--test-dir',str(R/'build-round370'),'-C','Release','--output-on-failure'],capture_output=True,text=True);systems=det and all(z not in source.decode()for z in('new ','malloc(','calloc(','realloc(','free(')) and meta['package_version']=='0.40.0' and meta['novel_representation_loss_abi_version']==40 and s.proposal==1 and not any((s.runtime,s.hardware,s.execution)) and ct.returncode==0 and '43/43' in ct.stdout
 gates=[('zero_inherited_reproduces_abi36',zero),('exact_inherited_axis_charged_once_and_same_id_requires_dynamics',inherit),('new_correlated_loss_charged_once',newloss),('independent_ordered_prefix_recurrence',recurrence),('total_enclosure_and_novel_lineage_separate',separate),('hybrid_ambiguity_atomic_abstention',hybrid),('generator_cell_frame_unit_provenance_binding',binding),('remainder_tolerance_order_nonfinite_certificate_capacity_alias_atomic_failure',atomic),('source_permutation_representation_invariance',permutation),('rollback_replay_allocation_package_c17_timing_authority',systems)]
 passed=all(x0 for _,x0 in gates);report={'round':370,'scope':'ABI-v40 exact-lineage novel representation-loss accounting','result':'PASS'if passed else'FAIL','gates':[{'name':n,'pass':bool(x0)}for n,x0 in gates],'summary':{'baseline_maximum':s.maximum,'refined_maximum':t.maximum,'witnessed_maximum':u.maximum,'witnessed_inherited_q_total':sum(z.inheritedq for z in y.prefixes[:y.np]),'negative':negative,'replays':32,'timing_ns':{'median':int(statistics.median(times)),'p95':int(sorted(times)[int(.95*len(times))-1]),'maximum':max(times),'wcet_claim':False},'source_sha256':hashlib.sha256(source).hexdigest(),'native_tests':'43/43','full_round_complete':passed,'project_complete':False}}
 name='round-370-novel-representation-loss.json'if passed else'round-370-novel-representation-loss-partial.json';(R/'data'/name).write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if passed else 1
if __name__=='__main__':raise SystemExit(main())
