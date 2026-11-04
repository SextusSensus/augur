from __future__ import annotations
import hashlib,json
from pathlib import Path
from src.variable_scene_reasoning_contract import canonical
GATE6_ID="fb4174e0aae1655b18499bcdedd52c310c37e043336683553833414b186b90c5"
class FeasibleRobustDecisionPreregistrationError(ValueError):pass
def load(path):
 value=json.loads(Path(path).read_text());
 if not isinstance(value,dict):raise FeasibleRobustDecisionPreregistrationError("JSON root differs")
 return value
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def valid(row):body=dict(row);identity=body.pop("evidence_identity",None);return identity==hashlib.sha256(canonical(body)).hexdigest()
def parameters(input_dimension,hidden,output_dimension):dims=[input_dimension,*hidden,output_dimension];return sum(dims[i]*dims[i+1]+dims[i+1] for i in range(len(dims)-1))
def compile_preregistration(gate6_path:Path,typed_path:Path,prior_path:Path,policy_path:Path,train_path:Path)->dict:
 gate6=load(gate6_path);typed=load(typed_path);prior=load(prior_path);policy=load(policy_path)
 if gate6.get("evidence_identity")!=GATE6_ID or gate6.get("status")!="pass" or not valid(gate6):raise FeasibleRobustDecisionPreregistrationError("Gate 6 differs")
 if typed.get("typed_materialization_receipt_id")!=policy.get("typed_materialization_receipt_id") or prior.get("analytic_prior_receipt_id")!=policy.get("analytic_prior_receipt_id") or sha(train_path)!=policy.get("train_artifact_sha256"):raise FeasibleRobustDecisionPreregistrationError("lineage differs")
 for name,model in policy["models"].items():
  if parameters(model["input_dimension"],model["hidden_dimensions"],model["output_dimension"])!=model["parameter_count_per_member"] or len(model["member_seeds"])!=policy["ensemble"]["member_count"]:raise FeasibleRobustDecisionPreregistrationError(name+" architecture differs")
 principal=[policy["models"][name]["parameter_count_per_member"] for name in ("vector_gated_hybrid","scalar_gated_hybrid","ungated_hybrid","learned_only")];difference=(max(principal)-min(principal))/min(principal)
 if difference>policy["parameter_budget"]["maximum_principal_member_parameter_difference_fraction"]:raise FeasibleRobustDecisionPreregistrationError("parameter fairness differs")
 training=policy["training"]
 if training["steps_per_member"]*training["member_count_total"]!=training["total_optimizer_steps"] or sum(len(model["member_seeds"]) for model in policy["models"].values())!=training["member_count_total"] or abs(sum(training["horizon_weights"].values())-1)>1e-12 or training["retry_count"]!=0:raise FeasibleRobustDecisionPreregistrationError("training budget differs")
 if policy["prediction"]["horizons"]!=typed["prediction_horizons"] or policy["decision"]["candidate_horizon"]!=80 or policy["decision"]["candidate_count"]!=16 or not policy["decision"]["selection_artifact_frozen_before_simulator_oracle"] or not policy["acceptance"]["all_criteria_required"]:raise FeasibleRobustDecisionPreregistrationError("evaluation boundary differs")
 result={"schema":"worldmodel.round668.vector-gated-ensemble-preregistration.v1","status":"architecture_training_uncertainty_calibration_prediction_and_decision_acceptance_frozen","gate6_evidence_identity":GATE6_ID,"experiment_policy_sha256":sha(policy_path),"typed_materialization_receipt_id":typed["typed_materialization_receipt_id"],"analytic_prior_receipt_id":prior["analytic_prior_receipt_id"],"ensemble":policy["ensemble"],"models":policy["models"],"parameter_budget":policy["parameter_budget"],"training":training,"baselines":policy["baselines"],"prediction":policy["prediction"],"calibration":policy["calibration"],"abstention":policy["abstention"],"decision":policy["decision"],"acceptance":policy["acceptance"],"protected_target_commitments":typed["protected_target_commitments"],"decision_input_commitment":typed["decision_input_commitment"],"calibration_targets_opened":False,"prediction_heldout_targets_opened":False,"stress_targets_opened":False,"model_selections_executed":False,"decision_outcomes_materialized":False,"neural_training_executed":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["preregistration_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
__all__=["FeasibleRobustDecisionPreregistrationError","compile_preregistration"]
