"""Focused logical ABI91 exact terminal-loss VaR/CVaR verifier."""
import ctypes as C,decimal,importlib.util,json,math,pathlib,subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build-round427/Release/worldmodel_action_filter.dll'
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
e=load('r426_for_427','426_exact_expected_cost_harness.py');o=e.o
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('proposal',C.c_uint32),('revision',C.c_uint32)]+[(x,C.c_uint64)for x in('evidence','risk','provenance','alpha_num','alpha_den','measure_identity','outcome_identity','aggregation_identity')]+[('measure',C.POINTER(o.p.Cert)),('outcomes',C.POINTER(o.Cert)),('aggregation',C.POINTER(e.Cert))]
class Cert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in('accepted','status','valid','revision','leaf_count','kind')]+[(x,C.c_uint64)for x in('evidence','risk','provenance','alpha_num','alpha_den','measure','outcome','aggregation','tree','measure_identity','outcome_identity','aggregation_identity')]+[(x,C.c_double)for x in('var_lower','var_upper','cvar_lower','cvar_upper','expected_lower','expected_upper')]
class Summary(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in('status','accepted','valid','proposal','runtime','hardware','execution','leaf_count','ranking','safety')]+[(x,C.c_uint64)for x in('risk','alpha_num','alpha_den','tree')]
def parents(lib,abst=False,tie=False):
 m,mk=o.measure(lib,abst);rs=o.rows(m);leaves=sorted(m.leaves[:m.leaf_count]);losses=[(.2,.3),(.6,.7),(.9,1.0)]
 if tie:losses=[(.2,.3),(.6,.7),(.6,.7)]
 for z in rs:
  if z.kind==6:z.direction=1;z.lower,z.upper=losses[leaves.index(z.leaf)];z.limit=2
 x=o.call(lib,m,rs);assert x[0]==0;g=e.call(lib,m,x[1]);return m,x[1],g[1],(mk,rs,x,g)
def call(lib,m,x,g,a,b,mi=None,oi=None,gi=None):
 r=Req(C.sizeof(Req),91,1,1,427,9101,9102,a,b,e.identity(lib,m)if mi is None else mi,e.identity(lib,x)if oi is None else oi,e.identity(lib,g)if gi is None else gi,C.pointer(m),C.pointer(x),C.pointer(g));c=Cert();s=Summary();C.memset(C.byref(c),0xA5,C.sizeof(c));C.memset(C.byref(s),0x5A,C.sizeof(s));before=(bytes(c),bytes(s));rc=lib.wm_validate_exact_cvar_terminal_loss(C.byref(r),C.byref(c),C.byref(s));return rc,c,s,before,r
def ref(m,x,a,b,upper):
 decimal.getcontext().prec=100;atoms=[]
 for k in range(x.row_count):
  if x.kinds[k]==6:
   j=next(q for q in range(m.leaf_count)if m.leaves[q]==x.leaves[k]);atoms.append((decimal.Decimal.from_float(x.uppers[k]if upper else x.lowers[k]),decimal.Decimal(m.leaf_nums[j])/decimal.Decimal(m.leaf_dens[j]),x.leaves[k]))
 atoms.sort();alpha=decimal.Decimal(a)/decimal.Decimal(b);cum=decimal.Decimal(0);var=None
 for loss,p,_ in atoms:
  cum+=p
  if var is None and cum>=alpha:var=loss
 vals=[]
 for eta,_,_ in atoms:vals.append(eta+sum(p*max(decimal.Decimal(0),loss-eta)for loss,p,_ in atoms)/(decimal.Decimal(1)-alpha))
 return var,min(vals),sum(loss*p for loss,p,_ in atoms)
def main():
 lib=C.CDLL(str(DLL));lib.wm_validate_exact_cvar_terminal_loss.restype=C.c_uint32;m,x,g,keep=parents(lib);cases=[(1,2),(3,5),(4,5)];ok=True;contain=True;dom=True
 for a,b in cases:
  z=call(lib,m,x,g,a,b);ok&=z[0]==0 and z[1].valid and z[1].kind==6
  rl,cl,el=ref(m,x,a,b,False);ru,cu,eu=ref(m,x,a,b,True);contain&=decimal.Decimal.from_float(z[1].var_lower)==rl and decimal.Decimal.from_float(z[1].var_upper)==ru and decimal.Decimal.from_float(z[1].cvar_lower)<=cl<=cu<=decimal.Decimal.from_float(z[1].cvar_upper);dom&=z[1].cvar_lower>=z[1].expected_lower and z[1].cvar_upper>=z[1].expected_upper
 tm,tx,tg,tk=parents(lib,tie=True);t1=call(lib,tm,tx,tg,3,5);t2=call(lib,tm,tx,tg,4,5);ties=t1[0]==t2[0]==0 and t1[1].var_lower==t2[1].var_lower==.6
 authority=not any((t1[2].runtime,t1[2].hardware,t1[2].execution,t1[2].ranking,t1[2].safety));am,ax,ag,ak=parents(lib,True);bad=[]
 tests=[call(lib,m,x,g,0,1),call(lib,m,x,g,1,1),call(lib,m,x,g,2,1),call(lib,m,x,g,1,2,e.identity(lib,m)+1),call(lib,m,x,g,1,2,None,e.identity(lib,x)+1),call(lib,m,x,g,1,2,None,None,e.identity(lib,g)+1),call(lib,am,ax,ag,1,2)]
 x2=o.Cert.from_buffer_copy(bytes(x));x2.lowers[5]=math.nan;tests.append(call(lib,m,x2,g,1,2,e.identity(lib,m),e.identity(lib,x2),e.identity(lib,g)))
 x3=o.Cert.from_buffer_copy(bytes(x));x3.dims[5][0]=1;tests.append(call(lib,m,x3,g,1,2,e.identity(lib,m),e.identity(lib,x3),e.identity(lib,g)))
 bad=all(z[0]!=0 and bytes(z[1])==z[3][0]and bytes(z[2])==z[3][1]for z in tests)
 md=json.loads((R/'build-round427/worldmodel-action-filter-metadata.json').read_text());suite=subprocess.run(['ctest','--test-dir',str(R/'build-round427'),'-C','Release','--output-on-failure'],capture_output=True,text=True);count=suite.stdout.count('   Passed');gates={'multiple_exact_confidence_levels':ok,'exact_var_and_high_precision_cvar_contained':contain,'cvar_dominates_expected_loss':dom,'atom_equality_and_ties_deterministic':ties,'invalid_alpha_stale_dimensional_nonfinite_abstaining_rejected':bad,'ranking_safety_execution_denied':authority,'package_metadata_abi91':md.get('exact_cvar_terminal_loss_abi_version')==91,'native_suite_94_of_94':suite.returncode==0 and count==94};report={'round':427,'result':'PASS'if all(gates.values())else'FAIL','gates':gates,'confidence_levels':['1/2','3/5','4/5'],'quantity':'dimensionless terminal loss','inputs_empirically_validated':False,'action_ranking_authorized':False,'native_tests':f'{count}/94','project_complete':False};(R/'data/round-427-exact-cvar-terminal-loss.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if report['result']=='PASS'else 1
if __name__=='__main__':raise SystemExit(main())
