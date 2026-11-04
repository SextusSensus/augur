"""Round 369 verifier scaffold for bounded iterative refinement progress."""
import ctypes as C,importlib.util,pathlib
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build-round369/Release/worldmodel_action_filter.dll'
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r368_for_369','368_refined_mesh_replay_harness.py');q=h.q
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('proposal',C.c_uint32),('steps',C.c_uint32),('hash',C.c_uint64),('rr',C.POINTER(h.Req))]
class Inputs(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('ri',C.POINTER(h.Inputs))]
class Step(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('index',C.c_uint32),('committed',C.c_uint32)]+[(x,C.c_uint64)for x in('parent','left','right','hash')]+[(x,C.c_uint32)for x in('before_n','after_n','r0','r1')]+[('before',C.c_double),('after',C.c_double)]
class Cert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('accepted',C.c_uint32),('term',C.c_uint32)]+[(x,C.c_uint32)for x in('attempted','committed','nc','ns','useful','r0','r1','r2')]+[('hash',C.c_uint64),('limit',C.c_uint64),('trace',Step*128),('cells',h.Cell*128),('sets',h.XSet*128),('growth',h.Growth)]
class Sum(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in('status','accepted','term','attempted','committed','nc','useful','proposal','runtime','hardware','execution','r0')]+[('hash',C.c_uint64),('limit',C.c_uint64),('initial',C.c_double),('final',C.c_double)]
def fixture(lib,steps=4,**kw):
 rr,ri,k=h.fixture(lib,**kw);r=Req(C.sizeof(Req),39,1,steps,777,C.pointer(rr));i=Inputs(C.sizeof(Inputs),39,C.pointer(ri));return r,i,(rr,ri,k)
def call(fn,r,i,cap=None):
 n=i.ri.contents.ri.contents.gi.contents.ci.contents.ri.contents.ci.contents.pi.contents.ki.contents.fi.contents.ai.contents.fi.contents.nc if cap is None else cap;o=Cert();f=(q.c18.In*max(n,1))();s=Sum();
 for x in(o,f,s):C.memset(C.byref(x),0xA5,C.sizeof(x))
 rc=fn(C.byref(r),C.byref(i),C.byref(o),f,n,C.byref(s));return rc,o,f,s,bytes(o),bytes(f),bytes(s)
def main():
 lib=C.CDLL(str(DLL));fn=lib.wm_iterate_refined_mesh;fn.restype=C.c_uint32;r,i,k=fixture(lib);v=call(fn,r,i);o,s=v[1],v[3]
 print({'rc':v[0],'accepted':o.accepted,'termination':o.term,'attempted':o.attempted,'committed':o.committed,'cells':o.nc,'useful':o.useful,'initial':s.initial,'final':s.final,'steps':[(o.trace[z].committed,o.trace[z].before,o.trace[z].after)for z in range(min(o.attempted,8))]})
 return 0
if __name__=='__main__':raise SystemExit(main())
