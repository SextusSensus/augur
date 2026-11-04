from __future__ import annotations
import hashlib,json
from pathlib import Path
from typing import Any,Callable
import numpy as np
from src.fresh_physical_decision_training import fresh_model_step,load_fresh_checkpoint
from src.panda_push_analytic_prior import analytic_predict
from src.panda_push_typed_transitions import _target_commitment
from src.variable_scene_reasoning_contract import canonical
GATE10_ID="bbdc5298b638158438e0858c2fdbca2a46764491dbcbb7fb0d4113c4a722d9c2"
class FreshPhysicalPredictionBlindError(ValueError):pass
def _load(path:Path)->dict[str,Any]:
 value=json.loads(path.read_text(encoding="utf-8"))
 if not isinstance(value,dict):raise FreshPhysicalPredictionBlindError("prediction JSON root differs")
 return value
def _sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def _self_valid(value:dict[str,Any])->bool:
 unsigned=dict(value);stored=unsigned.pop("evidence_identity",None);return stored==hashlib.sha256(canonical(unsigned)).hexdigest()
def _balanced(truth:np.ndarray,prediction:np.ndarray)->float:
 positive=truth==1;negative=~positive;tpr=float(np.mean(prediction[positive]==1)) if positive.any() else 1.;tnr=float(np.mean(prediction[negative]==0)) if negative.any() else 1.;return .5*(tpr+tnr)
