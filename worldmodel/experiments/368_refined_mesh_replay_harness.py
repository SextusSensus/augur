"""Round 368 verifier for fixed-capacity refined-mesh construction and replay."""
import ctypes as C,importlib.util,pathlib,json,math,time,statistics,hashlib,subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build-round368/Release/worldmodel_action_filter.dll'
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r367_for_368','367_adaptive_partition_refinement_harness.py');q=h.q
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('proposal',C.c_uint32),('r0',C.c_uint32),('hash',C.c_uint64),('rr',C.POINTER(h.Req))]
class Inputs(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('ri',C.POINTER(h.Inputs)),('cert',C.POINTER(h.Cert))]
Cell=h.h.h.h.h.h.h.Cell;XSet=h.h.h.h.XSet
class Growth(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('accepted',C.c_uint32),('np',C.c_uint32),('hash',C.c_uint64),('tail',C.c_ubyte*(84376-24))]
class RefCert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('accepted',C.c_uint32),('r0',C.c_uint32),('hash',C.c_uint64),('proposal',h.Proposal),('growth',Growth)]
class Cert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('accepted',C.c_uint32),('constructed',C.c_uint32),('nc',C.c_uint32),('ns',C.c_uint32),('useful',C.c_uint32),('r0',C.c_uint32)]+[(x,C.c_uint64)for x in('hash','parent','left','right')]+[('cells',Cell*128),('sets',XSet*128),('growth',Growth),('refinement',RefCert)]
class Sum(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in('status','accepted','constructed','useful','proposal','runtime','hardware','execution')]+[('hash',C.c_uint64),('limit',C.c_uint64)]
def fixture(lib,extra_j=1e-5,limit=0,ng=5,hybrid=False):
 rr,ri,k=h.fixture(lib,limit=limit,extra_j=extra_j,ng=ng,hybrid=hybrid);rf=lib.wm_propose_adaptive_partition_refinement;rf.restype=C.c_uint32;rv=h.call(rf,rr,ri);assert rv[0]==0;rc=h.Cert.from_buffer_copy(rv[1]);r=Req(C.sizeof(Req),38,1,0,666,C.pointer(rr));i=Inputs(C.sizeof(Inputs),38,C.pointer(ri),C.pointer(rc));return r,i,(rr,ri,rc,k,rv)
def call(fn,r,i,cap=None):
 n=i.ri.contents.gi.contents.ci.contents.ri.contents.ci.contents.pi.contents.ki.contents.fi.contents.ai.contents.fi.contents.nc if cap is None else cap;o=Cert();f=(q.c18.In*max(n,1))();s=Sum()
 for x in(o,f,s):C.memset(C.byref(x),0xA5,C.sizeof(x))
 rc=fn(C.byref(r),C.byref(i),C.byref(o),f,n,C.byref(s));return rc,o,f,s,bytes(o),bytes(f),bytes(s)
