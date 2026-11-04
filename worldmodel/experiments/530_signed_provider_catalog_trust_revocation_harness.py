"""Focused ABI194 signed provider catalog trust/revocation verifier."""
import copy, ctypes as C, hashlib, importlib.util, json, pathlib, sys
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature

R=pathlib.Path(__file__).resolve().parents[1]
DLL=R/"build-round530/Release/worldmodel_action_filter.dll"
def load(name,file):
 spec=importlib.util.spec_from_file_location(name,R/"experiments"/file);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
r529=load("r529_for_530","529_provider_capability_routing_harness.py")
e=r529.e

class Key(C.Structure):
 _fields_=[(n,C.c_uint32) for n in ("size","abi","proposal","revision","algorithm","authorized","reserved0","reserved1")]+[(n,C.c_uint64) for n in ("publisher","domain","key","valid_from","valid_until","authorization","seal")]+[("x",C.c_ubyte*32),("y",C.c_ubyte*32)]
class Rev(C.Structure):
 _fields_=[(n,C.c_uint32) for n in ("size","abi","proposal","revision","kind","reserved0","reserved1","reserved2")]+[(n,C.c_uint64) for n in ("subject","effective","identity","seal")]
class Manifest(C.Structure):
 _fields_=[(n,C.c_uint32) for n in ("size","abi","proposal","revision","algorithm","provider_count","signature_size","reserved0")]+[(n,C.c_uint64) for n in ("publisher","domain","key","sequence","not_before","not_after","catalog","trust_policy","clock","revocations","seal")]+[("catalog_sha",C.c_ubyte*32),("signature",C.c_ubyte*64)]
class Message(C.Structure):
 _fields_=[(n,C.c_uint32) for n in ("size","abi","proposal","revision","algorithm","provider_count","reserved0","reserved1")]+[(n,C.c_uint64) for n in ("publisher","domain","key","sequence","not_before","not_after","catalog","trust_policy","clock","revocations","seal")]+[("catalog_sha",C.c_ubyte*32)]
class TrustPolicy(C.Structure):
 _fields_=[(n,C.c_uint32) for n in ("size","abi","proposal","revision","available","require_signature","require_sequence","require_window","require_publisher","require_revocation","network","credential_fetch","device","actuator","controller","hardware","execution","reserved0","reserved1")]+[(n,C.c_uint64) for n in ("identity","domain","publisher","clock","trust_store","revocations","toolchain","platform","seal")]
class Request(C.Structure):
 _fields_=[(n,C.c_uint32) for n in ("size","abi","proposal","revision","key_count","revocation_count","reserved0","reserved1")]+[(n,C.c_uint64) for n in ("evidence","evaluation","provenance","now","high_water","previous_key","expected_manifest","expected_trust_store","expected_revocations","expected_policy","expected_routing")]+[("manifest",C.POINTER(Manifest)),("keys",C.POINTER(Key)),("revocation_entries",C.POINTER(Rev)),("policy",C.POINTER(TrustPolicy)),("routing",C.POINTER(r529.Req))]
CU32=("size","abi","accepted","status","complete","abstained","revision","reason","signature_verified","publisher_authorized","domain_authorized","validity_verified","rollback_rejected","revocation_checked","key_rotated","routing_invoked","routing_complete","network","credential_fetch","device","actuator","controller","hardware","execution","quality","semantic_physics","safety","deployment","reserved0","reserved1")
CU64=("evidence","evaluation","provenance","manifest_identity","publisher","domain","key","catalog","sequence","previous_high_water","next_high_water","trust_store","revocations","policy","routing_request","routing_certificate","toolchain","platform","seal")
class Cert(C.Structure):
 _fields_=[(n,C.c_uint32) for n in CU32]+[(n,C.c_uint64) for n in CU64]+[("catalog_sha",C.c_ubyte*32),("routing",r529.Cert)]
class Summary(C.Structure):
 _fields_=[(n,C.c_uint32) for n in ("size","abi","status","accepted","complete","abstained","proposal","reason","signature_verified","publisher_authorized","revocation_checked","routing_complete","execution","safety","deployment","reserved0")]+[(n,C.c_uint64) for n in ("evaluation","key","sequence","next_high_water","selected_provider","selected_bundle")]

def ident(lib,v,n=None):return lib.wm_certificate_content_id(C.cast(C.byref(v),C.POINTER(C.c_ubyte)),n or C.sizeof(v))
def setbytes(dst,data):
 for i,b in enumerate(data):dst[i]=b
