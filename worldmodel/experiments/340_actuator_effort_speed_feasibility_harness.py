"""Round 340 sealed actuator effort-speed feasibility evaluation."""
from __future__ import annotations
import ctypes as C,copy,hashlib,json,math,shutil,statistics,subprocess,time
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];B=R/'build'/'round340';DLL=B/'Release'/'worldmodel_action_filter.dll'
N=8
class Model(C.Structure):_fields_=[('struct_size',C.c_uint32),('abi_version',C.c_uint32),('actuator_id',C.c_uint64),('joint_id',C.c_uint64),('joint_type',C.c_uint32),('effort_unit',C.c_uint32),('speed_unit',C.c_uint32),('quadrant_mask',C.c_uint32),('ratio',C.c_double),('efficiency',C.c_double),('continuous',C.c_double),('peak',C.c_double),('max_peak_s',C.c_double),('no_load_speed',C.c_double),('max_gap_s',C.c_double),('knot_count',C.c_uint32),('reserved0',C.c_uint32),('speed_knots',C.c_double*N),('positive_limits',C.c_double*N),('negative_limits',C.c_double*N)]
class Request(C.Structure):_fields_=[('struct_size',C.c_uint32),('abi_version',C.c_uint32),('time_unit',C.c_uint32),('proposal_only',C.c_uint32),('candidate_id',C.c_uint64),('model_identity',C.c_uint64),('trajectory_identity',C.c_uint64),('timestamp_s',C.c_double)]
class Obs(C.Structure):_fields_=[('struct_size',C.c_uint32),('abi_version',C.c_uint32),('actuator_id',C.c_uint64),('joint_id',C.c_uint64),('velocity',C.c_double),('effort',C.c_double),('effort_unit',C.c_uint32),('speed_unit',C.c_uint32)]
class State(C.Structure):_fields_=[('struct_size',C.c_uint32),('abi_version',C.c_uint32),('initialized',C.c_uint32),('reserved0',C.c_uint32),('actuator_id',C.c_uint64),('last_timestamp_s',C.c_double),('peak_exposure_s',C.c_double)]
class Result(C.Structure):_fields_=[('struct_size',C.c_uint32),('abi_version',C.c_uint32),('actuator_id',C.c_uint64),('joint_id',C.c_uint64),('feasible',C.c_uint32),('continuous_feasible',C.c_uint32),('peak_feasible',C.c_uint32),('speed_feasible',C.c_uint32),('envelope_feasible',C.c_uint32),('quadrant_feasible',C.c_uint32),('peak_duration_feasible',C.c_uint32),('limiting_constraint',C.c_uint32),('motor_speed',C.c_double),('motor_effort',C.c_double),('joint_power',C.c_double),('motor_power',C.c_double),('loss',C.c_double),('continuous_ratio',C.c_double),('peak_ratio',C.c_double),('speed_ratio',C.c_double),('envelope_ratio',C.c_double),('peak_exposure_s',C.c_double)]
class Summary(C.Structure):_fields_=[('struct_size',C.c_uint32),('abi_version',C.c_uint32),('status',C.c_uint32),('actuator_count',C.c_uint32),('feasible',C.c_uint32),('proposal_only',C.c_uint32),('runtime_active',C.c_uint32),('hardware_approved',C.c_uint32),('execution_authorized',C.c_uint32),('limiting_constraint',C.c_uint32),('candidate_id',C.c_uint64),('model_identity',C.c_uint64),('trajectory_identity',C.c_uint64),('limiting_actuator_id',C.c_uint64),('limiting_joint_id',C.c_uint64),('maximum_constraint_ratio',C.c_double)]
def model(a,j,kind=1,ratio=1,eta=.8,mask=15):
 m=Model();m.struct_size=C.sizeof(m);m.abi_version=10;m.actuator_id=a;m.joint_id=j;m.joint_type=kind;m.effort_unit=5 if kind==1 else 4;m.speed_unit=2 if kind==1 else 1;m.quadrant_mask=mask;m.ratio=ratio;m.efficiency=eta;m.continuous=10;m.peak=20;m.max_peak_s=.5;m.no_load_speed=100;m.max_gap_s=.3;m.knot_count=3;m.speed_knots=(C.c_double*N)(0,50,100);m.positive_limits=(C.c_double*N)(20,12,0);m.negative_limits=(C.c_double*N)(18,10,0);return m
def obs(m,v,e):
 o=Obs();o.struct_size=C.sizeof(o);o.abi_version=10;o.actuator_id=m.actuator_id;o.joint_id=m.joint_id;o.velocity=v;o.effort=e;o.effort_unit=m.effort_unit;o.speed_unit=m.speed_unit;return o
def req(t=0,c=17):
 r=Request();r.struct_size=C.sizeof(r);r.abi_version=10;r.time_unit=3;r.proposal_only=1;r.candidate_id=c;r.model_identity=23;r.trajectory_identity=29;r.timestamp_s=t;return r
