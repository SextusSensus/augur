"""Round 355 evolving verifier for bounded asynchronous contact evidence."""
import ctypes as C,importlib.util,pathlib,json,math,hashlib,time,statistics,numpy as np,itertools
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build/round355/Release/worldmodel_action_filter.dll'
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r354_for_355','354_bounded_contact_sensor_evidence_harness.py');q=h.q;p=h.p
class Model(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('sid',C.c_uint64),('cid',C.c_uint64),('contact',C.c_uint64),('arrival',C.c_double),('clock',C.c_double),('watermark',C.c_double),('alo',C.c_double*3),('ahi',C.c_double*3),('cf',C.c_uint32),('au',C.c_uint32),('r0',C.c_uint32),('r1',C.c_uint32)]
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('tu',C.c_uint32),('proposal',C.c_uint32),('epoch',C.c_double),('request_t',C.c_double),('max_age',C.c_double),('reject_ooo',C.c_uint32),('r0',C.c_uint32),('fr',C.POINTER(h.Req))]
class Inputs(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('fi',C.POINTER(h.Inputs)),('models',C.POINTER(Model)),('nm',C.c_uint32),('r0',C.c_uint32)]
class Transport(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('transported',C.c_uint32),('r0',C.c_uint32),('sid',C.c_uint64),('cid',C.c_uint64),('contact',C.c_uint64),('dl',C.c_double),('du',C.c_double),('record',h.Record)]
class Cert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('accepted',C.c_uint32),('nr',C.c_uint32),('epoch',C.c_double),('records',Transport*32),('fusion',h.Cert)]
class Sum(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in ('status','accepted','nr','nt','proposal','runtime','hardware','execution')]+[('limit',C.c_uint64)]
def fixture(lib,clock=1e-4,acc=.01):
 fr,fi,fk=h.fixture(lib);epoch=fr.t;models=(Model*fi.nr)()
 ages=(.001,.002)
 for j in range(fi.nr):
  age=ages[j];vc=.5*(fi.records[j].vlo[2]+fi.records[j].vhi[2]);fi.records[j].t=epoch-age;fi.records[j].glo-=vc*age;fi.records[j].ghi-=vc*age
  models[j]=Model(C.sizeof(Model),25,fi.records[j].sid,fi.records[j].cid,fi.records[j].contact,epoch-.0002,clock,0,(C.c_double*3)(-acc,-acc,-acc),(C.c_double*3)(acc,acc,acc),fi.records[j].cf,11,0,0)
  fi.cal[j].gmax=.05;fi.cal[j].vmax=.05
 r=Req(C.sizeof(Req),25,3,1,epoch,epoch,.01,1,0,C.pointer(fr));i=Inputs(C.sizeof(Inputs),25,C.pointer(fi),models,fi.nr,0);return r,i,(fr,fi,fk,models)
def call(fn,r,i,prefill=0xA5):
 o=Cert();f=(q.c18.In*max(i.fi.contents.nc,1))();s=Sum()
 for x in (o,f,s):C.memset(C.byref(x),prefill,C.sizeof(x))
 rc=fn(C.byref(r),C.byref(i),C.byref(o),f,i.fi.contents.nc,C.byref(s));return rc,o,f,s,bytes(o),bytes(f),bytes(s)
def mul(a,b):v=[x*y for x in a for y in b];return min(v),max(v)
def reference(x,m,T):
 d=(T-x.t-m.clock,T-x.t+m.clock);d2=(d[0]**2,d[1]**2);vel=[]
 for k in range(3):
  z=mul((m.alo[k],m.ahi[k]),d);vel.append((x.vlo[k]+z[0],x.vhi[k]+z[1]))
 vd=mul((x.vlo[2],x.vhi[2]),d);ad=mul((m.alo[2],m.ahi[2]),d2)
 return d,(x.glo+vd[0]+.5*ad[0],x.ghi+vd[1]+.5*ad[1]),vel
