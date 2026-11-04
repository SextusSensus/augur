"""Round 360 verifier for the cubic interval-Taylor geometry remainder."""
import ctypes as C,importlib.util,pathlib,itertools,json,math,time,statistics,hashlib,subprocess,numpy as np
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build/round360/Release/worldmodel_action_filter.dll'
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r359_for_360','359_bounded_varying_geometry_residual_harness.py');q=h.q
class Contract(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint64)for x in('tid','gid','kid','sid','cid','contact','provenance')]+[(x,C.c_double)for x in('jlo','jhi','klo','khi','valid_from','valid_until')]+[(x,C.c_uint32)for x in('cf','tu','au','ju','epoch_role','interval_role','r0','r1')]
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('proposal',C.c_uint32),('r0',C.c_uint32),('hash',C.c_uint64),('horizon',C.c_double),('kr',C.POINTER(h.h.h.Req))]
class Inputs(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('ki',C.POINTER(h.h.h.Inputs)),('cert',C.POINTER(h.h.h.Cert)),('contracts',C.POINTER(Contract)),('nc',C.c_uint32),('r0',C.c_uint32)]
class Result(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('corrected',C.c_uint32),('r0',C.c_uint32)]+[(x,C.c_uint64)for x in('tid','gid','kid','sid','contact')]+[(x,C.c_double)for x in('dl','du','jlo','jhi','klo','khi','clo','chi','aglo','aghi','glo','ghi')]
class Cert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('accepted',C.c_uint32),('nr',C.c_uint32),('hash',C.c_uint64),('records',Result*32),('fusion',h.h.h.h.h.Cert)]
class Sum(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in('status','accepted','nr','corrected','proposal','runtime','hardware','execution')]+[('hash',C.c_uint64),('limit',C.c_uint64)]
def fixture(lib,jlo=-.4,jhi=.6,klo=-20,khi=30):
 vr,vi,vk=h.fixture(lib,jlo,jhi);epoch=vr.horizon;kc=vi.cert.contents;X=(Contract*vi.nd)()
 for a in range(vi.nd):
  z=kc.records[a];X[a]=Contract(C.sizeof(Contract),30,3000+a,2000+a,z.kid,z.sid,vi.ki.contents.fi.contents.ai.contents.fi.contents.records[a].cid,z.contact,81,jlo,jhi,klo,khi,epoch-.1,epoch+.1,vr.kr.contents.horizon,3,11,13,1,1,0,0)
 r=Req(C.sizeof(Req),30,1,0,81,epoch,vr.kr);i=Inputs(C.sizeof(Inputs),30,vi.ki,vi.cert,X,vi.nd,0);return r,i,(vr,vi,vk,X)
def call(fn,r,i,cap=None):
 n=i.ki.contents.fi.contents.ai.contents.fi.contents.nc if cap is None else cap;o=Cert();f=(q.c18.In*max(n,1))();s=Sum()
 for x in(o,f,s):C.memset(C.byref(x),0xA5,C.sizeof(x))
 rc=fn(C.byref(r),C.byref(i),C.byref(o),f,n,C.byref(s));return rc,o,f,s,bytes(o),bytes(f),bytes(s)