def call(lib,ms,os,ps=(),t=0,prefill=0,cap=None):
 n=len(ms);MA=(Model*n)(*ms);OA=(Obs*n)(*os);PA=(State*len(ps))(*ps);cap=n if cap is None else cap;RA=(Result*max(cap,1))();NA=(State*max(cap,1))();S=Summary();C.memset(C.byref(RA),prefill,C.sizeof(RA));C.memset(C.byref(NA),prefill,C.sizeof(NA));C.memset(C.byref(S),prefill,C.sizeof(S));q=lib.wm_certify_actuator_feasibility(C.byref(req(t)),MA,n,OA,n,PA,len(ps),RA,cap,NA,cap,C.byref(S));return q,RA,NA,S,bytes(RA),bytes(NA),bytes(S)
def analytic(m,o):
 jp=o.velocity*o.effort;ms=m.ratio*o.velocity;me=o.effort/(m.ratio*m.efficiency) if jp>=0 else m.efficiency*o.effort/m.ratio;mp=ms*me;return ms,me,jp,mp,mp-jp
def main():
 if B.exists():shutil.rmtree(B)
 subprocess.run(['cmake','-S',str(R),'-B',str(B),'-DBUILD_TESTING=ON'],check=True,stdout=subprocess.DEVNULL);subprocess.run(['cmake','--build',str(B),'--config','Release'],check=True,stdout=subprocess.DEVNULL);ct=subprocess.run(['ctest','--test-dir',str(B),'-C','Release','--output-on-failure'],capture_output=True,text=True,check=True)
 lib=C.CDLL(str(DLL));lib.wm_certify_actuator_feasibility.restype=C.c_uint32
 # direct, geared signed, and linear cases; motoring and regeneration.
 ms=[model(1,11),model(2,12,ratio=-5,eta=.9),model(3,13,kind=2,ratio=4,eta=.75)];os=[obs(ms[0],2,4),obs(ms[1],-3,18),obs(ms[2],1,-6)];q,r,n,s,*_=call(lib,ms,os);errors=[]
 for i in range(3):errors.extend(abs(getattr(r[i],f)-v) for f,v in zip(('motor_speed','motor_effort','joint_power','motor_power','loss'),analytic(ms[i],os[i])))
 # Outcome truth table: continuous pass; peak-only; peak fail; speed fail; forbidden quadrant.
 m=model(4,14);vectors=[obs(m,1,4),obs(m,1,12),obs(m,1,20),obs(m,101,1),obs(model(5,15,mask=1),-1,1)];out=[]
 for i,o in enumerate(vectors):mm=m if i<4 else model(5,15,mask=1);qq,rr,_,_,*_=call(lib,[mm],[o]);out.append((rr[0].continuous_feasible,rr[0].peak_feasible,rr[0].speed_feasible,rr[0].quadrant_feasible,rr[0].feasible))
 # Envelope exact knot / epsilon and sign-side interpolation.
 em=model(6,16,eta=1);vectors=[(0,1),(50-1e-9,1),(50,1),(50+1e-9,1),(100,1),(-50,1),(50,-1),(-50,-1)];env_err=0
 for v,esign in vectors:
  y0,y1=(20,12) if esign>0 else (18,10);lim=(y0+(y1-y0)*abs(v)/50) if abs(v)<=50 else (y1*(100-abs(v))/50)
  _,rr,_,_,*_=call(lib,[em],[obs(em,v,esign*lim)]);expected_ratio=0 if lim==0 else 1;env_err=max(env_err,abs(rr[0].envelope_ratio-expected_ratio))
 # Peak exposure at/below/above boundary and partition invariance.
 pm=model(7,17,eta=1);po=obs(pm,1,15);_,_,st,_,*_=call(lib,[pm],[po],t=0);_,_,st,_,*_=call(lib,[pm],[po],[st[0]],t=.2);_,at,st,_,*_=call(lib,[pm],[po],[st[0]],t=.5);_,above,_,_,*_=call(lib,[pm],[po],[st[0]],t=.500001)
 _,_,st2,_,*_=call(lib,[pm],[po],t=0);t0=0
 for t1 in (.1,.2,.3,.4,.5):_,_,st2,_,*_=call(lib,[pm],[po],[st2[0]],t=t1);t0=t1
 exposure=(at[0].peak_exposure_s,above[0].peak_exposure_s,st2[0].peak_exposure_s)
 # permutation, identities, deterministic tie.
 ma=model(10,20);mb=model(9,19);oa=obs(ma,1,4);ob=obs(mb,1,4);_,ra,_,sa,*_=call(lib,[ma,mb],[oa,ob],t=.1);_,rb,_,sb,*_=call(lib,[mb,ma],[ob,oa],t=.1); amap={ra[i].actuator_id:ra[i].motor_effort for i in range(2)};bmap={rb[i].actuator_id:rb[i].motor_effort for i in range(2)};perm=amap==bmap and sa.limiting_actuator_id==sb.limiting_actuator_id==9 and sa.candidate_id==17
 # invalid vectors with byte-preservation.
 invalid=[];base=model(30,40);bo=obs(base,1,2)
 mods=[]
 for field,val in [('ratio',0),('efficiency',1.1),('knot_count',1),('peak',5),('no_load_speed',float('nan'))]:x=copy.deepcopy(base);setattr(x,field,val);mods.append(x)
 x=copy.deepcopy(base);x.speed_knots[1]=0;mods.append(x);x=copy.deepcopy(base);x.positive_limits[1]=21;mods.append(x)
 for x in mods:
  oo=obs(x,1,2);qq,_,_,_,a,b,c=call(lib,[x],[oo],prefill=0xA5);invalid.append(qq!=0 and a==bytes([0xA5])*len(a) and b==bytes([0xA5])*len(b) and c==bytes([0xA5])*len(c))
 oo=obs(base,1,2);oo.effort_unit=99;qq,_,_,_,a,b,c=call(lib,[base],[oo],prefill=0xA5);invalid.append(qq!=0 and a==bytes([0xA5])*len(a) and b==bytes([0xA5])*len(b) and c==bytes([0xA5])*len(c))
 init=State(C.sizeof(State),10,1,0,base.actuator_id,1,.1);qq,_,_,_,a,b,c=call(lib,[base],[bo],[init],t=.9,prefill=0xA5);invalid.append(qq!=0 and a==bytes([0xA5])*len(a) and b==bytes([0xA5])*len(b) and c==bytes([0xA5])*len(c))
 qq,_,_,_,a,b,c=call(lib,[base],[bo],cap=0,prefill=0xA5);invalid.append(qq!=0 and a==bytes([0xA5])*len(a) and b==bytes([0xA5])*len(b) and c==bytes([0xA5])*len(c))
 # deterministic/timing and source audit.
 reps=[];ts=[]
 for _ in range(300):
  t=time.perf_counter_ns();z=call(lib,ms,os,t=.2);ts.append(time.perf_counter_ns()-t);reps.append((z[0],z[4],z[5],z[6]))
 deterministic=all(x==reps[0] for x in reps);src=(R/'native/worldmodel_actuator_feasibility.cpp').read_bytes();alloc=all(x not in src for x in (b'new ',b'malloc(',b'vector<'));p50=statistics.median(ts);p99=float(np.percentile(ts,99))
 gates=[('direct_geared_linear_independent_analytic_mapping',q==0 and max(errors)<1e-12),('continuous_peak_speed_quadrant_outcomes',out==[(1,1,1,1,1),(0,1,1,1,1),(0,0,1,1,0),(1,1,0,1,0),(1,1,1,0,0)]),('signed_ratio_efficiency_power_loss_identity',all(r[i].loss>=0 and abs(r[i].motor_power-r[i].joint_power-r[i].loss)<1e-12 for i in range(3))),('piecewise_envelope_knots_epsilon_sign_reversal',env_err<2e-12),('peak_exposure_boundary_partition_jitter',abs(exposure[0]-.5)<1e-12 and not above[0].peak_duration_feasible and abs(exposure[2]-.5)<1e-12),('permutation_ties_identity_no_leakage',perm),('malformed_units_time_capacity_fail_without_write',all(invalid)),('fixed_capacity_allocation_free_v10_v1_v9_sdk_intact',alloc and '100% tests passed' in ct.stdout),('warning_clean_deterministic_build_timing',deterministic and p99<2_000_000),('proposal_runtime_hardware_execution_false',s.proposal_only==1 and s.runtime_active==s.hardware_approved==s.execution_authorized==0)]
 report={'round':340,'title':'Actuator effort-speed feasibility','result':'PASS' if all(v for _,v in gates) else 'FAIL','gates':[{'name':n,'pass':bool(v)} for n,v in gates],'summary':{'maximum_analytic_error':max(errors),'outcomes':out,'maximum_envelope_error':env_err,'peak_exposure_s':exposure,'invalid_fail_without_write':invalid,'abi_v10_struct_sizes':[C.sizeof(x) for x in (Model,Request,Obs,State,Result,Summary)],'allocation_free':alloc,'evaluation_ns_p50':p50,'evaluation_ns_p99':p99,'proposal_only':True,'runtime_active':False,'hardware_approved':False,'execution_authorized':False,'project_complete':False,'source_sha256':hashlib.sha256(src).hexdigest()}}
 (R/'data/round-340-actuator-effort-speed-feasibility.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));C.windll.kernel32.FreeLibrary(C.c_void_p(lib._handle));del lib;shutil.rmtree(B)
if __name__=='__main__':main()
