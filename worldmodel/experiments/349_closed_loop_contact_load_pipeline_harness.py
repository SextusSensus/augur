"""Round 349 evolving sealed verifier for atomic compliant-contact load propagation."""
import ctypes as C,importlib.util,pathlib,hashlib,json,statistics,time,copy
import numpy as np
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build/round349/Release/worldmodel_action_filter.dll'
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r345_for_349','345_atomic_floating_physical_certificate_harness.py');c18=load('r348_for_349','348_compliant_persistent_contact_dynamics_harness.py');x=load('r347_for_349','347_coupled_spatial_contact_mobility_harness.py')
class ModePolicy(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('tu',C.c_uint32),('pu',C.c_uint32),('vu',C.c_uint32),('proposal',C.c_uint32),('enter',C.c_double),('exit',C.c_double),('impact',C.c_double),('sustain',C.c_double),('dwell',C.c_double),('gapmax',C.c_double),('sigma',C.c_double)]
class ModeState(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('init',C.c_uint32),('stable',C.c_uint32),('cid',C.c_uint64),('t',C.c_double),('dwell',C.c_double),('last',C.c_uint32),('res',C.c_uint32)]
class Transform(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('cid',C.c_uint64),('bid',C.c_uint64),('T',C.c_double*16),('bf',C.c_uint32),('wf',C.c_uint32),('pu',C.c_uint32),('res',C.c_uint32)]
class PReq(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('tu',C.c_uint32),('proposal',C.c_uint32),('cid',C.c_uint64),('mid',C.c_uint64),('tid',C.c_uint64),('hash',C.c_uint64),('t',C.c_double),('allstable',C.c_uint32),('res',C.c_uint32)]
class PInputs(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('cr',C.POINTER(c18.Req)),('models',C.POINTER(c18.M)),('n',C.c_uint32),('inputs',C.POINTER(c18.In)),('states',C.POINTER(c18.S)),('ns',C.c_uint32),('mobility',C.POINTER(x.Sum)),('policy',C.POINTER(ModePolicy)),('templates',C.POINTER(c18.ModeObs)),('mode_states',C.POINTER(ModeState)),('nms',C.c_uint32),('supports',C.POINTER(c18.Support)),('nsp',C.c_uint32),('transforms',C.POINTER(Transform)),('nt',C.c_uint32),('pr',C.POINTER(h.Req)),('pi',C.POINTER(h.Inputs))]
class ModeResult(C.Structure):_fields_=x.Mode._fields_
class PCert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('feasible',C.c_uint32),('block',C.c_uint32),('cid',C.c_uint64),('mid',C.c_uint64),('tid',C.c_uint64),('hash',C.c_uint64),('contacts',c18.O*8),('cs',c18.Sum),('modes',ModeResult*8),('ms',C.c_byte*64),('wrenches',c18.Wrench*8),('external',h.d.Wrench*8),('physical',h.Cert)]
class PSum(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(z,C.c_uint32)for z in('status','feasible','block','count','stable','contact_advanced','downstream_committed','proposal','runtime','hardware','execution')]+[(z,C.c_uint64)for z in('cid','mid','tid','hash')]+[('physics',C.c_double),('work',C.c_double)]
def fixture(lib,stable=True,downstream_block=False):
 pi,k=h.fixture();fr,base,supports,dc,bodies,dstates,empty,am,ex,em,bounds,ambient,thermal,sources,source_states=k;supports[0].contact_id=101;supports[0].body_id=bodies[0].body_id;supports[0].p=(C.c_double*3)(0,0,0);dstates[0].velocity=dstates[0].acceleration=0;bodies[0].center_of_mass_body_m=(C.c_double*3)(0,0,0)
 if downstream_block:thermal[0].tw=121
 model=c18.model(101,kn=100,cn=2,kt=50,ct=1,mu=.5);model.dmax=2;state=c18.state(101,t=0,dn=.981,energy=.5*100*.981*.981);ci=c18.inp(101,v=(0,0,-19.62),gap=-.981);cr=c18.Req(C.sizeof(c18.Req),18,3,1,17,23,29,31,.1,1e-9,1e-7,500000,0)
 bs=[x.body(1,-1,(0,0,0)),x.body(2,1,(0,0,0))];cc=[x.contact(101,1,2,0,mu=.5)];_,_,_,mob,*_=x.call(lib.wm_evaluate_coupled_impact,bs,cc)
 policy=ModePolicy(C.sizeof(ModePolicy),16,3,1,10,1,-.9,-.8,.5,.01,.1,1,3);template=c18.mode_template(101);template.a=1;template.b=2;template.mu=.5;mode=ModeState(C.sizeof(ModeState),16,1,0,101,0 if stable else .09,.1,4 if stable else 0,0);T=(C.c_double*16)(1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1);transform=Transform(C.sizeof(Transform),19,101,bodies[0].body_id,T,bodies[0].body_frame,1,1,0)
 ma=(c18.M*1)(model);ia=(c18.In*1)(ci);sa=(c18.S*1)(state);ta=(c18.ModeObs*1)(template);msa=(ModeState*1)(mode);tra=(Transform*1)(transform);pr=h.Req(C.sizeof(h.Req),15,1,0,17,23,29,31,.1);req=PReq(C.sizeof(PReq),19,3,1,17,23,29,31,.1,1,0);pin=PInputs(C.sizeof(PInputs),19,C.pointer(cr),ma,1,ia,sa,1,C.pointer(mob),C.pointer(policy),ta,msa,1,C.cast(supports,C.POINTER(c18.Support)),1,tra,1,C.pointer(pr),C.pointer(pi));keep=(k,cr,ma,ia,sa,mob,policy,ta,msa,tra,pr,pi);return req,pin,keep