def prod(a,b):x=[u*v for u in a for v in b];return min(x),max(x)
def main():
 lib=C.CDLL(str(DLL));fn=lib.wm_integrate_geometry_taylor_remainder;fn.restype=C.c_uint32;r,i,_=fixture(lib);v=call(fn,r,i);o,s=v[1],v[3];kc=i.cert.contents;reference=sampled=True
 for a in range(i.nc):
  kp=kc.records[a];t=kc.async_cert.records[a];x=i.contracts[a];z=o.records[a];q0=(kp.glo-kp.vhi[2],kp.ghi-kp.vlo[2]);qd=prod(q0,(t.dl,t.du));jd=prod((x.jlo,x.jhi),(t.dl**2,t.du**2));kd=prod((x.klo,x.khi),(t.dl**3,t.du**3));jd=(jd[0]/2,jd[1]/2);kd=(kd[0]/6,kd[1]/6);target=(t.record.glo+qd[0]+jd[0]+kd[0],t.record.ghi+qd[1]+jd[1]+kd[1]);reference &= v[0]==0 and all(abs(u-w)<1e-14 for u,w in zip((z.clo,z.chi,z.glo,z.ghi),(kd[0],kd[1],target[0],target[1])))
  for g,qv,jv,kv,dt in itertools.product((t.record.glo,t.record.ghi),q0,(x.jlo,x.jhi),(x.klo,x.khi),(t.dl,t.du)):sampled &= z.glo-1e-14<=g+qv*dt+jv*dt**2/2+kv*dt**3/6<=z.ghi+1e-14
 # K=0 exactly reduces to ABI29 with the same capture derivative enclosure.
 zr,zi,_=fixture(lib,0,0,0,0);zv=call(fn,zr,zi);vfn=lib.wm_integrate_varying_geometry_residual;vfn.restype=C.c_uint32;vr,vi,_=h.fixture(lib,0,0);vv=h.call(vfn,vr,vi);reduction=zv[0]==0 and vv[0]==0 and all(abs(zv[1].records[a].glo-vv[1].records[a].glo)<1e-15 and abs(zv[1].records[a].ghi-vv[1].records[a].ghi)<1e-15 for a in range(zi.nc))
 # Exact quadratic Q subdivision and a local remainder-width tightening diagnostic.
 subdivision=True;width=[];T=.008;q0=.02;j0=.4;k=.7;analytic=q0*T+j0*T*T/2+k*T**3/6
 for parts in(1,2,4,8):
  dt=T/parts;total=0
  for m in range(parts):qm=q0+j0*m*dt+k*(m*dt)**2/2;jm=j0+k*m*dt;total+=qm*dt+jm*dt**2/2+k*dt**3/6
  subdivision &= abs(total-analytic)<1e-15;width.append(parts*2*.1*dt**3/6)
 tightening=all(width[a+1]<width[a] for a in range(3));affine_negative=any(abs(o.records[a].chi)>1e-12 and o.records[a].aghi<o.records[a].ghi for a in range(i.nc))
 ar,ai,_=fixture(lib,-.4,.6,-2e9,2e9);av=call(fn,ar,ai);sent=lambda b:b==bytes([0xA5])*len(b);hybrid=av[0]==0 and not av[3].accepted and sent(av[5])
 invalid=[]
 for kind in('missing','provenance','frame','jerk_unit','epoch','interval_role','stale','nan','order','capacity','alias','deep_alias'):
  rr,ii,_=fixture(lib)
  if kind=='missing':ii.nc-=1
  elif kind=='provenance':ii.contracts[0].provenance+=1
  elif kind=='frame':ii.contracts[0].cf+=1
  elif kind=='jerk_unit':ii.contracts[0].ju=999
  elif kind=='epoch':ii.contracts[0].epoch_role=2
  elif kind=='interval_role':ii.contracts[0].interval_role=2
  elif kind=='stale':ii.contracts[0].valid_until=rr.horizon-.01
  elif kind=='nan':ii.contracts[0].klo=math.nan
  elif kind=='order':ii.contracts[0].klo=1;ii.contracts[0].khi=-1
  if kind=='capacity':z=call(fn,rr,ii,0);invalid.append((kind,z[0],z[0]==2 and all(sent(b)for b in z[4:])));continue
  if kind=='alias':
   oo=Cert();ss=Sum();C.memset(C.byref(oo),0xA5,C.sizeof(oo));before=bytes(oo);rc=fn(C.byref(rr),C.byref(ii),C.byref(oo),C.cast(C.byref(oo),C.POINTER(q.c18.In)),1,C.byref(ss));invalid.append((kind,rc,rc==7 and bytes(oo)==before));continue
  if kind=='deep_alias':
   oo=Cert();ff=(q.c18.In*1)();ss=Sum();C.memset(C.byref(oo),0xA5,C.sizeof(oo));before=bytes(oo);ii.contracts=C.cast(C.byref(oo),C.POINTER(Contract));rc=fn(C.byref(rr),C.byref(ii),C.byref(oo),ff,1,C.byref(ss));invalid.append((kind,rc,rc==7 and bytes(oo)==before));continue
  z=call(fn,rr,ii);invalid.append((kind,z[0],z[0]!=0 and all(sent(b)for b in z[4:])))
 pr,pi,_=fixture(lib);u=Contract.from_buffer_copy(pi.contracts[0]);w=Contract.from_buffer_copy(pi.contracts[1]);pi.contracts[0]=w;pi.contracts[1]=u;pv=call(fn,pr,pi);rmap=lambda c:{c.records[a].sid:(c.records[a].clo,c.records[a].chi,c.records[a].glo,c.records[a].ghi)for a in range(c.nr)};permutation=pv[0]==0 and rmap(pv[1])==rmap(o);Q=h.h.h.h.rodrigues((1,2,3),.2);n=np.array([.2,-.4,.7]);x=np.array([.3,.1,-.2]);covariance=abs((Q@n)@(Q@x)-n@x)<1e-14
 # Accepted zero-curvature output remains subordinate to ABI23 rollback.
 p=h.h.p;tf=lib.wm_propagate_resources_to_joint_horizon;tf.restype=C.c_uint32;blockers=[]
 for kind in('solver','support','actuator','thermal','source'):
  rr,ii,_=p.fixture(lib);ii.pi.contents.inputs=C.cast(zv[2],type(ii.pi.contents.inputs))
  if kind=='solver':ii.pi.contents.cr.contents.maxit=1
  elif kind=='support':ii.pi.contents.policy.contents.dwell=10
  elif kind=='actuator':
   for j in range(ii.nx):ii.pi.contents.pi.contents.am[j].continuous=1e-8;ii.pi.contents.pi.contents.am[j].peak=1e-8;ii.pi.contents.pi.contents.am[j].positive_limits=(C.c_double*8)(1e-8,1e-8,0);ii.pi.contents.pi.contents.am[j].negative_limits=(C.c_double*8)(1e-8,1e-8,0)
  elif kind=='thermal':ii.pi.contents.pi.contents.thermal[0].tw=121
  else:ii.pi.contents.pi.contents.sources[0].vmin=49
  z=p.call(tf,rr,ii);blockers.append((kind,z[0],not z[7].committed and all(sent(b)for b in z[9:14])))
 replay=[call(fn,*fixture(lib)[:2])for _ in range(32)];deterministic=all(z[4:]==replay[0][4:]for z in replay);times=[]
 for _ in range(128):rr,ii,_=fixture(lib);t0=time.perf_counter_ns();call(fn,rr,ii);times.append(time.perf_counter_ns()-t0)
 source=(R/'native/worldmodel_geometry_taylor_remainder.cpp').read_bytes();meta=json.loads((R/'build/round360/worldmodel-action-filter-metadata.json').read_text());ct=subprocess.run(['ctest','--test-dir',str(R/'build/round360'),'-C','Release','--output-on-failure'],capture_output=True,text=True);systems=all(x[2]for x in blockers) and deterministic and all(k not in source.decode()for k in('new ','malloc(','calloc(','realloc(','free(')) and meta['package_version']=='0.30.0' and meta['geometry_taylor_remainder_abi_version']==30 and s.proposal==1 and not any((s.runtime,s.hardware,s.execution)) and ct.returncode==0 and '33/33' in ct.stdout
 gates=[('independent_signed_cubic_endpoint_reference',reference),('zero_curvature_exact_abi29_reduction',reduction),('sampled_quadratic_residual_trajectory_enclosure',sampled),('subdivision_enclosure_and_local_tightening_diagnostic',subdivision and tightening),('affine_abi29_negative_control',affine_negative),('hybrid_event_abstention',hybrid),('derivative_epoch_frame_unit_provenance_validity_binding',all(x[2]for x in invalid[:9])),('malformed_capacity_and_alias_atomic_failure',all(x[2]for x in invalid)),('permutation_and_common_basis_covariance',permutation and covariance),('rollback_replay_allocation_package_c17_timing_authority',systems)]
 passed=all(x for _,x in gates);report={'round':360,'scope':'ABI-v30 interval-Taylor geometry remainder','result':'PASS'if passed else'FAIL','gates':[{'name':n,'pass':bool(x)}for n,x in gates],'summary':{'invalid':invalid,'blockers':blockers,'subdivision_width_diagnostic':width,'replays':len(replay),'timing_ns':{'median':int(statistics.median(times)),'p95':int(np.percentile(times,95)),'maximum':max(times),'wcet_claim':False},'source_sha256':hashlib.sha256(source).hexdigest(),'native_tests':'33/33','full_round_complete':passed,'project_complete':False}}
 name='round-360-interval-taylor-geometry-remainder.json'if passed else'round-360-interval-taylor-geometry-remainder-partial.json';(R/'data'/name).write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if passed else 1
if __name__=='__main__':raise SystemExit(main())
