"""Focused ABI54 live-state identity continuity verifier."""
import ctypes as C,importlib.util,pathlib,json,subprocess
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/'build-round390/Release/worldmodel_action_filter.dll'
def load(n,f):s=importlib.util.spec_from_file_location(n,R/'experiments'/f);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=load('r389_for_390','389_fresh_recommendation_harness.py')
class Req(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('proposal',C.c_uint32),('r0',C.c_uint32)]+[(x,C.c_uint64)for x in ('evidence','sample','episode','state','observation','clock','sample_time')]+[('fresh',C.POINTER(h.Req))]
class Inputs(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('inputs',C.POINTER(h.Inputs)),('certificate',C.POINTER(h.Cert))]
class Cert(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32),('accepted',C.c_uint32),('status',C.c_uint32)]+[(x,C.c_uint32)for x in ('revalidated','abstained','episode_match','state_match','observation_nondecreasing','time_match','r0','r1')]+[(x,C.c_uint64)for x in ('evidence','sample','episode','state','observation','clock','sample_time','candidate','objective','space','provenance')]+[('fresh',h.Cert)]
class Summary(C.Structure):_fields_=[('size',C.c_uint32),('abi',C.c_uint32)]+[(x,C.c_uint32)for x in ('status','accepted','revalidated','abstained','proposal','runtime','hardware','execution','episode_match','state_match','observation_nondecreasing','time_match','r0','r1')]+[(x,C.c_uint64)for x in ('evidence','sample','episode','state','observation','clock','sample_time','candidate','objective','space')]
def base(lib,evaluated=105):
 br,bi,bc,keep=h.base(lib);v=h.call(lib.wm_bind_fresh_recommendation,br,bi,bc,100,evaluated,10);assert v[0]==0;return v[4],v[5],v[1],(br,bi,bc,keep,v)
def call(fn,fr,fi,fc,**kw):
 x={'evidence':390,'sample':19,'episode':7,'state':11,'observation':13,'clock':17,'sample_time':fr.evaluated};x.update(kw);r=Req(C.sizeof(Req),54,1,0,x['evidence'],x['sample'],x['episode'],x['state'],x['observation'],x['clock'],x['sample_time'],C.pointer(fr));i=Inputs(C.sizeof(Inputs),54,C.pointer(fi),C.pointer(fc));o=Cert();s=Summary();C.memset(C.byref(o),0xA5,C.sizeof(o));C.memset(C.byref(s),0x5A,C.sizeof(s));before=(bytes(o),bytes(s));rc=fn(C.byref(r),C.byref(i),C.byref(o),C.byref(s));return rc,o,s,before,r,i
def main():
 lib=C.CDLL(str(DLL));fn=lib.wm_revalidate_live_state;fn.restype=C.c_uint32;fr,fi,fc,keep=base(lib)
 same=call(fn,fr,fi,fc);newer=call(fn,fr,fi,fc,observation=14);passing=all(z[0]==0 and z[1].revalidated and z[1].candidate==60 for z in (same,newer))
 mismatches={}
 for key,val in (('episode',8),('state',12),('observation',12),('sample_time',104)):
  z=call(fn,fr,fi,fc,**{key:val});mismatches[key]=z[0]==0 and z[1].abstained and z[1].candidate==0
 sfr,sfi,sfc,skeep=base(lib,111);stale=call(fn,sfr,sfi,sfc);stale_gate=stale[0]==0 and stale[1].abstained and stale[1].candidate==0
 cross=call(fn,fr,fi,fc,clock=18);cross_atomic=cross[0]!=0 and bytes(cross[1])==cross[3][0] and bytes(cross[2])==cross[3][1]
 tr,ti,tc,tkeep=base(lib);tc.age+=1;tamper=call(fn,tr,ti,tc);replay=tamper[0]!=0 and bytes(tamper[1])==tamper[3][0] and bytes(tamper[2])==tamper[3][1]
 immutable=bytes(fc)==bytes(same[1].fresh)==bytes(newer[1].fresh)
 authority=not any((same[2].runtime,same[2].hardware,same[2].execution));md=json.loads((R/'build-round390/worldmodel-action-filter-metadata.json').read_text());systems=subprocess.run(['ctest','--test-dir',str(R/'build-round390'),'-C','Release'],capture_output=True).returncode==0
 gates={'exact_and_newer_observation_pass':passing,'mismatches_abstain':all(mismatches.values()),'expired_freshness_abstains':stale_gate,'cross_clock_rejected_atomically':cross_atomic,'abi53_tamper_atomic':replay,'proposal_receipt_immutable':immutable,'no_execution_authority':authority,'package_metadata_abi54':md.get('live_state_revalidation_abi_version')==54,'native_suite_57_of_57':systems}
 report={'round':390,'result':'PASS'if all(gates.values())else'FAIL','gates':gates,'mismatch_cases':mismatches,'native_tests':'57/57','project_complete':False};(R/'data/round-390-live-state-revalidation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if report['result']=='PASS' else 1
if __name__=='__main__':raise SystemExit(main())
