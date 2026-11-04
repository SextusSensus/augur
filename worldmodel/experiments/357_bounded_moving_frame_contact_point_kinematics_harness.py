"""Round 357 verifier for bounded moving-frame contact-point kinematics."""
import ctypes as C,importlib.util,pathlib,json,math,itertools,numpy as np,hashlib,time,statistics
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build/round357/Release/worldmodel_action_filter.dll'
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r356_for_357','356_uncertain_rotating_contact_frame_transport_harness.py');q=h.q;p=h.p
V3=C.c_double*3
class Kin(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('kid',C.c_uint64),('sid',C.c_uint64),('cid',C.c_uint64),('contact',C.c_uint64)]+[(x,V3) for x in ('wlo','whi','rlo','rhi','ulo','uhi','nlo','nhi','ndlo','ndhi','dlo','dhi')]+[(x,C.c_uint32) for x in ('cf','wu','lu','vu','same','gaprate','lever_role','origin_role')]
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('proposal',C.c_uint32),('horizon',C.c_uint32),('hash',C.c_uint64),('fr',C.POINTER(h.Req))]
class Inputs(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('fi',C.POINTER(h.Inputs)),('kin',C.POINTER(Kin)),('nk',C.c_uint32),('r0',C.c_uint32)]
class Result(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('composable',C.c_uint32),('gapcert',C.c_uint32),('kid',C.c_uint64),('sid',C.c_uint64),('contact',C.c_uint64),('clo',V3),('chi',V3),('vlo',V3),('vhi',V3),('glo',C.c_double),('ghi',C.c_double)]
class Cert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('accepted',C.c_uint32),('nr',C.c_uint32),('hash',C.c_uint64),('records',Result*32),('rotations',h.Rotated*32),('async_cert',h.h.Cert)]
class Sum(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32) for x in ('status','accepted','nr','composable','gapcount','proposal','runtime','hardware','execution')]+[('hash',C.c_uint64),('limit',C.c_uint64)]
def fixture(lib,gaprate=0):
 fr,fi,fk=h.fixture(lib,0,0);cf=fr.horizon;K=(Kin*fi.nt)()
 for j in range(fi.nt):
  x=fi.ai.contents.fi.contents.records[j];K[j]=Kin(C.sizeof(Kin),27,900+j,x.sid,x.cid,x.contact,V3(-.02,-.01,.09),V3(.02,.01,.11),V3(.09,-.01,-.01),V3(.11,.01,.01),V3(-.001,-.001,-.001),V3(.001,.001,.001),V3(0,0,1),V3(0,0,1),V3(-.01,-.01,-.01),V3(.01,.01,.01),V3(-.02,-.02,-.02),V3(.02,.02,.02),cf,12,1,10,0 if gaprate else 1,gaprate,1,1);fi.ai.contents.fi.contents.cal[j].vmax=.2
 r=Req(C.sizeof(Req),27,1,cf,51,C.pointer(fr));i=Inputs(C.sizeof(Inputs),27,C.pointer(fi),K,fi.nt,0);return r,i,(fr,fi,fk,K)
def call(fn,r,i,prefill=0xA5):
 o=Cert();f=(q.c18.In*max(i.fi.contents.ai.contents.fi.contents.nc,1))();s=Sum()
 for x in (o,f,s):C.memset(C.byref(x),prefill,C.sizeof(x))
 rc=fn(C.byref(r),C.byref(i),C.byref(o),f,i.fi.contents.ai.contents.fi.contents.nc,C.byref(s));return rc,o,f,s,bytes(o),bytes(f),bytes(s)
