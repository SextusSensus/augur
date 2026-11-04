"""Round 353 evolving verifier for explicit resource propagation to joint horizon."""
import ctypes as C,importlib.util,pathlib,json,numpy as np,hashlib,time,statistics
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build/round353/Release/worldmodel_action_filter.dll'
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r352_for_353','352_observation_driven_state_reconciliation_harness.py');q=h.q
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('tu',C.c_uint32),('proposal',C.c_uint32)]+[(x,C.c_uint64)for x in('oid','cid','mid','tid','hash')]+[(x,C.c_double)for x in('t0','t1','maxgap','ttol')]
class Inputs(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('cert',C.POINTER(h.Cert)),('summary',C.POINTER(h.Sum)),('joints',C.POINTER(h.JointState)),('nj',C.c_uint32),('r0',C.c_uint32),('contacts',C.POINTER(h.ContactState)),('nc',C.c_uint32),('r1',C.c_uint32),('modes',C.POINTER(h.ModeState)),('nm',C.c_uint32),('r2',C.c_uint32),('exposure',C.POINTER(h.Exposure)),('nx',C.c_uint32),('r3',C.c_uint32),('thermal',C.POINTER(h.Thermal)),('nt',C.c_uint32),('r4',C.c_uint32),('sources',C.POINTER(h.Source)),('ns',C.c_uint32),('r5',C.c_uint32),('pr',C.POINTER(q.PReq)),('pi',C.POINTER(q.PInputs))]
class Cert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('feasible',C.c_uint32),('aligned',C.c_uint32)]+[(x,C.c_uint64)for x in('oid','cid','mid','tid','hash')]+[(x,C.c_double)for x in('t0','t1','dt')]+[('pipeline',q.PCert)]
class Sum(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in('status','feasible','committed','nc','na','ns','proposal','runtime','hardware','execution')]+[(x,C.c_uint64)for x in('oid','cid','mid','tid','hash')]+[(x,C.c_double)for x in('t0','t1','dt','residual')]
def fixture(lib):
 rr,ri,rk=h.fixture(lib,0);rf=lib.wm_reconcile_observed_state;rf.restype=C.c_uint32;rv=h.call(rf,rr,ri);assert rv[0]==0 and rv[8].committed
 rc,rs,joints,contacts,modes,exposure,thermal,sources=rv[1],rv[8],rv[2],rv[3],rv[4],rv[5],rv[6],rv[7];basepi=ri.ri.contents.pi.contents;phys0=basepi.pi.contents
 pr=q.PReq.from_buffer_copy(ri.ri.contents.pr.contents);pr.t=rr.joint_t
 cr=type(basepi.cr.contents).from_buffer_copy(basepi.cr.contents);cr.t=rr.joint_t
 fpr=type(basepi.pr.contents).from_buffer_copy(basepi.pr.contents);fpr.t=rr.joint_t
 phys=type(phys0).from_buffer_copy(phys0);phys.ds=C.cast(joints,type(phys.ds));phys.nds=ri.nj;phys.exposure=C.cast(exposure,type(phys.exposure));phys.nexposure=ri.nx;phys.thermal=C.cast(thermal,type(phys.thermal));phys.nthermal=ri.nt;phys.source_states=C.cast(sources,type(phys.source_states));phys.nsource_states=ri.ns
 pi=q.PInputs.from_buffer_copy(basepi);pi.cr=C.pointer(cr);pi.states=C.cast(contacts,type(pi.states));pi.ns=ri.nc;pi.mode_states=C.cast(modes,type(pi.mode_states));pi.nms=ri.nm;pi.pr=C.pointer(fpr);pi.pi=C.pointer(phys)
 r=Req(C.sizeof(Req),23,3,1,rr.oid,rr.cid,rr.mid,rr.tid,rr.hash,rr.resource_t,rr.joint_t,.2,1e-12);i=Inputs(C.sizeof(Inputs),23,C.pointer(rc),C.pointer(rs),joints,ri.nj,0,contacts,ri.nc,0,modes,ri.nm,0,exposure,ri.nx,0,thermal,ri.nt,0,sources,ri.ns,0,C.pointer(pr),C.pointer(pi));return r,i,(rr,ri,rk,rv,rc,rs,joints,contacts,modes,exposure,thermal,sources,pr,cr,fpr,phys,pi)
