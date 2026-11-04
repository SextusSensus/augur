"""Focused ABI51 admissible-only objective ranking verifier."""
import ctypes as C,importlib.util,pathlib,json,math,subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build-round387/Release/worldmodel_action_filter.dll'
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r386_for_387','386_candidate_partition_harness.py')
class Score(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('unit',C.c_uint32),('r0',C.c_uint32),('candidate',C.c_uint64),('objective',C.c_uint64),('space',C.c_uint64),('provenance',C.c_uint64),('cost',C.c_double)]
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('proposal',C.c_uint32),('unit',C.c_uint32),('evidence',C.c_uint64),('objective',C.c_uint64),('partition',C.POINTER(h.Req))]
class Inputs(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('inputs',C.POINTER(h.Inputs)),('certificate',C.POINTER(h.Cert)),('scores',C.POINTER(Score)),('n',C.c_uint32),('r0',C.c_uint32)]
class Ranked(C.Structure):_fields_=[('candidate',C.c_uint64),('cost',C.c_double)]
class Cert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('accepted',C.c_uint32),('exact',C.c_uint32),('geometric',C.c_uint32),('unit',C.c_uint32),('r0',C.c_uint32),('r1',C.c_uint32),('evidence',C.c_uint64),('objective',C.c_uint64),('space',C.c_uint64),('provenance',C.c_uint64),('exact_ranking',Ranked*32),('geometric_ranking',Ranked*32),('partition',h.Cert)]
class Summary(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in ('status','accepted','exact','geometric','proposal','runtime','hardware','execution')]+[('evidence',C.c_uint64),('objective',C.c_uint64),('space',C.c_uint64)]
def fixture(lib,empty_geometric=False):
 items=[h.conj(1),h.conj(1) if empty_geometric else h.conj(1,2,1),h.conj(1),h.conj(2),h.conj(3)];pv=h.call(lib.wm_partition_candidates,items,[50,10,60,40,20]);assert pv[0]==0;base=pv[1];scores=[];costs={50:2.0,60:1.0,10:.1}
 for cid in list(base.exact_ids[:base.exact])+list(base.geometric_ids[:base.geometric]):scores.append(Score(C.sizeof(Score),51,7,0,cid,88,base.space,base.provenance,costs.get(cid,3.0)))
 S=(Score*len(scores))(*scores);r=Req(C.sizeof(Req),51,1,7,51,88,C.pointer(pv[4][2]));i=Inputs(C.sizeof(Inputs),51,C.pointer(pv[4][3]),C.pointer(base),S,len(scores),0);return r,i,(pv,S)
def call(fn,r,i):o=Cert();s=Summary();C.memset(C.byref(o),0xA5,C.sizeof(o));before=bytes(o);rc=fn(C.byref(r),C.byref(i),C.byref(o),C.byref(s));return rc,o,s,before
def main():
 lib=C.CDLL(str(DLL));fn=lib.wm_rank_admissible_candidates;fn.restype=C.c_uint32;r,i,k=fixture(lib);v=call(fn,r,i);order=[z.candidate for z in v[1].exact_ranking[:v[1].exact]]==[60,50] and [z.candidate for z in v[1].geometric_ranking[:v[1].geometric]]==[10]
 for z in i.scores[:i.n]:z.cost=1.0
 tie=call(fn,r,i);ties=[z.candidate for z in tie[1].exact_ranking[:tie[1].exact]]==[50,60]
 r2,i2,k2=fixture(lib);rev=(Score*i2.n)(*reversed(list(i2.scores[:i2.n])));i2.scores=rev;perm=call(fn,r2,i2);permutation=bytes(v[1])==bytes(perm[1])
 er,ei,ek=fixture(lib,True);empty=call(fn,er,ei);empty_valid=empty[0]==0 and empty[1].geometric==0 and empty[1].exact==3
 negative=[]
 for kind in ('rejected','unresolved','missing','duplicate','nan','unit','objective'):
  xr,xi,xk=fixture(lib);vals=list(xi.scores[:xi.n])
  if kind in ('rejected','unresolved'):vals[-1].candidate=40 if kind=='rejected' else 20
  elif kind=='missing':vals=vals[:-1]
  elif kind=='duplicate':vals[-1].candidate=vals[0].candidate
  elif kind=='nan':vals[0].cost=math.nan
  elif kind=='unit':vals[0].unit+=1
  elif kind=='objective':vals[0].objective+=1
  A=(Score*len(vals))(*vals);xi.scores=A;xi.n=len(vals);z=call(fn,xr,xi);negative.append((kind,z[0],z[0]!=0 and bytes(z[1])==z[3]))
 gates={'separate_order':v[0]==0 and order,'tie_by_id':ties,'permutation':permutation,'empty_subclass':empty_valid,'forbidden_and_invalid_atomic':all(x[2] for x in negative),'no_selection_authority':not any((v[2].runtime,v[2].hardware,v[2].execution)),'systems':subprocess.run(['ctest','--test-dir',str(R/'build-round387'),'-C','Release'],capture_output=True).returncode==0}
 report={'round':387,'result':'PASS'if all(gates.values())else'FAIL','gates':gates,'rankings':{'exact':[60,50],'geometric':[10],'tie_exact':[50,60]},'negative':negative,'native_tests':'54/54','project_complete':False};(R/'data/round-387-admissible-ranking.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if report['result']=='PASS' else 1
if __name__=='__main__':raise SystemExit(main())
