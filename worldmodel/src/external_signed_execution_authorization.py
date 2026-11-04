from __future__ import annotations
import base64,hashlib,json
from datetime import datetime,timezone
from pathlib import Path
from typing import Any
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from .external_compute_execution_envelope import canonical
from .platform_owned_training_job_runner import validate_job

GATE4_EVIDENCE="baa8449357881485794b79a22f87cdf9cd8145aaaf1f05b95335ba13afe1bd1f"
class ExecutionAuthorizationError(ValueError):pass
def exact(v:Any,fields:set[str],label:str)->dict[str,Any]:
 if not isinstance(v,dict) or set(v)!=fields:raise ExecutionAuthorizationError(label+" fields differ")
 return v
def sha(p:Path)->str:return hashlib.sha256(p.read_bytes()).hexdigest()
def when(v:Any)->datetime:
 if not isinstance(v,str) or not v.endswith("Z"):raise ExecutionAuthorizationError("authorization time differs")
 try:return datetime.fromisoformat(v[:-1]+"+00:00").astimezone(timezone.utc)
 except ValueError as exc:raise ExecutionAuthorizationError("authorization time differs") from exc
def local(root:Path,value:Any)->Path:
 if not isinstance(value,str) or not value:raise ExecutionAuthorizationError("job path missing")
 root=root.resolve();p=(root/value).resolve()
 try:p.relative_to(root)
 except ValueError as exc:raise ExecutionAuthorizationError("job path escapes workspace") from exc
 if not p.is_file():raise ExecutionAuthorizationError("job file missing")
 return p
def inspect_compute(p:Path)->dict[str,Any]:
 r=json.loads(p.read_text(encoding="utf-8"));identity=r.get("compute_envelope_id");u=dict(r);u.pop("compute_envelope_id",None)
 if r.get("schema")!="worldmodel.external-compute-execution-envelope.v1" or r.get("status")!="resource_envelope_ready_unverified" or r.get("resource_envelope_ready") is not True or identity!=hashlib.sha256(canonical(u)).hexdigest():raise ExecutionAuthorizationError("compute envelope receipt differs")
 if r.get("authentic_external_compute_verified") is not False or r.get("device_allocation_performed") is not False:raise ExecutionAuthorizationError("compute envelope claim differs")
 return r
def inspect_blind(p:Path)->dict[str,Any]:
 r=json.loads(p.read_text(encoding="utf-8"));identity=r.get("blind_reservation_receipt_id");u=dict(r);u.pop("blind_reservation_receipt_id",None)
 if r.get("schema")!="worldmodel.external-blind-evaluation-reservation-receipt.v1" or r.get("status")!="blind_reservation_verified_untrusted_external_signer" or identity!=hashlib.sha256(canonical(u)).hexdigest():raise ExecutionAuthorizationError("blind reservation receipt differs")
 if r.get("target_openings")!=0 or r.get("targets_included") is not False or r.get("actual_external_evaluation_performed") is not False:raise ExecutionAuthorizationError("blind reservation state differs")
 return r
