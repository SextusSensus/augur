from __future__ import annotations
import hashlib,json
from pathlib import Path
from typing import Any
import numpy as np
from src.panda_push_analytic_prior import analytic_predict
from src.variable_scene_reasoning_contract import canonical
GATE4_ID="312932862ad31a056381acd47f4871be9a3703408fce7a0656f295eeb43a9c79"
POLICY_SHA256="366cefa37c9da8bd99787b54b84e504dbbc4f971499eb612f8d0b94efe69e09b"
class FreshPhysicalDecisionAnalyticPriorError(ValueError):pass
def _load(path:Path)->dict[str,Any]:
 value=json.loads(path.read_text(encoding="utf-8"))
 if not isinstance(value,dict):raise FreshPhysicalDecisionAnalyticPriorError("analytic JSON root differs")
 return value
def _sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def _self_valid(value:dict[str,Any])->bool:
 unsigned=dict(value);stored=unsigned.pop("evidence_identity",None);return stored==hashlib.sha256(canonical(unsigned)).hexdigest()
def identify_fresh_physical_decision_analytic_prior(gate4_path:Path,policy_path:Path,train_path:Path)->dict[str,Any]:
 gate4=_load(gate4_path);policy=_load(policy_path)
 if not(gate4.get("schema")=="worldmodel.round667.fresh-physical-decision-typed-materialization-evidence.v1" and gate4.get("status")=="pass" and gate4.get("evidence_identity")==GATE4_ID and _self_valid(gate4)):raise FreshPhysicalDecisionAnalyticPriorError("Gate 4 evidence differs")
 if _sha(policy_path)!=POLICY_SHA256:raise FreshPhysicalDecisionAnalyticPriorError("frozen analytic policy differs")
 if _sha(train_path)!=policy.get("train_artifact_sha256"):raise FreshPhysicalDecisionAnalyticPriorError("train artifact differs")
 with np.load(train_path,allow_pickle=False) as train:state=np.asarray(train["state"],np.float64);action=np.asarray(train["action"],np.float64);target=np.asarray(train["next_continuous_state"],np.float64);contact=np.asarray(train["next_contact"],np.uint8)
 if state.shape!=(12288,13) or action.shape!=(12288,3):raise FreshPhysicalDecisionAnalyticPriorError("train shape differs")
 epsilon=policy["identification"]["epsilon"];delta=target[:,:3]-state[:,:3];gain=np.sum(action*delta,axis=0)/np.maximum(np.sum(action*action,axis=0),epsilon);gain=np.clip(gain,*policy["identification"]["action_gain_bounds"]);velocity=state[:,6:9];retention=np.sum(velocity*target[:,6:9],axis=0)/np.maximum(np.sum(velocity*velocity,axis=0),epsilon);retention=np.clip(retention,*policy["identification"]["velocity_retention_bounds"]);prediction,contact_prediction=analytic_predict(state,action,gain,retention,policy["time_step_seconds"]);residual=target-prediction;error=prediction-target;model_input=np.concatenate((state,action),axis=1);floor=policy["normalization"]["input_floor"]
 rmse=lambda x:float(np.sqrt(np.mean(np.square(x))));normalization={"input_mean":model_input.mean(axis=0).tolist(),"input_std":np.maximum(model_input.std(axis=0),floor).tolist(),"residual_mean":residual.mean(axis=0).tolist(),"residual_std":np.maximum(residual.std(axis=0),policy["normalization"]["residual_floor"]).tolist()}
 result={"schema":"worldmodel.round667.fresh-physical-decision-analytic-prior.v1","status":"train_only_analytic_prior_identified","gate4_evidence_identity":GATE4_ID,"train_artifact_sha256":policy["train_artifact_sha256"],"training_transition_count":len(state),"time_step_seconds":policy["time_step_seconds"],"equations":policy["equations"],"parameters":{"diagonal_action_gain":gain.tolist(),"diagonal_velocity_retention":retention.tolist()},"normalization":normalization,"training_metrics":{"continuous_rmse":rmse(error),"eef_position_rmse":rmse(error[:,:3]),"cube_position_rmse":rmse(error[:,3:6]),"cube_velocity_rmse":rmse(error[:,6:9]),"contact_accuracy":float(np.mean(contact_prediction==contact)),"residual_target_scale":rmse(residual)},"parameter_count":6,"protected_role_artifacts_read":[],"protected_targets_opened":False,"decision_outcomes_materialized":False,"neural_training_executed":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["analytic_prior_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
__all__=["FreshPhysicalDecisionAnalyticPriorError","identify_fresh_physical_decision_analytic_prior"]
