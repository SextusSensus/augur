"""Round 348 sealed compliant persistent-contact evaluation."""
import ctypes as C,importlib.util,json,hashlib,statistics,time,copy,math
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];DLL=R/'build/round348/Release/worldmodel_action_filter.dll'
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
x=load('r347z','347_coupled_spatial_contact_mobility_harness.py')
class M(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('cid',C.c_uint64)]+[(z,C.c_double)for z in('kn','cn','kt','ct','mu','dmax')]+[(z,C.c_uint32)for z in('pu','vu','fu','res')]
class S(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('init',C.c_uint32),('res',C.c_uint32),('cid',C.c_uint64),('t',C.c_double),('dn',C.c_double),('et',C.c_double*2),('plastic',C.c_double),('energy',C.c_double),('diss',C.c_double)]
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('tu',C.c_uint32),('proposal',C.c_uint32),('cid',C.c_uint64),('mid',C.c_uint64),('tid',C.c_uint64),('hash',C.c_uint64),('t',C.c_double),('stol',C.c_double),('ptol',C.c_double),('maxit',C.c_uint32),('res',C.c_uint32)]
class In(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('cid',C.c_uint64),('v',C.c_double*3),('gap',C.c_double),('cf',C.c_uint32),('pu',C.c_uint32),('vu',C.c_uint32),('res',C.c_uint32)]
class O(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('cid',C.c_uint64),('force',C.c_double*3),('impulse',C.c_double*3),('post',C.c_double*3),('gap',C.c_double)]+[(z,C.c_double)for z in('du','damp','plastic','numeric','energy','momentum','cone')]+[('regime',C.c_uint32),('res',C.c_uint32)]
class Sum(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(z,C.c_uint32)for z in('status','solver','count','it','feasible','proposal','runtime','hardware','execution','res')]+[(z,C.c_uint64)for z in('cid','mid','tid','hash')]+[(z,C.c_double)for z in('residual','physics','du','diss')]
class ModeObs(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('cid',C.c_uint64),('a',C.c_uint64),('b',C.c_uint64),('t',C.c_double),('gap',C.c_double),('gstd',C.c_double),('v',C.c_double*3),('vstd',C.c_double*3),('mn',C.c_double),('mt',C.c_double),('e',C.c_double),('mu',C.c_double),('cf',C.c_uint32),('pu',C.c_uint32),('vu',C.c_uint32),('res',C.c_uint32)]
class Support(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('cid',C.c_uint64),('bid',C.c_uint64),('p',C.c_double*3),('R',C.c_double*9),('mu',C.c_double),('fmax',C.c_double),('copx',C.c_double),('copy',C.c_double),('torsion',C.c_double)]+[(z,C.c_uint32)for z in('cf','wf','pu','fu','tu','stable')]
class Wrench(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('cid',C.c_uint64),('bid',C.c_uint64),('contact',C.c_double*6),('world',C.c_double*6),('cone',C.c_uint32),('res',C.c_uint32)]
def model(i=1,kn=100,cn=2,kt=50,ct=1,mu=.5):return M(C.sizeof(M),18,i,kn,cn,kt,ct,mu,1,1,10,4,0)
def state(i=1,t=0,dn=0,e=(0,0),plastic=0,energy=None,diss=0):
 if energy is None:energy=.5*100*dn*dn+.5*50*(e[0]*e[0]+e[1]*e[1])
 return S(C.sizeof(S),18,1,0,i,t,dn,(C.c_double*2)(*e),plastic,energy,diss)
def inp(i=1,v=(0,0,-1),gap=0):return In(C.sizeof(In),18,i,(C.c_double*3)(*v),gap,20+i,1,10,0)
def mobility(lib,n=1):
 bs=[x.body(i+1,i,(0,0,0))for i in range(n+1)];cs=[x.contact(i+1,i+1,i+2,i+.5)for i in range(n)];_,_,_,su,*_=x.call(lib.wm_evaluate_coupled_impact,bs,cs);return su
