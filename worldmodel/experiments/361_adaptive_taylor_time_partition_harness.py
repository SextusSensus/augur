"""Round 361 verifier for bounded Taylor time partitions."""
import ctypes as C,importlib.util,pathlib,itertools,json,math,time,statistics,hashlib,subprocess,numpy as np
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build/round361/Release/worldmodel_action_filter.dll'
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r360_for_361','360_interval_taylor_geometry_remainder_harness.py');q=h.q
class Cell(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint64)for x in('cell','partition','kid','sid','cid','contact','provenance')]+[(x,C.c_double)for x in('start','end','qlo','qhi','jlo','jhi','klo','khi','valid_from','valid_until')]+[(x,C.c_uint32)for x in('cf','tu','vu','au','ju','order','r0','r1')]
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('proposal',C.c_uint32),('r0',C.c_uint32),('hash',C.c_uint64),('horizon',C.c_double),('kr',C.POINTER(h.h.h.h.Req))]
class Inputs(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('ki',C.POINTER(h.h.h.h.Inputs)),('cert',C.POINTER(h.h.h.h.Cert)),('cells',C.POINTER(Cell)),('ncell',C.c_uint32),('r0',C.c_uint32)]
class Result(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('corrected',C.c_uint32),('ncell',C.c_uint32)]+[(x,C.c_uint64)for x in('partition','kid','sid','contact')]+[(x,C.c_double)for x in('dl','du','ilo','ihi','bglo','bghi','glo','ghi')]
class Cert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('accepted',C.c_uint32),('nr',C.c_uint32),('hash',C.c_uint64),('records',Result*32),('fusion',h.h.h.h.h.h.Cert)]
class Sum(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in('status','accepted','nr','ncell','proposal','runtime','hardware','execution')]+[('hash',C.c_uint64),('limit',C.c_uint64)]
def fixture(lib,parts=1,qwidth=0,jwidth=0,kwidth=0):
 tr,ti,tk=h.fixture(lib,.4,.4,.7,.7);kc=ti.cert.contents;cells=[]
 for a in range(ti.nc):
  kp=kc.records[a];t=kc.async_cert.records[a];q0=.5*(kp.glo+kp.ghi)-.5*(kp.vlo[2]+kp.vhi[2]);du=t.du;w=du/parts;src=ti.ki.contents.fi.contents.ai.contents.fi.contents.records[a]
  for m in range(parts):
   age=m*w;qv=q0+.4*age+.5*.7*age*age;jv=.4+.7*age;ql=kp.glo-kp.vhi[2] if parts==1 else qv-qwidth;qh=kp.ghi-kp.vlo[2] if parts==1 else qv+qwidth;cells.append(Cell(C.sizeof(Cell),31,4000+a*parts+m,5000+a,kp.kid,kp.sid,src.cid,kp.contact,91,age,(m+1)*w,ql,qh,jv-jwidth,jv+jwidth,.7-kwidth,.7+kwidth,tr.horizon-.1,tr.horizon+.1,tr.kr.contents.horizon,3,10,11,13,m,0,0))
 X=(Cell*len(cells))(*cells);r=Req(C.sizeof(Req),31,1,0,91,tr.horizon,tr.kr);i=Inputs(C.sizeof(Inputs),31,ti.ki,ti.cert,X,len(cells),0);return r,i,(tr,ti,tk,X)
def call(fn,r,i,cap=None):
 n=i.ki.contents.fi.contents.ai.contents.fi.contents.nc if cap is None else cap;o=Cert();f=(q.c18.In*max(n,1))();s=Sum()
 for x in(o,f,s):C.memset(C.byref(x),0xA5,C.sizeof(x))
 rc=fn(C.byref(r),C.byref(i),C.byref(o),f,n,C.byref(s));return rc,o,f,s,bytes(o),bytes(f),bytes(s)
def inc(x,lo,hi):
 vals=[x.qlo*t+x.jlo*t*t/2+x.klo*t**3/6 for t in(lo,hi)]+[x.qlo*t+x.jhi*t*t/2+x.khi*t**3/6 for t in(lo,hi)]+[x.qhi*t+x.jlo*t*t/2+x.klo*t**3/6 for t in(lo,hi)]+[x.qhi*t+x.jhi*t*t/2+x.khi*t**3/6 for t in(lo,hi)];return min(vals),max(vals)
