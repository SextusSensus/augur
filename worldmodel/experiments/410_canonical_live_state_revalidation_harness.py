"""Focused ABI74 canonical ABI54-over-ABI73 verifier."""
import ctypes as C,importlib.util,pathlib,json,subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build-round410/Release/worldmodel_action_filter.dll'
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r390_for_410','390_live_state_revalidation_harness.py')
class Portable(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in ('accepted','status','revalidated','abstained','episode_match','state_match','observation_nondecreasing','time_match','kind','logical','canonical','r0')]+[(x,C.c_uint64)for x in ('evidence','sample','episode','state','observation','clock','sample_time','candidate','objective','space','provenance','child')]
def case(lib,**kw):
 evaluated=kw.pop('evaluated',105);fr,fi,fc,keep=h.base(lib,evaluated);native=h.call(lib.wm_revalidate_live_state,fr,fi,fc,**kw);assert native[0]==0
 enc=lib.wm_encode_canonical_live_state_revalidation;dec=lib.wm_decode_canonical_live_state_revalidation;res=lib.wm_resolve_canonical_live_state_revalidation;enc.restype=dec.restype=res.restype=C.c_uint32
 B=(C.c_ubyte*160)();w=C.c_size_t();assert enc(C.byref(native[1]),B,160,C.byref(w))==0;p=Portable();assert dec(B,160,C.byref(p))==0;o=h.Cert();assert res(C.byref(p),C.byref(fc),C.byref(o))==0;return native,fc,bytes(B),p,o,keep
def main():
 lib=C.CDLL(str(DLL));same=case(lib);newer=case(lib,observation=14);episode=case(lib,episode=8);state=case(lib,state=12);older=case(lib,observation=12);time=case(lib,sample_time=104);stale=case(lib,evaluated=111)
 cases=(same,newer,episode,state,older,time,stale);replay=all(bytes(z[4])==bytes(z[0][1]) for z in cases);states=all(z[3].revalidated==1 and z[3].candidate==60 for z in (same,newer)) and all(z[3].abstained==1 and z[3].candidate==0 for z in (episode,state,older,time,stale))
 predicates=(episode[3].episode_match==0 and state[3].state_match==0 and older[3].observation_nondecreasing==0 and time[3].time_match==0 and stale[3].episode_match==stale[3].state_match==stale[3].observation_nondecreasing==stale[3].time_match==1)
 dig=lib.wm_digest_canonical_fresh_recommendation;dig.restype=C.c_uint32;d=C.c_uint64();assert dig(C.byref(same[1]),C.byref(d))==0;bound=same[3].child==d.value and (same[3].kind,same[3].logical,same[3].canonical)==(4,53,73)
 dec=lib.wm_decode_canonical_live_state_revalidation;res=lib.wm_resolve_canonical_live_state_revalidation;malformed=[]
 for bad in(same[2][:-1],same[2]+b'\0',b'BAD!'+same[2][4:],same[2][:4]+(2).to_bytes(4,'little')+same[2][8:]):
  X=(C.c_ubyte*len(bad)).from_buffer_copy(bad);p=Portable();C.memset(C.byref(p),0xA5,C.sizeof(p));before=bytes(p);malformed.append(dec(X,len(bad),C.byref(p))!=0 and bytes(p)==before)
 # Flip the serialized episode predicate while keeping the episode evidence unchanged.
 bad=bytearray(episode[2]);bad[32:36]=(1).to_bytes(4,'little');X=(C.c_ubyte*160).from_buffer_copy(bad);p=Portable();assert dec(X,160,C.byref(p))==0;o=h.Cert();C.memset(C.byref(o),0xA5,C.sizeof(o));before=bytes(o);predicate_tamper=res(C.byref(p),C.byref(episode[1]),C.byref(o))!=0 and bytes(o)==before
 wrong=Portable.from_buffer_copy(bytes(same[3]));wrong.child+=1;o=h.Cert();C.memset(C.byref(o),0xA5,C.sizeof(o));before=bytes(o);wrong_child=res(C.byref(wrong),C.byref(same[1]),C.byref(o))!=0 and bytes(o)==before
 small=(C.c_ubyte*159)();w=C.c_size_t(999);capacity=lib.wm_encode_canonical_live_state_revalidation(C.byref(same[0][1]),small,159,C.byref(w))!=0 and w.value==999
 md=json.loads((R/'build-round410/worldmodel-action-filter-metadata.json').read_text());suite=subprocess.run(['ctest','--test-dir',str(R/'build-round410'),'-C','Release'],capture_output=True).returncode==0
 gates={'exact_newer_mismatch_and_stale_replay_byte_identically':replay,'revalidated_abstained_state_machine':states,'match_predicates_preserved':predicates,'canonical_abi73_child_digest_bound':bound,'predicate_tamper_rejected_atomically':predicate_tamper,'malformed_and_wrong_child_rejected_atomically':all(malformed)and wrong_child,'insufficient_capacity_atomic':capacity,'package_metadata_abi74':md.get('canonical_live_state_revalidation_abi_version')==74,'native_suite_77_of_77':suite};report={'round':410,'result':'PASS'if all(gates.values())else'FAIL','gates':gates,'parent_bytes':160,'revalidated_child_graph_bytes':160+168+108+136+104,'portable_through_logical_abi':54,'full_abi66_portability_complete':False,'project_complete':False};(R/'data/round-410-canonical-live-state-revalidation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if report['result']=='PASS'else 1
if __name__=='__main__':raise SystemExit(main())
