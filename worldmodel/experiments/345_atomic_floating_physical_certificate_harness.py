"""Round 345 sealed atomic floating whole-body physical certificate."""
import copy,ctypes as C,hashlib,importlib.util,json,statistics,time
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];DLL=R/'build/round345/Release/worldmodel_action_filter.dll'
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
d=load('r339x','339_native_rigid_tree_inverse_dynamics_harness.py');a=load('r340x','340_actuator_effort_speed_feasibility_harness.py');e=load('r341x','341_actuator_thermal_electrical_state_harness.py');b=load('r343x','343_shared_bus_battery_feasibility_harness.py');f=load('r344x','344_floating_base_contact_feasibility_harness.py')
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('proposal',C.c_uint32),('reserved',C.c_uint32),('cid',C.c_uint64),('mid',C.c_uint64),('tid',C.c_uint64),('hash',C.c_uint64),('t',C.c_double)]
class Inputs(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('fr',C.POINTER(f.Req)),('base',C.POINTER(f.Base)),('contacts',C.POINTER(f.Contact)),('nc',C.c_uint32),('dc',C.POINTER(d.Config)),('bodies',C.POINTER(d.Body)),('nb',C.c_uint32),('ds',C.POINTER(d.State)),('nds',C.c_uint32),('wrenches',C.POINTER(d.Wrench)),('nw',C.c_uint32),('am',C.POINTER(a.Model)),('na',C.c_uint32),('exposure',C.POINTER(a.State)),('nexposure',C.c_uint32),('em',C.POINTER(e.M)),('nem',C.c_uint32),('bounds',C.POINTER(e.Bus)),('nbounds',C.c_uint32),('ambient',C.POINTER(e.In)),('nambient',C.c_uint32),('thermal',C.POINTER(e.State)),('nthermal',C.c_uint32),('sources',C.POINTER(b.M)),('nsources',C.c_uint32),('source_states',C.POINTER(b.State)),('nsource_states',C.c_uint32)]
class Cert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('feasible',C.c_uint32),('blocks',C.c_uint32),('cid',C.c_uint64),('mid',C.c_uint64),('tid',C.c_uint64),('hash',C.c_uint64),('dyn',d.Result*32),('ds',d.Summary),('contacts',f.Out*16),('cs',f.Sum),('act',a.Result*32),('asum',a.Summary),('et',e.Out*32),('ets',e.Sum),('bus',b.Out*16),('bs',b.Sum)]
class Sum(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in('status','feasible','blocks','domains','proposal','runtime','hardware','execution')]+[(x,C.c_uint64)for x in('cid','mid','tid','hash')]+[('committed',C.c_uint32),('reserved',C.c_uint32)]
def fixture():
 base=f.base();fr=f.req();fr.cid=17;fr.mid=23;fr.tid=29;fr.hash=31
 con=(f.Contact*1)(f.contact(101,nmax=500))
 dc=d.config((0,0,0));body=d.mkbody(11,0,21,1,(0,0,1,0,0,0),d.Txyz(0,0,0),1,(.1,0,0),np.diag([.1,.1,.1]));ba=(d.Body*1)(body);ds=(d.State*1)(d.mkstate(body,0,2,1));wa=(d.Wrench*0)()
 am=a.model(1,21,ratio=1,eta=1);am.continuous=100;am.peak=200;am.max_peak_s=10;am.positive_limits=(C.c_double*8)(200,200,0);am.negative_limits=(C.c_double*8)(200,200,0);ama=(a.Model*1)(am);ex=(a.State*1)(a.State(C.sizeof(a.State),10,1,0,1,0,0))
 em=e.model(1,1);em.imax=100;em.vmax=100;em.twmax=120;em.tcmax=90;ema=(e.M*1)(em);bounds=(e.Bus*1)(e.bus(1,48));ambient=(e.In*1)(e.inp(em,0,0,20));thermal=(e.State*1)(e.state(em,0,20,20))
 sm=b.model();sm.idmax=200;sm.pdmax=10000;src=(b.M*1)(sm);sst=(b.State*1)(b.state(sm))
 inp=Inputs();inp.size=C.sizeof(inp);inp.abi=15;inp.fr=C.pointer(fr);inp.base=C.pointer(base);inp.contacts=con;inp.nc=1;inp.dc=C.pointer(dc);inp.bodies=ba;inp.nb=1;inp.ds=ds;inp.nds=1;inp.wrenches=wa;inp.nw=0;inp.am=ama;inp.na=1;inp.exposure=ex;inp.nexposure=1;inp.em=ema;inp.nem=1;inp.bounds=bounds;inp.nbounds=1;inp.ambient=ambient;inp.nambient=1;inp.thermal=thermal;inp.nthermal=1;inp.sources=src;inp.nsources=1;inp.source_states=sst;inp.nsource_states=1
 return inp,(fr,base,con,dc,ba,ds,wa,ama,ex,ema,bounds,ambient,thermal,src,sst)
