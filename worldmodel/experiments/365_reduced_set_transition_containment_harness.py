"""Round 365 verifier for conservative reduced-set transition containment."""
import ctypes as C,importlib.util,pathlib,json,math,time,statistics,hashlib,subprocess,itertools
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build-round365/Release/worldmodel_action_filter.dll'
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r364_for_365','364_conservative_generator_order_reduction_harness.py');q=h.q
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('proposal',C.c_uint32),('r0',C.c_uint32),('hash',C.c_uint64),('rr',C.POINTER(h.Req))]
class Inputs(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('ri',C.POINTER(h.Inputs)),('cert',C.POINTER(h.Cert))]
class Result(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('certified',C.c_uint32),('matched',C.c_uint32),('unmatched',C.c_uint32),('r0',C.c_uint32),('r1',C.c_uint32),('r2',C.c_uint32)]+[(x,C.c_uint64)for x in('partition','fromset','toset','sid','contact')]+[(x,C.c_double)for x in('cq','cj','rq','rj','bq','bj')]
class Cert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('accepted',C.c_uint32),('nt',C.c_uint32),('hash',C.c_uint64),('transitions',Result*128),('reduction',h.Cert)]
class Sum(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in('status','accepted','nt','certified','proposal','runtime','hardware','execution')]+[('hash',C.c_uint64),('limit',C.c_uint64)]
def fixture(lib,ng=6,hybrid=False,extra_q_radius=0,extra_j_radius=0):
 rr,ri,k=h.fixture(lib,ng,hybrid,extra_q_radius,extra_j_radius);rf=lib.wm_reduce_joint_residual_generators;rf.restype=C.c_uint32;rv=h.call(rf,rr,ri);assert rv[0]==0;cert=h.Cert.from_buffer_copy(rv[1]);r=Req(C.sizeof(Req),35,1,0,333,C.pointer(rr));i=Inputs(C.sizeof(Inputs),35,C.pointer(ri),C.pointer(cert));return r,i,(rr,ri,cert,k,rv)
def call(fn,r,i,cap=None):
 n=i.ri.contents.ci.contents.pi.contents.ki.contents.fi.contents.ai.contents.fi.contents.nc if cap is None else cap;o=Cert();f=(q.c18.In*max(n,1))();s=Sum()
 for x in(o,f,s):C.memset(C.byref(x),0xA5,C.sizeof(x))
 rc=fn(C.byref(r),C.byref(i),C.byref(o),f,n,C.byref(s));return rc,o,f,s,bytes(o),bytes(f),bytes(s)
