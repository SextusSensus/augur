from __future__ import annotations
import base64,hashlib,json
from datetime import datetime,timezone
from pathlib import Path
from typing import Any
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
GATE2_EVIDENCE="fa65851f8721b09d8b7cd77904ca89734935deb45dddbb787df8ab1b117e1099"
AUTHORITY={"evaluation_signing_activation_requested":True,"production_trust_activated":False,"training_permitted":False,"target_opening_permitted":False,"hardware_dispatch_permitted":False,"deployment_approved":False,"physical_execution_authorized":False}
class EvaluatorKeyActivationError(ValueError):pass
def canonical(v:Any)->bytes:return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def exact(v:Any,fields:set[str],label:str)->dict[str,Any]:
 if not isinstance(v,dict) or set(v)!=fields:raise EvaluatorKeyActivationError(label+" fields differ")
 return v
def when(v:Any)->datetime:
 if not isinstance(v,str) or not v.endswith("Z"):raise EvaluatorKeyActivationError("evaluator key request time differs")
 try:return datetime.fromisoformat(v[:-1]+"+00:00").astimezone(timezone.utc)
 except ValueError as exc:raise EvaluatorKeyActivationError("evaluator key request time differs") from exc
def gate2(path:Path)->dict[str,Any]:
 value=json.loads(path.read_text(encoding="utf-8"));stored=value.get("evidence_identity");unsigned=dict(value);unsigned.pop("evidence_identity",None)
 if value.get("schema")!="worldmodel.round644.external-campaign-owner-key-activation-evidence.v1" or value.get("gate")!=2 or value.get("status")!="pass" or stored!=GATE2_EVIDENCE or stored!=hashlib.sha256(canonical(unsigned)).hexdigest() or value.get("production_trust_activated") is not False or value.get("external_root_attestations_verified")!=0:raise EvaluatorKeyActivationError("Gate 2 evidence differs")
 return value
def compile_evaluator_key_activation(gate2_path:Path,request_path:Path,proof_path:Path)->dict[str,Any]:
 upstream=gate2(gate2_path);request=json.loads(request_path.read_text(encoding="utf-8"));proof=json.loads(proof_path.read_text(encoding="utf-8"));exact(request,{"schema","gate2_evidence_identity","campaign_key_activation_request_receipt_id","trust_policy_receipt_id","request_id","role","subject_owner","key_id","public_key_base64","fingerprint_sha256","issued_at_utc","expires_at_utc","proof_nonce","requested_external_root_quorum","external_root_attestations","evidence_origin","authority"},"evaluator key request")
 if request["schema"]!="worldmodel.independent-evaluator-key-activation-request.v1" or request["gate2_evidence_identity"]!=GATE2_EVIDENCE or request["campaign_key_activation_request_receipt_id"]!=upstream["campaign_key_activation_request_receipt_id"] or request["trust_policy_receipt_id"]!=upstream["trust_policy_receipt_id"] or request["role"]!="independent_evaluator" or request["subject_owner"]==upstream["subject_owner"]:raise EvaluatorKeyActivationError("evaluator key lineage, role, or independence differs")
 for field in ("request_id","subject_owner","key_id","proof_nonce"):
  if not isinstance(request[field],str) or not request[field]:raise EvaluatorKeyActivationError("evaluator key request identity differs")
 if when(request["expires_at_utc"])<=when(request["issued_at_utc"]):raise EvaluatorKeyActivationError("evaluator key request interval differs")
 try:key=base64.b64decode(request["public_key_base64"],validate=True)
 except Exception as exc:raise EvaluatorKeyActivationError("evaluator key differs") from exc
 if len(key)!=32 or request["fingerprint_sha256"]!=hashlib.sha256(key).hexdigest():raise EvaluatorKeyActivationError("evaluator key fingerprint differs")
 if request["requested_external_root_quorum"]!=2 or request["external_root_attestations"]!=[] or request["evidence_origin"]!="repository_fixture" or request["authority"]!=AUTHORITY:raise EvaluatorKeyActivationError("evaluator key trust boundary differs")
 exact(proof,{"schema","algorithm","key_id","key_owner","signed_request_sha256","signature_base64","production_trusted"},"evaluator key proof")
 if proof["schema"]!="worldmodel.independent-evaluator-key-proof.v1" or proof["algorithm"]!="Ed25519" or proof["key_id"]!=request["key_id"] or proof["key_owner"]!=request["subject_owner"] or proof["signed_request_sha256"]!=hashlib.sha256(request_path.read_bytes()).hexdigest() or proof["production_trusted"] is not False:raise EvaluatorKeyActivationError("evaluator key proof differs")
 try:Ed25519PublicKey.from_public_bytes(key).verify(base64.b64decode(proof["signature_base64"],validate=True),request_path.read_bytes())
 except Exception as exc:raise EvaluatorKeyActivationError("evaluator key proof invalid") from exc
 out={"schema":"worldmodel.independent-evaluator-key-activation-request-receipt.v1","status":"independent_evaluator_key_activation_requested_unanchored","gate2_evidence_identity":GATE2_EVIDENCE,"campaign_key_activation_request_receipt_id":request["campaign_key_activation_request_receipt_id"],"trust_policy_receipt_id":request["trust_policy_receipt_id"],"request_id":request["request_id"],"role":"independent_evaluator","campaign_owner":upstream["subject_owner"],"subject_owner":request["subject_owner"],"owners_independent":True,"key_id":request["key_id"],"fingerprint_sha256":request["fingerprint_sha256"],"proof_of_possession_verified":True,"requested_external_root_quorum":2,"external_root_attestations_verified":0,"production_trust_activated":False,"repository_fixture_only":True,"authority":AUTHORITY,"authentic_external_evidence_accepted":False,"target_openings":0,"hardware_dispatch_performed":False,"physical_execution_authorized":False};out["evaluator_key_activation_request_receipt_id"]=hashlib.sha256(canonical(out)).hexdigest();return out
