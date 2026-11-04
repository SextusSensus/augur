"""Focused ABI188 portable provider plug-in lifecycle and ownership verifier."""
import ctypes as C
import importlib.util,json,os,pathlib,subprocess,sys
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/"build-round524/Release/worldmodel_action_filter.dll";D=8;N=4
def load(n,f):
 spec=importlib.util.spec_from_file_location(n,R/"experiments"/f);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
m523=load("r523_for_524","523_offline_portable_inference_session_harness.py")
class Descriptor(C.Structure):_fields_=[(n,C.c_uint32) for n in ("size","abi","proposal","revision","available","immutable","major","minor","table_size","state_bytes","caller_state","caller_io","retains_input","retains_output","offline","deterministic","state_dim","action_dim","memory_dim","numerical","layout","network","device","actuator","controller","hardware","execution","reserved0")]+[(n,C.c_uint64) for n in ("evidence","descriptor_id","provenance","seal","session_identity","provider_identity","suite_identity","binary_identity","toolchain_identity","loader_identity","tensor_identity","table_identity")]
class Inspection(C.Structure):_fields_=[(n,C.c_uint32) for n in ("size","status","major","minor","table_size","state_bytes","state_dim","action_dim","memory_dim","numerical","layout","offline","deterministic","reserved0","reserved1")]+[(n,C.c_uint64) for n in ("descriptor_id","table_identity","binary_identity")]
INSPECT=C.CFUNCTYPE(C.c_uint32,C.POINTER(Descriptor),C.POINTER(Inspection));CREATE=C.CFUNCTYPE(C.c_uint32,C.POINTER(Descriptor),C.POINTER(C.c_ubyte),C.c_uint32,C.POINTER(C.c_uint32));RESET=C.CFUNCTYPE(C.c_uint32,C.POINTER(C.c_ubyte),C.c_uint32);INFER=C.CFUNCTYPE(C.c_uint32,C.POINTER(C.c_ubyte),C.c_uint32,C.POINTER(m523.ProviderInput),C.POINTER(m523.ProviderOutput));DESTROY=C.CFUNCTYPE(C.c_uint32,C.POINTER(C.c_ubyte),C.c_uint32)
class Table(C.Structure):_fields_=[("size",C.c_uint32),("major",C.c_uint32),("minor",C.c_uint32),("reserved0",C.c_uint32),("identity",C.c_uint64),("inspect",INSPECT),("create",CREATE),("reset",RESET),("infer",INFER),("destroy",DESTROY)]
class Req(C.Structure):_fields_=[(n,C.c_uint32) for n in ("size","abi","proposal","revision","capacity","reserved0","reserved1","reserved2")]+[(n,C.c_uint64) for n in ("evidence","evaluation_id","provenance","expected_session","expected_summary","expected_provider","expected_suite","expected_descriptor","expected_table","expected_binary","expected_toolchain","expected_loader","expected_tensor")]+[("session",C.POINTER(m523.Cert)),("summary",C.POINTER(m523.Summary)),("provider",C.POINTER(m523.ProviderManifest)),("suite",C.POINTER(m523.Suite)),("descriptor",C.POINTER(Descriptor)),("table",C.POINTER(Table))]
class StepResult(C.Structure):_fields_=[(n,C.c_uint32) for n in ("index","first_ok","first_shape","first_finite","first_match","replay_ok","replay_shape","replay_finite","replay_match","byte_replay","state_replay","input_unchanged","canaries","valid","reserved0","reserved1")]
CERT_U32=("size","abi","accepted","status","complete","abstained","revision","reason","target","steps","evaluated","passed","failed","predecessor","identity","descriptor_valid","version","entries","inspection","create_valid","reset_valid","inference","replay","ownership","canaries","state_evolution","destroy_once","use_after_destroy","double_destroy","conformant","valid_positive","valid_negative","trained_quality","semantic_physics","causal","realtime","isolation","safety","deployment","controller","runtime","model_loaded","hardware","execution","policy","safety_authorized","os_loaded","network","device","actuator","reserved0","reserved1")
class Cert(C.Structure):_fields_=[(n,C.c_uint32) for n in CERT_U32]+[(n,C.c_uint64) for n in ("evidence","evaluation_id","provenance","session_identity","session_id","provider_identity","suite_identity","descriptor_identity","descriptor_id","table_identity","binary_identity","toolchain_identity","loader_identity","tensor_identity","seal")]+[("failures",C.c_uint32*N),("results",StepResult*N)]
SUMMARY_U32=("size","abi","status","accepted","complete","abstained","proposal","reason","target","steps","evaluated","passed","failed","predecessor","descriptor_valid","version","entries","inspection","lifecycle","replay","ownership","canaries","conformant","valid_positive","valid_negative","trained_quality","semantic_physics","causal","realtime","safety","deployment","execution","os_loaded","network","device","actuator")
class Summary(C.Structure):_fields_=[(n,C.c_uint32) for n in SUMMARY_U32]+[(n,C.c_uint64) for n in ("evaluation_id","session_id","descriptor_id","table_identity","binary_identity","toolchain_identity")]
def ident(lib,v):return lib.wm_certificate_content_id(C.cast(C.byref(v),C.POINTER(C.c_ubyte)),C.sizeof(v))
def clone(v):return type(v).from_buffer_copy(bytes(v))
SESS={}
def session(lib,target=1,invalid=False):
 key=(target,invalid)
 if key not in SESS:
  types=(m523.Cert,m523.Summary,m523.ProviderManifest,m523.Suite);path=R/"build-round524"/f"session-cache-{target}-{int(invalid)}.bin";sizes=[C.sizeof(t) for t in types]
  if path.exists() and path.stat().st_size==sum(sizes):
   raw=path.read_bytes();at=0;vals=[]
   for t,n in zip(types,sizes):vals.append(t.from_buffer_copy(raw[at:at+n]));at+=n
   SESS[key]=tuple(vals)
  else:
   x=m523.build(lib,target=target,provider_mode="nan" if invalid else "good");assert x[0]==0;SESS[key]=tuple(clone(x[i]) for i in (1,2,11,12));path.write_bytes(b"".join(bytes(v) for v in SESS[key]))
 return tuple(clone(v) for v in SESS[key])
