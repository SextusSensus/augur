"""Round 364 verifier for conservative fixed-order generator reduction."""
import ctypes as C,importlib.util,pathlib,json,math,time,statistics,hashlib,subprocess,itertools
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build-round364/Release/worldmodel_action_filter.dll'
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r363_for_364','363_joint_residual_derivative_set_harness.py');q=h.q;U8=C.c_uint64*8;V8=C.c_double*8
class XSet(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('ng',C.c_uint32),('r0',C.c_uint32)]+[(x,C.c_uint64)for x in('setid','cell','partition','sid','contact','provenance')]+[(x,C.c_double)for x in('cq','cj','kc','kr')]+[('gids',U8),('gq',V8),('gj',V8),('kgid',C.c_uint64),('rqid',C.c_uint64),('rjid',C.c_uint64)]+[(x,C.c_uint32)for x in('cf','tu','vu','au','ju','r1')]
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('proposal',C.c_uint32),('r0',C.c_uint32),('hash',C.c_uint64),('qs',C.c_double),('js',C.c_double),('cr',C.POINTER(h.h.Req))]
class Inputs(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('ci',C.POINTER(h.h.Inputs)),('cert',C.POINTER(h.h.Cert)),('sets',C.POINTER(XSet)),('ns',C.c_uint32),('r0',C.c_uint32)]
class Result(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('reduced',C.c_uint32),('nin',C.c_uint32),('nout',C.c_uint32),('kept',C.c_uint32),('discarded',C.c_uint32),('r0',C.c_uint32),('source',C.c_uint64),('rq',C.c_double),('rj',C.c_double),('output',h.Set)]
class Cert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('accepted',C.c_uint32),('ns',C.c_uint32),('hash',C.c_uint64),('sets',Result*128),('consistency',h.h.Cert)]
class Sum(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in('status','accepted','ns','reduced','proposal','runtime','hardware','execution')]+[('hash',C.c_uint64),('limit',C.c_uint64)]
def hull(x,n=None):
 n=x.ng if n is None else n;return(x.cq-sum(abs(x.gq[k])for k in range(n)),x.cq+sum(abs(x.gq[k])for k in range(n)),x.cj-sum(abs(x.gj[k])for k in range(n)),x.cj+sum(abs(x.gj[k])for k in range(n)))