def fixture2(lib,reverse=False):
 req,pin,keep=fixture(lib);k,cr,_,_,_,_,policy,_,_,_,pr,pi=keep;policy.enter=-.4;policy.exit=-.3;body=k[4][0];ids=[101,102];order=list(reversed(ids))if reverse else ids
 supports=(h.f.Contact*2)(h.f.contact(101,x=-.5,nmax=500),h.f.contact(102,x=.5,nmax=500))
 for q in supports:q.body_id=body.body_id
 models=[];inputs=[];states=[];templates=[];modes=[];transforms=[];T=(C.c_double*16)(1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1)
 for cid in order:
  m=c18.model(cid,kn=100,cn=2,kt=50,ct=1,mu=.5);m.dmax=2;models.append(m);states.append(c18.state(cid,t=0,dn=.4905,energy=.5*100*.4905*.4905));inputs.append(c18.inp(cid,v=(0,0,-4.905),gap=-.4905));q=c18.mode_template(cid);q.a,q.b=(1,2)if cid==101 else(2,3);q.mu=.5;templates.append(q);modes.append(ModeState(C.sizeof(ModeState),16,1,0,cid,0,.1,4,0));transforms.append(Transform(C.sizeof(Transform),19,cid,body.body_id,T,body.body_frame,1,1,0))
 ma=(c18.M*2)(*models);ia=(c18.In*2)(*inputs);sa=(c18.S*2)(*states);ta=(c18.ModeObs*2)(*templates);msa=(ModeState*2)(*modes);tra=(Transform*2)(*transforms);bs=[x.body(1,-1,(0,0,0)),x.body(2,0,(0,0,0)),x.body(3,1,(0,0,0))];canonical={101:x.contact(101,1,2,-.5,mu=.5),102:x.contact(102,2,3,.5,mu=.5)};cs=[canonical[cid] for cid in order];_,_,_,mob,*_=x.call(lib.wm_evaluate_coupled_impact,bs,cs);cr.timestamp_s=.1;req=PReq(C.sizeof(PReq),19,3,1,17,23,29,31,.1,1,0);pin=PInputs(C.sizeof(PInputs),19,C.pointer(cr),ma,2,ia,sa,2,C.pointer(mob),C.pointer(policy),ta,msa,2,C.cast(supports,C.POINTER(c18.Support)),2,tra,2,C.pointer(pr),C.pointer(pi));keep2=(keep,supports,ma,ia,sa,ta,msa,tra,mob);return req,pin,keep2
def rotated_fixture(lib):
 req,pin,keep=fixture(lib);k,cr,ma,ia,sa,mob,policy,ta,msa,tra,pr,pi=keep;Q=np.array([[0.,0.,1.],[0.,1.,0.],[-1.,0.,0.]]);t=np.array([.7,-.4,1.2]);T=np.eye(4);T[:3,:3]=Q;T[:3,3]=t
 base=pi.base.contents;base.T=(C.c_double*16)(*T.ravel());tra[0].T=(C.c_double*16)(*T.ravel());support=pin.supports[0];support.R=(C.c_double*9)(*Q.ravel())
 for name in('g','a','omega','alpha'):setattr(pi.fr.contents,name,(C.c_double*3)(*(Q@np.array(getattr(pi.fr.contents,name)))))
 for name in('external','articulated'):
  w=np.array(getattr(pi.fr.contents,name));setattr(pi.fr.contents,name,(C.c_double*6)(*np.r_[Q@w[:3],Q@w[3:]]))
 cfg=pi.dc.contents;g=Q@np.array(cfg.gravity_world);cfg.gravity_world=(C.c_double*3)(*g);aw=np.array(cfg.base_spatial_acceleration_world);cfg.base_spatial_acceleration_world=(C.c_double*6)(*np.r_[Q@aw[:3],Q@aw[3:]])
 return req,pin,keep,Q,t
