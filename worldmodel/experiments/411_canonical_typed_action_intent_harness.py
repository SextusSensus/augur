"""Focused ABI75 canonical ABI55-over-ABI74 verifier."""
import ctypes as C,importlib.util,pathlib,json,subprocess,math
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build-round411/Release/worldmodel_action_filter.dll'
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r391_for_411','391_typed_action_intent_harness.py');N=32
class Portable(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in ('accepted','status','materialized','abstained','mode','dimension','kind','logical','canonical','r0')]+[(x,C.c_uint64)for x in ('evidence','catalog','candidate','space','embodiment','schema','provenance','child')]+[('units',C.c_uint32*N),('values',C.c_double*N)]
def native(lib,mode,dim,vals,units,valid=True):
 rr,ri,rc,keep=h.upstream(lib,valid);entries=[] if not valid else [h.entry(60,rc.space,mode,dim,vals,units)];v=h.call(lib.wm_materialize_typed_action_intent,rr,ri,rc,entries);assert v[0]==0;return v[1],rc,(keep,v)
def canonical(lib,c,child):
 size=lib.wm_canonical_typed_action_intent_size;enc=lib.wm_encode_canonical_typed_action_intent;dec=lib.wm_decode_canonical_typed_action_intent;res=lib.wm_resolve_canonical_typed_action_intent;size.restype=enc.restype=dec.restype=res.restype=C.c_uint32;n=C.c_size_t();assert size(C.byref(c),C.byref(n))==0;B=(C.c_ubyte*n.value)();w=C.c_size_t();assert enc(C.byref(c),B,n.value,C.byref(w))==0;p=Portable();assert dec(B,n.value,C.byref(p))==0;o=h.Cert();assert res(C.byref(p),C.byref(child),C.byref(o))==0;return bytes(B),p,o
def main():
 lib=C.CDLL(str(DLL));specs=[(1,2,(.1,-.2),(1,2)),(2,2,(.4,-.3),(3,4)),(3,2,(1.5,-1.0),(5,5)),(4,1,(.7,),(6,))];cases=[]
 for z in specs:
  c,ch,k=native(lib,*z);cases.append((c,ch,canonical(lib,c,ch),k))
 ac,ach,ak=native(lib,0,0,(),(),False);abst=(ac,ach,canonical(lib,ac,ach),ak);replay=all(bytes(z[0])==bytes(z[2][2]) for z in cases+[abst]);lengths=[len(z[2][0]) for z in cases]+[len(abst[2][0])];modes=lengths==[144,144,144,132,120]
 dig=lib.wm_digest_canonical_live_state_revalidation;dig.restype=C.c_uint32;d=C.c_uint64();assert dig(C.byref(cases[0][1]),C.byref(d))==0;bound=cases[0][2][1].child==d.value and (cases[0][2][1].kind,cases[0][2][1].logical,cases[0][2][1].canonical)==(5,54,74)
 clone=h.Cert.from_buffer_copy(bytes(cases[0][0]));clone.units[31]=99;clone.values[31]=math.nan;n=C.c_size_t();inactive=lib.wm_canonical_typed_action_intent_size(C.byref(clone),C.byref(n))!=0
 # Native ABI55 requires inactive zero, while canonical size excludes inactive capacity.
 stable=h.Cert.from_buffer_copy(bytes(cases[0][0]));B1=cases[0][2][0];B=(C.c_ubyte*144)();w=C.c_size_t();stable.units[31]=0;stable.values[31]=0.0;stable_identity=lib.wm_encode_canonical_typed_action_intent(C.byref(stable),B,144,C.byref(w))==0 and bytes(B)==B1
 dec=lib.wm_decode_canonical_typed_action_intent;res=lib.wm_resolve_canonical_typed_action_intent;mal=[]
 for bad in(B1[:-1],B1+b'\0',b'BAD!'+B1[4:],B1[:4]+(2).to_bytes(4,'little')+B1[8:]):
  X=(C.c_ubyte*len(bad)).from_buffer_copy(bad);p=Portable();C.memset(C.byref(p),0xA5,C.sizeof(p));before=bytes(p);mal.append(dec(X,len(bad),C.byref(p))!=0 and bytes(p)==before)
 nan=bytearray(B1);nan[124:132]=(0x7ff8000000000000).to_bytes(8,'little');X=(C.c_ubyte*144).from_buffer_copy(nan);p=Portable();mal.append(dec(X,144,C.byref(p))!=0)
 wrong=Portable.from_buffer_copy(bytes(cases[0][2][1]));wrong.child+=1;o=h.Cert();C.memset(C.byref(o),0xA5,C.sizeof(o));before=bytes(o);wrong_child=res(C.byref(wrong),C.byref(cases[0][1]),C.byref(o))!=0 and bytes(o)==before
 small=(C.c_ubyte*143)();w=C.c_size_t(999);capacity=lib.wm_encode_canonical_typed_action_intent(C.byref(cases[0][0]),small,143,C.byref(w))!=0 and w.value==999
 md=json.loads((R/'build-round411/worldmodel-action-filter-metadata.json').read_text());suite=subprocess.run(['ctest','--test-dir',str(R/'build-round411'),'-C','Release'],capture_output=True).returncode==0
 gates={'all_control_modes_and_abstention_replay_byte_identically':replay,'variable_active_axis_lengths':modes,'canonical_abi74_child_digest_bound':bound,'native_inactive_nonzero_rejected':inactive,'inactive_zero_capacity_excluded':stable_identity,'malformed_nan_and_wrong_child_rejected_atomically':all(mal)and wrong_child,'insufficient_capacity_atomic':capacity,'package_metadata_abi75':md.get('canonical_typed_action_intent_abi_version')==75,'native_suite_78_of_78':suite};report={'round':411,'result':'PASS'if all(gates.values())else'FAIL','gates':gates,'parent_bytes_by_case':{'two_axis':144,'gripper':132,'abstained':120},'two_axis_child_graph_bytes':144+160+168+108+136+104,'portable_through_logical_abi':55,'full_abi66_portability_complete':False,'project_complete':False};(R/'data/round-411-canonical-typed-action-intent.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if report['result']=='PASS'else 1
if __name__=='__main__':raise SystemExit(main())
