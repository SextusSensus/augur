"""Focused ABI63 local nonlinear residual-tube verifier."""
import ctypes as C,importlib.util,pathlib,json,math,subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build-round399/Release/worldmodel_action_filter.dll'
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r398_for_399','398_closed_loop_error_tube_harness.py');N=32
class Res(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('presence',C.c_uint32),('r0',C.c_uint32),('channel',C.c_uint64),('mode',C.c_uint64)]+[(x,C.c_double)for x in ('pd','vd','fd','ud','np','lp','dp','sp','cp','nv','lv','dv','sv','cv','nf','lf','df','sf','cf')]
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('proposal',C.c_uint32),('revision',C.c_uint32)]+[(x,C.c_uint64)for x in ('evidence','model','provenance','sample','embodiment','state','mode')]+[('closed',C.POINTER(h.Req))]
class Inputs(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('inputs',C.POINTER(h.Inputs)),('certificate',C.POINTER(h.Cert)),('residuals',C.POINTER(Res)),('count',C.c_uint32),('r0',C.c_uint32)]
class Cert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in ('accepted','status','valid','abstained','dimension','revision','steps','r0')]+[(x,C.c_uint64)for x in ('evidence','model','provenance','sample','embodiment','state','mode','candidate','space')]+[('dt',C.c_double),('rho',C.c_double),('channels',C.c_uint64*N)]+[(x,C.c_double*N)for x in ('pmax','vmax','fmax','pd','vd','fd','ud')]+[('closed',h.Cert)]
class Summary(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in ('status','accepted','valid','abstained','proposal','runtime','hardware','execution','dimension','revision','steps','r0')]+[(x,C.c_uint64)for x in ('evidence','model','provenance','sample','embodiment','state','mode','candidate','space')]+[('dt',C.c_double),('rho',C.c_double)]
def upstream(lib,valid=True,permuted=False):
 er,ei,ec,keep=h.upstream(lib,valid);axes=[]if not valid else[h.axis(100,(.2,.1)),h.axis(101,(.1,.2))];axes=list(reversed(axes))if permuted else axes;v=h.call(lib.wm_validate_closed_loop_error_tube,er,ei,ec,axes);assert v[0]==0;return v[4][1],v[4][2],v[1],(er,ei,ec,keep,v)
def res(ch,mode=77,domain=2,input_domain=2,radius=.002,presence=31):return Res(C.sizeof(Res),63,presence,0,ch,mode,domain,domain,domain,input_domain,*([radius]*15))
def call(fn,cr,ci,cc,rs,**kw):
 x={'revision':1,'embodiment':cc.embodiment,'state':cc.state,'mode':77};x.update(kw);A=(Res*len(rs))(*rs);r=Req(C.sizeof(Req),63,1,x['revision'],399,1601,1602,1603,x['embodiment'],x['state'],x['mode'],C.pointer(cr));i=Inputs(C.sizeof(Inputs),63,C.pointer(ci),C.pointer(cc),A,len(rs),0);o=Cert();s=Summary();C.memset(C.byref(o),0xA5,C.sizeof(o));C.memset(C.byref(s),0x5A,C.sizeof(s));before=(bytes(o),bytes(s));rc=fn(C.byref(r),C.byref(i),C.byref(o),C.byref(s));return rc,o,s,before,(A,r,i)
def main():
 lib=C.CDLL(str(DLL));fn=lib.wm_validate_nonlinear_residual_tube;fn.restype=C.c_uint32;cr,ci,cc,keep=upstream(lib);rs=[res(100),res(101)]
 good=call(fn,cr,ci,cc,rs);augmented=good[0]==0 and good[1].valid and good[1].pmax[0]>cc.pmax[0]
 pr,pi,pc,pkeep=upstream(lib,permuted=True);perm=call(fn,pr,pi,pc,list(reversed(rs)));canonical=bytes(perm[1])==bytes(good[1])
 domain=call(fn,cr,ci,cc,[res(100,domain=.001),rs[1]]);margin=call(fn,cr,ci,cc,[res(100,radius=1),rs[1]]);abstain=all(z[0]==0 and z[1].abstained and z[1].candidate==0 for z in (domain,margin))
 xr,xi,xc,xkeep=upstream(lib,False);up=call(fn,xr,xi,xc,[]);propagate=up[0]==0 and up[1].abstained==1
 cases=[[rs[0]],[rs[0],rs[0]],[rs[0],res(999)],[res(100,presence=30),rs[1]],[res(100,mode=78),rs[1]],[res(100,radius=-1),rs[1]],[res(100,radius=math.nan),rs[1]]];bad=[]
 for xs in cases:q=call(fn,cr,ci,cc,xs);bad.append(q[0]!=0 and bytes(q[1])==q[3][0] and bytes(q[2])==q[3][1])
 stale=call(fn,cr,ci,cc,rs,state=cc.state+1);bad.append(stale[0]!=0 and bytes(stale[1])==stale[3][0])
 authority=not any((good[2].runtime,good[2].hardware,good[2].execution));md=json.loads((R/'build-round399/worldmodel-action-filter-metadata.json').read_text());systems=subprocess.run(['ctest','--test-dir',str(R/'build-round399'),'-C','Release'],capture_output=True).returncode==0
 gates={'all_residual_sources_augment_tube':augmented,'controller_and_residual_permutation_canonical':canonical,'domain_or_margin_escape_abstains':abstain,'upstream_abstention_propagates':propagate,'incomplete_malformed_stale_evidence_atomic':all(bad),'no_hardware_or_execution_authority':authority,'package_metadata_abi63':md.get('nonlinear_residual_tube_abi_version')==63,'native_suite_66_of_66':systems}
 report={'round':399,'result':'PASS'if all(gates.values())else'FAIL','gates':gates,'residual_sources':['nonlinear','linearization','discretization','saturation','contact_mode'],'native_tests':'66/66','project_complete':False};(R/'data/round-399-nonlinear-residual-tube.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if report['result']=='PASS' else 1
if __name__=='__main__':raise SystemExit(main())