def plugin(mode,d):
 serial={"n":0}
 @INSPECT
 def inspect(dp,op):
  x=dp.contents;y=op.contents;y.size=C.sizeof(Inspection);y.major=x.major;y.minor=x.minor;y.table_size=x.table_size;y.state_bytes=x.state_bytes;y.state_dim=x.state_dim;y.action_dim=x.action_dim;y.memory_dim=x.memory_dim;y.numerical=x.numerical;y.layout=x.layout;y.offline=1;y.deterministic=1;y.descriptor_id=x.descriptor_id;y.table_identity=x.table_identity;y.binary_identity=x.binary_identity
  if mode=="inspection":y.state_dim+=1
  return 0
 @CREATE
 def create(dp,state,cap,used):
  if mode=="create":return 3
  if cap<64:return 2
  for i in range(64):state[i]=0
  state[0]=1;used[0]=64;return 0
 @RESET
 def reset(state,used):
  if not state or used!=64 or state[0]!=1:return 1
  if mode=="reset":return 3
  state[1]=0
  for i in range(2,64):state[i]=0
  return 0
 @INFER
 def infer(state,used,ip,op):
  if not state or used!=64 or state[0]!=1:return 1
  if mode=="infer_error":return 3
  x=ip.contents;y=op.contents;y.size=C.sizeof(m523.ProviderOutput);y.action_dim=4;y.memory_dim=2
  for i in range(4):y.action[i]=0.1*x.state[i]+0.01*x.memory[0]+i
  for i in range(2):y.memory[i]=x.memory[i]+0.05*x.state[i]
  if mode=="shape":y.action_dim=3
  if mode=="nan":y.action[1]=float("nan")
  if mode=="nondeterministic":serial["n"]+=1;y.action[0]+=serial["n"]*0.01
  if mode=="state_nondeterministic":serial["n"]+=1;state[2]=serial["n"]
  if mode=="input_write":C.cast(ip,C.POINTER(m523.ProviderInput)).contents.state[0]+=1
  if mode=="output_overwrite":C.cast(op,C.POINTER(C.c_ubyte))[C.sizeof(m523.ProviderOutput)]=0
  state[1]=(state[1]+1)&255;return 0
 @DESTROY
 def destroy(state,used):
  if not state or used!=64 or state[0]!=1:return 1
  if mode=="destroy":return 3
  state[0]=2;return 0
 return inspect,create,reset,infer,destroy
