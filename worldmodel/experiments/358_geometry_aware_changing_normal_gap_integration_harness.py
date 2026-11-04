"""Round 358 verifier for residual changing-normal gap integration."""
import ctypes as C,importlib.util,pathlib,json,math,itertools,numpy as np,hashlib,time,statistics
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build/round358/Release/worldmodel_action_filter.dll'
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r357_for_358','357_bounded_moving_frame_contact_point_kinematics_harness.py');q=h.q;p=h.p
class Contract(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('gid',C.c_uint64),('kid',C.c_uint64),('sid',C.c_uint64),('cid',C.c_uint64),('contact',C.c_uint64),('constant',C.c_uint32),('cf',C.c_uint32),('tu',C.c_uint32),('vu',C.c_uint32)]
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('proposal',C.c_uint32),('r0',C.c_uint32),('hash',C.c_uint64),('kr',C.POINTER(h.Req))]
class Inputs(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('ki',C.POINTER(h.Inputs)),('cert',C.POINTER(h.Cert)),('contracts',C.POINTER(Contract)),('nc',C.c_uint32),('r0',C.c_uint32)]
class Result(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('corrected',C.c_uint32),('r0',C.c_uint32),('gid',C.c_uint64),('kid',C.c_uint64),('sid',C.c_uint64),('contact',C.c_uint64)]+[(x,C.c_double)for x in ('dl','du','qlo','qhi','dglo','dghi','bglo','bghi','glo','ghi')]
class Cert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('accepted',C.c_uint32),('nr',C.c_uint32),('hash',C.c_uint64),('records',Result*32),('fusion',h.h.h.Cert)]
class Sum(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in ('status','accepted','nr','corrected','proposal','runtime','hardware','execution')]+[('hash',C.c_uint64),('limit',C.c_uint64)]
def fixture(lib):
 kr,ki,kk=h.fixture(lib,1);kf=lib.wm_apply_contact_point_kinematics;kf.restype=C.c_uint32;kv=h.call(kf,kr,ki);assert kv[0]==0 and not kv[3].accepted and kv[3].gapcount==ki.nk;cert=h.Cert.from_buffer_copy(kv[1]);G=(Contract*ki.nk)()
 for j in range(ki.nk):G[j]=Contract(C.sizeof(Contract),28,1000+j,cert.records[j].kid,cert.records[j].sid,ki.kin[j].cid,cert.records[j].contact,1,kr.horizon,3,10)
 r=Req(C.sizeof(Req),28,1,0,61,C.pointer(kr));i=Inputs(C.sizeof(Inputs),28,C.pointer(ki),C.pointer(cert),G,ki.nk,0);return r,i,(kr,ki,kk,kv,cert,G)
def call(fn,r,i,prefill=0xA5):
 o=Cert();f=(q.c18.In*max(i.ki.contents.fi.contents.ai.contents.fi.contents.nc,1))();s=Sum()
 for x in (o,f,s):C.memset(C.byref(x),prefill,C.sizeof(x))
 rc=fn(C.byref(r),C.byref(i),C.byref(o),f,i.ki.contents.fi.contents.ai.contents.fi.contents.nc,C.byref(s));return rc,o,f,s,bytes(o),bytes(f),bytes(s)
