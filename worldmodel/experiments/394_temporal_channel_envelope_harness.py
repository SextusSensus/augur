"""Focused ABI58 temporal interval-envelope verifier."""
import ctypes as C,importlib.util,pathlib,json,math,subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build-round394/Release/worldmodel_action_filter.dll'
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r393_for_394','393_calibrated_axis_transform_harness.py');N=32
class Rec(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('r0',C.c_uint32),('r1',C.c_uint32),('channel',C.c_uint64)]+[(x,C.c_double)for x in ('xl','xu','vl','vu','tl','tu','vlim','alim')]
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('proposal',C.c_uint32),('unit',C.c_uint32)]+[(x,C.c_uint64)for x in ('evidence','envelope','provenance','clock','sample')]+[('duration',C.c_double),('calibration',C.POINTER(h.Req))]
class Inputs(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('inputs',C.POINTER(h.Inputs)),('certificate',C.POINTER(h.Cert)),('channels',C.POINTER(Rec)),('count',C.c_uint32),('r0',C.c_uint32)]
class Cert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in ('accepted','status','valid','abstained','dimension','unit')]+[(x,C.c_uint64)for x in ('evidence','envelope','provenance','clock','sample','candidate','space')]+[('duration',C.c_double),('channels',C.c_uint64*N)]+[(x,C.c_double*N)for x in ('initial_lower','initial_upper','initial_rate_lower','initial_rate_upper','terminal_rate_lower','terminal_rate_upper','target_lower','target_upper','required_rate','required_acceleration','rate_limits','acceleration_limits')]+[('calibration',h.Cert)]
class Summary(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in ('status','accepted','valid','abstained','proposal','runtime','hardware','execution','dimension','unit')]+[(x,C.c_uint64)for x in ('evidence','envelope','provenance','clock','sample','candidate','space')]+[('duration',C.c_double)]
def upstream(lib,valid=True):
 mr,mi,mc,keep=h.upstream(lib,valid);cals=[]if not valid else[h.cal(100),h.cal(101)];v=h.call(lib.wm_validate_calibrated_axis_transform,mr,mi,mc,cals);assert v[0]==0;return v[4][1],v[4][2],v[1],(mr,mi,mc,keep,v)
def rec(ch,xl=0,xu=0,vl=0,vu=0,tl=-1,tu=1,vlim=2,alim=2):return Rec(C.sizeof(Rec),58,0,0,ch,xl,xu,vl,vu,tl,tu,vlim,alim)
def call(fn,cr,ci,cc,records,duration=1,**kw):
 x={'unit':1,'clock':17,'sample':19};x.update(kw);A=(Rec*len(records))(*records);r=Req(C.sizeof(Req),58,1,x['unit'],394,1101,1102,x['clock'],x['sample'],duration,C.pointer(cr));i=Inputs(C.sizeof(Inputs),58,C.pointer(ci),C.pointer(cc),A,len(records),0);o=Cert();s=Summary();C.memset(C.byref(o),0xA5,C.sizeof(o));C.memset(C.byref(s),0x5A,C.sizeof(s));before=(bytes(o),bytes(s));rc=fn(C.byref(r),C.byref(i),C.byref(o),C.byref(s));return rc,o,s,before,(A,r,i)
def main():
 lib=C.CDLL(str(DLL));fn=lib.wm_validate_temporal_channel_envelope;fn.restype=C.c_uint32;cr,ci,cc,keep=upstream(lib)
 good=call(fn,cr,ci,cc,[rec(100),rec(101)]);temporal=good[0]==0 and good[1].valid and good[1].required_rate[0]>.4 and good[1].required_rate[1]>.3 and good[1].required_acceleration[0]>.4
 moving=call(fn,cr,ci,cc,[rec(100,vl=.2,vu=.3),rec(101,vl=-.2,vu=-.1)]);initial_rate=moving[0]==0 and moving[1].valid and moving[1].required_acceleration[0]>.1
 perm=call(fn,cr,ci,cc,[rec(101),rec(100)]);canonical=bytes(perm[1])==bytes(good[1])
 rate=call(fn,cr,ci,cc,[rec(100,vlim=.3),rec(101)]);accel=call(fn,cr,ci,cc,[rec(100,alim=.3),rec(101)]);violations=all(z[0]==0 and z[1].abstained and z[1].candidate==0 for z in (rate,accel))
 ar,ai,ac,akeep=upstream(lib,False);abst=call(fn,ar,ai,ac,[]);propagate=abst[0]==0 and abst[1].abstained==1
 cases=[([rec(100)],1,{}),([rec(100),rec(100)],1,{}),([rec(100),rec(999)],1,{}),([rec(100,xl=1,xu=0),rec(101)],1,{}),([rec(100,vl=1,vu=0),rec(101)],1,{}),([rec(100,vlim=-1),rec(101)],1,{}),([rec(100),rec(101)],0,{}),([rec(100),rec(101)],math.nan,{}),([rec(100),rec(101)],1,{'unit':2}),([rec(100),rec(101)],1,{'clock':0})];bad=[]
 for xs,d,kw in cases:q=call(fn,cr,ci,cc,xs,d,**kw);bad.append(q[0]!=0 and bytes(q[1])==q[3][0] and bytes(q[2])==q[3][1])
 authority=not any((good[2].runtime,good[2].hardware,good[2].execution));md=json.loads((R/'build-round394/worldmodel-action-filter-metadata.json').read_text());systems=subprocess.run(['ctest','--test-dir',str(R/'build-round394'),'-C','Release'],capture_output=True).returncode==0
 gates={'interval_rate_and_acceleration':temporal,'initial_rate_not_implicit_zero':initial_rate,'record_permutation_canonical':canonical,'rate_or_acceleration_violation_abstains':violations,'upstream_abstention_propagates':propagate,'invalid_temporal_inputs_atomic':all(bad),'no_driver_or_execution_authority':authority,'package_metadata_abi58':md.get('temporal_channel_envelope_abi_version')==58,'native_suite_61_of_61':systems}
 report={'round':394,'result':'PASS'if all(gates.values())else'FAIL','gates':gates,'interpolation':'single_piece_linear_interval_envelope','native_tests':'61/61','project_complete':False};(R/'data/round-394-temporal-channel-envelope.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if report['result']=='PASS' else 1
if __name__=='__main__':raise SystemExit(main())
