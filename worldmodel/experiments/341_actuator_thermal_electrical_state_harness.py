"""Round 341 sealed electrothermal evaluation."""
from __future__ import annotations
import ctypes as C,copy,hashlib,json,math,shutil,statistics,subprocess,time
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];B=R/'build'/'round341';DLL=B/'Release'/'worldmodel_action_filter.dll'
class M(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('aid',C.c_uint64),('bid',C.c_uint64),('eu',C.c_uint32),('su',C.c_uint32),('tu',C.c_uint32),('thermal',C.c_uint32)]+[(x,C.c_double) for x in ('k','r0','tref','alpha','cw','cc','rwc','rca','imax','vmax','twmax','tcmax','maxdt')]
class Bus(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('bid',C.c_uint64),('v',C.c_double),('unit',C.c_uint32),('res',C.c_uint32)]
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('timeunit',C.c_uint32),('proposal',C.c_uint32),('cid',C.c_uint64),('mid',C.c_uint64),('tid',C.c_uint64),('t',C.c_double)]
class In(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('aid',C.c_uint64),('speed',C.c_double),('effort',C.c_double),('ambient',C.c_double),('eu',C.c_uint32),('su',C.c_uint32),('tu',C.c_uint32),('res',C.c_uint32)]
class State(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('initialized',C.c_uint32),('res',C.c_uint32),('aid',C.c_uint64),('t',C.c_double),('tw',C.c_double),('tc',C.c_double)]
class Out(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('aid',C.c_uint64),('bid',C.c_uint64)]+[(x,C.c_uint32) for x in ('feasible','current_ok','voltage_ok','tw_ok','tc_ok','limit','r0x','r1x')]+[(x,C.c_double) for x in ('current','resistance','emf','voltage','epower','mpower','copper','pres','iratio','vratio','twratio','tcratio','du','heat','ambient_heat','tres')]
class Sum(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('status',C.c_uint32),('count',C.c_uint32),('feasible',C.c_uint32),('proposal',C.c_uint32),('runtime',C.c_uint32),('hardware',C.c_uint32),('execution',C.c_uint32),('limit',C.c_uint32),('cid',C.c_uint64),('mid',C.c_uint64),('tid',C.c_uint64),('aid',C.c_uint64),('bid',C.c_uint64),('ratio',C.c_double)]
def model(a=1,b=1,thermal=1):
 x=M();x.size=C.sizeof(x);x.abi=11;x.aid=a;x.bid=b;x.eu=5;x.su=2;x.tu=6;x.thermal=thermal;x.k=.5;x.r0=2;x.tref=20;x.alpha=.004;x.cw=40;x.cc=100;x.rwc=1.5;x.rca=3;x.imax=10;x.vmax=48;x.twmax=120;x.tcmax=90;x.maxdt=100;return x
def bus(b=1,v=48):x=Bus(C.sizeof(Bus),11,b,v,7,0);return x
def inp(m,speed=4,effort=2,ambient=20):return In(C.sizeof(In),11,m.aid,speed,effort,ambient,m.eu,m.su,6,0)
def state(m,t=0,tw=20,tc=20):return State(C.sizeof(State),11,1,0,m.aid,t,tw,tc)
def request(t):return Req(C.sizeof(Req),11,3,1,17,23,29,t)
def call(lib,ms,ins,sts,t,buses=None,prefill=0,cap=None):
 n=len(ms);buses=buses or [bus()];MA=(M*n)(*ms);BA=(Bus*len(buses))(*buses);IA=(In*n)(*ins);PA=(State*n)(*sts);cap=n if cap is None else cap;OA=(Out*max(1,cap))();NA=(State*max(1,cap))();S=Sum();C.memset(C.byref(OA),prefill,C.sizeof(OA));C.memset(C.byref(NA),prefill,C.sizeof(NA));C.memset(C.byref(S),prefill,C.sizeof(S));q=lib.wm_evaluate_electrothermal_state(C.byref(request(t)),MA,n,BA,len(buses),IA,n,PA,n,OA,cap,NA,cap,C.byref(S));return q,OA,NA,S,bytes(OA),bytes(NA),bytes(S)