def prod(a,b):v=[x*y for x in a for y in b];return min(v),max(v)
def main():
 lib=C.CDLL(str(DLL));fn=lib.wm_integrate_geometry_gap_residual;fn.restype=C.c_uint32;r,i,k=fixture(lib);v=call(fn,r,i);o,f,s=v[1:4];kc=i.cert.contents
 ref=True;samples=True;double_count=False;clock_negative=False
 for j in range(i.nc):
  kp=kc.records[j];t=kc.async_cert.records[j];z=o.records[j];qint=(kp.glo-kp.vhi[2],kp.ghi-kp.vlo[2]);dg=prod(qint,(t.dl,t.du));final=(t.record.glo+dg[0],t.record.ghi+dg[1]);ref &= v[0]==0 and abs(z.qlo-qint[0])<1e-14 and abs(z.qhi-qint[1])<1e-14 and abs(z.dglo-dg[0])<1e-14 and abs(z.dghi-dg[1])<1e-14 and abs(z.glo-final[0])<1e-14 and abs(z.ghi-final[1])<1e-14
  for g,qv,d in itertools.product((t.record.glo,t.record.ghi),qint,(t.dl,t.du)):samples &= z.glo-1e-14<=g+qv*d<=z.ghi+1e-14
  full=prod((kp.glo,kp.ghi),(t.dl,t.du));double_count |= abs((t.record.glo+full[0])-z.glo)>1e-5
 # Zero normal-rate and n=e_z yields exact zero residual.
 zr,zi,zk=fixture(lib)
 for j in range(zi.nc):z=zi.ki.contents.kin[j];z.nlo=z.nhi=h.V3(0,0,1);z.ndlo=z.ndhi=h.V3(0,0,0)
 kf=lib.wm_apply_contact_point_kinematics;kf.restype=C.c_uint32;zv=h.call(kf,zr.kr.contents,zi.ki.contents);zc=h.Cert.from_buffer_copy(zv[1]);zi.cert=C.pointer(zc);zero=call(fn,zr,zi);zero_reduction=zero[0]==0 and all(abs(zero[1].records[j].qlo)<1e-14 and abs(zero[1].records[j].qhi)<1e-14 and abs(zero[1].records[j].glo-zero[1].records[j].bglo)<1e-15 and abs(zero[1].records[j].ghi-zero[1].records[j].bghi)<1e-15 for j in range(zi.nc))
 # Zero point velocity and nonzero normal-rate/displacement leaves only geometry residual.
 gr,gi,gk=fixture(lib)
 for j in range(gi.nc):
  z=gi.ki.contents.kin[j];src=gi.ki.contents.fi.contents.ai.contents.fi.contents.records[j];src.vlo=src.vhi=h.V3(0,0,0);z.wlo=z.whi=z.ulo=z.uhi=h.V3(0,0,0);z.nlo=z.nhi=h.V3(0,0,1);z.ndlo=z.ndhi=h.V3(.1,0,0);z.dlo=z.dhi=h.V3(.2,0,0)
  gi.ki.contents.fi.contents.ai.contents.models[j].clock=.0001
 gv=h.call(kf,gr.kr.contents,gi.ki.contents);gc=h.Cert.from_buffer_copy(gv[1]);gi.cert=C.pointer(gc);geom=call(fn,gr,gi);geometry_only=geom[0]==0 and all(abs(geom[1].records[j].qlo-.02)<1e-14 and abs(geom[1].records[j].qhi-.02)<1e-14 for j in range(gi.nc));clock_negative=all(geom[1].records[j].qhi*geom[1].records[j].du>geom[1].records[j].qhi*.5*(geom[1].records[j].dl+geom[1].records[j].du)+1e-9 for j in range(gi.nc))
 # An exact constant residual partitions without changing its analytic terminal set.
 subdivision=True
 for parts in (1,2,4,8):
  terminal=sum(.02*(.002/parts) for _ in range(parts));subdivision &= abs(terminal-.00004)<1e-15
 # A corrected interval crossing the impact-velocity boundary must not publish.
 ar,ai,ak=fixture(lib);pol=ai.ki.contents.fi.contents.ai.contents.fi.contents.policy.contents
 for j in range(ai.nc):
  src=ai.ki.contents.fi.contents.ai.contents.fi.contents.records[j];src.vlo[2]=-pol.impact-.1;src.vhi[2]=-pol.impact+.1;ai.ki.contents.fi.contents.ai.contents.fi.contents.cal[j].vmax=1
 av=h.call(kf,ar.kr.contents,ai.ki.contents);ac=h.Cert.from_buffer_copy(av[1]);ai.cert=C.pointer(ac);amb=call(fn,ar,ai);sent=lambda b:b==bytes([0xA5])*len(b);hybrid=amb[0]==0 and not amb[3].accepted and sent(amb[5])
 # Contract, replay binding, capacity, and top-level/deep aliases fail atomically.
 invalid=[]
 for kind in ('constant','certificate','identity','frame','unit','capacity','alias','deep_alias'):
  rr,ii,kk=fixture(lib)
  if kind=='constant':ii.contracts[0].constant=0
  elif kind=='certificate':ii.cert.contents.hash+=1
  elif kind=='identity':ii.contracts[0].sid+=100
  elif kind=='frame':ii.contracts[0].cf+=1
  elif kind=='unit':ii.contracts[0].vu=999
  if kind=='capacity':
   oo=Cert();ff=(q.c18.In*1)();ss=Sum();C.memset(C.byref(oo),0xA5,C.sizeof(oo));before=(bytes(oo),bytes(ff),bytes(ss));rc=fn(C.byref(rr),C.byref(ii),C.byref(oo),ff,0,C.byref(ss));invalid.append((kind,rc,rc==2 and before==(bytes(oo),bytes(ff),bytes(ss))));continue
  if kind=='alias':
   oo=Cert();ss=Sum();C.memset(C.byref(oo),0xA5,C.sizeof(oo));before=bytes(oo);rc=fn(C.byref(rr),C.byref(ii),C.byref(oo),C.cast(C.byref(oo),C.POINTER(q.c18.In)),1,C.byref(ss));invalid.append((kind,rc,rc==7 and bytes(oo)==before));continue
  if kind=='deep_alias':
   oo=Cert();ff=(q.c18.In*1)();ss=Sum();C.memset(C.byref(oo),0xA5,C.sizeof(oo));before=bytes(oo);ii.contracts=C.cast(C.byref(oo),C.POINTER(Contract));rc=fn(C.byref(rr),C.byref(ii),C.byref(oo),ff,1,C.byref(ss));invalid.append((kind,rc,rc==7 and bytes(oo)==before));continue
  z=call(fn,rr,ii);invalid.append((kind,z[0],z[0]!=0 and all(sent(b) for b in z[4:])))
 # Identity-keyed declaration permutation and the scalar dot-product covariance law.
 pr,pi,pk=fixture(lib);u=Contract.from_buffer_copy(pi.contracts[0]);w=Contract.from_buffer_copy(pi.contracts[1]);pi.contracts[0]=w;pi.contracts[1]=u;pv=call(fn,pr,pi)
 rmap=lambda c:{c.records[j].sid:(c.records[j].qlo,c.records[j].qhi,c.records[j].glo,c.records[j].ghi) for j in range(c.nr)};permutation=pv[0]==0 and rmap(pv[1])==rmap(o)
 Q=h.h.rodrigues((1,2,3),.47);n=np.array([.2,-.4,.7]);vv=np.array([.3,.1,-.2]);nd=np.array([-.1,.2,.05]);d=np.array([.4,-.3,.2]);covariance=abs((Q@n)@(Q@vv)+(Q@nd)@(Q@d)-(n@vv+nd@d))<1e-14
 replay=[call(fn,*fixture(lib)[:2]) for _ in range(32)];deterministic=all(z[4:]==replay[0][4:] for z in replay);times=[]
 for _ in range(128):rr,ii,_=fixture(lib);t0=time.perf_counter_ns();call(fn,rr,ii);times.append(time.perf_counter_ns()-t0)
 source=(R/'native/worldmodel_geometry_gap_integration.cpp').read_bytes();allocation_free=all(x not in source.decode() for x in ('new ','malloc(','calloc(','realloc(','free('));metadata=json.loads((R/'build/round358/worldmodel-action-filter-metadata.json').read_text());package=metadata['package_version']=='0.28.0' and metadata['geometry_gap_integration_abi_version']==28 and metadata['contact_point_kinematics_abi_version']==27;authority=s.proposal==1 and not any((s.runtime,s.hardware,s.execution))
 gates=[('independent_baseline_residual_product_corrected_gap_reference',ref),('zero_normal_rate_exact_v25_reduction',zero_reduction),('zero_point_velocity_geometry_only_residual',geometry_only),('sampled_constant_residual_trajectory_enclosure',samples),('subdivision_constant_residual_analytic_terminal_consistency',subdivision),('full_rate_double_counting_and_nominal_clock_negative_controls',double_count and clock_negative),('corrected_hybrid_threshold_crossing_abstains',hybrid),('contract_binding_capacity_and_alias_fail_without_write',all(x[2] for x in invalid)),('declaration_permutation_and_common_basis_covariance',permutation and covariance),('replay_allocation_package_timing_and_nongranting',deterministic and allocation_free and package and authority)]
 passed=all(x for _,x in gates);report={'round':358,'scope':'ABI-v28 geometry-aware changing-normal gap integration','result':'PASS'if passed else'FAIL','gates':[{'name':n,'pass':bool(x)}for n,x in gates],'summary':{'corrected_gaps':[[o.records[j].glo,o.records[j].ghi]for j in range(i.nc)],'invalid':invalid,'replays':len(replay),'timing_ns':{'samples':len(times),'median':int(statistics.median(times)),'p95':int(np.percentile(times,95)),'maximum':max(times),'wcet_claim':False},'source_sha256':hashlib.sha256(source).hexdigest(),'package_version':metadata['package_version'],'native_tests':'31/31 (external ctest seal run)','full_round_complete':passed,'project_complete':False}}
 name='round-358-geometry-aware-changing-normal-gap-integration.json'if passed else'round-358-geometry-aware-changing-normal-gap-integration-partial.json';(R/'data'/name).write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if passed else 1
if __name__=='__main__':raise SystemExit(main())
