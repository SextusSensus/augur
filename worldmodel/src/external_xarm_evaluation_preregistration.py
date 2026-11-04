from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Any
from src.typed_token_dynamics import typed_token_dynamics_manifest
from src.variable_scene_reasoning_contract import canonical

GATE4_EVIDENCE="e102c9090241e2c0f5c5887989a41bfb8f52b9bcfb21a226223688dae2ba225a"
GATE4_RECEIPT="79f71442c9a23545780c2f6b695ab1b04b5ea59a96b49be92af74d259807934e"
SOURCE_EVIDENCE="1ad8442fa4dc966b8b95e3df20a15b31039e8842aa99b4edae39656116292aa6"
ADAPTATION_EVIDENCE="b9d87b25e9c801bfee9e676d6fb9e0c414456756222857cad8bbdd301d2b5dd8"
POLICY_SHA256="f180ed2b2534ce811dc273c9377135dac090b8f74095d8e19eb2c602b744c561"
class ExternalXarmEvaluationPreregistrationError(ValueError):pass
def _load(path:Path)->dict[str,Any]:
 try:value=json.loads(path.read_text(encoding="utf-8"))
 except (OSError,json.JSONDecodeError) as error:raise ExternalXarmEvaluationPreregistrationError("preregistration JSON differs") from error
 if not isinstance(value,dict):raise ExternalXarmEvaluationPreregistrationError("preregistration JSON root differs")
 return value
def _verify(path:Path,schema:str,key:str,expected:str):
 value=_load(path);unsigned=dict(value);stored=unsigned.pop(key,None)
 if value.get("schema")!=schema or stored!=expected or stored!=hashlib.sha256(canonical(unsigned)).hexdigest():raise ExternalXarmEvaluationPreregistrationError("predecessor evidence differs")
 return value
