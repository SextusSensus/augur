"""HIL-only candidate execution authorization and post-choice outcome custody verification."""
from __future__ import annotations
import base64,hashlib,json,math,re
from pathlib import Path
from typing import Any
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from .variable_scene_reasoning_contract import canonical
HEX=re.compile(r"^[0-9a-f]{64}$")
REQUEST_FIELDS={"schema","request_id","hil_branch_qualification_receipt_id","protected_role_commitment_id","candidate_schedule_sha256","scene_count","candidate_count","horizon_steps","outcome_count","outcome_custodian_id","repository_outcomes_visible","authority"}
RELEASE_FIELDS={"schema","custodian_id","key_id","execution_authorization_receipt_id","outcome_artifact_sha256","frozen_choices_receipt_id","choices_frozen_before_release","outcome_count","released_at_utc","signature_base64"}
def _receipt(row,key):body=dict(row);stored=body.pop(key,None);return stored==hashlib.sha256(canonical(body)).hexdigest()
def authorize(qualification:dict[str,Any],roles:dict[str,Any],request:dict[str,Any],contract:dict[str,Any])->dict[str,Any]:
 failures=[]
 if qualification.get("status")!="hil_branch_execution_qualified" or not qualification.get("hil_branch_execution_eligible") or not qualification.get("external_authenticity_proven"):failures.append("qualified_external_hil_branch_absent")
 if not _receipt(qualification,"hil_branch_qualification_receipt_id"):failures.append("hil_qualification_receipt_invalid")
 if not _receipt(roles,"protected_role_commitment_id") or not roles.get("protected_roles_assigned") or roles.get("outcomes_opened") or roles.get("input_receipt_count")!=contract["scene_count"]:failures.append("protected_role_commitment_invalid_or_opened")
 if not isinstance(request,dict) or set(request)!=REQUEST_FIELDS or request.get("schema")!=contract["execution_request_schema"]:failures.append("execution_request_schema_or_fields_differ")
 if request.get("hil_branch_qualification_receipt_id")!=qualification.get("hil_branch_qualification_receipt_id") or request.get("protected_role_commitment_id")!=roles.get("protected_role_commitment_id"):failures.append("execution_lineage_mismatch")
 for key in ("scene_count","candidate_count","horizon_steps","outcome_count"):
  if request.get(key)!=contract[key]:failures.append("execution_population_differs");break
 if not HEX.fullmatch(str(request.get("candidate_schedule_sha256",""))) or request.get("candidate_schedule_sha256")!=qualification.get("candidate_schedule_sha256"):failures.append("candidate_schedule_commitment_mismatch")
 expected={"hil_only":True,"real_robot_execution":False,"hardware_dispatch_approved":False,"deployment_approved":False,"physical_execution_authorized":False}
 if request.get("authority")!=expected or request.get("repository_outcomes_visible") is not False:failures.append("execution_authority_or_custody_boundary_differs")
 authorized=not failures;result={"schema":"worldmodel.round670.hil-candidate-execution-authorization.v1","round":670,"gate":8,"status":"hil_candidate_execution_authorized" if authorized else "rejected","request_id":request.get("request_id"),"hil_branch_qualification_receipt_id":request.get("hil_branch_qualification_receipt_id"),"protected_role_commitment_id":request.get("protected_role_commitment_id"),"candidate_schedule_sha256":request.get("candidate_schedule_sha256"),"outcome_custodian_id":request.get("outcome_custodian_id"),"outcome_count":contract["outcome_count"],"hil_candidate_execution_authorized":authorized,"repository_outcomes_visible":False,"model_choices_frozen":False,"outcomes_released":False,"real_robot_execution_authorized":False,"failure_reasons":sorted(set(failures)),"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["hil_candidate_execution_authorization_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
def release_payload(release):body=dict(release);body.pop("signature_base64",None);return canonical(body)
def verify_release(authorization:dict[str,Any],roles:dict[str,Any],release:dict[str,Any],outcome_path:Path,registry:dict[str,Any],contract:dict[str,Any])->dict[str,Any]:
 failures=[];key=next((x for x in registry.get("keys",[]) if x.get("custodian_id")==release.get("custodian_id") and x.get("key_id")==release.get("key_id")),None)
 if not _receipt(authorization,"hil_candidate_execution_authorization_receipt_id") or not authorization.get("hil_candidate_execution_authorized"):failures.append("execution_authorization_invalid")
 if not isinstance(release,dict) or set(release)!=RELEASE_FIELDS or release.get("schema")!=contract["outcome_release_schema"]:failures.append("release_schema_or_fields_differ")
 signature_valid=False
 if key is None:failures.append("custodian_key_unregistered")
 elif not key.get("active"):failures.append("custodian_key_inactive")
 else:
  try:Ed25519PublicKey.from_public_bytes(base64.b64decode(key["public_key_raw_base64"],validate=True)).verify(base64.b64decode(release.get("signature_base64",""),validate=True),release_payload(release));signature_valid=True
  except (ValueError,InvalidSignature):failures.append("custodian_signature_invalid")
 if release.get("execution_authorization_receipt_id")!=authorization.get("hil_candidate_execution_authorization_receipt_id") or not HEX.fullmatch(str(release.get("frozen_choices_receipt_id",""))) or release.get("choices_frozen_before_release") is not True:failures.append("authorization_or_frozen_choice_lineage_mismatch")
 artifact_sha=hashlib.sha256(outcome_path.read_bytes()).hexdigest() if outcome_path.is_file() else None
 if release.get("outcome_artifact_sha256")!=artifact_sha or release.get("outcome_count")!=contract["outcome_count"]:failures.append("outcome_artifact_commitment_or_count_mismatch")
 expected_scenes=set(sum(roles.get("roles",{}).values(),[]));seen=set();valid_rows=0
 if artifact_sha is not None:
  for line in outcome_path.read_text().splitlines():
   try:row=json.loads(line)
   except json.JSONDecodeError:failures.append("outcome_row_invalid");break
   fields={"schema","scene_receipt","candidate_index","terminal_state","goal_distance","success","constraint_violation","reset_receipt","execution_sequence","source_mode","real_robot_execution"}
   if set(row)!=fields or row.get("schema")!=contract["outcome_row_schema"] or row.get("scene_receipt") not in expected_scenes or not isinstance(row.get("candidate_index"),int) or isinstance(row.get("candidate_index"),bool) or row["candidate_index"] not in range(contract["candidate_count"]) or not isinstance(row.get("terminal_state"),list) or len(row["terminal_state"])!=13 or any(isinstance(x,bool) or not isinstance(x,(int,float)) or not math.isfinite(x) for x in row["terminal_state"]) or isinstance(row.get("goal_distance"),bool) or not isinstance(row.get("goal_distance"),(int,float)) or not math.isfinite(row["goal_distance"]) or row["goal_distance"]<0 or not isinstance(row.get("success"),bool) or not isinstance(row.get("constraint_violation"),bool) or not HEX.fullmatch(str(row.get("reset_receipt",""))) or not isinstance(row.get("execution_sequence"),int) or isinstance(row.get("execution_sequence"),bool) or row["execution_sequence"]<0 or row.get("source_mode")!="hardware_in_the_loop" or row.get("real_robot_execution") is not False:failures.append("outcome_row_invalid");break
   pair=(row["scene_receipt"],row["candidate_index"])
   if pair in seen:failures.append("duplicate_candidate_outcome");break
   seen.add(pair);valid_rows+=1
 if valid_rows!=contract["outcome_count"] or {x[0] for x in seen}!=expected_scenes:failures.append("outcome_population_or_scene_coverage_differs")
 key_eligible=bool(key and key.get("protected_outcome_release_eligible"));eligible=not failures and signature_valid and key_eligible;status="protected_outcomes_verified" if eligible else ("cryptographically_valid_test_release_only" if not failures and signature_valid else "rejected")
 result={"schema":"worldmodel.round670.hil-candidate-outcome-release-verification.v1","round":670,"gate":8,"status":status,"execution_authorization_receipt_id":authorization.get("hil_candidate_execution_authorization_receipt_id"),"frozen_choices_receipt_id":release.get("frozen_choices_receipt_id"),"custodian_id":release.get("custodian_id"),"signature_valid":signature_valid,"custodian_key_eligible":key_eligible,"outcome_artifact_sha256":artifact_sha,"outcomes_validated":valid_rows,"protected_outcomes_verified":eligible,"protected_evaluation_authorized":eligible,"real_robot_outcomes_claimed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,"failure_reasons":sorted(set(failures))};result["outcome_release_verification_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
__all__=["authorize","release_payload","verify_release"]
