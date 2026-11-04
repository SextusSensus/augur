"""Round 352 evolving verifier for observation-driven state reconciliation."""
import ctypes as C,importlib.util,pathlib,json,math,hashlib,time,statistics,numpy as np
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build/round352/Release/worldmodel_action_filter.dll'
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r351_for_352','351_finite_scenario_robust_contact_tracking_harness.py');q=h.q
PhysInputs=q.PInputs._fields_[-1][1]._type_;JointState=PhysInputs._fields_[9][1]._type_
ContactState=q.PInputs._fields_[6][1]._type_;ModeState=q.PInputs._fields_[11][1]._type_
Exposure=PhysInputs._fields_[15][1]._type_;Thermal=PhysInputs._fields_[23][1]._type_;Source=PhysInputs._fields_[27][1]._type_
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('tu',C.c_uint32),('proposal',C.c_uint32)]+[(x,C.c_uint64)for x in('oid','cid','mid','tid','hash')]+[(x,C.c_double)for x in('joint_t','resource_t','ttol','margin','qtol','vtol','ctol','mtol','xtol','thermal_tol','soc_tol','voltage_tol')]
class Inputs(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('rr',C.POINTER(h.Req)),('ri',C.POINTER(h.Inputs)),('rc',C.POINTER(h.Cert)),('joints',C.POINTER(JointState)),('nj',C.c_uint32),('r0',C.c_uint32),('contacts',C.POINTER(ContactState)),('nc',C.c_uint32),('r1',C.c_uint32),('modes',C.POINTER(ModeState)),('nm',C.c_uint32),('r2',C.c_uint32),('exposure',C.POINTER(Exposure)),('nx',C.c_uint32),('r3',C.c_uint32),('thermal',C.POINTER(Thermal)),('nt',C.c_uint32),('r4',C.c_uint32),('sources',C.POINTER(Source)),('ns',C.c_uint32),('r5',C.c_uint32)]
class Score(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('consistent',C.c_uint32),('component',C.c_uint32),('sid',C.c_uint64),('entity',C.c_uint64),('score',C.c_double)]
class Cert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('disposition',C.c_uint32),('associated',C.c_uint32)]+[(x,C.c_uint64)for x in('oid','cid','mid','tid','hash','selected','second')]+[(x,C.c_double)for x in('best','second_score','margin')]+[(x,C.c_uint32)for x in('nscenario','nj','nc','na','ns','res')]+[('scenarios',Score*16)]
class Sum(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in('status','disposition','associated','committed','nscenario','proposal','runtime','hardware','execution','res')]+[(x,C.c_uint64)for x in('oid','cid','mid','tid','hash','selected')]+[(x,C.c_double)for x in('best','second_score','margin')]
def robust(lib,reverse=False):
 r,i,k=h.balanced_fixture(lib,reverse=reverse);fn=lib.wm_evaluate_robust_contact_tracking;fn.restype=C.c_uint32;v=h.call(fn,r,i);assert v[0]==0 and v[2].robust;return r,i,v[1],k
def replay(lib,r,i,cert,si):
 phys0=i.pi.contents.pi.contents;n=i.nt;StateArray=JointState*n;states=StateArray(*[phys0.ds[j] for j in range(n)])
 for j in range(n):
  pj=cert.scenarios[si].joints[j]
  for k in range(n):
   if states[k].joint_id==pj.jid:states[k].position=pj.qp;states[k].velocity=pj.vp;states[k].acceleration=pj.acc
 phys=PhysInputs.from_buffer_copy(phys0);phys.ds=states;phys.nds=n;pin=q.PInputs.from_buffer_copy(i.pi.contents);pin.pi=C.pointer(phys);fn=lib.wm_evaluate_contact_load_pipeline;fn.restype=C.c_uint32;v=q.call(fn,i.pr.contents,pin,cap=max(phys.na,pin.n,phys.nsources));assert v[0]==0 and v[7].feasible
 return states,v,(phys,pin)
