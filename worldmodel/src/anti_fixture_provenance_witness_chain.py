from __future__ import annotations
import base64,hashlib,json
from datetime import datetime,timezone
from pathlib import Path
from typing import Any
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

GATE5_EVIDENCE="f988464829ee0b70f024fa2abacbd11e1a46b4deab86a98447e9810a28ca1a32"
EVENT_TYPES=("artifact_captured","custody_handoff")
AUTHORITY={"provenance_intake_permitted":True,"fixture_promotion_permitted":False,"production_trust_activated":False,"training_permitted":False,"target_opening_permitted":False,"hardware_dispatch_permitted":False,"deployment_approved":False,"physical_execution_authorized":False}
class ProvenanceWitnessChainError(ValueError):pass
def canonical(v:Any)->bytes:return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def exact(v:Any,fields:set[str],label:str)->dict[str,Any]:
 if not isinstance(v,dict) or set(v)!=fields:raise ProvenanceWitnessChainError(label+" fields differ")
 return v
def sha(v:Any,label:str)->str:
 if not isinstance(v,str) or len(v)!=64:raise ProvenanceWitnessChainError(label+" differs")
 try:int(v,16)
 except ValueError as exc:raise ProvenanceWitnessChainError(label+" differs") from exc
 return v
def instant(v:Any)->datetime:
 if not isinstance(v,str) or not v.endswith("Z"):raise ProvenanceWitnessChainError("witness time differs")
 try:return datetime.fromisoformat(v[:-1]+"+00:00").astimezone(timezone.utc)
 except ValueError as exc:raise ProvenanceWitnessChainError("witness time differs") from exc
def upstream(path:Path)->dict[str,Any]:
 value=json.loads(path.read_text(encoding="utf-8"));stored=value.get("evidence_identity");unsigned=dict(value);unsigned.pop("evidence_identity",None)
 if value.get("schema")!="worldmodel.round644.remote-execution-environment-attestation-evidence.v1" or value.get("gate")!=5 or value.get("status")!="pass" or stored!=GATE5_EVIDENCE or stored!=hashlib.sha256(canonical(unsigned)).hexdigest() or value.get("production_trust_activated") is not False or value.get("hardware_quote_verified") is not False:raise ProvenanceWitnessChainError("Gate 5 evidence differs")
 return value
