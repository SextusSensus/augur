"""Focused ABI82 canonical ABI62-over-ABI81 verifier."""
import ctypes as C, importlib.util, json, pathlib, subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build-round418/Release/worldmodel_action_filter.dll';N=32
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r418logic_for_canon','418_abi62_witness_correction_harness.py')
class Portable(C.Structure):
 _fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in ('accepted','status','valid','abstained','dimension','revision','steps','r0')]+[(x,C.c_uint64)for x in ('evidence','model','provenance','controller_sample','embodiment','state','candidate','space')]+[('dt',C.c_double),('rho',C.c_double)]+[(x,C.c_uint32)for x in ('kind','logical','canonical','r1')]+[('child',C.c_uint64),('channels',C.c_uint64*N),('lower',(C.c_double*N)*N),('upper',(C.c_double*N)*N)]+[(x,C.c_double*N)for x in ('p0','pw','v0','vw','f0','fw','pmax','vmax','fmax','pmargin','vmargin','fmargin')]
def native(lib,axes,valid=True):
 er,ei,ec,keep=h.upstream(lib,valid);z=h.call(lib,er,ei,ec,axes);assert z[0]==0;return z[1],ec,(er,ei,keep,z)
def canon(lib,c,child):
 sz=lib.wm_canonical_closed_loop_error_tube_size;enc=lib.wm_encode_canonical_closed_loop_error_tube;dec=lib.wm_decode_canonical_closed_loop_error_tube;res=lib.wm_resolve_canonical_closed_loop_error_tube;sz.restype=enc.restype=dec.restype=res.restype=C.c_uint32;n=C.c_size_t();assert sz(C.byref(c),C.byref(n))==0;B=(C.c_ubyte*n.value)();w=C.c_size_t();assert enc(C.byref(c),B,n.value,C.byref(w))==0;p=Portable();assert dec(B,n.value,C.byref(p))==0;o=h.CorrectedCert();assert res(C.byref(p),C.byref(child),C.byref(o))==0;return bytes(B),p,o
def main():
 lib=C.CDLL(str(DLL));axes=[h.h.axis(100,(.2,.1)),h.h.axis(101,(.1,.2))];good=native(lib,axes);perm=native(lib,list(reversed(axes)));non=native(lib,[h.h.axis(100,(.8,.3)),h.h.axis(101,(.1,.8))]);escape=native(lib,[h.h.axis(100,(.2,.1),.01,2),axes[1]]);abst=native(lib,[],False);raw=(good,perm,non,escape,abst);cases=[(x,canon(lib,x[0],x[1])) for x in raw]
 replay=all(bytes(x[0][0])==bytes(x[1][2]) for x in cases);order=cases[0][1][0]==cases[1][1][0];states=cases[0][1][1].valid==cases[1][1][1].valid==1 and all(cases[k][1][1].abstained==1 for k in (2,3,4));lengths=[len(x[1][0]) for x in cases]==[424,424,424,424,152]
 p=cases[0][1][1];witness=p.lower[0][0]==.2 and p.upper[0][1]==.1 and p.p0[0]==.01 and p.pw[0]==.001 and p.steps==5
 dig=lib.wm_digest_canonical_transient_energy_budget;dig.restype=C.c_uint32;d=C.c_uint64();assert dig(C.byref(good[1]),C.byref(d))==0;bound=p.child==d.value and (p.kind,p.logical,p.canonical)==(12,61,81)
 dec=lib.wm_decode_canonical_closed_loop_error_tube;res=lib.wm_resolve_canonical_closed_loop_error_tube;wire=cases[0][1][0];mal=[]
 for bad in(wire[:-1],wire+b'\0',b'BAD!'+wire[4:],wire[:4]+(2).to_bytes(4,'little')+wire[8:]):
  X=(C.c_ubyte*len(bad)).from_buffer_copy(bad);q=Portable();C.memset(C.byref(q),0xA5,C.sizeof(q));before=bytes(q);mal.append(dec(X,len(bad),C.byref(q))!=0 and bytes(q)==before)
 tam=[]
 for offset in(120,160,192,240,264):
  bad=bytearray(wire);bad[offset]^=1;X=(C.c_ubyte*len(bad)).from_buffer_copy(bad);q=Portable();decoded=dec(X,len(bad),C.byref(q))==0;o=h.CorrectedCert();C.memset(C.byref(o),0xA5,C.sizeof(o));before=bytes(o);tam.append((not decoded)or(res(C.byref(q),C.byref(good[1]),C.byref(o))!=0 and bytes(o)==before))
 wrong=Portable.from_buffer_copy(bytes(p));wrong.child+=1;o=h.CorrectedCert();C.memset(C.byref(o),0xA5,C.sizeof(o));before=bytes(o);wrong_child=res(C.byref(wrong),C.byref(good[1]),C.byref(o))!=0 and bytes(o)==before
 small=(C.c_ubyte*423)();written=C.c_size_t(999);capacity=lib.wm_encode_canonical_closed_loop_error_tube(C.byref(good[0]),small,423,C.byref(written))!=0 and written.value==999
 md=json.loads((R/'build-round418/worldmodel-action-filter-metadata.json').read_text());suite=subprocess.run(['ctest','--test-dir',str(R/'build-round418'),'-C','Release','--output-on-failure'],capture_output=True,text=True);count=suite.stdout.count('   Passed')
 gates={'nominal_permuted_noncontractive_escape_abstention_replay':replay,'axis_order_independent_identity':order,'tube_feasibility_state_machine':states,'complete_controller_recurrence_witnesses':witness,'variable_canonical_lengths':lengths,'canonical_abi81_child_digest_bound':bound,'matrix_radius_maximum_margin_contraction_tamper_rejected':all(tam),'malformed_wrong_child_capacity_atomic':all(mal)and wrong_child and capacity,'package_metadata_abi82':md.get('canonical_closed_loop_error_tube_abi_version')==82,'native_suite_85_of_85':suite.returncode==0 and count==85}
 report={'round':418,'result':'PASS'if all(gates.values())else'FAIL','gates':gates,'parent_bytes':{'two_axis':424,'abstained':152},'two_axis_child_graph_bytes':3180,'portable_through_logical_abi':62,'native_tests':f'{count}/85','full_abi66_portability_complete':False,'project_complete':False};(R/'data/round-418-canonical-closed-loop-error-tube.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if report['result']=='PASS'else 1
if __name__=='__main__':raise SystemExit(main())
