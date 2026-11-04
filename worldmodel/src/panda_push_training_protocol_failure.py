from __future__ import annotations
import ast,hashlib,json
from pathlib import Path
from typing import Any
from src.variable_scene_reasoning_contract import canonical
GATE6_ID="f521293fd89bb3994711b02b0fb2aeb0f2d89129d45435f015da78b8bac42d26";POLICY_SHA256="9d5880d179dd18049103c025e43cd79f9396e73f564223c8f89589175dd9a3ee"
class PandaPushTrainingProtocolFailureError(ValueError):pass
def _load(path:Path)->dict[str,Any]:
 try:value=json.loads(path.read_text(encoding="utf-8"))
 except (OSError,json.JSONDecodeError) as error:raise PandaPushTrainingProtocolFailureError("failure-audit JSON differs") from error
 if not isinstance(value,dict):raise PandaPushTrainingProtocolFailureError("failure-audit JSON root differs")
 return value
def _sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def _self_valid(value:dict[str,Any])->bool:
 unsigned=dict(value);stored=unsigned.pop("evidence_identity",None);return stored==hashlib.sha256(canonical(unsigned)).hexdigest()
def audit_panda_push_training_protocol_failure(gate6_path:Path,policy_path:Path,invalid_suite_path:Path,invalid_result_path:Path,model_dir:Path,corrected_source_path:Path)->dict[str,Any]:
 gate6=_load(gate6_path)
 if not(gate6.get("schema")=="worldmodel.round665.panda-push-hybrid-preregistration-evidence.v1" and gate6.get("status")=="pass" and gate6.get("evidence_identity")==GATE6_ID and _self_valid(gate6)):raise PandaPushTrainingProtocolFailureError("Gate 6 evidence differs")
 if _sha(policy_path)!=POLICY_SHA256:raise PandaPushTrainingProtocolFailureError("frozen failure policy differs")
 policy=_load(policy_path);invalid=policy["invalid_execution"];root=policy["root_cause"];contamination=policy["contamination"];correction=policy["correction"]
 if not(_sha(invalid_suite_path)==root["invalid_suite_reproduction_sha256"] and _sha(invalid_result_path)==invalid["result_sha256"] and _sha(corrected_source_path)==correction["corrected_trainer_source_sha256"]):raise PandaPushTrainingProtocolFailureError("incident artifact differs")
 for name in ("hybrid","learned_only","state_only"):
  key=name+"_checkpoint_sha256" if name!="hybrid" else "hybrid_checkpoint_sha256";path=model_dir/("hybrid_residual.npz" if name=="hybrid" else name+".npz")
  if _sha(path)!=invalid[key]:raise PandaPushTrainingProtocolFailureError("invalid checkpoint differs")
 if _sha(model_dir/"linear_residual.npz")!=invalid["linear_residual_sha256"]:raise PandaPushTrainingProtocolFailureError("linear artifact differs")
 tree=ast.parse(invalid_suite_path.read_text(encoding="utf-8"));function=tree.body[0]
 if not(isinstance(function,ast.FunctionDef) and len(function.body)==1 and isinstance(function.body[0],ast.If) and len(function.body[0].body)==4):raise PandaPushTrainingProtocolFailureError("invalid suite semantics differ")
 invalid_result=_load(invalid_result_path);unsigned=dict(invalid_result);receipt=unsigned.pop("training_calibration_receipt_id",None)
 if receipt!=hashlib.sha256(canonical(unsigned)).hexdigest() or invalid_result.get("calibration_targets_opened") is not True or invalid_result.get("heldout_targets_opened") is not False or invalid_result.get("stress_targets_opened") is not False:raise PandaPushTrainingProtocolFailureError("invalid result boundary differs")
 result={"schema":"worldmodel.round665.panda-push-training-protocol-failure-certificate.v1","status":"training_campaign_invalid_calibration_contaminated_round_stopped","gate6_evidence_identity":GATE6_ID,"policy_sha256":POLICY_SHA256,"invalid_trainer_source_sha256":invalid["trainer_source_sha256"],"invalid_result_sha256":invalid["result_sha256"],"invalid_result_receipt_id":receipt,"invalid_checkpoint_sha256":{key:value for key,value in invalid.items() if key.endswith("checkpoint_sha256")},"invalid_suite_reproduction_sha256":root["invalid_suite_reproduction_sha256"],"optimizer_operations_inside_first_minibatch_condition":True,"actual_optimizer_steps_per_model":root["actual_optimizer_steps_per_model"],"actual_total_optimizer_steps":root["actual_total_optimizer_steps"],"preregistered_total_optimizer_steps":root["preregistered_total_optimizer_steps"],"invalid_result_reported_total_optimizer_steps":root["reported_total_optimizer_steps_in_invalid_result"],"optimizer_step_claim_contradicted":True,"calibration_target_commitment":contamination["calibration_target_commitment"],"calibration_targets_opened":True,"calibration_role_contaminated":True,"heldout_targets_opened":False,"stress_targets_opened":False,"same_campaign_retry_authorized":False,"corrected_trainer_source_sha256":correction["corrected_trainer_source_sha256"],"corrected_training_executed":False,"requires_fresh_campaign":True,"gate7_passed":False,"round_continuation_authorized":False,"model_claim_authorized":False,"provider_packaging_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["training_protocol_failure_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
__all__=["PandaPushTrainingProtocolFailureError","audit_panda_push_training_protocol_failure"]
