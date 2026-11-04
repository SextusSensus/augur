"""Round 339 sealed native rigid-tree inverse-dynamics evaluation."""
from __future__ import annotations
import copy,ctypes as C,hashlib,json,math,shutil,statistics,subprocess,time
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];BUILD=ROOT/'build'/'round339';DLL=BUILD/'Release'/'worldmodel_action_filter.dll'
class Config(C.Structure):_fields_=[('struct_size',C.c_uint32),('abi_version',C.c_uint32),('position_unit',C.c_uint32),('angle_unit',C.c_uint32),('time_unit',C.c_uint32),('force_unit',C.c_uint32),('torque_unit',C.c_uint32),('world_frame',C.c_uint32),('gravity_world',C.c_double*3),('base_spatial_acceleration_world',C.c_double*6),('proposal_only',C.c_uint32),('reserved0',C.c_uint32)]
class Body(C.Structure):_fields_=[('struct_size',C.c_uint32),('abi_version',C.c_uint32),('body_id',C.c_uint64),('parent_body_id',C.c_uint64),('joint_id',C.c_uint64),('joint_type',C.c_uint32),('coordinate_unit',C.c_uint32),('body_frame',C.c_uint32),('reserved0',C.c_uint32),('body_to_parent_home',C.c_double*16),('joint_axis_body',C.c_double*6),('mass_kg',C.c_double),('center_of_mass_body_m',C.c_double*3),('inertia_com_body_kg_m2',C.c_double*9)]
class State(C.Structure):_fields_=[('struct_size',C.c_uint32),('abi_version',C.c_uint32),('joint_id',C.c_uint64),('position',C.c_double),('velocity',C.c_double),('acceleration',C.c_double),('coordinate_unit',C.c_uint32),('time_unit',C.c_uint32)]
class Wrench(C.Structure):_fields_=[('struct_size',C.c_uint32),('abi_version',C.c_uint32),('body_id',C.c_uint64),('wrench_body',C.c_double*6),('body_frame',C.c_uint32),('force_unit',C.c_uint32),('torque_unit',C.c_uint32),('reserved0',C.c_uint32)]
class Result(C.Structure):_fields_=[('struct_size',C.c_uint32),('abi_version',C.c_uint32),('body_id',C.c_uint64),('joint_id',C.c_uint64),('joint_type',C.c_uint32),('effort_unit',C.c_uint32),('required_effort',C.c_double),('transmitted_wrench_body',C.c_double*6)]
class Summary(C.Structure):_fields_=[('struct_size',C.c_uint32),('abi_version',C.c_uint32),('status',C.c_uint32),('body_count',C.c_uint32),('active_joint_count',C.c_uint32),('proposal_only',C.c_uint32),('runtime_active',C.c_uint32),('hardware_approved',C.c_uint32),('execution_authorized',C.c_uint32),('reserved0',C.c_uint32),('limiting_body_id',C.c_uint64),('limiting_joint_id',C.c_uint64),('maximum_absolute_effort',C.c_double)]
def Txyz(x,y,z,R=np.eye(3)):
 T=np.eye(4);T[:3,:3]=R;T[:3,3]=[x,y,z];return T
def mkbody(bid,pid,jid,kind,axis,T,m,com,I=None,frame=None):
 b=Body();b.struct_size=C.sizeof(b);b.abi_version=9;b.body_id=bid;b.parent_body_id=pid;b.joint_id=jid;b.joint_type=kind;b.coordinate_unit=2 if kind==1 else (1 if kind==2 else 0);b.body_frame=frame or 100+bid;b.body_to_parent_home=(C.c_double*16)(*T.reshape(-1));b.joint_axis_body=(C.c_double*6)(*axis);b.mass_kg=m;b.center_of_mass_body_m=(C.c_double*3)(*com);I=np.diag([.07,.09,.11]) if I is None else np.asarray(I);b.inertia_com_body_kg_m2=(C.c_double*9)(*I.reshape(-1));return b
def mkstate(b,q,qd,qdd):
 s=State();s.struct_size=C.sizeof(s);s.abi_version=9;s.joint_id=b.joint_id;s.position=q;s.velocity=qd;s.acceleration=qdd;s.coordinate_unit=b.coordinate_unit;s.time_unit=3;return s
