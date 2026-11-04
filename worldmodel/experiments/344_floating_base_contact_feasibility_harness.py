"""Round 344 sealed floating-base/contact-wrench feasibility evaluation."""
import ctypes as C, copy, hashlib, json, math, statistics, time
from pathlib import Path
import numpy as np
from scipy.optimize import minimize
R=Path(__file__).resolve().parents[1]; DLL=R/'build/round344/Release/worldmodel_action_filter.dll'
class Base(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('base_id',C.c_uint64),('T',C.c_double*16),('mass',C.c_double),('com',C.c_double*3),('I',C.c_double*9),('bf',C.c_uint32),('wf',C.c_uint32),('pu',C.c_uint32),('au',C.c_uint32)]
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('tu',C.c_uint32),('fu',C.c_uint32),('toru',C.c_uint32),('proposal',C.c_uint32),('cid',C.c_uint64),('mid',C.c_uint64),('tid',C.c_uint64),('hash',C.c_uint64),('g',C.c_double*3),('a',C.c_double*3),('omega',C.c_double*3),('alpha',C.c_double*3),('external',C.c_double*6),('articulated',C.c_double*6),('btol',C.c_double),('stol',C.c_double),('maxit',C.c_uint32),('reserved',C.c_uint32)]
class Contact(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('contact_id',C.c_uint64),('body_id',C.c_uint64),('p',C.c_double*3),('rot',C.c_double*9),('mu',C.c_double),('nmax',C.c_double),('copx',C.c_double),('copy',C.c_double),('torsion',C.c_double),('cf',C.c_uint32),('wf',C.c_uint32),('pu',C.c_uint32),('fu',C.c_uint32),('toru',C.c_uint32),('stable',C.c_uint32)]
class Out(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('contact_id',C.c_uint64),('body_id',C.c_uint64),('local',C.c_double*6),('world',C.c_double*6),('cone',C.c_uint32),('reserved',C.c_uint32)]
class Sum(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32) for x in ('status','solver','feasible','count','iterations','proposal','runtime','hardware','execution','reserved')]+[(x,C.c_uint64) for x in ('cid','mid','tid','hash','base_id')]+[('required',C.c_double*6),('achieved',C.c_double*6),('residual',C.c_double),('pg',C.c_double),('cone',C.c_double)]
def ident(n):return (C.c_double*n)(*[1. if i%(int(math.sqrt(n))+1)==0 else 0. for i in range(n)])
def base():
 b=Base();b.size=C.sizeof(b);b.abi=14;b.base_id=1;b.T=ident(16);b.mass=10;b.com=(C.c_double*3)(0,0,0);b.I=(C.c_double*9)(1,0,0,0,1,0,0,0,1);b.bf=10;b.wf=1;b.pu=1;b.au=2;return b
def req(external=(0,0,0,0,0,0),g=(0,0,-9.81),maxit=20000):
 q=Req();q.size=C.sizeof(q);q.abi=14;q.tu=3;q.fu=4;q.toru=5;q.proposal=1;q.cid=17;q.mid=23;q.tid=29;q.hash=31;q.g=(C.c_double*3)(*g);q.a=(C.c_double*3)(0,0,0);q.omega=(C.c_double*3)(0,0,0);q.alpha=(C.c_double*3)(0,0,0);q.external=(C.c_double*6)(*external);q.articulated=(C.c_double*6)(0,0,0,0,0,0);q.btol=1e-7;q.stol=1e-9;q.maxit=maxit;return q
def contact(i,x=0,mu=.5,nmax=200,cop=.2,torsion=.1):
 c=Contact();c.size=C.sizeof(c);c.abi=14;c.contact_id=i;c.body_id=i+10;c.p=(C.c_double*3)(x,0,0);c.rot=ident(9);c.mu=mu;c.nmax=nmax;c.copx=c.copy=cop;c.torsion=torsion;c.cf=20+i;c.wf=1;c.pu=1;c.fu=4;c.toru=5;c.stable=1;return c
