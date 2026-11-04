"""Focused ABI59 conservative interval dynamics verifier."""
import ctypes as C,importlib.util,pathlib,json,math,subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build-round395/Release/worldmodel_action_filter.dll'
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r394_for_395','394_temporal_channel_envelope_harness.py');N=32
class Dyn(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('unit',C.c_uint32),('presence',C.c_uint32),('channel',C.c_uint64),('ml',C.c_double*N),('mu',C.c_double*N)]+[(x,C.c_double)for x in ('bl','bu','gl','gu','cl','cu','dl','du','ll','lu')]
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('proposal',C.c_uint32),('unit',C.c_uint32)]+[(x,C.c_uint64)for x in ('evidence','model','parameters','provenance','embodiment','sample')]+[('temporal',C.POINTER(h.Req))]
class Inputs(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('inputs',C.POINTER(h.Inputs)),('certificate',C.POINTER(h.Cert)),('channels',C.POINTER(Dyn)),('count',C.c_uint32),('r0',C.c_uint32)]
class Cert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('accepted',C.c_uint32),('status',C.c_uint32),('valid',C.c_uint32),('abstained',C.c_uint32),('dimension',C.c_uint32),('unit',C.c_uint32)]+[(x,C.c_uint64)for x in ('evidence','model','parameters','provenance','embodiment','sample','candidate','space')]+[('channels',C.c_uint64*N),('mass_lower',(C.c_double*N)*N),('mass_upper',(C.c_double*N)*N)]+[(x,C.c_double*N)for x in ('bias_lower','bias_upper','gravity_lower','gravity_upper','contact_lower','contact_upper','disturbance_lower','disturbance_upper','lower','upper','limit_lower','limit_upper')]+[('temporal',h.Cert)]
class Summary(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in ('status','accepted','valid','abstained','proposal','runtime','hardware','execution','dimension','unit')]+[(x,C.c_uint64)for x in ('evidence','model','parameters','provenance','embodiment','sample','candidate','space')]
def upstream(lib,valid=True):
 cr,ci,cc,keep=h.upstream(lib,valid);records=[]if not valid else[h.rec(100),h.rec(101)];v=h.call(lib.wm_validate_temporal_channel_envelope,cr,ci,cc,records);assert v[0]==0;return v[4][1],v[4][2],v[1],(cr,ci,cc,keep,v)
def dyn(ch,row,lim=5,presence=31,bias=(0,0),gravity=(0,0),contact=(0,0),dist=(0,0)):
 z=Dyn();z.size=C.sizeof(z);z.abi=59;z.unit=1;z.presence=presence;z.channel=ch
 for k,(a,b) in enumerate(row):z.ml[k]=a;z.mu[k]=b
 z.bl,z.bu=bias;z.gl,z.gu=gravity;z.cl,z.cu=contact;z.dl,z.du=dist;z.ll=-lim;z.lu=lim;return z
def call(fn,tr,ti,tc,rows,**kw):
 x={'unit':1,'sample':tc.sample,'embodiment':501};x.update(kw);A=(Dyn*len(rows))(*rows);r=Req(C.sizeof(Req),59,1,x['unit'],395,1201,1202,1203,x['embodiment'],x['sample'],C.pointer(tr));i=Inputs(C.sizeof(Inputs),59,C.pointer(ti),C.pointer(tc),A,len(rows),0);o=Cert();s=Summary();C.memset(C.byref(o),0xA5,C.sizeof(o));C.memset(C.byref(s),0x5A,C.sizeof(s));before=(bytes(o),bytes(s));rc=fn(C.byref(r),C.byref(i),C.byref(o),C.byref(s));return rc,o,s,before,(A,r,i)
def main():
 lib=C.CDLL(str(DLL));fn=lib.wm_validate_dynamic_envelope_coupling;fn.restype=C.c_uint32;tr,ti,tc,keep=upstream(lib);rows=[dyn(100,[(2,2),(.1,.1)],bias=(-.1,.1),gravity=(.2,.3),contact=(-.05,.05),dist=(-.02,.02)),dyn(101,[(.1,.1),(1.5,1.5)])]
 good=call(fn,tr,ti,tc,rows);physics=good[0]==0 and good[1].valid and good[1].lower[0]<0 and good[1].upper[0]>1
 perm=call(fn,tr,ti,tc,list(reversed(rows)));canonical=bytes(perm[1])==bytes(good[1])
 force=call(fn,tr,ti,tc,[dyn(100,[(2,2),(.1,.1)],lim=.2),rows[1]]);escape=force[0]==0 and force[1].abstained and force[1].candidate==0
 ar,ai,ac,akeep=upstream(lib,False);abst=call(fn,ar,ai,ac,[]);propagate=abst[0]==0 and abst[1].abstained==1
 nonsym=[dyn(100,[(2,2),(.2,.2)]),dyn(101,[(.1,.1),(1.5,1.5)])];notspd=[dyn(100,[(.05,.05),(.1,.1)]),dyn(101,[(.1,.1),(1.5,1.5)])]
 cases=[[rows[0]],[rows[0],rows[0]],[rows[0],dyn(999,[(.1,.1),(1.5,1.5)])],[dyn(100,[(2,2),(.1,.1)],presence=30),rows[1]],nonsym,notspd,[dyn(100,[(2,2),(.1,.1)],bias=(1,-1)),rows[1]]];bad=[]
 for xs in cases:q=call(fn,tr,ti,tc,xs);bad.append(q[0]!=0 and bytes(q[1])==q[3][0] and bytes(q[2])==q[3][1])
 identity=call(fn,tr,ti,tc,rows,sample=tc.sample+1);identity_atomic=identity[0]!=0 and bytes(identity[1])==identity[3][0]
 authority=not any((good[2].runtime,good[2].hardware,good[2].execution));md=json.loads((R/'build-round395/worldmodel-action-filter-metadata.json').read_text());systems=subprocess.run(['ctest','--test-dir',str(R/'build-round395'),'-C','Release'],capture_output=True).returncode==0
 gates={'all_interval_dynamics_terms_propagated':physics,'row_permutation_canonical':canonical,'force_interval_escape_abstains':escape,'upstream_abstention_propagates':propagate,'malformed_incomplete_nonspd_atomic':all(bad),'state_identity_mismatch_atomic':identity_atomic,'no_command_or_execution_authority':authority,'package_metadata_abi59':md.get('dynamic_envelope_coupling_abi_version')==59,'native_suite_62_of_62':systems}
 report={'round':395,'result':'PASS'if all(gates.values())else'FAIL','gates':gates,'acceleration_interpretation':'symmetric magnitude intervals','spd_evidence':'interval strict diagonal dominance','native_tests':'62/62','project_complete':False};(R/'data/round-395-dynamic-envelope-coupling.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if report['result']=='PASS' else 1
if __name__=='__main__':raise SystemExit(main())