def make_key(private,key_id):
 pub=private.public_key().public_numbers();k=Key();k.size=C.sizeof(k);k.abi=194;k.proposal=1;k.revision=1;k.algorithm=1;k.authorized=1;k.publisher=53001;k.domain=53002;k.key=key_id;k.valid_from=100;k.valid_until=10000;k.authorization=key_id+10;k.seal=53003;setbytes(k.x,pub.x.to_bytes(32,"big"));setbytes(k.y,pub.y.to_bytes(32,"big"));return k
def make_rev(kind,subject,effective,identity):
 v=Rev();v.size=C.sizeof(v);v.abi=194;v.proposal=1;v.revision=1;v.kind=kind;v.subject=subject;v.effective=effective;v.identity=identity;v.seal=53004;return v
def route_identity(lib,q):
 vals=(C.c_uint64*11)(q.evidence,q.evaluation_id,q.provenance,q.expected_epoch,q.expected_catalog,q.expected_task,q.expected_policy,q.expected_router,q.expected_toolchain,q.expected_clock,q.expected_platform);return ident(lib,vals)
def signed_manifest(private,key_id,sequence,arr,tp,rev_id,**changes):
 m=Manifest();m.size=C.sizeof(m);m.abi=194;m.proposal=1;m.revision=1;m.algorithm=changes.get("algorithm",1);m.provider_count=len(arr);m.signature_size=64;m.publisher=changes.get("publisher",53001);m.domain=changes.get("domain",53002);m.key=key_id;m.sequence=sequence;m.not_before=changes.get("not_before",200);m.not_after=changes.get("not_after",9000);m.catalog=changes.get("catalog",0);m.trust_policy=tp.identity;m.clock=changes.get("clock",tp.clock);m.revocations=rev_id;m.seal=53005;raw=bytes(arr);m.catalog=m.catalog or changes.get("catalog_identity");setbytes(m.catalog_sha,hashlib.sha256(raw).digest());msg=Message();msg.size=C.sizeof(msg);msg.abi=194;msg.proposal=1;msg.revision=m.revision;msg.algorithm=m.algorithm;msg.provider_count=m.provider_count
 for n in ("publisher","domain","key","sequence","not_before","not_after","catalog","trust_policy","clock","revocations","seal"):setattr(msg,n,getattr(m,n))
 setbytes(msg.catalog_sha,bytes(m.catalog_sha));der=private.sign(bytes(msg),ec.ECDSA(hashes.SHA256()));rr,ss=decode_dss_signature(der);setbytes(m.signature,rr.to_bytes(32,"big")+ss.to_bytes(32,"big"));return m

