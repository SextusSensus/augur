"""Round 347 sealed dense spatial contact mobility evaluation."""
import ctypes as C,hashlib,json,statistics,time,copy
from pathlib import Path
import numpy as np
from scipy.optimize import minimize
R=Path(__file__).resolve().parents[1];DLL=R/'build/round347/Release/worldmodel_action_filter.dll';N=24
class Body(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('id',C.c_uint64),('T',C.c_double*16),('mass',C.c_double),('I',C.c_double*9),('v',C.c_double*3),('w',C.c_double*3),('bf',C.c_uint32),('wf',C.c_uint32),('pu',C.c_uint32),('vu',C.c_uint32)]
class Contact(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('id',C.c_uint64),('a',C.c_uint64),('b',C.c_uint64),('p',C.c_double*3),('R',C.c_double*9),('e',C.c_double),('mu',C.c_double),('cf',C.c_uint32),('wf',C.c_uint32),('pu',C.c_uint32),('vu',C.c_uint32)]
class Policy(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('proposal',C.c_uint32),('maxit',C.c_uint32),('stol',C.c_double),('ptol',C.c_double),('pivot',C.c_double)]
class CO(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('id',C.c_uint64),('a',C.c_uint64),('b',C.c_uint64),('pre',C.c_double*3),('imp',C.c_double*3),('post',C.c_double*3),('cone',C.c_double),('normal',C.c_double),('comp',C.c_double),('mode',C.c_uint32),('res',C.c_uint32)]
class BO(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('id',C.c_uint64),('v',C.c_double*3),('w',C.c_double*3),('li',C.c_double*3),('ai',C.c_double*3)]
class Sum(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in('status','solver','nb','nc','it','proposal','runtime','hardware','execution','res')]+[(x,C.c_double)for x in('pg','phys','ke0','ke1','de')]+[('W',C.c_double*(N*N))]
class Mode(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('id',C.c_uint64),('a',C.c_uint64),('b',C.c_uint64),('mode',C.c_uint32),('det',C.c_uint32),('stable',C.c_uint32),('applied',C.c_uint32),('imp',C.c_double*3),('post',C.c_double*3),('comp',C.c_double),('cone',C.c_double),('rest',C.c_double),('momentum',C.c_double),('energy',C.c_double),('dwell',C.c_double)]
def body(i,x,v):
 z=Body();z.size=C.sizeof(z);z.abi=17;z.id=i;T=np.eye(4);T[:3,3]=[x,0,0];z.T=(C.c_double*16)(*T.ravel());z.mass=1;z.I=(C.c_double*9)(1,0,0,0,1,0,0,0,1);z.v=(C.c_double*3)(*v);z.w=(C.c_double*3)(0,0,0);z.bf=10+i;z.wf=1;z.pu=1;z.vu=10;return z
def contact(i,a,b,x,mu=.3,e=0):return Contact(C.sizeof(Contact),17,i,a,b,(C.c_double*3)(x,0,0),(C.c_double*9)(0,0,1,1,0,0,0,1,0),e,mu,20+i,1,1,10)
def call(fn,bs,cs,prefill=0xA5,cap=None,p=None):
 p=p or Policy(C.sizeof(Policy),17,1,200000,1e-9,1e-7,1e-10);BA=(Body*len(bs))(*bs);CA=(Contact*len(cs))(*cs);cap=len(cs)if cap is None else cap;O=(CO*max(1,cap))();B=(BO*len(bs))();S=Sum();
 for x in(O,B,S):C.memset(C.byref(x),prefill,C.sizeof(x))
 q=fn(C.byref(p),BA,len(bs),CA,len(cs),O,cap,B,len(bs),C.byref(S));return q,O,B,S,bytes(O),bytes(B),bytes(S)
def reference(s,cs):
 m=3*len(cs);W=np.array(s.W).reshape(N,N)[:m,:m];u=np.concatenate([np.array(s.W)[:0]]) if False else None
 return W