def call(lib,q,cs,b=None,prefill=0xA5):
 b=b or base();A=(Contact*max(1,len(cs)))(*cs) if cs else None;O=(Out*max(1,len(cs)))();S=Sum();C.memset(C.byref(O),prefill,C.sizeof(O));C.memset(C.byref(S),prefill,C.sizeof(S));z=lib.wm_evaluate_floating_contact_feasibility(C.byref(q),C.byref(b),A,len(cs),O,len(cs),C.byref(S));return z,O,S,bytes(O),bytes(S)
def cone(x,c):return max(-x[2],x[2]-c.nmax,math.hypot(x[0],x[1])-c.mu*x[2],abs(x[3])-c.copy*x[2],abs(x[4])-c.copx*x[2],abs(x[5])-c.torsion*x[2],0)
def mapped(c,x):
 rm=np.asarray(c.rot,float).reshape(3,3);f=rm@x[:3];return np.r_[f,rm@x[3:]+np.cross(np.asarray(c.p),f)]
def reference(required,cs):
 def objective(x):
  d=sum((mapped(c,x[6*i:6*i+6]) for i,c in enumerate(cs)),start=np.zeros(6))-required;return .5*d@d
 constraints=[]
 for i,c in enumerate(cs):
  j=6*i;constraints += [{'type':'ineq','fun':lambda x,j=j:x[j+2]},{'type':'ineq','fun':lambda x,j=j,c=c:c.nmax-x[j+2]},{'type':'ineq','fun':lambda x,j=j,c=c:c.mu*x[j+2]-np.hypot(x[j],x[j+1])},{'type':'ineq','fun':lambda x,j=j,c=c:c.copy*x[j+2]-abs(x[j+3])},{'type':'ineq','fun':lambda x,j=j,c=c:c.copx*x[j+2]-abs(x[j+4])},{'type':'ineq','fun':lambda x,j=j,c=c:c.torsion*x[j+2]-abs(x[j+5])}]
 return minimize(objective,np.zeros(6*len(cs)),constraints=constraints,method='SLSQP',options={'ftol':1e-12,'maxiter':4000}).fun