def compile_provenance_witness_chain(gate5_path:Path,chain_path:Path)->dict[str,Any]:
 gate5=upstream(gate5_path);chain=json.loads(chain_path.read_text(encoding="utf-8"));exact(chain,{"schema","gate5_evidence_identity","remote_environment_attestation_receipt_id","chain_id","artifact","declared_origin","events","requested_external_root_quorum","external_root_attestations","authority"},"witness chain")
 if chain["schema"]!="worldmodel.anti-fixture-provenance-witness-chain.v1" or chain["gate5_evidence_identity"]!=GATE5_EVIDENCE or chain["remote_environment_attestation_receipt_id"]!=gate5["remote_environment_attestation_receipt_id"] or chain["declared_origin"]!="repository_fixture" or chain["requested_external_root_quorum"]!=2 or chain["external_root_attestations"]!=[] or chain["authority"]!=AUTHORITY:raise ProvenanceWitnessChainError("witness chain boundary differs")
 if not isinstance(chain["chain_id"],str) or not chain["chain_id"]:raise ProvenanceWitnessChainError("chain identity differs")
 artifact=exact(chain["artifact"],{"artifact_id","media_type","sha256","size_bytes","content_addressed"},"artifact")
 if not isinstance(artifact["artifact_id"],str) or not artifact["artifact_id"] or artifact["media_type"]!="application/octet-stream" or not isinstance(artifact["size_bytes"],int) or artifact["size_bytes"]<=0 or artifact["content_addressed"] is not True:raise ProvenanceWitnessChainError("artifact descriptor differs")
 sha(artifact["sha256"],"artifact digest")
 if not isinstance(chain["events"],list) or len(chain["events"])!=2:raise ProvenanceWitnessChainError("witness event count differs")
 previous="0"*64;owners=set();last_time=None
 for index,event in enumerate(chain["events"]):
  exact(event,{"statement","proof"},"witness event")
  statement=exact(event["statement"],{"schema","chain_id","sequence","event_type","previous_event_sha256","artifact_sha256","occurred_at_utc","witness_owner","witness_key_id","witness_public_key_base64","witness_fingerprint_sha256","observed_origin","production_claimed"},"witness statement")
  if statement["schema"]!="worldmodel.provenance-witness-statement.v1" or statement["chain_id"]!=chain["chain_id"] or statement["sequence"]!=index+1 or statement["event_type"]!=EVENT_TYPES[index] or statement["previous_event_sha256"]!=previous or statement["artifact_sha256"]!=artifact["sha256"] or statement["observed_origin"]!="repository_fixture" or statement["production_claimed"] is not False:raise ProvenanceWitnessChainError("witness statement lineage differs")
  for field in ("witness_owner","witness_key_id"):
   if not isinstance(statement[field],str) or not statement[field]:raise ProvenanceWitnessChainError("witness identity differs")
  if statement["witness_owner"] in owners:raise ProvenanceWitnessChainError("witness owners are not independent")
  owners.add(statement["witness_owner"]);now=instant(statement["occurred_at_utc"])
  if last_time is not None and now<=last_time:raise ProvenanceWitnessChainError("witness chronology differs")
  last_time=now
  try:key=base64.b64decode(statement["witness_public_key_base64"],validate=True)
  except Exception as exc:raise ProvenanceWitnessChainError("witness key differs") from exc
  if len(key)!=32 or statement["witness_fingerprint_sha256"]!=hashlib.sha256(key).hexdigest():raise ProvenanceWitnessChainError("witness fingerprint differs")
  proof=exact(event["proof"],{"schema","algorithm","key_id","key_owner","signed_statement_sha256","signature_base64","external_root_attestations_verified","production_trusted"},"witness proof")
  statement_bytes=canonical(statement)
  if proof["schema"]!="worldmodel.provenance-witness-proof.v1" or proof["algorithm"]!="Ed25519" or proof["key_id"]!=statement["witness_key_id"] or proof["key_owner"]!=statement["witness_owner"] or proof["signed_statement_sha256"]!=hashlib.sha256(statement_bytes).hexdigest() or proof["external_root_attestations_verified"]!=0 or proof["production_trusted"] is not False:raise ProvenanceWitnessChainError("witness proof boundary differs")
  try:Ed25519PublicKey.from_public_bytes(key).verify(base64.b64decode(proof["signature_base64"],validate=True),statement_bytes)
  except Exception as exc:raise ProvenanceWitnessChainError("witness proof invalid") from exc
  previous=hashlib.sha256(canonical(event)).hexdigest()
 out={"schema":"worldmodel.anti-fixture-provenance-witness-chain-receipt.v1","status":"fixture_provenance_chain_verified_not_promotable","gate5_evidence_identity":GATE5_EVIDENCE,"remote_environment_attestation_receipt_id":gate5["remote_environment_attestation_receipt_id"],"chain_id":chain["chain_id"],"artifact_id":artifact["artifact_id"],"artifact_sha256":artifact["sha256"],"event_count":2,"witness_owner_count":2,"chain_continuity_verified":True,"artifact_identity_verified":True,"witness_signatures_verified":2,"external_root_attestations_verified":0,"declared_origin":"repository_fixture","production_trust_activated":False,"fixture_promotion_permitted":False,"authority":AUTHORITY,"authentic_external_evidence_accepted":False,"training_runs_performed":0,"hardware_dispatch_performed":False,"physical_execution_authorized":False};out["provenance_witness_chain_receipt_id"]=hashlib.sha256(canonical(out)).hexdigest();return out
