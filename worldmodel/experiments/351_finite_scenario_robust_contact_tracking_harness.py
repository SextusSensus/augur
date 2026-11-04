"""Round 351 evolving verifier for finite-scenario robust contact tracking."""
import ctypes as C,importlib.util,pathlib,json,numpy as np,hashlib,time,statistics
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build/round351/Release/worldmodel_action_filter.dll'
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
m=load('r350_for_351','350_contact_aware_joint_tracking_harness.py');q=m.q
class Scenario(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('sid',C.c_uint64),('jids',C.POINTER(C.c_uint64)),('d',C.POINTER(C.c_double)),('n',C.c_uint32),('au',C.c_uint32),('r0',C.c_uint32),('r1',C.c_uint32)]
class Req(C.Structure):_fields_=m.Req._fields_
class Inputs(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('pr',C.POINTER(q.PReq)),('pi',C.POINTER(q.PInputs)),('targets',C.POINTER(m.Target)),('nt',C.c_uint32),('r0',C.c_uint32),('scenarios',C.POINTER(Scenario)),('ns',C.c_uint32),('r1',C.c_uint32)]
class SR(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('tracking',C.c_uint32),('physical',C.c_uint32),('sid',C.c_uint64)]+[(x,C.c_double)for x in('v0','v1','cres','amax','vmax','effort')]+[('joints',m.Joint*32),('pipeline',q.PCert)]
class Cert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('robust',C.c_uint32),('n',C.c_uint32),('cid',C.c_uint64),('mid',C.c_uint64),('tid',C.c_uint64),('hash',C.c_uint64),('limit',C.c_uint64),('cres',C.c_double),('amax',C.c_double),('vmax',C.c_double),('scenarios',SR*16)]
class Sum(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in('status','robust','n','feasible','committed','proposal','runtime','hardware','execution','res')]+[(x,C.c_uint64)for x in('cid','mid','tid','hash','limit')]+[(x,C.c_double)for x in('cres','amax','vmax')]
def fixture(lib,dist=(-.001,.001),ids=(10,20)):
 tr,ti,k=m.fixture(lib);jarrays=[];darrays=[];ss=[]
 for sid,d in zip(ids,dist):ja=(C.c_uint64*1)(21);da=(C.c_double*1)(d);jarrays.append(ja);darrays.append(da);ss.append(Scenario(C.sizeof(Scenario),21,sid,ja,da,1,12,0,0))
 sa=(Scenario*len(ss))(*ss);r=Req(C.sizeof(Req),21,3,1,17,23,29,31,.1,.1,.9,1e-12);i=Inputs(C.sizeof(Inputs),21,ti.pr,ti.pi,ti.targets,ti.n,0,sa,len(ss),0);return r,i,(k,jarrays,darrays,sa)
def balanced_fixture(lib,reverse=False):
 tr,ti,k=m.two_joint_fixture(lib,reverse=reverse);jarrays=[];darrays=[];ss=[];spec=[(10,(.001,-.002)),(20,(-.001,.002))]
 if reverse:spec=list(reversed(spec))
 for sid,ds in spec:ja=(C.c_uint64*2)(21,22);da=(C.c_double*2)(*ds);jarrays.append(ja);darrays.append(da);ss.append(Scenario(C.sizeof(Scenario),21,sid,ja,da,2,12,0,0))
 sa=(Scenario*2)(*ss);r=Req(C.sizeof(Req),21,3,1,17,23,29,31,.1,.1,.9,1e-12);i=Inputs(C.sizeof(Inputs),21,ti.pr,ti.pi,ti.targets,ti.n,0,sa,2,0);return r,i,(k,jarrays,darrays,sa)
def call(fn,r,i,prefill=0xA5):
 o=Cert();s=Sum();C.memset(C.byref(o),prefill,C.sizeof(o));C.memset(C.byref(s),prefill,C.sizeof(s));rc=fn(C.byref(r),C.byref(i),C.byref(o),C.byref(s));return rc,o,s,bytes(o),bytes(s)