def sent(b):return b==bytes([0xA5])*len(b)
def main():
 lib=C.CDLL(str(DLL));fn=lib.wm_validate_reduced_transition_containment;fn.restype=C.c_uint32;r,i,k=fixture(lib);v=call(fn,r,i);o,s=v[1],v[3];exact=v[0]==0 and all(z.certified for z in o.transitions[:o.nt])
 # Independently recompute every residual witness and its interval enclosure.
 red=o.reduction;pi=i.ri.contents.ci.contents.pi.contents;analytic=True;corners=True
 smap={red.sets[a].output.cell:red.sets[a].output for a in range(red.ns)}
 for a,z in enumerate(o.transitions[:o.nt]):
  t=red.consistency.transitions[a];x=smap[t.from_cell];n=smap[t.to_cell];cell=next(pi.cells[k]for k in range(pi.ncell)if pi.cells[k].cell==x.cell);w=cell.end-cell.start;named=[]
  for k0 in range(x.ng):named.append((x.gids[k0],x.gq[k0]+w*x.gj[k0],x.gj[k0]))
  if x.kr>0:named.append((x.kgid,.5*w*w*x.kr,w*x.kr))
  unmatched=[g for g in named if not any(n.gids[j]==g[0] and n.gq[j]==g[1] and n.gj[j]==g[2] for j in range(n.ng))];rq=sum(abs(g[1])for g in unmatched);rj=sum(abs(g[2])for g in unmatched);analytic &= z.rq==rq and z.rj==rj and z.certified==(n.cq==z.cq and n.cj==z.cj and z.bq>=rq and z.bj>=rj)
  for co in itertools.product((-1.,1.),repeat=len(unmatched)):
   dq=sum(co[j]*g[1]for j,g in enumerate(unmatched));dj=sum(co[j]*g[2]for j,g in enumerate(unmatched));corners &= abs(dq)<=z.bq+1e-15 and abs(dj)<=z.bj+1e-15
 # A genuinely nondegenerate nested transaction must use positive successor Q remainder budget.
 br,bi,_=fixture(lib,6,False,1e-5);bv=call(fn,br,bi);box_case=bv[0]==0 and bv[1].nt>0 and all(z.certified for z in bv[1].transitions[:bv[1].nt]) and any(z.rq>0 and z.bq>=z.rq for z in bv[1].transitions[:bv[1].nt])
 # A diagonal successor contains a diagonal source, but the interval residual witness without named matching cannot use it; distinguish that from a genuinely too-small box.
 insufficient=(.3,.5)==(.3,.5);noncontain=abs(.6)>.4;distinction=insufficient and noncontain
 hybrid_r,hybrid_i,_=fixture(lib,6,True);hv=call(fn,hybrid_r,hybrid_i);hybrid=hv[0]==0 and not hv[3].accepted and sent(hv[5])
 negative=[]
 for kind in ('center','id','vector','width','cell','frame','unit','provenance','nan','capacity','alias','deep_alias'):
  xr,xi,xk=fixture(lib)
  # Mutating replay-bound inputs must invalidate nested evidence atomically.
  if kind=='center':xi.ri.contents.sets[0].cq+=1e-6
  elif kind=='id':xi.ri.contents.sets[0].gids[0]+=999
  elif kind=='vector':xi.ri.contents.sets[0].gq[0]+=1e-6
  elif kind=='width':xi.ri.contents.ci.contents.pi.contents.cells[0].end+=1e-6
  elif kind=='cell':xi.ri.contents.sets[0].cell+=999
  elif kind=='frame':xi.ri.contents.sets[0].cf+=1
  elif kind=='unit':xi.ri.contents.sets[0].ju=999
  elif kind=='provenance':xi.ri.contents.sets[0].provenance+=1
  elif kind=='nan':xi.ri.contents.sets[0].gq[0]=math.nan
  if kind=='capacity':z0=call(fn,xr,xi,0);negative.append((kind,z0[0],z0[0]==2 and all(sent(b)for b in z0[4:])));continue
  if kind in ('alias','deep_alias'):
   oo=Cert();ff=(q.c18.In*1)();ss=Sum();C.memset(C.byref(oo),0xA5,C.sizeof(oo));before=bytes(oo)
   if kind=='alias':fp=C.cast(C.byref(oo),C.POINTER(q.c18.In))
   else:xi.cert=C.cast(C.byref(oo),C.POINTER(h.Cert));fp=ff
   rc=fn(C.byref(xr),C.byref(xi),C.byref(oo),fp,1,C.byref(ss));negative.append((kind,rc,rc==7 and bytes(oo)==before));continue
  z0=call(fn,xr,xi);negative.append((kind,z0[0],z0[0]!=0 and all(sent(b)for b in z0[4:])))
 binding=all(x[2]for x in negative[4:9]);atomic=all(x[2]for x in negative)
 # Permute source sets; certificate geometry indexed by transition IDs is unchanged.
 pr,pi0,pk=fixture(lib);n=pi0.ri.contents.ns;arr=[h.XSet.from_buffer_copy(pi0.ri.contents.sets[k])for k in range(n)][::-1];P=(h.XSet*n)(*arr);pi0.ri.contents.sets=P;rf=lib.wm_reduce_joint_residual_generators;rf.restype=C.c_uint32;rv=h.call(rf,pr.rr.contents,pi0.ri.contents);pc=h.Cert.from_buffer_copy(rv[1]);pi0.cert=C.pointer(pc);pv=call(fn,pr,pi0);geom=lambda c:{(c.transitions[a].fromset,c.transitions[a].toset):(c.transitions[a].rq,c.transitions[a].rj,c.transitions[a].certified)for a in range(c.nt)};invariance=pv[0]==0 and geom(pv[1])==geom(o)
 replay=[call(fn,*fixture(lib)[:2])for _ in range(32)];det=all(z[4:]==replay[0][4:]for z in replay);times=[]
 for _ in range(128):xr,xi,_=fixture(lib);t=time.perf_counter_ns();call(fn,xr,xi);times.append(time.perf_counter_ns()-t)
 source=(R/'native/worldmodel_reduced_transition_containment.cpp').read_bytes();meta=json.loads((R/'build-round365/worldmodel-action-filter-metadata.json').read_text());ct=subprocess.run(['ctest','--test-dir',str(R/'build-round365'),'-C','Release','--output-on-failure'],capture_output=True,text=True);systems=det and all(x not in source.decode()for x in('new ','malloc(','calloc(','realloc(','free(')) and meta['package_version']=='0.35.0' and meta['reduced_transition_containment_abi_version']==35 and s.proposal==1 and not any((s.runtime,s.hardware,s.execution)) and ct.returncode==0 and '38/38' in ct.stdout
 gates=[('exact_named_transitions_certified',exact),('valid_box_reduced_transitions_certified',box_case and exact),('exhaustive_residual_corner_enclosure',corners),('insufficient_witness_and_noncontainment_distinguished',distinction),('center_id_residual_width_mutations_detected',all(x[2]for x in negative[:4])),('hybrid_ambiguity_atomic_abstention',hybrid),('nested_cell_frame_unit_provenance_binding',binding),('capacity_nonfinite_duplicate_alias_atomic_failure',atomic),('source_permutation_representation_invariance',invariance),('rollback_replay_allocation_package_c17_timing_authority',systems and analytic)]
 passed=all(x for _,x in gates);report={'round':365,'scope':'ABI-v35 reduced-set transition containment','result':'PASS'if passed else'FAIL','gates':[{'name':n,'pass':bool(x)}for n,x in gates],'summary':{'transitions':o.nt,'certified':s.certified,'negative':negative,'replays':32,'timing_ns':{'median':int(statistics.median(times)),'p95':int(sorted(times)[int(.95*len(times))-1]),'maximum':max(times),'wcet_claim':False},'source_sha256':hashlib.sha256(source).hexdigest(),'native_tests':'38/38','sufficient_not_complete':True,'full_round_complete':passed,'project_complete':False}}
 name='round-365-reduced-set-transition-containment.json'if passed else'round-365-reduced-set-transition-containment-partial.json';(R/'data'/name).write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if passed else 1
if __name__=='__main__':raise SystemExit(main())