def tight(m,u,q,dt,steps=300000):
 cur=u.effort/m.k;heat=cur*cur*m.r0*(1+m.alpha*(q.tw-m.tref));tw,tc=q.tw,q.tc;h=dt/steps
 for _ in range(steps):dw=(heat-(tw-tc)/m.rwc)/m.cw;dc=((tw-tc)/m.rwc-(tc-u.ambient)/m.rca)/m.cc;tw+=h*dw;tc+=h*dc
 return tw,tc
def main():
 if B.exists():shutil.rmtree(B)
 subprocess.run(['cmake','-S',str(R),'-B',str(B),'-DBUILD_TESTING=ON'],check=True,stdout=subprocess.DEVNULL);subprocess.run(['cmake','--build',str(B),'--config','Release'],check=True,stdout=subprocess.DEVNULL);ct=subprocess.run(['ctest','--test-dir',str(B),'-C','Release','--output-on-failure'],capture_output=True,text=True,check=True)
 lib=C.CDLL(str(DLL));lib.wm_evaluate_electrothermal_state.restype=C.c_uint32
 m=model();cases=[inp(m,0,2),inp(m,20,0),inp(m,5,2),inp(m,5,-2)];ee=0
 for u in cases:
  _,o,_,_,*_=call(lib,[m],[u],[state(m)],0);i=u.effort/m.k;rw=m.r0;v=m.k*u.speed+i*rw;ee=max(ee,abs(o[0].current-i),abs(o[0].voltage-v),abs(o[0].epower-o[0].mpower-o[0].copper))
 ml=model(2,2);ml.eu=4;ml.su=1;_,ol,_,_,*_=call(lib,[ml],[inp(ml,3,1)],[state(ml)],0,[bus(2)])
 # exact one-node and independent tight two-node reference.
 sm=model(3,3,2);sm.maxdt=3000;u=inp(sm,0,2);q=state(sm);_,so,sn,_,*_=call(lib,[sm],[u],[q],10,[bus(3)]);heat=(u.effort/sm.k)**2*sm.r0;eq=20+heat*sm.rca;exact=eq+(20-eq)*math.exp(-10/(sm.cw*sm.rca));single=abs(sn[0].tw-exact);_,_,long_state,_,*_=call(lib,[sm],[u],[q],2000,[bus(3)]);long_expected=eq+(20-eq)*math.exp(-2000/(sm.cw*sm.rca));long_equilibrium_error=abs(long_state[0].tw-long_expected)
 u2=inp(m,0,2);q2=state(m,0,35,25);_,to,tn,_,*_=call(lib,[m],[u2],[q2],10);ref=tight(m,u2,q2,10);two=max(abs(tn[0].tw-ref[0]),abs(tn[0].tc-ref[1]))
 # feasibility outcomes.
 outcomes=[]
 for effort,speed,tw,tc in [(2,1,20,20),(6,1,20,20),(2,100,20,20),(2,1,121,20),(2,1,20,91)]:_,o,_,_,*_=call(lib,[m],[inp(m,speed,effort)],[state(m,0,tw,tc)],0);outcomes.append((o[0].current_ok,o[0].voltage_ok,o[0].tw_ok,o[0].tc_ok,o[0].feasible))
 # zero identity, subdivision, cooling, long equilibrium.
 _,_,z,_,*_=call(lib,[m],[inp(m,0,0)],[state(m,0,40,30)],0);zero=max(abs(z[0].tw-40),abs(z[0].tc-30));mi=copy.deepcopy(m);mi.alpha=0;ui=inp(mi,0,2);qi=state(mi,0,35,25);_,_,one,_,*_=call(lib,[mi],[ui],[qi],10);cur=qi
 for k in range(10):_,_,nx,_,*_=call(lib,[mi],[ui],[cur],k+1);cur=nx[0]
 subdiv=max(abs(cur.tw-one[0].tw),abs(cur.tc-one[0].tc));_,_,cool,_,*_=call(lib,[m],[inp(m,0,0)],[state(m,0,50,35)],50);initial_energy=m.cw*(50-20)+m.cc*(35-20);final_energy=m.cw*(cool[0].tw-20)+m.cc*(cool[0].tc-20);cooling=20<=min(cool[0].tw,cool[0].tc) and max(cool[0].tw,cool[0].tc)<=50 and final_energy<initial_energy
 # permutation and deterministic ties.
 m2=model(2,2);_,a,_,sa,*_=call(lib,[m,m2],[inp(m),inp(m2)],[state(m),state(m2)],0,[bus(1),bus(2)]);_,b,_,sb,*_=call(lib,[m2,m],[inp(m2),inp(m)],[state(m2),state(m)],0,[bus(2),bus(1)]);perm={a[i].aid:a[i].current for i in range(2)}=={b[i].aid:b[i].current for i in range(2)} and sa.aid==sb.aid==1
 # invalid fail-without-write.
 invalid=[]
 for fld,val in [('k',0),('r0',0),('cw',0),('rwc',0),('alpha',-1),('twmax',80),('maxdt',0)]:x=copy.deepcopy(m);setattr(x,fld,val);qq,_,_,_,bo,bn,bs=call(lib,[x],[inp(x)],[state(x)],0,prefill=0xA5);invalid.append(qq!=0 and bo==bytes([0xA5])*len(bo) and bn==bytes([0xA5])*len(bn) and bs==bytes([0xA5])*len(bs))
 qq,_,_,_,bo,bn,bs=call(lib,[m],[inp(m)],[state(m)],0,prefill=0xA5,cap=0);invalid.append(qq!=0 and bo==bytes([0xA5])*len(bo) and bn==bytes([0xA5])*len(bn) and bs==bytes([0xA5])*len(bs))
 for u,q0,t0,bb in [(copy.deepcopy(inp(m)),state(m),0,[bus()]),(inp(m),state(m,1),0,[bus()]),(inp(m),state(m,0),101,[bus()]),(inp(m),state(m),0,[bus(2)])]:
  if isinstance(u,In) and u.speed==4 and q0.t==0 and t0==0 and bb[0].bid==1:u.eu=99
  qq,_,_,_,bo,bn,bs=call(lib,[m],[u],[q0],t0,bb,prefill=0xA5);invalid.append(qq!=0 and bo==bytes([0xA5])*len(bo) and bn==bytes([0xA5])*len(bn) and bs==bytes([0xA5])*len(bs))
 u=inp(m);u.effort=float('nan');qq,_,_,_,bo,bn,bs=call(lib,[m],[u],[state(m)],0,prefill=0xA5);invalid.append(qq!=0 and bo==bytes([0xA5])*len(bo) and bn==bytes([0xA5])*len(bn) and bs==bytes([0xA5])*len(bs))
 q0=state(m);q0.initialized=0;qq,_,_,_,bo,bn,bs=call(lib,[m],[inp(m)],[q0],0,prefill=0xA5);invalid.append(qq!=0 and bo==bytes([0xA5])*len(bo) and bn==bytes([0xA5])*len(bn) and bs==bytes([0xA5])*len(bs))
 # Direct output/input alias checks preserve model bytes.
 MA=(M*1)(m);BA=(Bus*1)(bus());IA=(In*1)(inp(m));PA=(State*1)(state(m));snap=bytes(MA);qq=lib.wm_evaluate_electrothermal_state(C.byref(request(0)),MA,1,BA,1,IA,1,PA,1,C.cast(MA,C.POINTER(Out)),1,(State*1)(),1,C.byref(Sum()));invalid.append(qq==7 and bytes(MA)==snap)
 MA=(M*1)(m);snap=bytes(MA);qq=lib.wm_evaluate_electrothermal_state(C.byref(request(0)),MA,1,BA,1,IA,1,PA,1,(Out*1)(),1,(State*1)(),1,C.cast(MA,C.POINTER(Sum)));invalid.append(qq==7 and bytes(MA)==snap)
 md=copy.deepcopy(m);qq,_,_,_,bo,bn,bs=call(lib,[m,md],[inp(m),inp(md)],[state(m),state(md)],0,prefill=0xA5);invalid.append(qq!=0 and bo==bytes([0xA5])*len(bo) and bn==bytes([0xA5])*len(bn) and bs==bytes([0xA5])*len(bs))
 qq,_,_,_,bo,bn,bs=call(lib,[m],[inp(m)],[state(m)],0,[bus(),bus()],prefill=0xA5);invalid.append(qq!=0 and bo==bytes([0xA5])*len(bo) and bn==bytes([0xA5])*len(bn) and bs==bytes([0xA5])*len(bs))
 reps=[];ts=[]
 for _ in range(300):t=time.perf_counter_ns();v=call(lib,[m],[u2],[q2],10);ts.append(time.perf_counter_ns()-t);reps.append((v[0],v[4],v[5],v[6]))
 det=all(x==reps[0] for x in reps);src=(R/'native/worldmodel_electrothermal.cpp').read_bytes();alloc=all(x not in src for x in (b'new ',b'malloc(',b'vector<'));p50=statistics.median(ts);p99=float(np.percentile(ts,99));balance=max(abs(to[0].pres),abs(to[0].tres))
 gates=[('stalled_no_load_motoring_regeneration_linear_analytic',ee<1e-12 and ol[0].size==C.sizeof(Out)),('single_node_exact_and_two_node_independent_reference',single<1e-12 and two<3e-5),('current_voltage_temperature_coupled_outcomes',outcomes==[(1,1,1,1,1),(0,1,1,1,0),(1,0,1,1,0),(1,1,0,1,0),(1,1,1,0,0)]),('electrical_and_independent_thermal_energy_balance',balance<2e-10 and to[0].copper>=0),('subdivision_zero_identity_cooling_equilibrium',zero==0 and subdiv<2e-12 and cooling and long_equilibrium_error<1e-12),('permutation_ties_identity_no_leakage',perm),('nonphysical_units_time_capacity_alias_fail_without_write',all(invalid)),('fixed_capacity_allocation_free_v11_v1_v10_sdk_intact',alloc and '100% tests passed' in ct.stdout),('warning_clean_deterministic_build_timing',det and p99<2_000_000),('proposal_runtime_hardware_execution_false',sa.proposal==1 and sa.runtime==sa.hardware==sa.execution==0)]
 report={'round':341,'title':'Actuator thermal-electrical state','result':'PASS' if all(v for _,v in gates) else 'FAIL','gates':[{'name':n,'pass':bool(v)} for n,v in gates],'summary':{'maximum_electrical_error':ee,'single_node_error':single,'two_node_reference_error':two,'maximum_energy_balance_residual':balance,'zero_duration_error':zero,'passive_cooling_bounds':cooling,'cooling_temperatures_c':[cool[0].tw,cool[0].tc],'long_equilibrium_error':long_equilibrium_error,'subdivision_error':subdiv,'outcomes':outcomes,'invalid_fail_without_write':invalid,'abi_v11_struct_sizes':[C.sizeof(x) for x in (M,Bus,Req,In,State,Out,Sum)],'allocation_free':alloc,'evaluation_ns_p50':p50,'evaluation_ns_p99':p99,'proposal_only':True,'runtime_active':False,'hardware_approved':False,'execution_authorized':False,'project_complete':False,'source_sha256':hashlib.sha256(src).hexdigest()}}
 (R/'data/round-341-actuator-thermal-electrical-state.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));C.windll.kernel32.FreeLibrary(C.c_void_p(lib._handle));del lib;shutil.rmtree(B)
if __name__=='__main__':main()
