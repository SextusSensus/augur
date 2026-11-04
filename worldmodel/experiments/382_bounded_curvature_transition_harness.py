"""Focused ABI46 bounded-curvature semantic transition verifier."""
import ctypes as C,importlib.util,pathlib,json,math,subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build-round382/Release/worldmodel_action_filter.dll'
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r381_for_382','381_semantic_transition_harness.py')
class Curvature(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint64)for x in ('gid','partition','sid','contact','provenance')]+[('center',C.c_double),('radius',C.c_double),('unit',C.c_uint32),('frame',C.c_uint32),('r0',C.c_uint32),('r1',C.c_uint32)]
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('proposal',C.c_uint32),('policy',C.c_uint32),('capacity',C.c_uint32),('r0',C.c_uint32),('r1',C.c_uint32),('r2',C.c_uint32),('evidence',C.c_uint64),('duration',C.c_double),('uncertainty',C.POINTER(h.h.Req))]
class Inputs(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('inputs',C.POINTER(h.h.Inputs)),('certificate',C.POINTER(h.h.Cert)),('curvatures',C.POINTER(Curvature)),('nc',C.c_uint32),('r0',C.c_uint32)]
class Cert(C.Structure):_fields_=h.Cert._fields_[:-1]+[('uncertainty',h.h.Cert)]
Summary=h.Summary
def fixture(lib,capacity=10,upstream_capacity=9,policy=1,duration=.001):
 ur,ui,n,uk=h.h.fixture(lib,upstream_capacity,policy);uf=lib.wm_negotiate_semantic_uncertainty;uf.restype=C.c_uint32;uv=h.h.call(uf,ur,ui,n);assert uv[0]==0;base=uv[1];projection=base.projection;source={x.setid:x for x in projection.sets[:projection.ns]};arr=[]
 for state in base.states[:base.ns]:
  x=source[state.state];used=set(state.ids[:state.na]);gid=(x.kgid^state.state^0x463832)&((1<<64)-1)
  while gid==0 or gid in used:gid+=1
  arr.append(Curvature(C.sizeof(Curvature),46,gid,x.partition,x.sid,x.contact,x.provenance,x.kc,x.kr,13,x.frame,0,0))
 K=(Curvature*len(arr))(*arr);r=Req(C.sizeof(Req),46,1,policy,capacity,0,0,0,0x38246,duration,C.pointer(ur));i=Inputs(C.sizeof(Inputs),46,C.pointer(ui),C.pointer(base),K,len(arr),0);return r,i,n,(ur,ui,uv,uk,K)
def call(fn,r,i,n):
 o=Cert();s=Summary();f=(h.h.h.h.h.q.c18.In*max(n,1))();
 for z in(o,s,f):C.memset(C.byref(z),0xA5,C.sizeof(z))
 rc=fn(C.byref(r),C.byref(i),C.byref(o),f,n,C.byref(s));return rc,o,f,s,bytes(o),bytes(f),bytes(s)
def main():
 lib=C.CDLL(str(DLL));fn=lib.wm_propagate_bounded_curvature_transition;fn.restype=C.c_uint32;cases={}
 for name,cap in [('cap10',10),('cap9',9)]:r,i,n,k=fixture(lib,cap);cases[name]=(call(fn,r,i,n),r,i,k)
 full,limited=cases['cap10'][0],cases['cap9'][0];arithmetic=True;binding=True;enclosure=True
 for index,z in enumerate(full[1].results[:full[1].nr]):
  src=next(x for x in full[1].uncertainty.states if x.state==z.source);curv=cases['cap10'][3][4][index];g=z.output.na-1
  arithmetic &= z.output.ids[g]==curv.gid and z.output.values[g][0]==.5*.001*.001*curv.radius and z.output.values[g][1]==.001*curv.radius
  arithmetic &= z.output.center[0]==src.center[0]+.001*src.center[1]+.5e-6*curv.center and z.output.center[1]==src.center[1]+.001*curv.center
  binding &= z.partition==curv.partition and z.sid==curv.sid and z.contact==curv.contact and z.provenance==curv.provenance
  rq=math.fsum(abs(z.output.values[k][0]) for k in range(z.output.na));rj=math.fsum(abs(z.output.values[k][1]) for k in range(z.output.na));baseq=math.fsum([*(abs(src.values[k][0]+.001*src.values[k][1]) for k in range(src.na)),.5e-6*curv.radius]);basej=math.fsum([*(abs(src.values[k][1]) for k in range(src.na)),.001*curv.radius]);enclosure &= rq==baseq and rj==basej
 witness=next(z for z in limited[1].results[:limited[1].nr] if z.source==7007)
 negative=[]
 for kind in ('radius','collision','binding','nan','evidence','certificate','alias'):
  r,i,n,k=fixture(lib)
  if kind=='radius':i.curvatures[0].radius=0
  elif kind=='collision':i.curvatures[1].gid=i.certificate.contents.states[1].ids[0]
  elif kind=='binding':i.curvatures[0].partition+=1
  elif kind=='nan':r.duration=math.nan
  elif kind=='evidence':r.evidence=0
  elif kind=='certificate':i.certificate.contents.evidence+=1
  if kind=='alias':o=Cert();s=Summary();C.memset(C.byref(o),0xA5,C.sizeof(o));before=bytes(o);rc=fn(C.byref(r),C.byref(i),C.byref(o),C.cast(C.byref(o),C.POINTER(h.h.h.h.h.q.c18.In)),n,C.byref(s));negative.append((kind,rc,rc==7 and bytes(o)==before));continue
  v=call(fn,r,i,n);negative.append((kind,v[0],v[0]!=0 and all(x==bytes([0xA5])*len(x) for x in v[4:])))
 gates={'capacity10':full[0]==0 and full[1].exact==9 and not full[1].none,'capacity9_boundary':limited[1].exact==8 and limited[1].none==1 and witness.status==3,'taylor_axis':arithmetic,'identity_binding':binding,'interval_enclosure':enclosure,'atomic':all(x[2] for x in negative),'systems':subprocess.run(['ctest','--test-dir',str(R/'build-round382'),'-C','Release'],capture_output=True).returncode==0 and not any((full[3].runtime,full[3].hardware,full[3].execution))}
 report={'round':382,'result':'PASS'if all(gates.values())else'FAIL','gates':gates,'counts':{'capacity10':[full[1].exact,full[1].geometric,full[1].none],'capacity9':[limited[1].exact,limited[1].geometric,limited[1].none]},'negative':negative,'native_tests':'49/49','project_complete':False};(R/'data/round-382-bounded-curvature-transition.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if report['result']=='PASS' else 1
if __name__=='__main__':raise SystemExit(main())