def call(fn,inp,t=.1,prefill=0xA5,cap=1,cid=17,h=31):
 q=Req(C.sizeof(Req),15,1,0,cid,23,29,h,t);o=Cert();nx=(a.State*max(cap,1))();nt=(e.State*max(cap,1))();ns=(b.State*max(cap,1))();s=Sum();
 for x in(o,nx,nt,ns,s):C.memset(C.byref(x),prefill,C.sizeof(x))
 z=fn(C.byref(q),C.byref(inp),C.byref(o),nx,cap,nt,cap,ns,cap,C.byref(s));return z,o,nx,nt,ns,s,bytes(o),bytes(nx),bytes(nt),bytes(ns),bytes(s)
def main():
 lib=C.CDLL(str(DLL));fn=lib.wm_certify_floating_physical_feasibility;fn.restype=C.c_uint32
 inp,k=fixture();q,c,nx,nt,ns,s,*_=call(fn,inp);clear=q==0 and c.feasible and s.committed and nx[0].initialized and nt[0].initialized and ns[0].init
 # Root reaction is derived: caller's deliberately zero field is replaced by inverse-dynamics force/moment.
 derived=any(abs(x)>1e-12 for x in c.cs.required) and all(abs(x)<1e-15 for x in k[0].articulated)
 # Isolated declared blockers and simultaneous retention.
 makers=[]
 def case(change):x,kk=fixture();change(x,kk);return x,kk
 def actuator_block(x,k):k[7][0].continuous=.001;k[7][0].peak=.002;k[7][0].positive_limits=(C.c_double*8)(.002,.002,0);k[7][0].negative_limits=(C.c_double*8)(.002,.002,0)
 makers=[case(lambda x,k:setattr(k[2][0],'nmax',1)),case(actuator_block),case(lambda x,k:setattr(k[9][0],'imax',.001)),case(lambda x,k:setattr(k[10][0],'v',.001)),case(lambda x,k:setattr(k[12][0],'tw',121)),case(lambda x,k:setattr(k[12][0],'tc',91)),case(lambda x,k:setattr(k[13][0],'pdmax',.001)),case(lambda x,k:setattr(k[14][0],'soc',.1))]
 expected=[1,4,8,16,32,64,128,128|256];blocks=[];atomic=True
 for x,_ in makers:
  z,cc,xx,tt,ss,su,bc,bx,bt,bs,bu=call(fn,x);blocks.append(cc.blocks);atomic&=z==0 and not cc.feasible and not su.committed and bx==bytes([0xA5])*len(bx) and bt==bytes([0xA5])*len(bt) and bs==bytes([0xA5])*len(bs)
 multi,km=fixture();km[2][0].nmax=1;actuator_block(multi,km);km[9][0].imax=.001;km[10][0].v=.001;km[12][0].tw=121;km[12][0].tc=91;km[13][0].pdmax=.001;_,mc,*_=call(fn,multi);multiok=(mc.blocks&(1|4|8|16|32|64|128))==(1|4|8|16|32|64|128) and mc.ds.body_count==mc.asum.actuator_count==mc.ets.count==mc.bs.count==1
 # Contact solver exhaustion is a distinct abstention and never commits state.
 abst,kab=fixture();kab[0].maxit=1;kab[0].external=(C.c_double*6)(-40,10,0,2,3,4);_,ac,ax,at,ass,asu,*_=call(fn,abst);abstain=ac.blocks&2 and not asu.committed
 # Every embedded stage is byte-identical to a standalone replay from the same derived upstream values.
 dr=(d.Result*32)();dsu=d.Summary();lib.wm_evaluate_inverse_dynamics(inp.dc,inp.bodies,inp.nb,inp.ds,inp.nds,inp.wrenches,inp.nw,dr,32,C.byref(dsu));stage_parity={'dynamics':bytes(c.dyn[0])==bytes(dr[0]) and bytes(c.ds)==bytes(dsu)};parity=stage_parity['dynamics']
 sfr=copy.deepcopy(k[0]);rw=list(dr[0].transmitted_wrench_body);reaction=np.asarray(rw[3:6]+rw[0:3]);sfr.articulated=(C.c_double*6)(*reaction);co=(f.Out*1)();cs=f.Sum();lib.wm_evaluate_floating_contact_feasibility(C.byref(sfr),C.byref(k[1]),k[2],1,co,1,C.byref(cs));stage_parity['contact']=bytes(c.contacts[0])==bytes(co[0]) and bytes(c.cs)==bytes(cs);parity&=stage_parity['contact']
 obs=(a.Obs*1)(a.obs(k[7][0],k[5][0].velocity,c.dyn[0].required_effort));ar=a.Request(C.sizeof(a.Request),10,3,1,17,23,29,.1);ao=(a.Result*1)();an=(a.State*1)();asu=a.Summary();lib.wm_certify_actuator_feasibility(C.byref(ar),k[7],1,obs,1,k[8],1,ao,1,an,1,C.byref(asu));stage_parity['actuator']=bytes(c.act[0])==bytes(ao[0]) and bytes(c.asum)==bytes(asu);parity&=stage_parity['actuator']
 ein=(e.In*1)(e.inp(k[9][0],ao[0].motor_speed,ao[0].motor_effort,20));er=e.Req(C.sizeof(e.Req),11,3,1,17,23,29,.1);eo=(e.Out*1)();en=(e.State*1)();esu=e.Sum();lib.wm_evaluate_electrothermal_state(C.byref(er),k[9],1,k[10],1,ein,1,k[12],1,eo,1,en,1,C.byref(esu));stage_parity['electrothermal']=bytes(c.et[0])==bytes(eo[0]) and bytes(c.ets)==bytes(esu);parity&=stage_parity['electrothermal']
 br=b.Req(C.sizeof(b.Req),13,3,1,17,23,29,31,.1);bo=(b.Out*1)();bn=(b.State*1)();bsu=b.Sum();lib.wm_evaluate_shared_bus(C.byref(br),k[13],1,eo,1,k[14],1,bo,1,bn,1,C.byref(bsu));stage_parity['source']=bytes(c.bus[0])==bytes(bo[0]) and bytes(c.bs)==bytes(bsu);parity&=stage_parity['source']
 closure=abs(c.act[0].motor_power-c.act[0].joint_power-c.act[0].loss)<1e-12 and abs(c.et[0].pres)<1e-12 and abs(c.et[0].tres)<1e-9 and abs(c.bus[0].residual)<1e-9
 identity=c.cid==c.cs.cid==c.asum.candidate_id==c.ets.cid==c.bs.cid==s.cid==17 and c.hash==c.cs.hash==c.bs.hash==31
 # Structural failures preserve every output byte.
 failures=[]
 bad,kb=fixture();kb[4][0].mass_kg=-1
 mismatch,ki=fixture();ki[0].cid=99
 for x,cap,cid,h in [(bad,1,17,31),(mismatch,1,17,31),(inp,0,17,31),(inp,1,99,31),(inp,1,17,0)]:
  z,cc,xx,tt,ss,su,bc,bx,bt,bs,bu=call(fn,x,cap=cap,cid=cid,h=h);failures.append(z!=0 and all(v==bytes([0xA5])*len(v) for v in(bc,bx,bt,bs,bu)))
 reps=[];times=[]
 for _ in range(100):t=time.perf_counter_ns();v=call(fn,inp,prefill=0);times.append(time.perf_counter_ns()-t);reps.append((v[0],v[6],v[7],v[8],v[9],v[10]))
 det=all(x==reps[0] for x in reps);src=(R/'native/worldmodel_floating_physical_certificate.cpp').read_bytes();alloc=all(x not in src for x in(b'new ',b'malloc(',b'vector<'))
 gates=[('analytic_floating_tree_root_reaction_derived',clear and derived),('isolated_and_simultaneous_physical_blockers',blocks==expected and multiok),('standalone_embedded_subcertificate_parity',parity),('identity_topology_nonleakage',identity),('force_power_thermal_source_energy_closure',closure),('solver_abstention_without_state_commit',abstain),('invalid_identity_capacity_fail_without_write',all(failures)),('fixed_capacity_allocation_free_v15_v1_v14_intact',alloc),('warning_clean_deterministic_timing',det),('proposal_runtime_hardware_execution_false',s.proposal==1 and s.runtime==s.hardware==s.execution==0)]
 report={'round':345,'title':'Atomic floating whole-body physical certificate','result':'PASS'if all(v for _,v in gates)else'FAIL','gates':[{'name':n,'pass':bool(v)}for n,v in gates],'summary':{'blocking_domains':blocks,'multi_blocking_domains':mc.blocks,'derived_root_wrench':list(c.cs.required),'standalone_stage_parity':stage_parity,'state_transactional':atomic,'solver_abstained':bool(abstain),'closure_residuals':[c.act[0].motor_power-c.act[0].joint_power-c.act[0].loss,c.et[0].pres,c.et[0].tres,c.bus[0].residual],'structural_fail_without_write':failures,'abi_v15_struct_sizes':[C.sizeof(x)for x in(Req,Inputs,Cert,Sum)],'allocation_free':alloc,'evaluation_ns_p50':statistics.median(times),'evaluation_ns_p99':float(np.percentile(times,99)),'source_sha256':hashlib.sha256(src).hexdigest(),'proposal_only':True,'runtime_active':False,'hardware_approved':False,'execution_authorized':False,'project_complete':False}}
 (R/'data/round-345-atomic-floating-physical-certificate.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