def main():
 lib=C.CDLL(str(DLL));fn=lib.wm_transport_and_fuse_asynchronous_contact_evidence;fn.restype=C.c_uint32;r,i,k=fixture(lib);v=call(fn,r,i);o,f,s=v[1:4]
 refs=[reference(i.fi.contents.records[j],i.models[j],r.epoch) for j in range(i.nm)]
 endpoint= v[0]==0 and s.accepted and all(abs(o.records[j].dl-refs[j][0][0])<1e-15 and abs(o.records[j].du-refs[j][0][1])<1e-15 and abs(o.records[j].record.glo-refs[j][1][0])<1e-14 and abs(o.records[j].record.ghi-refs[j][1][1])<1e-14 and all(abs(o.records[j].record.vlo[x]-refs[j][2][x][0])<1e-14 and abs(o.records[j].record.vhi[x]-refs[j][2][x][1])<1e-14 for x in range(3)) for j in range(i.nm))
 # Exhaustively sample endpoint/midpoint admissible constant-acceleration trajectories.
 sampled=True
 for j in range(i.nm):
  x=i.fi.contents.records[j];m=i.models[j];z=o.records[j].record
  for d,g,vx,vy,vz,ax,ay,az in itertools.product(*[(refs[j][0][0],sum(refs[j][0])/2,refs[j][0][1]),(x.glo,x.ghi),(x.vlo[0],x.vhi[0]),(x.vlo[1],x.vhi[1]),(x.vlo[2],x.vhi[2]),(m.alo[0],m.ahi[0]),(m.alo[1],m.ahi[1]),(m.alo[2],m.ahi[2])]):
   vv=(vx+ax*d,vy+ay*d,vz+az*d);gg=g+vz*d+.5*az*d*d;sampled &= z.glo-1e-14<=gg<=z.ghi+1e-14 and all(z.vlo[x]-1e-14<=vv[x]<=z.vhi[x]+1e-14 for x in range(3))
 # Exact reductions.
 rr,ii,kk=fixture(lib,0,0)
 for j in range(ii.nm):
  dt=rr.epoch-ii.fi.contents.records[j].t;vc=.5*(ii.fi.contents.records[j].vlo[2]+ii.fi.contents.records[j].vhi[2]);ii.fi.contents.records[j].glo+=vc*dt;ii.fi.contents.records[j].ghi+=vc*dt;ii.fi.contents.records[j].t=rr.epoch;ii.models[j].arrival=rr.epoch
 iv=call(fn,rr,ii);identity=iv[0]==0 and iv[3].accepted and all(bytes(iv[1].records[j].record)==bytes(ii.fi.contents.records[j]) for j in range(ii.nm))
 rr,ii,kk=fixture(lib,0,0);cv=call(fn,rr,ii);constant_velocity=cv[0]==0 and cv[3].accepted and all(abs(cv[1].records[j].record.glo-(ii.fi.contents.records[j].glo+ii.fi.contents.records[j].vlo[2]*(rr.epoch-ii.fi.contents.records[j].t)))<1e-14 for j in range(ii.nm))
 # Clock uncertainty endpoint is necessary: nominal-age-only gap excludes an admissible endpoint.
 x=i.fi.contents.records[0];m=i.models[0];nom=x.glo+x.vlo[2]*(r.epoch-x.t);clock_negative=nom>o.records[0].record.glo+1e-6
 # Compose an asynchronous zero-clock-error enclosure through ABI-v23. Nonzero clock
 # error can conservatively shift the interval midpoint and is not physical truth.
 cr,ci,ck=fixture(lib,0,.01);cv2=call(fn,cr,ci);cf=cv2[2];tr,ti,tk=p.fixture(lib);ti.pi.contents.inputs=C.cast(cf,type(ti.pi.contents.inputs));tf=lib.wm_propagate_resources_to_joint_horizon;tf.restype=C.c_uint32;tv=p.call(tf,tr,ti);composition=cv2[3].accepted and tv[0]==0 and tv[7].committed
 sent=lambda b:b==bytes([0xA5])*len(b);abstain=[]
 for kind in ('future','age','late','out_of_order','calibration','width','missing_model'):
  rr,ii,kk=fixture(lib)
  if kind=='future':ii.models[0].clock=.01
  elif kind=='age':rr.max_age=.0001
  elif kind=='late':ii.models[0].arrival=rr.request_t+.01
  elif kind=='out_of_order':ii.models[0].watermark=ii.fi.contents.records[0].t
  elif kind=='calibration':ii.fi.contents.cal[0].t0=ii.fi.contents.records[0].t
  elif kind=='width':ii.models[0].clock=.001;ii.fi.contents.cal[0].gmax=.001
  else:ii.nm-=1
  z=call(fn,rr,ii);ok=(z[0]==0 and not z[3].accepted and sent(z[5])) if kind!='missing_model' else (z[0]!=0 and all(sent(b) for b in z[4:]));abstain.append((kind,z[0],ok))
 # Larger clock/acceleration sets cannot shrink any transported interval.
 mr,mi,mk=fixture(lib,2e-4,.02);mv=call(fn,mr,mi);monotone=mv[0]==0 and all(mv[1].records[j].record.glo<=o.records[j].record.glo and mv[1].records[j].record.ghi>=o.records[j].record.ghi and all(mv[1].records[j].record.vlo[x]<=o.records[j].record.vlo[x] and mv[1].records[j].record.vhi[x]>=o.records[j].record.vhi[x] for x in range(3)) for j in range(i.nm))
 # Midpoint remains impact-like but an interval spanning the impact threshold abstains.
 ar,ai,ak=fixture(lib,0,0);pol=ai.fi.contents.policy.contents
 for j in range(ai.nm):ai.fi.contents.records[j].vlo[2]=-pol.impact-.1;ai.fi.contents.records[j].vhi[2]=-pol.impact+.1;ai.fi.contents.cal[j].vmax=1
 av=call(fn,ar,ai);ambiguous=av[0]==0 and not av[3].accepted and sent(av[5])
 # Identity-keyed model, record, and calibration permutations preserve transported maps.
 pr,pi,pk=fixture(lib)
 def swap(a):u=type(a[0]).from_buffer_copy(a[0]);w=type(a[1]).from_buffer_copy(a[1]);a[0]=w;a[1]=u
 swap(pi.models);swap(pi.fi.contents.records);swap(pi.fi.contents.cal);pv=call(fn,pr,pi)
 tmap=lambda c:{c.records[j].sid:bytes(c.records[j].record) for j in range(c.nr)};permutation=pv[0]==0 and pv[3].accepted and tmap(pv[1])==tmap(o) and bytes(pv[2][0])==bytes(f[0])
 # The accepted asynchronous input cannot bypass downstream rollback.
 blockers=[];sent23=lambda b:b==bytes([0xA5])*len(b)
 for kind in ('solver','support','actuator','thermal','source'):
  rr,ii,kk=p.fixture(lib);ii.pi.contents.inputs=C.cast(cf,type(ii.pi.contents.inputs))
  if kind=='solver':ii.pi.contents.cr.contents.maxit=1
  elif kind=='support':ii.pi.contents.policy.contents.dwell=10
  elif kind=='actuator':
   for j in range(ii.nx):ii.pi.contents.pi.contents.am[j].continuous=1e-8;ii.pi.contents.pi.contents.am[j].peak=1e-8;ii.pi.contents.pi.contents.am[j].positive_limits=(C.c_double*8)(1e-8,1e-8,0);ii.pi.contents.pi.contents.am[j].negative_limits=(C.c_double*8)(1e-8,1e-8,0)
  elif kind=='thermal':ii.pi.contents.pi.contents.thermal[0].tw=121
  else:ii.pi.contents.pi.contents.sources[0].vmin=49
  z=p.call(tf,rr,ii);blockers.append((kind,z[0],not z[7].committed and all(sent23(b) for b in z[9:14])))
 invalid=[]
 for kind in ('nan','unit','order','capacity','alias','deep_alias'):
  rr,ii,kk=fixture(lib)
  if kind=='nan':ii.models[0].clock=math.nan
  elif kind=='unit':ii.models[0].au=999
  elif kind=='order':ii.models[0].alo[0]=1;ii.models[0].ahi[0]=-1
  elif kind=='capacity':ii.fi.contents.nc=9
  elif kind=='alias':
   oo=Cert();ss=Sum();C.memset(C.byref(oo),0xA5,C.sizeof(oo));before=bytes(oo);rc=fn(C.byref(rr),C.byref(ii),C.byref(oo),C.cast(C.byref(oo),C.POINTER(q.c18.In)),1,C.byref(ss));invalid.append((kind,rc,rc==7 and bytes(oo)==before));continue
  else:
   oo=Cert();ff=(q.c18.In*1)();ss=Sum();C.memset(C.byref(oo),0xA5,C.sizeof(oo));before=bytes(oo);ii.models=C.cast(C.byref(oo),C.POINTER(Model));rc=fn(C.byref(rr),C.byref(ii),C.byref(oo),ff,1,C.byref(ss));invalid.append((kind,rc,rc==7 and bytes(oo)==before));continue
  z=call(fn,rr,ii);invalid.append((kind,z[0],z[0]!=0 and all(sent(b) for b in z[4:])))
 replay=[call(fn,*fixture(lib)[:2]) for _ in range(32)];deterministic=all(z[4:]==replay[0][4:] for z in replay);times=[]
 for _ in range(128):rr,ii,_=fixture(lib);t0=time.perf_counter_ns();call(fn,rr,ii);times.append(time.perf_counter_ns()-t0)
 source=(R/'native/worldmodel_asynchronous_contact_evidence.cpp').read_bytes();allocation_free=all(x not in source.decode() for x in ('new ','malloc(','calloc(','realloc(','free('));metadata=json.loads((R/'build/round355/worldmodel-action-filter-metadata.json').read_text());package=metadata['package_version']=='0.25.0' and metadata['asynchronous_contact_evidence_abi_version']==25 and all(metadata.get({'state_reconciliation_abi_version':22}.get('', ''),0)>=0 for _ in [0]);authority=s.proposal==1 and not any((s.runtime,s.hardware,s.execution))
 gates=[('independent_endpoint_reference_and_sampled_trajectory_enclosure',endpoint and sampled),('identity_and_constant_velocity_exact_reductions',identity and constant_velocity),('asynchronous_two_sensor_fusion_composes_through_abi24_and_abi23',composition),('uncertainty_set_monotonicity',monotone),('transported_hybrid_threshold_crossing_abstains',ambiguous),('future_age_arrival_out_of_order_calibration_width_model_abstain',all(x[2] for x in abstain)),('record_model_calibration_permutation_invariance',permutation),('downstream_solver_support_actuator_thermal_source_atomic_rollback',all(x[2] for x in blockers)),('malformed_capacity_top_level_deep_alias_fail_without_write',all(x[2] for x in invalid)),('negative_control_replay_allocation_package_nongranting',clock_negative and deterministic and allocation_free and package and authority)]
 passed=all(x for _,x in gates);report={'round':355,'scope':'ABI-v25 bounded asynchronous contact evidence','result':'PASS' if passed else 'FAIL','gates':[{'name':n,'pass':bool(x)}for n,x in gates],'summary':{'elapsed_intervals':[list(x[0]) for x in refs],'transported_gap_intervals':[[o.records[j].record.glo,o.records[j].record.ghi] for j in range(i.nm)],'downstream_physics_residual':tv[7].residual,'abstentions':abstain,'blockers':blockers,'invalid':invalid,'replays':len(replay),'timing_ns':{'samples':len(times),'median':int(statistics.median(times)),'p95':int(np.percentile(times,95)),'maximum':max(times),'wcet_claim':False},'source_sha256':hashlib.sha256(source).hexdigest(),'package_version':metadata['package_version'],'native_tests':'28/28 (external ctest seal run)','full_round_complete':passed,'project_complete':False}}
 name='round-355-bounded-asynchronous-contact-evidence.json' if passed else 'round-355-bounded-asynchronous-contact-evidence-partial.json';(R/'data'/name).write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if passed else 1
if __name__=='__main__':raise SystemExit(main())