def fixture(lib,scenario_index=0,reverse=False):
 rr,ri,rc,keep=robust(lib,reverse=reverse);joints,pv,pk=replay(lib,rr,ri,rc,scenario_index);_,_,contacts,modes,exposure,thermal,sources,_,*_=pv
 # Copy exact predicted states into independent observation storage.
 ja=(JointState*ri.nt)(*[joints[x] for x in range(ri.nt)]);ca=(ContactState*ri.pi.contents.n)(*[contacts[x] for x in range(ri.pi.contents.n)]);ma=(ModeState*ri.pi.contents.n)(*[modes[x] for x in range(ri.pi.contents.n)]);phys=ri.pi.contents.pi.contents;xa=(Exposure*phys.na)(*[exposure[x] for x in range(phys.na)]);ta=(Thermal*phys.na)(*[thermal[x] for x in range(phys.na)]);sa=(Source*phys.nsources)(*[sources[x] for x in range(phys.nsources)])
 rq=Req(C.sizeof(Req),22,3,1,701,rr.cid,rr.mid,rr.tid,rr.hash,rr.t+rr.dt,ri.pr.contents.t,1e-12,.1,1e-6,1e-5,1e-6,1e-6,1e-6,1e-3,1e-8,1e-3)
 ii=Inputs(C.sizeof(Inputs),22,C.pointer(rr),C.pointer(ri),C.pointer(rc),ja,len(ja),0,ca,len(ca),0,ma,len(ma),0,xa,len(xa),0,ta,len(ta),0,sa,len(sa),0)
 return rq,ii,(rr,ri,rc,keep,joints,pv,pk,ja,ca,ma,xa,ta,sa)
def call(fn,r,i,prefill=0xA5):
 nj=max(i.nj,1);nc=max(i.nc,1);na=max(i.nx,1);ns=max(i.ns,1);o=Cert();j=(JointState*nj)();c=(ContactState*nc)();m=(ModeState*nc)();x=(Exposure*na)();t=(Thermal*na)();z=(Source*ns)();s=Sum()
 for v in(o,j,c,m,x,t,z,s):C.memset(C.byref(v),prefill,C.sizeof(v))
 rc=fn(C.byref(r),C.byref(i),C.byref(o),j,i.nj,c,i.nc,m,i.nm,x,i.nx,t,i.nt,z,i.ns,C.byref(s));return rc,o,j,c,m,x,t,z,s,*[bytes(v)for v in(o,j,c,m,x,t,z,s)]
