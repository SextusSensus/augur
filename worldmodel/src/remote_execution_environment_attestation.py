from __future__ import annotations
import base64,hashlib,json
from datetime import datetime,timezone
from pathlib import Path
from typing import Any
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

GATE4_EVIDENCE="2bd12b62411b38aa1e8ebd937524e7d25c38e10bffc4eb018b382bead9b44b60"
AUTHORITY={"environment_attestation_intake_permitted":True,"production_trust_activated":False,"training_permitted":False,"target_opening_permitted":False,"hardware_dispatch_permitted":False,"deployment_approved":False,"physical_execution_authorized":False}
class RemoteEnvironmentAttestationError(ValueError):pass
def canonical(v:Any)->bytes:return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def exact(v:Any,fields:set[str],label:str)->dict[str,Any]:
 if not isinstance(v,dict) or set(v)!=fields:raise RemoteEnvironmentAttestationError(label+" fields differ")
 return v
def instant(v:Any)->datetime:
 if not isinstance(v,str) or not v.endswith("Z"):raise RemoteEnvironmentAttestationError("attestation time differs")
 try:return datetime.fromisoformat(v[:-1]+"+00:00").astimezone(timezone.utc)
 except ValueError as exc:raise RemoteEnvironmentAttestationError("attestation time differs") from exc
def digest(v:Any,label:str)->str:
 if not isinstance(v,str) or len(v)!=64:
  raise RemoteEnvironmentAttestationError(label+" differs")
 try:int(v,16)
 except ValueError as exc:raise RemoteEnvironmentAttestationError(label+" differs") from exc
 return v
def upstream(path:Path)->dict[str,Any]:
 value=json.loads(path.read_text(encoding="utf-8"));stored=value.get("evidence_identity");unsigned=dict(value);unsigned.pop("evidence_identity",None)
 if value.get("schema")!="worldmodel.round644.external-hardware-safety-key-activation-evidence.v1" or value.get("gate")!=4 or value.get("status")!="pass" or stored!=GATE4_EVIDENCE or stored!=hashlib.sha256(canonical(unsigned)).hexdigest() or value.get("production_trust_activated") is not False:raise RemoteEnvironmentAttestationError("Gate 4 evidence differs")
 return value
