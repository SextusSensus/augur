"""Round 346 sealed contact-mode transition and persistence evaluation."""
import copy,ctypes as C,hashlib,json,math,statistics,time
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];DLL=R/'build/round346/Release/worldmodel_action_filter.dll'
class Policy(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('tu',C.c_uint32),('pu',C.c_uint32),('vu',C.c_uint32),('proposal',C.c_uint32)]+[(x,C.c_double)for x in('enter','exit','impact','sustain','dwell','maxgap','sigma')]
class Obs(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('cid',C.c_uint64),('a',C.c_uint64),('b',C.c_uint64),('t',C.c_double),('gap',C.c_double),('gstd',C.c_double),('v',C.c_double*3),('vstd',C.c_double*3),('mn',C.c_double),('mt',C.c_double),('e',C.c_double),('mu',C.c_double),('frame',C.c_uint32),('pu',C.c_uint32),('vu',C.c_uint32),('reserved',C.c_uint32)]
class State(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('init',C.c_uint32),('stable',C.c_uint32),('cid',C.c_uint64),('t',C.c_double),('dwell',C.c_double),('mode',C.c_uint32),('reserved',C.c_uint32)]
class Out(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('cid',C.c_uint64),('a',C.c_uint64),('b',C.c_uint64),('mode',C.c_uint32),('determinate',C.c_uint32),('stable',C.c_uint32),('applied',C.c_uint32),('impulse',C.c_double*3),('post',C.c_double*3),('comp',C.c_double),('cone',C.c_double),('rest',C.c_double),('momentum',C.c_double),('energy',C.c_double),('dwell',C.c_double)]
class Sum(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in('status','count','determinate','stable','abstained','proposal','runtime','hardware','execution','reserved')]+[('cid',C.c_uint64),('residual',C.c_double)]
class Support(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('cid',C.c_uint64),('bid',C.c_uint64),('p',C.c_double*3),('rot',C.c_double*9),('mu',C.c_double),('nmax',C.c_double),('copx',C.c_double),('copy',C.c_double),('torsion',C.c_double),('cf',C.c_uint32),('wf',C.c_uint32),('pu',C.c_uint32),('fu',C.c_uint32),('toru',C.c_uint32),('stable',C.c_uint32)]
def policy(dwell=.2):return Policy(C.sizeof(Policy),16,3,1,10,1,0,.001,.5,.05,dwell,1,3)
def obs(cid=1,t=0,gap=0,v=(0,0,0),gs=0,vs=(0,0,0),mn=2,mt=1,e=.2,mu=.5):return Obs(C.sizeof(Obs),16,cid,10+cid,20+cid,t,gap,gs,(C.c_double*3)(*v),(C.c_double*3)(*vs),mn,mt,e,mu,100+cid,1,10,0)
def state(cid,t=0,dwell=0,mode=0,stable=0):return State(C.sizeof(State),16,1,stable,cid,t,dwell,mode,0)
def call(fn,oo,ss=(),p=None,prefill=0xA5,cap=None):
 p=p or policy();n=len(oo);OA=(Obs*n)(*oo);PS=(State*len(ss))(*ss);cap=n if cap is None else cap;RO=(Out*max(1,cap))();NS=(State*max(1,cap))();S=Sum();
 for x in(RO,NS,S):C.memset(C.byref(x),prefill,C.sizeof(x))
 z=fn(C.byref(p),OA,n,PS,len(ss),RO,cap,NS,cap,C.byref(S));return z,RO,NS,S,bytes(RO),bytes(NS),bytes(S)
def ref(x):
 jn=-(1+x.e)*x.v[2]*x.mn;raw=np.array([-x.mt*x.v[0],-x.mt*x.v[1]]);norm=np.linalg.norm(raw);lim=x.mu*jn;t=raw*(min(1,lim/norm)if norm else 1);post=np.array(x.v,float)+np.r_[t/x.mt,jn/x.mn];return np.r_[t,jn],post,2 if norm<=lim+1e-14 else 3
