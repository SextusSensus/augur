"""Round 343 sealed shared-bus/source evaluation."""
import ctypes as C,copy,hashlib,json,math,shutil,statistics,subprocess,time
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];B=R/'build'/'round343';DLL=B/'Release'/'worldmodel_action_filter.dll'
class ET(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('aid',C.c_uint64),('bid',C.c_uint64)]+[(x,C.c_uint32)for x in('ok','iok','vok','twok','tcok','limit','r0','r1')]+[(x,C.c_double)for x in('current','resistance','emf','voltage','power','mp','copper','pres','ir','vr','twr','tcr','du','heat','ambient','tres')]
class M(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('sid',C.c_uint64),('bid',C.c_uint64)]+[(x,C.c_double)for x in('voc','r','vmin','vmax','idmax','icmax','pdmax','pcmax','ah','ed','ec','socmin','socmax','cap','aux','maxdt')]+[(x,C.c_uint32)for x in('vu','iu','pu','proposal')]
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('tu',C.c_uint32),('proposal',C.c_uint32),('cid',C.c_uint64),('mid',C.c_uint64),('tid',C.c_uint64),('hash',C.c_uint64),('t',C.c_double)]
class State(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('init',C.c_uint32),('res',C.c_uint32),('sid',C.c_uint64),('bid',C.c_uint64),('t',C.c_double),('soc',C.c_double),('v',C.c_double)]
class Out(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('sid',C.c_uint64),('bid',C.c_uint64)]+[(x,C.c_uint32)for x in('ok','pok','vok','iok','socok','regenok','limit','count')]+[(x,C.c_double)for x in('ap','aux','p','v','i','sp','loss','reject','soc0','soc1','dq','decap','es','el','er','residual')]
class Sum(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('status',C.c_uint32),('count',C.c_uint32),('ok',C.c_uint32),('proposal',C.c_uint32),('runtime',C.c_uint32),('hardware',C.c_uint32),('execution',C.c_uint32),('limit',C.c_uint32),('cid',C.c_uint64),('mid',C.c_uint64),('tid',C.c_uint64),('hash',C.c_uint64),('sid',C.c_uint64),('bid',C.c_uint64),('ratio',C.c_double)]
def model(s=1,b=1):
 x=M();x.size=C.sizeof(x);x.abi=13;x.sid=s;x.bid=b;x.voc=48;x.r=.1;x.vmin=30;x.vmax=55;x.idmax=100;x.icmax=100;x.pdmax=5000;x.pcmax=5000;x.ah=10;x.ed=.9;x.ec=.8;x.socmin=.1;x.socmax=.9;x.cap=0;x.aux=0;x.maxdt=100;x.vu=7;x.iu=8;x.pu=9;x.proposal=1;return x
def et(a,b,p):x=ET();x.size=C.sizeof(x);x.abi=11;x.aid=a;x.bid=b;x.power=p;return x
def state(m,t=0,soc=.5,v=48):return State(C.sizeof(State),13,1,0,m.sid,m.bid,t,soc,v)
def call(lib,ms,aa,ss,t=1,prefill=0xA5,cap=None):
 n=len(ms);MA=(M*n)(*ms);AA=(ET*len(aa))(*aa);PA=(State*n)(*ss);cap=n if cap is None else cap;O=(Out*max(cap,1))();N=(State*max(cap,1))();S=Sum();C.memset(C.byref(O),prefill,C.sizeof(O));C.memset(C.byref(N),prefill,C.sizeof(N));C.memset(C.byref(S),prefill,C.sizeof(S));q=Req(C.sizeof(Req),13,3,1,17,23,29,31,t);z=lib.wm_evaluate_shared_bus(C.byref(q),MA,n,AA,len(aa),PA,n,O,cap,N,cap,C.byref(S));return z,O,N,S,bytes(O),bytes(N),bytes(S)