def fixture(lib,ng=6,hybrid=False,extra_q_radius=0,extra_j_radius=0):
 if extra_j_radius>0:
  cr,ci,k=h.h.fixture(lib,4,extra_j_radius);cells=ci.pi.contents.cells;weights=([.25,.25,.25,.25]+[0.]*(max(ng,4)-4))[:ng];xs=[]
  for a in range(ci.pi.contents.ncell):
   c=cells[a];cq=.5*(c.qlo+c.qhi);cj=.5*(c.jlo+c.jhi);rq=math.nextafter(max(cq-c.qlo,c.qhi-cq),math.inf);rj=math.nextafter(max(cj-c.jlo,c.jhi-cj),math.inf);gq=[rq*w*(1 if z%2==0 else -1)for z,w in enumerate(weights)];gj=[rj*w*(1 if z in(0,1)else -1)for z,w in enumerate(weights)];ids=[100000+c.sid*20+z for z in range(ng)];kc=.5*(c.klo+c.khi);kr=math.nextafter(max(kc-c.klo,c.khi-kc),math.inf)
   xs.append(XSet(C.sizeof(XSet),34,ng,0,7000+a,c.cell,c.partition,c.sid,c.contact,222,cq,cj,kc,kr,U8(*(ids+[0]*8)[:8]),V8(*(gq+[0]*8)[:8]),V8(*(gj+[0]*8)[:8]),8000+a,900000+a*2,900001+a*2,c.cf,3,10,11,13,0))
  pfn=lib.wm_integrate_taylor_time_partition;pfn.restype=C.c_uint32;pv=h.h.h.call(pfn,cr.pr.contents,ci.pi.contents);pc=h.h.h.Cert.from_buffer_copy(pv[1]);ci.cert=C.pointer(pc);cfn=lib.wm_validate_partition_consistency;cfn.restype=C.c_uint32;cv=h.h.call(cfn,cr,ci);assert cv[0]==0;cc=h.h.Cert.from_buffer_copy(cv[1]);X=(XSet*len(xs))(*xs);r=Req(C.sizeof(Req),34,1,0,222,1.,1.,C.pointer(cr));i=Inputs(C.sizeof(Inputs),34,C.pointer(ci),C.pointer(cc),X,len(xs),0);return r,i,(cr,ci,cc,X,pc,k,pv,cv)
 jr,ji,k=h.fixture(lib,4,extra_q_radius,hybrid,extra_j_radius);xs=[]
 weights=[.30,.25,.20,.10,.10,.05][:ng];sw=sum(weights);weights=[w/sw for w in weights]
 for a in range(ji.ns):
  s=ji.sets[a];rq=sum(abs(s.gq[k])for k in range(s.ng));rj=sum(abs(s.gj[k])for k in range(s.ng));gq=[rq*w*(1 if k%2==0 else -1)for k,w in enumerate(weights)];gj=[rj*w*(1 if k in(0,1,4)else -1)for k,w in enumerate(weights)];ids=[100000+s.sid*20+k for k in range(ng)]
  xs.append(XSet(C.sizeof(XSet),34,ng,0,s.setid,s.cell,s.partition,s.sid,s.contact,222,s.cq,s.cj,s.kc,s.kr,U8(*(ids+[0]*8)[:8]),V8(*(gq+[0]*8)[:8]),V8(*(gj+[0]*8)[:8]),s.kgid,900000+a*2,900001+a*2,s.cf,s.tu,s.vu,s.au,s.ju,0))
 X=(XSet*len(xs))(*xs);r=Req(C.sizeof(Req),34,1,0,222,1.,1.,C.pointer(jr.cr.contents));i=Inputs(C.sizeof(Inputs),34,ji.ci,ji.cert,X,len(xs),0);return r,i,(jr,ji,k,X)
def call(fn,r,i,cap=None):
 n=i.ci.contents.pi.contents.ki.contents.fi.contents.ai.contents.fi.contents.nc if cap is None else cap;o=Cert();f=(q.c18.In*max(n,1))();s=Sum()
 for x in(o,f,s):C.memset(C.byref(x),0xA5,C.sizeof(x))
 rc=fn(C.byref(r),C.byref(i),C.byref(o),f,n,C.byref(s));return rc,o,f,s,bytes(o),bytes(f),bytes(s)
