"""Focused ABI187 deterministic offline robot/virtual inference-session verifier."""
import ctypes as C
import importlib.util,json,math,os,pathlib,subprocess,sys
R=pathlib.Path(__file__).resolve().parents[1];DLL=R/"build-round523/Release/worldmodel_action_filter.dll";D=8;N=4
def load(n,f):
 spec=importlib.util.spec_from_file_location(n,R/"experiments"/f);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
m522=load("r522_for_523","522_embodiment_adapter_conformance_harness.py")
class ProviderManifest(C.Structure):_fields_=[(n,C.c_uint32) for n in ("size","abi","proposal","revision","available","immutable","offline","deterministic","state_dim","action_dim","memory_dim","numerical_mode","tensor_layout","network","device","actuator","controller","hardware","reserved0","reserved1")]+[(n,C.c_uint64) for n in ("evidence","manifest_id","provenance","seal","registration_identity","model_manifest_identity","adapter_identity","conformance_identity","runtime_identity","loader_identity","tensor_identity","numerical_identity","input_schema","output_schema")]
class ProviderInput(C.Structure):_fields_=[(n,C.c_uint32) for n in ("size","state_dim","memory_dim","step")]+[("state",C.c_double*D),("memory",C.c_double*D)]
class ProviderOutput(C.Structure):_fields_=[(n,C.c_uint32) for n in ("size","status","action_dim","memory_dim","reserved0","reserved1","reserved2","reserved3")]+[("action",C.c_double*D),("memory",C.c_double*D)]
CALLBACK=C.CFUNCTYPE(C.c_uint32,C.POINTER(ProviderInput),C.POINTER(ProviderOutput))
class Step(C.Structure):_fields_=[(n,C.c_uint32) for n in ("index","reserved0","reserved1","reserved2")]+[("snapshot",C.c_uint64)]+[(n,C.c_double*D) for n in ("source","canonical_state","memory_in","canonical_action","memory_out","target_action")]
class Suite(C.Structure):_fields_=[(n,C.c_uint32) for n in ("size","abi","proposal","revision","count","state_dim","action_dim","memory_dim","target","reserved0","reserved1","reserved2")]+[(n,C.c_uint64) for n in ("evidence","suite_id","provenance","seal","provider_identity","adapter_identity","tensor_identity","numerical_identity")]+[("steps",Step*N)]
class Req(C.Structure):pass
Req._fields_=[(n,C.c_uint32) for n in ("size","abi","proposal","revision","capacity","reserved0","reserved1","reserved2")]+[(n,C.c_uint64) for n in ("evidence","evaluation_id","provenance","expected_registration","expected_registration_summary","expected_model_manifest","expected_adapter","expected_conformance","expected_conformance_summary","expected_provider","expected_suite","expected_runtime","expected_loader","expected_tensor","expected_numerical")]+[("registration",C.POINTER(m522.m521.Cert)),("registration_summary",C.POINTER(m522.m521.Summary)),("model_manifest",C.POINTER(m522.m521.Manifest)),("adapter",C.POINTER(m522.Manifest)),("conformance",C.POINTER(m522.Cert)),("conformance_summary",C.POINTER(m522.Summary)),("provider_manifest",C.POINTER(ProviderManifest)),("suite",C.POINTER(Suite)),("provider",CALLBACK)]
class StepResult(C.Structure):_fields_=[(n,C.c_uint32) for n in ("index","state_ok","memory_ok","invoked","shape","finite","deterministic","canonical_ok","target_ok","bounds","valid","reserved0")]+[(n,C.c_double*D) for n in ("state","action","memory","target")]
CERT_U32=("size","abi","accepted","status","complete","abstained","revision","reason","target","steps","evaluated","passed","failed","registered","adapter_conformant","identity","dimensions","provider_contract","transcript","replay","memory_chain","session_valid","valid_positive","valid_negative","semantic_physics","causal","realtime","safety","deployment","controller","runtime","model_loaded","hardware","execution","policy","safety_authorized","network","device","actuator","reserved0","reserved1")
class Cert(C.Structure):_fields_=[(n,C.c_uint32) for n in CERT_U32]+[(n,C.c_uint64) for n in ("evidence","evaluation_id","provenance","registration_identity","registration_id","model_manifest_identity","adapter_identity","conformance_identity","provider_identity","provider_id","suite_identity","suite_id","runtime_identity","loader_identity","tensor_identity","numerical_identity","seal")]+[("failures",C.c_uint32*N),("results",StepResult*N)]
SUMMARY_U32=("size","abi","status","accepted","complete","abstained","proposal","reason","target","steps","evaluated","passed","failed","registered","adapter_conformant","provider_contract","replay","memory_chain","session_valid","valid_positive","valid_negative","semantic_physics","causal","realtime","safety","deployment","execution","network","device","actuator")
class Summary(C.Structure):_fields_=[(n,C.c_uint32) for n in SUMMARY_U32]+[(n,C.c_uint64) for n in ("evaluation_id","registration_id","provider_id","suite_id","runtime_identity","loader_identity")]
def ident(lib,v):return lib.wm_certificate_content_id(C.cast(C.byref(v),C.POINTER(C.c_ubyte)),C.sizeof(v))
def callback(mode="good"):
 calls={}
 @CALLBACK
 def f(ip,op):
  x=ip.contents;y=op.contents;y.size=C.sizeof(ProviderOutput);y.action_dim=4;y.memory_dim=2
  if mode=="shape":y.action_dim=3
  for i in range(4):y.action[i]=0.1*x.state[i]+0.01*x.memory[0]+i
  for i in range(2):y.memory[i]=x.memory[i]+0.05*x.state[i]
  if mode=="nan":y.action[1]=float("nan")
  if mode=="bounds":y.action[0]=20.0
  if mode=="nondeterministic":calls[x.step]=calls.get(x.step,0)+1;y.action[0]+=calls[x.step]*0.01
  if mode=="error":return 9
  return 0
 return f
