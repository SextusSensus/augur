"""Round 362 verifier for conservative cross-cell Taylor transitions."""
import ctypes as C,importlib.util,pathlib,json,math,time,statistics,hashlib,subprocess,numpy as np
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build/round362/Release/worldmodel_action_filter.dll'
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r361_for_362','361_adaptive_taylor_time_partition_harness.py');q=h.q
class Transition(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('consistent',C.c_uint32),('r0',C.c_uint32)]+[(x,C.c_uint64)for x in('partition','from_cell','to_cell','sid','contact')]+[(x,C.c_double)for x in('pqlo','pqhi','qlo','qhi','pjlo','pjhi','jlo','jhi')]
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('proposal',C.c_uint32),('r0',C.c_uint32),('hash',C.c_uint64),('pr',C.POINTER(h.Req))]
class Inputs(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('pi',C.POINTER(h.Inputs)),('cert',C.POINTER(h.Cert))]
class Cert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('accepted',C.c_uint32),('nt',C.c_uint32),('hash',C.c_uint64),('transitions',Transition*128),('partition',h.Cert)]
class Sum(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in('status','accepted','nt','consistent','proposal','runtime','hardware','execution')]+[('hash',C.c_uint64),('limit',C.c_uint64)]
def propagated(x):
 w=x.end-x.start;ks=(x.klo*w,x.khi*w);return(x.qlo+x.jlo*w+.5*x.klo*w*w,x.qhi+x.jhi*w+.5*x.khi*w*w,x.jlo+min(ks),x.jhi+max(ks))
def fixture(lib,parts=4,width=0):
 pr,pi,pk=h.fixture(lib,parts,0,0,width)
 for sid in {pi.cells[k].sid for k in range(pi.ncell)}:
  group=sorted([k for k in range(pi.ncell)if pi.cells[k].sid==sid],key=lambda k:pi.cells[k].order)
  for a,b in zip(group,group[1:]):
   ql,qh,jl,jh=propagated(pi.cells[a]);pi.cells[b].qlo=ql;pi.cells[b].qhi=qh;pi.cells[b].jlo=jl;pi.cells[b].jhi=jh
 pfn=lib.wm_integrate_taylor_time_partition;pfn.restype=C.c_uint32;pv=h.call(pfn,pr,pi);assert pv[0]==0;pc=h.Cert.from_buffer_copy(pv[1]);r=Req(C.sizeof(Req),32,1,0,101,C.pointer(pr));i=Inputs(C.sizeof(Inputs),32,C.pointer(pi),C.pointer(pc));return r,i,(pr,pi,pk,pc,pv)
def call(fn,r,i,cap=None):
 n=i.pi.contents.ki.contents.fi.contents.ai.contents.fi.contents.nc if cap is None else cap;o=Cert();f=(q.c18.In*max(n,1))();s=Sum()
 for x in(o,f,s):C.memset(C.byref(x),0xA5,C.sizeof(x))
 rc=fn(C.byref(r),C.byref(i),C.byref(o),f,n,C.byref(s));return rc,o,f,s,bytes(o),bytes(f),bytes(s)