def main():
 lib=C.CDLL(str(DLL));lib.wm_certificate_content_id.restype=C.c_uint64;lib.wm_verify_and_route_signed_provider_catalog.restype=C.c_uint32
 epoch=e.Cert();epoch.size=C.sizeof(epoch);epoch.abi=192;epoch.accepted=1;epoch.status=1;epoch.complete=1;epoch.circuit_closed=1;epoch.host_survived=1;epoch.evaluation_id=53010
 providers=(r529.Provider*2)(r529.provider(20,1,3,800),r529.provider(30,1,2,100));task=r529.Task();task.size=C.sizeof(task);task.abi=193;task.proposal=1;task.revision=1;task.target=1;task.state_dim=4;task.action_dim=4;task.memory_dim=2;task.numerical=1;task.action_modes=1;task.min_recovery=2;task.task_id=53011;task.schema=53012;task.max_latency=1000;task.min_epoch=52900;task.seal=53013
 rp=r529.Policy();rp.size=C.sizeof(rp);rp.abi=193;rp.proposal=1;rp.revision=1;rp.available=1;rp.prefer_recovery=1;rp.prefer_latency=1;rp.stable_tie=1;rp.explain=1;rp.evidence=53014;rp.policy_id=53015;rp.provenance=53016;rp.seal=53017;rp.recovery_weight=1000;rp.latency_weight=1;rp.router=53018;rp.toolchain=53019;rp.clock=53020;rp.platform=53021
 q=r529.Req();q.size=C.sizeof(q);q.abi=193;q.proposal=1;q.revision=1;q.provider_count=2;q.capacity=8;q.evidence=53022;q.evaluation_id=53023;q.provenance=53024;q.expected_epoch=ident(lib,epoch);q.expected_catalog=ident(lib,providers);q.expected_task=ident(lib,task);q.expected_policy=ident(lib,rp);q.expected_router=rp.router;q.expected_toolchain=rp.toolchain;q.expected_clock=rp.clock;q.expected_platform=rp.platform;q.epoch=C.pointer(epoch);q.providers=C.cast(providers,C.POINTER(r529.Provider));q.task=C.pointer(task);q.policy=C.pointer(rp)
 old_private=ec.generate_private_key(ec.SECP256R1());new_private=ec.generate_private_key(ec.SECP256R1());old=make_key(old_private,53030);new=make_key(new_private,53031);keys=(Key*2)(old,new);revs=(Rev*1)(make_rev(2,999999,1,53040));trust_id=ident(lib,keys);rev_id=ident(lib,revs)
 tp=TrustPolicy();tp.size=C.sizeof(tp);tp.abi=194;tp.proposal=1;tp.revision=1;tp.available=1;tp.require_signature=tp.require_sequence=tp.require_window=tp.require_publisher=tp.require_revocation=1;tp.identity=53050;tp.domain=53002;tp.publisher=53001;tp.clock=rp.clock;tp.trust_store=trust_id;tp.revocations=rev_id;tp.toolchain=rp.toolchain;tp.platform=rp.platform;tp.seal=53051
 def invoke(private=old_private,key_id=old.key,sequence=10,key_array=keys,rev_array=revs,policy=tp,high_water=9,previous_key=0,manifest_changes=None,mutate_manifest=None,mutate_request=None,mutate_route=None):
  nonlocal q; q.expected_catalog=ident(lib,providers);q.expected_task=ident(lib,task);q.expected_policy=ident(lib,rp);m=signed_manifest(private,key_id,sequence,providers,policy,ident(lib,rev_array),catalog_identity=q.expected_catalog,**(manifest_changes or {}));
  if mutate_manifest:mutate_manifest(m)
  req=Request();req.size=C.sizeof(req);req.abi=194;req.proposal=1;req.revision=1;req.key_count=len(key_array);req.revocation_count=len(rev_array);req.evidence=53060;req.evaluation=53061;req.provenance=53062;req.now=500;req.high_water=high_water;req.previous_key=previous_key;req.expected_manifest=ident(lib,m);req.expected_trust_store=ident(lib,key_array);req.expected_revocations=ident(lib,rev_array);req.expected_policy=ident(lib,policy);req.expected_routing=route_identity(lib,q);req.manifest=C.pointer(m);req.keys=C.cast(key_array,C.POINTER(Key));req.revocation_entries=C.cast(rev_array,C.POINTER(Rev));req.policy=C.pointer(policy);req.routing=C.pointer(q)
  if mutate_route:mutate_route(q)
  if mutate_request:mutate_request(req)
  c=Cert();s=Summary();code=lib.wm_verify_and_route_signed_provider_catalog(C.byref(req),C.byref(c),C.byref(s));return code,c,s,m,req
 code,c,s,positive_manifest,positive_request=invoke();positive=code==0 and c.complete and c.signature_verified and c.publisher_authorized and c.revocation_checked and c.routing_complete and c.routing.selected_provider==20 and c.next_high_water==10
 c2=Cert();s2=Summary();code2=lib.wm_verify_and_route_signed_provider_catalog(C.byref(positive_request),C.byref(c2),C.byref(s2));deterministic=code2==0 and bytes(c)==bytes(c2)
 _,bad_sig,_,_,_=invoke(mutate_manifest=lambda m:setattr(m.signature,"__dummy",0) if False else m.signature.__setitem__(0,m.signature[0]^1))
 _,unknown,_,_,_=invoke(key_id=99999)
 _,wrong_pub,_,_,_=invoke(manifest_changes={"publisher":777},private=old_private)
 _,wrong_domain,_,_,_=invoke(manifest_changes={"domain":778},private=old_private)
 _,unsupported,_,_,_=invoke(manifest_changes={"algorithm":2})
 _,expired,_,_,_=invoke(manifest_changes={"not_after":400})
 _,future,_,_,_=invoke(manifest_changes={"not_before":600})
 _,rollback,_,_,_=invoke(high_water=10)
 key_revs=(Rev*1)(make_rev(1,old.key,10,53041));tp_key=copy.copy(tp);tp_key.revocations=ident(lib,key_revs);_,key_revoked,_,_,_=invoke(rev_array=key_revs,policy=tp_key)
 provider_revs=(Rev*1)(make_rev(2,20,10,53042));tp_provider=copy.copy(tp);tp_provider.revocations=ident(lib,provider_revs);_,provider_revoked,_,_,_=invoke(rev_array=provider_revs,policy=tp_provider)
 _,rotated,_,_,_=invoke(private=new_private,key_id=new.key,sequence=11,high_water=10,previous_key=old.key)
 tampered=(r529.Provider*2).from_buffer_copy(bytes(providers));tampered[0].latency+=1;q.providers=C.cast(tampered,C.POINTER(r529.Provider));_,altered,_,_,_=invoke();q.providers=C.cast(providers,C.POINTER(r529.Provider))
 tp_unavailable=copy.copy(tp);tp_unavailable.available=0;_,unavailable,_,_,_=invoke(policy=tp_unavailable)
 old_capacity=q.capacity;q.capacity=1;_,capacity,_,_,_=invoke();q.capacity=old_capacity
 _,cross_clock,_,_,_=invoke(manifest_changes={"clock":999})
 _,cross_policy,_,_,_=invoke(mutate_request=lambda x:setattr(x,"expected_policy",x.expected_policy+1))
 old_task=q.expected_task;_,cross_task,_,_,_=invoke(mutate_route=lambda x:setattr(x,"expected_task",x.expected_task+1));q.expected_task=old_task
 bad_reserved=lambda req:setattr(req,"reserved0",1);sentinel=Cert();C.memset(C.byref(sentinel),0xA5,C.sizeof(sentinel));ss=Summary();C.memset(C.byref(ss),0x5A,C.sizeof(ss));_,_,_,m0,req0=invoke();req0.reserved0=1;atomic_code=lib.wm_verify_and_route_signed_provider_catalog(C.byref(req0),C.byref(sentinel),C.byref(ss));atomic=atomic_code!=0 and bytes(sentinel)==b"\xA5"*C.sizeof(sentinel) and bytes(ss)==b"\x5A"*C.sizeof(ss)
 gates={"standard_ecdsa_p256_sha256_verified":bool(positive),"exact_catalog_bytes_bound_before_routing":bool(altered.abstained and altered.reason==1 and not altered.routing_invoked),"publisher_and_domain_authorized":bool(wrong_pub.reason==2 and wrong_domain.reason==2),"signature_unknown_key_and_algorithm_rejected":bool(bad_sig.reason==2 and unknown.reason==2 and unsupported.reason==1),"validity_window_enforced":bool(expired.reason==4 and future.reason==4),"monotonic_sequence_rollback_rejected":bool(rollback.reason==5 and rollback.rollback_rejected),"key_and_provider_revocation_before_routing":bool(key_revoked.reason==3 and provider_revoked.reason==3 and not key_revoked.routing_invoked and not provider_revoked.routing_invoked),"unavailable_capacity_and_untrusted_distinct":bool(unavailable.reason==2 and capacity.reason==6),"deterministic_certificate":bool(deterministic),"cross_clock_policy_and_task_reuse_rejected":bool(cross_clock.reason==1 and cross_policy.reason==1 and cross_task.reason==1),"valid_key_rotation":bool(rotated.complete and rotated.key_rotated and rotated.key==new.key),"authenticated_handoff_preserves_abi193_selection":bool(c.routing.selected_provider==20 and c.routing.complete),"reserved_input_atomic":bool(atomic),"no_network_credentials_hardware_or_execution":not any((c.network,c.credential_fetch,c.device,c.actuator,c.controller,c.hardware,c.execution,c.quality,c.semantic_physics,c.safety,c.deployment))}
 report={"round":530,"result":"PASS" if all(gates.values()) else "FAIL","gates":gates,"positive":{"publisher":c.publisher,"domain":c.domain,"key":c.key,"sequence":c.sequence,"selected_provider":c.routing.selected_provider,"selected_bundle":c.routing.selected_bundle},"observed_negative_reasons":{"unavailable":unavailable.reason,"capacity":capacity.reason,"capacity_routing_invoked":capacity.routing_invoked,"capacity_signature_verified":capacity.signature_verified},"abstention_reasons":{"malformed":1,"untrusted":2,"revoked":3,"stale":4,"rollback":5,"capacity":6,"routing":7,"crypto":8},"signature":"ECDSA P-256 with SHA-256 via Windows CNG; fixture signatures independently generated by cryptography","claim_boundary":"Bounded offline publisher authentication and routing handoff only; no publisher honesty, provider quality, complete supply-chain security, physical correctness, safety, deployment, or execution authority.","project_complete":False};(R/"data/round-530-signed-provider-catalog-trust-revocation.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));return 0 if report["result"]=="PASS" else 1
if __name__=="__main__":sys.exit(main())
