"""Round 350 evolving verifier for native contact-aware joint tracking."""
import ctypes as C,importlib.util,pathlib,json,numpy as np,hashlib,time,statistics,copy
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build/round350/Release/worldmodel_action_filter.dll'
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
q=load('r349_for_350','349_closed_loop_contact_load_pipeline_harness.py');h=q.h;c18=q.c18
class Target(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('jid',C.c_uint64)]+[(z,C.c_double)for z in('q','v','a','kp','kd','amax','vmax')]+[(z,C.c_uint32)for z in('cu','tu','r0','r1')]
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('tu',C.c_uint32),('proposal',C.c_uint32),('cid',C.c_uint64),('mid',C.c_uint64),('tid',C.c_uint64),('hash',C.c_uint64)]+[(z,C.c_double)for z in('t','dt','rho','tol')]
class Inputs(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('pr',C.POINTER(q.PReq)),('pi',C.POINTER(q.PInputs)),('targets',C.POINTER(Target)),('n',C.c_uint32),('res',C.c_uint32)]
class Joint(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('jid',C.c_uint64)]+[(z,C.c_double)for z in('ep','ev','acc','qp','vp','v0','v1','effort','motor','ar','vr')]+[(z,C.c_uint32)for z in('cu','tracking','physical','res')]
class Cert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('feasible',C.c_uint32),('block',C.c_uint32),('cid',C.c_uint64),('mid',C.c_uint64),('tid',C.c_uint64),('hash',C.c_uint64),('joints',Joint*32),('v0',C.c_double),('v1',C.c_double),('cres',C.c_double),('pipeline',q.PCert)]
class Sum(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(z,C.c_uint32)for z in('status','feasible','block','n','tracking','physical','committed','proposal','runtime','hardware','execution','res')]+[(z,C.c_uint64)for z in('cid','mid','tid','hash')]+[(z,C.c_double)for z in('v0','v1','cres','amax','vmax')]
def fixture(lib,target=(.001,.009,0),rho=.9,velocity=.01):
 pr,pi,keep=q.fixture(lib);state=pi.pi.contents.ds[0];state.velocity=velocity;tar=Target(C.sizeof(Target),20,state.joint_id,*target,4,4,10,10,state.coordinate_unit,3,0,0);ta=(Target*1)(tar);r=Req(C.sizeof(Req),20,3,1,17,23,29,31,.1,.1,rho,1e-12);i=Inputs(C.sizeof(Inputs),20,C.pointer(pr),C.pointer(pi),ta,1,0);return r,i,(pr,pi,keep,ta)
def supported_acceleration_fixture(lib):
 r,i,k=fixture(lib,target=(.01,.01,0),rho=.9,velocity=0);pr,pi,keep,ta=k;pi.pi.contents.bodies[0].joint_axis_body=(C.c_double*6)(0,1,0,0,0,0);keep[0][2][0].p=(C.c_double*3)(.008/98.1,0,0);return r,i,k