def seed_registration_cache(blocked):
 path=R/"build-round523"/f"registration-cache-{int(blocked)}.bin";types=(m522.m521.Cert,m522.m521.Summary,m522.m521.Manifest);sizes=[C.sizeof(t) for t in types]
 if path.exists():
  raw=path.read_bytes()
  if len(raw)==sum(sizes):
   at=0;values=[]
   for t,n in zip(types,sizes):values.append(t.from_buffer_copy(raw[at:at+n]));at+=n
   m522.BASE[blocked]=tuple(values)
 return path
def build(lib,target=1,blocked=False,adapter_case="good",available=True,capacity=4,provider_mode="good",mutate=None):
 cache=seed_registration_cache(blocked)
 base=m522.invoke(lib,target=target,blocked=blocked,case=adapter_case);assert base[0]==0
 if not cache.exists() and blocked in m522.BASE:cache.write_bytes(b"".join(bytes(v) for v in m522.BASE[blocked]))
 cc,cs,rc,rs,mm,a=base[1],base[2],base[5],base[6],base[7],base[8]
 ids=[ident(lib,x) for x in (rc,rs,mm,a,cc,cs)]
 p=ProviderManifest();p.size=C.sizeof(p);p.abi=187;p.proposal=1;p.revision=1;p.available=1 if available else 0;p.immutable=1;p.offline=1;p.deterministic=1;p.state_dim=4;p.action_dim=4;p.memory_dim=2;p.numerical_mode=1;p.tensor_layout=1;p.evidence=52301;p.manifest_id=52310+target;p.provenance=52302;p.seal=52303;p.registration_identity=ids[0];p.model_manifest_identity=ids[2];p.adapter_identity=ids[3];p.conformance_identity=ids[4];p.runtime_identity=52320;p.loader_identity=52321;p.tensor_identity=52322;p.numerical_identity=52323;p.input_schema=52324;p.output_schema=52325
 pi=ident(lib,p);q=Suite();q.size=C.sizeof(q);q.abi=187;q.proposal=1;q.revision=1;q.count=2;q.state_dim=4;q.action_dim=4;q.memory_dim=2;q.target=target;q.evidence=52330;q.suite_id=52340+target;q.provenance=52331;q.seal=52332;q.provider_identity=pi;q.adapter_identity=ids[3];q.tensor_identity=p.tensor_identity;q.numerical_identity=p.numerical_identity
 mem=[0.5,-0.5]
 for k in range(2):
  z=q.steps[k];z.index=k;z.snapshot=52350+target*10+k
  for i in range(4):z.source[i]=float(1+k*4+i);z.canonical_state[i]=z.source[i]
  for i in range(2):z.memory_in[i]=mem[i]
  for i in range(4):z.canonical_action[i]=0.1*z.canonical_state[i]+0.01*mem[0]+i;z.target_action[i]=z.canonical_action[i]
  for i in range(2):z.memory_out[i]=mem[i]+0.05*z.canonical_state[i]
  mem=[z.memory_out[i] for i in range(2)]
 qi=ident(lib,q);fn=callback(provider_mode);r=Req();r.size=C.sizeof(r);r.abi=187;r.proposal=1;r.revision=1;r.capacity=capacity;r.evidence=52360;r.evaluation_id=52370+target;r.provenance=52361;r.expected_registration=ids[0];r.expected_registration_summary=ids[1];r.expected_model_manifest=ids[2];r.expected_adapter=ids[3];r.expected_conformance=ids[4];r.expected_conformance_summary=ids[5];r.expected_provider=pi;r.expected_suite=qi;r.expected_runtime=p.runtime_identity;r.expected_loader=p.loader_identity;r.expected_tensor=p.tensor_identity;r.expected_numerical=p.numerical_identity;r.registration=C.pointer(rc);r.registration_summary=C.pointer(rs);r.model_manifest=C.pointer(mm);r.adapter=C.pointer(a);r.conformance=C.pointer(cc);r.conformance_summary=C.pointer(cs);r.provider_manifest=C.pointer(p);r.suite=C.pointer(q);r.provider=fn
 if mutate:mutate(r,rc,rs,mm,a,cc,cs,p,q)
 out,s=Cert(),Summary();C.memset(C.byref(out),0xA5,C.sizeof(out));C.memset(C.byref(s),0x5A,C.sizeof(s));before=bytes(out),bytes(s);code=lib.wm_run_offline_portable_inference_session(C.byref(r),C.byref(out),C.byref(s));return code,out,s,before,r,rc,rs,mm,a,cc,cs,p,q,fn
