from __future__ import annotations
import base64,hashlib,json
from datetime import datetime,timezone
from pathlib import Path
from typing import Any
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

GATE3_EVIDENCE="06f11928a7e4b4d4952057fe12c43f2d153a8ac3976ce23bf30765d5d39236db"
ROLES=("hardware_operator","safety_approver")
AUTHORITY={"role_key_activation_requested":True,"production_trust_activated":False,"training_permitted":False,"target_opening_permitted":False,"hardware_dispatch_permitted":False,"safety_approval_permitted":False,"deployment_approved":False,"physical_execution_authorized":False}

class HardwareSafetyKeyActivationError(ValueError):pass
def canonical(v:Any)->bytes:return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def exact(v:Any,fields:set[str],label:str)->dict[str,Any]:
 if not isinstance(v,dict) or set(v)!=fields:raise HardwareSafetyKeyActivationError(label+" fields differ")
 return v
def when(v:Any)->datetime:
 if not isinstance(v,str) or not v.endswith("Z"):raise HardwareSafetyKeyActivationError("role key request time differs")
 try:return datetime.fromisoformat(v[:-1]+"+00:00").astimezone(timezone.utc)
 except ValueError as exc:raise HardwareSafetyKeyActivationError("role key request time differs") from exc
def gate3(path:Path)->dict[str,Any]:
 value=json.loads(path.read_text(encoding="utf-8"));stored=value.get("evidence_identity");unsigned=dict(value);unsigned.pop("evidence_identity",None)
 if value.get("schema")!="worldmodel.round644.external-evaluator-key-activation-evidence.v1" or value.get("gate")!=3 or value.get("status")!="pass" or stored!=GATE3_EVIDENCE or stored!=hashlib.sha256(canonical(unsigned)).hexdigest() or value.get("production_trust_activated") is not False or value.get("external_root_attestations_verified")!=0:raise HardwareSafetyKeyActivationError("Gate 3 evidence differs")
 return value
def compile_hardware_safety_key_activation(gate3_path:Path,request_path:Path,proofs_path:Path)->dict[str,Any]:
 upstream=gate3(gate3_path);request=json.loads(request_path.read_text(encoding="utf-8"));proofs=json.loads(proofs_path.read_text(encoding="utf-8"))
 exact(request,{"schema","gate3_evidence_identity","evaluator_key_activation_request_receipt_id","campaign_key_activation_request_receipt_id","trust_policy_receipt_id","request_id","subjects","requested_external_root_quorum","external_root_attestations","evidence_origin","authority"},"role key request")
 if request["schema"]!="worldmodel.hardware-safety-key-activation-request.v1" or request["gate3_evidence_identity"]!=GATE3_EVIDENCE or request["evaluator_key_activation_request_receipt_id"]!=upstream["evaluator_key_activation_request_receipt_id"] or request["campaign_key_activation_request_receipt_id"]!=upstream["campaign_key_activation_request_receipt_id"] or request["trust_policy_receipt_id"]!=upstream["trust_policy_receipt_id"]:raise HardwareSafetyKeyActivationError("role key lineage differs")
 if not isinstance(request["request_id"],str) or not request["request_id"]:raise HardwareSafetyKeyActivationError("role key request identity differs")
 if request["requested_external_root_quorum"]!=2 or request["external_root_attestations"]!=[] or request["evidence_origin"]!="repository_fixture" or request["authority"]!=AUTHORITY:raise HardwareSafetyKeyActivationError("role key trust boundary differs")
 if not isinstance(request["subjects"],list) or len(request["subjects"])!=2:raise HardwareSafetyKeyActivationError("role key subjects differ")
 subjects={}
 for subject in request["subjects"]:
  exact(subject,{"role","subject_owner","key_id","public_key_base64","fingerprint_sha256","issued_at_utc","expires_at_utc","proof_nonce"},"role key subject")
  role=subject["role"]
  if role not in ROLES or role in subjects:raise HardwareSafetyKeyActivationError("role key roles differ")
  for field in ("subject_owner","key_id","proof_nonce"):
   if not isinstance(subject[field],str) or not subject[field]:raise HardwareSafetyKeyActivationError("role key identity differs")
  if when(subject["expires_at_utc"])<=when(subject["issued_at_utc"]):raise HardwareSafetyKeyActivationError("role key interval differs")
  try:key=base64.b64decode(subject["public_key_base64"],validate=True)
  except Exception as exc:raise HardwareSafetyKeyActivationError("role key differs") from exc
  if len(key)!=32 or subject["fingerprint_sha256"]!=hashlib.sha256(key).hexdigest():raise HardwareSafetyKeyActivationError("role key fingerprint differs")
  subjects[role]=(subject,key)
 owners={upstream["campaign_owner"],upstream["subject_owner"]}|{item[0]["subject_owner"] for item in subjects.values()}
 if len(owners)!=4:raise HardwareSafetyKeyActivationError("role owners are not pairwise independent")
 exact(proofs,{"schema","proofs"},"role key proofs")
 if proofs["schema"]!="worldmodel.hardware-safety-key-proofs.v1" or not isinstance(proofs["proofs"],list) or len(proofs["proofs"])!=2:raise HardwareSafetyKeyActivationError("role key proofs differ")
 verified=[]
 for proof in proofs["proofs"]:
  exact(proof,{"schema","algorithm","role","key_id","key_owner","signed_request_sha256","signature_base64","production_trusted"},"role key proof")
  role=proof["role"]
  if role not in subjects or role in verified:raise HardwareSafetyKeyActivationError("role key proof role differs")
  subject,key=subjects[role]
  if proof["schema"]!="worldmodel.role-key-proof.v1" or proof["algorithm"]!="Ed25519" or proof["key_id"]!=subject["key_id"] or proof["key_owner"]!=subject["subject_owner"] or proof["signed_request_sha256"]!=hashlib.sha256(request_path.read_bytes()).hexdigest() or proof["production_trusted"] is not False:raise HardwareSafetyKeyActivationError("role key proof differs")
  try:Ed25519PublicKey.from_public_bytes(key).verify(base64.b64decode(proof["signature_base64"],validate=True),request_path.read_bytes())
  except Exception as exc:raise HardwareSafetyKeyActivationError("role key proof invalid") from exc
  verified.append(role)
 out={"schema":"worldmodel.hardware-safety-key-activation-request-receipt.v1","status":"hardware_safety_keys_activation_requested_unanchored","gate3_evidence_identity":GATE3_EVIDENCE,"evaluator_key_activation_request_receipt_id":request["evaluator_key_activation_request_receipt_id"],"campaign_key_activation_request_receipt_id":request["campaign_key_activation_request_receipt_id"],"trust_policy_receipt_id":request["trust_policy_receipt_id"],"request_id":request["request_id"],"campaign_owner":upstream["campaign_owner"],"evaluator_owner":upstream["subject_owner"],"subjects":[{"role":r,"subject_owner":subjects[r][0]["subject_owner"],"key_id":subjects[r][0]["key_id"],"fingerprint_sha256":subjects[r][0]["fingerprint_sha256"],"proof_of_possession_verified":True} for r in ROLES],"owners_pairwise_independent":True,"requested_external_root_quorum":2,"external_root_attestations_verified":0,"production_trust_activated":False,"repository_fixture_only":True,"authority":AUTHORITY,"authentic_external_evidence_accepted":False,"target_openings":0,"hardware_dispatch_performed":False,"safety_approval_received":False,"physical_execution_authorized":False};out["hardware_safety_key_activation_request_receipt_id"]=hashlib.sha256(canonical(out)).hexdigest();return out
