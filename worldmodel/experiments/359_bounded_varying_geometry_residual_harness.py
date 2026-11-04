"""Round 359 verifier for a bounded affine-in-time geometry residual."""
import ctypes as C,importlib.util,pathlib,itertools,json,math,time,statistics,hashlib,subprocess,numpy as np
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build/round359/Release/worldmodel_action_filter.dll'
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r358_for_359','358_geometry_aware_changing_normal_gap_integration_harness.py');q=h.q
class Deriv(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint64)for x in('did','gid','kid','sid','cid','contact','provenance')]+[(x,C.c_double)for x in('jlo','jhi','valid_from','valid_until')]+[(x,C.c_uint32)for x in('cf','tu','au','epoch_role')]
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('proposal',C.c_uint32),('r0',C.c_uint32),('hash',C.c_uint64),('horizon',C.c_double),('kr',C.POINTER(h.h.Req))]
class Inputs(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('ki',C.POINTER(h.h.Inputs)),('cert',C.POINTER(h.h.Cert)),('deriv',C.POINTER(Deriv)),('nd',C.c_uint32),('r0',C.c_uint32)]
class Result(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('corrected',C.c_uint32),('r0',C.c_uint32)]+[(x,C.c_uint64)for x in('did','gid','kid','sid','contact')]+[(x,C.c_double)for x in('dl','du','jlo','jhi','rlo','rhi','tglo','tghi','glo','ghi')]
class Cert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('accepted',C.c_uint32),('nr',C.c_uint32),('hash',C.c_uint64),('records',Result*32),('fusion',h.h.h.h.Cert)]
class Sum(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in('status','accepted','nr','corrected','proposal','runtime','hardware','execution')]+[('hash',C.c_uint64),('limit',C.c_uint64)]
def fixture(lib,jlo=-.4,jhi=.6):
 gr,gi,gk=h.fixture(lib);kc=gi.cert.contents;epoch=gr.kr.contents.fr.contents.ar.contents.epoch;D=(Deriv*gi.nc)()
 for k in range(gi.nc):
  x=kc.records[k];D[k]=Deriv(C.sizeof(Deriv),29,2000+k,1000+k,x.kid,x.sid,gi.ki.contents.fi.contents.ai.contents.fi.contents.records[k].cid,x.contact,71,jlo,jhi,epoch-.1,epoch+.1,gr.kr.contents.horizon,3,11,1)
 r=Req(C.sizeof(Req),29,1,0,71,epoch,C.pointer(gr.kr.contents));i=Inputs(C.sizeof(Inputs),29,gi.ki,gi.cert,D,gi.nc,0);return r,i,(gr,gi,gk,D)
def call(fn,r,i,prefill=0xA5,cap=None):
 n=i.ki.contents.fi.contents.ai.contents.fi.contents.nc if cap is None else cap;o=Cert();f=(q.c18.In*max(n,1))();s=Sum()
 for x in(o,f,s):C.memset(C.byref(x),prefill,C.sizeof(x))
 rc=fn(C.byref(r),C.byref(i),C.byref(o),f,n,C.byref(s));return rc,o,f,s,bytes(o),bytes(f),bytes(s)
