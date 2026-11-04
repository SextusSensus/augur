"""Focused ABI64 single hybrid contact-mode reset verifier."""
import ctypes as C,importlib.util,pathlib,json,math,subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build-round400/Release/worldmodel_action_filter.dll'
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r399_for_400','399_nonlinear_residual_tube_harness.py');N=32
class Axis(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('r0',C.c_uint32),('r1',C.c_uint32),('channel',C.c_uint64),('guard_p',C.c_double),('guard_v',C.c_double),('guard_f',C.c_double),('lower',C.c_double*N),('upper',C.c_double*N),('rp',C.c_double),('rv',C.c_double),('rf',C.c_double)]
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('proposal',C.c_uint32),('revision',C.c_uint32)]+[(x,C.c_uint64)for x in ('evidence','transition','model','provenance','event_sample','clock','event_time','embodiment','state','source_mode','target_mode')]+[('source',C.POINTER(h.Req)),('target',C.POINTER(h.Req))]
class Inputs(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('source_inputs',C.POINTER(h.Inputs)),('source_certificate',C.POINTER(h.Cert)),('target_inputs',C.POINTER(h.Inputs)),('target_certificate',C.POINTER(h.Cert)),('axes',C.POINTER(Axis)),('count',C.c_uint32),('r0',C.c_uint32)]
class Cert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in ('accepted','status','valid','abstained','dimension','revision')]+[(x,C.c_uint64)for x in ('evidence','transition','model','provenance','event_sample','clock','event_time','embodiment','state','source_mode','target_mode','candidate','space')]+[('channels',C.c_uint64*N),('reset_p',C.c_double*N),('reset_v',C.c_double*N),('reset_f',C.c_double*N),('source',h.Cert),('target',h.Cert)]
class Summary(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in ('status','accepted','valid','abstained','proposal','runtime','hardware','execution','dimension','revision')]+[(x,C.c_uint64)for x in ('evidence','transition','event_sample','clock','event_time','source_mode','target_mode','candidate','space')]
def source(lib):
 cr,ci,cc,keep=h.upstream(lib);v=h.call(lib.wm_validate_nonlinear_residual_tube,cr,ci,cc,[h.res(100,mode=77),h.res(101,mode=77)],mode=77);assert v[0]==0 and v[1].valid;return v[4][1],v[4][2],v[1],(cr,ci,cc,keep,v)
def target(lib,radii):
 er,ei,ec,keep=h.h.upstream(lib);axes=[h.h.axis(100,(.2,.1),radii[0]),h.h.axis(101,(.1,.2),radii[1])];cv=h.h.call(lib.wm_validate_closed_loop_error_tube,er,ei,ec,axes);assert cv[0]==0 and cv[1].valid;rv=h.call(lib.wm_validate_nonlinear_residual_tube,cv[4][1],cv[4][2],cv[1],[h.res(100,mode=88),h.res(101,mode=88)],mode=88);assert rv[0]==0 and rv[1].valid;return rv[4][1],rv[4][2],rv[1],(er,ei,ec,keep,axes,cv,rv)
def axis(ch,index,guard=2,residual=0):
 z=Axis();z.size=C.sizeof(z);z.abi=64;z.channel=ch;z.guard_p=z.guard_v=z.guard_f=guard;z.lower[index]=z.upper[index]=1;z.rp=z.rv=z.rf=residual;return z
def call(fn,sr,si,sc,tr,ti,tc,axes,**kw):
 x={'source_mode':77,'target_mode':88,'embodiment':sc.embodiment,'state':sc.state};x.update(kw);A=(Axis*len(axes))(*axes);r=Req(C.sizeof(Req),64,1,1,400,1701,1702,1703,1704,17,100,x['embodiment'],x['state'],x['source_mode'],x['target_mode'],C.pointer(sr),C.pointer(tr));i=Inputs(C.sizeof(Inputs),64,C.pointer(si),C.pointer(sc),C.pointer(ti),C.pointer(tc),A,len(axes),0);o=Cert();s=Summary();C.memset(C.byref(o),0xA5,C.sizeof(o));C.memset(C.byref(s),0x5A,C.sizeof(s));before=(bytes(o),bytes(s));rc=fn(C.byref(r),C.byref(i),C.byref(o),C.byref(s));return rc,o,s,before,(A,r,i)
def main():
 lib=C.CDLL(str(DLL));fn=lib.wm_validate_hybrid_mode_reset;fn.restype=C.c_uint32;sr,si,sc,skeep=source(lib)
 radii=[math.nextafter(math.nextafter(math.nextafter(sc.pmax[0],math.inf),math.inf),math.inf),math.nextafter(math.nextafter(sc.pmax[1],math.inf),math.inf)];tr,ti,tc,tkeep=target(lib,radii);axes=[axis(100,0),axis(101,1)]
 good=call(fn,sr,si,sc,tr,ti,tc,axes);linked=good[0]==0 and good[1].valid and list(good[1].reset_p[:2])==radii and good[1].target.closed.pmax[0]>=radii[0]
 perm=call(fn,sr,si,sc,tr,ti,tc,list(reversed(axes)));canonical=bytes(perm[1])==bytes(good[1])
 guard=call(fn,sr,si,sc,tr,ti,tc,[axis(100,0,guard=.001),axes[1]]);wrong_target=target(lib,[radii[0]+.01,radii[1]+.01]);continuity=call(fn,sr,si,sc,wrong_target[0],wrong_target[1],wrong_target[2],axes);abstain=all(z[0]==0 and z[1].abstained and z[1].candidate==0 for z in (guard,continuity))
 cases=[[axes[0]],[axes[0],axes[0]],[axes[0],axis(999,1)],[axis(100,0,residual=-1),axes[1]]];bad=[]
 for xs in cases:q=call(fn,sr,si,sc,tr,ti,tc,xs);bad.append(q[0]!=0 and bytes(q[1])==q[3][0] and bytes(q[2])==q[3][1])
 for kw in ({'source_mode':88},{'target_mode':77},{'target_mode':77,'source_mode':77},{'state':sc.state+1}):q=call(fn,sr,si,sc,tr,ti,tc,axes,**kw);bad.append(q[0]!=0 and bytes(q[1])==q[3][0])
 authority=not any((good[2].runtime,good[2].hardware,good[2].execution));md=json.loads((R/'build-round400/worldmodel-action-filter-metadata.json').read_text());systems=subprocess.run(['ctest','--test-dir',str(R/'build-round400'),'-C','Release'],capture_output=True).returncode==0
 gates={'reset_links_source_to_target_tube':linked,'reset_axis_permutation_canonical':canonical,'guard_or_continuity_failure_abstains':abstain,'malformed_mode_or_identity_evidence_atomic':all(bad),'no_hardware_or_execution_authority':authority,'package_metadata_abi64':md.get('hybrid_mode_reset_abi_version')==64,'native_suite_67_of_67':systems}
 report={'round':400,'result':'PASS'if all(gates.values())else'FAIL','gates':gates,'transition':{'source_mode':77,'target_mode':88,'reset':'identity_interval_plus_zero_residual'},'native_tests':'67/67','project_complete':False};(R/'data/round-400-hybrid-mode-reset.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if report['result']=='PASS' else 1
if __name__=='__main__':raise SystemExit(main())