def main():
 lib=C.CDLL(str(DLL));fn=lib.wm_evaluate_robust_contact_tracking;fn.restype=C.c_uint32;r,i,k=fixture(lib);z,o,s,*_=call(fn,r,i)
 vals=[]
 for d in(-.001,.001):
  ep=.001;ev=-.001;a=4*ep+4*ev+d;qp=.001+.005*a;vp=.01+.1*a;v0=.5*(4*ep*ep+ev*ev);v1=.5*(4*(.001-qp)**2+(.009-vp)**2);vals.append((a,v0,v1,v1-.9*v0-1e-12))
 scalar=z==0 and all(abs(o.scenarios[j].joints[0].acc-vals[j][0])<1e-12 and abs(o.scenarios[j].v1-vals[j][2])<1e-12 and abs(o.scenarios[j].cres-vals[j][3])<1e-12 for j in range(2))
 one_joint_contrast=z==0 and all(o.scenarios[j].tracking and not o.scenarios[j].physical for j in range(o.n))and not s.robust
 br,bi,bk=balanced_fixture(lib);bv=call(fn,br,bi);bo,bs=bv[1],bv[2];bm={bo.scenarios[j].sid:bo.scenarios[j]for j in range(bo.n)};balanced=bv[0]==0 and bs.robust and bs.feasible==2 and all(bm[z].tracking and bm[z].physical and bm[z].pipeline.physical.cs.residual<1e-7 for z in bm)and abs(bm[10].joints[1].effort+bm[20].joints[1].effort)<1e-15 and abs(abs(bm[10].joints[1].effort)-1e-4)<1e-12
 def scenario_force_provenance(sr):
  p=sr.pipeline
  for c in range(bi.pi.contents.n):
   direct=np.array(p.contacts[c].force[:]);derived=np.array(p.wrenches[c].contact[:3]);prescribed=np.array(p.physical.contacts[c].local[:3])
   if p.contacts[c].cid!=p.wrenches[c].cid or p.wrenches[c].cid!=p.physical.contacts[c].contact_id or not(np.array_equal(direct,derived)and np.array_equal(derived,prescribed)):return False
  return True
 provenance=all(scenario_force_provenance(bm[z]) for z in bm)
 xr,xi,xk=balanced_fixture(lib,reverse=True);xv=call(fn,xr,xi);xo,xs=xv[1],xv[2];sig=lambda c:{c.scenarios[j].sid:{c.scenarios[j].joints[k].jid:np.array([c.scenarios[j].joints[k].acc,c.scenarios[j].joints[k].qp,c.scenarios[j].joints[k].vp,c.scenarios[j].joints[k].effort])for k in range(2)}for j in range(c.n)};am,bm2=sig(bo),sig(xo);permutation=xv[0]==0 and xs.robust and am.keys()==bm2.keys()and all(am[z].keys()==bm2[z].keys()and max(np.max(np.abs(am[z][j]-bm2[z][j]))for j in am[z])<1e-12 for z in am)and bs.limit==xs.limit
 # Equal contraction residuals must choose the smaller stable scenario ID regardless of record order.
 tr,ti,tk=fixture(lib,dist=(0,0),ids=(30,10));tv=call(fn,tr,ti);tie=tv[0]==0 and tv[2].limit==10
 blockers=[]
 for domain in('contraction','acceleration','solver','actuator','thermal','source'):
  rr,ii,kk=balanced_fixture(lib)
  if domain=='contraction':rr.rho=0
  elif domain=='acceleration':ii.targets[0].amax=1e-6
  elif domain=='solver':kk[0][0][2][1].maxit=1
  elif domain=='actuator':
   for z in range(2):kk[0][3][z].continuous=1e-8;kk[0][3][z].peak=1e-8;kk[0][3][z].positive_limits=(C.c_double*8)(1e-8,1e-8,0);kk[0][3][z].negative_limits=(C.c_double*8)(1e-8,1e-8,0)
  elif domain=='thermal':kk[0][7][0].tw=121
  else:kk[0][0][2][0][13][0].pdmax=1e-12
  vv=call(fn,rr,ii);blockers.append(vv[0]==0 and not vv[2].robust and vv[2].committed==0)
 sent=lambda x:x==bytes([0xA5])*len(x);invalid=[];invalid_details=[]
 for kind in('duplicate_scenario','duplicate_scenario_joint','bad_unit','nan','bad_joint','zero_count','over_capacity','zero_dt','bad_state_abi','nonfinite_state','inactive_body'):
  rr,ii,kk=fixture(lib)
  if kind=='duplicate_scenario':ii.scenarios[1].sid=ii.scenarios[0].sid
  elif kind=='duplicate_scenario_joint':
   rr,ii,kk=balanced_fixture(lib);ii.scenarios[0].jids[1]=ii.scenarios[0].jids[0]
  elif kind=='bad_unit':ii.scenarios[0].au=999
  elif kind=='nan':ii.scenarios[0].d[0]=float('nan')
  elif kind=='bad_joint':ii.scenarios[0].jids[0]=999
  elif kind=='zero_count':ii.ns=0
  elif kind=='over_capacity':ii.ns=17
  elif kind=='zero_dt':rr.dt=0
  elif kind=='bad_state_abi':ii.pi.contents.pi.contents.ds[0].abi_version=999
  elif kind=='nonfinite_state':ii.pi.contents.pi.contents.ds[0].position=float('nan')
  else:ii.pi.contents.pi.contents.bodies[0].joint_type=0
  vv=call(fn,rr,ii);ok=vv[0]!=0 and sent(vv[3])and sent(vv[4]);invalid.append(ok);invalid_details.append((kind,vv[0],ok))
 ar,ai,ak=fixture(lib);ao=Cert();C.memset(C.byref(ao),0xA5,C.sizeof(ao));before=bytes(ao);alias_rc=fn(C.byref(ar),C.byref(ai),C.byref(ao),C.cast(C.byref(ao),C.POINTER(Sum)));alias_ok=alias_rc==7 and bytes(ao)==before
 # A nested ABI-v19 input must be protected even when tracking would reject before ABI-v19 is called.
 nr,ni,nk=fixture(lib);no=Cert();ns=Sum();C.memset(C.byref(no),0xA5,C.sizeof(no));C.memset(C.byref(ns),0xA5,C.sizeof(ns));nbefore,nbs=bytes(no),bytes(ns);ni.targets[0].amax=1e-9;ni.pi.contents.models=C.cast(C.byref(no),type(ni.pi.contents.models));nested_rc=fn(C.byref(nr),C.byref(ni),C.byref(no),C.byref(ns));nested_alias_ok=nested_rc==7 and bytes(no)==nbefore and bytes(ns)==nbs
 # Replay includes complete certificates and summaries; timing is characterization, not a WCET claim.
 replay=[call(fn,*balanced_fixture(lib)[:2]) for _ in range(32)];byte_replay=all(v[0]==0 and v[3]==replay[0][3] and v[4]==replay[0][4] for v in replay);samples=[]
 for _ in range(128):
  rr,ii,_=balanced_fixture(lib);t0=time.perf_counter_ns();call(fn,rr,ii);samples.append(time.perf_counter_ns()-t0)
 source=(R/'native/worldmodel_robust_contact_tracking.cpp').read_bytes();source_text=source.decode();allocation_free=all(x not in source_text for x in ('new ','malloc(','calloc(','realloc(','free('))
 metadata=json.loads((R/'build/round351/worldmodel-action-filter-metadata.json').read_text());package=metadata['package_version']=='0.21.0' and [metadata[k] for k in ('abi_version','articulated_abi_version','kinematics_abi_version','trajectory_cover_abi_version','trajectory_filter_abi_version','self_collision_abi_version','unified_certificate_abi_version','rate_feasibility_abi_version','inverse_dynamics_abi_version','actuator_feasibility_abi_version','electrothermal_abi_version','physical_certificate_abi_version','shared_bus_abi_version','floating_contact_abi_version','floating_physical_abi_version','contact_mode_abi_version','coupled_impact_abi_version','compliant_contact_abi_version','contact_load_pipeline_abi_version','contact_tracking_abi_version','robust_contact_tracking_abi_version')]==list(range(1,22)) and metadata['proposal_only'] and not metadata['hardware_approved'] and not metadata['execution_authorized']
 authority=not any((bs.runtime,bs.hardware,bs.execution,bs.committed)) and bs.proposal==1
 gates=[('independent_scalar_two_sided_disturbance_reference',scalar),('nominal_pass_worst_scenario_physical_fail_contrast',one_joint_contrast),('exact_contact_force_provenance_in_every_scenario',provenance),('balanced_two_joint_disturbances_all_scenarios_feasible',balanced),('scenario_joint_actuator_record_permutation_invariance',permutation),('deterministic_worst_case_tie_breaks_by_smallest_scenario_id',tie),('contraction_acceleration_solver_actuator_thermal_source_blockers',all(blockers)),('invalid_identity_count_unit_time_nonfinite_capacity_alias_fail_without_write',all(invalid)and alias_ok and nested_alias_ok),('no_scenario_state_commits',s.committed==bs.committed==xs.committed==tv[2].committed==0),('byte_deterministic_replay_allocation_free_package_nongranting',byte_replay and allocation_free and package and authority)]
 report={'round':351,'scope':'finite caller-declared additive joint-acceleration scenarios','result':'PASS'if all(v for _,v in gates)else'FAIL','gates':[{'name':n,'pass':bool(v)}for n,v in gates],'summary':{'invalid_contract_cases':invalid_details,'top_level_alias_rc':alias_rc,'nested_alias_rc':nested_rc,'replays':len(replay),'timing_ns':{'samples':len(samples),'median':int(statistics.median(samples)),'p95':int(np.percentile(samples,95)),'maximum':max(samples),'wcet_claim':False},'source_sha256':hashlib.sha256(source).hexdigest(),'allocation_free_source_scan':allocation_free,'package_version':metadata['package_version'],'scenarios':[{'id':o.scenarios[j].sid,'tracking':o.scenarios[j].tracking,'physical':o.scenarios[j].physical,'acceleration':o.scenarios[j].joints[0].acc,'contraction_residual':o.scenarios[j].cres,'physical_balance_residual':o.scenarios[j].pipeline.physical.cs.residual}for j in range(2)],'balanced_scenarios':[{'id':bm[j].sid,'physical_balance_residual':bm[j].pipeline.physical.cs.residual,'joint_22_effort_nm':bm[j].joints[1].effort}for j in sorted(bm)],'limiting_scenario':s.limit,'certificate_bytes':C.sizeof(Cert),'full_round_complete':all(v for _,v in gates),'project_complete':False}}
 evidence_name='round-351-finite-scenario-robust-contact-tracking.json' if report['result']=='PASS' else 'round-351-finite-scenario-robust-contact-tracking-partial.json'
 (R/'data'/evidence_name).write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if all(v for _,v in gates)else 1
if __name__=='__main__':raise SystemExit(main())
