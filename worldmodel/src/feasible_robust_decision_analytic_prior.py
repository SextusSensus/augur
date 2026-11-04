from __future__ import annotations
import hashlib,json
from pathlib import Path
import numpy as np
from src.panda_push_analytic_prior import analytic_predict
from src.variable_scene_reasoning_contract import canonical
GATE5_ID="d59d214cbfb1c3ddbd233f2eb898ecdc82b8796b6313475e3f510a62077277f8"
class FeasibleRobustDecisionAnalyticPriorError(ValueError):pass
def load(path):
 value=json.loads(Path(path).read_text());
 if not isinstance(value,dict):raise FeasibleRobustDecisionAnalyticPriorError("JSON root differs")
 return value
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def valid(row):body=dict(row);identity=body.pop("evidence_identity",None);return identity==hashlib.sha256(canonical(body)).hexdigest()
def identify(gate5_path:Path,policy_path:Path,train_path:Path)->dict:
 gate5=load(gate5_path);policy=load(policy_path)
 if gate5.get("evidence_identity")!=GATE5_ID or gate5.get("status")!="pass" or not valid(gate5):raise FeasibleRobustDecisionAnalyticPriorError("Gate 5 differs")
 if sha(train_path)!=policy.get("train_artifact_sha256"):raise FeasibleRobustDecisionAnalyticPriorError("train artifact differs")
 with np.load(train_path,allow_pickle=False) as train:state=np.asarray(train["state"],np.float64);action=np.asarray(train["action"],np.float64);target=np.asarray(train["next_continuous_state"],np.float64);contact=np.asarray(train["next_contact"],np.uint8)
 if state.shape!=(20480,13) or action.shape!=(20480,3):raise FeasibleRobustDecisionAnalyticPriorError("train shape differs")
 epsilon=policy["identification"]["epsilon"];delta=target[:,:3]-state[:,:3];gain=np.sum(action*delta,axis=0)/np.maximum(np.sum(action*action,axis=0),epsilon);gain=np.clip(gain,*policy["identification"]["action_gain_bounds"]);velocity=state[:,6:9];retention=np.sum(velocity*target[:,6:9],axis=0)/np.maximum(np.sum(velocity*velocity,axis=0),epsilon);retention=np.clip(retention,*policy["identification"]["velocity_retention_bounds"]);prediction,contact_prediction=analytic_predict(state,action,gain,retention,policy["time_step_seconds"]);residual=target-prediction;error=prediction-target;model_input=np.concatenate((state,action),axis=1);floor=policy["normalization"]["input_floor"];rmse=lambda values:float(np.sqrt(np.mean(np.square(values))));normalization={"input_mean":model_input.mean(axis=0).tolist(),"input_std":np.maximum(model_input.std(axis=0),floor).tolist(),"residual_mean":residual.mean(axis=0).tolist(),"residual_std":np.maximum(residual.std(axis=0),policy["normalization"]["residual_floor"]).tolist()}
 result={"schema":"worldmodel.round668.train-only-analytic-prior.v1","status":"train_only_analytic_prior_identified","gate5_evidence_identity":GATE5_ID,"typed_materialization_receipt_id":gate5["typed_materialization_receipt_id"],"train_artifact_sha256":policy["train_artifact_sha256"],"analytic_policy_sha256":sha(policy_path),"training_transition_count":len(state),"time_step_seconds":policy["time_step_seconds"],"equations":policy["equations"],"parameters":{"diagonal_action_gain":gain.tolist(),"diagonal_velocity_retention":retention.tolist()},"normalization":normalization,"training_metrics":{"continuous_rmse":rmse(error),"eef_position_rmse":rmse(error[:,:3]),"cube_position_rmse":rmse(error[:,3:6]),"cube_velocity_rmse":rmse(error[:,6:9]),"contact_accuracy":float(np.mean(contact_prediction==contact)),"residual_target_scale":rmse(residual)},"parameter_count":6,"protected_role_artifacts_read":[],"protected_targets_opened":False,"decision_outcomes_materialized":False,"neural_training_executed":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["analytic_prior_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
__all__=["FeasibleRobustDecisionAnalyticPriorError","identify"]
