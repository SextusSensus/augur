"""Focused logical ABI89 dimensioned scenario-leaf outcome verifier."""
import ctypes as C,importlib.util,json,math,pathlib,random,subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build-round425/Release/worldmodel_action_filter.dll';M=192
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
p=load('r424_for_425','424_exact_scenario_measure_harness.py')
DIMS=[(1,0,0,0,0,0,0),(1,0,-1,0,0,0,0),(1,1,-2,0,0,0,0),(1,1,-1,0,0,0,0),(2,1,-2,0,0,0,0),(0,0,0,0,0,0,0)]
class Row(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('kind',C.c_uint32),('direction',C.c_uint32),('leaf',C.c_uint64),('quantity',C.c_uint64),('provenance',C.c_uint64),('dims',C.c_int8*7),('r0',C.c_uint8),('lower',C.c_double),('upper',C.c_double),('limit',C.c_double)]
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('proposal',C.c_uint32),('revision',C.c_uint32)]+[(x,C.c_uint64)for x in('evidence','outcome','provenance','expected_measure_identity')]+[('measure',C.POINTER(p.Cert))]
class Inputs(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('rows',C.POINTER(Row)),('count',C.c_uint32),('r0',C.c_uint32)]
class Cert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in('accepted','status','valid','abstained','revision','leaf_count','row_count','quantity_count','possible_count','certain_count')]+[(x,C.c_uint64)for x in('evidence','outcome','provenance','measure','tree','measure_identity')]+[(x,C.c_uint64*M)for x in('leaves','quantities','row_provenance')]+[(x,C.c_uint32*M)for x in('kinds','directions')]+[('dims',(C.c_int8*7)*M),('reserved',C.c_uint8*M)]+[(x,C.c_double*M)for x in('lowers','uppers','limits','cost_lowers','cost_uppers')]+[(x,C.c_uint32*M)for x in('possible','certain')]
class Summary(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in('status','accepted','valid','abstained','proposal','runtime','hardware','execution','leaf_count','row_count','possible_count','certain_count','aggregation','r0')]+[(x,C.c_uint64)for x in('outcome','measure','tree','measure_identity')]
def measure(lib,abst=False):
 tree=p.t.fixture(lib,abst)[0];root=list(tree.nodes[0].transition_ids[:2]);child=list(tree.nodes[1].transition_ids[:2]);z=p.call(lib,tree,[(root[0],8),(root[1],12),(child[0],5),(child[1],15)]);assert z[0]==0;return z[1],z
def rows(m):
 out=[]
 for li,leaf in enumerate(sorted(m.leaves[:m.leaf_count])):
  for kind,d in enumerate(DIMS,1):
   lo=.1*kind+.01*li;hi=lo+.05;limit=hi+.01
   if li==1 and kind==3:limit=lo+.02
   if li==2 and kind==4:limit=lo-.01
   out.append(Row(C.sizeof(Row),89,kind,2 if kind==6 else 1,leaf,1000+kind,2000+li*10+kind,(C.c_int8*7)(*d),0,lo,hi,limit))
 return out
def identity(lib,m):lib.wm_certificate_content_id.restype=C.c_uint64;return lib.wm_certificate_content_id(C.cast(C.byref(m),C.POINTER(C.c_ubyte)),C.sizeof(m))
def call(lib,m,rs,expected=None):
 A=(Row*len(rs))(*rs);r=Req(C.sizeof(Req),89,1,1,425,8901,8902,identity(lib,m)if expected is None else expected,C.pointer(m));i=Inputs(C.sizeof(Inputs),89,A,len(rs),0);o=Cert();s=Summary();C.memset(C.byref(o),0xA5,C.sizeof(o));C.memset(C.byref(s),0x5A,C.sizeof(s));before=(bytes(o),bytes(s));rc=lib.wm_validate_dimensioned_leaf_outcomes(C.byref(r),C.byref(i),C.byref(o),C.byref(s));return rc,o,s,before,(A,r,i)
def main():
 lib=C.CDLL(str(DLL));lib.wm_validate_dimensioned_leaf_outcomes.restype=C.c_uint32;m,mk=measure(lib);am,ak=measure(lib,True);rs=rows(m);good=call(lib,m,rs);sh=list(rs);random.Random(425).shuffle(sh);perm=call(lib,m,sh);abst=call(lib,am,rows(am));accepted=good[0]==0 and good[1].valid and good[1].row_count==18 and good[1].quantity_count==6;order=bytes(good[1])==bytes(perm[1]);states=abst[0]==0 and abst[1].abstained and not abst[1].valid
 derived=good[1].possible_count==2 and good[1].certain_count==1 and sum(good[1].possible[:18])==2 and sum(good[1].certain[:18])==1
 decreasing=all(good[1].cost_lowers[k]==-good[1].uppers[k]and good[1].cost_uppers[k]==-good[1].lowers[k]for k in range(5,18,6));authority=not any((good[2].runtime,good[2].hardware,good[2].execution,good[2].aggregation))
 bad=[]
 variants=[]
 for mutate in range(8):
  q=[Row.from_buffer_copy(bytes(x))for x in rs]
  if mutate==0:q.pop()
  elif mutate==1:q[0].dims[0]=2
  elif mutate==2:q[0].lower=math.nan
  elif mutate==3:q[0].lower=q[0].upper+1
  elif mutate==4:q[0].kind=7
  elif mutate==5:q[1]=Row.from_buffer_copy(bytes(q[0]))
  elif mutate==6:q[0].leaf=999999
  else:q[0].quantity=0
  variants.append(q)
 for q in variants:
  z=call(lib,m,q);bad.append(z[0]!=0 and bytes(z[1])==z[3][0]and bytes(z[2])==z[3][1])
 m2=p.Cert.from_buffer_copy(bytes(m));m2.masses[0]+=1;stale=call(lib,m2,rs,identity(lib,m));stale_reject=stale[0]!=0 and bytes(stale[1])==stale[3][0]
 md=json.loads((R/'build-round425/worldmodel-action-filter-metadata.json').read_text());suite=subprocess.run(['ctest','--test-dir',str(R/'build-round425'),'-C','Release','--output-on-failure'],capture_output=True,text=True);count=suite.stdout.count('   Passed');gates={'six_dimensioned_quantities_per_leaf':accepted,'leaf_quantity_permutation_identity':order,'possible_and_certain_violations_derived':derived,'monotonic_cost_intervals_derived':decreasing,'physical_abstention_propagated':states,'invalid_units_intervals_rows_identity_rejected_atomically':all(bad),'stale_measure_identity_rejected_atomically':stale_reject,'aggregation_and_execution_authority_denied':authority,'package_metadata_abi89':md.get('dimensioned_leaf_outcome_abi_version')==89,'native_suite_92_of_92':suite.returncode==0 and count==92};report={'round':425,'result':'PASS'if all(gates.values())else'FAIL','gates':gates,'leaves':3,'rows':18,'quantity_kinds':6,'possible_violations':good[1].possible_count if good[0]==0 else None,'certain_violations':good[1].certain_count if good[0]==0 else None,'outcomes_empirically_validated':False,'aggregation_authorized':False,'native_tests':f'{count}/92','project_complete':False};(R/'data/round-425-dimensioned-leaf-outcomes.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if report['result']=='PASS'else 1
if __name__=='__main__':raise SystemExit(main())
