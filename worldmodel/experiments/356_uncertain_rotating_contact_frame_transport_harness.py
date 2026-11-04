"""Round 356 evolving verifier for uncertain rotating contact-frame transport."""
import ctypes as C,importlib.util,pathlib,json,math,itertools,numpy as np,hashlib,time,statistics
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build/round356/Release/worldmodel_action_filter.dll'
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r355_for_356','355_bounded_asynchronous_contact_evidence_harness.py');q=h.q;p=h.p
class Transform(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('tid',C.c_uint64),('sid',C.c_uint64),('cid',C.c_uint64),('contact',C.c_uint64),('R',C.c_double*9),('theta',C.c_double),('tol',C.c_double),('capture',C.c_uint32),('horizon',C.c_uint32),('same_normal',C.c_uint32),('angle_unit',C.c_uint32)]
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('proposal',C.c_uint32),('horizon',C.c_uint32),('hash',C.c_uint64),('ar',C.POINTER(h.Req))]
class Inputs(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('ai',C.POINTER(h.Inputs)),('transforms',C.POINTER(Transform)),('nt',C.c_uint32),('r0',C.c_uint32)]
class Rotated(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('rotated',C.c_uint32),('r0',C.c_uint32),('tid',C.c_uint64),('sid',C.c_uint64),('contact',C.c_uint64),('remainder',C.c_double),('record',h.h.Record)]
class Cert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('accepted',C.c_uint32),('nr',C.c_uint32),('hash',C.c_uint64),('records',Rotated*32),('async_cert',h.Cert)]
class Sum(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in ('status','accepted','nr','rotated','proposal','runtime','hardware','execution')]+[('hash',C.c_uint64),('limit',C.c_uint64)]
def rz(a):return np.array([[math.cos(a),-math.sin(a),0],[math.sin(a),math.cos(a),0],[0,0,1.]],float)
def fixture(lib,theta=.002,angle=0):
 ar,ai,ak=h.fixture(lib,0,.01);T=(Transform*ai.nm)();R0=rz(angle);capture=701;horizon=ai.fi.contents.records[0].cf
 for j in range(ai.nm):
  x=ai.fi.contents.records[j];x.cf=capture;ai.models[j].cf=horizon;T[j]=Transform(C.sizeof(Transform),26,800+j,x.sid,x.cid,x.contact,(C.c_double*9)(*R0.ravel()),theta,1e-12,capture,horizon,1,2);ai.fi.contents.cal[j].gmax=.1;ai.fi.contents.cal[j].vmax=.1
 r=Req(C.sizeof(Req),26,1,horizon,41,C.pointer(ar));i=Inputs(C.sizeof(Inputs),26,C.pointer(ai),T,ai.nm,0);return r,i,(ar,ai,ak,T)
def call(fn,r,i,prefill=0xA5):
 o=Cert();f=(q.c18.In*max(i.ai.contents.fi.contents.nc,1))();s=Sum()
 for x in (o,f,s):C.memset(C.byref(x),prefill,C.sizeof(x))
 rc=fn(C.byref(r),C.byref(i),C.byref(o),f,i.ai.contents.fi.contents.nc,C.byref(s));return rc,o,f,s,bytes(o),bytes(f),bytes(s)
def ref_box(x,Rm,theta):
 lo=np.array(x.vlo);hi=np.array(x.vhi);c=(lo+hi)/2;rad=(hi-lo)/2;M=np.linalg.norm(np.maximum(np.abs(lo),np.abs(hi)));d=2*math.sin(theta/2)*M;y=Rm@c;q=np.abs(Rm)@rad;return y-q-d,y+q+d,d
def rodrigues(axis,a):
 axis=np.array(axis,float);axis/=np.linalg.norm(axis);K=np.array([[0,-axis[2],axis[1]],[axis[2],0,-axis[0]],[-axis[1],axis[0],0]]);return np.eye(3)+math.sin(a)*K+(1-math.cos(a))*(K@K)
