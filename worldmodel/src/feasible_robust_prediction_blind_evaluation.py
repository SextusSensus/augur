from __future__ import annotations
import hashlib,json
from pathlib import Path
import numpy as np
from src.feasible_robust_decision_training import ensemble_rollout,load_checkpoint
from src.panda_push_analytic_prior import analytic_predict
from src.variable_scene_reasoning_contract import canonical
GATE11_ID="a04271396c466e725162220f9fcb802f4167fdbc5bf77ba54425ecdfbd5f0dab"
class FeasibleRobustPredictionBlindError(ValueError):pass
def load(path):
 value=json.loads(Path(path).read_text());
 if not isinstance(value,dict):raise FeasibleRobustPredictionBlindError("JSON root differs")
 return value
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def valid(row):body=dict(row);identity=body.pop("evidence_identity",None);return identity==hashlib.sha256(canonical(body)).hexdigest()
def balanced(truth,prediction):positive=truth==1;negative=~positive;tpr=float(np.mean(prediction[positive]==1)) if positive.any() else 1.;tnr=float(np.mean(prediction[negative]==0)) if negative.any() else 1.;return .5*(tpr+tnr)
def target_commitment(states,ids,horizons,count_per=61):
 continuous=[];contact=[]
 for horizon in horizons:
  for episode in ids:continuous.append(states[episode,horizon:horizon+count_per,:12]);contact.append(states[episode,horizon:horizon+count_per,12].astype(np.uint8))
 return hashlib.sha256(np.concatenate(continuous).astype("<f8").tobytes()+np.concatenate(contact).astype(np.uint8).tobytes()).hexdigest()