def compile_external_xarm_evaluation_preregistration(gate4_evidence_path:Path,tensor_certificate_path:Path,source_evidence_path:Path,adaptation_evidence_path:Path,policy_path:Path,architecture_source_path:Path,bundle_root:Path,checkpoint_root:Path)->dict[str,Any]:
 gate4=_verify(gate4_evidence_path,"worldmodel.round663.external-xarm-typed-transition-tensorization-evidence.v1","evidence_identity",GATE4_EVIDENCE)
 tensors=_verify(tensor_certificate_path,"worldmodel.round663.xarm-typed-transition-tensorization-certificate.v1","xarm_typed_transition_tensorization_receipt_id",GATE4_RECEIPT)
 source=_verify(source_evidence_path,"worldmodel.round661.cross-embodiment-source-training-zero-shot-evidence.v1","evidence_identity",SOURCE_EVIDENCE)
 adaptation=_verify(adaptation_evidence_path,"worldmodel.round661.cross-embodiment-target-adaptation-evidence.v1","evidence_identity",ADAPTATION_EVIDENCE)
 if gate4["xarm_typed_transition_tensorization_receipt_id"]!=tensors["xarm_typed_transition_tensorization_receipt_id"]:raise ExternalXarmEvaluationPreregistrationError("tensor lineage differs")
 if hashlib.sha256(policy_path.read_bytes()).hexdigest()!=POLICY_SHA256:raise ExternalXarmEvaluationPreregistrationError("frozen evaluation policy differs")
 policy=_load(policy_path);architecture_hash=hashlib.sha256(architecture_source_path.read_bytes()).hexdigest()
 if not (policy.get("schema")=="worldmodel.round663.xarm-cross-embodiment-evaluation-policy.v1" and policy.get("gate4_evidence_identity")==gate4["evidence_identity"] and policy.get("xarm_tensorization_receipt_id")==tensors["xarm_typed_transition_tensorization_receipt_id"] and policy["architecture"]["source_sha256"]==architecture_hash and policy["round661_lineage"]["source_training_evidence_identity"]==source["evidence_identity"] and policy["round661_lineage"]["target_adaptation_evidence_identity"]==adaptation["evidence_identity"]):raise ExternalXarmEvaluationPreregistrationError("evaluation policy lineage differs")
 manifest=typed_token_dynamics_manifest()
 for key,value in manifest.items():
  if policy["architecture"].get(key)!=value:raise ExternalXarmEvaluationPreregistrationError("architecture manifest differs")
 if max(manifest["conditioned_trainable_parameters"],manifest["state_only_trainable_parameters"])>policy["resource_bounds"]["maximum_trainable_parameters_per_model"]:raise ExternalXarmEvaluationPreregistrationError("parameter bound differs")
 artifacts=tensors["descriptor_artifacts"]+[row for rows in tensors["role_artifacts"].values() for row in rows]
 for row in artifacts:
  path=bundle_root/row["file"]
  if not path.is_file() or path.stat().st_size!=row["bytes"] or hashlib.sha256(path.read_bytes()).hexdigest()!=row["sha256"]:raise ExternalXarmEvaluationPreregistrationError("tensor artifact differs")
 for name in ("zero_shot_baseline_checkpoint","primary_transfer_checkpoint"):
  row=policy["round661_lineage"][name];path=checkpoint_root/row["file"]
  if not path.is_file() or path.stat().st_size!=row["bytes"] or hashlib.sha256(path.read_bytes()).hexdigest()!=row["sha256"]:raise ExternalXarmEvaluationPreregistrationError("checkpoint artifact differs")
 if source.get("source_conditioned_checkpoint_sha256")!=policy["round661_lineage"]["zero_shot_baseline_checkpoint"]["sha256"] or adaptation.get("checkpoint_sha256",{}).get("adapted_shared")!=policy["round661_lineage"]["primary_transfer_checkpoint"]["sha256"]:raise ExternalXarmEvaluationPreregistrationError("checkpoint evidence lineage differs")
 forbidden=set(policy["forbidden_outputs"])
 if any((bundle_root/name).exists() or (checkpoint_root/name).exists() for name in forbidden):raise ExternalXarmEvaluationPreregistrationError("target metric or model exists before preregistration")
 target=policy["conditional_target_training"];steps=math.ceil(tensors["role_row_counts"]["target_train"]/target["optimizer"]["batch_size"])*target["optimizer"]["epochs"]
 if not (steps==target["optimizer_steps_per_model"]==408 and target["maximum_total_optimizer_steps"]==target["maximum_models"]*steps==1224==policy["resource_bounds"]["maximum_total_new_optimizer_steps"]):raise ExternalXarmEvaluationPreregistrationError("optimizer accounting differs")
 calibration=policy["zero_shot_calibration"];conformal=calibration["whole_episode_conformal"];rank=math.ceil((calibration["episode_count"]+1)*(1-conformal["miscoverage_alpha"]))
 if rank!=conformal["order_statistic_rank"] or rank>calibration["episode_count"]:raise ExternalXarmEvaluationPreregistrationError("conformal rank differs")
 if not (target["trigger"]=="if_and_only_if_zero_shot_acceptance_is_false" and target["retry_forbidden"] and target["architecture_changes_forbidden"] and policy["zero_shot_acceptance"]["failure_is_reported_not_hidden"] and policy["heldout_evaluation"]["negative_transfer"]["must_report"] and policy["heldout_evaluation"]["retuning_after_open_forbidden"]):raise ExternalXarmEvaluationPreregistrationError("failure governance differs")
 result={"schema":"worldmodel.round663.xarm-cross-embodiment-evaluation-preregistration-certificate.v1","status":"architecture_checkpoints_budgets_metrics_calibration_adaptation_and_failure_rules_frozen","gate4_evidence_identity":gate4["evidence_identity"],"xarm_tensorization_receipt_id":tensors["xarm_typed_transition_tensorization_receipt_id"],"round661_source_evidence_identity":source["evidence_identity"],"round661_adaptation_evidence_identity":adaptation["evidence_identity"],"policy_sha256":POLICY_SHA256,"architecture_source_sha256":architecture_hash,"architecture":policy["architecture"],"round661_lineage":policy["round661_lineage"],"normalization":policy["normalization"],"zero_shot_calibration":calibration,"baselines":policy["baselines"],"metrics":policy["metrics"],"zero_shot_acceptance":policy["zero_shot_acceptance"],"conditional_target_training":target,"heldout_evaluation":policy["heldout_evaluation"],"resource_bounds":policy["resource_bounds"],"claim_boundary":policy["claim_boundary"],"artifact_count_verified":len(artifacts),"checkpoint_count_verified":2,"target_optimizer_steps_per_model":steps,"maximum_total_new_optimizer_steps":target["maximum_total_optimizer_steps"],"conformal_order_statistic_rank":rank,"model_initialized":False,"calibration_targets_opened":False,"heldout_episode_targets_opened":False,"stress_targets_opened":False,"metrics_computed":False,"inference_executed":False,"training_executed":False,"retuning_performed":False,"visual_processing_performed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["xarm_evaluation_preregistration_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
__all__=["ExternalXarmEvaluationPreregistrationError","compile_external_xarm_evaluation_preregistration"]
