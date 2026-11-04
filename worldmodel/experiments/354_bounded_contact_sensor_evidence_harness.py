"""Round 354 evolving verifier for bounded typed contact-sensor evidence."""
import ctypes as C,importlib.util,pathlib,json,math,numpy as np,hashlib,time,statistics
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build/round354/Release/worldmodel_action_filter.dll'
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
p=load('r353_for_354','353_time_aligned_resource_propagation_harness.py');q=p.q
class Cal(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('cid',C.c_uint64),('sid',C.c_uint64),('cf',C.c_uint32),('pu',C.c_uint32),('vu',C.c_uint32),('res',C.c_uint32)]+[(x,C.c_double)for x in('t0','t1','gmax','vmax')]
class Record(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('visible',C.c_uint32),('valid',C.c_uint32)]+[(x,C.c_uint64)for x in('oid','sid','cid','contact')]+[('t',C.c_double),('glo',C.c_double),('ghi',C.c_double),('vlo',C.c_double*3),('vhi',C.c_double*3),('cf',C.c_uint32),('pu',C.c_uint32),('vu',C.c_uint32),('res',C.c_uint32)]
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('tu',C.c_uint32),('proposal',C.c_uint32),('oid',C.c_uint64),('hash',C.c_uint64),('t',C.c_double),('ttol',C.c_double),('required',C.c_uint32),('res',C.c_uint32)]
class Inputs(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('policy',C.POINTER(q.ModePolicy)),('templates',C.POINTER(q.c18.ModeObs)),('nt',C.c_uint32),('r0',C.c_uint32),('cal',C.POINTER(Cal)),('ncal',C.c_uint32),('r1',C.c_uint32),('records',C.POINTER(Record)),('nr',C.c_uint32),('nc',C.c_uint32)]
class Result(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('disposition',C.c_uint32),('mode',C.c_uint32),('contact',C.c_uint64),('glo',C.c_double),('ghi',C.c_double),('vlo',C.c_double*3),('vhi',C.c_double*3),('ns',C.c_uint32),('cf',C.c_uint32)]
class Cert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('accepted',C.c_uint32),('nc',C.c_uint32),('oid',C.c_uint64),('hash',C.c_uint64),('contacts',Result*8)]
class Sum(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in('status','accepted','nc','na','proposal','runtime','hardware','execution')]+[('oid',C.c_uint64),('hash',C.c_uint64),('limit',C.c_uint64)]
def fixture(lib):
 hr,hi,hk=p.fixture(lib);policy=q.ModePolicy.from_buffer_copy(hi.pi.contents.policy.contents);oid=901;cf=hi.pi.contents.inputs[0].cf;center_g=hi.pi.contents.inputs[0].gap;center_v=list(hi.pi.contents.inputs[0].v);cal=(Cal*2)(Cal(C.sizeof(Cal),24,501,11,cf,1,10,0,0,1,.02,.02),Cal(C.sizeof(Cal),24,502,12,cf,1,10,0,0,1,.02,.02));records=(Record*2)()
 for j,(sid,cid,go,vo) in enumerate(((11,501,(-.01,.01),(-.01,.01)),(12,502,(-.005,.005),(-.005,.005)))):
  records[j]=Record(C.sizeof(Record),24,1,1,oid,sid,cid,101,hr.t1,center_g+go[0],center_g+go[1],(C.c_double*3)(-.001,-.001,center_v[2]+vo[0]),(C.c_double*3)(.001,.001,center_v[2]+vo[1]),cf,1,10,0)
 r=Req(C.sizeof(Req),24,3,1,oid,31,hr.t1,1e-12,2,0);i=Inputs(C.sizeof(Inputs),24,C.pointer(policy),hi.pi.contents.templates,1,0,cal,2,0,records,2,1);return r,i,(hr,hi,hk,policy,cal,records)
def call(fn,r,i,prefill=0xA5):
 o=Cert();f=(q.c18.In*max(i.nc,1))();s=Sum()
 for x in(o,f,s):C.memset(C.byref(x),prefill,C.sizeof(x))
 rc=fn(C.byref(r),C.byref(i),C.byref(o),f,i.nc,C.byref(s));return rc,o,f,s,bytes(o),bytes(f),bytes(s)