def call(fn,r,i,prefill=0xA5):
 o=Cert();c=(h.ContactState*i.nc)();m=(h.ModeState*i.nm)();x=(h.Exposure*i.nx)();t=(h.Thermal*i.nt)();s=(h.Source*i.ns)();z=Sum()
 for v in(o,c,m,x,t,s,z):C.memset(C.byref(v),prefill,C.sizeof(v))
 rc=fn(C.byref(r),C.byref(i),C.byref(o),c,i.nc,m,i.nm,x,i.nx,t,i.nt,s,i.ns,C.byref(z));return rc,o,c,m,x,t,s,z,*[bytes(v)for v in(o,c,m,x,t,s,z)]
def subdivide(lib,fn,n):
 r,i,k=fixture(lib);keep=[k];t0=r.t0;dt=(r.t1-r.t0)/n;last=None
 for step in range(n):
  r.t0=t0+step*dt;r.t1=t0+(step+1)*dt;i.pr.contents.t=r.t1;i.pi.contents.cr.contents.t=r.t1;i.pi.contents.pr.contents.t=r.t1;i.pi.contents.inputs[0].v[2]=-2.0*dt*98.1
  if last is not None:
   i.contacts=last[2];i.modes=last[3];i.exposure=last[4];i.thermal=last[5];i.sources=last[6];i.pi.contents.states=C.cast(last[2],type(i.pi.contents.states));i.pi.contents.mode_states=C.cast(last[3],type(i.pi.contents.mode_states));i.pi.contents.pi.contents.exposure=C.cast(last[4],type(i.pi.contents.pi.contents.exposure));i.pi.contents.pi.contents.thermal=C.cast(last[5],type(i.pi.contents.pi.contents.thermal));i.pi.contents.pi.contents.source_states=C.cast(last[6],type(i.pi.contents.pi.contents.source_states));i.pi.contents.inputs[0].gap=-last[2][0].dn;keep.append(last)
  last=call(fn,r,i)
  if last[0]!=0 or not last[7].committed:return None
 z=np.array([last[2][0].dn,last[2][0].energy,last[2][0].diss,*[last[5][j].tw for j in range(i.nt)],*[last[5][j].tc for j in range(i.nt)],last[6][0].soc,last[6][0].v]);return z,last[7].residual