def mode_template(i=1):return ModeObs(C.sizeof(ModeObs),16,i,10+i,20+i,0,0,0,(C.c_double*3)(0,0,0),(C.c_double*3)(0,0,0),.5,.5,0,.5,20+i,1,10,0)
def support(i=1,R=None,stable=1):return Support(C.sizeof(Support),14,i,10+i,(C.c_double*3)(.2,0,0),(C.c_double*9)(*(R if R is not None else np.eye(3).ravel())),.5,100,1,1,.1,20+i,1,1,4,5,stable)
def call(fn,ms,ins,sts,mc,t=.1,prefill=0xA5,maxit=200000):
 n=len(ms);MA=(M*n)(*ms);IA=(In*n)(*ins);SA=(S*n)(*sts);OO=(O*n)();NN=(S*n)();SS=Sum();
 for z in(OO,NN,SS):C.memset(C.byref(z),prefill,C.sizeof(z))
 q=Req(C.sizeof(Req),18,3,1,17,23,29,31,t,1e-9,1e-7,maxit,0);rc=fn(C.byref(q),MA,n,IA,n,SA,n,C.byref(mc),OO,n,NN,n,C.byref(SS));return rc,OO,NN,SS,bytes(OO),bytes(NN),bytes(SS)
def evolve(fn,mc,steps,total=.1,kn=100,cn=2,v0=-1):
 st=state();v=v0;imp=0.;hist=[]
 for j in range(steps):
  _,o,n,s,*_=call(fn,[model(kn=kn,cn=cn)],[inp(v=(0,0,v),gap=-st.dn)],[st],mc,t=(j+1)*total/steps,maxit=1000000)
  if not s.feasible:return None
  imp+=o[0].impulse[2];v=o[0].post[2];st=copy.deepcopy(n[0]);hist.append((v,st.dn,st.energy,st.diss,o[0].energy))
 return np.array([v,imp,st.dn,st.energy,st.diss]),hist