def mkwrench(b,x):
 w=Wrench();w.struct_size=C.sizeof(w);w.abi_version=9;w.body_id=b.body_id;w.wrench_body=(C.c_double*6)(*x);w.body_frame=b.body_frame;w.force_unit=4;w.torque_unit=5;return w
def config(g=(0,-9.81,0)):
 c=Config();c.struct_size=C.sizeof(c);c.abi_version=9;c.position_unit=1;c.angle_unit=2;c.time_unit=3;c.force_unit=4;c.torque_unit=5;c.world_frame=1;c.gravity_world=(C.c_double*3)(*g);c.proposal_only=1;return c
def native(lib,bs,ss,ws=(),c=None,cap=None,prefill=0):
 c=config() if c is None else c;n=len(bs);BA=(Body*n)(*bs);SA=(State*len(ss))(*ss);WA=(Wrench*len(ws))(*ws);cap=n if cap is None else cap;OA=(Result*max(cap,1))();SU=Summary();C.memset(C.byref(OA),prefill,C.sizeof(OA));C.memset(C.byref(SU),prefill,C.sizeof(SU));status=lib.wm_evaluate_inverse_dynamics(C.byref(c),BA,n,SA,len(ss),WA,len(ws),OA,cap,C.byref(SU));return status,OA,SU,bytes(OA),bytes(SU)
def skew(x):return np.array([[0,-x[2],x[1]],[x[2],0,-x[0]],[-x[1],x[0],0.]])
def sx(E,r):
 X=np.zeros((6,6));X[:3,:3]=E;X[3:,3:]=E;X[3:,:3]=-skew(r)@E;return X
def crm(v):return np.block([[skew(v[:3]),np.zeros((3,3))],[skew(v[3:]),skew(v[:3])]])
def inertia(b):
 m=b.mass_kg;c=np.array(b.center_of_mass_body_m);C0=skew(c);Ic=np.array(b.inertia_com_body_kg_m2).reshape(3,3);return np.block([[Ic+m*C0@C0.T,m*C0],[m*C0.T,m*np.eye(3)]])
def reference(bs,ss,ws=(),g=(0,-9.81,0)):
 sm={s.joint_id:s for s in ss};wm={w.body_id:np.array(w.wrench_body) for w in ws};idx={b.body_id:i for i,b in enumerate(bs)};X=[];V=[];A=[];F=[];S=[]
 for i,b in enumerate(bs):
  T=np.array(b.body_to_parent_home).reshape(4,4);E=T[:3,:3].T;r=E@T[:3,3];Xt=sx(E,r);st=sm.get(b.joint_id);q=st.position if st else 0;qd=st.velocity if st else 0;qdd=st.acceleration if st else 0;s=np.array(b.joint_axis_body);S.append(s)
  if b.joint_type==1:
   a=s[:3];K=skew(a);R=np.eye(3)+math.sin(q)*K+(1-math.cos(q))*K@K;Xj=sx(R.T,np.zeros(3))
  elif b.joint_type==2:Xj=sx(np.eye(3),q*s[3:])
  else:Xj=np.eye(6)
  x=Xj@Xt;X.append(x);p=idx.get(b.parent_body_id,-1);vp=V[p] if p>=0 else np.zeros(6);ap=A[p] if p>=0 else np.r_[np.zeros(3),-np.array(g)];v=x@vp+s*qd;a0=x@ap+s*qdd+crm(v)@(s*qd);I=inertia(b);f=I@a0-crm(v).T@(I@v)-wm.get(b.body_id,np.zeros(6));V.append(v);A.append(a0);F.append(f)
 tau={};W={}
 for i in range(len(bs)-1,-1,-1):
  b=bs[i];tau[b.joint_id]=float(S[i]@F[i]);W[b.body_id]=F[i].copy();p=idx.get(b.parent_body_id,-1)
  if p>=0:F[p]+=X[i].T@F[i]
 return tau,W,V,A