def build(lib,target=1,invalid_session=False,available=True,capacity=4,mode="good",mutate=None):
 sc,ss,p,q=session(lib,target,invalid_session);si,ssi,pi,qi=[ident(lib,x) for x in (sc,ss,p,q)];d=Descriptor();d.size=C.sizeof(d);d.abi=188;d.proposal=1;d.revision=1;d.available=1 if available else 0;d.immutable=1;d.major=1;d.minor=0;d.table_size=C.sizeof(Table);d.state_bytes=64;d.caller_state=1;d.caller_io=1;d.offline=1;d.deterministic=1;d.state_dim=4;d.action_dim=4;d.memory_dim=2;d.numerical=1;d.layout=1;d.evidence=52401;d.descriptor_id=52410+target;d.provenance=52402;d.seal=52403;d.session_identity=si;d.provider_identity=pi;d.suite_identity=qi;d.binary_identity=52420;d.toolchain_identity=52421;d.loader_identity=p.loader_identity;d.tensor_identity=52422;d.table_identity=52423;di=ident(lib,d);fns=plugin(mode,d);t=Table(C.sizeof(Table),1,0,0,d.table_identity,*fns);r=Req();r.size=C.sizeof(r);r.abi=188;r.proposal=1;r.revision=1;r.capacity=capacity;r.evidence=52430;r.evaluation_id=52440+target;r.provenance=52431;r.expected_session=si;r.expected_summary=ssi;r.expected_provider=pi;r.expected_suite=qi;r.expected_descriptor=di;r.expected_table=d.table_identity;r.expected_binary=d.binary_identity;r.expected_toolchain=d.toolchain_identity;r.expected_loader=d.loader_identity;r.expected_tensor=d.tensor_identity;r.session=C.pointer(sc);r.summary=C.pointer(ss);r.provider=C.pointer(p);r.suite=C.pointer(q);r.descriptor=C.pointer(d);r.table=C.pointer(t)
 if mutate:mutate(r,sc,ss,p,q,d,t)
 out,s=Cert(),Summary();C.memset(C.byref(out),0xA5,C.sizeof(out));C.memset(C.byref(s),0x5A,C.sizeof(s));before=bytes(out),bytes(s);code=lib.wm_verify_portable_model_provider_plugin_conformance(C.byref(r),C.byref(out),C.byref(s));return code,out,s,before,r,sc,ss,p,q,d,t,fns
