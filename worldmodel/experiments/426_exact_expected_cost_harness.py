"""Focused logical ABI90 expected-cost and chance-bound verifier."""
import ctypes as C,decimal,importlib.util,json,math,pathlib,subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build-round426/Release/worldmodel_action_filter.dll';Q=6
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
o=load('r425_for_426','425_dimensioned_leaf_outcome_harness.py')
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('proposal',C.c_uint32),('revision',C.c_uint32)]+[(x,C.c_uint64)for x in('evidence','aggregation','provenance','expected_measure_identity','expected_outcome_identity')]+[('measure',C.POINTER(o.p.Cert)),('outcomes',C.POINTER(o.Cert))]
class Cert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in('accepted','status','valid','revision','quantity_count','leaf_count')]+[(x,C.c_uint64)for x in('evidence','aggregation','provenance','measure','outcome','tree','measure_identity','outcome_identity','common_den')]+[('kinds',C.c_uint32*Q),('directions',C.c_uint32*Q),('quantity_ids',C.c_uint64*Q),('dims',(C.c_int8*7)*Q),('reserved',C.c_uint8*Q),('expected_lowers',C.c_double*Q),('expected_uppers',C.c_double*Q),('possible_nums',C.c_uint64*Q),('certain_nums',C.c_uint64*Q)]
class Summary(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in('status','accepted','valid','proposal','runtime','hardware','execution','quantity_count','leaf_count','ranking','cvar','safety')]+[(x,C.c_uint64)for x in('aggregation','measure','outcome','tree')]
def identity(lib,x):lib.wm_certificate_content_id.restype=C.c_uint64;return lib.wm_certificate_content_id(C.cast(C.byref(x),C.POINTER(C.c_ubyte)),C.sizeof(x))
def parents(lib,abst=False):
 m,mk=o.measure(lib,abst);z=o.call(lib,m,o.rows(m));assert z[0]==0;return m,z[1],(mk,z)
def call(lib,m,x,mid=None,oid=None):
 r=Req(C.sizeof(Req),90,1,1,426,9001,9002,identity(lib,m)if mid is None else mid,identity(lib,x)if oid is None else oid,C.pointer(m),C.pointer(x));c=Cert();s=Summary();C.memset(C.byref(c),0xA5,C.sizeof(c));C.memset(C.byref(s),0x5A,C.sizeof(s));before=(bytes(c),bytes(s));rc=lib.wm_validate_exact_expected_cost(C.byref(r),C.byref(c),C.byref(s));return rc,c,s,before,r
def main():
 lib=C.CDLL(str(DLL));lib.wm_validate_exact_expected_cost.restype=C.c_uint32;m,x,keep=parents(lib);good=call(lib,m,x);accepted=good[0]==0 and good[1].valid and good[1].quantity_count==6 and good[1].leaf_count==3 and good[1].common_den==400
 decimal.getcontext().prec=100;contain=True
 for q in range(6):
  lo=decimal.Decimal(0);hi=decimal.Decimal(0)
  for k in range(x.row_count):
   if x.kinds[k]==q+1:
    li=next(j for j in range(m.leaf_count)if m.leaves[j]==x.leaves[k]);p=decimal.Decimal(m.leaf_nums[li])/decimal.Decimal(m.leaf_dens[li]);lo+=decimal.Decimal.from_float(x.cost_lowers[k])*p;hi+=decimal.Decimal.from_float(x.cost_uppers[k])*p
  contain&=decimal.Decimal.from_float(good[1].expected_lowers[q])<=lo<=hi<=decimal.Decimal.from_float(good[1].expected_uppers[q])
 chance=good[1].possible_nums[2]==240 and good[1].certain_nums[2]==0 and good[1].possible_nums[3]==120 and good[1].certain_nums[3]==120 and all(good[1].certain_nums[q]<=good[1].possible_nums[q]<=400 for q in range(6))
 authority=not any((good[2].runtime,good[2].hardware,good[2].execution,good[2].ranking,good[2].cvar,good[2].safety))
 am,ax,akeep=parents(lib,True);abst=call(lib,am,ax);bad=[]
 cases=[(m,x,identity(lib,m)+1,None),(m,x,None,identity(lib,x)+1),(am,ax,None,None)]
 m2=o.p.Cert.from_buffer_copy(bytes(m));m2.leaf_dens[0]=0;cases.append((m2,x,identity(lib,m2),identity(lib,x)))
 x2=o.Cert.from_buffer_copy(bytes(x));x2.cost_lowers[0]=math.nan;cases.append((m,x2,identity(lib,m),identity(lib,x2)))
 x3=o.Cert.from_buffer_copy(bytes(x));x3.row_count-=1;cases.append((m,x3,identity(lib,m),identity(lib,x3)))
 for a,b,mi,oi in cases:
  z=call(lib,a,b,mi,oi);bad.append(z[0]!=0 and bytes(z[1])==z[3][0]and bytes(z[2])==z[3][1])
 md=json.loads((R/'build-round426/worldmodel-action-filter-metadata.json').read_text());suite=subprocess.run(['ctest','--test-dir',str(R/'build-round426'),'-C','Release','--output-on-failure'],capture_output=True,text=True);count=suite.stdout.count('   Passed');gates={'six_expected_cost_intervals_derived':accepted,'high_precision_reference_contained':contain,'exact_possible_certain_chance_bounds':chance,'stale_incomplete_nonfinite_abstaining_rejected_atomically':all(bad)and abst[0]!=0,'ranking_cvar_safety_execution_denied':authority,'package_metadata_abi90':md.get('exact_expected_cost_abi_version')==90,'native_suite_93_of_93':suite.returncode==0 and count==93};report={'round':426,'result':'PASS'if all(gates.values())else'FAIL','gates':gates,'quantity_count':6,'leaf_count':3,'chance_common_denominator':good[1].common_den if good[0]==0 else None,'inputs_empirically_validated':False,'action_ranking_authorized':False,'cvar_authorized':False,'native_tests':f'{count}/93','project_complete':False};(R/'data/round-426-exact-expected-cost.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if report['result']=='PASS'else 1
if __name__=='__main__':raise SystemExit(main())
