from __future__ import annotations
import hashlib,json
from pathlib import Path
from typing import Any
import numpy as np
from src.variable_scene_reasoning_contract import canonical
GATE4_ID="28dd792dfc3a26bcf26efd99f00c97177ad38b6b2c073a275e06b8734b57dd58";POLICY_SHA256="ea45393e854f7041d29675cc2db24e940206305b7631528e8ca1c53b82855712"
class PandaPushAnalyticPriorError(ValueError):pass
def _load(path:Path)->dict[str,Any]:
 try:value=json.loads(path.read_text(encoding="utf-8"))
 except (OSError,json.JSONDecodeError) as error:raise PandaPushAnalyticPriorError("analytic-prior JSON differs") from error
 if not isinstance(value,dict):raise PandaPushAnalyticPriorError("analytic-prior JSON root differs")
 return value
def _sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def _self_valid(value:dict[str,Any])->bool:
 unsigned=dict(value);stored=unsigned.pop("evidence_identity",None);return stored==hashlib.sha256(canonical(unsigned)).hexdigest()
def analytic_predict(state:np.ndarray,action:np.ndarray,action_gain:np.ndarray,velocity_retention:np.ndarray,dt:float=0.05)->tuple[np.ndarray,np.ndarray]:
 state=np.asarray(state,np.float64);action=np.asarray(action,np.float64);prediction=np.empty(state.shape[:-1]+(12,),np.float64);prediction[...,0:3]=state[...,0:3]+action*action_gain;prediction[...,3:6]=state[...,3:6]+dt*state[...,6:9];prediction[...,6:9]=state[...,6:9]*velocity_retention;prediction[...,9:12]=state[...,9:12];return prediction,(state[...,12]>=0.5).astype(np.uint8)
def identify_panda_push_analytic_prior(gate4_path:Path,policy_path:Path,train_path:Path)->dict[str,Any]:
 gate4=_load(gate4_path)
 if not(gate4.get("schema")=="worldmodel.round665.panda-push-typed-transition-evidence.v1" and gate4.get("status")=="pass" and gate4.get("evidence_identity")==GATE4_ID and _self_valid(gate4)):raise PandaPushAnalyticPriorError("Gate 4 evidence differs")
 if _sha(policy_path)!=POLICY_SHA256:raise PandaPushAnalyticPriorError("frozen analytic-prior policy differs")
 policy=_load(policy_path)
 if not(policy.get("schema")=="worldmodel.round665.panda-push-analytic-prior-policy.v1" and policy.get("status")=="frozen-before-identification" and policy.get("gate4_evidence_identity")==GATE4_ID and _sha(train_path)==policy["training_artifact_sha256"]):raise PandaPushAnalyticPriorError("analytic-prior lineage differs")
 with np.load(train_path,allow_pickle=False) as train:state=np.asarray(train["state"],np.float64);action=np.asarray(train["action"],np.float64);target=np.asarray(train["next_continuous_state"],np.float64);contact=np.asarray(train["next_contact"],np.uint8);episode=np.asarray(train["episode_id"],np.int64)
 if not(state.shape==(12288,13) and action.shape==(12288,3) and target.shape==(12288,12) and contact.shape==(12288,) and len(np.unique(episode))==192):raise PandaPushAnalyticPriorError("training tensor differs")
 epsilon=policy["identification"]["epsilon"];delta=target[:,:3]-state[:,:3];gain=np.sum(action*delta,axis=0)/np.maximum(np.sum(action*action,axis=0),epsilon);gain=np.clip(gain,*policy["identification"]["action_gain_bounds"]);velocity=state[:,6:9];retention=np.sum(velocity*target[:,6:9],axis=0)/np.maximum(np.sum(velocity*velocity,axis=0),epsilon);retention=np.clip(retention,*policy["identification"]["velocity_retention_bounds"]);prediction,contact_prediction=analytic_predict(state,action,gain,retention,policy["time_step_seconds"]);residual=target-prediction;error=prediction-target
 floor=1e-8;model_input=np.concatenate((state,action),axis=1);normalization={"input_mean":model_input.mean(axis=0).tolist(),"input_std":np.maximum(model_input.std(axis=0),floor).tolist(),"residual_mean":residual.mean(axis=0).tolist(),"residual_std":np.maximum(residual.std(axis=0),floor).tolist(),"floor":floor}
 rmse=lambda value:float(np.sqrt(np.mean(np.square(value))))
 metrics={"continuous_rmse":rmse(error),"eef_position_rmse":rmse(error[:,0:3]),"cube_position_rmse":rmse(error[:,3:6]),"cube_velocity_rmse":rmse(error[:,6:9]),"goal_invariance_rmse":rmse(error[:,9:12]),"contact_accuracy":float(np.mean(contact_prediction==contact)),"residual_target_scale":rmse(residual)}
 result={"schema":"worldmodel.round665.panda-push-analytic-prior.v1","status":"train_only_analytic_prior_identified","gate4_evidence_identity":GATE4_ID,"policy_sha256":POLICY_SHA256,"training_artifact_sha256":policy["training_artifact_sha256"],"training_episode_count":192,"training_transition_count":12288,"time_step_seconds":policy["time_step_seconds"],"equations":policy["equations"],"parameters":{"diagonal_action_gain":gain.tolist(),"diagonal_velocity_retention":retention.tolist()},"normalization":normalization,"training_metrics":metrics,"parameter_count":6,"bias_terms":0,"cross_axis_terms":0,"protected_role_artifacts_read":[],"calibration_targets_opened":False,"heldout_targets_opened":False,"stress_targets_opened":False,"neural_training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["analytic_prior_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();return result
__all__=["PandaPushAnalyticPriorError","analytic_predict","identify_panda_push_analytic_prior"]