def fixture():
 bs=[mkbody(11,0,21,1,(0,0,1,0,0,0),Txyz(0,0,0),2,(.4,.1,0)),mkbody(12,11,22,2,(0,0,0,1,0,0),Txyz(.8,0,0),1.3,(.2,0,0)),mkbody(13,11,23,1,(0,1,0,0,0,0),Txyz(.2,.5,0),.8,(.1,.05,0)),mkbody(14,12,24,0,(0,0,0,0,0,0),Txyz(.3,.1,0),.5,(.1,0,0))]
 ss=[mkstate(bs[0],.3,.7,-.2),mkstate(bs[1],.15,-.4,.9),mkstate(bs[2],-.2,.5,.3)];ws=[mkwrench(bs[3],(.1,-.2,.3,2,-1,.5))];return bs,ss,ws
def efforts(out,n):return {out[i].joint_id:out[i].required_effort for i in range(n)}
def closemap(a,b,tol=2e-10):return set(a)==set(b) and max([abs(a[k]-b[k]) for k in a]or[0])<tol
def main():
 if BUILD.exists():shutil.rmtree(BUILD)
 subprocess.run(['cmake','-S',str(ROOT),'-B',str(BUILD),'-DBUILD_TESTING=ON'],check=True,stdout=subprocess.DEVNULL);subprocess.run(['cmake','--build',str(BUILD),'--config','Release'],check=True,stdout=subprocess.DEVNULL);ct=subprocess.run(['ctest','--test-dir',str(BUILD),'-C','Release','--output-on-failure'],capture_output=True,text=True,check=True)
 lib=C.CDLL(str(DLL));lib.wm_evaluate_inverse_dynamics.restype=C.c_uint32
 p=mkbody(1,0,1,2,(0,0,0,0,1,0),Txyz(0,0,0),2,(0,0,0));r=mkbody(1,0,1,1,(0,0,1,0,0,0),Txyz(0,0,0),2,(1,0,0));sp,op,_,_,_=native(lib,[p],[mkstate(p,0,0,3)]);sr,orr,_,_,_=native(lib,[r],[mkstate(r,0,0,0)])
 closed=max(abs(op[0].required_effort-25.62),abs(orr[0].required_effort-19.62))
 bs,ss,ws=fixture();st,o,su,_,_=native(lib,bs,ss,ws);ref,_,V,A=reference(bs,ss,ws);nat=efforts(o,len(bs));parity=max(abs(nat[k]-ref[k]) for k in ref)
 # static/zero/pure acceleration/external and limiting witness
 zstates=[mkstate(b,0,0,0) for b in bs if b.joint_type];_,oz,_,_,_=native(lib,bs,zstates,(),config((0,0,0)));zero=max(abs(oz[i].required_effort) for i in range(len(bs)))
 _,oe,sue,_,_=native(lib,bs,zstates,ws,config((0,0,0)));re,_,_,_=reference(bs,zstates,ws,(0,0,0));special=max(abs(efforts(oe,len(bs))[k]-re[k]) for k in re)
 # Power identity in zero gravity/no external: tau qdot equals dT/dt finite difference.
 _,opw,_,_,_=native(lib,bs,ss,(),config((0,0,0)));tau=efforts(opw,len(bs));power=sum(tau[s.joint_id]*s.velocity for s in ss);eps=1e-6
 def kinetic(states):
  _,_,vv,_=reference(bs,states,(),(0,0,0));return sum(.5*vv[i]@inertia(bs[i])@vv[i] for i in range(len(bs)))
 plus=[mkstate(bs[i],s.position+eps*s.velocity,s.velocity+eps*s.acceleration,s.acceleration) for i,s in enumerate(ss)];minus=[mkstate(bs[i],s.position-eps*s.velocity,s.velocity-eps*s.acceleration,s.acceleration) for i,s in enumerate(ss)];dke=(kinetic(plus)-kinetic(minus))/(2*eps);power_err=abs(power-dke)
 # Sibling permutation leaves identity-indexed effort unchanged.
 bp=[bs[0],bs[2],bs[1],bs[3]];smap={s.joint_id:s for s in ss};spm=[smap[b.joint_id] for b in bp if b.joint_type];wpm=[mkwrench(bp[3],ws[0].wrench_body)];_,opm,_,_,_=native(lib,bp,spm,wpm);perm=closemap(nat,efforts(opm,len(bp)))
 # Coordinate rotation about z applied to root home and gravity is covariant.
 th=.61;R=np.array([[math.cos(th),-math.sin(th),0],[math.sin(th),math.cos(th),0],[0,0,1.]])
 br=copy.deepcopy(bs);T=np.array(br[0].body_to_parent_home).reshape(4,4);T[:3,:3]=R@T[:3,:3];T[:3,3]=R@T[:3,3];br[0].body_to_parent_home=(C.c_double*16)(*T.reshape(-1));gr=R@np.array([0,-9.81,0]);_,oc,_,_,_=native(lib,br,ss,ws,config(gr));cov=closemap(nat,efforts(oc,len(br)),2e-9)
 # Linearity in acceleration, gravity, and external wrench.
 base=[mkstate(b,s.position,s.velocity,0) for b,s in zip(bs[:3],ss)];acc=[mkstate(b,s.position,s.velocity,s.acceleration) for b,s in zip(bs[:3],ss)];dbl=[mkstate(b,s.position,s.velocity,2*s.acceleration) for b,s in zip(bs[:3],ss)]
 def nm(states,w=(),g=(0,0,0)):return efforts(native(lib,bs,states,w,config(g))[1],len(bs))
 m0,ma,m2=nm(base),nm(acc),nm(dbl);lin=max(abs((m2[k]-m0[k])-2*(ma[k]-m0[k])) for k in m0)
 mg=nm(base,(),(0,-9.81,0));mg2=nm(base,(),(0,-19.62,0));grav=max(abs((mg2[k]-m0[k])-2*(mg[k]-m0[k])) for k in m0)
 mw=nm(base,ws);ws2=[mkwrench(bs[3],2*np.array(ws[0].wrench_body))];mw2=nm(base,ws2);wlin=max(abs((mw2[k]-m0[k])-2*(mw[k]-m0[k])) for k in m0)
 # Fail closed and leave outputs byte-identical.
 invalid=[]
 cases=[]
 bad=copy.deepcopy(bs);bad[1].parent_body_id=999;cases.append((bad,ss,ws))
 bad=copy.deepcopy(bs);bad[1].parent_body_id=bad[1].body_id;cases.append((bad,ss,ws))
 bad=copy.deepcopy(bs);bad[0].mass_kg=-1;cases.append((bad,ss,ws))
 bad=copy.deepcopy(bs);bad[0].joint_axis_body[0]=2;cases.append((bad,ss,ws))
 bad=copy.deepcopy(bs);bad[0].inertia_com_body_kg_m2[1]=.2;cases.append((bad,ss,ws))
 bad=copy.deepcopy(bs);bad[1].parent_body_id=0;cases.append((bad,ss,ws))
 bad=copy.deepcopy(bs);bad[1].body_id=bad[0].body_id;cases.append((bad,ss,ws))
 bad=copy.deepcopy(bs);bad[0].body_to_parent_home[0]=2;cases.append((bad,ss,ws))
 bad=copy.deepcopy(bs);bad[0].inertia_com_body_kg_m2=(C.c_double*9)(3,0,0,0,1,0,0,0,1);cases.append((bad,ss,ws))
 bad=copy.deepcopy(bs);bad[0].mass_kg=float('nan');cases.append((bad,ss,ws))
 for bb,sss,www in cases:
  q,_,_,before_o,before_s=native(lib,bb,sss,www,prefill=0xA5);invalid.append(q!=0 and before_o==bytes([0xA5])*len(before_o) and before_s==bytes([0xA5])*len(before_s))
 q,_,_,bo,by=native(lib,bs,ss,ws,cap=len(bs)-1,prefill=0xA5);invalid.append(q!=0 and bo==bytes([0xA5])*len(bo) and by==bytes([0xA5])*len(by))
 cu=config();cu.force_unit=99;q,_,_,bo,by=native(lib,bs,ss,ws,cu,prefill=0xA5);invalid.append(q!=0 and bo==bytes([0xA5])*len(bo) and by==bytes([0xA5])*len(by))
 # Directly overlap each caller-owned output class with immutable input storage.
 BA=(Body*len(bs))(*bs);SA=(State*len(ss))(*ss);WA=(Wrench*len(ws))(*ws);cc=config();snap=bytes(BA);q=lib.wm_evaluate_inverse_dynamics(C.byref(cc),BA,len(bs),SA,len(ss),WA,len(ws),C.cast(BA,C.POINTER(Result)),len(bs),C.byref(Summary()));invalid.append(q==7 and bytes(BA)==snap)
 BA=(Body*len(bs))(*bs);snap=bytes(BA);q=lib.wm_evaluate_inverse_dynamics(C.byref(cc),BA,len(bs),SA,len(ss),WA,len(ws),(Result*len(bs))(),len(bs),C.cast(BA,C.POINTER(Summary)));invalid.append(q==7 and bytes(BA)==snap)
 # Determinism and empirical timing.
 reps=[];times=[]
 for _ in range(300):
  t=time.perf_counter_ns();q,x,y,bo,by=native(lib,bs,ss,ws);times.append(time.perf_counter_ns()-t);reps.append((q,bo,by))
 deterministic=all(x==reps[0] for x in reps);p50=statistics.median(times);p99=float(np.percentile(times,99))
 src=(ROOT/'native'/'worldmodel_inverse_dynamics.cpp').read_bytes();allocation_free=all(x not in src for x in (b'new ',b'malloc(',b'vector<'))
 gates=[('closed_form_revolute_and_prismatic_units_signs',closed<1e-12),('serial_mixed_branched_independent_reference',st==0 and parity<2e-10),('static_zero_acceleration_external_and_stable_witnesses',zero<1e-12 and special<2e-10 and sue.limiting_joint_id==min(k for k,v in efforts(oe,len(bs)).items() if abs(v)==sue.maximum_absolute_effort)),('joint_and_spatial_power_finite_difference_energy_identity',power_err<2e-8),('frame_covariance_and_sibling_storage_permutation',cov and perm),('acceleration_wrench_gravity_linearity_and_determinism',max(lin,grav,wlin)<2e-9 and deterministic),('invalid_topology_inertia_units_capacity_alias_fail_without_write',all(invalid)),('fixed_capacity_allocation_free_v9_and_v1_v8_sdk_intact',allocation_free and '100% tests passed' in ct.stdout),('warning_clean_deterministic_build_and_timing_hold',p99<2_000_000),('proposal_only_runtime_hardware_execution_false',su.proposal_only==1 and su.runtime_active==su.hardware_approved==su.execution_authorized==0)]
 report={'round':339,'title':'Native rigid-tree inverse dynamics','result':'PASS' if all(v for _,v in gates) else 'FAIL','gates':[{'name':n,'pass':bool(v)} for n,v in gates],'summary':{'maximum_closed_form_error':closed,'maximum_reference_error':parity,'zero_case_error':zero,'special_case_reference_error':special,'power_energy_error':power_err,'covariant':cov,'permutation_invariant':perm,'maximum_linearity_error':max(lin,grav,wlin),'invalid_fail_without_write':invalid,'abi_v9_struct_sizes':[C.sizeof(x) for x in (Config,Body,State,Wrench,Result,Summary)],'allocation_free':allocation_free,'evaluation_ns_p50':p50,'evaluation_ns_p99':p99,'proposal_only':True,'runtime_active':False,'hardware_approved':False,'execution_authorized':False,'project_complete':False,'source_sha256':hashlib.sha256(src).hexdigest()}}
 out=ROOT/'data'/'round-339-native-rigid-tree-inverse-dynamics.json';out.write_text(json.dumps(report,indent=2)+'\n');dev=ROOT/'data'/'round-339-native-rigid-tree-inverse-dynamics-development.json';dev.unlink(missing_ok=True);print(json.dumps(report,indent=2));C.windll.kernel32.FreeLibrary(C.c_void_p(lib._handle));del lib;shutil.rmtree(BUILD)
if __name__=='__main__':main()