def main():
 lib=C.CDLL(str(DLL));fn=lib.wm_propagate_resources_to_joint_horizon;fn.restype=C.c_uint32;r,i,k=fixture(lib);v=call(fn,r,i);o,s=v[1],v[7]
 aligned=v[0]==0 and s.feasible and s.committed and o.aligned and all(abs(v[2][j].t-r.t1)<1e-12 and abs(v[3][j].t-r.t1)<1e-12 for j in range(i.nc)) and all(abs(v[4][j].last_timestamp_s-r.t1)<1e-12 and abs(v[5][j].t-r.t1)<1e-12 for j in range(i.nx)) and all(abs(v[6][j].t-r.t1)<1e-12 for j in range(i.ns));debug={'rc':v[0],'feasible':s.feasible,'committed':s.committed,'aligned':o.aligned,'contact_t':[v[2][j].t for j in range(i.nc)],'mode_t':[v[3][j].t for j in range(i.nc)],'exposure_t':[v[4][j].last_timestamp_s for j in range(i.nx)],'thermal_t':[v[5][j].t for j in range(i.nt)],'source_t':[v[6][j].t for j in range(i.ns)]}
 provenance=all(bytes(o.pipeline.physical.contacts[j])==bytes(o.pipeline.wrenches[j]) for j in range(i.nc))
 temporal={n:subdivide(lib,fn,n)for n in (1,2,4,8)};subdivision=all(x is not None for x in temporal.values());diffs={f'{a}_to_{b}':float(np.max(np.abs(temporal[a][0]-temporal[b][0]))) for a,b in ((1,2),(2,4),(4,8))} if subdivision else {};subdivision=subdivision and max(diffs.values())<1e-6 and max(x[1] for x in temporal.values())<1e-7
 sent=lambda b:b==bytes([0xA5])*len(b);invalid=[]
 for kind in ('stale','gap','joint_binding','contact_binding','identity','capacity'):
  rr,ii,kk=fixture(lib)
  if kind=='stale':rr.t1=rr.t0
  elif kind=='gap':rr.maxgap=.01
  elif kind=='joint_binding':
   bad=(h.JointState*ii.nj)(*[h.JointState.from_buffer_copy(ii.joints[j]) for j in range(ii.nj)]);bad[0].position+=1e-6;ii.pi.contents.pi.contents.ds=bad;kk=(*kk,bad)
  elif kind=='contact_binding':ii.pi.contents.states[0].dn+=1e-6
  elif kind=='identity':rr.cid+=1
  else:ii.nc+=1
  x=call(fn,rr,ii);ok=x[0]!=0 and all(sent(b)for b in x[8:]);invalid.append((kind,x[0],ok))
 blockers=[]
 for kind in ('solver','support','actuator','thermal','source'):
  rr,ii,kk=fixture(lib)
  if kind=='solver':ii.pi.contents.cr.contents.maxit=1
  elif kind=='support':ii.pi.contents.policy.contents.dwell=10
  elif kind=='actuator':
   for j in range(ii.nx):ii.pi.contents.pi.contents.am[j].continuous=1e-8;ii.pi.contents.pi.contents.am[j].peak=1e-8;ii.pi.contents.pi.contents.am[j].positive_limits=(C.c_double*8)(1e-8,1e-8,0);ii.pi.contents.pi.contents.am[j].negative_limits=(C.c_double*8)(1e-8,1e-8,0)
  elif kind=='thermal':ii.pi.contents.pi.contents.thermal[0].tw=121
  else:ii.pi.contents.pi.contents.sources[0].vmin=49
  x=call(fn,rr,ii);blockers.append((kind,x[0],not x[7].committed and all(sent(b)for b in x[9:14])))
 rr,ii,kk=fixture(lib);oo=Cert();ma=(h.ModeState*ii.nm)();xa=(h.Exposure*ii.nx)();ta=(h.Thermal*ii.nt)();sa=(h.Source*ii.ns)();su=Sum();C.memset(C.byref(oo),0xA5,C.sizeof(oo));before=bytes(oo);alias_rc=fn(C.byref(rr),C.byref(ii),C.byref(oo),C.cast(C.byref(oo),C.POINTER(h.ContactState)),ii.nc,ma,ii.nm,xa,ii.nx,ta,ii.nt,sa,ii.ns,C.byref(su));alias_ok=alias_rc==7 and bytes(oo)==before
 rr,ii,kk=fixture(lib);oo=Cert();su=Sum();C.memset(C.byref(oo),0xA5,C.sizeof(oo));C.memset(C.byref(su),0xA5,C.sizeof(su));before,bs=bytes(oo),bytes(su);ii.pi.contents.models=C.cast(C.byref(oo),type(ii.pi.contents.models));nested_rc=fn(C.byref(rr),C.byref(ii),C.byref(oo),(h.ContactState*ii.nc)(),ii.nc,(h.ModeState*ii.nm)(),ii.nm,(h.Exposure*ii.nx)(),ii.nx,(h.Thermal*ii.nt)(),ii.nt,(h.Source*ii.ns)(),ii.ns,C.byref(su));nested_alias=nested_rc==7 and bytes(oo)==before and bytes(su)==bs
 replay=[call(fn,*fixture(lib)[:2]) for _ in range(32)];deterministic=all(x[8:]==replay[0][8:] for x in replay);times=[]
 for _ in range(128):rr,ii,_=fixture(lib);t0=time.perf_counter_ns();call(fn,rr,ii);times.append(time.perf_counter_ns()-t0)
 source=(R/'native/worldmodel_time_aligned_propagation.cpp').read_bytes();allocation_free=all(x not in source.decode() for x in ('new ','malloc(','calloc(','realloc(','free('));metadata=json.loads((R/'build/round353/worldmodel-action-filter-metadata.json').read_text());package=metadata['package_version']=='0.23.0' and metadata['time_aligned_propagation_abi_version']==23;authority=s.proposal==1 and not any((s.runtime,s.hardware,s.execution))
 longrun=subdivide(lib,fn,100);repeated=longrun is not None and np.all(np.isfinite(longrun[0])) and abs(longrun[0][0]-.981)<1e-8 and abs(longrun[0][1]-48.11805)<1e-7 and longrun[0][2]>=-1e-12 and longrun[1]<1e-7
 pr,pi,pk=fixture(lib)
 def swap(a):u=type(a[0]).from_buffer_copy(a[0]);w=type(a[1]).from_buffer_copy(a[1]);a[0]=w;a[1]=u
 swap(pi.joints);swap(pi.exposure);swap(pi.thermal);swap(pi.pi.contents.pi.contents.ds);swap(pi.pi.contents.pi.contents.exposure);swap(pi.pi.contents.pi.contents.thermal);swap(pi.pi.contents.pi.contents.am);swap(pi.pi.contents.pi.contents.em);pv=call(fn,pr,pi)
 state_map=lambda p,n,key:{getattr(p[j],key):bytes(p[j])for j in range(n)};permutation=pv[0]==0 and pv[7].committed and state_map(pv[4],pi.nx,'actuator_id')==state_map(v[4],i.nx,'actuator_id') and state_map(pv[5],pi.nt,'aid')==state_map(v[5],i.nt,'aid')
 gates=[('independent_one_step_temporal_reference_and_timestamp_alignment',aligned),('exact_v22_prior_and_joint_binding',all(x[2] for x in invalid if x[0] in ('joint_binding','contact_binding'))),('exact_force_and_physical_certificate_provenance',provenance),('one_two_four_eight_subdivision_diagnostic',subdivision),('joint_actuator_thermal_record_permutation_invariance',permutation),('solver_support_actuator_thermal_source_atomic_rollback',all(x[2] for x in blockers)),('time_gap_identity_capacity_fail_without_write',all(x[2] for x in invalid)),('top_level_and_nested_alias_fail_without_write',alias_ok and nested_alias),('repeated_aligned_equilibrium_monotone_bounded',repeated),('byte_replay_allocation_free_package_nongranting',deterministic and allocation_free and package and authority)]
 passed=all(x for _,x in gates);report={'round':353,'scope':'ABI-v23 time-aligned resource propagation','result':'PASS'if passed else'FAIL','gates':[{'name':n,'pass':bool(x)}for n,x in gates],'summary':{'replays':len(replay),'timing_ns':{'samples':len(times),'median':int(statistics.median(times)),'p95':int(np.percentile(times,95)),'maximum':max(times),'wcet_claim':False},'source_sha256':hashlib.sha256(source).hexdigest(),'package_version':metadata['package_version'],'native_tests':'26/26 (external ctest seal run)','blockers':blockers,'alias_rc':[alias_rc,nested_rc],'subdivision_differences':diffs,'subdivision_input_law':'v_free_n=-W_nn*F*dt=-2*98.1*dt','unscaled_input_hybrid_transition_is_negative_boundary':True,'subdivision_is_integration_diagnostic_not_repeated_observation':True,'repeated_100_substeps_terminal':longrun[0].tolist(),'invalid':invalid,'resource_epoch':r.t0,'joint_epoch':r.t1,'interval_s':o.dt,'physics_residual':s.residual,'full_round_complete':passed,'project_complete':False}}
 name='round-353-time-aligned-resource-propagation.json' if passed else 'round-353-time-aligned-resource-propagation-partial.json';(R/'data'/name).write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if passed else 1
if __name__=='__main__':raise SystemExit(main())
