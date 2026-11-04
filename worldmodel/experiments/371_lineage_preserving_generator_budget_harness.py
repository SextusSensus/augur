"""Round 371 probe for lineage-prioritized fixed-order generator selection."""
import ctypes as C,importlib.util,pathlib
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build-round371/Release/worldmodel_action_filter.dll'
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r370_for_371','370_novel_representation_loss_harness.py');q=h.q
Set=h.h.h.h.h.h.h.Set
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('proposal',C.c_uint32),('r0',C.c_uint32),('hash',C.c_uint64),('tol',C.c_double),('br',C.POINTER(h.h.h.h.h.h.Req))]
class Inputs(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('bi',C.POINTER(h.h.h.h.h.h.Inputs)),('cert',C.POINTER(h.h.h.h.h.h.Cert))]
class Result(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in('reduced','nin','nout','kept','matched','selected')]+[('source',C.c_uint64),('rq',C.c_double),('rj',C.c_double),('output',Set)]
class Transition(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('certified',C.c_uint32),('matched',C.c_uint32),('unmatched',C.c_uint32),('r0',C.c_uint32),('r1',C.c_uint32),('r2',C.c_uint32),('fromid',C.c_uint64),('toid',C.c_uint64)]+[(x,C.c_double)for x in('rq','rj','bq','bj')]
class Prefix(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('order',C.c_uint32),('usable',C.c_uint32),('setid',C.c_uint64),('cell',C.c_uint64)]+[(x,C.c_double)for x in('nq','nj','lq','lj','metric')]
BaseResult=h.h.h.h.h.h.Result
class BaseCert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('accepted',C.c_uint32),('ns',C.c_uint32),('hash',C.c_uint64),('sets',BaseResult*128),('consistency',C.c_ubyte*19792)]
class Cert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in('accepted','ns','nt','good','np','usable')]+[('hash',C.c_uint64),('maximum',C.c_double),('baseline_maximum',C.c_double),('sets',Result*128),('transitions',Transition*128),('prefixes',Prefix*128),('baseline',BaseCert)]
class Sum(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in('status','accepted','ns','nt','good','np','usable','proposal','runtime','hardware','execution','r0')]+[('hash',C.c_uint64),('limit',C.c_uint64),('maximum',C.c_double),('baseline_maximum',C.c_double)]
def fixture(lib):
 nr,ni,k=h.refined(lib);ti=ni.gi.contents.ci.contents;red=ti.ri.contents;br=nr.gr.contents.cr.contents.rr.contents;r=Req(C.sizeof(Req),41,1,0,999,1e-18,C.cast(C.pointer(br),C.POINTER(h.h.h.h.h.h.Req)));i=Inputs(C.sizeof(Inputs),41,C.cast(C.pointer(red),C.POINTER(h.h.h.h.h.h.Inputs)),C.cast(ti.cert,C.POINTER(h.h.h.h.h.h.Cert)));return r,i,(nr,ni,k)
def call(fn,r,i):
 n=i.bi.contents.ci.contents.pi.contents.ki.contents.fi.contents.ai.contents.fi.contents.nc;o=Cert();f=(q.c18.In*n)();s=Sum();rc=fn(C.byref(r),C.byref(i),C.byref(o),f,n,C.byref(s));return rc,o,s
def main():
 lib=C.CDLL(str(DLL));fn=lib.wm_select_lineage_generator_budget;fn.restype=C.c_uint32;r,i,k=fixture(lib);rc,o,s=call(fn,r,i)
 changed=[]
 for z in o.sets[:o.ns]:
  b=next(x for x in o.baseline.sets[:o.baseline.ns]if x.source==z.source);ids=tuple(z.output.gids[:2]);bids=tuple(b.output.gids[:2])
  if ids!=bids:changed.append((z.source,z.matched,z.selected,ids,bids))
 print({'rc':rc,'accepted':o.accepted,'sets':o.ns,'transitions':(o.good,o.nt),'maximum':o.maximum,'baseline':o.baseline_maximum,'changed':changed})
 return 0
if __name__=='__main__':raise SystemExit(main())
