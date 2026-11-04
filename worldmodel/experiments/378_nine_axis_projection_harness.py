"""Focused ABI43 verifier against the independent Round 377 construction."""
import ctypes as C, importlib.util, pathlib, json
R=pathlib.Path(__file__).resolve().parents[1]
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r374_for_378','374_full_lineage_reconstruction_harness.py')
DLL=R/'build-round378/Release/worldmodel_action_filter.dll'
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('proposal',C.c_uint32),('r0',C.c_uint32),('evidence',C.c_uint64),('reconstruction',C.POINTER(h.Req))]
class Inputs(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('inputs',C.POINTER(h.Inputs)),('certificate',C.POINTER(h.Cert))]
class Set(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('ng',C.c_uint32),('expanded',C.c_uint32)]+[(x,C.c_uint64)for x in ('setid','cell','partition','sid','contact','provenance')]+[(x,C.c_double)for x in ('cq','cj','kc','kr')]+[('gids',C.c_uint64*9),('gq',C.c_double*9),('gj',C.c_double*9),('kgid',C.c_uint64)]+[(x,C.c_uint32)for x in ('frame','tu','vu','au','ju','r0')]
class Transition(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('certified',C.c_uint32),('matched',C.c_uint32)]+[(x,C.c_uint64)for x in ('partition','fromset','toset','sid','contact')]
class Cert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('accepted',C.c_uint32),('projected',C.c_uint32),('ns',C.c_uint32),('nt',C.c_uint32),('certified',C.c_uint32),('zero',C.c_uint32),('evidence',C.c_uint64),('limit',C.c_uint64),('sets',Set*128),('transitions',Transition*128),('reconstruction',h.Cert)]
class Summary(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in ('status','accepted','projected','ns','maxg','nt','certified','zero','proposal','runtime','hardware','execution','r0')]+[('evidence',C.c_uint64),('limit',C.c_uint64)]
def main():
 lib=C.CDLL(str(DLL));rf=lib.wm_reconstruct_full_lineage_mesh;rf.restype=C.c_uint32;rr,ri,n,k=h.fixture(lib);rv=h.invoke(rf,rr,ri,n);assert rv[0]==0;base=rv[1]
 r=Req(C.sizeof(Req),43,1,0,0x37843,C.pointer(rr));i=Inputs(C.sizeof(Inputs),43,C.pointer(ri),C.pointer(base));o=Cert();s=Summary();f=(h.h.q.c18.In*n)();C.memset(C.byref(f),0xA5,C.sizeof(f));fn=lib.wm_project_nine_axis_semantics;fn.restype=C.c_uint32;rc=fn(C.byref(r),C.byref(i),C.byref(o),f,n,C.byref(s))
 witness=next(x for x in o.sets[:o.ns] if x.cell==4007);ids=list(witness.gids[:witness.ng]);rq=sum(abs(x) for x in witness.gq[:witness.ng]);rj=sum(abs(x) for x in witness.gj[:witness.ng]);source=next(x for x in base.sets[:base.ns] if x.cell==4007);srq=sum(abs(source.gq[j]) for j in range(source.ng));srj=sum(abs(source.gj[j]) for j in range(source.ng))
 report={'round':378,'rc':rc,'accepted':o.accepted,'projected':o.projected,'sets':o.ns,'maximum_generators':s.maxg,'witness_generators':witness.ng,'witness_unique':len(ids)==len(set(ids)),'expanded_merges':witness.expanded,'transitions':[o.certified,o.nt],'zero_loss_prefixes':o.zero,'geometry_equal':rq==srq and rj==srj,'authority':[s.runtime,s.hardware,s.execution]}
 report['result']='PASS' if rc==0 and o.accepted and o.projected and o.ns==9 and s.maxg==9 and witness.ng==9 and report['witness_unique'] and witness.expanded==1 and o.certified==o.nt==7 and o.zero==9 and report['geometry_equal'] and not any(report['authority']) else 'FAIL'
 (R/'data/round-378-nine-axis-projection.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if report['result']=='PASS' else 1
if __name__=='__main__':raise SystemExit(main())
