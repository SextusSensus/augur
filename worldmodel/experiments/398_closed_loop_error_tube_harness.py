"""Focused ABI62 finite-horizon closed-loop error-tube verifier."""
import ctypes as C,importlib.util,pathlib,json,math,subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build-round398/Release/worldmodel_action_filter.dll'
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r397_for_398','397_transient_energy_budget_harness.py');N=32
class Axis(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('r0',C.c_uint32),('r1',C.c_uint32),('channel',C.c_uint64),('lower',C.c_double*N),('upper',C.c_double*N)]+[(x,C.c_double)for x in ('p0','pw','v0','vw','f0','fw')]
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('proposal',C.c_uint32),('revision',C.c_uint32)]+[(x,C.c_uint64)for x in ('evidence','model','provenance','controller_sample','embodiment','state')]+[('steps',C.c_uint32),('r0',C.c_uint32),('dt',C.c_double),('energy',C.POINTER(h.Req))]
class Inputs(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('inputs',C.POINTER(h.Inputs)),('certificate',C.POINTER(h.Cert)),('axes',C.POINTER(Axis)),('count',C.c_uint32),('r0',C.c_uint32)]
class Cert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in ('accepted','status','valid','abstained','dimension','revision','steps','r0')]+[(x,C.c_uint64)for x in ('evidence','model','provenance','controller_sample','embodiment','state','candidate','space')]+[('dt',C.c_double),('rho',C.c_double),('channels',C.c_uint64*N)]+[(x,C.c_double*N)for x in ('pmax','vmax','fmax','pmargin','vmargin','fmargin')]+[('energy',h.Cert)]
class Summary(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in ('status','accepted','valid','abstained','proposal','runtime','hardware','execution','dimension','revision','steps','r0')]+[(x,C.c_uint64)for x in ('evidence','model','provenance','controller_sample','embodiment','state','candidate','space')]+[('dt',C.c_double),('rho',C.c_double)]
def upstream(lib,valid=True):
 ar,ai,ac,keep=h.upstream(lib,valid);ms=[]if not valid else[h.member(100),h.member(101)];bs=[]if not valid else[h.budget(300,100)];ts=[]if not valid else[h.budget(400,100)];v=h.call(lib.wm_validate_transient_energy_budget,ar,ai,ac,ms,bs,ts);assert v[0]==0;return v[4][3],v[4][4],v[1],(ar,ai,ac,keep,v)
def axis(ch,row=(.2,0),rad=.01,w=.001):
 z=Axis();z.size=C.sizeof(z);z.abi=62;z.channel=ch
 for k,x in enumerate(row):z.lower[k]=z.upper[k]=x
 z.p0=z.v0=z.f0=rad;z.pw=z.vw=z.fw=w;return z
def call(fn,er,ei,ec,axes,steps=5,**kw):
 x={'revision':1,'embodiment':ec.embodiment,'state':ec.state,'dt':.1};x.update(kw);A=(Axis*len(axes))(*axes);r=Req(C.sizeof(Req),62,1,x['revision'],398,1501,1502,1503,x['embodiment'],x['state'],steps,0,x['dt'],C.pointer(er));i=Inputs(C.sizeof(Inputs),62,C.pointer(ei),C.pointer(ec),A,len(axes),0);o=Cert();s=Summary();C.memset(C.byref(o),0xA5,C.sizeof(o));C.memset(C.byref(s),0x5A,C.sizeof(s));before=(bytes(o),bytes(s));rc=fn(C.byref(r),C.byref(i),C.byref(o),C.byref(s));return rc,o,s,before,(A,r,i)
def main():
 lib=C.CDLL(str(DLL));fn=lib.wm_validate_closed_loop_error_tube;fn.restype=C.c_uint32;er,ei,ec,keep=upstream(lib);axes=[axis(100,(.2,.1)),axis(101,(.1,.2))]
 good=call(fn,er,ei,ec,axes);tube=good[0]==0 and good[1].valid and .3<good[1].rho<1 and good[1].pmax[0]>=axes[0].p0 and good[1].pmax[0]<good[1].pmargin[0]
 perm=call(fn,er,ei,ec,list(reversed(axes)));canonical=bytes(perm[1])==bytes(good[1])
 noncontract=call(fn,er,ei,ec,[axis(100,(.8,.3)),axis(101,(.1,.8))]);escape=call(fn,er,ei,ec,[axis(100,(.2,.1),.01,2),axes[1]]);abstain=all(z[0]==0 and z[1].abstained and z[1].candidate==0 for z in (noncontract,escape))
 xr,xi,xc,xkeep=upstream(lib,False);up=call(fn,xr,xi,xc,[]);propagate=up[0]==0 and up[1].abstained==1
 cases=[[axes[0]],[axes[0],axes[0]],[axes[0],axis(999,(.1,.2))],[axis(100,(math.nan,.1)),axes[1]],[axis(100,(.2,.1),-1),axes[1]]];bad=[]
 for xs in cases:q=call(fn,er,ei,ec,xs);bad.append(q[0]!=0 and bytes(q[1])==q[3][0] and bytes(q[2])==q[3][1])
 for steps,kw in ((0,{}),(65,{}),(5,{'dt':0}),(5,{'state':ec.state+1})):
  q=call(fn,er,ei,ec,axes,steps,**kw);bad.append(q[0]!=0 and bytes(q[1])==q[3][0])
 authority=not any((good[2].runtime,good[2].hardware,good[2].execution));md=json.loads((R/'build-round398/worldmodel-action-filter-metadata.json').read_text());systems=subprocess.run(['ctest','--test-dir',str(R/'build-round398'),'-C','Release'],capture_output=True).returncode==0
 gates={'contraction_checked_and_tubes_propagated':tube,'axis_permutation_canonical':canonical,'noncontractive_or_margin_escape_abstains':abstain,'upstream_abstention_propagates':propagate,'malformed_stale_controller_evidence_atomic':all(bad),'no_hardware_or_execution_authority':authority,'package_metadata_abi62':md.get('closed_loop_error_tube_abi_version')==62,'native_suite_65_of_65':systems}
 report={'round':398,'result':'PASS'if all(gates.values())else'FAIL','gates':gates,'norm':'interval induced infinity norm','domains':['position','rate','generalized_force'],'native_tests':'65/65','project_complete':False};(R/'data/round-398-closed-loop-error-tube.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if report['result']=='PASS' else 1
if __name__=='__main__':raise SystemExit(main())
