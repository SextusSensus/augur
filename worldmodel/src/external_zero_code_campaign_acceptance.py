from __future__ import annotations
import hashlib,json
from pathlib import Path,PurePosixPath
from typing import Any

OPERATIONS=["verify_campaign_readiness","verify_dataset_qualification","verify_compute_envelope","verify_blind_reservation","verify_execution_authorization","verify_run_checkpoint_intake","verify_independent_evaluation_request","verify_simulator_hardware_evidence_request","issue_fixture_only_acceptance_handoff"]
EXECUTION={"user_code_files_required":0,"user_callbacks_required":0,"network_access":False,"device_access":False,"training":False,"simulator_execution":False,"hardware_execution":False}
AUTHORITY={"fixture_only":True,"authentic_training_accepted":False,"external_evaluation_accepted":False,"hardware_evidence_accepted":False,"deployment_approved":False,"physical_execution_authorized":False}
STAGE_FIELDS={"gate","name","evidence_file","evidence_identity","identity_field","identity"}
class ZeroCodeJourneyError(ValueError):pass
def canonical(value:Any)->bytes:return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def load(path:Path)->dict[str,Any]:
 try:value=json.loads(path.read_text(encoding="utf-8"))
 except (OSError,json.JSONDecodeError) as exc:raise ZeroCodeJourneyError("journey input is unreadable") from exc
 if not isinstance(value,dict):raise ZeroCodeJourneyError("journey input root differs")
 return value
def compile_zero_code_journey(workflow_path:Path,evidence_root:Path)->dict[str,Any]:
 workflow=load(workflow_path)
 if set(workflow)!={"schema","workflow_id","stages","operations","execution","authority"} or workflow["schema"]!="worldmodel.external-zero-code-campaign-acceptance-journey.v1" or workflow["workflow_id"]!="round643-external-campaign-acceptance":raise ZeroCodeJourneyError("zero-code workflow differs")
 if workflow["operations"]!=OPERATIONS or workflow["execution"]!=EXECUTION or workflow["authority"]!=AUTHORITY:raise ZeroCodeJourneyError("zero-code operations, execution, or authority differ")
 stages=workflow["stages"]
 if not isinstance(stages,list) or len(stages)!=8 or [stage.get("gate") for stage in stages if isinstance(stage,dict)]!=list(range(1,9)):raise ZeroCodeJourneyError("zero-code stage order differs")
 root=evidence_root.resolve();verified=[]
 for stage in stages:
  if not isinstance(stage,dict) or set(stage)!=STAGE_FIELDS:raise ZeroCodeJourneyError("zero-code stage fields differ")
  filename=stage["evidence_file"]
  if not isinstance(filename,str) or not filename or PurePosixPath(filename).is_absolute() or ".." in PurePosixPath(filename).parts or "\\" in filename:raise ZeroCodeJourneyError("evidence path differs")
  path=(root/filename).resolve()
  if root!=path.parent or not path.is_file():raise ZeroCodeJourneyError("evidence path escapes root or is missing")
  evidence=load(path);identity=evidence.get("evidence_identity");unsigned=dict(evidence);unsigned.pop("evidence_identity",None)
  canonical_bytes=canonical(unsigned);valid_self_identities={hashlib.sha256(canonical_bytes).hexdigest(),hashlib.sha256(canonical_bytes+b"\n").hexdigest()}
  if identity not in valid_self_identities or identity!=stage["evidence_identity"] or evidence.get("status")!="pass" or evidence.get("checks_passed")!=16 or evidence.get("checks_total")!=16:raise ZeroCodeJourneyError("stage evidence differs")
  if stage["gate"]!=1 and evidence.get("gate")!=stage["gate"]:raise ZeroCodeJourneyError("stage gate differs")
  if evidence.get(stage["identity_field"])!=stage["identity"] or not isinstance(stage["identity"],str) or len(stage["identity"])!=64:raise ZeroCodeJourneyError("stage receipt identity differs")
  verified.append({"gate":stage["gate"],"name":stage["name"],"evidence_identity":identity,"identity_field":stage["identity_field"],"identity":stage["identity"]})
 out={"schema":"worldmodel.external-zero-code-campaign-acceptance-receipt.v1","status":"zero_code_external_campaign_journey_verified_fixture_only","workflow_id":workflow["workflow_id"],"stages_verified":verified,"stage_count":8,"operation_count":9,"user_code_files_required":0,"user_callbacks_required":0,"repository_training_executed":False,"simulator_runs_performed":0,"hardware_trials_performed":0,"authentic_training_accepted":False,"external_evaluation_accepted":False,"hardware_evidence_accepted":False,"deployment_approved":False,"physical_execution_authorized":False,"remaining_external_evidence_required":True};out["zero_code_journey_receipt_id"]=hashlib.sha256(canonical(out)).hexdigest();return out