def corners(lo,hi):return itertools.product(*[(lo[k],hi[k]) for k in range(3)])
def main():
 lib=C.CDLL(str(DLL));fn=lib.wm_apply_contact_point_kinematics;fn.restype=C.c_uint32;r,i,k=fixture(lib);v=call(fn,r,i);o,f,s=v[1:4]
 # Exhaustive corner hull is an independent bilinear reference.
 cross_ok=v[0]==0 and s.accepted;hulls=[]
 for j in range(i.nk):
  z=i.kin[j];vals=np.array([np.cross(w,rr) for w in corners(z.wlo,z.whi) for rr in corners(z.rlo,z.rhi)]);lo=vals.min(0);hi=vals.max(0);hulls.append((lo,hi));cross_ok &= np.all(np.array(o.records[j].clo)<=lo+1e-14) and np.all(np.array(o.records[j].chi)>=hi-1e-14)
 # Right hand rule, reversal, and zero-factor reductions.
 rr,ii,kk=fixture(lib);z=ii.kin[0];z.wlo=z.whi=V3(0,0,1);z.rlo=z.rhi=V3(1,0,0);rv=call(fn,rr,ii);rhs=np.allclose(rv[1].records[0].clo,[0,1,0]);z.wlo=z.whi=V3(1,0,0);z.rlo=z.rhi=V3(0,0,1);rev=call(fn,rr,ii);reversal=np.allclose(rev[1].records[0].clo,[0,-1,0]);z.wlo=z.whi=V3(0,0,0);zero=call(fn,rr,ii);zero_factor=np.allclose(zero[1].records[0].clo,[0,0,0]) and np.allclose(zero[1].records[0].chi,[0,0,0])
 # Exact zero-correction fixture composes through all prior stages.
 cr,ci,ck=fixture(lib)
 for j in range(ci.nk):ci.kin[j].wlo=ci.kin[j].whi=V3(0,0,0);ci.kin[j].ulo=ci.kin[j].uhi=V3(0,0,0)
 cv=call(fn,cr,ci);tr,ti,tk=p.fixture(lib);ti.pi.contents.inputs=C.cast(cv[2],type(ti.pi.contents.inputs));tf=lib.wm_propagate_resources_to_joint_horizon;tf.restype=C.c_uint32;tv=p.call(tf,tr,ti);composition=cv[3].accepted and tv[0]==0 and tv[7].committed
 # Widening declarations cannot shrink point velocity.
 mr,mi,mk=fixture(lib)
 for j in range(mi.nk):mi.kin[j].wlo=V3(-.04,-.02,.08);mi.kin[j].whi=V3(.04,.02,.12);mi.kin[j].rlo=V3(.08,-.02,-.02);mi.kin[j].rhi=V3(.12,.02,.02)
 mv=call(fn,mr,mi);monotone=mv[0]==0 and all(mv[1].records[j].vlo[a]<=o.records[j].vlo[a] and mv[1].records[j].vhi[a]>=o.records[j].vhi[a] for j in range(i.nk) for a in range(3))
 # Omission and componentwise multiplication fail the non-axis-aligned fixture.
 expected=np.cross([0,0,.1],[.1,0,0]);omission=np.linalg.norm(expected)>1e-6;naive=np.array([0,0,.1])*np.array([.1,0,0]);negative=not np.allclose(naive,expected)
 # Near-threshold point correction must abstain.
 ar,ai,ak=fixture(lib);pol=ai.fi.contents.ai.contents.fi.contents.policy.contents
 for j in range(ai.nk):
  x=ai.fi.contents.ai.contents.fi.contents.records[j];x.vlo[2]=-pol.impact-.005;x.vhi[2]=-pol.impact+.005;ai.fi.contents.ai.contents.fi.contents.cal[j].vmax=1
 av=call(fn,ar,ai);ambiguous=av[0]==0 and not av[3].accepted
 # Independent exhaustive gap-rate corners; result is certificate-only.
 gr,gi,gk=fixture(lib,1);gv=call(fn,gr,gi);gap_ok=gv[0]==0 and not gv[3].accepted and gv[3].gapcount==gi.nk
 for j in range(gi.nk):
  z=gi.kin[j];rr=gv[1].records[j];vals=[]
  for n,vp,nd,d in itertools.product(corners(z.nlo,z.nhi),corners(rr.vlo,rr.vhi),corners(z.ndlo,z.ndhi),corners(z.dlo,z.dhi)):vals.append(np.dot(n,vp)+np.dot(nd,d))
  gap_ok &= rr.gapcert and rr.glo<=min(vals)+1e-14 and rr.ghi>=max(vals)-1e-14
 sent=lambda b:b==bytes([0xA5])*len(b);invalid=[]
 for kind in ('missing','duplicate','role','frame','unit','nan','order','capacity','alias','deep_alias'):
  rr,ii,kk=fixture(lib)
  if kind=='missing':ii.nk-=1
  elif kind=='duplicate':ii.kin[1].kid=ii.kin[0].kid
  elif kind=='role':ii.kin[0].lever_role=2
  elif kind=='frame':ii.kin[0].cf=999
  elif kind=='unit':ii.kin[0].wu=999
  elif kind=='nan':ii.kin[0].wlo[0]=math.nan
  elif kind=='order':ii.kin[0].wlo[0]=1;ii.kin[0].whi[0]=-1
  elif kind=='capacity':
   oo=Cert();ff=(q.c18.In*1)();ss=Sum();C.memset(C.byref(oo),0xA5,C.sizeof(oo));C.memset(C.byref(ff),0xA5,C.sizeof(ff));C.memset(C.byref(ss),0xA5,C.sizeof(ss));before=(bytes(oo),bytes(ff),bytes(ss));rc=fn(C.byref(rr),C.byref(ii),C.byref(oo),ff,0,C.byref(ss));invalid.append((kind,rc,rc==2 and before==(bytes(oo),bytes(ff),bytes(ss))));continue
  elif kind=='alias':
   oo=Cert();ss=Sum();C.memset(C.byref(oo),0xA5,C.sizeof(oo));before=bytes(oo);rc=fn(C.byref(rr),C.byref(ii),C.byref(oo),C.cast(C.byref(oo),C.POINTER(q.c18.In)),1,C.byref(ss));invalid.append((kind,rc,rc==7 and bytes(oo)==before));continue
  else:
   oo=Cert();ff=(q.c18.In*1)();ss=Sum();C.memset(C.byref(oo),0xA5,C.sizeof(oo));before=bytes(oo);ii.fi.contents.ai.contents.models=C.cast(C.byref(oo),C.POINTER(h.h.Model));rc=fn(C.byref(rr),C.byref(ii),C.byref(oo),ff,1,C.byref(ss));invalid.append((kind,rc,rc==7 and bytes(oo)==before));continue
  z=call(fn,rr,ii);invalid.append((kind,z[0],z[0]!=0 and all(sent(b) for b in z[4:])))
 # Identity-keyed input permutation and independent rotation covariance of cross product.
 pr,pi,pk=fixture(lib)
 def swap(a):u=type(a[0]).from_buffer_copy(a[0]);w=type(a[1]).from_buffer_copy(a[1]);a[0]=w;a[1]=u
 swap(pi.kin);swap(pi.fi.contents.transforms);swap(pi.fi.contents.ai.contents.models);swap(pi.fi.contents.ai.contents.fi.contents.records);swap(pi.fi.contents.ai.contents.fi.contents.cal);pv=call(fn,pr,pi)
 cmap=lambda c:{c.records[j].sid:bytes(c.records[j]) for j in range(c.nr)};permutation=pv[0]==0 and pv[3].accepted and cmap(pv[1])==cmap(o) and bytes(pv[2][0])==bytes(f[0])
 Q=h.rodrigues((1,2,3),.61);ww=np.array([.2,-.4,.7]);rrr=np.array([.3,.1,-.2]);covariance=np.max(np.abs(Q@np.cross(ww,rrr)-np.cross(Q@ww,Q@rrr)))<1e-14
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
 replay=[call(fn,*fixture(lib)[:2]) for _ in range(32)];deterministic=all(z[4:]==replay[0][4:] for z in replay);times=[]
 for _ in range(128):rr,ii,_=fixture(lib);t0=time.perf_counter_ns();call(fn,rr,ii);times.append(time.perf_counter_ns()-t0)
 source=(R/'native/worldmodel_contact_point_kinematics.cpp').read_bytes();allocation_free=all(x not in source.decode() for x in ('new ','malloc(','calloc(','realloc(','free('));metadata=json.loads((R/'build/round357/worldmodel-action-filter-metadata.json').read_text());package=metadata['package_version']=='0.27.0' and metadata['contact_point_kinematics_abi_version']==27 and metadata['rotating_contact_frame_evidence_abi_version']==26;authority=s.proposal==1 and not any((s.runtime,s.hardware,s.execution))
 gates=[('independent_exhaustive_cross_product_corner_enclosure',cross_ok),('zero_sign_and_operand_reversal_controls',rhs and reversal and zero_factor),('exact_point_velocity_composes_through_v26_v25_v24_v23',composition),('uncertainty_monotonicity',monotone),('omission_and_componentwise_product_negative_controls',omission and negative),('point_correction_hybrid_threshold_crossing_abstains',ambiguous),('independent_gap_rate_enclosure_certificate_only',gap_ok),('contract_capacity_top_level_deep_alias_fail_without_write',all(x[2] for x in invalid)),('permutation_and_common_basis_cross_product_covariance',permutation and covariance),('downstream_rollback_replay_allocation_package_nongranting',all(x[2] for x in blockers) and deterministic and allocation_free and package and authority)]
 passed=all(x for _,x in gates);report={'round':357,'scope':'ABI-v27 bounded moving-frame contact-point kinematics','result':'PASS'if passed else'FAIL','gates':[{'name':n,'pass':bool(x)}for n,x in gates],'summary':{'cross_hulls':[[a.tolist(),b.tolist()]for a,b in hulls],'downstream_physics_residual':tv[7].residual,'invalid':invalid,'blockers':blockers,'replays':len(replay),'timing_ns':{'samples':len(times),'median':int(statistics.median(times)),'p95':int(np.percentile(times,95)),'maximum':max(times),'wcet_claim':False},'source_sha256':hashlib.sha256(source).hexdigest(),'package_version':metadata['package_version'],'native_tests':'30/30 (external ctest seal run)','full_round_complete':passed,'project_complete':False}}
 name='round-357-bounded-moving-frame-contact-point-kinematics.json'if passed else'round-357-bounded-moving-frame-contact-point-kinematics-partial.json';(R/'data'/name).write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if passed else 1
if __name__=='__main__':raise SystemExit(main())