def main():
 lib=C.CDLL(str(DLL));fn=lib.wm_integrate_taylor_time_partition;fn.restype=C.c_uint32;r,i,_=fixture(lib,1);v=call(fn,r,i);o,s=v[1],v[3];reference=True
 for a in range(o.nr):
  x=i.cells[a];z=o.records[a];lo,hi=inc(x,z.dl,z.du);reference &= v[0]==0 and abs(z.ilo-lo)<1e-14 and abs(z.ihi-hi)<1e-14
 # One cell is exactly ABI30 with identical Taylor data.
 tfn=lib.wm_integrate_geometry_taylor_remainder;tfn.restype=C.c_uint32;tr,ti,_=h.fixture(lib,.4,.4,.7,.7);tv=h.call(tfn,tr,ti);reduction=tv[0]==0 and all(abs(o.records[a].glo-tv[1].records[a].glo)<1e-14 and abs(o.records[a].ghi-tv[1].records[a].ghi)<1e-14 for a in range(o.nr))
 # Exact multi-cell global quadratic residual and uncertain horizon boundary enclosure.
 mr,mi,_=fixture(lib,4);mv=call(fn,mr,mi);analytic=uncertain=True
 for a in range(mv[1].nr):
  z=mv[1].records[a];group=[mi.cells[k]for k in range(mi.ncell)if mi.cells[k].sid==z.sid];total=sum(inc(x,max(0,min(x.end-x.start,z.dl-x.start)),max(0,min(x.end-x.start,z.du-x.start)))[0]for x in group);analytic &= abs(z.ilo-total)<1e-14
  q0=group[0].qlo
  for dt in np.linspace(z.dl,z.du,101):
   exact=q0*dt+.4*dt*dt/2+.7*dt**3/6;uncertain &= z.ilo-1e-14<=exact<=z.ihi+1e-14
 # Valid refinement shrinks summed local curvature uncertainty for this declared law.
 widths=[]
 for parts in(1,2,4,8):rr,ii,_=fixture(lib,parts,0,0,.1);zz=call(fn,rr,ii)[1].records[0];widths.append(zz.ihi-zz.ilo)
 refinement=all(widths[k+1]<=widths[k]+1e-15 for k in range(3)) and widths[-1]<widths[0]
 sent=lambda b:b==bytes([0xA5])*len(b);invalid=[]
 for kind in('gap','overlap','order','missing','extra','provenance','frame','unit','stale','nan','capacity','alias','deep_alias'):
  rr,ii,_=fixture(lib,2)
  if kind=='gap':ii.cells[1].start+=1e-5
  elif kind=='overlap':ii.cells[1].start-=1e-5
  elif kind=='order':ii.cells[1].order=0
  elif kind=='missing':ii.ncell-=1
  elif kind=='extra':ii.cells[0].kid+=999
  elif kind=='provenance':ii.cells[0].provenance+=1
  elif kind=='frame':ii.cells[0].cf+=1
  elif kind=='unit':ii.cells[0].ju=999
  elif kind=='stale':ii.cells[0].valid_until=rr.horizon-.01
  elif kind=='nan':ii.cells[0].qlo=math.nan
  if kind=='capacity':z=call(fn,rr,ii,0);invalid.append((kind,z[0],z[0]==2 and all(sent(b)for b in z[4:])));continue
  if kind=='alias':
   oo=Cert();ss=Sum();C.memset(C.byref(oo),0xA5,C.sizeof(oo));before=bytes(oo);rc=fn(C.byref(rr),C.byref(ii),C.byref(oo),C.cast(C.byref(oo),C.POINTER(q.c18.In)),1,C.byref(ss));invalid.append((kind,rc,rc==7 and bytes(oo)==before));continue
  if kind=='deep_alias':
   oo=Cert();ff=(q.c18.In*1)();ss=Sum();C.memset(C.byref(oo),0xA5,C.sizeof(oo));before=bytes(oo);ii.cells=C.cast(C.byref(oo),C.POINTER(Cell));rc=fn(C.byref(rr),C.byref(ii),C.byref(oo),ff,1,C.byref(ss));invalid.append((kind,rc,rc==7 and bytes(oo)==before));continue
  z=call(fn,rr,ii);invalid.append((kind,z[0],z[0]!=0 and all(sent(b)for b in z[4:])))
 ar,ai,_=fixture(lib,2,1e5,1e5,1e5);av=call(fn,ar,ai);hybrid=av[0]==0 and not av[3].accepted and sent(av[5])
 # Groups may permute, but order within each identity is semantic.
 pr,pi,_=fixture(lib,2);base2=call(fn,pr,pi);arr=[Cell.from_buffer_copy(pi.cells[k])for k in range(pi.ncell)];arr=arr[2:]+arr[:2];P=(Cell*len(arr))(*arr);pi.cells=P;pv=call(fn,pr,pi);rmap=lambda c:{c.records[a].sid:(c.records[a].ilo,c.records[a].ihi,c.records[a].glo,c.records[a].ghi)for a in range(c.nr)};permutation=pv[0]==0 and rmap(pv[1])==rmap(base2[1]);Q=h.h.h.h.h.rodrigues((1,2,3),.2);n=np.array([.2,-.4,.7]);x=np.array([.3,.1,-.2]);covariance=abs((Q@n)@(Q@x)-n@x)<1e-14
 # Accepted exact partition remains under ABI23 rollback.
 er,ei,_=fixture(lib,1)
 for k in range(ei.ncell):ei.cells[k].qlo=ei.cells[k].qhi=ei.cells[k].jlo=ei.cells[k].jhi=ei.cells[k].klo=ei.cells[k].khi=0
 ee=call(fn,er,ei);p=h.h.h.p;tf=lib.wm_propagate_resources_to_joint_horizon;tf.restype=C.c_uint32;blockers=[]
 for kind in('solver','support','actuator','thermal','source'):
  rr,ii,_=p.fixture(lib);ii.pi.contents.inputs=C.cast(ee[2],type(ii.pi.contents.inputs))
  if kind=='solver':ii.pi.contents.cr.contents.maxit=1
  elif kind=='support':ii.pi.contents.policy.contents.dwell=10
  elif kind=='actuator':
   for j in range(ii.nx):ii.pi.contents.pi.contents.am[j].continuous=1e-8;ii.pi.contents.pi.contents.am[j].peak=1e-8;ii.pi.contents.pi.contents.am[j].positive_limits=(C.c_double*8)(1e-8,1e-8,0);ii.pi.contents.pi.contents.am[j].negative_limits=(C.c_double*8)(1e-8,1e-8,0)
  elif kind=='thermal':ii.pi.contents.pi.contents.thermal[0].tw=121
  else:ii.pi.contents.pi.contents.sources[0].vmin=49
  z=p.call(tf,rr,ii);blockers.append((kind,z[0],not z[7].committed and all(sent(b)for b in z[9:14])))
 replay=[call(fn,*fixture(lib,2)[:2])for _ in range(32)];det=all(z[4:]==replay[0][4:]for z in replay);times=[]
 for _ in range(128):rr,ii,_=fixture(lib,4);t0=time.perf_counter_ns();call(fn,rr,ii);times.append(time.perf_counter_ns()-t0)
 source=(R/'native/worldmodel_taylor_time_partition.cpp').read_bytes();meta=json.loads((R/'build/round361/worldmodel-action-filter-metadata.json').read_text());ct=subprocess.run(['ctest','--test-dir',str(R/'build/round361'),'-C','Release','--output-on-failure'],capture_output=True,text=True);systems=all(x[2]for x in blockers)and det and all(k not in source.decode()for k in('new ','malloc(','calloc(','realloc(','free('))and meta['package_version']=='0.31.0'and meta['taylor_time_partition_abi_version']==31 and s.proposal==1 and not any((s.runtime,s.hardware,s.execution))and ct.returncode==0 and'34/34'in ct.stdout
 gates=[('one_cell_exact_abi30_reduction_and_reference',reference and reduction),('analytic_multi_cell_quadratic_composition',analytic),('uncertain_horizon_crossing_cell_boundary_enclosure',uncertain),('valid_refinement_local_remainder_width_diagnostic',refinement),('gap_overlap_wrong_order_partition_controls',all(x[2]for x in invalid[:3])),('hybrid_event_atomic_abstention',hybrid),('cell_identity_epoch_frame_derivative_provenance_validity_binding',all(x[2]for x in invalid[3:10])),('capacity_malformed_and_alias_atomic_failure',all(x[2]for x in invalid)),('group_permutation_and_common_basis_covariance',permutation and covariance),('rollback_replay_allocation_package_c17_timing_authority',systems)]
 passed=all(x for _,x in gates);report={'round':361,'scope':'ABI-v31 bounded Taylor time partition','result':'PASS'if passed else'FAIL','gates':[{'name':n,'pass':bool(x)}for n,x in gates],'summary':{'widths':widths,'invalid':invalid,'blockers':blockers,'replays':len(replay),'timing_ns':{'median':int(statistics.median(times)),'p95':int(np.percentile(times,95)),'maximum':max(times),'wcet_claim':False},'source_sha256':hashlib.sha256(source).hexdigest(),'native_tests':'34/34','full_round_complete':passed,'project_complete':False}}
 name='round-361-adaptive-taylor-time-partition.json'if passed else'round-361-adaptive-taylor-time-partition-partial.json';(R/'data'/name).write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if passed else 1
if __name__=='__main__':raise SystemExit(main())