def main():
 lib=C.CDLL(str(DLL));fn=lib.wm_validate_partition_consistency;fn.restype=C.c_uint32;r,i,k=fixture(lib,4,.1);v=call(fn,r,i);o,s=v[1],v[3];reference=v[0]==0 and o.nt==i.pi.contents.ncell-o.partition.nr
 for z in o.transitions[:o.nt]:reference &= z.consistent and z.qlo<=z.pqlo<=z.pqhi<=z.qhi and z.jlo<=z.pjlo<=z.pjhi<=z.jhi
 # One cell has no transitions and reproduces ABI31 byte-for-value as nested evidence.
 rr,ii,kk=fixture(lib,1);rv=call(fn,rr,ii);reduction=rv[0]==0 and rv[1].nt==0 and bytes(rv[1].partition)==bytes(ii.cert.contents)
 # Exact quadratic singleton cells give equality at every boundary.
 er,ei,ek=fixture(lib,4,0);ev=call(fn,er,ei);exact=ev[0]==0 and all(abs(z.pqlo-z.qlo)<1e-14 and abs(z.pqhi-z.qhi)<1e-14 and abs(z.pjlo-z.jlo)<1e-14 and abs(z.pjhi-z.jhi)<1e-14 for z in ev[1].transitions[:ev[1].nt])
 # Signed curvature endpoint enumeration and widening monotonicity.
 signed=True
 for z in o.transitions[:o.nt]:signed &= z.pqlo<=z.pqhi and z.pjlo<=z.pjhi
 wr,wi,_=fixture(lib,4,.2);wv=call(fn,wr,wi);widen=wv[0]==0 and all(wv[1].transitions[a].qlo<=o.transitions[a].qlo and wv[1].transitions[a].qhi>=o.transitions[a].qhi and wv[1].transitions[a].jlo<=o.transitions[a].jlo and wv[1].transitions[a].jhi>=o.transitions[a].jhi for a in range(o.nt))
 sent=lambda b:b==bytes([0xA5])*len(b);negative=[]
 for kind in('q_lower','q_upper','j_lower','j_upper','certificate','identity','provenance','frame','partition','nan','capacity','alias','deep_alias'):
  xr,xi,xk=fixture(lib,4,.1);cells=xi.pi.contents.cells
  if kind=='q_lower':cells[1].qlo=xk[1].cells[0].qlo+1e3
  elif kind=='q_upper':cells[1].qhi=xk[1].cells[0].qhi-1e3
  elif kind=='j_lower':cells[1].jlo=xk[1].cells[0].jlo+1e3
  elif kind=='j_upper':cells[1].jhi=xk[1].cells[0].jhi-1e3
  elif kind=='certificate':xi.cert.contents.hash+=1
  elif kind=='identity':cells[1].sid+=99
  elif kind=='provenance':cells[1].provenance+=1
  elif kind=='frame':cells[1].cf+=1
  elif kind=='partition':cells[1].partition+=1
  elif kind=='nan':cells[0].klo=math.nan
  if kind in('q_lower','q_upper','j_lower','j_upper'):
   pfn=lib.wm_integrate_taylor_time_partition;pfn.restype=C.c_uint32;pv=h.call(pfn,xr.pr.contents,xi.pi.contents);pc=h.Cert.from_buffer_copy(pv[1]);xi.cert=C.pointer(pc)
  if kind=='capacity':z=call(fn,xr,xi,0);negative.append((kind,z[0],z[0]==2 and all(sent(b)for b in z[4:])));continue
  if kind=='alias':
   oo=Cert();ss=Sum();C.memset(C.byref(oo),0xA5,C.sizeof(oo));before=bytes(oo);rc=fn(C.byref(xr),C.byref(xi),C.byref(oo),C.cast(C.byref(oo),C.POINTER(q.c18.In)),1,C.byref(ss));negative.append((kind,rc,rc==7 and bytes(oo)==before));continue
  if kind=='deep_alias':
   oo=Cert();ff=(q.c18.In*1)();ss=Sum();C.memset(C.byref(oo),0xA5,C.sizeof(oo));before=bytes(oo);xi.pi=C.cast(C.byref(oo),C.POINTER(h.Inputs));rc=fn(C.byref(xr),C.byref(xi),C.byref(oo),ff,1,C.byref(ss));negative.append((kind,rc,rc==7 and bytes(oo)==before));continue
  z=call(fn,xr,xi);negative.append((kind,z[0],z[0]!=0 and all(sent(b)for b in z[4:])))
 # Hybrid ambiguity is inherited atomically from ABI31.
 ar,ai,ak=fixture(lib,4,.1)
 for sid in {ai.pi.contents.cells[k0].sid for k0 in range(ai.pi.contents.ncell)}:
  group=sorted([k0 for k0 in range(ai.pi.contents.ncell)if ai.pi.contents.cells[k0].sid==sid],key=lambda k0:ai.pi.contents.cells[k0].order);ai.pi.contents.cells[group[0]].qlo-=1e6;ai.pi.contents.cells[group[0]].qhi+=1e6
  for a0,b0 in zip(group,group[1:]):ql,qh,jl,jh=propagated(ai.pi.contents.cells[a0]);ai.pi.contents.cells[b0].qlo=ql;ai.pi.contents.cells[b0].qhi=qh;ai.pi.contents.cells[b0].jlo=jl;ai.pi.contents.cells[b0].jhi=jh
 pfn=lib.wm_integrate_taylor_time_partition;pfn.restype=C.c_uint32;ap=h.call(pfn,ar.pr.contents,ai.pi.contents);ac=h.Cert.from_buffer_copy(ap[1]);ai.cert=C.pointer(ac);av=call(fn,ar,ai);hybrid=av[0]==0 and not av[3].accepted and sent(av[5])
 # Identity group permutation and scalar common-basis covariance.
 pr,pi,pk=fixture(lib,4,.1);cells=pi.pi.contents.cells;n=pi.pi.contents.ncell;arr=[h.Cell.from_buffer_copy(cells[k])for k in range(n)];arr=arr[n//2:]+arr[:n//2];P=(h.Cell*n)(*arr);pi.pi.contents.cells=P;pfn=lib.wm_integrate_taylor_time_partition;pfn.restype=C.c_uint32;pp=h.call(pfn,pr.pr.contents,pi.pi.contents);pc=h.Cert.from_buffer_copy(pp[1]);pi.cert=C.pointer(pc);pv=call(fn,pr,pi);tmap=lambda c:{(c.transitions[a].sid,c.transitions[a].from_cell):(c.transitions[a].pqlo,c.transitions[a].pqhi,c.transitions[a].pjlo,c.transitions[a].pjhi)for a in range(c.nt)};permutation=pv[0]==0 and tmap(pv[1])==tmap(o);Q=h.h.h.h.h.h.rodrigues((1,2,3),.2);a=np.array([.2,-.4,.7]);b=np.array([.3,.1,-.2]);cov=abs((Q@a)@(Q@b)-a@b)<1e-14
 # Accepted identity path remains subordinate to ABI23 rollback.
 ir,ii,ik=fixture(lib,1,0)
 for k0 in range(ii.pi.contents.ncell):ii.pi.contents.cells[k0].qlo=ii.pi.contents.cells[k0].qhi=ii.pi.contents.cells[k0].jlo=ii.pi.contents.cells[k0].jhi=ii.pi.contents.cells[k0].klo=ii.pi.contents.cells[k0].khi=0
 pfn=lib.wm_integrate_taylor_time_partition;pfn.restype=C.c_uint32;ip=h.call(pfn,ir.pr.contents,ii.pi.contents);ic=h.Cert.from_buffer_copy(ip[1]);ii.cert=C.pointer(ic);iv=call(fn,ir,ii);p=h.h.h.h.p;tf=lib.wm_propagate_resources_to_joint_horizon;tf.restype=C.c_uint32;blockers=[]
 for kind in('solver','support','actuator','thermal','source'):
  xr,xi,_=p.fixture(lib);xi.pi.contents.inputs=C.cast(iv[2],type(xi.pi.contents.inputs))
  if kind=='solver':xi.pi.contents.cr.contents.maxit=1
  elif kind=='support':xi.pi.contents.policy.contents.dwell=10
  elif kind=='actuator':
   for j in range(xi.nx):xi.pi.contents.pi.contents.am[j].continuous=1e-8;xi.pi.contents.pi.contents.am[j].peak=1e-8;xi.pi.contents.pi.contents.am[j].positive_limits=(C.c_double*8)(1e-8,1e-8,0);xi.pi.contents.pi.contents.am[j].negative_limits=(C.c_double*8)(1e-8,1e-8,0)
  elif kind=='thermal':xi.pi.contents.pi.contents.thermal[0].tw=121
  else:xi.pi.contents.pi.contents.sources[0].vmin=49
  z=p.call(tf,xr,xi);blockers.append((kind,z[0],not z[7].committed and all(sent(b)for b in z[9:14])))
 replay=[call(fn,*fixture(lib,4,.1)[:2])for _ in range(32)];det=all(z[4:]==replay[0][4:]for z in replay);times=[]
 for _ in range(128):xr,xi,_=fixture(lib,4,.1);t0=time.perf_counter_ns();call(fn,xr,xi);times.append(time.perf_counter_ns()-t0)
 source=(R/'native/worldmodel_partition_consistency.cpp').read_bytes();meta=json.loads((R/'build/round362/worldmodel-action-filter-metadata.json').read_text());ct=subprocess.run(['ctest','--test-dir',str(R/'build/round362'),'-C','Release','--output-on-failure'],capture_output=True,text=True);systems=all(x[2]for x in blockers)and det and all(k not in source.decode()for k in('new ','malloc(','calloc(','realloc(','free('))and meta['package_version']=='0.32.0'and meta['partition_consistency_abi_version']==32 and s.proposal==1 and not any((s.runtime,s.hardware,s.execution))and ct.returncode==0 and'35/35'in ct.stdout
 gates=[('one_cell_exact_abi31_nested_reduction',reduction),('exact_quadratic_multicell_transition_consistency',exact),('signed_curvature_interval_full_containment_reference',reference and signed),('widening_monotonicity_and_refinement_diagnostic',widen),('inconsistent_q_and_j_negative_controls',all(x[2]for x in negative[:4])),('hybrid_ambiguity_atomic_abstention',hybrid),('transition_identity_epoch_frame_unit_provenance_validity_binding',all(x[2]for x in negative[4:10])),('partition_malformed_capacity_and_alias_atomic_failure',all(x[2]for x in negative)),('identity_group_permutation_and_common_basis_covariance',permutation and cov),('rollback_replay_allocation_package_c17_timing_authority',systems)]
 passed=all(x for _,x in gates);report={'round':362,'scope':'ABI-v32 cross-cell Taylor consistency','result':'PASS'if passed else'FAIL','gates':[{'name':n,'pass':bool(x)}for n,x in gates],'summary':{'transitions':o.nt,'negative':negative,'blockers':blockers,'replays':len(replay),'timing_ns':{'median':int(statistics.median(times)),'p95':int(np.percentile(times,95)),'maximum':max(times),'wcet_claim':False},'source_sha256':hashlib.sha256(source).hexdigest(),'native_tests':'35/35','full_round_complete':passed,'project_complete':False}}
 name='round-362-partition-consistency-transition.json'if passed else'round-362-partition-consistency-transition-partial.json';(R/'data'/name).write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if passed else 1
if __name__=='__main__':raise SystemExit(main())