def two_joint_fixture(lib,reverse=False):
 r,i,k=fixture(lib);pr,pi,keep,_=k;p=pi.pi.contents;b0=copy.deepcopy(p.bodies[0]);b1=copy.deepcopy(b0);b1.body_id=12;b1.parent_body_id=11;b1.joint_id=22;b1.body_frame=102;b1.body_to_parent_home=(C.c_double*16)(1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1);ba=(h.d.Body*2)(b0,b1);s0=copy.deepcopy(p.ds[0]);s0.velocity=.01;s1=copy.deepcopy(s0);s1.joint_id=22;s1.velocity=.02;states=[s0,s1]
 a0=copy.deepcopy(p.am[0]);a1=copy.deepcopy(a0);a1.actuator_id=2;a1.joint_id=22;acts=[a0,a1];x0=copy.deepcopy(p.exposure[0]);x1=copy.deepcopy(x0);x1.actuator_id=2;ex=[x0,x1];e0=copy.deepcopy(p.em[0]);e1=copy.deepcopy(e0);e1.aid=2;ems=[e0,e1];u0=copy.deepcopy(p.ambient[0]);u1=copy.deepcopy(u0);u1.aid=2;amb=[u0,u1];t0=copy.deepcopy(p.thermal[0]);t1=copy.deepcopy(t0);t1.aid=2;therm=[t0,t1]
 ts=[Target(C.sizeof(Target),20,21,.001,.009,0,4,4,10,10,2,3,0,0),Target(C.sizeof(Target),20,22,.002,.018,0,4,4,10,10,2,3,0,0)];order=[1,0]if reverse else[0,1];sa=(h.d.State*2)(*[states[z]for z in order]);ama=(h.a.Model*2)(*[acts[z]for z in order]);exa=(h.a.State*2)(*[ex[z]for z in order]);ema=(h.e.M*2)(*[ems[z]for z in order]);aa=(h.e.In*2)(*[amb[z]for z in order]);tha=(h.e.State*2)(*[therm[z]for z in order]);ta=(Target*2)(*[ts[z]for z in order]);p.bodies=ba;p.nb=2;p.ds=sa;p.nds=2;p.am=ama;p.na=2;p.exposure=exa;p.nexposure=2;p.em=ema;p.nem=2;p.ambient=aa;p.nambient=2;p.thermal=tha;p.nthermal=2;i.targets=ta;i.n=2;return r,i,(k,ba,sa,ama,exa,ema,aa,tha,ta)
def rotated_tracking_fixture(lib):
 pr,pi,keep,Q,shift=q.rotated_fixture(lib);state=pi.pi.contents.ds[0];state.velocity=.01;tar=Target(C.sizeof(Target),20,state.joint_id,.001,.009,0,4,4,10,10,state.coordinate_unit,3,0,0);ta=(Target*1)(tar);r=Req(C.sizeof(Req),20,3,1,17,23,29,31,.1,.1,.9,1e-12);i=Inputs(C.sizeof(Inputs),20,C.pointer(pr),C.pointer(pi),ta,1,0);return r,i,(pr,pi,keep,ta,Q,shift)
def call(fn,r,i,prefill=0xA5):
 jcap=max(i.n,1);ccap=max(i.pi.contents.n,1);acap=max(i.pi.contents.pi.contents.na,1);scap=max(i.pi.contents.pi.contents.nsources,1);o=Cert();nj=(h.d.State*jcap)();nc=(c18.S*ccap)();nm=(q.ModeState*ccap)();nx=(h.a.State*acap)();nt=(h.e.State*acap)();ns=(h.b.State*scap)();s=Sum()
 for z in(o,nj,nc,nm,nx,nt,ns,s):C.memset(C.byref(z),prefill,C.sizeof(z))
 rc=fn(C.byref(r),C.byref(i),C.byref(o),nj,jcap,nc,ccap,nm,ccap,nx,acap,nt,acap,ns,scap,C.byref(s));return rc,o,nj,nc,nm,nx,nt,ns,s,*[bytes(z)for z in(o,nj,nc,nm,nx,nt,ns,s)]
