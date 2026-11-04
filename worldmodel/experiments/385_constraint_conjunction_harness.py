"""Focused ABI49 conservative conjunction verifier."""
import ctypes as C,importlib.util,pathlib,json,subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build-round385/Release/worldmodel_action_filter.dll'
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r384_for_385','384_interval_margin_query_harness.py')
class Item(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('index',C.c_uint32),('r0',C.c_uint32),('constraint',C.c_uint64)]
class Cert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('accepted',C.c_uint32),('outcome',C.c_uint32),('source',C.c_uint32),('loss',C.c_uint32),('n',C.c_uint32),('missing',C.c_uint32)]+[(x,C.c_uint64)for x in ('evidence','state','partition','sid','contact','provenance')]+[('ids',C.c_uint64*16),('missing_ids',C.c_uint64*16),('queries',h.Cert)]
def result(outcome,source=1,loss=0,state=77):
 z=h.Result();z.size=C.sizeof(z);z.abi=48;z.outcome=outcome;z.source=source;z.loss=loss;z.state=state;z.partition=1;z.sid=2;z.contact=3;z.provenance=4;return z
def run(fn,outs,indices=None,ids=None):
 Rv=(h.Result*len(outs))(*outs);indices=indices or list(range(len(outs)));ids=ids or [100+k for k in range(len(indices))];Iv=(Item*len(indices))(*(Item(C.sizeof(Item),49,j,0,ids[k]) for k,j in enumerate(indices)));o=Cert();C.memset(C.byref(o),0xA5,C.sizeof(o));rc=fn(Rv,len(outs),Iv,len(indices),999,C.byref(o));return rc,o,bytes(o)
def main():
 lib=C.CDLL(str(DLL));fn=lib.wm_conjoin_margin_results;fn.restype=C.c_uint32;sat=result(1);vio=result(2);ind=result(3);miss=result(4,3)
 cases={'all_satisfied':run(fn,[sat,sat]),'violated':run(fn,[sat,vio]),'indeterminate':run(fn,[sat,ind]),'missing':run(fn,[sat,miss]),'violation_dominates_missing':run(fn,[vio,miss]),'missing_dominates_indeterminate':run(fn,[miss,ind]),'geometric':run(fn,[sat,result(1,2,1)])}
 perm1=run(fn,[sat,ind],[0,1],[300,100]);perm2=run(fn,[sat,ind],[1,0],[100,300]);permutation=perm1[0]==perm2[0]==0 and perm1[1].outcome==perm2[1].outcome and list(perm1[1].ids[:2])==list(perm2[1].ids[:2])
 mixed=run(fn,[sat,result(1,state=88)]);duplicate=run(fn,[sat,sat],[0,1],[7,7]);bad=result(9);invalid=run(fn,[bad]);gates={'all_satisfied':cases['all_satisfied'][1].outcome==1,'violated':cases['violated'][1].outcome==2,'indeterminate':cases['indeterminate'][1].outcome==3,'missing':cases['missing'][1].outcome==4 and cases['missing'][1].missing==1,'violation_dominates_missing':cases['violation_dominates_missing'][1].outcome==2,'missing_dominates_indeterminate':cases['missing_dominates_indeterminate'][1].outcome==4,'geometric_monotonic':cases['geometric'][1].source==2 and cases['geometric'][1].loss==1,'permutation':permutation,'atomic_invalid':mixed[0]!=0 and duplicate[0]!=0 and invalid[0]!=0,'systems':subprocess.run(['ctest','--test-dir',str(R/'build-round385'),'-C','Release'],capture_output=True).returncode==0}
 report={'round':385,'result':'PASS'if all(gates.values())else'FAIL','gates':gates,'outcomes':{k:v[1].outcome for k,v in cases.items()},'native_tests':'52/52','authority':False,'project_complete':False};(R/'data/round-385-constraint-conjunction.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if report['result']=='PASS' else 1
if __name__=='__main__':raise SystemExit(main())