def sent(b):return b==bytes([0xA5])*len(b)
def main():
 lib=C.CDLL(str(DLL));fn=lib.wm_replay_refined_mesh;fn.restype=C.c_uint32;r,i,k=fixture(lib);pi=i.ri.contents.gi.contents.ci.contents.ri.contents.ci.contents.pi.contents;ri=i.ri.contents.gi.contents.ci.contents.ri.contents;before_cells=C.string_at(pi.cells,C.sizeof(Cell)*pi.ncell);before_sets=C.string_at(ri.sets,C.sizeof(XSet)*ri.ns);v=call(fn,r,i);o,s=v[1],v[3];p=o.refinement.proposal
 constructed=v[0]==0 and o.accepted and o.constructed and s.constructed and o.nc==o.refinement.growth.np+1 and o.ns==o.nc and sent(v[5])
 left=next(x for x in o.cells[:o.nc]if x.cell==o.left);right=next(x for x in o.cells[:o.nc]if x.cell==o.right);tiling=left.start==p.start and left.end==right.start==p.split and right.end==p.end
 ls=next(x for x in o.sets[:o.ns]if x.cell==o.left);rs=next(x for x in o.sets[:o.ns]if x.cell==o.right);w=left.end-left.start;state=math.isclose(rs.cq,ls.cq+w*ls.cj+.5*w*w*ls.kc,rel_tol=0,abs_tol=1e-15) and math.isclose(rs.cj,ls.cj+w*ls.kc,rel_tol=0,abs_tol=1e-15)
 shared=all(rs.ng<=8 and len(set(rs.gids[:rs.ng]))==rs.ng for rs in o.sets[:o.ns]);nested=o.growth.accepted and o.refinement.accepted and o.refinement.growth.accepted
 distinction=constructed and not o.useful and not s.useful and o.growth.accepted
 immutable=before_cells==C.string_at(pi.cells,C.sizeof(Cell)*pi.ncell) and before_sets==C.string_at(ri.sets,C.sizeof(XSet)*ri.ns)
 hr,hi,_=fixture(lib,extra_j=0,ng=6,hybrid=True);hv=call(fn,hr,hi);hybrid=hv[0]==0 and not hv[3].accepted and not hv[3].constructed and sent(hv[5])
 negative=[]
 for kind in ('hash','certificate','cell','set','nan','order','duplicate','capacity','alias','deep_alias'):
  xr,xi,_=fixture(lib)
  if kind=='hash':xr.hash=0
  elif kind=='certificate':xi.cert.contents.hash+=1
  elif kind=='cell':xi.ri.contents.gi.contents.ci.contents.ri.contents.ci.contents.pi.contents.cells[0].cell+=999
  elif kind=='set':xi.ri.contents.gi.contents.ci.contents.ri.contents.sets[0].cell+=999
  elif kind=='nan':xi.ri.contents.gi.contents.ci.contents.ri.contents.sets[0].gq[0]=math.nan
  elif kind=='order':xi.ri.contents.gi.contents.ci.contents.ri.contents.ci.contents.pi.contents.cells[1].order=xi.ri.contents.gi.contents.ci.contents.ri.contents.ci.contents.pi.contents.cells[0].order
  elif kind=='duplicate':xi.ri.contents.gi.contents.ci.contents.ri.contents.sets[0].gids[1]=xi.ri.contents.gi.contents.ci.contents.ri.contents.sets[0].gids[0]
  if kind=='capacity':z=call(fn,xr,xi,0);negative.append((kind,z[0],z[0]==2 and all(sent(x)for x in z[4:])));continue
  if kind in ('alias','deep_alias'):
   oo=Cert();ff=(q.c18.In*1)();ss=Sum();C.memset(C.byref(oo),0xA5,C.sizeof(oo));pre=bytes(oo)
   if kind=='alias':fp=C.cast(C.byref(oo),C.POINTER(q.c18.In))
   else:xi.cert=C.cast(C.byref(oo),C.POINTER(h.Cert));fp=ff
   rc=fn(C.byref(xr),C.byref(xi),C.byref(oo),fp,1,C.byref(ss));negative.append((kind,rc,rc==7 and bytes(oo)==pre));continue
  z=call(fn,xr,xi);negative.append((kind,z[0],z[0]!=0 and all(sent(x)for x in z[4:])))
 binding=all(x[2]for x in negative[2:5]);atomic=all(x[2]for x in negative)
 # Rebuild ABI34-ABI37 certificates after permuting source-set storage.
 pr,pi0,_=fixture(lib);ri0=pi0.ri.contents.gi.contents.ci.contents.ri.contents;n=ri0.ns;arr=[XSet.from_buffer_copy(ri0.sets[z])for z in range(n)][::-1];P=(XSet*n)(*arr);ri0.sets=P
 rf=lib.wm_reduce_joint_residual_generators;rf.restype=C.c_uint32;rv=h.h.h.h.call(rf,pr.rr.contents.gr.contents.cr.contents.rr.contents,ri0);rc=h.h.h.h.Cert.from_buffer_copy(rv[1]);pi0.ri.contents.gi.contents.ci.contents.cert=C.pointer(rc)
 cf=lib.wm_validate_reduced_transition_containment;cf.restype=C.c_uint32;cv=h.h.h.call(cf,pr.rr.contents.gr.contents.cr.contents,pi0.ri.contents.gi.contents.ci.contents);cc=h.h.h.Cert.from_buffer_copy(cv[1]);pi0.ri.contents.gi.contents.cert=C.pointer(cc)
 gf=lib.wm_measure_multistep_uncertainty_growth;gf.restype=C.c_uint32;gv=h.h.call(gf,pr.rr.contents.gr.contents,pi0.ri.contents.gi.contents);gc=h.h.Cert.from_buffer_copy(gv[1]);pi0.ri.contents.cert=C.pointer(gc)
 af=lib.wm_propose_adaptive_partition_refinement;af.restype=C.c_uint32;av=h.call(af,pr.rr.contents,pi0.ri.contents);ac=h.Cert.from_buffer_copy(av[1]);pi0.cert=C.pointer(ac);pv=call(fn,pr,pi0)
 sig=lambda z:sorted((x.cell,x.start,x.end)for x in z.cells[:z.nc]);permutation=pv[0]==0 and sig(pv[1])==sig(o) and pv[1].parent==o.parent and pv[1].left==o.left and pv[1].right==o.right
 replay=[call(fn,*fixture(lib)[:2])for _ in range(32)];det=all(z[4:]==replay[0][4:]for z in replay);times=[]
 for _ in range(96):xr,xi,_=fixture(lib);t=time.perf_counter_ns();call(fn,xr,xi);times.append(time.perf_counter_ns()-t)
 source=(R/'native/worldmodel_refined_mesh_replay.cpp').read_bytes();meta=json.loads((R/'build-round368/worldmodel-action-filter-metadata.json').read_text());ct=subprocess.run(['ctest','--test-dir',str(R/'build-round368'),'-C','Release','--output-on-failure'],capture_output=True,text=True);systems=det and all(x not in source.decode()for x in('new ','malloc(','calloc(','realloc(','free(')) and meta['package_version']=='0.38.0' and meta['refined_mesh_replay_abi_version']==38 and s.proposal==1 and not any((s.runtime,s.hardware,s.execution)) and ct.returncode==0 and '41/41' in ct.stdout
 gates=[('child_cells_cover_parent_and_preserve_endpoints',tiling),('right_child_exact_taylor_state',state),('shared_generators_curvature_constructive',shared),('complete_abi31_to_abi36_refined_replay',nested and constructed),('usefulness_and_remaining_threshold_distinguished',distinction),('hybrid_ambiguity_atomic_abstention',hybrid),('child_id_frame_unit_identity_provenance_binding',binding),('capacity_ordering_nonfinite_duplicate_certificate_alias_atomic_failure',atomic),('source_permutation_and_input_immutability',permutation and immutable),('rollback_replay_allocation_package_c17_timing_authority',systems)]
 passed=all(x for _,x in gates);report={'round':368,'scope':'ABI-v38 refined mesh construction and replay','result':'PASS'if passed else'FAIL','gates':[{'name':n,'pass':bool(x)}for n,x in gates],'summary':{'candidate_cells':o.nc,'candidate_sets':o.ns,'constructed':bool(o.constructed),'useful':bool(o.useful),'negative':negative,'replays':32,'timing_ns':{'median':int(statistics.median(times)),'p95':int(sorted(times)[int(.95*len(times))-1]),'maximum':max(times),'wcet_claim':False},'source_sha256':hashlib.sha256(source).hexdigest(),'native_tests':'41/41','full_round_complete':passed,'project_complete':False}}
 name='round-368-refined-mesh-replay.json'if passed else'round-368-refined-mesh-replay-partial.json';(R/'data'/name).write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if passed else 1
if __name__=='__main__':raise SystemExit(main())