def compile_remote_environment_attestation(gate4_path:Path,policy_path:Path,attestation_path:Path,signature_path:Path)->dict[str,Any]:
 gate4=upstream(gate4_path);policy=json.loads(policy_path.read_text(encoding="utf-8"));att=json.loads(attestation_path.read_text(encoding="utf-8"));sig=json.loads(signature_path.read_text(encoding="utf-8"))
 exact(policy,{"schema","gate4_evidence_identity","policy_id","expected_workload_sha256","allowed_image_sha256","allowed_runtime_sha256","required_isolation","required_network_mode","maximum_age_seconds","required_nonce","attestor_owner","attestor_key_id","attestor_public_key_base64","attestor_fingerprint_sha256","evidence_origin","authority"},"attestation policy")
 if policy["schema"]!="worldmodel.remote-environment-attestation-policy.v1" or policy["gate4_evidence_identity"]!=GATE4_EVIDENCE or policy["required_isolation"]!="confidential_vm" or policy["required_network_mode"]!="deny_by_default" or policy["maximum_age_seconds"]!=300 or policy["evidence_origin"]!="repository_fixture" or policy["authority"]!=AUTHORITY:raise RemoteEnvironmentAttestationError("attestation policy boundary differs")
 for field in ("policy_id","required_nonce","attestor_owner","attestor_key_id"):
  if not isinstance(policy[field],str) or not policy[field]:raise RemoteEnvironmentAttestationError("attestation policy identity differs")
 digest(policy["expected_workload_sha256"],"workload digest");
 if not isinstance(policy["allowed_image_sha256"],list) or len(policy["allowed_image_sha256"])!=1 or not isinstance(policy["allowed_runtime_sha256"],list) or len(policy["allowed_runtime_sha256"])!=1:raise RemoteEnvironmentAttestationError("measurement allowlist differs")
 digest(policy["allowed_image_sha256"][0],"image digest");digest(policy["allowed_runtime_sha256"][0],"runtime digest")
 try:key=base64.b64decode(policy["attestor_public_key_base64"],validate=True)
 except Exception as exc:raise RemoteEnvironmentAttestationError("attestor key differs") from exc
 if len(key)!=32 or policy["attestor_fingerprint_sha256"]!=hashlib.sha256(key).hexdigest():raise RemoteEnvironmentAttestationError("attestor fingerprint differs")
 exact(att,{"schema","gate4_evidence_identity","policy_id","attestation_id","provider","region","instance_id","workload_sha256","image_sha256","runtime_sha256","isolation","network_mode","accelerator","secure_boot","debug_disabled","issued_at_utc","verified_at_utc","nonce","hardware_quote_present","hardware_quote_format","evidence_origin"},"environment attestation")
 if att["schema"]!="worldmodel.remote-execution-environment-attestation.v1" or att["gate4_evidence_identity"]!=GATE4_EVIDENCE or att["policy_id"]!=policy["policy_id"] or att["workload_sha256"]!=policy["expected_workload_sha256"] or att["image_sha256"] not in policy["allowed_image_sha256"] or att["runtime_sha256"] not in policy["allowed_runtime_sha256"] or att["isolation"]!=policy["required_isolation"] or att["network_mode"]!=policy["required_network_mode"] or att["nonce"]!=policy["required_nonce"] or att["secure_boot"] is not True or att["debug_disabled"] is not True or att["hardware_quote_present"] is not False or att["hardware_quote_format"]!="none" or att["evidence_origin"]!="repository_fixture":raise RemoteEnvironmentAttestationError("environment measurements differ")
 for field in ("attestation_id","provider","region","instance_id","accelerator"):
  if not isinstance(att[field],str) or not att[field]:raise RemoteEnvironmentAttestationError("environment identity differs")
 issued=instant(att["issued_at_utc"]);verified=instant(att["verified_at_utc"])
 if verified<issued or (verified-issued).total_seconds()>policy["maximum_age_seconds"]:raise RemoteEnvironmentAttestationError("attestation freshness differs")
 exact(sig,{"schema","algorithm","key_id","key_owner","signed_attestation_sha256","signature_base64","hardware_rooted","production_trusted"},"attestation signature")
 if sig["schema"]!="worldmodel.remote-environment-attestation-signature.v1" or sig["algorithm"]!="Ed25519" or sig["key_id"]!=policy["attestor_key_id"] or sig["key_owner"]!=policy["attestor_owner"] or sig["signed_attestation_sha256"]!=hashlib.sha256(attestation_path.read_bytes()).hexdigest() or sig["hardware_rooted"] is not False or sig["production_trusted"] is not False:raise RemoteEnvironmentAttestationError("attestation signature boundary differs")
 try:Ed25519PublicKey.from_public_bytes(key).verify(base64.b64decode(sig["signature_base64"],validate=True),attestation_path.read_bytes())
 except Exception as exc:raise RemoteEnvironmentAttestationError("attestation signature invalid") from exc
 out={"schema":"worldmodel.remote-execution-environment-attestation-receipt.v1","status":"fixture_environment_attestation_verified_unanchored","gate4_evidence_identity":GATE4_EVIDENCE,"hardware_safety_key_activation_request_receipt_id":gate4["hardware_safety_key_activation_request_receipt_id"],"policy_id":policy["policy_id"],"attestation_id":att["attestation_id"],"provider":att["provider"],"region":att["region"],"instance_id":att["instance_id"],"measurements_verified":True,"freshness_verified":True,"nonce_verified":True,"signature_verified":True,"hardware_quote_verified":False,"attestor_fingerprint_sha256":policy["attestor_fingerprint_sha256"],"production_trust_activated":False,"repository_fixture_only":True,"authority":AUTHORITY,"authentic_remote_execution_attestation_accepted":False,"training_runs_performed":0,"hardware_dispatch_performed":False,"physical_execution_authorized":False};out["remote_environment_attestation_receipt_id"]=hashlib.sha256(canonical(out)).hexdigest();return out