def reseal_suite(lib,f):
 def x(r,rc,rs,mm,a,cc,cs,p,q):f(q);r.expected_suite=ident(lib,q)
 return x
def rejected(x):return x[0]!=0 and bytes(x[1])==x[3][0] and bytes(x[2])==x[3][1]
def main():
 lib=C.CDLL(str(DLL));lib.wm_certificate_content_id.restype=C.c_uint64
 for fn in ("wm_plan_exact_binomial_acceptance_boundaries","wm_join_presealed_acceptance_boundary_attainment","wm_audit_presealed_multi_endpoint_acceptance_suite","wm_audit_presealed_factorial_benchmark_coverage","wm_audit_presealed_out_of_design_generalization_challenge","wm_audit_presealed_novelty_stratified_replication","wm_audit_presealed_novelty_source_lineage","wm_audit_presealed_source_attestation_receipts","wm_evaluate_authenticated_novelty_evidence_promotion","wm_derive_authenticated_novelty_evidence_remediation","wm_audit_authenticated_remediation_persistence_trajectory","wm_audit_cross_cycle_evidence_nonreuse","wm_evaluate_nonreuse_qualified_persistent_promotion","wm_audit_cross_cycle_dependence_clusters","wm_evaluate_cluster_qualified_persistent_promotion","wm_derive_dependence_cluster_remediation_manifest","wm_audit_dependence_cluster_remediation_closure","wm_evaluate_remediation_closure_qualified_promotion","wm_audit_cluster_closure_persistence_trajectory","wm_audit_joint_evidence_cluster_persistence","wm_verify_terminal_joint_persistence_lineage_renewal","wm_evaluate_terminal_lineage_qualified_promotion","wm_register_promoted_model_artifact","wm_verify_embodiment_adapter_conformance","wm_run_offline_portable_inference_session"):getattr(lib,fn).restype=C.c_uint32
 robot=build(lib,1);virtual=build(lib,2);positive=all(x[0]==0 and x[1].complete and x[1].session_valid and x[1].passed==2 for x in (robot,virtual)) and robot[1].target==1 and virtual[1].target==2
 provider_cases={m:build(lib,provider_mode=m) for m in ("nan","shape","bounds","nondeterministic","error")};provider_fail=all(x[0]==0 and x[1].complete and not x[1].session_valid and x[1].valid_negative for x in provider_cases.values())
 state=build(lib,mutate=reseal_suite(lib,lambda q:q.steps[1].source.__setitem__(0,q.steps[1].source[0]+1)))
 memory=build(lib,mutate=reseal_suite(lib,lambda q:q.steps[1].memory_in.__setitem__(0,q.steps[1].memory_in[0]+1)))
 output=build(lib,mutate=reseal_suite(lib,lambda q:q.steps[0].canonical_action.__setitem__(1,q.steps[0].canonical_action[1]+1)))
 target=build(lib,mutate=reseal_suite(lib,lambda q:setattr(q,"target",2)))
 transcript_detection=all(x[0]==0 and x[1].complete and not x[1].session_valid for x in (state,memory,output,target))
 blocked=build(lib,blocked=True);nonconformant=build(lib,adapter_case="axis");predecessors=all(x[0]==0 and x[1].complete and not x[1].session_valid and not x[1].results[0].invoked for x in (blocked,nonconformant))
 unavailable=build(lib,available=False);capacity=build(lib,capacity=1);abstain=unavailable[0]==capacity[0]==0 and unavailable[1].reason==1 and capacity[1].reason==2 and unavailable[1].abstained and capacity[1].abstained
 bad=[build(lib,mutate=lambda r,*x:setattr(r,"expected_registration",r.expected_registration+1)),build(lib,mutate=lambda r,rc,*x:setattr(rc,"candidate_registered",0)),build(lib,mutate=lambda r,rc,rs,mm,*x:setattr(mm,"model_identity",mm.model_identity+1)),build(lib,mutate=lambda r,rc,rs,mm,a,*x:setattr(a,"adapter_identity",a.adapter_identity+1)),build(lib,mutate=lambda r,rc,rs,mm,a,cc,*x:setattr(cc,"adapter_conformant",0)),build(lib,mutate=lambda r,rc,rs,mm,a,cc,cs,p,*x:setattr(p,"runtime_identity",p.runtime_identity+1)),build(lib,mutate=lambda r,rc,rs,mm,a,cc,cs,p,q:setattr(q.steps[1],"index",0)),build(lib,mutate=lambda r,*x:setattr(r,"reserved0",1))]
 buf=C.create_string_buffer(max(C.sizeof(Cert),C.sizeof(Summary)));before=bytes(buf);alias=lib.wm_run_offline_portable_inference_session(C.byref(robot[4]),C.cast(buf,C.POINTER(Cert)),C.cast(buf,C.POINTER(Summary)));refusal=all(rejected(x) for x in bad) and alias==7 and bytes(buf)==before
 repeat=build(lib,1);deterministic=bytes(robot[1])==bytes(repeat[1]);c=robot[1];boundary=not any(getattr(c,n) for n in ("semantic_physics","causal","realtime","safety","deployment","controller","runtime","model_loaded","hardware","execution","policy","safety_authorized","network","device","actuator"))
 metadata=json.loads((R/"build-round523/worldmodel-action-filter-metadata.json").read_text());tests=subprocess.run(["ctest","--test-dir",str(R/"build-round523"),"-C","Release","--output-on-failure"],capture_output=True,text=True);passed=tests.stdout.count("   Passed")
 gates={"robot_and_virtual_complete_shared_offline_contract":positive,"explicit_two_step_memory_is_carried":bool(robot[1].memory_chain and virtual[1].memory_chain),"nan_shape_bounds_nondeterminism_and_provider_error_fail_closed":provider_fail,"changed_state_memory_output_and_target_detected":transcript_detection,"blocked_registration_and_nonconformant_adapter_do_not_invoke_provider":predecessors,"provider_unavailable_and_capacity_abstentions_distinct":bool(abstain),"artifact_content_mixed_run_result_reserved_and_alias_reject":refusal,"byte_deterministic":deterministic,"no_semantic_realtime_safety_or_external_access_authority":boundary,"package_metadata_abi187":metadata.get("package_version")=="1.87.0" and metadata.get("offline_portable_inference_session_abi_version")==187,"native_suite_190_of_190":tests.returncode==0 and passed==190}
 report={"round":523,"result":"PASS" if all(gates.values()) else "FAIL","gates":gates,"positive":{"robot_steps":c.passed,"virtual_steps":virtual[1].passed,"memory_dimension":2,"provider_invocations_per_step":2},"provider_controls":{k:{"failed_steps":v[1].failed,"session_valid":False} for k,v in provider_cases.items()},"native_tests":f"{passed}/190","claim_boundary":"deterministic offline composition only; no trained-model quality, semantic physics, causal sufficiency, real-time, safety, deployment, network, device, actuator, controller, hardware, policy, or execution authority","execution_authorized":False,"project_complete":False}
 (R/"data/round-523-offline-portable-inference-session.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));sys.stdout.flush();return 0 if report["result"]=="PASS" else 1
if __name__=="__main__":
 code=main();os._exit(code)