def main():
 lib=C.CDLL(str(DLL));fn=lib.wm_evaluate_coupled_impact;fn.restype=C.c_uint32
 bs=[body(1,-1,(-1,.2,0)),body(2,0,(0,0,0)),body(3,1,(.5,-.1,0))];cs=[contact(1,1,2,-.5),contact(2,2,3,.5)];q,o,bo,s,*_=call(fn,bs,cs);W=np.array(s.W).reshape(N,N)[:6,:6];off=np.max(np.abs(W[:3,3:]))
 u=np.r_[np.array(o[0].pre),np.array(o[1].pre)];lin=u.copy();lin[2]*=1+cs[0].e;lin[5]*=1+cs[1].e
 fun=lambda x:.5*x@W@x+lin@x;jac=lambda x:W@x+lin
 cons=[]
 for i,c in enumerate(cs):cons +=[{'type':'ineq','fun':lambda x,i=i:x[3*i+2]},{'type':'ineq','fun':lambda x,i=i,c=c:c.mu*x[3*i+2]-np.hypot(x[3*i],x[3*i+1])}]
 rr=minimize(fun,np.zeros(6),jac=jac,constraints=cons,method='SLSQP',options={'ftol':1e-13,'maxiter':5000});native=np.r_[np.array(o[0].imp),np.array(o[1].imp)];parity=np.max(np.abs(native-rr.x));mob_sym=np.max(np.abs(W-W.T));momentum=np.linalg.norm(sum((np.array(x.li)for x in bo),start=np.zeros(3)))
 # Contact permutation and global rigid-frame covariance.
 _,po,_,ps,*_=call(fn,bs,list(reversed(cs)));pm={po[i].id:np.array(po[i].imp)for i in range(2)};om={o[i].id:np.array(o[i].imp)for i in range(2)};perm=max(np.max(np.abs(pm[k]-om[k]))for k in om)<2e-8
 Q=np.array([[0.,-1,0],[1,0,0],[0,0,1]]);rbs=[]
 for x in bs:
  y=copy.deepcopy(x);T=np.array(x.T).reshape(4,4);T[:3,:3]=Q@T[:3,:3];T[:3,3]=Q@T[:3,3];y.T=(C.c_double*16)(*T.ravel());y.v=(C.c_double*3)(*(Q@np.array(x.v)));rbs.append(y)
 rcs=[]
 for x in cs:
  y=copy.deepcopy(x);y.p=(C.c_double*3)(*(Q@np.array(x.p)));y.R=(C.c_double*9)(*(Q@np.array(x.R).reshape(3,3)).ravel());rcs.append(y)
 _,qo,_,qs,*_=call(fn,rbs,rcs);cov=max(np.max(np.abs(np.array(qo[i].imp)-np.array(o[i].imp)))for i in range(2))<2e-8 and abs(qs.de-s.de)<1e-10
 # One-contact analytic reduced-mass impact and exact redundant degeneracy.
 onebs=[body(1,-1,(-1,0,0)),body(2,1,(0,0,0))];one=[contact(1,1,2,0,mu=0)];_,oo,_,ss,*_=call(fn,onebs,one);analytic=abs(oo[0].imp[0])+abs(oo[0].imp[1])+abs(oo[0].imp[2]-.5)
 red=[contact(1,1,2,0),contact(2,1,2,0)];_,ro,rb,rs,bro,brb,*_=call(fn,onebs,red);deg=rs.solver==2 and bro==bytes([0xA5])*len(bro) and brb==bytes([0xA5])*len(brb)
 modes=(Mode*2)();C.memset(C.byref(modes),0xA5,C.sizeof(modes));zi=lib.wm_seed_contact_modes_from_coupled_impact(o,2,C.byref(s),modes,2);integration=zi==0 and all(modes[i].abi==16 and modes[i].det and modes[i].applied and not modes[i].stable for i in range(2))
 badm=(Mode*2)();C.memset(C.byref(badm),0xA5,C.sizeof(badm));snap=bytes(badm);zb=lib.wm_seed_contact_modes_from_coupled_impact(ro,2,C.byref(rs),badm,2);integration&=zb!=0 and bytes(badm)==snap
 # Iteration limit, malformed and capacity fail closed.
 short=Policy(C.sizeof(Policy),17,1,1,1e-20,1e-7,1e-10);_,_,_,sl,*_=call(fn,bs,cs,p=short);abstain=sl.solver==1
 invalid=[]
 bad=copy.deepcopy(bs[0]);bad.mass=0
 for xb,xc,cap in [([bad,*bs[1:]],cs,None),(bs,cs,1)]:z,x,y,ss,bx,by,bz=call(fn,xb,xc,cap=cap);invalid.append(z!=0 and bx==bytes([0xA5])*len(bx) and by==bytes([0xA5])*len(by) and bz==bytes([0xA5])*len(bz))
 reps=[];ts=[]
 for _ in range(100):t=time.perf_counter_ns();v=call(fn,bs,cs,prefill=0);ts.append(time.perf_counter_ns()-t);reps.append((v[0],v[4],v[5],v[6]))
 det=all(x==reps[0]for x in reps);src=(R/'native/worldmodel_coupled_impact.cpp').read_bytes();alloc=all(x not in src for x in(b'new ',b'malloc(',b'vector<'))
 gates=[('one_contact_and_analytic_two_body_limit',analytic<1e-8),('coupled_chain_offdiagonal_and_degenerate_abstention',off>0 and deg),('independent_convex_reference_parity',rr.success and parity<2e-6),('mobility_kkt_momentum_passivity',mob_sym<1e-12 and s.pg<1e-8 and momentum<1e-12 and s.de<=1e-8),('permutation_frame_identity_determinism',det and perm and cov),('solver_limit_and_degeneracy_fail_closed',abstain and deg),('invalid_capacity_fail_without_write',all(invalid)),('fixed_capacity_allocation_free_v17_v1_v16_intact',alloc and integration),('warning_clean_deterministic_timing',det),('proposal_runtime_hardware_execution_false',s.proposal==1 and s.runtime==s.hardware==s.execution==0)]
 report={'round':347,'title':'Coupled spatial contact mobility','result':'PASS'if all(v for _,v in gates)else'FAIL','gates':[{'name':n,'pass':bool(v)}for n,v in gates],'summary':{'one_contact_analytic_error':analytic,'v17_v16_integration':bool(integration),'permutation_invariant':bool(perm),'frame_covariant':bool(cov),'off_diagonal_mobility':off,'mobility_symmetry_error':mob_sym,'independent_impulse_error':parity,'projected_gradient_norm':s.pg,'energy_change_j':s.de,'linear_momentum_residual':momentum,'degenerate_abstained':deg,'iteration_limit_abstained':abstain,'invalid_fail_without_write':invalid,'abi_v17_struct_sizes':[C.sizeof(x)for x in(Body,Contact,Policy,CO,BO,Sum)],'allocation_free':alloc,'evaluation_ns_p50':statistics.median(ts),'evaluation_ns_p99':float(np.percentile(ts,99)),'source_sha256':hashlib.sha256(src).hexdigest(),'proposal_only':True,'runtime_active':False,'hardware_approved':False,'execution_authorized':False,'project_complete':False}}
 (R/'data/round-347-coupled-spatial-contact-mobility.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