def rejected(x):return x[0]!=0 and bytes(x[1])==x[3][0] and bytes(x[2])==x[3][1]
def main():
 lib=C.CDLL(str(DLL));lib.wm_certificate_content_id.restype=C.c_uint64
 for fn in ("wm_plan_exact_binomial_acceptance_boundaries","wm_join_presealed_acceptance_boundary_attainment","wm_audit_presealed_multi_endpoint_acceptance_suite","wm_audit_presealed_factorial_benchmark_coverage","wm_audit_presealed_out_of_design_generalization_challenge","wm_audit_presealed_novelty_stratified_replication","wm_audit_presealed_novelty_source_lineage","wm_audit_presealed_source_attestation_receipts","wm_evaluate_authenticated_novelty_evidence_promotion","wm_derive_authenticated_novelty_evidence_remediation","wm_audit_authenticated_remediation_persistence_trajectory","wm_audit_cross_cycle_evidence_nonreuse","wm_evaluate_nonreuse_qualified_persistent_promotion","wm_audit_cross_cycle_dependence_clusters","wm_evaluate_cluster_qualified_persistent_promotion","wm_derive_dependence_cluster_remediation_manifest","wm_audit_dependence_cluster_remediation_closure","wm_evaluate_remediation_closure_qualified_promotion","wm_audit_cluster_closure_persistence_trajectory","wm_audit_joint_evidence_cluster_persistence","wm_verify_terminal_joint_persistence_lineage_renewal","wm_evaluate_terminal_lineage_qualified_promotion","wm_register_promoted_model_artifact","wm_verify_embodiment_adapter_conformance","wm_run_offline_portable_inference_session","wm_verify_portable_model_provider_plugin_conformance"):getattr(lib,fn).restype=C.c_uint32
 robot=build(lib,1);virtual=build(lib,2);positive=all(x[0]==0 and x[1].complete and x[1].conformant and x[1].passed==2 and x[1].destroy_once and x[1].use_after_destroy and x[1].double_destroy for x in (robot,virtual))
 modes=("inspection","create","reset","infer_error","shape","nan","nondeterministic","state_nondeterministic","input_write","output_overwrite","destroy");controls={m:build(lib,mode=m) for m in modes};fail_closed=all(x[0]==0 and x[1].complete and not x[1].conformant and x[1].valid_negative for x in controls.values())
 predecessor=build(lib,invalid_session=True);pred=predecessor[0]==0 and predecessor[1].complete and not predecessor[1].conformant and not predecessor[1].create_valid
 unavailable=build(lib,available=False);capacity=build(lib,capacity=1);abstain=unavailable[0]==capacity[0]==0 and unavailable[1].reason==1 and capacity[1].reason==2
 bad=[build(lib,mutate=lambda r,*x:setattr(r,"expected_session",r.expected_session+1)),build(lib,mutate=lambda r,sc,*x:setattr(sc,"session_valid",0)),build(lib,mutate=lambda r,sc,ss,p,*x:setattr(p,"runtime_identity",p.runtime_identity+1)),build(lib,mutate=lambda r,sc,ss,p,q,*x:setattr(q,"suite_id",q.suite_id+1)),build(lib,mutate=lambda r,sc,ss,p,q,d,*x:setattr(d,"retains_input",1)),build(lib,mutate=lambda r,sc,ss,p,q,d,t:setattr(t,"reserved0",1)),build(lib,mutate=lambda r,*x:setattr(r,"reserved0",1))]
 buf=C.create_string_buffer(max(C.sizeof(Cert),C.sizeof(Summary)));before=bytes(buf);alias=lib.wm_verify_portable_model_provider_plugin_conformance(C.byref(robot[4]),C.cast(buf,C.POINTER(Cert)),C.cast(buf,C.POINTER(Summary)));refusal=all(rejected(x) for x in bad) and alias==7 and bytes(buf)==before
 deterministic=bytes(robot[1])==bytes(build(lib,1)[1]);c=robot[1];boundary=not any(getattr(c,n) for n in ("trained_quality","semantic_physics","causal","realtime","isolation","safety","deployment","controller","runtime","model_loaded","hardware","execution","policy","safety_authorized","os_loaded","network","device","actuator"))
 metadata=json.loads((R/"build-round524/worldmodel-action-filter-metadata.json").read_text());tests=subprocess.run(["ctest","--test-dir",str(R/"build-round524"),"-C","Release","--output-on-failure"],capture_output=True,text=True);passed=tests.stdout.count("   Passed")
 gates={"robot_and_virtual_plugin_lifecycle_conformant":positive,"reset_replay_output_and_state_byte_deterministic":bool(c.replay and c.state_evolution),"inspection_create_reset_infer_shape_nan_replay_input_canary_destroy_fail_closed":fail_closed,"invalid_predecessor_never_creates_plugin":pred,"plugin_unavailable_and_capacity_abstentions_distinct":bool(abstain),"artifact_content_forbidden_table_reserved_and_alias_reject":refusal,"certificate_byte_deterministic":deterministic,"no_model_quality_semantic_realtime_transport_or_execution_claim":boundary,"package_metadata_abi188":metadata.get("package_version")=="1.88.0" and metadata.get("portable_model_provider_plugin_conformance_abi_version")==188,"native_suite_191_of_191":tests.returncode==0 and passed==191}
 report={"round":524,"result":"PASS" if all(gates.values()) else "FAIL","gates":gates,"positive":{"robot_steps":c.passed,"virtual_steps":virtual[1].passed,"state_bytes":64,"destroy_successes":1,"use_after_destroy_rejected":bool(c.use_after_destroy),"double_destroy_rejected":bool(c.double_destroy)},"negative_plugins":{k:{"plugin_conformant":False,"failed_steps":v[1].failed} for k,v in controls.items()},"native_tests":f"{passed}/191","claim_boundary":"finite offline provider plug-in ABI conformance only; no production model load, trained quality, semantic physics, causality, real-time, process isolation, safety, deployment, external transport, controller, hardware, policy, or execution authority","execution_authorized":False,"project_complete":False}
 (R/"data/round-524-portable-model-provider-plugin-conformance.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));sys.stdout.flush();return 0 if report["result"]=="PASS" else 1
if __name__=="__main__":code=main();os._exit(code)