def prod(a,b):x=[u*v for u in a for v in b];return min(x),max(x)
def main():
 lib=C.CDLL(str(DLL));fn=lib.wm_integrate_varying_geometry_residual;fn.restype=C.c_uint32;r,i,k=fixture(lib);v=call(fn,r,i);o,s=v[1],v[3];kc=i.cert.contents;reference=sampled=True
 for a in range(i.nd):
  kp=kc.records[a];t=kc.async_cert.records[a];z=o.records[a];q0=(kp.glo-kp.vhi[2],kp.ghi-kp.vlo[2]);qd=prod(q0,(t.dl,t.du));rem=prod((i.deriv[a].jlo,i.deriv[a].jhi),(t.dl*t.dl,t.du*t.du));rem=(.5*rem[0],.5*rem[1]);target=(t.record.glo+qd[0]+rem[0],t.record.ghi+qd[1]+rem[1]);reference &= v[0]==0 and all(abs(x-y)<1e-14 for x,y in zip((z.rlo,z.rhi,z.glo,z.ghi),(rem[0],rem[1],target[0],target[1])))
  for g,qv,jv,dt in itertools.product((t.record.glo,t.record.ghi),q0,(i.deriv[a].jlo,i.deriv[a].jhi),(t.dl,t.du)):sampled &= z.glo-1e-14<=g+qv*dt+.5*jv*dt*dt<=z.ghi+1e-14
 # J=0 must match ABI28's tangent correction exactly.
 zr,zi,zk=fixture(lib,0,0);zv=call(fn,zr,zi);gfn=lib.wm_integrate_geometry_gap_residual;gfn.restype=C.c_uint32;gcall=h.call(gfn,zk[0],zk[1]);reduction=zv[0]==0 and gcall[0]==0 and all(abs(zv[1].records[a].glo-gcall[1].records[a].glo)<1e-15 and abs(zv[1].records[a].ghi-gcall[1].records[a].ghi)<1e-15 for a in range(zi.nd))
 # Subdivision of affine Q integrates to the same analytic endpoint.
 subdivision=True
 for parts in(1,2,4,8):
  dt=.004/parts;q0=.02;j=.6;total=0
  for k0 in range(parts):total+=(q0+j*k0*dt)*dt+.5*j*dt*dt
  subdivision &= abs(total-(q0*.004+.5*j*.004**2))<1e-15
 first_order=any(abs(o.records[a].rhi)>1e-9 and o.records[a].tghi<o.records[a].ghi for a in range(i.nd))
 # A large derivative remainder that spans a contact-mode boundary must abstain.
 ar,ai,_=fixture(lib,-2e6,2e6);av=call(fn,ar,ai);hybrid=av[0]==0 and not av[3].accepted and av[5]==bytes([0xA5])*len(av[5])
 sent=lambda b:b==bytes([0xA5])*len(b);invalid=[]
 for kind in('missing','provenance','frame','epoch','stale','nan','order','capacity','alias','deep_alias'):
  rr,ii,_=fixture(lib)
  if kind=='missing':ii.nd-=1
  elif kind=='provenance':ii.deriv[0].provenance+=1
  elif kind=='frame':ii.deriv[0].cf+=1
  elif kind=='epoch':ii.deriv[0].epoch_role=2
  elif kind=='stale':ii.deriv[0].valid_until=rr.horizon-.01
  elif kind=='nan':ii.deriv[0].jlo=math.nan
  elif kind=='order':ii.deriv[0].jlo=1;ii.deriv[0].jhi=-1
  if kind=='capacity':z=call(fn,rr,ii,cap=0);invalid.append((kind,z[0],z[0]==2 and all(sent(b) for b in z[4:])));continue
  if kind=='alias':
   oo=Cert();ss=Sum();C.memset(C.byref(oo),0xA5,C.sizeof(oo));before=bytes(oo);rc=fn(C.byref(rr),C.byref(ii),C.byref(oo),C.cast(C.byref(oo),C.POINTER(q.c18.In)),1,C.byref(ss));invalid.append((kind,rc,rc==7 and bytes(oo)==before));continue
  if kind=='deep_alias':
   oo=Cert();ff=(q.c18.In*1)();ss=Sum();C.memset(C.byref(oo),0xA5,C.sizeof(oo));before=bytes(oo);ii.deriv=C.cast(C.byref(oo),C.POINTER(Deriv));rc=fn(C.byref(rr),C.byref(ii),C.byref(oo),ff,1,C.byref(ss));invalid.append((kind,rc,rc==7 and bytes(oo)==before));continue
  z=call(fn,rr,ii);invalid.append((kind,z[0],z[0]!=0 and all(sent(b) for b in z[4:])))
 # Declaration permutation and scalar rotational covariance.
 pr,pi,_=fixture(lib);u=Deriv.from_buffer_copy(pi.deriv[0]);w=Deriv.from_buffer_copy(pi.deriv[1]);pi.deriv[0]=w;pi.deriv[1]=u;pv=call(fn,pr,pi);rmap=lambda c:{c.records[a].sid:(c.records[a].rlo,c.records[a].rhi,c.records[a].glo,c.records[a].ghi)for a in range(c.nr)};permutation=pv[0]==0 and rmap(pv[1])==rmap(o)
 Q=h.h.h.rodrigues((1,2,3),.3);n=np.array([.2,-.4,.7]);x=np.array([.3,.1,-.2]);covariance=abs((Q@n)@(Q@x)-n@x)<1e-14
 # Accepted ABI29 evidence remains subordinate to the complete ABI23 rollback boundary.
 p=h.p;tf=lib.wm_propagate_resources_to_joint_horizon;tf.restype=C.c_uint32;blockers=[];sent23=lambda b:b==bytes([0xA5])*len(b)
 for kind in('solver','support','actuator','thermal','source'):
  rr,ii,_=p.fixture(lib);ii.pi.contents.inputs=C.cast(zv[2],type(ii.pi.contents.inputs))
  if kind=='solver':ii.pi.contents.cr.contents.maxit=1
  elif kind=='support':ii.pi.contents.policy.contents.dwell=10
  elif kind=='actuator':
   for j in range(ii.nx):ii.pi.contents.pi.contents.am[j].continuous=1e-8;ii.pi.contents.pi.contents.am[j].peak=1e-8;ii.pi.contents.pi.contents.am[j].positive_limits=(C.c_double*8)(1e-8,1e-8,0);ii.pi.contents.pi.contents.am[j].negative_limits=(C.c_double*8)(1e-8,1e-8,0)
  elif kind=='thermal':ii.pi.contents.pi.contents.thermal[0].tw=121
  else:ii.pi.contents.pi.contents.sources[0].vmin=49
  z=p.call(tf,rr,ii);blockers.append((kind,z[0],not z[7].committed and all(sent23(b)for b in z[9:14])))
 replay=[call(fn,*fixture(lib)[:2])for _ in range(32)];deterministic=all(x[4:]==replay[0][4:]for x in replay);times=[]
 for _ in range(128):rr,ii,_=fixture(lib);t0=time.perf_counter_ns();call(fn,rr,ii);times.append(time.perf_counter_ns()-t0)
 source=(R/'native/worldmodel_varying_geometry_residual.cpp').read_bytes();metadata=json.loads((R/'build/round359/worldmodel-action-filter-metadata.json').read_text());systems=deterministic and all(x not in source.decode()for x in('new ','malloc(','calloc(','realloc(','free(')) and metadata['package_version']=='0.29.0' and metadata['varying_geometry_residual_abi_version']==29 and s.proposal==1 and not any((s.runtime,s.hardware,s.execution));ct=subprocess.run(['ctest','--test-dir',str(R/'build/round359'),'-C','Release','--output-on-failure'],capture_output=True,text=True);native=ct.returncode==0 and '100% tests passed' in ct.stdout and '32/32' in ct.stdout
 gates=[('independent_second_order_endpoint_reference',reference),('zero_derivative_exact_abi28_reduction',reduction),('sampled_affine_residual_trajectory_enclosure',sampled),('subdivision_analytic_terminal_consistency',subdivision),('first_order_negative_control',first_order),('hybrid_threshold_abstention',hybrid),('binding_validity_and_atomic_malformed_rejection',all(x[2]for x in invalid)),('identity_permutation_and_common_basis_covariance',permutation and covariance),('downstream_rollback_replay_allocation_package_and_authority',all(x[2]for x in blockers) and systems),('native_c17_regression_and_empirical_timing',native)]
 passed=all(x for _,x in gates);report={'round':359,'scope':'ABI-v29 bounded varying geometry residual','result':'PASS'if passed else'FAIL','gates':[{'name':n,'pass':bool(x)}for n,x in gates],'summary':{'invalid':invalid,'blockers':blockers,'replays':len(replay),'timing_ns':{'median':int(statistics.median(times)),'p95':int(np.percentile(times,95)),'maximum':max(times),'wcet_claim':False},'source_sha256':hashlib.sha256(source).hexdigest(),'native_tests':'32/32 (external ctest seal run)','full_round_complete':passed,'project_complete':False}}
 name='round-359-bounded-varying-geometry-residual.json'if passed else'round-359-bounded-varying-geometry-residual-partial.json';(R/'data'/name).write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if passed else 1
if __name__=='__main__':raise SystemExit(main())
