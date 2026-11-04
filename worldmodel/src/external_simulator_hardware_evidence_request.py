from __future__ import annotations
import base64,hashlib,json,math
from datetime import datetime
from pathlib import Path
from typing import Any
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

GATE7_EVIDENCE="cba51756a44aee166f88b50518b1737375f0d3da2617917cd2c2d3527d216dac"
SIM_ARTIFACTS=["configuration","input_state_action","prediction","observed_rollout","metrics","execution_log"]
HARDWARE_ARTIFACTS=["robot_identity","adapter_manifest","sensor_calibration","safety_supervisor","emergency_stop_test","input_state_action","prediction","observed_telemetry","incident_log"]
PRECONDITIONS={"independent_learned_quality_evaluation_passed":False,"simulator_execution_requires_separate_authorization":True,"hardware_requires_learned_quality_pass":True,"hardware_requires_safety_approval":True}
AUTHORITY={"request_only":True,"simulator_execution_authorized":False,"hardware_dispatch_permitted":False,"deployment_approved":False,"actuation_authorized":False,"physical_execution_authorized":False}
class EvidenceRequestError(ValueError):pass
def canonical(v:Any)->bytes:return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def exact(v:Any,fields:set[str],label:str)->dict[str,Any]:
 if not isinstance(v,dict) or set(v)!=fields:raise EvidenceRequestError(label+" fields differ")
 return v
def timestamp(v:Any)->None:
 if not isinstance(v,str) or not v.endswith("Z"):raise EvidenceRequestError("request time differs")
 try:datetime.fromisoformat(v[:-1]+"+00:00")
 except ValueError as exc:raise EvidenceRequestError("request time differs") from exc
def self_evidence(path:Path)->dict[str,Any]:
 value=json.loads(path.read_text(encoding="utf-8"));identity=value.get("evidence_identity");unsigned=dict(value);unsigned.pop("evidence_identity",None)
 if value.get("schema")!="worldmodel.round643.external-independent-evaluation-request-evidence.v1" or value.get("gate")!=7 or value.get("status")!="pass" or value.get("checks_passed")!=16 or value.get("checks_total")!=16 or value.get("actual_external_evaluation_performed") is not False or identity!=hashlib.sha256(canonical(unsigned)).hexdigest() or identity!=GATE7_EVIDENCE:raise EvidenceRequestError("Gate 7 evidence differs")
 return value
def compile_evidence_request(gate7_path:Path,request_path:Path,signature_path:Path)->dict[str,Any]:
 gate7=self_evidence(gate7_path);request=json.loads(request_path.read_text(encoding="utf-8"));signature=json.loads(signature_path.read_text(encoding="utf-8"))
 exact(request,{"schema","gate7_evidence_identity","evaluation_request_receipt_id","request_id","requested_at_utc","campaign_owner","evaluator_owner","simulation_operator","hardware_operator","safety_approver","evidence_tracks","preconditions","authority"},"evidence request")
 if request["schema"]!="worldmodel.external-simulator-hardware-evidence-request.v1" or request["gate7_evidence_identity"]!=GATE7_EVIDENCE or request["evaluation_request_receipt_id"]!=gate7["evaluation_request_receipt_id"]:raise EvidenceRequestError("evidence request lineage differs")
 for field in ("request_id","campaign_owner","evaluator_owner","simulation_operator","hardware_operator","safety_approver"):
  if not isinstance(request[field],str) or not request[field]:raise EvidenceRequestError("evidence request identity differs")
 timestamp(request["requested_at_utc"])
 if request["campaign_owner"]==request["evaluator_owner"] or request["hardware_operator"]==request["evaluator_owner"] or request["safety_approver"] in {request["campaign_owner"],request["evaluator_owner"],request["hardware_operator"]}:raise EvidenceRequestError("authority roles are not separated")
 tracks=exact(request["evidence_tracks"],{"simulation","hardware"},"evidence tracks");simulation=exact(tracks["simulation"],{"simulator_name","simulator_version","scenario_ids","deterministic_seeds","timestep_seconds","required_artifacts"},"simulation track");hardware=exact(tracks["hardware"],{"robot_asset_ids","minimum_trials_per_scenario","required_artifacts"},"hardware track")
 if not simulation["simulator_name"] or not simulation["simulator_version"] or not simulation["scenario_ids"] or simulation["scenario_ids"]!=sorted(set(simulation["scenario_ids"])) or not simulation["deterministic_seeds"] or simulation["deterministic_seeds"]!=sorted(set(simulation["deterministic_seeds"])) or any(isinstance(v,bool) or not isinstance(v,int) or v<0 for v in simulation["deterministic_seeds"]):raise EvidenceRequestError("simulation declaration differs")
 dt=simulation["timestep_seconds"]
 if isinstance(dt,bool) or not isinstance(dt,(int,float)) or not math.isfinite(dt) or not 0<dt<=0.1 or simulation["required_artifacts"]!=SIM_ARTIFACTS:raise EvidenceRequestError("simulation evidence contract differs")
 if not hardware["robot_asset_ids"] or hardware["robot_asset_ids"]!=sorted(set(hardware["robot_asset_ids"])) or isinstance(hardware["minimum_trials_per_scenario"],bool) or not isinstance(hardware["minimum_trials_per_scenario"],int) or hardware["minimum_trials_per_scenario"]<1 or hardware["required_artifacts"]!=HARDWARE_ARTIFACTS:raise EvidenceRequestError("hardware evidence contract differs")
 if request["preconditions"]!=PRECONDITIONS or request["authority"]!=AUTHORITY:raise EvidenceRequestError("preconditions or authority differ")
 exact(signature,{"schema","algorithm","key_id","key_owner","public_key_base64","signature_base64","signed_request_sha256","production_trusted"},"evidence request signature")
 if signature["schema"]!="worldmodel.external-simulator-hardware-evidence-request-signature.v1" or signature["algorithm"]!="Ed25519" or not signature["key_id"] or signature["key_owner"]!=request["campaign_owner"] or signature["signed_request_sha256"]!=hashlib.sha256(request_path.read_bytes()).hexdigest() or signature["production_trusted"] is not False:raise EvidenceRequestError("evidence request signer differs")
 try:Ed25519PublicKey.from_public_bytes(base64.b64decode(signature["public_key_base64"],validate=True)).verify(base64.b64decode(signature["signature_base64"],validate=True),request_path.read_bytes())
 except Exception as exc:raise EvidenceRequestError("evidence request signature invalid") from exc
 out={"schema":"worldmodel.external-simulator-hardware-evidence-request-receipt.v1","status":"simulator_hardware_evidence_requested_untrusted_requester_key","gate7_evidence_identity":GATE7_EVIDENCE,"evaluation_request_receipt_id":request["evaluation_request_receipt_id"],"request_id":request["request_id"],"roles":{"campaign_owner":request["campaign_owner"],"evaluator_owner":request["evaluator_owner"],"simulation_operator":request["simulation_operator"],"hardware_operator":request["hardware_operator"],"safety_approver":request["safety_approver"]},"evidence_tracks":tracks,"preconditions":PRECONDITIONS,"authority":AUTHORITY,"signature_verified":True,"production_signer_trusted":False,"simulator_runs_performed":0,"hardware_trials_performed":0,"learned_quality_evaluation_passed":False,"safety_approval_received":False,"hardware_eligible":False,"deployment_approved":False,"physical_execution_authorized":False};out["evidence_request_receipt_id"]=hashlib.sha256(canonical(out)).hexdigest();return out