def evaluate_fresh_physical_prediction_blind(gate11_path:Path,gate10_path:Path,training_path:Path,prereg_path:Path,prior_path:Path,typed_path:Path,dataset_path:Path,models_dir:Path,output_path:Path)->dict[str,Any]:
 gate11=_load(gate11_path);gate10=_load(gate10_path);training=_load(training_path);prereg=_load(prereg_path);prior=_load(prior_path);typed=_load(typed_path)
 if not(gate10.get("schema")=="worldmodel.round667.preoutcome-selection-evidence.v1" and gate10.get("status")=="pass" and gate10.get("evidence_identity")==GATE10_ID and _self_valid(gate10)):raise FreshPhysicalPredictionBlindError("Gate 10 evidence differs")
 if not(gate11.get("schema")=="worldmodel.round667.prediction-blind-authorization-evidence.v1" and gate11.get("status")=="pass" and gate11.get("gate10_evidence_identity")==GATE10_ID and gate11.get("evaluation_source_sha256")==_sha(Path(__file__)) and _self_valid(gate11)):raise FreshPhysicalPredictionBlindError("Gate 11 authorization differs")
 if training.get("training_calibration_receipt_id")!="31830c129fe2965bb58069fa29d953ad6b42b01ca4acbfb2c6d00a93878ffe71" or gate10.get("selection_receipt_id")!="f56c6cc47deab603cf960c462a7f3ec3e8f003a2ff98bdc9aa2a417fc8669465" or training.get("prediction_heldout_targets_opened") or training.get("stress_targets_opened") or training.get("decision_outcomes_materialized"):raise FreshPhysicalPredictionBlindError("blind lineage differs")
 checkpoints={name:load_fresh_checkpoint(models_dir/row["path"]) for name,row in training["checkpoints"].items()}
 for name,row in training["checkpoints"].items():
  if _sha(models_dir/row["path"])!=row["sha256"]:raise FreshPhysicalPredictionBlindError(name+" checkpoint differs")
 with np.load(models_dir/training["linear_residual_artifact"]["path"],allow_pickle=False) as source:coefficient=np.asarray(source["coefficient"],np.float64)
 with np.load(dataset_path,allow_pickle=False) as source:states=np.asarray(source["state"],np.float64);actions=np.asarray(source["action"],np.float64)
 roles={"prediction_heldout":np.arange(240,304,dtype=np.int64),"stress":np.arange(368,400,dtype=np.int64)};horizons=[1,5,10]
 for name,ids in roles.items():
  if _target_commitment(states,ids,horizons)!=typed["protected_target_commitments"][name]:raise FreshPhysicalPredictionBlindError(name+" commitment differs")
 gain=np.asarray(prior["parameters"]["diagonal_action_gain"]);retention=np.asarray(prior["parameters"]["diagonal_velocity_retention"]);mean=np.asarray(prior["normalization"]["input_mean"]);std=np.asarray(prior["normalization"]["input_std"]);evaluation_std={int(k):np.asarray(v) for k,v in training["evaluation_std_by_horizon"].items()}
 def analytic_step(state,action):
  continuous,contact=analytic_predict(state,action,gain,retention,prior["time_step_seconds"]);return np.concatenate((continuous,contact[...,None]),axis=-1)
 def linear_step(state,action):
  continuous,contact=analytic_predict(state,action,gain,retention,prior["time_step_seconds"]);design=np.concatenate(((np.concatenate((state,action),axis=1)-mean)/std,np.ones((len(state),1))),axis=1);continuous[:,:9]+=design@coefficient;return np.concatenate((continuous,contact[...,None]),axis=-1)
 functions={name:(lambda state,action,kind=name:fresh_model_step(kind,checkpoints[kind],state,action,prior,training["training"])[0]) for name in ("bounded_gated_hybrid","ungated_hybrid","learned_only","state_only")};functions.update({"analytic_prior":analytic_step,"persistence":lambda state,action:state.copy(),"train_only_linear_residual":linear_step})
 def role_eval(ids):
  initial=np.concatenate([states[ep,:55] for ep in ids]);sequence=np.concatenate([np.stack([actions[ep,i:i+10] for i in range(55)]) for ep in ids]);truth={h:np.concatenate([states[ep,h:h+55] for ep in ids]) for h in horizons};predictions={}
  for name,fn in functions.items():
   current=initial.copy();predictions[name]={}
   for step in range(10):
    current=fn(current,sequence[:,step])
    if step+1 in horizons:predictions[name][step+1]=current.copy()
  perm=sequence.reshape(len(ids),55,10,3);perm=np.roll(perm,-1,axis=0).reshape(-1,10,3);current=initial.copy();predictions["action_permutation"]={}
  for step in range(10):
   current=functions["bounded_gated_hybrid"](current,perm[:,step])
   if step+1 in horizons:predictions["action_permutation"][step+1]=current.copy()
  metrics={}
  for name,rows in predictions.items():
   metrics[name]={}
   for h,pred in rows.items():
    normalized=(pred[:,:9]-truth[h][:,:9])/evaluation_std[h];yt=truth[h][:,12].astype(np.uint8);yp=pred[:,12].astype(np.uint8);metrics[name][str(h)]={"normalized_rmse":float(np.sqrt(np.mean(normalized*normalized))),"contact_accuracy":float(np.mean(yt==yp)),"contact_balanced_accuracy":_balanced(yt,yp)}
  gated=predictions["bounded_gated_hybrid"];analytic=predictions["analytic_prior"];errors=[];proxies=[]
  for index in range(len(ids)):
   sl=slice(index*55,(index+1)*55);ev=[];pv=[]
   for h in horizons:
    error=(gated[h][sl,:9]-truth[h][sl,:9])/evaluation_std[h];proxy=(gated[h][sl,:9]-analytic[h][sl,:9])/evaluation_std[h];ev.extend(np.sqrt(np.mean(error*error,axis=1)));pv.extend(np.sqrt(np.mean(proxy*proxy,axis=1)))
   errors.append(float(max(ev)));proxies.append(float(max(pv)))
  radius=training["calibration"]["radius"];retained=np.asarray(proxies)<=radius;error_array=np.asarray(errors);retained_error=float(error_array[retained].mean()) if retained.any() else float("inf");rejected_error=float(error_array[~retained].mean()) if (~retained).any() else retained_error
  return {"episode_count":len(ids),"window_count":len(initial),"metrics":metrics,"uncertainty":{"calibration_radius":radius,"empirical_episode_coverage":float(np.mean(error_array<=radius)),"episode_error_sha256":hashlib.sha256(error_array.astype("<f8").tobytes()).hexdigest(),"proxy_sha256":hashlib.sha256(np.asarray(proxies,dtype="<f8").tobytes()).hexdigest()},"abstention":{"retention_fraction":float(retained.mean()),"retained_mean_episode_error":retained_error,"rejected_mean_episode_error":rejected_error,"rejected_to_retained_error_ratio":float(rejected_error/retained_error) if retained_error>0 else 1.}}
 heldout=role_eval(roles["prediction_heldout"]);stress=role_eval(roles["stress"]);hm=heldout["metrics"];sm=stress["metrics"];a=prereg["acceptance"];ratio=lambda x,y:float(x/y);criteria={"gated_vs_analytic_h1":ratio(hm["bounded_gated_hybrid"]["1"]["normalized_rmse"],hm["analytic_prior"]["1"]["normalized_rmse"])<=a["gated_vs_analytic_rmse_ratio_max"]["1"],"gated_vs_analytic_h5":ratio(hm["bounded_gated_hybrid"]["5"]["normalized_rmse"],hm["analytic_prior"]["5"]["normalized_rmse"])<=a["gated_vs_analytic_rmse_ratio_max"]["5"],"gated_vs_analytic_h10":ratio(hm["bounded_gated_hybrid"]["10"]["normalized_rmse"],hm["analytic_prior"]["10"]["normalized_rmse"])<=a["gated_vs_analytic_rmse_ratio_max"]["10"],"gated_vs_learned_h1":ratio(hm["bounded_gated_hybrid"]["1"]["normalized_rmse"],hm["learned_only"]["1"]["normalized_rmse"])<=a["gated_vs_learned_only_rmse_ratio_max"]["1"],"gated_vs_learned_h10":ratio(hm["bounded_gated_hybrid"]["10"]["normalized_rmse"],hm["learned_only"]["10"]["normalized_rmse"])<=a["gated_vs_learned_only_rmse_ratio_max"]["10"],"gated_vs_ungated_h1":ratio(hm["bounded_gated_hybrid"]["1"]["normalized_rmse"],hm["ungated_hybrid"]["1"]["normalized_rmse"])<=a["gated_vs_ungated_one_step_rmse_ratio_max"],"action_dependence":ratio(hm["action_permutation"]["1"]["normalized_rmse"],hm["bounded_gated_hybrid"]["1"]["normalized_rmse"])>=a["action_permuted_vs_true_gated_one_step_rmse_ratio_min"],"contact":hm["bounded_gated_hybrid"]["1"]["contact_balanced_accuracy"]>=a["gated_contact_balanced_accuracy_min"],"stress":ratio(sm["bounded_gated_hybrid"]["1"]["normalized_rmse"],sm["analytic_prior"]["1"]["normalized_rmse"])<=a["stress_gated_vs_analytic_one_step_rmse_ratio_max"],"uncertainty_coverage":heldout["uncertainty"]["empirical_episode_coverage"]>=a["uncertainty_episode_coverage_min"],"abstention_retention":heldout["abstention"]["retention_fraction"]>=a["prediction_heldout_retention_min"],"abstention_error_separation":heldout["abstention"]["rejected_to_retained_error_ratio"]>=a["rejected_to_retained_error_ratio_min"]};accepted=all(criteria.values());result={"schema":"worldmodel.round667.fresh-physical-prediction-blind-evaluation.v1","status":"prediction_branch_accepted" if accepted else "prediction_branch_negative","gate11_evidence_identity":gate11["evidence_identity"],"training_calibration_receipt_id":training["training_calibration_receipt_id"],"roles":{"prediction_heldout":heldout,"stress":stress},"acceptance_criteria":criteria,"criteria_passed":sum(criteria.values()),"criteria_total":len(criteria),"accepted":accepted,"prediction_heldout_targets_opened":True,"stress_targets_opened":True,"decision_outcomes_materialized":False,"decision_outcomes_opened":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["prediction_evaluation_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();output_path.write_bytes(canonical(result));return result
__all__=["FreshPhysicalPredictionBlindError","evaluate_fresh_physical_prediction_blind"]