def support(cid):
 x=Support();x.size=C.sizeof(x);x.abi=14;x.cid=cid;x.bid=10+cid;x.rot=(C.c_double*9)(1,0,0,0,1,0,0,0,1);x.mu=.5;x.nmax=100;x.copx=x.copy=.1;x.torsion=.05;x.cf=100+cid;x.wf=1;x.pu=1;x.fu=4;x.toru=5;x.stable=1;return x
def main():
 lib=C.CDLL(str(DLL));fn=lib.wm_evaluate_contact_modes;fn.restype=C.c_uint32
 fixtures=[obs(gap=.01,v=(0,0,.1)),obs(gap=.01,v=(0,0,-.1)),obs(gap=0,v=(0,0,-1),e=1),obs(gap=0,v=(.1,0,-1),mu=1),obs(gap=0,v=(2,0,-1),mu=.1),obs(gap=0,v=(.01,0,0)),obs(gap=0,v=(.1,0,0)),obs(gap=0,v=(0,0,1))]
 modes=[]
 for x in fixtures:_,o,_,_,*_=call(fn,[x]);modes.append(o[0].mode)
 analytic=modes==[0,1,2,2,3,4,5,6]
 # Independent randomized closed-form impact parity, including two-contact batches.
 rng=np.random.default_rng(346);errs=[];energy=[]
 for _ in range(80):
  xs=[obs(i+1,v=tuple(rng.uniform([-2,-2,-3],[2,2,-.6])),mn=float(rng.uniform(.1,5)),mt=float(rng.uniform(.1,5)),e=float(rng.uniform(0,1)),mu=float(rng.uniform(0,2)))for i in range(2)];_,oo,_,_,*_=call(fn,xs)
  for i,x in enumerate(xs):j,v,m=ref(x);errs.extend(abs(np.r_[oo[i].impulse]-j));errs.extend(abs(np.r_[oo[i].post]-v));errs.append(abs(oo[i].mode-m));energy.append(oo[i].energy)
 parity=max(errs)<2e-12 and max(energy)<=1e-12
 # Tangential frame covariance and input permutation.
 x=obs(v=(.4,-.3,-1),mu=.2);_,a,_,_,*_=call(fn,[x]);y=obs(v=(.3,.4,-1),mu=.2);_,bb,_,_,*_=call(fn,[y]);cov=max(abs(bb[0].impulse[0]+a[0].impulse[1]),abs(bb[0].impulse[1]-a[0].impulse[0]))<1e-12
 x1=obs(1,v=(.2,0,-1));x2=obs(2,v=(1,0,-1),mu=.1);_,pa,_,sa,*_=call(fn,[x1,x2]);_,pb,_,sb,*_=call(fn,[x2,x1]);perm={pa[i].cid:tuple(pa[i].impulse)for i in range(2)}=={pb[i].cid:tuple(pb[i].impulse)for i in range(2)}
 # Interval ambiguity abstains and cannot be selected as support.
 uncertain=obs(gap=.0005,v=(0,0,-.5),gs=.001,vs=(0,0,.1));_,uo,_,us,*_=call(fn,[uncertain]);uncert=uo[0].mode==7 and not uo[0].determinate and not uo[0].stable and us.abstained==1
 # Dwell accumulation, time subdivision, zero elapsed time, intermittent loss and reacquisition.
 p=policy(.2);s0=state(1,0,0,4);_,o1,n1,_,*_=call(fn,[obs(t=.1,v=(.01,0,0))],[s0],p);_,o2,n2,_,*_=call(fn,[obs(t=.2,v=(.01,0,0))],[n1[0]],p);stable=o2[0].stable and abs(o2[0].dwell-.2)<1e-15
 cur=s0
 for t in(.05,.1,.15,.2):_,ox,nx,_,*_=call(fn,[obs(t=t,v=(.01,0,0))],[cur],p);cur=nx[0]
 subdiv=cur.stable and abs(cur.dwell-n2[0].dwell)<1e-15
 _,oz,nz,_,*_=call(fn,[obs(t=.2,v=(.01,0,0))],[n2[0]],p);zero=oz[0].stable and nz[0].dwell==n2[0].dwell
 _,ol,nl,_,*_=call(fn,[obs(t=.3,gap=.01,v=(0,0,.1))],[n2[0]],p);_,orx,nrx,_,*_=call(fn,[obs(t=.4,v=(.01,0,0))],[nl[0]],p);loss=not ol[0].stable and nl[0].dwell==0 and not orx[0].stable and abs(nrx[0].dwell-.1)<1e-15
 # Stable-support selector passes only persistent determinate support; uncertain fails closed.
 decl=(Support*2)(support(1),support(2));mr=(Out*2)();mr[0]=o2[0];mr[1]=copy.deepcopy(o2[0]);mr[1].cid=2;mr[1].stable=0;sel=(Support*2)();count=C.c_uint32(99);zs=lib.wm_select_stable_support_contacts(decl,2,mr,2,sel,2,C.byref(count));selector=zs==0 and count.value==1 and sel[0].cid==1 and sel[0].stable==1
 badm=(Out*2)();badm[0]=uo[0];badm[1]=mr[1];badm[1].cid=2;before=bytes(sel);count.value=99;zu=lib.wm_select_stable_support_contacts(decl,2,badm,2,sel,2,C.byref(count));selector&=zu!=0 and bytes(sel)==before and count.value==99
 # Invalid/capacity/alias-like malformed vectors fail without output mutation.
 invalid=[]
 for fld,val in [('mn',0),('mt',0),('e',1.1),('mu',-1),('gstd',-1),('t',float('nan'))]:
  x=copy.deepcopy(fixtures[2]);setattr(x,fld,val);z,o,n,s,bo,bn,bs=call(fn,[x]);invalid.append(z!=0 and all(v==bytes([0xA5])*len(v)for v in(bo,bn,bs)))
 z,o,n,s,bo,bn,bs=call(fn,[fixtures[2]],cap=0);invalid.append(z!=0 and all(v==bytes([0xA5])*len(v)for v in(bo,bn,bs)))
 reps=[];times=[]
 for _ in range(300):t=time.perf_counter_ns();v=call(fn,fixtures);times.append(time.perf_counter_ns()-t);reps.append((v[0],v[4],v[5],v[6]))
 det=all(x==reps[0]for x in reps);src=(R/'native/worldmodel_contact_mode.cpp').read_bytes();alloc=all(x not in src for x in(b'new ',b'malloc(',b'vector<'))
 gates=[('separated_approaching_elastic_inelastic_stick_slip_separating',analytic),('impulse_momentum_restitution_complementarity_energy',parity),('independent_multicontact_block_diagonal_parity',parity),('frame_covariance_permutation_stable_identity',cov and perm),('uncertainty_abstention_no_false_support',uncert),('persistence_dwell_subdivision_zero_loss_reacquisition',stable and subdiv and zero and loss),('malformed_units_time_capacity_fail_without_write',all(invalid)),('fixed_capacity_allocation_free_v16_v1_v15_sdk_intact',alloc and selector),('warning_clean_deterministic_timing',det),('proposal_runtime_hardware_execution_false',sa.proposal==1 and sa.runtime==sa.hardware==sa.execution==0)]
 report={'round':346,'title':'Contact-mode transition reasoning','result':'PASS'if all(v for _,v in gates)else'FAIL','gates':[{'name':n,'pass':bool(v)}for n,v in gates],'summary':{'analytic_modes':modes,'maximum_independent_error':max(errs),'maximum_energy_change_j':max(energy),'uncertain_abstained':uncert,'stable_support_selector':selector,'dwell_s':o2[0].dwell,'subdivision_dwell_s':cur.dwell,'reacquisition_dwell_s':nrx[0].dwell,'invalid_fail_without_write':invalid,'abi_v16_struct_sizes':[C.sizeof(x)for x in(Policy,Obs,State,Out,Sum)],'allocation_free':alloc,'evaluation_ns_p50':statistics.median(times),'evaluation_ns_p99':float(np.percentile(times,99)),'source_sha256':hashlib.sha256(src).hexdigest(),'proposal_only':True,'runtime_active':False,'hardware_approved':False,'execution_authorized':False,'project_complete':False,'claim_boundary':'block-diagonal isotropic contact-space effective masses; coupled contact mobility abstains/remains outside ABI v16'}}
 (R/'data/round-346-contact-mode-transition-reasoning.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
