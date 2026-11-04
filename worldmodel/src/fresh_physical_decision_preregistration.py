from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Any
from src.variable_scene_reasoning_contract import canonical
GATE5_ID="b0d982e4b67aad3edc36750ae3c57f2b79837d980ee0a79ca63ad152314c4c7b"
POLICY_SHA256="b298f6bfdac61b867570bb30110f39e3ff399c56754063ee91982f15c17d73e7"
class FreshPhysicalDecisionPreregistrationError(ValueError):pass
def _load(path:Path)->dict[str,Any]:
 value=json.loads(path.read_text(encoding="utf-8"))
 if not isinstance(value,dict):raise FreshPhysicalDecisionPreregistrationError("preregistration JSON root differs")
 return value
def _sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def _self_valid(value:dict[str,Any])->bool:
 unsigned=dict(value);stored=unsigned.pop("evidence_identity",None);return stored==hashlib.sha256(canonical(unsigned)).hexdigest()
def _parameters(input_dimension:int,hidden:list[int],output_dimension:int)->int:
 dims=[input_dimension,*hidden,output_dimension];return sum(dims[i]*dims[i+1]+dims[i+1] for i in range(len(dims)-1))
def compile_fresh_physical_decision_preregistration(gate5_path:Path,typed_path:Path,prior_path:Path,policy_path:Path,train_path:Path)->dict[str,Any]:
 gate5=_load(gate5_path);typed=_load(typed_path);prior=_load(prior_path);policy=_load(policy_path)
 if not(gate5.get("schema")=="worldmodel.round667.fresh-physical-decision-analytic-prior-evidence.v1" and gate5.get("status")=="pass" and gate5.get("evidence_identity")==GATE5_ID and _self_valid(gate5)):raise FreshPhysicalDecisionPreregistrationError("Gate 5 evidence differs")
 if _sha(policy_path)!=POLICY_SHA256:raise FreshPhysicalDecisionPreregistrationError("frozen experiment policy differs")
 if not(typed.get("typed_materialization_receipt_id")==policy.get("typed_materialization_receipt_id") and prior.get("analytic_prior_receipt_id")==policy.get("analytic_prior_receipt_id") and _sha(train_path)==policy.get("train_artifact_sha256")):raise FreshPhysicalDecisionPreregistrationError("experiment lineage differs")
 for name,model in policy["models"].items():
  outputs=model["dynamic_outputs"]+model["contact_logit_outputs"]+model.get("gate_logit_outputs",0)
  if _parameters(model["input_dimension"],model["hidden_dimensions"],outputs)!=model["parameter_count"]:raise FreshPhysicalDecisionPreregistrationError(name+" parameter count differs")
 principal=[policy["models"][name]["parameter_count"] for name in ("bounded_gated_hybrid","ungated_hybrid","learned_only")]
 if (max(principal)-min(principal))/min(principal)>policy["parameter_budget"]["principal_conditioned_parameter_difference_maximum_fraction"]:raise FreshPhysicalDecisionPreregistrationError("parameter fairness differs")
 training=policy["training"]
 if training["steps_per_model"]*len(policy["models"])!=training["total_optimizer_steps"] or abs(sum(training["horizon_weights"].values())-1)>1e-12 or training["retry_count"]!=0:raise FreshPhysicalDecisionPreregistrationError("training budget differs")
 if not(policy["decision"]["selection_artifact_frozen_before_simulator_oracle"] and policy["acceptance"]["all_criteria_required"] and not policy["claim_boundary"]["decision_outcomes_materialized"]):raise FreshPhysicalDecisionPreregistrationError("decision boundary differs")
 result={"schema":"worldmodel.round667.fresh-physical-decision-preregistration.v1","status":"architecture_training_calibration_abstention_prediction_and_decision_acceptance_frozen","gate5_evidence_identity":GATE5_ID,"typed_materialization_receipt_id":typed["typed_materialization_receipt_id"],"analytic_prior_receipt_id":prior["analytic_prior_receipt_id"],"models":policy["models"],"parameter_budget":policy["parameter_budget"],"training":training,"baselines":policy["baselines"],"prediction":policy["prediction"],"calibration":policy["calibration"],"abstention":policy["abstention"],"decision":policy["decision"],"acceptance":policy["acceptance"],"protected_target_commitments":typed["protected_target_commitments"],"decision_input_commitment":typed["decision_input_commitment"],"calibration_targets_opened":False,"prediction_heldout_targets_opened":False,"stress_targets_opened":False,"model_selections_executed":False,"decision_outcomes_materialized":False,"neural_training_executed":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["preregistration_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
__all__=["FreshPhysicalDecisionPreregistrationError","compile_fresh_physical_decision_preregistration"]
