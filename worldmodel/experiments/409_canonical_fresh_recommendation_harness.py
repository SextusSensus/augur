"""Focused ABI73 canonical ABI53-over-ABI72 freshness verifier."""
import ctypes as C,importlib.util,pathlib,json,subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build-round409/Release/worldmodel_action_filter.dll'
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r389_for_409','389_fresh_recommendation_harness.py')
class Portable(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in ('accepted','status','current','abstained','unit','r0','kind','logical','canonical','r1')]+[(x,C.c_uint64)for x in ('evidence','episode','state','observation','clock','observed','evaluated','horizon','age','candidate','objective','space','provenance','child')]
def case(lib,observed,evaluated,horizon,child_abstain=False):
 br,bi,bc,keep=h.base(lib)
 if child_abstain:
  rr,ri,rank,k=h.h.ranking(lib,geometric_only=True);v=h.h.call(lib.wm_recommend_exact_candidate,rr,ri,rank);assert v[0]==0 and v[1].abstained;br,bi,bc=v[4],v[5],v[1];keep=(keep,k,v)
 native=h.call(lib.wm_bind_fresh_recommendation,br,bi,bc,observed,evaluated,horizon);assert native[0]==0
 enc=lib.wm_encode_canonical_fresh_recommendation;dec=lib.wm_decode_canonical_fresh_recommendation;res=lib.wm_resolve_canonical_fresh_recommendation;enc.restype=dec.restype=res.restype=C.c_uint32
 B=(C.c_ubyte*168)();w=C.c_size_t();assert enc(C.byref(native[1]),B,168,C.byref(w))==0 and w.value==168;p=Portable();assert dec(B,168,C.byref(p))==0;o=h.Cert();assert res(C.byref(p),C.byref(bc),C.byref(o))==0
 return native,bc,bytes(B),p,o,keep
def main():
 lib=C.CDLL(str(DLL));lo=case(lib,100,100,10);hi=case(lib,100,110,10);future=case(lib,100,99,10);stale=case(lib,100,111,10);child=case(lib,100,100,10,True)
 replay=all(bytes(z[4])==bytes(z[0][1]) for z in (lo,hi,future,stale,child));states=lo[3].current==hi[3].current==1 and lo[3].age==0 and hi[3].age==10 and all(z[3].abstained==1 and z[3].candidate==0 for z in (future,stale,child)) and future[3].age==0 and stale[3].age==11
 dig=lib.wm_digest_canonical_exact_recommendation;dig.restype=C.c_uint32;d=C.c_uint64();assert dig(C.byref(lo[1]),C.byref(d))==0;bound=lo[3].child==d.value and (lo[3].kind,lo[3].logical,lo[3].canonical)==(3,52,72)
 dec=lib.wm_decode_canonical_fresh_recommendation;res=lib.wm_resolve_canonical_fresh_recommendation
 malformed=[]
 for bad in (lo[2][:-1],lo[2]+b'\0',b'BAD!'+lo[2][4:],lo[2][:4]+(2).to_bytes(4,'little')+lo[2][8:]):
  X=(C.c_ubyte*len(bad)).from_buffer_copy(bad);p=Portable();C.memset(C.byref(p),0xA5,C.sizeof(p));before=bytes(p);malformed.append(dec(X,len(bad),C.byref(p))!=0 and bytes(p)==before)
 # Wire offsets: observed 80, evaluated 88, horizon 96, age 104, child digest 160.
 for offset,value in ((80,(1<<64)-5),(104,1)):
  bad=bytearray(lo[2]);bad[offset:offset+8]=value.to_bytes(8,'little');X=(C.c_ubyte*168).from_buffer_copy(bad);p=Portable();malformed.append(dec(X,168,C.byref(p))!=0)
 wrong=Portable.from_buffer_copy(bytes(lo[3]));wrong.child+=1;o=h.Cert();C.memset(C.byref(o),0xA5,C.sizeof(o));before=bytes(o);wrong_child=res(C.byref(wrong),C.byref(lo[1]),C.byref(o))!=0 and bytes(o)==before
 small=(C.c_ubyte*167)();w=C.c_size_t(999);capacity=lib.wm_encode_canonical_fresh_recommendation(C.byref(lo[0][1]),small,167,C.byref(w))!=0 and w.value==999
 md=json.loads((R/'build-round409/worldmodel-action-filter-metadata.json').read_text());suite=subprocess.run(['ctest','--test-dir',str(R/'build-round409'),'-C','Release'],capture_output=True).returncode==0
 gates={'boundary_future_stale_child_abstention_replay_byte_identically':replay,'freshness_state_machine_and_checked_age':states,'canonical_abi72_child_digest_bound':bound,'malformed_overflow_or_noncanonical_age_rejected_atomically':all(malformed),'wrong_child_rejected_atomically':wrong_child,'insufficient_capacity_atomic':capacity,'package_metadata_abi73':md.get('canonical_fresh_recommendation_abi_version')==73,'native_suite_76_of_76':suite}
 report={'round':409,'result':'PASS'if all(gates.values())else'FAIL','gates':gates,'parent_bytes':168,'recommended_child_graph_bytes':168+108+136+104,'portable_through_logical_abi':53,'full_abi66_portability_complete':False,'project_complete':False};(R/'data/round-409-canonical-fresh-recommendation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if report['result']=='PASS'else 1
if __name__=='__main__':raise SystemExit(main())