def main():
 lib=C.CDLL(str(DLL));fn=lib.wm_evaluate_contact_tracking;fn.restype=C.c_uint32
 r,i,k=fixture(lib);z,o,nj,nc,nm,nx,nt,ns,s,*_=call(fn,r,i);ep=.001;ev=-.001;a=4*ep+4*ev;qp=.1*.01+.5*.1*.1*a;vp=.01+.1*a;v0=.5*(4*ep*ep+ev*ev);v1=.5*(4*(ep-qp)**2+(.009-vp)**2)
 scalar=z==0 and s.feasible and s.tracking and s.physical and s.committed and max(abs(o.joints[0].acc-a),abs(o.joints[0].qp-qp),abs(o.joints[0].vp-vp),abs(o.v0-v0),abs(o.v1-v1))<1e-12 and abs(nj[0].position-qp)<1e-12 and abs(nj[0].velocity-vp)<1e-12
 pw=o.pipeline.physical.contacts[0];dw=o.pipeline.wrenches[0];provenance=abs(o.pipeline.contacts[0].force[2]-98.1)<1e-7 and pw.contact_id==dw.cid and pw.body_id==dw.bid and np.max(np.abs(np.array(pw.local)-np.array(dw.contact)))<1e-12 and np.max(np.abs(np.array(pw.world)-np.array(dw.world)))<1e-12 and o.joints[0].effort==o.pipeline.physical.dyn[0].required_effort
 er,ei,ek=fixture(lib,target=(0,0,0),rho=1,velocity=0);eq=call(fn,er,ei);ez,eo,es=eq[0],eq[1],eq[8];equilibrium=ez==0 and es.feasible and eo.v0==eo.v1==0 and eo.joints[0].acc==0
 sent=lambda b:b==bytes([0xA5])*len(b)
 tr,ti,tk=fixture(lib,rho=0);tv=call(fn,tr,ti);tracking_block=tv[0]==0 and tv[8].block==1 and tv[8].tracking==0 and all(sent(x)for x in tv[10:16])
 sr,si,sk=fixture(lib);sk[3][0].amax=1e-20;sv=call(fn,sr,si);saturation_block=sv[0]==0 and sv[8].block==1 and sv[8].amax>1 and not sv[8].committed and all(sent(x)for x in sv[10:16])
 pr,pi,pk=fixture(lib,target=(.01,.01,0),rho=.9,velocity=0);pv=call(fn,pr,pi);physical_block=pv[0]==0 and pv[8].block==2 and pv[8].tracking==1 and pv[8].physical==0 and all(sent(x)for x in pv[10:16])
 lr,li,lk=fixture(lib);lk[2][1].maxit=1;lv=call(fn,lr,li);solver_block=lv[0]==0 and lv[8].block==2 and not lv[8].physical and not lv[8].committed and all(sent(x)for x in lv[10:16])
 nr,ni,nk=supported_acceleration_fixture(lib);nv=call(fn,nr,ni);no,nsu=nv[1],nv[8];nonzero=nv[0]==0 and nsu.feasible and nsu.committed and abs(no.joints[0].acc-.08)<1e-12 and abs(no.joints[0].effort-.016)<1e-7 and no.pipeline.physical.cs.residual<1e-7
 resource_blocks=[]
 for domain in('actuator','thermal','source'):
  br,bi,bk=supported_acceleration_fixture(lib)
  if domain=='actuator':bk[2][0][7][0].continuous=.001;bk[2][0][7][0].peak=.002;bk[2][0][7][0].positive_limits=(C.c_double*8)(.002,.002,0);bk[2][0][7][0].negative_limits=(C.c_double*8)(.002,.002,0)
  elif domain=='thermal':bk[2][0][12][0].tw=121
  else:bk[2][0][13][0].pdmax=.00001
  bv=call(fn,br,bi);resource_blocks.append(bv[0]==0 and bv[8].block==2 and bv[8].tracking and not bv[8].physical and not bv[8].committed and all(sent(x)for x in bv[10:16]))
 rr,ri,rk=supported_acceleration_fixture(lib);rpr,rpi,rkeep,rta=rk;roll=[];owned=[]
 for step in range(9):
  st=rpi.pi.contents.ds[0];aa=rta[0].a+rta[0].kp*(rta[0].q-st.position)+rta[0].kd*(rta[0].v-st.velocity);rkeep[0][2][0].p=(C.c_double*3)(.1*aa/98.1,0,0);tm=(step+1)*.1;rr.t=rpr.t=rkeep[1].t=rkeep[10].t=tm;rkeep[3][0].gap=-rpi.states[0].dn;rkeep[3][0].v=(C.c_double*3)(0,0,-19.62);vv=call(fn,rr,ri);roll.append((vv[8].feasible,vv[8].committed,vv[1].v0,vv[1].v1,vv[8].block,vv[1].pipeline.physical.cs.residual))
  if not vv[8].feasible:break
  jj,cc,mm,xx,tt,bb=vv[2:8];owned.append((jj,cc,mm,xx,tt,bb));rpi.pi.contents.ds=jj;rpi.states=cc;rpi.mode_states=mm;rpi.pi.contents.exposure=xx;rpi.pi.contents.thermal=tt;rpi.pi.contents.source_states=bb
 finite_horizon=len(roll)==9 and all(a==b==1 and v1<v0 and residual<1e-7 for a,b,v0,v1,block,residual in roll[:8]) and roll[8][0]==roll[8][1]==0 and roll[8][4]==1
 mr,mi,mk=two_joint_fixture(lib);mv=call(fn,mr,mi);xr,xi,xk=two_joint_fixture(lib,reverse=True);xv=call(fn,xr,xi);cm=lambda v:{v[1].joints[j].jid:np.array([v[1].joints[j].acc,v[1].joints[j].qp,v[1].joints[j].vp,v[1].joints[j].effort,v[1].joints[j].motor])for j in range(2)};sm=lambda v:{v[2][j].joint_id:np.array([v[2][j].position,v[2][j].velocity,v[2][j].acceleration])for j in range(2)};ma,mb,sa,sb=cm(mv),cm(xv),sm(mv),sm(xv);multi_permutation=mv[0]==xv[0]==0 and mv[8].feasible and xv[8].feasible and ma.keys()==mb.keys()and max(np.max(np.abs(ma[z]-mb[z]))for z in ma)<1e-12 and max(np.max(np.abs(sa[z]-sb[z]))for z in sa)<1e-12 and abs(mv[1].v0-xv[1].v0)<1e-15 and abs(mv[1].v1-xv[1].v1)<1e-15
 qr,qi,qk=rotated_tracking_fixture(lib);qv=call(fn,qr,qi);qo,qsu=qv[1],qv[8];frame_covariance=qv[0]==0 and qsu.feasible and max(abs(qo.joints[0].acc-o.joints[0].acc),abs(qo.joints[0].qp-o.joints[0].qp),abs(qo.joints[0].vp-o.joints[0].vp),abs(qo.v0-o.v0),abs(qo.v1-o.v1))<1e-12 and np.max(np.abs(np.array(qo.pipeline.external[0].wrench_body)-np.array(o.pipeline.external[0].wrench_body)))<1e-8
 invalid=[]
 for mutate in('bad_unit','nan_target','bad_identity','zero_dt','capacity'):
  ir,ii,ik=fixture(lib)
  if mutate=='bad_unit':ik[3][0].cu=999
  elif mutate=='nan_target':ik[3][0].q=float('nan')
  elif mutate=='bad_identity':ik[3][0].jid=999
  elif mutate=='zero_dt':ir.dt=0
  iv=call(fn,ir,ii)if mutate!='capacity'else None
  if mutate=='capacity':
   oo=Cert();jj=(h.d.State*1)();cc=(c18.S*1)();mm=(q.ModeState*1)();xx=(h.a.State*1)();tt=(h.e.State*1)();ss=(h.b.State*1)();uu=Sum()
   for y in(oo,jj,cc,mm,xx,tt,ss,uu):C.memset(C.byref(y),0xA5,C.sizeof(y))
   rc=fn(C.byref(ir),C.byref(ii),C.byref(oo),jj,0,cc,1,mm,1,xx,1,tt,1,ss,1,C.byref(uu));raw=[bytes(y)for y in(oo,jj,cc,mm,xx,tt,ss,uu)];invalid.append(rc!=0 and all(sent(x)for x in raw))
  else:invalid.append(iv[0]!=0 and all(sent(x)for x in iv[9:17]))
 ar,ai,ak=fixture(lib);ao=Cert();cc=(c18.S*1)();mm=(q.ModeState*1)();xx=(h.a.State*1)();tt=(h.e.State*1)();bb=(h.b.State*1)();uu=Sum();C.memset(C.byref(ao),0xA5,C.sizeof(ao));before=bytes(ao);alias_rc=fn(C.byref(ar),C.byref(ai),C.byref(ao),C.cast(C.byref(ao),C.POINTER(h.d.State)),1,cc,1,mm,1,xx,1,tt,1,bb,1,C.byref(uu));alias_ok=alias_rc==7 and bytes(ao)==before
 reps=[];times=[]
 for _ in range(100):t0=time.perf_counter_ns();v=call(fn,r,i,prefill=0);times.append(time.perf_counter_ns()-t0);reps.append((v[0],)+tuple(v[9:17]))
 deterministic=all(x==reps[0]for x in reps);src=(R/'native/worldmodel_contact_tracking.cpp').read_bytes();alloc=all(x not in src for x in(b'new ',b'malloc(',b'vector<'))
 gates=[('independent_scalar_computed_acceleration_kinematics_lyapunov',scalar),('two_joint_identity_join_and_record_permutation_invariance',multi_permutation),('global_se3_covariance_preserves_joint_tracking_decision',frame_covariance),('unchanged_v18_v14_v9_v15_v19_force_and_effort_provenance',provenance),('zero_error_equilibrium_nonincrease',equilibrium),('contact_moment_balances_nonzero_acceleration_and_effort',nonzero),('eight_step_physically_balanced_contraction_then_loss_detection',finite_horizon),('acceleration_saturation_blocks_without_state',saturation_block),('contraction_failure_publishes_but_commits_no_state',tracking_block),('compliant_solver_exhaustion_rolls_back_every_state',solver_block),('physically_unsupported_acceleration_rolls_back_every_state',physical_block),('actuator_thermal_source_failures_rollback_every_state',all(resource_blocks)),('invalid_unit_identity_time_nonfinite_capacity_alias_fail_without_write',all(invalid)and alias_ok),('deterministic_fixed_capacity_allocation_free',deterministic and alloc),('proposal_runtime_hardware_execution_false',s.proposal==1 and s.runtime==s.hardware==s.execution==0)]
 report={'round':350,'title':'Contact-aware joint tracking','result':'PASS'if all(v for _,v in gates)else'FAIL','gates':[{'name':n,'pass':bool(v)}for n,v in gates],'summary':{'gates_passed':sum(bool(v)for _,v in gates),'gates_total':len(gates),'nonzero_supported_acceleration':no.joints[0].acc,'nonzero_required_effort_nm':no.joints[0].effort,'nonzero_balance_residual':no.pipeline.physical.cs.residual,'finite_horizon_committed_steps':8,'first_loss_of_contraction_step':9,'initial_horizon_lyapunov':roll[0][2],'final_committed_horizon_lyapunov':roll[7][3],'first_rejected_predicted_lyapunov':roll[8][3],'acceleration':o.joints[0].acc,'predicted_position':o.joints[0].qp,'predicted_velocity':o.joints[0].vp,'initial_lyapunov':o.v0,'predicted_lyapunov':o.v1,'contraction_residual':o.cres,'required_effort':o.joints[0].effort,'motor_effort':o.joints[0].motor,'contact_force_n':o.pipeline.contacts[0].force[2],'unsupported_acceleration_block_stage':pv[8].block,'invalid_cases':len(invalid),'abi_v20_struct_sizes':[C.sizeof(x)for x in(Req,Inputs,Target,Joint,Cert,Sum)],'allocation_free':alloc,'evaluation_ns_p50':statistics.median(times),'evaluation_ns_p99':float(np.percentile(times,99)),'source_sha256':hashlib.sha256(src).hexdigest(),'proposal_only':True,'runtime_active':False,'hardware_approved':False,'execution_authorized':False,'full_round_complete':bool(all(v for _,v in gates)),'project_complete':False},'claim_boundary':{'demonstrated':'Eight-step declared-model joint-space Lyapunov contraction with contact-balanced nonzero effort and atomic ABI-v19 physical feasibility.','not_demonstrated':'Global, continuous-time, robust, delayed, servo-realized, recursively feasible, real-time, hardware-safe, or deployment stability.'}}
 (R/'data/round-350-contact-aware-joint-tracking.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if all(v for _,v in gates)else 1
if __name__=='__main__':raise SystemExit(main())