def compile_execution_authorization(compute_path:Path,blind_path:Path,authorization_path:Path,signature_path:Path)->dict[str,Any]:
 try:compute=inspect_compute(compute_path)
 except Exception as exc:raise ExecutionAuthorizationError("compute envelope differs") from exc
 blind=inspect_blind(blind_path);a=json.loads(authorization_path.read_text(encoding="utf-8"));s=json.loads(signature_path.read_text(encoding="utf-8"))
 exact(a,{"schema","gate4_evidence_identity","compute_envelope_id","blind_reservation_receipt_id","authorization_id","campaign_owner","independent_evaluation_owner","job","authorized_at_utc","expires_at_utc","limits","permissions","authority"},"execution authorization")
 if a["schema"]!="worldmodel.external-execution-authorization.v1" or a["gate4_evidence_identity"]!=GATE4_EVIDENCE or a["compute_envelope_id"]!=compute["compute_envelope_id"] or a["blind_reservation_receipt_id"]!=blind["blind_reservation_receipt_id"]:raise ExecutionAuthorizationError("execution authorization lineage differs")
 if a["campaign_owner"]!=compute["campaign_owner"] or a["independent_evaluation_owner"]!=compute["independent_evaluation_owner"] or blind["evaluator_owner"]!=a["independent_evaluation_owner"]:raise ExecutionAuthorizationError("execution authorization ownership differs")
 if not isinstance(a["authorization_id"],str) or not a["authorization_id"] or when(a["expires_at_utc"])<=when(a["authorized_at_utc"]):raise ExecutionAuthorizationError("execution authorization identity or expiry differs")
 jobref=exact(a["job"],{"path","sha256","bytes"},"authorized job");jobpath=local(authorization_path.parent,jobref["path"])
 if jobref["sha256"]!=sha(jobpath) or jobref["bytes"]!=jobpath.stat().st_size:raise ExecutionAuthorizationError("authorized job content differs")
 try:job=validate_job(json.loads(jobpath.read_text(encoding="utf-8")))
 except Exception as exc:raise ExecutionAuthorizationError("authorized job contract differs") from exc
 if job["evidence_classification"]!="external_candidate":raise ExecutionAuthorizationError("authorized job is not external candidate")
 limits=exact(a["limits"],{"maximum_optimizer_steps","microbatch_size","gradient_accumulation_steps","compute_device"},"authorized limits")
 if limits!=compute["execution"]:raise ExecutionAuthorizationError("authorized limits differ")
 permissions=exact(a["permissions"],{"permit_optimizer_steps","permit_checkpoint_writes","permit_blind_prediction_submission","permit_target_access"},"execution permissions")
 if permissions!={"permit_optimizer_steps":True,"permit_checkpoint_writes":True,"permit_blind_prediction_submission":True,"permit_target_access":False}:raise ExecutionAuthorizationError("execution permissions differ")
 authority=exact(a["authority"],{"network_access_permitted","hardware_dispatch_permitted","deployment_approved","physical_execution_authorized"},"execution authority")
 if any(authority.values()) or job["authority"]!=authority:raise ExecutionAuthorizationError("execution physical authority differs")
 exact(s,{"schema","algorithm","key_id","key_owner","public_key_base64","signature_base64","signed_authorization_sha256","production_trusted"},"authorization signature")
 if s["schema"]!="worldmodel.external-execution-authorization-signature.v1" or s["algorithm"]!="Ed25519" or s["key_owner"]!=a["campaign_owner"] or not s["key_id"] or s["signed_authorization_sha256"]!=sha(authorization_path) or s["production_trusted"] is not False:raise ExecutionAuthorizationError("authorization signer differs")
 try:Ed25519PublicKey.from_public_bytes(base64.b64decode(s["public_key_base64"],validate=True)).verify(base64.b64decode(s["signature_base64"],validate=True),authorization_path.read_bytes())
 except Exception as exc:raise ExecutionAuthorizationError("authorization signature invalid") from exc
 r={"schema":"worldmodel.external-signed-execution-authorization-receipt.v1","status":"external_execution_authorized_untrusted_owner_key","gate4_evidence_identity":GATE4_EVIDENCE,"compute_envelope_id":compute["compute_envelope_id"],"blind_reservation_receipt_id":blind["blind_reservation_receipt_id"],"authorization_id":a["authorization_id"],"campaign_owner":a["campaign_owner"],"independent_evaluation_owner":a["independent_evaluation_owner"],"job_sha256":jobref["sha256"],"job_bytes":jobref["bytes"],"limits":limits,"permissions":permissions,"signature_verified":True,"production_signer_trusted":False,"execution_handoff_ready":True,"optimizer_steps":0,"checkpoint_writes":0,"target_openings":0,"actual_external_training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};r["execution_authorization_receipt_id"]=hashlib.sha256(canonical(r)).hexdigest();return r