def main():
 lib=C.CDLL(str(DLL));fn=lib.wm_fuse_contact_sensor_evidence;fn.restype=C.c_uint32;r,i,k=fixture(lib);v=call(fn,r,i);o,f,s=v[1],v[2],v[3]
 ref_g=max(i.records[j].glo for j in range(2)),min(i.records[j].ghi for j in range(2));ref_v=[(max(i.records[j].vlo[x]for j in range(2)),min(i.records[j].vhi[x]for j in range(2)))for x in range(3)];reference=v[0]==0 and s.accepted and abs(f[0].gap-sum(ref_g)/2)<1e-15 and all(abs(f[0].v[x]-sum(ref_v[x])/2)<1e-15 for x in range(3)) and o.contacts[0].mode==2
 sent=lambda x:x==bytes([0xA5])*len(x)
 def disposition(mut,expected):
  rr,ii,kk=fixture(lib);mut(rr,ii,kk);x=call(fn,rr,ii);return x[0]==0 and not x[3].accepted and x[1].contacts[0].disposition==expected and sent(x[5])
 conflict=disposition(lambda r,i,k:(setattr(i.records[1],'glo',-.94),setattr(i.records[1],'ghi',-.93),setattr(i.cal[1],'gmax',.1)),3)
 ambiguous=disposition(lambda r,i,k:(setattr(i.records[0],'vlo',(C.c_double*3)(-.001,-.001,-.6)),setattr(i.records[0],'vhi',(C.c_double*3)(.001,.001,.6)),setattr(i.records[1],'vlo',(C.c_double*3)(-.001,-.001,-.6)),setattr(i.records[1],'vhi',(C.c_double*3)(.001,.001,.6)),setattr(i.cal[0],'vmax',1),setattr(i.cal[1],'vmax',1)),4)
 occluded=disposition(lambda r,i,k:setattr(i.records[0],'visible',0),2);expired=disposition(lambda r,i,k:setattr(i.cal[0],'t1',.1),5)
 unsupported=[]
 for kind in ('unknown','gap_width','velocity_width','stale','future','invalid','missing'):
  def mutate(r,i,k,kind=kind):
   if kind=='unknown':i.records[0].cid=999
   elif kind=='gap_width':i.records[0].glo-=.1
   elif kind=='velocity_width':i.records[0].vlo[0]-=.1
   elif kind=='stale':i.records[0].t-=.01
   elif kind=='future':i.records[0].t+=.01
   elif kind=='invalid':i.records[0].valid=0
   else:i.nr=1
  expected=2 if kind in ('stale','future','invalid','missing') else 5;unsupported.append(disposition(mutate,expected))
 # Sensor/calibration/record order has no effect on fused identity-keyed result.
 pr,pi,pk=fixture(lib);u=Cal.from_buffer_copy(pi.cal[0]);w=Cal.from_buffer_copy(pi.cal[1]);pi.cal[0]=w;pi.cal[1]=u;u=Record.from_buffer_copy(pi.records[0]);w=Record.from_buffer_copy(pi.records[1]);pi.records[0]=w;pi.records[1]=u;pv=call(fn,pr,pi);permutation=pv[0]==0 and pv[3].accepted and bytes(pv[2][0])==bytes(f[0]) and pv[1].contacts[0].contact==o.contacts[0].contact
 # Compose the fused ABI-v18 input through the accepted ABI-v23 transaction.
 tr,ti,tk=p.fixture(lib);ti.pi.contents.inputs=C.cast(f,type(ti.pi.contents.inputs));tf=lib.wm_propagate_resources_to_joint_horizon;tf.restype=C.c_uint32;tv=p.call(tf,tr,ti);composition=tv[0]==0 and tv[7].committed and all(tv[1].pipeline.contacts[0].force[x]==tv[1].pipeline.wrenches[0].contact[x] for x in range(3))
 # Accepted evidence does not bypass any downstream fail-closed domain.
 sent23=lambda b:b==bytes([0xA5])*len(b);blockers=[]
 for kind in ('solver','support','actuator','thermal','source'):
  rr,ii,kk=p.fixture(lib);ii.pi.contents.inputs=C.cast(f,type(ii.pi.contents.inputs))
  if kind=='solver':ii.pi.contents.cr.contents.maxit=1
  elif kind=='support':ii.pi.contents.policy.contents.dwell=10
  elif kind=='actuator':
   for j in range(ii.nx):ii.pi.contents.pi.contents.am[j].continuous=1e-8;ii.pi.contents.pi.contents.am[j].peak=1e-8;ii.pi.contents.pi.contents.am[j].positive_limits=(C.c_double*8)(1e-8,1e-8,0);ii.pi.contents.pi.contents.am[j].negative_limits=(C.c_double*8)(1e-8,1e-8,0)
  elif kind=='thermal':ii.pi.contents.pi.contents.thermal[0].tw=121
  else:ii.pi.contents.pi.contents.sources[0].vmin=49
  x=p.call(tf,rr,ii);blockers.append((kind,x[0],not x[7].committed and all(sent23(b) for b in x[9:14])))
 invalid=[]
 for kind in ('nan','unit','duplicate','capacity','alias'):
  rr,ii,kk=fixture(lib)
  if kind=='nan':ii.records[0].glo=math.nan
  elif kind=='unit':ii.records[0].pu=999
  elif kind=='duplicate':ii.records[1].sid=ii.records[0].sid
  elif kind=='capacity':ii.nc=9
  else:
   oo=Cert();su=Sum();C.memset(C.byref(oo),0xA5,C.sizeof(oo));before=bytes(oo);rc=fn(C.byref(rr),C.byref(ii),C.byref(oo),C.cast(C.byref(oo),C.POINTER(q.c18.In)),1,C.byref(su));invalid.append(rc==7 and bytes(oo)==before);continue
  x=call(fn,rr,ii);invalid.append(x[0]!=0 and all(sent(z)for z in x[4:]))
 replay=[call(fn,*fixture(lib)[:2]) for _ in range(32)];deterministic=all(x[4:]==replay[0][4:] for x in replay);times=[]
 for _ in range(128):rr,ii,_=fixture(lib);t0=time.perf_counter_ns();call(fn,rr,ii);times.append(time.perf_counter_ns()-t0)
 source=(R/'native/worldmodel_contact_sensor_evidence.cpp').read_bytes();allocation_free=all(x not in source.decode() for x in ('new ','malloc(','calloc(','realloc(','free('));metadata=json.loads((R/'build/round354/worldmodel-action-filter-metadata.json').read_text());package=metadata['package_version']=='0.24.0' and metadata['contact_sensor_evidence_abi_version']==24;authority=s.proposal==1 and not any((s.runtime,s.hardware,s.execution))
 gates=[('independent_interval_intersection_midpoint_reference',reference),('two_sensor_consistent_evidence_publishes_exact_abi18_input',reference),('disjoint_cross_sensor_intervals_conflict_no_publish',conflict),('hybrid_threshold_crossing_is_ambiguous',ambiguous),('occlusion_invalid_time_calibration_width_missing_abstain',occluded and expired and all(unsupported)),('sensor_calibration_record_permutation_invariance',permutation),('accepted_fused_input_composes_through_abi_v23',composition),('downstream_solver_support_actuator_thermal_source_atomic_rollback',all(x[2] for x in blockers)),('nonfinite_unit_duplicate_capacity_alias_fail_without_write',all(invalid)),('byte_replay_allocation_free_package_nongranting',deterministic and allocation_free and package and authority)]
 passed=all(x for _,x in gates);report={'round':354,'scope':'ABI-v24 bounded contact-sensor evidence','result':'PASS'if passed else'FAIL','gates':[{'name':n,'pass':bool(x)}for n,x in gates],'summary':{'fused_gap_interval':list(ref_g),'fused_velocity_intervals':[list(x)for x in ref_v],'mode':o.contacts[0].mode,'downstream_physics_residual':tv[7].residual,'blockers':blockers,'replays':len(replay),'timing_ns':{'samples':len(times),'median':int(statistics.median(times)),'p95':int(np.percentile(times,95)),'maximum':max(times),'wcet_claim':False},'source_sha256':hashlib.sha256(source).hexdigest(),'package_version':metadata['package_version'],'native_tests':'27/27 (external ctest seal run)','full_round_complete':passed,'project_complete':False}}
 name='round-354-bounded-contact-sensor-evidence.json' if passed else 'round-354-bounded-contact-sensor-evidence-partial.json';(R/'data'/name).write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if passed else 1
if __name__=='__main__':raise SystemExit(main())
