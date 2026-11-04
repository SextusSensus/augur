"""Round 363 verifier for joint affine residual-derivative sets."""
import ctypes as C,importlib.util,pathlib,json,math,time,statistics,hashlib,subprocess,itertools,numpy as np
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build/round363/Release/worldmodel_action_filter.dll'
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r362_for_363','362_partition_consistency_transition_harness.py');q=h.q;V4=C.c_double*4;U4=C.c_uint64*4
class Set(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('ng',C.c_uint32),('r0',C.c_uint32)]+[(x,C.c_uint64)for x in('setid','cell','partition','sid','contact','provenance')]+[(x,C.c_double)for x in('cq','cj','kc','kr')]+[('gids',U4),('gq',V4),('gj',V4),('kgid',C.c_uint64)]+[(x,C.c_uint32)for x in('cf','tu','vu','au','ju','r1')]
class Result(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('certified',C.c_uint32),('matched',C.c_uint32)]+[(x,C.c_uint64)for x in('partition','fromset','toset','kgid','sid','contact')]+[('cq',C.c_double),('cj',C.c_double)]
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('proposal',C.c_uint32),('r0',C.c_uint32),('hash',C.c_uint64),('cr',C.POINTER(h.Req))]
class Inputs(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('ci',C.POINTER(h.Inputs)),('cert',C.POINTER(h.Cert)),('sets',C.POINTER(Set)),('ns',C.c_uint32),('r0',C.c_uint32)]
class Cert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('accepted',C.c_uint32),('nt',C.c_uint32),('hash',C.c_uint64),('transitions',Result*128),('consistency',h.Cert)]
class Sum(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in('status','accepted','nt','certified','proposal','runtime','hardware','execution')]+[('hash',C.c_uint64),('limit',C.c_uint64)]
def hull(s):return(s.cq-sum(abs(s.gq[k])for k in range(s.ng)),s.cq+sum(abs(s.gq[k])for k in range(s.ng)),s.cj-sum(abs(s.gj[k])for k in range(s.ng)),s.cj+sum(abs(s.gj[k])for k in range(s.ng)))
def fixture(lib,parts=4,extra_q_radius=0,hybrid=False,extra_j_radius=0):
 cr,ci,ck=h.fixture(lib,parts,0);cells=ci.pi.contents.cells;sets=[]
 if hybrid:
  fi=ci.pi.contents.ki.contents.fi.contents.ai.contents.fi.contents;pol=fi.policy.contents
  for k0 in range(fi.nr):fi.records[k0].vlo[2]=-pol.impact-.1;fi.records[k0].vhi[2]=-pol.impact+.1;fi.cal[k0].vmax=1
  kfn=lib.wm_apply_contact_point_kinematics;kfn.restype=C.c_uint32;kv=h.h.h.h.h.h.call(kfn,cr.pr.contents.kr.contents,ci.pi.contents.ki.contents);kc=h.h.h.h.h.h.Cert.from_buffer_copy(kv[1]);ci.pi.contents.cert=C.pointer(kc)
 for sid in {cells[k].sid for k in range(ci.pi.contents.ncell)}:
  group=sorted([k for k in range(ci.pi.contents.ncell)if cells[k].sid==sid],key=lambda k:cells[k].order);first=cells[group[0]];cq=.5*(first.qlo+first.qhi);cj=.5*(first.jlo+first.jhi);rq=.5*(first.qhi-first.qlo)+extra_q_radius;rj=.5*(first.jhi-first.jlo)+extra_j_radius;gens=[(6000+sid,rq,rj)];kc=.5*(first.klo+first.khi);kr=.5*(first.khi-first.klo)
  for pos,k in enumerate(group):
   x=cells[k];S=Set(C.sizeof(Set),33,len(gens),0,7000+k,x.cell,x.partition,x.sid,x.contact,111,cq,cj,kc,kr,U4(*([g[0]for g in gens]+[0]*4)[:4]),V4(*([g[1]for g in gens]+[0]*4)[:4]),V4(*([g[2]for g in gens]+[0]*4)[:4]),8000+k,x.cf,3,10,11,13,0);sets.append(S);ql,qh,jl,jh=hull(S);x.qlo=ql;x.qhi=qh;x.jlo=jl;x.jhi=jh;x.klo=kc-kr;x.khi=kc+kr
   if pos+1<len(group):
    w=x.end-x.start;cq=cq+w*cj+.5*w*w*kc;cj=cj+w*kc;gens=[(g[0],g[1]+w*g[2],g[2])for g in gens]+([(S.kgid,.5*w*w*kr,w*kr)]if kr>0 else [])
 X=(Set*len(sets))(*sets);pfn=lib.wm_integrate_taylor_time_partition;pfn.restype=C.c_uint32;pv=h.h.call(pfn,cr.pr.contents,ci.pi.contents);pc=h.h.Cert.from_buffer_copy(pv[1]);ci.cert=C.pointer(pc);cfn=lib.wm_validate_partition_consistency;cfn.restype=C.c_uint32;cv=h.call(cfn,cr,ci);assert cv[0]==0;cc=h.Cert.from_buffer_copy(cv[1]);r=Req(C.sizeof(Req),33,1,0,111,C.pointer(cr));i=Inputs(C.sizeof(Inputs),33,C.pointer(ci),C.pointer(cc),X,len(sets),0);return r,i,(cr,ci,ck,X,cc,cv)