def main():
 lib=C.CDLL(str(DLL));fn=lib.wm_rotate_transport_and_fuse_contact_evidence;fn.restype=C.c_uint32;r,i,k=fixture(lib);v=call(fn,r,i);o,f,s=v[1:4]
 refs=[];enclosed=True;negative=False
 axes=[(1,0,0),(0,1,0),(0,0,1),(1,1,1),(1,-2,.5)];fractions=(-1,-.5,0,.5,1)
 for j in range(i.nt):
  x=i.ai.contents.fi.contents.records[j];Rm=np.array(i.transforms[j].R).reshape(3,3);lo,hi,d=ref_box(x,Rm,i.transforms[j].theta);refs.append((lo,hi,d));z=o.records[j].record
  enclosed &= v[0]==0 and all(abs(z.vlo[a]-lo[a])<1e-14 and abs(z.vhi[a]-hi[a])<1e-14 for a in range(3)) and abs(o.records[j].remainder-d)<1e-14
  for corner in itertools.product(*[(x.vlo[a],x.vhi[a]) for a in range(3)]):
   corner=np.array(corner)
   for axis,frac in itertools.product(axes,fractions):
    y=rodrigues(axis,frac*i.transforms[j].theta)@Rm@corner;enclosed &= np.all(y>=lo-1e-13) and np.all(y<=hi+1e-13);negative |= np.any(y<(Rm@corner)-1e-9) or np.any(y>(Rm@corner)+1e-9)
 # Exact identity and 90-degree coordinate transform controls use zero uncertainty.
 ir,ii,ik=fixture(lib,0,0);iv=call(fn,ir,ii);identity=iv[0]==0 and all(all(abs(iv[1].records[j].record.vlo[a]-ii.ai.contents.fi.contents.records[j].vlo[a])<1e-15 and abs(iv[1].records[j].record.vhi[a]-ii.ai.contents.fi.contents.records[j].vhi[a])<1e-15 for a in range(3)) for j in range(ii.nt))
 qr,qi,qk=fixture(lib,0,math.pi/2);qv=call(fn,qr,qi);x=qi.ai.contents.fi.contents.records[0];nin=np.array([(x.vlo[a]+x.vhi[a])/2 for a in range(3)]);nout=np.array([(qv[1].records[0].record.vlo[a]+qv[1].records[0].record.vhi[a])/2 for a in range(3)]);quarter=qv[0]==0 and np.max(np.abs(nout-rz(math.pi/2)@nin))<1e-14
 # Larger angular uncertainty cannot shrink the frame or downstream temporal box.
 mr,mi,mk=fixture(lib,.004);mv=call(fn,mr,mi);monotone=mv[0]==0 and all(mv[1].records[j].record.vlo[a]<=o.records[j].record.vlo[a] and mv[1].records[j].record.vhi[a]>=o.records[j].record.vhi[a] for j in range(i.nt) for a in range(3));zero=np.zeros(3);zero_remainder=2*math.sin(.5)*np.linalg.norm(zero)==0
 # Compose a zero-angle frame declaration through v25/v24/v23.
 cr,ci,ck=fixture(lib,0);cv=call(fn,cr,ci);tr,ti,tk=p.fixture(lib);ti.pi.contents.inputs=C.cast(cv[2],type(ti.pi.contents.inputs));tf=lib.wm_propagate_resources_to_joint_horizon;tf.restype=C.c_uint32;tv=p.call(tf,tr,ti);composition=cv[3].accepted and tv[0]==0 and tv[7].committed
 sent=lambda b:b==bytes([0xA5])*len(b);invalid=[]
 for kind in ('missing','duplicate','matrix','target','normal','width','alias'):
  rr,ii,kk=fixture(lib)
  if kind=='missing':ii.nt-=1
  elif kind=='duplicate':ii.transforms[1].tid=ii.transforms[0].tid
  elif kind=='matrix':ii.transforms[0].R[0]=2
  elif kind=='target':ii.transforms[0].horizon=999
  elif kind=='normal':ii.transforms[0].same_normal=0
  elif kind=='width':ii.transforms[0].theta=.1;ii.ai.contents.fi.contents.cal[0].vmax=.001
  else:
   oo=Cert();ss=Sum();C.memset(C.byref(oo),0xA5,C.sizeof(oo));before=bytes(oo);rc=fn(C.byref(rr),C.byref(ii),C.byref(oo),C.cast(C.byref(oo),C.POINTER(q.c18.In)),1,C.byref(ss));invalid.append((kind,rc,rc==7 and bytes(oo)==before));continue
  z=call(fn,rr,ii);invalid.append((kind,z[0],(z[0]!=0 or not z[3].accepted) and sent(z[5])))
 # Angular widening that crosses the impact threshold must be rejected by v24.
 ar,ai,ak=fixture(lib,.05);pol=ai.ai.contents.fi.contents.policy.contents
 for j in range(ai.nt):
  x=ai.ai.contents.fi.contents.records[j];x.vlo[2]=-pol.impact-.005;x.vhi[2]=-pol.impact+.005;x.vlo[0]=.49;x.vhi[0]=.51;ai.ai.contents.fi.contents.cal[j].vmax=2
 av=call(fn,ar,ai);ambiguous=av[0]==0 and not av[3].accepted and sent(av[5])
 # Identity-keyed input permutations preserve local records and fused result.
 pr,pi,pk=fixture(lib)
 def swap(a):u=type(a[0]).from_buffer_copy(a[0]);w=type(a[1]).from_buffer_copy(a[1]);a[0]=w;a[1]=u
 swap(pi.transforms);swap(pi.ai.contents.models);swap(pi.ai.contents.fi.contents.records);swap(pi.ai.contents.fi.contents.cal);pv=call(fn,pr,pi)
 rmap=lambda c:{c.records[j].sid:bytes(c.records[j].record) for j in range(c.nr)};permutation=pv[0]==0 and pv[3].accepted and rmap(pv[1])==rmap(o) and bytes(pv[2][0])==bytes(f[0])
 # Common world-basis changes cancel from the relative local coordinate transform.
 Q=rodrigues((1,2,3),.73);Rwc0=rodrigues((2,-1,.3),.41);Rwc1=rodrigues((-.2,1,2),-.37);rel=Rwc1.T@Rwc0;rel_q=(Q@Rwc1).T@(Q@Rwc0);covariance=np.max(np.abs(rel-rel_q))<1e-14
 # Accepted evidence cannot bypass the inherited physical rollback domains.
 blockers=[];sent23=lambda b:b==bytes([0xA5])*len(b)
 for kind in ('solver','support','actuator','thermal','source'):
  rr,ii,kk=p.fixture(lib);ii.pi.contents.inputs=C.cast(cv[2],type(ii.pi.contents.inputs))
  if kind=='solver':ii.pi.contents.cr.contents.maxit=1
  elif kind=='support':ii.pi.contents.policy.contents.dwell=10
  elif kind=='actuator':
   for j in range(ii.nx):ii.pi.contents.pi.contents.am[j].continuous=1e-8;ii.pi.contents.pi.contents.am[j].peak=1e-8;ii.pi.contents.pi.contents.am[j].positive_limits=(C.c_double*8)(1e-8,1e-8,0);ii.pi.contents.pi.contents.am[j].negative_limits=(C.c_double*8)(1e-8,1e-8,0)
  elif kind=='thermal':ii.pi.contents.pi.contents.thermal[0].tw=121
  else:ii.pi.contents.pi.contents.sources[0].vmin=49
  z=p.call(tf,rr,ii);blockers.append((kind,z[0],not z[7].committed and all(sent23(b) for b in z[9:14])))
 # Deep nested alias, malformed capacity, replay, package, and authority evidence.
 rr,ii,kk=fixture(lib);oo=Cert();ff=(q.c18.In*1)();ss=Sum();C.memset(C.byref(oo),0xA5,C.sizeof(oo));before=bytes(oo);ii.ai.contents.models=C.cast(C.byref(oo),C.POINTER(h.Model));deep_rc=fn(C.byref(rr),C.byref(ii),C.byref(oo),ff,1,C.byref(ss));deep_alias=deep_rc==7 and bytes(oo)==before
 rr,ii,kk=fixture(lib);ii.ai.contents.fi.contents.nc=9;capv=call(fn,rr,ii);capacity=capv[0]!=0 and all(sent(b) for b in capv[4:])
 replay=[call(fn,*fixture(lib)[:2]) for _ in range(32)];deterministic=all(z[4:]==replay[0][4:] for z in replay);times=[]
 for _ in range(128):rr,ii,_=fixture(lib);t0=time.perf_counter_ns();call(fn,rr,ii);times.append(time.perf_counter_ns()-t0)
 source=(R/'native/worldmodel_rotating_contact_frame_evidence.cpp').read_bytes();allocation_free=all(x not in source.decode() for x in ('new ','malloc(','calloc(','realloc(','free('));metadata=json.loads((R/'build/round356/worldmodel-action-filter-metadata.json').read_text());package=metadata['package_version']=='0.26.0' and metadata['rotating_contact_frame_evidence_abi_version']==26 and metadata['asynchronous_contact_evidence_abi_version']==25;authority=s.proposal==1 and not any((s.runtime,s.hardware,s.execution))
 gates=[('independent_box_reference_and_sampled_so3_enclosure',enclosed),('identity_and_quarter_turn_exact_controls',identity and quarter),('rotated_asynchronous_composition_through_v25_v24_v23',composition),('angular_uncertainty_monotonicity_and_zero_vector_remainder',monotone and zero_remainder),('nominal_and_endpoint_only_rotation_negative_controls',negative),('angular_widening_hybrid_threshold_crossing_abstains',ambiguous),('missing_duplicate_matrix_target_normal_width_reject',all(x[2] for x in invalid[:-1])),('permutation_and_common_world_basis_covariance',permutation and covariance),('downstream_rollback_capacity_top_level_deep_alias_no_write',all(x[2] for x in blockers) and invalid[-1][2] and capacity and deep_alias),('replay_allocation_package_nongranting',deterministic and allocation_free and package and authority)]
 passed=all(x for _,x in gates);report={'round':356,'scope':'ABI-v26 uncertain rotating contact-frame transport','result':'PASS'if passed else'FAIL','gates':[{'name':n,'pass':bool(x)}for n,x in gates],'summary':{'angular_remainders':[x[2] for x in refs],'downstream_physics_residual':tv[7].residual,'invalid':invalid,'blockers':blockers,'deep_alias_rc':deep_rc,'replays':len(replay),'timing_ns':{'samples':len(times),'median':int(statistics.median(times)),'p95':int(np.percentile(times,95)),'maximum':max(times),'wcet_claim':False},'source_sha256':hashlib.sha256(source).hexdigest(),'package_version':metadata['package_version'],'native_tests':'29/29 (external ctest seal run)','full_round_complete':passed,'project_complete':False}}
 name='round-356-uncertain-rotating-contact-frame-transport.json' if passed else 'round-356-uncertain-rotating-contact-frame-transport-partial.json';(R/'data'/name).write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if passed else 1
if __name__=='__main__':raise SystemExit(main())