def call(fn,req,pin,prefill=0xA5,cap=1):
 ncap=max(cap,1);out=PCert();nc=(c18.S*ncap)();nm=(ModeState*ncap)();nx=(h.a.State*ncap)();nt=(h.e.State*ncap)();ns=(h.b.State*ncap)();su=PSum()
 for z in(out,nc,nm,nx,nt,ns,su):C.memset(C.byref(z),prefill,C.sizeof(z))
 rc=fn(C.byref(req),C.byref(pin),C.byref(out),nc,cap,nm,cap,nx,cap,nt,cap,ns,cap,C.byref(su));return rc,out,nc,nm,nx,nt,ns,su,bytes(out),bytes(nc),bytes(nm),bytes(nx),bytes(nt),bytes(ns),bytes(su)
def main():
 lib=C.CDLL(str(DLL));fn=lib.wm_evaluate_contact_load_pipeline;fn.restype=C.c_uint32
 req,pin,keep=fixture(lib);z,o,nc,nm,nx,nt,ns,s,*_=call(fn,req,pin);static=z==0 and s.feasible and s.contact_advanced and s.downstream_committed and abs(o.contacts[0].force[2]-98.1)<1e-7 and o.modes[0].stable and o.physical.feasible
 provenance=max(abs(o.contacts[0].force[j]-o.wrenches[0].contact[j])for j in range(3))<1e-12 and abs(o.external[0].wrench_body[5]-o.contacts[0].force[2])<1e-12 and bytes(o.physical.contacts[0])==bytes(o.wrenches[0])
 r2,p2,k2p=fixture2(lib);a2,b2,cn2,mn2,xn2,tn2,sn2,ss2,*_=call(fn,r2,p2,cap=2);rp,pp,kpp=fixture2(lib,reverse=True);ap,bp,cp,mp,xp,tp,sp,ssp,*_=call(fn,rp,pp,cap=2);fm=lambda q:{q.contacts[j].cid:np.r_[np.array(q.contacts[j].force),np.array(q.wrenches[j].contact)]for j in range(2)};fa,fb=fm(b2),fm(bp);two_contact=a2==ap==0 and ss2.feasible and ssp.feasible and ss2.stable==ssp.stable==2 and abs(b2.external[0].wrench_body[5]-98.1)<1e-7 and max(np.max(np.abs(fa[z]-fb[z]))for z in fa)<1e-8 and abs(b2.physical.cs.residual-bp.physical.cs.residual)<1e-8
 rr,ri,rk,Q,shift=rotated_fixture(lib);rz,ro,*rv=call(fn,rr,ri);rs=rv[5];world0=np.array(o.wrenches[0].world);worldr=np.array(ro.wrenches[0].world);covariance=rz==0 and rs.feasible and np.max(np.abs(worldr-np.r_[Q@world0[:3],Q@world0[3:]]))<1e-8 and np.max(np.abs(np.array(ro.contacts[0].force)-np.array(o.contacts[0].force)))<1e-10 and np.max(np.abs(np.array(ro.external[0].wrench_body)-np.array(o.external[0].wrench_body)))<1e-8 and abs(ro.physical.cs.residual-o.physical.cs.residual)<1e-8
 def equilibrium_rollout(steps,total=1.):
  er,ei,ek=fixture(lib);dt=total/steps;contact_hist=[];energy_res=[];momentum_res=[];commits=[];state_refs=[]
  for j in range(steps):
   t=(j+1)*dt;ek[1].t=ek[10].t=er.t=t;ek[3][0].gap=-ei.states[0].dn;ek[3][0].v=(C.c_double*3)(0,0,-196.2*dt)
   zq,oq,cq,mq,xq,tq,sq,uq,*_=call(fn,er,ei)
   if zq or not uq.feasible or not uq.contact_advanced or not uq.downstream_committed:return None
   contact_hist.append((oq.contacts[0].force[2],cq[0].dn,cq[0].energy,cq[0].diss));energy_res.append(abs(oq.contacts[0].energy));momentum_res.append(abs(oq.contacts[0].momentum));commits.append((uq.contact_advanced,uq.downstream_committed));state_refs.append((cq,mq,xq,tq,sq));ei.states=cq;ei.mode_states=mq;ei.pi.contents.exposure=xq;ei.pi.contents.thermal=tq;ei.pi.contents.source_states=sq
  return np.array(contact_hist),max(energy_res),max(momentum_res),commits
 temporal=[equilibrium_rollout(n)for n in(10,20,40)];temporal_end=[q[0][-1]for q in temporal if q is not None];temporal_diff=[float(np.max(np.abs(temporal_end[j+1]-temporal_end[j])))for j in range(len(temporal_end)-1)];longrun=equilibrium_rollout(1000,total=10.);subdivision_long=all(q is not None for q in temporal)and len(temporal_diff)==2 and max(temporal_diff)<1e-8 and max(q[1]for q in temporal)<1e-7 and max(q[2]for q in temporal)<1e-7 and longrun is not None and np.all(np.isfinite(longrun[0])) and np.max(np.abs(longrun[0][:,0]-98.1))<1e-7 and np.max(np.abs(longrun[0][:,1]-.981))<1e-10 and np.max(np.abs(longrun[0][:,2]-longrun[0][0,2]))<1e-8 and np.all(np.diff(longrun[0][:,3])>=-1e-12) and all(a==b==1 for a,b in longrun[3])
 # No prior sustained mode: support must not be promoted and every persistent output remains untouched.
 rq,pi2,k2=fixture(lib,stable=False);u,oo,cc,mm,xx,tt,ss,su,bo,bc,bm,bx,bt,bs,bu=call(fn,rq,pi2);sent=lambda q:q==bytes([0xA5])*len(q);persistence=u==0 and su.block==3 and su.contact_advanced and not su.downstream_committed and not sent(bc) and not sent(bm) and all(map(sent,(bx,bt,bs)))
 # Continue from the returned candidate-local states: dwell promotion, unload/separate, re-contact impact.
 k2[1].t=k2[10].t=rq.t=.2;pi2.states=cc;pi2.mode_states=mm;k2[3][0].gap=-cc[0].dn
 u2,o2,c2,m2,x2,t2,s2,su2,*_=call(fn,rq,pi2);promoted=u2==0 and su2.feasible and su2.downstream_committed and o2.modes[0].stable
 k2[1].t=k2[10].t=rq.t=.3;pi2.states=c2;pi2.mode_states=m2;k2[3][0].gap=-c2[0].dn;k2[3][0].v=(C.c_double*3)(0,0,10)
 u3,o3,c3,m3,x3,t3,s3,su3,*_=call(fn,rq,pi2);separated=u3==0 and su3.contact_advanced and not su3.downstream_committed and o3.modes[0].mode==0
 k2[1].t=k2[10].t=rq.t=.4;pi2.states=c3;pi2.mode_states=m3;k2[3][0].gap=o3.contacts[0].gap;k2[3][0].v=(C.c_double*3)(0,0,-50)
 u4,o4,c4,m4,x4,t4,s4,su4,*_=call(fn,rq,pi2);recontact=u4==0 and su4.contact_advanced and not su4.downstream_committed and o4.modes[0].mode in(2,3)
 timeline=promoted and separated and recontact
 # Downstream actuator failure rolls back contact, mode, actuator, thermal and source states together.
 rb,pib,kb=fixture(lib,downstream_block=True);v,ob,cb,mb,xb,tb,sb,sv,bo,bc,bm,bx,bt,bs,bu=call(fn,rb,pib);rollback=v==0 and sv.block==5 and not sv.contact_advanced and not sv.downstream_committed and all(map(sent,(bc,bm,bx,bt,bs)))
 # Structural failures return before publishing certificate, summary, or any state.
 failures=[]
 def structural(mut,cap=1):
  rr,pp,kk=fixture(lib);mut(rr,pp,kk);q=call(fn,rr,pp,cap=cap);return q[0]!=0 and all(sent(z)for z in q[8:])
 failures.append(structural(lambda r,p,k:setattr(r,'hash',0)))
 failures.append(structural(lambda r,p,k:setattr(k[1],'t',.2)))
 failures.append(structural(lambda r,p,k:setattr(k[11],'abi',99)))
 failures.append(structural(lambda r,p,k:setattr(k[9][0],'bf',999)))
 failures.append(structural(lambda r,p,k:setattr(k[11],'nw',1)))
 failures.append(structural(lambda r,p,k:None,cap=0))
 failures.append(structural(lambda r,p,k:setattr(k[2][0],'kn',float('nan'))))
 failures.append(structural(lambda r,p,k:setattr(k[3][0],'vu',999)))
 failures.append(structural(lambda r,p,k:k[3][0].v.__setitem__(0,float('inf'))))
 failures.append(structural(lambda r,p,k:k[0][2][0].rot.__setitem__(0,float('nan'))))
 failures.append(structural(lambda r,p,k:setattr(k[7][0],'cid',999)))
 ar,ap,ak=fixture(lib);out=PCert();nm_alias=(ModeState*1)();nx_alias=(h.a.State*1)();nt_alias=(h.e.State*1)();ns_alias=(h.b.State*1)();sum_alias=PSum();C.memset(C.byref(out),0xA5,C.sizeof(out));before=bytes(out);alias_rc=fn(C.byref(ar),C.byref(ap),C.byref(out),C.cast(C.byref(out),C.POINTER(c18.S)),1,nm_alias,1,nx_alias,1,nt_alias,1,ns_alias,1,C.byref(sum_alias));failures.append(alias_rc==7 and bytes(out)==before)
 lr,lp,lk=fixture(lib);lk[1].maxit=1;lq=call(fn,lr,lp);solver_abstain=lq[0]==0 and lq[7].block==1 and not lq[7].contact_advanced and not lq[7].downstream_committed and all(sent(z)for z in(lq[9],lq[10],lq[11],lq[12],lq[13]))
 reps=[];times=[]
 for _ in range(100):t=time.perf_counter_ns();q=call(fn,req,pin,prefill=0);times.append(time.perf_counter_ns()-t);reps.append((q[0],bytes(q[1]),q[8],q[9],q[10],q[11],q[12]))
 deterministic=all(q==reps[0]for q in reps);src=(R/'native/worldmodel_contact_load_pipeline.cpp').read_bytes();alloc=all(q not in src for q in(b'new ',b'malloc(',b'vector<'))
 gates=[('static_compliant_support_end_to_end',static),('same_force_v18_v14_v9_v15_provenance',provenance),('two_contact_same_body_aggregation_and_permutation',two_contact),('global_se3_frame_covariance',covariance),('equilibrium_subdivision_energy_momentum_long_horizon_bounded',subdivision_long),('dwell_prevents_premature_support_and_commit',persistence),('multistep_dwell_support_separation_recontact_timeline',timeline),('solver_limit_abstains_without_state',solver_abstain),('downstream_failure_atomic_rollback',rollback),('invalid_identity_frame_unit_time_topology_capacity_nonfinite_alias_fail_without_write',all(failures)),('deterministic_fixed_capacity_allocation_free',deterministic and alloc),('proposal_runtime_hardware_execution_false',s.proposal==1 and s.runtime==s.hardware==s.execution==0)]
 report={'round':349,'title':'Closed-loop contact-load propagation','result':'PASS'if all(v for _,v in gates)else'FAIL','gates':[{'name':n,'pass':bool(v)}for n,v in gates],'summary':{'static_force_n':o.contacts[0].force[2],'contact_balance_residual':o.physical.cs.residual,'contact_work_j':s.work,'stable_contacts':s.stable,'subdivision_terminal_differences':temporal_diff,'long_horizon_steps':1000,'long_horizon_final_state':longrun[0][-1].tolist()if longrun is not None else None,'timeline_modes':[oo.modes[0].mode,o2.modes[0].mode,o3.modes[0].mode,o4.modes[0].mode],'timeline_commits':[[su.contact_advanced,su.downstream_committed],[su2.contact_advanced,su2.downstream_committed],[su3.contact_advanced,su3.downstream_committed],[su4.contact_advanced,su4.downstream_committed]],'rollback_stage':sv.block,'invalid_cases':len(failures),'abi_v19_struct_sizes':[C.sizeof(q)for q in(PReq,PInputs,Transform,PCert,PSum)],'allocation_free':alloc,'evaluation_ns_p50':statistics.median(times),'evaluation_ns_p99':float(np.percentile(times,99)),'source_sha256':hashlib.sha256(src).hexdigest(),'full_round_complete':bool(all(v for _,v in gates)),'project_complete':False}}
 (R/'data/round-349-closed-loop-contact-load-propagation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if all(v for _,v in gates)else 1
if __name__=='__main__':main()