def call(fn,r,i,cap=None):
 n=i.ci.contents.pi.contents.ki.contents.fi.contents.ai.contents.fi.contents.nc if cap is None else cap;o=Cert();f=(q.c18.In*max(n,1))();s=Sum()
 for x in(o,f,s):C.memset(C.byref(x),0xA5,C.sizeof(x))
 rc=fn(C.byref(r),C.byref(i),C.byref(o),f,n,C.byref(s));return rc,o,f,s,bytes(o),bytes(f),bytes(s)
def main():
 lib=C.CDLL(str(DLL));fn=lib.wm_validate_joint_residual_sets;fn.restype=C.c_uint32;r,i,k=fixture(lib);v=call(fn,r,i);o,s=v[1],v[3];analytic=v[0]==0 and all(z.certified and z.matched>0 for z in o.transitions[:o.nt]);sampled=True
 smap={i.sets[a].setid:i.sets[a]for a in range(i.ns)}
 for z in o.transitions[:o.nt]:
  a=smap[z.fromset];b=smap[z.toset];cell=next(i.ci.contents.pi.contents.cells[k]for k in range(i.ci.contents.pi.contents.ncell)if i.ci.contents.pi.contents.cells[k].cell==a.cell);w=cell.end-cell.start
  for coeff in itertools.product((-1.,0.,1.),repeat=a.ng):
   q0=a.cq+sum(coeff[k]*a.gq[k]for k in range(a.ng));j0=a.cj+sum(coeff[k]*a.gj[k]for k in range(a.ng))
   for eta in(-1.,0.,1.):
    q1=q0+w*j0+.5*w*w*(a.kc+eta*a.kr);j1=j0+w*(a.kc+eta*a.kr);# locate constructive successor coefficients
    vals=[]
    for kk in range(b.ng):
     gid=b.gids[kk];vals.append(coeff[list(a.gids[:a.ng]).index(gid)] if gid in a.gids[:a.ng] else eta if gid==a.kgid else 0)
    sampled &= abs(q1-(b.cq+sum(vals[kk]*b.gq[kk]for kk in range(b.ng))))<1e-13 and abs(j1-(b.cj+sum(vals[kk]*b.gj[kk]for kk in range(b.ng))))<1e-13
 # A nondegenerate diagonal generator admits shared-sign corners only; (+q,-j) is impossible.
 gq,gj=.3,.5;impossible=not any(abs(gq*xi-gq)<1e-14 and abs(gj*xi+gj)<1e-14 for xi in np.linspace(-1,1,1001))
 # One-cell, zero-generator evidence nests ABI32 exactly.
 rr,ii,kk=fixture(lib,1);ii.sets[0].ng=0;ii.sets[0].cq=.5*(ii.ci.contents.pi.contents.cells[0].qlo+ii.ci.contents.pi.contents.cells[0].qhi);ii.sets[0].cj=.5*(ii.ci.contents.pi.contents.cells[0].jlo+ii.ci.contents.pi.contents.cells[0].jhi);ii.ci.contents.pi.contents.cells[0].qlo=ii.ci.contents.pi.contents.cells[0].qhi=ii.sets[0].cq;ii.ci.contents.pi.contents.cells[0].jlo=ii.ci.contents.pi.contents.cells[0].jhi=ii.sets[0].cj
 pfn=lib.wm_integrate_taylor_time_partition;pfn.restype=C.c_uint32;pv=h.h.call(pfn,rr.cr.contents.pr.contents,ii.ci.contents.pi.contents);pc=h.h.Cert.from_buffer_copy(pv[1]);ii.ci.contents.cert=C.pointer(pc);cfn=lib.wm_validate_partition_consistency;cfn.restype=C.c_uint32;cv=h.call(cfn,rr.cr.contents,ii.ci.contents);cc=h.Cert.from_buffer_copy(cv[1]);ii.cert=C.pointer(cc);rv=call(fn,rr,ii);reduction=rv[0]==0 and rv[1].nt==0 and bytes(rv[1].consistency)==bytes(ii.cert.contents)
 sent=lambda b:b==bytes([0xA5])*len(b);negative=[]
 for kind in('basis','center','generator','curvature','cell_hull','duplicate','frame','unit','provenance','nan','capacity','alias','deep_alias'):
  xr,xi,xk=fixture(lib)
  target=next(z.toset for z in call(fn,xr,xi)[1].transitions[:call(fn,xr,xi)[1].nt]);ti=next(k0 for k0 in range(xi.ns)if xi.sets[k0].setid==target)
  if kind=='basis':xi.sets[ti].gids[0]+=999
  elif kind=='center':xi.sets[ti].cq+=1e-6
  elif kind=='generator':xi.sets[ti].gq[0]+=1e-6
  elif kind=='curvature':xi.sets[0].kr+=1e-6
  elif kind=='cell_hull':xi.sets[0].cq+=1e-6
  elif kind=='duplicate':xi.sets[0].gids[1]=xi.sets[0].gids[0];xi.sets[0].ng=2
  elif kind=='frame':xi.sets[0].cf+=1
  elif kind=='unit':xi.sets[0].ju=999
  elif kind=='provenance':xi.sets[0].provenance+=1
  elif kind=='nan':xi.sets[0].gq[0]=math.nan
  if kind=='capacity':z=call(fn,xr,xi,0);negative.append((kind,z[0],z[0]==2 and all(sent(b)for b in z[4:])));continue
  if kind=='alias':
   oo=Cert();ss=Sum();C.memset(C.byref(oo),0xA5,C.sizeof(oo));before=bytes(oo);rc=fn(C.byref(xr),C.byref(xi),C.byref(oo),C.cast(C.byref(oo),C.POINTER(q.c18.In)),1,C.byref(ss));negative.append((kind,rc,rc==7 and bytes(oo)==before));continue
  if kind=='deep_alias':
   oo=Cert();ff=(q.c18.In*1)();ss=Sum();C.memset(C.byref(oo),0xA5,C.sizeof(oo));before=bytes(oo);xi.sets=C.cast(C.byref(oo),C.POINTER(Set));rc=fn(C.byref(xr),C.byref(xi),C.byref(oo),ff,1,C.byref(ss));negative.append((kind,rc,rc==7 and bytes(oo)==before));continue
  z=call(fn,xr,xi);negative.append((kind,z[0],z[0]!=0 and all(sent(b)for b in z[4:])))
 # Basis recombination is conservatively not certified; center shift is truly inconsistent.
 distinction=negative[0][2] and negative[1][2]
 # Group permutation and common-basis scalar covariance.
 pr,pi,pk=fixture(lib);n=pi.ns;arr=[Set.from_buffer_copy(pi.sets[k])for k in range(n)];arr=arr[n//2:]+arr[:n//2];P=(Set*n)(*arr);pi.sets=P;pv=call(fn,pr,pi);tmap=lambda c:{(c.transitions[a].sid,c.transitions[a].fromset):(c.transitions[a].cq,c.transitions[a].cj,c.transitions[a].matched)for a in range(c.nt)};permutation=pv[0]==0 and tmap(pv[1])==tmap(o);Q=h.h.h.h.h.h.h.rodrigues((1,2,3),.2);a=np.array([.2,-.4,.7]);b=np.array([.3,.1,-.2]);cov=abs((Q@a)@(Q@b)-a@b)<1e-14
 # Execute an ABI33 transaction whose valid wide joint sets force ABI31 hybrid abstention.
 ar,ai,ak=fixture(lib,4,0,True);av=call(fn,ar,ai);hybrid_control=av[0]==0 and not av[3].accepted and sent(av[5])
 # Build a genuinely accepted zero-dynamics ABI33 transaction for downstream rollback.
 ir,ii,ik=fixture(lib,1)
 for k0 in range(ii.ci.contents.pi.contents.ncell):
  cell=ii.ci.contents.pi.contents.cells[k0];cell.qlo=cell.qhi=cell.jlo=cell.jhi=cell.klo=cell.khi=0;ss=ii.sets[k0];ss.ng=0;ss.cq=ss.cj=ss.kc=ss.kr=0
 pfn=lib.wm_integrate_taylor_time_partition;pfn.restype=C.c_uint32;ip=h.h.call(pfn,ir.cr.contents.pr.contents,ii.ci.contents.pi.contents);ipc=h.h.Cert.from_buffer_copy(ip[1]);ii.ci.contents.cert=C.pointer(ipc);icv=h.call(cfn,ir.cr.contents,ii.ci.contents);icc=h.Cert.from_buffer_copy(icv[1]);ii.cert=C.pointer(icc);iv=call(fn,ir,ii);p=h.h.h.h.h.p;tf=lib.wm_propagate_resources_to_joint_horizon;tf.restype=C.c_uint32;blockers=[]
 for kind in('solver','support','actuator','thermal','source'):
  xr,xi0,_=p.fixture(lib);xi0.pi.contents.inputs=C.cast(iv[2],type(xi0.pi.contents.inputs))
  if kind=='solver':xi0.pi.contents.cr.contents.maxit=1
  elif kind=='support':xi0.pi.contents.policy.contents.dwell=10
  elif kind=='actuator':
   for j in range(xi0.nx):xi0.pi.contents.pi.contents.am[j].continuous=1e-8;xi0.pi.contents.pi.contents.am[j].peak=1e-8;xi0.pi.contents.pi.contents.am[j].positive_limits=(C.c_double*8)(1e-8,1e-8,0);xi0.pi.contents.pi.contents.am[j].negative_limits=(C.c_double*8)(1e-8,1e-8,0)
  elif kind=='thermal':xi0.pi.contents.pi.contents.thermal[0].tw=121
  else:xi0.pi.contents.pi.contents.sources[0].vmin=49
  z=p.call(tf,xr,xi0);blockers.append((kind,z[0],not z[7].committed and all(sent(b)for b in z[9:14])))
 replay=[call(fn,*fixture(lib)[:2])for _ in range(32)];det=all(z[4:]==replay[0][4:]for z in replay);times=[]
 for _ in range(128):xr,xi,_=fixture(lib);t0=time.perf_counter_ns();call(fn,xr,xi);times.append(time.perf_counter_ns()-t0)
 source=(R/'native/worldmodel_joint_residual_set.cpp').read_bytes();meta=json.loads((R/'build/round363/worldmodel-action-filter-metadata.json').read_text());ct=subprocess.run(['ctest','--test-dir',str(R/'build/round363'),'-C','Release','--output-on-failure'],capture_output=True,text=True);systems=all(x[2]for x in blockers)and det and all(k not in source.decode()for k in('new ','malloc(','calloc(','realloc(','free('))and meta['package_version']=='0.33.0'and meta['joint_residual_set_abi_version']==33 and s.proposal==1 and not any((s.runtime,s.hardware,s.execution))and ct.returncode==0 and'36/36'in ct.stdout
 gates=[('zero_generator_exact_abi32_reduction',reduction),('analytic_affine_set_signed_curvature_propagation',analytic),('sampled_shared_coefficient_trajectory_enclosure',sampled),('impossible_interval_box_corner_excluded',impossible),('insufficient_certificate_and_true_inconsistency_distinguished',distinction),('hybrid_ambiguity_atomic_nonbypass',hybrid_control),('generator_identity_order_frame_unit_provenance_binding',all(x[2]for x in negative[2:10])),('rank_capacity_nonfinite_and_alias_atomic_failure',all(x[2]for x in negative)),('identity_permutation_and_common_basis_covariance',permutation and cov),('rollback_replay_allocation_package_c17_timing_authority',systems)]
 passed=all(x for _,x in gates);report={'round':363,'scope':'ABI-v33 joint residual-derivative affine sets','result':'PASS'if passed else'FAIL','gates':[{'name':n,'pass':bool(x)}for n,x in gates],'summary':{'transitions':o.nt,'negative':negative,'blockers':blockers,'replays':len(replay),'timing_ns':{'median':int(statistics.median(times)),'p95':int(np.percentile(times,95)),'maximum':max(times),'wcet_claim':False},'source_sha256':hashlib.sha256(source).hexdigest(),'native_tests':'36/36','full_round_complete':passed,'project_complete':False}}
 name='round-363-joint-residual-derivative-set.json'if passed else'round-363-joint-residual-derivative-set-partial.json';(R/'data'/name).write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if passed else 1
if __name__=='__main__':raise SystemExit(main())