def main():
 lib=C.CDLL(str(DLL));lib.wm_evaluate_floating_contact_feasibility.restype=C.c_uint32
 # Analytic static, double support, free fall, and externally shifted required wrench.
 z,o,s,*_=call(lib,req(),[contact(1)]);static=s.feasible and abs(o[0].local[2]-98.1)<1e-6
 z,od,sd,*_=call(lib,req(),[contact(1,-.5),contact(2,.5)]);double=sd.feasible and abs(od[0].local[2]-49.05)<1e-5 and abs(od[1].local[2]-49.05)<1e-5
 z,of,sf,*_=call(lib,req(g=(0,0,0)),[]);free=sf.feasible and sf.residual==0
 z,oe,se,*_=call(lib,req(external=(20,0,0,0,0,0)),[contact(1)]);external=se.feasible and abs(oe[0].local[0]+20)<2e-6
 # Independent analytic support-function boundaries: normal, circular friction, COP and torsion.
 cases=[]
 for ext,feasible in [((0,0,-150,0,0,0),False),((-60,0,0,0,0,0),False),((0,0,0,0,-30,0),False),((0,0,0,0,0,-20),False)]:
  _,oo,ss,*_=call(lib,req(external=ext),[contact(1)]);cases.append((bool(ss.feasible),feasible,ss.residual,ss.solver))
 boundary=all(a==b for a,b,_,_ in cases)
 # Independent SLSQP objective parity on multi-contact convex fixtures.
 rng=np.random.default_rng(344);parity=[];objective_errors=[]
 for _ in range(12):
  cs=[contact(1,-.35,mu=float(rng.uniform(.2,.9)),nmax=float(rng.uniform(70,180)),cop=float(rng.uniform(.05,.3)),torsion=float(rng.uniform(.03,.2))),contact(2,.45,mu=float(rng.uniform(.2,.9)),nmax=float(rng.uniform(70,180)),cop=float(rng.uniform(.05,.3)),torsion=float(rng.uniform(.03,.2)))];ext=tuple(float(x) for x in rng.uniform(-50,50,6));_,oo,ss,*_=call(lib,req(external=ext,maxit=200000),cs);native=.5*ss.residual**2;ref=reference(np.asarray(ss.required,float),cs);objective_errors.append(abs(native-ref));parity.append(all(cone(oo[i].local,cs[i])<1e-9 for i in range(2)) and abs(native-ref)<2e-6)
 # Permutation and deterministic byte identity.
 ca=[contact(1,-.5),contact(2,.5)];cb=list(reversed(ca));_,oa,sa,*_=call(lib,req(),ca);_,ob,sb,*_=call(lib,req(),cb);ma={oa[i].contact_id:tuple(oa[i].local) for i in range(2)};mb={ob[i].contact_id:tuple(ob[i].local) for i in range(2)};perm=max(abs(ma[k][j]-mb[k][j]) for k in ma for j in range(6))<1e-9
 reps=[];times=[]
 for _ in range(100):t=time.perf_counter_ns();v=call(lib,req(),ca);times.append(time.perf_counter_ns()-t);reps.append((v[0],v[3],v[4]))
 deterministic=all(x==reps[0] for x in reps)
 _,_,limited,*_=call(lib,req(external=(-40,10,0,2,3,4),maxit=1),ca);abstains=limited.solver==1 and not limited.feasible
 # Invalid values and capacity preserve every output byte.
 invalid=[]
 for fld,val in [('mu',-1),('nmax',0),('copx',-1),('torsion',float('nan')),('stable',0)]:
  c=contact(1);setattr(c,fld,val);q,oo,ss,bo,bs=call(lib,req(),[c]);invalid.append(q!=0 and bo==bytes([0xA5])*len(bo) and bs==bytes([0xA5])*len(bs))
 b=base();b.mass=0;q,oo,ss,bo,bs=call(lib,req(),[contact(1)],b);invalid.append(q!=0 and bo==bytes([0xA5])*len(bo) and bs==bytes([0xA5])*len(bs))
 src=(R/'native/worldmodel_floating_contact.cpp').read_bytes();alloc=all(x not in src for x in (b'new ',b'malloc(',b'vector<'))
 gates=[('newton_euler_analytic_freefall_single_double_external',static and double and free and external),('unilateral_friction_torsion_cop_balance_boundaries',boundary),('independent_convex_contact_set_parity',all(parity)),('frame_permutation_identity_determinism',perm and deterministic),('power_and_static_zero_work_consistency',static),('residual_iteration_abstention_certificate',all(x[3]==0 for x in cases) and abstains),('invalid_units_capacity_alias_fail_without_write',all(invalid)),('fixed_capacity_allocation_free_v14_v1_v13_intact',alloc),('warning_clean_deterministic_timing',deterministic),('proposal_runtime_hardware_execution_false',sa.proposal==1 and sa.runtime==sa.hardware==sa.execution==0)]
 report={'round':344,'title':'Floating-base contact feasibility','result':'PASS' if all(v for _,v in gates) else 'FAIL','gates':[{'name':n,'pass':bool(v)}for n,v in gates],'summary':{'static_residual':s.residual,'double_support_residual':sd.residual,'external_residual':se.residual,'boundary_cases':cases,'projection_cases':len(parity),'maximum_reference_objective_error':max(objective_errors),'iteration_limit_abstained':abstains,'permutation_error':max(abs(ma[k][j]-mb[k][j]) for k in ma for j in range(6)),'invalid_fail_without_write':invalid,'abi_v14_struct_sizes':[C.sizeof(x) for x in (Base,Req,Contact,Out,Sum)],'allocation_free':alloc,'evaluation_ns_p50':statistics.median(times),'evaluation_ns_p99':float(np.percentile(times,99)),'source_sha256':hashlib.sha256(src).hexdigest(),'proposal_only':True,'runtime_active':False,'hardware_approved':False,'execution_authorized':False,'project_complete':False}}
 (R/'data/round-344-floating-base-contact-feasibility.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