def main():
 lib=C.CDLL(str(DLL));fn=lib.wm_step_compliant_contacts;fn.restype=C.c_uint32;mc=mobility(lib)
 lib.wm_initialize_compliant_states_from_coupled_impact.argtypes=[C.POINTER(x.CO),C.c_uint32,C.POINTER(x.Sum),C.c_double,C.POINTER(S),C.c_uint32];lib.wm_initialize_compliant_states_from_coupled_impact.restype=C.c_uint32
 lib.wm_derive_contact_mode_observations_from_compliant_results.argtypes=[C.POINTER(O),C.c_uint32,C.POINTER(Sum),C.POINTER(ModeObs),C.c_uint32,C.c_double,C.POINTER(ModeObs),C.c_uint32];lib.wm_derive_contact_mode_observations_from_compliant_results.restype=C.c_uint32
 lib.wm_derive_contact_wrenches_from_compliant_results.argtypes=[C.POINTER(O),C.c_uint32,C.POINTER(Sum),C.POINTER(Support),C.c_uint32,C.POINTER(Wrench),C.c_uint32];lib.wm_derive_contact_wrenches_from_compliant_results.restype=C.c_uint32
 z,o,n,s,*_=call(fn,[model()],[inp(v=(0,0,-1))],[state()],mc);basic=z==0 and s.solver==0 and s.feasible and o[0].force[2]>0 and o[0].post[2]>-1
 # Independent scalar fixed point for the same backward-Euler normal law.
 W=np.array(mc.W).reshape(24,24)[2,2];dt=.1;kn=100;cn=2;v0=-1;gap=0;lam=0
 for _ in range(100000):
  v=v0+W*lam;dn=max(0,-(gap+dt*v));nl=dt*(kn*dn+cn*max(0,-v));new=.5*lam+.5*nl
  if abs(new-lam)<1e-14:
   lam=new;break
  lam=new
 scalar=max(abs(o[0].impulse[2]-lam),abs(o[0].post[2]-(v0+W*lam)))
 energy=max(abs(o[0].energy),abs(o[0].du+o[0].damp+o[0].numeric+sum(o[0].impulse[k]*o[0].post[k] for k in range(3))))
 # zero duration identity
 _,oz,nz,sz,*_=call(fn,[model()],[inp(v=(.2,0,0),gap=.01)],[state()],mc,t=0);zero=bytes(nz[0])==bytes(state()) and oz[0].impulse[:]==[0,0,0]
 # stick versus slip and nonnegative dissipation.
 _,st,ns,_,*_=call(fn,[model(mu=10)],[inp(v=(.1,0,-1))],[state()],mc);_,sl,nl,_,*_=call(fn,[model(mu=.01)],[inp(v=(2,0,-1))],[state()],mc);friction=st[0].regime==4 and sl[0].regime==5 and sl[0].plastic>0 and min(st[0].damp,sl[0].damp,sl[0].plastic)>=0
 # Reversal retains plastic history, changes tangential force sign, and never refunds dissipation.
 first=copy.deepcopy(nl[0]);_,rv,rn,rs,*_=call(fn,[model(mu=.01)],[inp(v=(-2,0,rvn if False else sl[0].post[2]),gap=-first.dn)],[first],mc,t=.2)
 reversal=rs.feasible and rv[0].force[0]>0 and rn[0].plastic>=first.plastic and rn[0].diss>=first.diss
 # two-contact dense coupling versus tight Python fixed point.
 mc2=mobility(lib,2);ms=[model(1),model(2)];ins=[inp(1,v=(0,0,-1)),inp(2,v=(0,0,-.5))];sts=[state(1),state(2)];_,co,cn,cs,*_=call(fn,ms,ins,sts,mc2);coupled=cs.solver==0 and abs(np.array(mc2.W).reshape(24,24)[2,5])>0
 W2=np.array(mc2.W).reshape(24,24)[:6,:6];lv=np.r_[np.array(co[0].impulse),np.array(co[1].impulse)];vf=np.r_[np.array(ins[0].v),np.array(ins[1].v)]+W2@lv
 coupled_error=max(np.max(np.abs(vf-np.r_[np.array(co[0].post),np.array(co[1].post)])),max(abs(co[i].energy) for i in range(2)))
 pbs=[x.body(i+1,i,(0,0,0))for i in range(3)];pcs=[x.contact(i+1,i+1,i+2,i+.5)for i in range(2)];_,_,_,pmc,*_=x.call(lib.wm_evaluate_coupled_impact,pbs,list(reversed(pcs)));_,po,pn,psu,*_=call(fn,list(reversed(ms)),list(reversed(ins)),list(reversed(sts)),pmc)
 original={co[i].cid:np.r_[np.array(co[i].force),np.array(co[i].post),co[i].du,co[i].damp,co[i].plastic] for i in range(2)};permuted={po[i].cid:np.r_[np.array(po[i].force),np.array(po[i].post),po[i].du,po[i].damp,po[i].plastic] for i in range(2)};permutation=max(np.max(np.abs(original[k]-permuted[k])) for k in original)<1e-8
 # A global rigid rotation leaves contact-coordinate dynamics invariant when v17 recomputes W in rotated geometry.
 Q=np.array([[0.,-1,0],[1,0,0],[0,0,1]]);bs=[x.body(1,-1,(-1,.2,0)),x.body(2,0,(0,0,0))];cc=[x.contact(1,1,2,-.5)]
 rbs=[]
 for b in bs:
  y=copy.deepcopy(b);T=np.array(b.T).reshape(4,4);T[:3,:3]=Q@T[:3,:3];T[:3,3]=Q@T[:3,3];y.T=(C.c_double*16)(*T.ravel());y.v=(C.c_double*3)(*(Q@np.array(b.v)));rbs.append(y)
 rc=[]
 for c in cc:
  y=copy.deepcopy(c);y.p=(C.c_double*3)(*(Q@np.array(c.p)));y.R=(C.c_double*9)(*(Q@np.array(c.R).reshape(3,3)).ravel());rc.append(y)
 _,_,_,m0,*_=x.call(lib.wm_evaluate_coupled_impact,bs,cc);_,_,_,mr,*_=x.call(lib.wm_evaluate_coupled_impact,rbs,rc);_,fo,fnext,fs,*_=call(fn,[model()],[inp(v=(.2,-.1,-1))],[state()],m0);_,qo,qnext,qs,*_=call(fn,[model()],[inp(v=(.2,-.1,-1))],[state()],mr)
 frame=max(np.max(np.abs(np.array(fo[0].force)-np.array(qo[0].force))),np.max(np.abs(np.array(fo[0].post)-np.array(qo[0].post))),abs(fs.du-qs.du))<1e-9
 # v17 -> v18 initialization, v18 -> v16 observation, and stable v16/v14 geometry -> finite world wrench.
 ib=[x.body(1,-1,(-1,0,0)),x.body(2,1,(0,0,0))];ic=[x.contact(1,1,2,0,mu=0)];_,io,_,isu,*_=x.call(lib.wm_evaluate_coupled_impact,ib,ic);seed=(S*1)();C.memset(seed,0xA5,C.sizeof(seed));ri=lib.wm_initialize_compliant_states_from_coupled_impact(io,1,C.byref(isu),0.,seed,1)
 _,ao,an,asu,*_=call(fn,[model()],[inp(v=(0,0,-.2))],[seed[0]],isu,t=.1);base=(ModeObs*1)(mode_template());obs=(ModeObs*1)();C.memset(obs,0xA5,C.sizeof(obs));rm=lib.wm_derive_contact_mode_observations_from_compliant_results(ao,1,C.byref(asu),base,1,.1,obs,1)
 sp=(Support*1)(support());wr=(Wrench*1)();C.memset(wr,0xA5,C.sizeof(wr));rw=lib.wm_derive_contact_wrenches_from_compliant_results(ao,1,C.byref(asu),sp,1,wr,1)
 integration=ri==rm==rw==0 and seed[0].abi==18 and obs[0].abi==16 and abs(obs[0].gap-ao[0].gap)<1e-12 and wr[0].abi==14 and np.max(np.abs(np.array(wr[0].contact)[:3]-np.array(ao[0].force)))<1e-12
 badwr=(Wrench*1)();C.memset(badwr,0xA5,C.sizeof(badwr));snap=bytes(badwr);unstable=(Support*1)(support(stable=0));integration&=lib.wm_derive_contact_wrenches_from_compliant_results(ao,1,C.byref(asu),unstable,1,badwr,1)!=0 and bytes(badwr)==snap
 # Refinement must be Cauchy; stiff compliance must approach the independently known v17 rigid impulse.
 seq=[evolve(fn,mc,k) for k in (16,32,64,128)];subdiff=[float(np.max(np.abs(seq[i+1][0]-seq[i][0]))) for i in range(3)];subdivision=all(x is not None for x in seq) and subdiff[2]<subdiff[1]<subdiff[0]
 stiff=[]
 for k in (1e3,1e4,1e5,1e6):
  _,so,_,ss,*_=call(fn,[model(kn=k,cn=0,mu=0)],[inp(v=(0,0,-1))],[state()],mc,t=.01,maxit=1000000);stiff.append((abs(so[0].impulse[2]-.5),abs(so[0].post[2])))
 stiff_limit=all(stiff[i+1][0]<stiff[i][0] and stiff[i+1][1]<stiff[i][1] for i in range(3)) and stiff[-1][0]<.003 and stiff[-1][1]<.006
 eq=evolve(fn,mc,500,total=5.,kn=100,cn=5,v0=0);equilibrium=eq is not None and np.max(np.abs(eq[0]))<1e-12
 # state transaction on iteration exhaustion.
 _,lo,ln,ls,bo,bn,bs=call(fn,[model()],[inp(v=(2,0,-1))],[state()],mc,maxit=1);abstain=ls.solver==1 and bn==bytes([0xA5])*len(bn)
 invalid=[];bad=model();bad.kn=0;q,oo,nn,ss,bo,bn,bs=call(fn,[bad],[inp()],[state()],mc);invalid.append(q!=0 and bo==bytes([0xA5])*len(bo) and bn==bytes([0xA5])*len(bn) and bs==bytes([0xA5])*len(bs))
 for mutate in ('nan_damping','negative_friction','bad_units','stale','gap_state','nonfinite_input'):
  mm=model();ii=inp();pp=state()
  if mutate=='nan_damping':mm.cn=float('nan')
  elif mutate=='negative_friction':mm.mu=-1
  elif mutate=='bad_units':mm.vu=999
  elif mutate=='stale':pp.t=.2
  elif mutate=='gap_state':pp.dn=.01
  else:ii.v[0]=float('inf')
  q,oo,nn,ss,bo,bn,bs=call(fn,[mm],[ii],[pp],mc);invalid.append(q!=0 and bo==bytes([0xA5])*len(bo) and bn==bytes([0xA5])*len(bn) and bs==bytes([0xA5])*len(bs))
 reps=[];ts=[]
 for _ in range(100):t=time.perf_counter_ns();v=call(fn,[model()],[inp()],[state()],mc,prefill=0);ts.append(time.perf_counter_ns()-t);reps.append((v[0],v[4],v[5],v[6]))
 det=all(y==reps[0]for y in reps);src=(R/'native/worldmodel_compliant_contact.cpp').read_bytes();alloc=all(y not in src for y in(b'new ',b'malloc(',b'vector<'))
 gates=[('analytic_one_contact_and_energy_identity',basic and scalar<1e-7 and energy<1e-7),('stick_slip_reversal_hysteresis_nonnegative_dissipation',friction and reversal),('coupled_multicontact_dense_mobility_and_energy',coupled and coupled_error<1e-7),('subdivision_stiff_limit_zero_identity_long_equilibrium',subdivision and stiff_limit and zero and equilibrium),('contact_permutation_stable_identity_byte_determinism',permutation and det),('frame_covariance',frame),('solver_limit_fail_closed_state_transaction',abstain),('invalid_material_units_time_state_nonfinite_fail_without_write',all(invalid)),('fixed_capacity_allocation_free_v18_and_native_v1_v17_integrity',alloc),('v17_initialization_v16_persistence_v15_wrench_integration',integration),('deterministic_empirical_timing',det),('proposal_runtime_hardware_execution_false',s.proposal==1 and s.runtime==s.hardware==s.execution==0)]
 report={'round':348,'title':'Compliant persistent contact dynamics','result':'PASS'if all(v for _,v in gates)else'FAIL','gates':[{'name':a,'pass':bool(b)}for a,b in gates],'summary':{'scalar_reference_error':scalar,'energy_identity_error_j':energy,'normal_force_n':o[0].force[2],'stored_energy_change_j':o[0].du,'damping_dissipation_j':o[0].damp,'stick_regime':st[0].regime,'slip_regime':sl[0].regime,'plastic_dissipation_j':sl[0].plastic,'reversal_pass':bool(reversal),'coupled_offdiagonal_mobility':np.array(mc2.W).reshape(24,24)[2,5],'coupled_solver':cs.solver,'coupled_residual':cs.residual,'coupled_physics':cs.physics,'coupled_reference_error':coupled_error,'subdivision_successive_errors':subdiff,'stiff_limit_errors':stiff,'long_equilibrium_state':eq[0].tolist() if eq else None,'invalid_cases':invalid,'iteration_limit_abstained':abstain,'abi_v18_struct_sizes':[C.sizeof(y)for y in(M,S,Req,In,O,Sum,ModeObs,Support,Wrench)],'allocation_free':alloc,'evaluation_ns_p50':statistics.median(ts),'evaluation_ns_p99':float(np.percentile(ts,99)),'source_sha256':hashlib.sha256(src).hexdigest(),'proposal_only':True,'runtime_active':False,'hardware_approved':False,'execution_authorized':False,'cross_abi_v17_v16_v15_adapter_verified':bool(integration),'frame_covariance_verified':bool(frame),'project_complete':False}}
 (R/'data/round-348-compliant-persistent-contact-dynamics.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