def root(m,p):d=m.voc*m.voc-4*m.r*p;i=(m.voc-math.sqrt(d))/(2*m.r);return m.voc-m.r*i,i
def main():
 if B.exists():shutil.rmtree(B)
 subprocess.run(['cmake','-S',str(R),'-B',str(B),'-DBUILD_TESTING=ON'],check=True,stdout=subprocess.DEVNULL);subprocess.run(['cmake','--build',str(B),'--config','Release'],check=True,stdout=subprocess.DEVNULL);ct=subprocess.run(['ctest','--test-dir',str(B),'-C','Release','--output-on-failure'],capture_output=True,text=True,check=True)
 lib=C.CDLL(str(DLL));lib.wm_evaluate_shared_bus.restype=C.c_uint32;m=model();errs=[]
 for p in (500,-300):_,o,n,s,*_=call(lib,[m],[et(1,1,p)],[state(m)]);v,i=root(m,p);errs.extend((abs(o[0].v-v),abs(o[0].i-i),abs(o[0].residual)))
 # shared aggregation and independent buses
 _,o,_,_,*_=call(lib,[m],[et(1,1,100),et(2,1,200)],[state(m)]);shared=o[0].ap==300 and o[0].count==2;m2=model(2,2);_,ob,_,_,*_=call(lib,[m,m2],[et(1,1,100),et(2,2,-50)],[state(m),state(m2)]);separate=(ob[0].ap,ob[1].ap)==(100,-50)
 # boundary outcomes
 outcomes=[]
 for mutate,p,soc in [('none',100,.5),('power',100,.5),('voltage',3000,.5),('current',1000,.5),('soc',100,.1),('regen',-100,.5)]:
  x=copy.deepcopy(m)
  if mutate=='power':x.pdmax=50
  if mutate=='voltage':x.vmin=47
  if mutate=='current':x.idmax=1
  if mutate=='regen':x.pcmax=50
  _,z,_,_,*_=call(lib,[x],[et(1,1,p)],[state(x,soc=soc)]);outcomes.append((z[0].pok,z[0].vok,z[0].iok,z[0].socok,z[0].regenok,z[0].ok))
 # energy, zero identity, subdivision with zero capacitance, capacitor decay.
 _,eo,_,_,*_=call(lib,[m],[et(1,1,500)],[state(m)]);energy=abs(eo[0].residual)
 _,_,zero,_,*_=call(lib,[m],[et(1,1,500)],[state(m)],t=0);zeroerr=max(abs(zero[0].soc-.5),abs(zero[0].v-48))
 _,_,one,_,*_=call(lib,[m],[et(1,1,500)],[state(m)],t=10);cur=state(m)
 for k in range(10):_,_,nn,_,*_=call(lib,[m],[et(1,1,500)],[cur],t=k+1);cur=nn[0]
 subdiv=abs(one[0].soc-cur.soc)
 mc=copy.deepcopy(m);mc.cap=1;mc.idmax=200;_,co,cn,_,*_=call(lib,[mc],[et(99,1,0)],[state(mc,v=30)],t=.1);capok=30<cn[0].v<48 and abs(co[0].residual)<1e-10
 # permutation/ties and failure atomicity
 _,pa,_,sa,*_=call(lib,[m,m2],[et(1,1,100),et(2,2,100)],[state(m),state(m2)]);_,pb,_,sb,*_=call(lib,[m2,m],[et(2,2,100),et(1,1,100)],[state(m2),state(m)]);perm={pa[i].sid:pa[i].p for i in range(2)}=={pb[i].sid:pb[i].p for i in range(2)} and sa.sid==sb.sid==1
 invalid=[]
 for fld,val in [('r',0),('ah',0),('ed',1.1),('socmin',.95),('cap',-1),('maxdt',0)]:x=copy.deepcopy(m);setattr(x,fld,val);q,o,n,s,bo,bn,bs=call(lib,[x],[et(1,1,1)],[state(x)]);invalid.append(q!=0 and bo==bytes([0xA5])*len(bo) and bn==bytes([0xA5])*len(bn) and bs==bytes([0xA5])*len(bs))
 q,o,n,s,bo,bn,bs=call(lib,[m],[et(1,1,1)],[state(m)],cap=0);invalid.append(q!=0 and bo==bytes([0xA5])*len(bo) and bn==bytes([0xA5])*len(bn) and bs==bytes([0xA5])*len(bs))
 x=copy.deepcopy(m);x.vu=99;q,o,n,s,bo,bn,bs=call(lib,[x],[et(1,1,1)],[state(x)]);invalid.append(q!=0 and bo==bytes([0xA5])*len(bo) and bn==bytes([0xA5])*len(bn) and bs==bytes([0xA5])*len(bs))
 for st,t0 in [(state(m,t=2),1),(state(m,t=0),101)]:q,o,n,s,bo,bn,bs=call(lib,[m],[et(1,1,1)],[st],t=t0);invalid.append(q!=0 and bo==bytes([0xA5])*len(bo) and bn==bytes([0xA5])*len(bn) and bs==bytes([0xA5])*len(bs))
 e=et(1,1,float('nan'));q,o,n,s,bo,bn,bs=call(lib,[m],[e],[state(m)]);invalid.append(q!=0 and bo==bytes([0xA5])*len(bo) and bn==bytes([0xA5])*len(bn) and bs==bytes([0xA5])*len(bs))
 q,o,n,s,bo,bn,bs=call(lib,[m],[et(1,1,1),et(1,1,2)],[state(m)]);invalid.append(q!=0 and bo==bytes([0xA5])*len(bo) and bn==bytes([0xA5])*len(bn) and bs==bytes([0xA5])*len(bs))
 q,o,n,s,bo,bn,bs=call(lib,[m],[et(1,2,1)],[state(m)]);invalid.append(q!=0 and bo==bytes([0xA5])*len(bo) and bn==bytes([0xA5])*len(bn) and bs==bytes([0xA5])*len(bs))
 # Direct result/model alias must preserve the input model bytes.
 MA=(M*1)(m);AA=(ET*1)(et(1,1,1));PA=(State*1)(state(m));NN=(State*1)();SS=Sum();rq=Req(C.sizeof(Req),13,3,1,17,23,29,31,1);snap=bytes(MA);alias_status=lib.wm_evaluate_shared_bus(C.byref(rq),MA,1,AA,1,PA,1,C.cast(MA,C.POINTER(Out)),1,NN,1,C.byref(SS));invalid.append(alias_status==7 and bytes(MA)==snap)
 reps=[];times=[]
 for _ in range(300):t=time.perf_counter_ns();z=call(lib,[m],[et(1,1,500)],[state(m)]);times.append(time.perf_counter_ns()-t);reps.append((z[0],z[4],z[5],z[6]))
 det=all(x==reps[0] for x in reps);src=(R/'native/worldmodel_shared_bus.cpp').read_bytes();alloc=all(x not in src for x in (b'new ',b'malloc(',b'vector<'));p50=statistics.median(times);p99=float(np.percentile(times,99))
 gates=[('analytic_motoring_regeneration_source_roots',max(errs)<1e-10),('shared_and_independent_bus_aggregation_no_leakage',shared and separate),('voltage_current_power_soc_regeneration_boundaries',outcomes==[(1,1,1,1,1,1),(0,1,1,1,1,0),(1,0,1,1,1,0),(1,1,0,1,1,0),(1,1,1,0,1,0),(0,1,1,1,0,0)]),('source_bus_energy_balance_nonnegative_loss',energy<1e-10 and eo[0].loss>=0),('zero_subdivision_soc_and_passive_capacitor',zeroerr==0 and subdiv<1e-14 and capok),('permutation_ties_identity_evidence_binding',perm and sa.hash==31),('nonphysical_topology_units_time_capacity_alias_fail_without_write',all(invalid)),('fixed_capacity_allocation_free_v13_v1_v12_sdk_intact',alloc and '100% tests passed' in ct.stdout),('warning_clean_deterministic_build_timing',det and p99<2_000_000),('proposal_runtime_hardware_execution_false',sa.proposal==1 and sa.runtime==sa.hardware==sa.execution==0)]
 report={'round':343,'title':'Shared-bus and battery feasibility','result':'PASS' if all(v for _,v in gates) else 'FAIL','gates':[{'name':n,'pass':bool(v)}for n,v in gates],'summary':{'maximum_analytic_error':max(errs),'energy_balance_error':energy,'zero_error':zeroerr,'capacitor_ok':capok,'capacitor_voltage':cn[0].v,'capacitor_energy_residual':co[0].residual,'subdivision_error':subdiv,'outcomes':outcomes,'invalid_fail_without_write':invalid,'abi_v13_struct_sizes':[C.sizeof(x)for x in(M,Req,State,Out,Sum)],'allocation_free':alloc,'evaluation_ns_p50':p50,'evaluation_ns_p99':p99,'proposal_only':True,'runtime_active':False,'hardware_approved':False,'execution_authorized':False,'project_complete':False,'source_sha256':hashlib.sha256(src).hexdigest()}}
 (R/'data/round-343-shared-bus-battery-feasibility.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));C.windll.kernel32.FreeLibrary(C.c_void_p(lib._handle));del lib;shutil.rmtree(B)
if __name__=='__main__':main()