def evaluate(gate12_path:Path,gate11_path:Path,training_path:Path,prereg_path:Path,prior_path:Path,typed_path:Path,dataset_path:Path,models_dir:Path,output_path:Path)->dict:
 gate12=load(gate12_path);gate11=load(gate11_path);training=load(training_path);prereg=load(prereg_path);prior=load(prior_path);typed=load(typed_path)
 if gate11.get("evidence_identity")!=GATE11_ID or gate11.get("status")!="pass" or not valid(gate11):raise FeasibleRobustPredictionBlindError("Gate 11 differs")
 if gate12.get("status")!="pass" or gate12.get("gate11_evidence_identity")!=GATE11_ID or gate12.get("evaluation_source_sha256")!=sha(Path(__file__)) or not valid(gate12):raise FeasibleRobustPredictionBlindError("Gate 12 authorization differs")
 if training.get("training_calibration_receipt_id")!=gate12.get("training_calibration_receipt_id") or training.get("prediction_heldout_targets_opened") or training.get("stress_targets_opened") or training.get("decision_outcomes_materialized"):raise FeasibleRobustPredictionBlindError("blind lineage differs")
 checkpoints={family:[load_checkpoint(models_dir/item["path"]) for item in items] for family,items in training["checkpoints"].items()}
 for family,items in training["checkpoints"].items():
  for item in items:
   if sha(models_dir/item["path"])!=item["sha256"]:raise FeasibleRobustPredictionBlindError("checkpoint differs")
 with np.load(dataset_path,allow_pickle=False) as source:states=np.asarray(source["state"],np.float64);actions=np.asarray(source["action"],np.float64)
 roles={"prediction_heldout":np.arange(320,416),"stress":np.arange(512,576)};horizons=[1,5,10,20]
 for name,ids in roles.items():
  if target_commitment(states,ids,horizons)!=typed["protected_target_commitments"][name]:raise FeasibleRobustPredictionBlindError(name+" commitment differs")
 gain=np.asarray(prior["parameters"]["diagonal_action_gain"]);retention=np.asarray(prior["parameters"]["diagonal_velocity_retention"]);input_mean=np.asarray(prior["normalization"]["input_mean"]);input_std=np.asarray(prior["normalization"]["input_std"]);evaluation_std={int(key):np.asarray(value) for key,value in training["evaluation_std_by_horizon"].items()};direct_std=np.asarray(training["training"]["direct_target_std"])
 train_states=states[:256,:80].reshape(-1,13);train_actions=actions[:256].reshape(-1,3);train_targets=states[:256,1:,:9].reshape(-1,9);base,_=analytic_predict(train_states,train_actions,gain,retention,prior["time_step_seconds"]);design=np.concatenate(((np.concatenate((train_states,train_actions),axis=1)-input_mean)/input_std,np.ones((len(train_states),1))),axis=1);coefficient=np.linalg.solve(design.T@design+1e-6*np.eye(design.shape[1]),design.T@(train_targets-base[:,:9]))
 def analytic_step(state,action):continuous,contact=analytic_predict(state,action,gain,retention,prior["time_step_seconds"]);return np.concatenate((continuous,contact[...,None]),axis=-1)
 def linear_step(state,action):continuous,contact=analytic_predict(state,action,gain,retention,prior["time_step_seconds"]);x=np.concatenate(((np.concatenate((state,action),axis=1)-input_mean)/input_std,np.ones((len(state),1))),axis=1);continuous[:,:9]+=x@coefficient;return np.concatenate((continuous,contact[...,None]),axis=-1)
 def role_eval(ids):
  count_per=61;initial=np.concatenate([states[episode,:count_per] for episode in ids]);sequence=np.concatenate([np.stack([actions[episode,index:index+20] for index in range(count_per)]) for episode in ids]);truth={horizon:np.concatenate([states[episode,horizon:horizon+count_per] for episode in ids]) for horizon in horizons};predictions={};probabilities={};variances={}
  for family in ("vector_gated_hybrid","scalar_gated_hybrid","ungated_hybrid","learned_only","state_only"):
   rollout=ensemble_rollout(family,checkpoints[family],initial,sequence,prior,training["training"],horizons);predictions[family]={horizon:rollout[horizon]["mean_state"] for horizon in horizons};probabilities[family]={horizon:rollout[horizon]["contact_probability"] for horizon in horizons};variances[family]={horizon:rollout[horizon]["epistemic_variance"]+rollout[horizon]["aleatoric_variance_normalized"]*np.square(direct_std) for horizon in horizons}
  for name,step_function in (("analytic_prior",analytic_step),("persistence",lambda state,action:state.copy()),("train_only_linear_residual",linear_step)):
   current=initial.copy();predictions[name]={};probabilities[name]={}
   for step in range(20):
    current=step_function(current,sequence[:,step])
    if step+1 in horizons:predictions[name][step+1]=current.copy();probabilities[name][step+1]=current[:,12].copy()
  permuted=np.roll(sequence.reshape(len(ids),count_per,20,3),-1,axis=0).reshape(-1,20,3);rollout=ensemble_rollout("vector_gated_hybrid",checkpoints["vector_gated_hybrid"],initial,permuted,prior,training["training"],horizons);predictions["action_permutation"]={h:rollout[h]["mean_state"] for h in horizons};probabilities["action_permutation"]={h:rollout[h]["contact_probability"] for h in horizons}
  metrics={}
  for name,rows in predictions.items():
   metrics[name]={}
   for horizon,prediction in rows.items():
    normalized=(prediction[:,:9]-truth[horizon][:,:9])/evaluation_std[horizon];yt=truth[horizon][:,12].astype(np.uint8);prob=np.clip(probabilities[name][horizon],0,1);yp=(prob>=.5).astype(np.uint8);row={"normalized_rmse":float(np.sqrt(np.mean(normalized*normalized))),"contact_accuracy":float(np.mean(yt==yp)),"contact_balanced_accuracy":balanced(yt,yp),"contact_brier":float(np.mean(np.square(prob-yt)))}
    if name in variances:
     variance=np.maximum(variances[name][horizon]/np.square(evaluation_std[horizon]),1e-12);row["gaussian_nll_normalized"]=float(np.mean(.5*(np.square(normalized)/variance+np.log(variance))))
    metrics[name][str(horizon)]=row
  errors=[];radii=[];covered=[];multiplier=training["calibration"]["conformal_multiplier"]
  for index in range(len(ids)):
   sl=slice(index*count_per,(index+1)*count_per);episode_errors=[];episode_radii=[];episode_covered=[]
   for horizon in horizons:
    normalized=(predictions["vector_gated_hybrid"][horizon][sl,:9]-truth[horizon][sl,:9])/evaluation_std[horizon];error=np.sqrt(np.mean(normalized*normalized,axis=1));variance=variances["vector_gated_hybrid"][horizon][sl]/np.square(evaluation_std[horizon]);radius=multiplier*np.sqrt(np.mean(np.maximum(variance,0),axis=1)+1e-12);episode_errors.extend(error);episode_radii.extend(radius);episode_covered.extend(error<=radius)
   errors.append(float(max(episode_errors)));radii.append(float(max(episode_radii)));covered.append(bool(all(episode_covered)))
  error_array=np.asarray(errors);radius_array=np.asarray(radii);retained=radius_array<=training["calibration"]["abstention_radius_threshold"];retained_error=float(error_array[retained].mean()) if retained.any() else float("inf");rejected_error=float(error_array[~retained].mean()) if (~retained).any() else retained_error;order=np.argsort(radius_array,kind="stable");cumulative=np.cumsum(error_array[order])/np.arange(1,len(error_array)+1);aurc=float(np.mean(cumulative));random_aurc=float(np.mean(error_array))
  return {"episode_count":len(ids),"window_count":len(initial),"metrics":metrics,"uncertainty":{"trajectory_coverage":float(np.mean(covered)),"mean_episode_radius":float(radius_array.mean()),"episode_error_sha256":hashlib.sha256(error_array.astype("<f8").tobytes()).hexdigest(),"episode_radius_sha256":hashlib.sha256(radius_array.astype("<f8").tobytes()).hexdigest()},"abstention":{"retention_fraction":float(retained.mean()),"retained_mean_episode_error":retained_error,"rejected_mean_episode_error":rejected_error,"rejected_to_retained_error_ratio":float(rejected_error/retained_error) if retained_error>0 else 1.,"area_under_risk_coverage":aurc,"random_order_area_under_risk_coverage":random_aurc,"area_under_risk_coverage_ratio_vs_random":float(aurc/random_aurc)}}
 heldout=role_eval(roles["prediction_heldout"]);stress=role_eval(roles["stress"]);hm=heldout["metrics"];sm=stress["metrics"];a=prereg["acceptance"];ratio=lambda left,right:float(left/right);criteria={}
 for horizon in horizons:criteria[f"vector_vs_analytic_h{horizon}"]=ratio(hm["vector_gated_hybrid"][str(horizon)]["normalized_rmse"],hm["analytic_prior"][str(horizon)]["normalized_rmse"])<=a["vector_vs_analytic_rmse_ratio_max"][str(horizon)]
 criteria.update({"vector_vs_learned_h1":ratio(hm["vector_gated_hybrid"]["1"]["normalized_rmse"],hm["learned_only"]["1"]["normalized_rmse"])<=a["vector_vs_learned_only_rmse_ratio_max"]["1"],"vector_vs_learned_h20":ratio(hm["vector_gated_hybrid"]["20"]["normalized_rmse"],hm["learned_only"]["20"]["normalized_rmse"])<=a["vector_vs_learned_only_rmse_ratio_max"]["20"],"vector_vs_scalar_h1":ratio(hm["vector_gated_hybrid"]["1"]["normalized_rmse"],hm["scalar_gated_hybrid"]["1"]["normalized_rmse"])<=a["vector_vs_scalar_one_step_rmse_ratio_max"],"vector_vs_ungated_h1":ratio(hm["vector_gated_hybrid"]["1"]["normalized_rmse"],hm["ungated_hybrid"]["1"]["normalized_rmse"])<=a["vector_vs_ungated_one_step_rmse_ratio_max"],"stress_h1":ratio(sm["vector_gated_hybrid"]["1"]["normalized_rmse"],sm["analytic_prior"]["1"]["normalized_rmse"])<=a["vector_stress_vs_analytic_rmse_ratio_max"]["1"],"stress_h20":ratio(sm["vector_gated_hybrid"]["20"]["normalized_rmse"],sm["analytic_prior"]["20"]["normalized_rmse"])<=a["vector_stress_vs_analytic_rmse_ratio_max"]["20"],"action_dependence":ratio(hm["action_permutation"]["1"]["normalized_rmse"],hm["vector_gated_hybrid"]["1"]["normalized_rmse"])>=a["action_permuted_vs_true_vector_one_step_rmse_ratio_min"],"contact":hm["vector_gated_hybrid"]["1"]["contact_balanced_accuracy"]>=a["vector_contact_balanced_accuracy_min"],"heldout_coverage":a["prediction_heldout_trajectory_coverage_min"]<=heldout["uncertainty"]["trajectory_coverage"]<=a["prediction_heldout_trajectory_coverage_max"],"stress_coverage":stress["uncertainty"]["trajectory_coverage"]>=a["stress_trajectory_coverage_min"],"abstention_retention":heldout["abstention"]["retention_fraction"]>=a["prediction_heldout_retention_min"],"abstention_error_separation":heldout["abstention"]["rejected_to_retained_error_ratio"]>=a["rejected_to_retained_error_ratio_min"],"selective_risk_ordering":heldout["abstention"]["area_under_risk_coverage_ratio_vs_random"]<=a["area_under_risk_coverage_ratio_vs_random_max"]});accepted=all(criteria.values());result={"schema":"worldmodel.round668.robust-prediction-blind-evaluation.v1","status":"prediction_branch_accepted" if accepted else "prediction_branch_negative","gate12_evidence_identity":gate12["evidence_identity"],"training_calibration_receipt_id":training["training_calibration_receipt_id"],"roles":{"prediction_heldout":heldout,"stress":stress},"acceptance_criteria":criteria,"criteria_passed":sum(criteria.values()),"criteria_total":len(criteria),"accepted":accepted,"prediction_heldout_targets_opened":True,"stress_targets_opened":True,"decision_outcomes_materialized":False,"decision_outcomes_opened":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["prediction_evaluation_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();output_path.write_bytes(canonical(result));return result
__all__=["FeasibleRobustPredictionBlindError","evaluate"]
