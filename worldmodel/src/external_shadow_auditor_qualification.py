"""Cryptographic external-auditor qualification and unopened deterministic role tooling."""
from __future__ import annotations
import base64,hashlib,json
from pathlib import Path
from typing import Any
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from .variable_scene_reasoning_contract import canonical

APPROVAL_FIELDS={"schema","auditor_id","key_id","intake_receipt_id","submission_manifest_sha256","input_batches_sha256","outcome_commitment_sha256","approved_source_mode","robot_id","controller_id","qualification_status","checked_at_utc","signature_base64"}
def _hex(value):return isinstance(value,str) and len(value)==64 and all(c in "0123456789abcdef" for c in value)
def signed_payload(approval:dict[str,Any])->bytes:
 body=dict(approval);body.pop("signature_base64",None);return canonical(body)
def qualify(intake:dict[str,Any],manifest:dict[str,Any],approval:dict[str,Any],registry:dict[str,Any],contract:dict[str,Any])->dict[str,Any]:
 failures=[]
 if not isinstance(approval,dict) or set(approval)!=APPROVAL_FIELDS or approval.get("schema")!=contract["approval_schema"]:failures.append("approval_schema_or_fields_differ")
 key=next((row for row in registry.get("keys",[]) if row.get("auditor_id")==approval.get("auditor_id") and row.get("key_id")==approval.get("key_id")),None)
 if key is None:failures.append("auditor_key_not_registered")
 elif not key.get("active"):failures.append("auditor_key_inactive")
 signature_valid=False
 if key is not None:
  try:Ed25519PublicKey.from_public_bytes(base64.b64decode(key["public_key_raw_base64"],validate=True)).verify(base64.b64decode(approval.get("signature_base64",""),validate=True),signed_payload(approval));signature_valid=True
  except (ValueError,InvalidSignature):failures.append("auditor_signature_invalid")
 if intake.get("status")!="awaiting_external_auditor" or not intake.get("structurally_complete") or intake.get("external_authenticity_proven") or intake.get("protected_roles_assigned"):failures.append("intake_not_eligible_for_external_audit")
 if approval.get("intake_receipt_id")!=intake.get("external_trace_intake_receipt_id"):failures.append("intake_receipt_mismatch")
 manifest_sha=hashlib.sha256(canonical(manifest)).hexdigest()
 if approval.get("submission_manifest_sha256")!=manifest_sha:failures.append("manifest_commitment_mismatch")
 try:input_sha=manifest["artifacts"]["input_batches"]["sha256"];outcome_sha=manifest["outcome_commitment"]["sha256"]
 except (KeyError,TypeError):input_sha=outcome_sha=None
 if approval.get("input_batches_sha256")!=input_sha:failures.append("input_commitment_mismatch")
 if approval.get("outcome_commitment_sha256")!=outcome_sha or manifest.get("outcome_commitment",{}).get("opened") is not False or manifest.get("outcome_commitment",{}).get("repository_has_outcomes") is not False:failures.append("outcome_commitment_mismatch_or_opened")
 if approval.get("approved_source_mode")!=manifest.get("source_mode") or approval.get("approved_source_mode") not in contract["eligible_source_modes"]:failures.append("source_mode_mismatch")
 if approval.get("robot_id")!=manifest.get("robot",{}).get("robot_id") or approval.get("controller_id")!=manifest.get("robot",{}).get("controller_id"):failures.append("robot_or_controller_mismatch")
 if approval.get("qualification_status")!=contract["required_qualification_status"]:failures.append("auditor_did_not_approve")
 external_key_eligible=bool(key and key.get("external_evidence_eligible"));externally_qualified=not failures and signature_valid and external_key_eligible
 status="externally_qualified" if externally_qualified else ("cryptographically_valid_test_only" if not failures and signature_valid else "rejected")
 result={"schema":"worldmodel.round670.external-shadow-auditor-qualification.v1","round":670,"gate":7,"status":status,"auditor_id":approval.get("auditor_id"),"key_id":approval.get("key_id"),"signature_valid":signature_valid,"external_key_eligible":external_key_eligible,"intake_receipt_id":intake.get("external_trace_intake_receipt_id"),"submission_id":manifest.get("submission_id"),"submission_manifest_sha256":manifest_sha,"input_batches_sha256":input_sha,"outcome_commitment_sha256":outcome_sha,"outcomes_opened":False,"external_authenticity_proven":externally_qualified,"protected_roles_assigned":False,"failure_reasons":sorted(set(failures)),"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["external_auditor_qualification_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
def deterministic_role_assignment(qualification:dict[str,Any],input_receipts:list[str],contract:dict[str,Any])->dict[str,Any]:
 if qualification.get("status")!="externally_qualified" or not qualification.get("external_authenticity_proven") or qualification.get("outcomes_opened"):raise ValueError("external qualification does not authorize roles")
 counts=contract["role_counts"];total=sum(counts.values())
 if len(input_receipts)!=total or len(set(input_receipts))!=total or any(not _hex(x) for x in input_receipts):raise ValueError("input receipt population differs")
 submission=qualification["submission_id"];ordered=sorted(input_receipts,key=lambda receipt:hashlib.sha256(f"{submission}|{receipt}|round670-role-v1".encode()).digest());roles={};start=0
 for name,count in counts.items():roles[name]=ordered[start:start+count];start+=count
 result={"schema":"worldmodel.round670.external-shadow-protected-role-commitment.v1","round":670,"gate":7,"qualification_receipt_id":qualification["external_auditor_qualification_receipt_id"],"submission_id":submission,"role_counts":counts,"roles":roles,"input_receipt_count":total,"outcomes_opened":False,"model_inference_performed":False,"protected_roles_assigned":True,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["protected_role_commitment_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
__all__=["signed_payload","qualify","deterministic_role_assignment"]