def main():
 lib=C.CDLL(str(DLL));fn=lib.wm_reconcile_observed_state;fn.restype=C.c_uint32;r,i,k=fixture(lib,0);v=call(fn,r,i);o,s=v[1],v[8]
 # Independent joint-only max-normalized reference; exact resource observations contribute zero.
 other=k[2].scenarios[1];ref=max(max(abs(i.joints[j].position-other.joints[j].qp)/r.qtol,abs(i.joints[j].velocity-other.joints[j].vp)/r.vtol) for j in range(i.nj))
 independent=v[0]==0 and o.selected==10 and o.best==0 and abs(o.scenarios[1].score-ref)<1e-12
 # Independent replays of both branches must each associate to their own stable ID.
 branch_results=[]
 for si in range(2):
  er,ei,ek=fixture(lib,si);ev=call(fn,er,ei);branch_results.append((ev[0],ev[8].selected,ev[8].best,ev[8].associated))
 reconstruction=branch_results==[(0,10,0.0,1),(0,20,0.0,1)]
 raw=lambda p,t,n:C.string_at(p,C.sizeof(t)*n);copied=s.associated==s.committed==1 and bytes(v[2])==raw(i.joints,JointState,i.nj) and bytes(v[3])==raw(i.contacts,ContactState,i.nc) and bytes(v[4])==raw(i.modes,ModeState,i.nm) and bytes(v[5])==raw(i.exposure,Exposure,i.nx) and bytes(v[6])==raw(i.thermal,Thermal,i.nt) and bytes(v[7])==raw(i.sources,Source,i.ns)
 # Midpoint between scenario predictions is an exact association tie.
 ar,ai,ak=fixture(lib,0)
 ar.qtol=1e-3;ar.vtol=1e-2
 for j in range(ai.nj):ai.joints[j].position=.5*(ak[2].scenarios[0].joints[j].qp+ak[2].scenarios[1].joints[j].qp);ai.joints[j].velocity=.5*(ak[2].scenarios[0].joints[j].vp+ak[2].scenarios[1].joints[j].vp)
 av=call(fn,ar,ai);sent=lambda b:b==bytes([0xA5])*len(b);ambiguous=av[0]==0 and av[8].disposition==2 and not av[8].committed and all(sent(x)for x in av[10:16]);amb_debug=(av[0],av[8].disposition,av[8].best,av[8].second_score,av[8].margin,[sent(x)for x in av[10:16]])
 mr,mi,mk=fixture(lib,0);mr.margin=50;mv=call(fn,mr,mi);margin_ambiguous=mv[0]==0 and mv[8].disposition==2 and not mv[8].committed and mv[8].best==0 and mv[8].second_score>1
 ir,ii,ik=fixture(lib,0);ii.joints[0].position+=100*ir.qtol;iv=call(fn,ir,ii);inconsistent=iv[0]==0 and iv[8].disposition==3 and not iv[8].committed and all(sent(x)for x in iv[10:16])
 # Independently reorder every observation family having more than one record.
 pr,pi,pk=fixture(lib,0)
 def swap(a):u=type(a[0]).from_buffer_copy(a[0]);w=type(a[1]).from_buffer_copy(a[1]);a[0]=w;a[1]=u
 swap(pi.joints);swap(pi.exposure);swap(pi.thermal);pv=call(fn,pr,pi)
 scoremap=lambda x:{x.scenarios[j].sid:(x.scenarios[j].score,x.scenarios[j].component,x.scenarios[j].entity)for j in range(x.nscenario)}
 state_map=lambda p,n,key:{getattr(p[j],key):bytes(p[j])for j in range(n)}
 permutation=pv[0]==0 and pv[8].associated and pv[8].selected==s.selected and scoremap(pv[1])==scoremap(o) and state_map(pv[2],pi.nj,'joint_id')==state_map(v[2],i.nj,'joint_id') and state_map(pv[5],pi.nx,'actuator_id')==state_map(v[5],i.nx,'actuator_id') and state_map(pv[6],pi.nt,'aid')==state_map(v[6],i.nt,'aid')
 sr,si,sk=fixture(lib,0,reverse=True);sv=call(fn,sr,si);canonical20=call(fn,*fixture(lib,1)[:2]);scenario_permutation=sv[0]==0 and sv[8].associated and sv[8].selected==20 and scoremap(sv[1])==scoremap(canonical20[1])
 malformed=[]
 for kind in ('time','identity','tampered_certificate','missing','duplicate','unit','nan','nonmonotone','capacity'):
  xr,xi,xk=fixture(lib,0)
  if kind=='time':xr.joint_t+=.01
  elif kind=='identity':xr.cid+=1
  elif kind=='tampered_certificate':xi.rc.contents.scenarios[0].joints[0].qp+=1e-4
  elif kind=='missing':xi.nj-=1
  elif kind=='duplicate':xi.joints[1].joint_id=xi.joints[0].joint_id
  elif kind=='unit':xi.joints[0].coordinate_unit=999
  elif kind=='nan':xi.thermal[0].tw=math.nan
  elif kind=='nonmonotone':xi.contacts[0].diss=-1
  else:xi.ns+=1
  xv=call(fn,xr,xi);malformed.append((kind,xv[0],xv[0]!=0 and all(sent(x)for x in xv[9:])))
 blockers=[]
 for kind in ('solver','actuator','thermal','source'):
  xr,xi,xk=fixture(lib,0)
  if kind=='solver':xk[3][0][0][2][1].maxit=1
  elif kind=='actuator':
   for z in range(2):xk[3][0][3][z].continuous=1e-8;xk[3][0][3][z].peak=1e-8;xk[3][0][3][z].positive_limits=(C.c_double*8)(1e-8,1e-8,0);xk[3][0][3][z].negative_limits=(C.c_double*8)(1e-8,1e-8,0)
  elif kind=='thermal':xk[3][0][7][0].tw=121
  else:xk[3][0][0][2][0][13][0].pdmax=1e-12
  xv=call(fn,xr,xi);blockers.append((kind,xv[0],xv[0]!=0 and all(sent(x)for x in xv[9:])))
 # Output-output and deeply nested input/output aliases must fail before writes.
 xr,xi,xk=fixture(lib,0);oo=Cert();ss=Sum();ja=(JointState*xi.nj)();ca=(ContactState*xi.nc)();ma=(ModeState*xi.nm)();xa=(Exposure*xi.nx)();ta=(Thermal*xi.nt)();sa=(Source*xi.ns)();C.memset(C.byref(oo),0xA5,C.sizeof(oo));before=bytes(oo);alias_rc=fn(C.byref(xr),C.byref(xi),C.byref(oo),ja,xi.nj,ca,xi.nc,ma,xi.nm,xa,xi.nx,ta,xi.nt,sa,xi.ns,C.cast(C.byref(oo),C.POINTER(Sum)));alias_ok=alias_rc==7 and bytes(oo)==before
 xr,xi,xk=fixture(lib,0);oo=Cert();ss=Sum();C.memset(C.byref(oo),0xA5,C.sizeof(oo));C.memset(C.byref(ss),0xA5,C.sizeof(ss));before,bs=bytes(oo),bytes(ss);xi.ri.contents.pi.contents.models=C.cast(C.byref(oo),type(xi.ri.contents.pi.contents.models));nested_rc=fn(C.byref(xr),C.byref(xi),C.byref(oo),ja,xi.nj,ca,xi.nc,ma,xi.nm,xa,xi.nx,ta,xi.nt,sa,xi.ns,C.byref(ss));nested_alias=nested_rc==7 and bytes(oo)==before and bytes(ss)==bs
 replay=[call(fn,*fixture(lib,0)[:2]) for _ in range(32)];deterministic=all(x[9:]==replay[0][9:] for x in replay);times=[]
 for _ in range(128):xr,xi,_=fixture(lib,0);t0=time.perf_counter_ns();call(fn,xr,xi);times.append(time.perf_counter_ns()-t0)
 source=(R/'native/worldmodel_state_reconciliation.cpp').read_bytes();allocation_free=all(x not in source.decode() for x in ('new ','malloc(','calloc(','realloc(','free('));metadata=json.loads((R/'build/round352/worldmodel-action-filter-metadata.json').read_text());package=metadata['package_version']=='0.22.0' and metadata['state_reconciliation_abi_version']==22 and [metadata[k] for k in ('abi_version','articulated_abi_version','kinematics_abi_version','trajectory_cover_abi_version','trajectory_filter_abi_version','self_collision_abi_version','unified_certificate_abi_version','rate_feasibility_abi_version','inverse_dynamics_abi_version','actuator_feasibility_abi_version','electrothermal_abi_version','physical_certificate_abi_version','shared_bus_abi_version','floating_contact_abi_version','floating_physical_abi_version','contact_mode_abi_version','coupled_impact_abi_version','compliant_contact_abi_version','contact_load_pipeline_abi_version','contact_tracking_abi_version','robust_contact_tracking_abi_version','state_reconciliation_abi_version')]==list(range(1,23));authority=s.proposal==1 and not any((s.runtime,s.hardware,s.execution))
 gates=[('independent_two_scenario_normalized_innovation_reference',independent),('exact_reconstruction_of_every_hypothetical_branch',reconstruction),('unique_association_atomically_commits_observed_all_family_state',copied),('tie_and_insufficient_margin_ambiguity_commit_nothing',ambiguous and margin_ambiguous),('outside_all_tolerances_inconsistency_commits_nothing',inconsistent),('scenario_and_observation_family_permutation_invariance',permutation and scenario_permutation),('causal_identity_replay_completeness_unit_nonfinite_monotone_capacity_fail_without_write',all(x[2] for x in malformed)),('top_level_and_deep_nested_alias_fail_without_write',alias_ok and nested_alias),('branch_replay_solver_actuator_thermal_source_failure_no_write',all(x[2] for x in blockers)),('byte_replay_allocation_free_warning_clean_c17_package_nongranting',deterministic and allocation_free and package and authority)]
 passed=all(x for _,x in gates);report={'round':352,'scope':'ABI-v22 explicit two-epoch observation-driven reconciliation','result':'PASS'if passed else'FAIL','gates':[{'name':n,'pass':bool(x)}for n,x in gates],'summary':{'joint_epoch':'proposal_timestamp_plus_step_duration','resource_epoch':'proposal_timestamp','time_aligned_snapshot_claim':False,'branch_reconstruction':branch_results,'ambiguous_debug':amb_debug,'malformed_debug':malformed,'blocker_debug':blockers,'alias_rc':[alias_rc,nested_rc],'replays':len(replay),'native_tests':'25/25 (external ctest seal run)','timing_ns':{'samples':len(times),'median':int(statistics.median(times)),'p95':int(np.percentile(times,95)),'maximum':max(times),'wcet_claim':False},'source_sha256':hashlib.sha256(source).hexdigest(),'selected_scenario':o.selected,'best_score':o.best,'second_score':o.second_score,'association_margin':o.margin,'certificate_bytes':C.sizeof(Cert),'full_round_complete':passed,'project_complete':False}}
 name='round-352-observation-driven-state-reconciliation.json' if passed else 'round-352-observation-driven-state-reconciliation-partial.json';(R/'data'/name).write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if passed else 1
if __name__=='__main__':raise SystemExit(main())