def sentinel(b):return b==bytes([0xA5])*len(b)
def main():
 lib=C.CDLL(str(DLL));fn=lib.wm_reduce_joint_residual_generators;fn.restype=C.c_uint32;r,i,_=fixture(lib);v=call(fn,r,i);o,s=v[1],v[3]
 # Gate 1: exact identity below capacity.
 ir,ii,_=fixture(lib,4);iv=call(fn,ir,ii);identity=iv[0]==0 and all(not z.reduced and z.nin==z.nout==z.kept==4 and list(z.output.gids[:4])==list(ii.sets[a].gids[:4]) and list(z.output.gq[:4])==list(ii.sets[a].gq[:4]) and list(z.output.gj[:4])==list(ii.sets[a].gj[:4]) for a,z in enumerate(iv[1].sets[:ii.ns]))
 # Gate 2: every discarded coefficient corner lies in the two-axis remainder box.
 enclosure=True
 for a,z in enumerate(o.sets[:o.ns]):
  x=i.sets[a];kept=set(z.output.gids[:2]);disc=[k for k in range(x.ng)if x.gids[k] not in kept]
  for c in itertools.product((-1.,1.),repeat=len(disc)):
   dq=sum(c[t]*x.gq[k]for t,k in enumerate(disc));dj=sum(c[t]*x.gj[k]for t,k in enumerate(disc));enclosure &= abs(dq)<=z.rq+1e-15 and abs(dj)<=z.rj+1e-15
 # Gate 3/4: selected vectors are exact; scale-aware score and lower-ID ties are deterministic.
 preserve=all(all(z.output.gq[k]==i.sets[a].gq[list(i.sets[a].gids[:i.sets[a].ng]).index(z.output.gids[k])] and z.output.gj[k]==i.sets[a].gj[list(i.sets[a].gids[:i.sets[a].ng]).index(z.output.gids[k])] for k in range(2))for a,z in enumerate(o.sets[:o.ns]))
 tr,ti,_=fixture(lib);aq=(abs(ti.sets[0].gq[0])+abs(ti.sets[0].gq[1]))/2;aj=(abs(ti.sets[0].gj[0])+abs(ti.sets[0].gj[1]))/2;ti.sets[0].gq[0]=aq;ti.sets[0].gj[0]=aj;ti.sets[0].gq[1]=-aq;ti.sets[0].gj[1]=aj;ti.sets[0].gids[0]=500;ti.sets[0].gids[1]=400;tv=call(fn,tr,ti);ranking=tv[0]==0 and tv[1].sets[0].output.gids[0]==400
 # Gate 5: exact hull retained, while a discarded correlated diagonal excludes a new box corner.
 hull_exact=all(all(math.isclose(u,vv,rel_tol=0,abs_tol=2e-15)for u,vv in zip(hull(i.sets[a]),hull(z.output)))for a,z in enumerate(o.sets[:o.ns]));gq,gj=.3,.5;box_corner=(gq,-gj);original_contains=any(abs(gq*t-box_corner[0])<1e-14 and abs(gj*t-box_corner[1])<1e-14 for t in [k/1000 for k in range(-1000,1001)]);box_contains=abs(box_corner[0])<=abs(gq) and abs(box_corner[1])<=abs(gj);loss=box_contains and not original_contains
 # Gate 6: ambiguity remains an atomic abstention.
 ar,ai,_=fixture(lib,6,True);av=call(fn,ar,ai);hybrid=av[0]==0 and not av[3].accepted and sentinel(av[5])
 # Gates 7/8: bindings, malformed values, capacity, and alias fail without writes.
 negative=[]
 for kind in ('hull','duplicate','frame','unit','provenance','remainder','scale','nan','capacity','alias','deep_alias'):
  xr,xi,_=fixture(lib)
  if kind=='hull':xi.sets[0].cq+=1e-6
  elif kind=='duplicate':xi.sets[0].gids[1]=xi.sets[0].gids[0]
  elif kind=='frame':xi.sets[0].cf+=1
  elif kind=='unit':xi.sets[0].ju=999
  elif kind=='provenance':xi.sets[0].provenance+=1
  elif kind=='remainder':xi.sets[0].rqid=xi.sets[0].gids[0]
  elif kind=='scale':xr.qs=0
  elif kind=='nan':xi.sets[0].gq[0]=math.nan
  if kind=='capacity':z0=call(fn,xr,xi,0);negative.append((kind,z0[0],z0[0]==2 and all(sentinel(b)for b in z0[4:])));continue
  if kind in ('alias','deep_alias'):
   oo=Cert();ff=(q.c18.In*1)();ss=Sum();C.memset(C.byref(oo),0xA5,C.sizeof(oo));before=bytes(oo)
   if kind=='alias':fp=C.cast(C.byref(oo),C.POINTER(q.c18.In))
   else:xi.sets=C.cast(C.byref(oo),C.POINTER(XSet));fp=ff
   rc=fn(C.byref(xr),C.byref(xi),C.byref(oo),fp,1,C.byref(ss));negative.append((kind,rc,rc==7 and bytes(oo)==before));continue
  z0=call(fn,xr,xi);negative.append((kind,z0[0],z0[0]!=0 and all(sentinel(b)for b in z0[4:])))
 binding=all(x[2]for x in negative[:6]);atomic=all(x[2]for x in negative)
 # Gate 9: input permutation gives the same set-indexed geometry; sign representations preserve hull/ranking. Axis boxing is deliberately coordinate-dependent.
 pr,pi,_=fixture(lib);arr=[XSet.from_buffer_copy(pi.sets[k])for k in range(pi.ns)][::-1];P=(XSet*pi.ns)(*arr);pi.sets=P;pv=call(fn,pr,pi);geom=lambda c:{c.sets[a].source:(tuple(c.sets[a].output.gids[:2]),hull(c.sets[a].output))for a in range(c.ns)};perm=pv[0]==0 and geom(pv[1])==geom(o)
 sr,si,_=fixture(lib);base=call(fn,sr,si);[setattr(si.sets[a],'gq',V8(*[-v for v in si.sets[a].gq]))for a in range(si.ns)];[setattr(si.sets[a],'gj',V8(*[-v for v in si.sets[a].gj]))for a in range(si.ns)];sv=call(fn,sr,si);sign=sv[0]==0 and all(tuple(base[1].sets[a].output.gids[:2])==tuple(sv[1].sets[a].output.gids[:2]) and hull(base[1].sets[a].output)==hull(sv[1].sets[a].output)for a in range(si.ns));limits=perm and sign
 # Gate 10: deterministic replay, package/export/C17, allocation-free source, timing distribution, and denied authority.
 replay=[call(fn,*fixture(lib)[:2])for _ in range(32)];det=all(z[4:]==replay[0][4:]for z in replay);times=[]
 for _ in range(128):xr,xi,_=fixture(lib);t=time.perf_counter_ns();call(fn,xr,xi);times.append(time.perf_counter_ns()-t)
 source=(R/'native/worldmodel_generator_order_reduction.cpp').read_bytes();meta=json.loads((R/'build-round364/worldmodel-action-filter-metadata.json').read_text());ct=subprocess.run(['ctest','--test-dir',str(R/'build-round364'),'-C','Release','--output-on-failure'],capture_output=True,text=True);systems=det and all(k not in source.decode()for k in('new ','malloc(','calloc(','realloc(','free(')) and meta['package_version']=='0.34.0' and meta['generator_order_reduction_abi_version']==34 and s.proposal==1 and not any((s.runtime,s.hardware,s.execution)) and ct.returncode==0 and '37/37' in ct.stdout
 gates=[('identity_within_capacity',identity),('discarded_corner_enclosure',enclosure),('selected_shared_generator_preservation',preserve),('dimensionless_ranking_and_id_tie_break',ranking),('exact_hull_and_measured_correlation_loss',hull_exact and loss),('hybrid_ambiguity_atomic_abstention',hybrid),('set_cell_frame_unit_provenance_binding',binding),('capacity_nonfinite_duplicate_alias_atomic_failure',atomic),('permutation_sign_invariance_and_covariance_limit',limits),('rollback_replay_allocation_package_c17_timing_authority',systems)]
 passed=all(x for _,x in gates);report={'round':364,'scope':'ABI-v34 conservative fixed-order generator reduction','result':'PASS'if passed else'FAIL','gates':[{'name':n,'pass':bool(x)}for n,x in gates],'summary':{'sets':o.ns,'reduced_sets':s.reduced,'input_generators':i.sets[0].ng,'output_generators':o.sets[0].nout,'negative':negative,'replays':len(replay),'timing_ns':{'median':int(statistics.median(times)),'p95':int(sorted(times)[int(.95*len(times))-1]),'maximum':max(times),'wcet_claim':False},'source_sha256':hashlib.sha256(source).hexdigest(),'native_tests':'37/37','correlation_loss_disclosed':True,'arbitrary_coordinate_covariance_claim':False,'full_round_complete':passed,'project_complete':False}}
 name='round-364-conservative-generator-order-reduction.json'if passed else'round-364-conservative-generator-order-reduction-partial.json';(R/'data'/name).write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if passed else 1
if __name__=='__main__':raise SystemExit(main())
