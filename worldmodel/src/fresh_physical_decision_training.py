from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Any
import numpy as np
from src.panda_push_analytic_prior import analytic_predict
from src.panda_push_hybrid_training import _write_npz,mlp_forward
from src.panda_push_typed_transitions import _target_commitment
from src.variable_scene_reasoning_contract import canonical
GATE6_ID="312c31dd65f76611102874828d81169264f4c31966ba32f2c7578d13e7b34b50"
class FreshPhysicalDecisionTrainingError(ValueError):pass
def _load(path:Path)->dict[str,Any]:
 value=json.loads(path.read_text(encoding="utf-8"))
 if not isinstance(value,dict):raise FreshPhysicalDecisionTrainingError("training JSON root differs")
 return value
def _sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def _self_valid(value:dict[str,Any])->bool:
 unsigned=dict(value);stored=unsigned.pop("evidence_identity",None);return stored==hashlib.sha256(canonical(unsigned)).hexdigest()
def load_fresh_checkpoint(path:Path)->dict[str,np.ndarray]:
 with np.load(path,allow_pickle=False) as source:return {key:np.asarray(source[key]) for key in source.files}
def fresh_model_step(kind:str,checkpoint:dict[str,np.ndarray],state:np.ndarray,action:np.ndarray,prior:dict[str,Any],training:dict[str,Any])->tuple[np.ndarray,np.ndarray,np.ndarray]:
 state=np.asarray(state,np.float64);action=np.asarray(action,np.float64);norm=prior["normalization"];full=np.concatenate((state,action),axis=-1);mean=np.asarray(norm["input_mean"]);std=np.asarray(norm["input_std"]);x=(full-mean)/std if kind!="state_only" else (state-mean[:13])/std[:13];out=mlp_forward(checkpoint,x)
 if kind in ("bounded_gated_hybrid","ungated_hybrid"):
  base,_=analytic_predict(state,action,np.asarray(prior["parameters"]["diagonal_action_gain"]),np.asarray(prior["parameters"]["diagonal_velocity_retention"]),prior["time_step_seconds"]);residual=out[...,:9]*np.asarray(norm["residual_std"][:9])+np.asarray(norm["residual_mean"][:9]);gate=1/(1+np.exp(-out[...,10])) if kind=="bounded_gated_hybrid" else np.ones(out.shape[:-1]);dynamic=base[...,:9]+gate[...,None]*residual
 else:
  dynamic=out[...,:9]*np.asarray(training["direct_target_std"])+np.asarray(training["direct_target_mean"]);gate=np.ones(out.shape[:-1])
 contact_probability=1/(1+np.exp(-out[...,9]));next_state=np.concatenate((dynamic,state[...,9:12],(contact_probability>=.5)[...,None]),axis=-1);return next_state,contact_probability,gate
def _train_one(kind:str,seed:int,states:np.ndarray,actions:np.ndarray,prior:dict[str,Any],direct_mean:np.ndarray,direct_std:np.ndarray,settings:dict[str,Any])->tuple[dict[str,np.ndarray],dict[str,Any]]:
 try:import torch
 except ImportError as error:raise FreshPhysicalDecisionTrainingError("PyTorch unavailable") from error
 torch.set_num_threads(1);torch.use_deterministic_algorithms(True);torch.manual_seed(seed);output_dim=11 if kind=="bounded_gated_hybrid" else 10;input_dim=13 if kind=="state_only" else 16;model=torch.nn.Sequential(torch.nn.Linear(input_dim,64),torch.nn.ReLU(),torch.nn.Linear(64,64),torch.nn.ReLU(),torch.nn.Linear(64,output_dim));optimizer=torch.optim.Adam(model.parameters(),lr=settings["learning_rate"],weight_decay=settings["weight_decay"]);st=torch.tensor(states,dtype=torch.float32);at=torch.tensor(actions,dtype=torch.float32);input_mean=torch.tensor(prior["normalization"]["input_mean"],dtype=torch.float32);input_std=torch.tensor(prior["normalization"]["input_std"],dtype=torch.float32);residual_mean=torch.tensor(prior["normalization"]["residual_mean"][:9],dtype=torch.float32);residual_std=torch.tensor(prior["normalization"]["residual_std"][:9],dtype=torch.float32);direct_mean_t=torch.tensor(direct_mean,dtype=torch.float32);direct_std_t=torch.tensor(direct_std,dtype=torch.float32);gain=torch.tensor(prior["parameters"]["diagonal_action_gain"],dtype=torch.float32);retention=torch.tensor(prior["parameters"]["diagonal_velocity_retention"],dtype=torch.float32);generator=torch.Generator(device="cpu");generator.manual_seed(seed+1000003);horizon_weights={int(k):v for k,v in settings["horizon_weights"].items()};first=None;steps=0
 for _ in range(settings["steps_per_model"]):
  episode=torch.randint(0,len(states),(settings["batch_windows"],),generator=generator);start=torch.randint(0,55,(settings["batch_windows"],),generator=generator);current=st[episode,start];continuous_loss=torch.zeros((),dtype=torch.float32);contact_loss=torch.zeros((),dtype=torch.float32);gates=[]
  for rollout_step in range(10):
   action=at[episode,start+rollout_step];full=torch.cat((current,action),dim=1);x=(full-input_mean)/input_std if kind!="state_only" else (current-input_mean[:13])/input_std[:13];out=model(x)
   if kind in ("bounded_gated_hybrid","ungated_hybrid"):
    base=torch.empty((len(current),9),dtype=torch.float32);base[:,:3]=current[:,:3]+action*gain;base[:,3:6]=current[:,3:6]+prior["time_step_seconds"]*current[:,6:9];base[:,6:9]=current[:,6:9]*retention;residual=out[:,:9]*residual_std+residual_mean;gate=torch.sigmoid(out[:,10]) if kind=="bounded_gated_hybrid" else torch.ones(len(current));dynamic=base+gate[:,None]*residual;gates.append(gate)
   else:dynamic=out[:,:9]*direct_std_t+direct_mean_t
   contact_probability=torch.sigmoid(out[:,9]);current=torch.cat((dynamic,current[:,9:12],contact_probability[:,None]),dim=1)
   horizon=rollout_step+1
   if horizon in horizon_weights:
    truth=st[episode,start+horizon];target=(truth[:,:9]-direct_mean_t)/direct_std_t;prediction=(dynamic-direct_mean_t)/direct_std_t;weight=horizon_weights[horizon];continuous_loss=continuous_loss+weight*torch.mean((prediction-target)**2);contact_loss=contact_loss+weight*torch.nn.functional.binary_cross_entropy_with_logits(out[:,9],truth[:,12])
  loss=continuous_loss+settings["contact_loss_weight"]*contact_loss
  if kind=="bounded_gated_hybrid":
   gate_stack=torch.stack(gates,dim=1);regular=settings["gate_regularization"];loss=loss+regular["mean_gate_weight"]*torch.mean(gate_stack)+regular["temporal_variation_weight"]*torch.mean(torch.abs(gate_stack[:,1:]-gate_stack[:,:-1]))
  if first is None:
   first=float(loss.detach())
  optimizer.zero_grad(set_to_none=True)
  loss.backward()
  optimizer.step()
  steps+=1
 if steps!=settings["steps_per_model"]:raise FreshPhysicalDecisionTrainingError("runtime optimizer-step count differs")
 with torch.no_grad():final=float(loss.detach());gate_mean=float(torch.mean(torch.stack(gates,dim=1))) if gates else 1.0
 linear=[layer for layer in model if isinstance(layer,torch.nn.Linear)];arrays={}
 for index,layer in enumerate(linear):arrays[f"w{index}"]=layer.weight.detach().numpy().astype(np.float32);arrays[f"b{index}"]=layer.bias.detach().numpy().astype(np.float32)
 return arrays,{"first_minibatch_total_loss":first,"final_minibatch_total_loss":final,"optimizer_steps_completed":steps,"final_minibatch_gate_mean":gate_mean}
def _rollout(kind:str,checkpoint:dict[str,np.ndarray],initial:np.ndarray,actions:np.ndarray,prior:dict[str,Any],training:dict[str,Any],horizons:list[int])->dict[int,np.ndarray]:
 current=initial.copy();result={}
 for step in range(max(horizons)):
  current,_,_=fresh_model_step(kind,checkpoint,current,actions[:,step],prior,training)
  if step+1 in horizons:result[step+1]=current.copy()
 return result
def train_and_calibrate_fresh_physical_decision(gate7_path:Path,gate6_path:Path,prereg_path:Path,typed_path:Path,prior_path:Path,train_path:Path,dataset_path:Path,output_dir:Path,output_path:Path)->dict[str,Any]:
 gate7=_load(gate7_path);gate6=_load(gate6_path);prereg=_load(prereg_path);typed=_load(typed_path);prior=_load(prior_path)
 if not(gate6.get("schema")=="worldmodel.round667.fresh-physical-decision-preregistration-evidence.v1" and gate6.get("status")=="pass" and gate6.get("evidence_identity")==GATE6_ID and _self_valid(gate6)):raise FreshPhysicalDecisionTrainingError("Gate 6 evidence differs")
 if not(gate7.get("schema")=="worldmodel.round667.training-execution-authorization-evidence.v1" and gate7.get("status")=="pass" and gate7.get("gate6_evidence_identity")==GATE6_ID and gate7.get("training_source_sha256")==_sha(Path(__file__)) and _self_valid(gate7)):raise FreshPhysicalDecisionTrainingError("Gate 7 authorization differs")
 if prereg.get("preregistration_receipt_id")!=gate6.get("preregistration_receipt_id") or typed.get("typed_materialization_receipt_id")!=prereg.get("typed_materialization_receipt_id") or prior.get("analytic_prior_receipt_id")!=prereg.get("analytic_prior_receipt_id") or _sha(train_path)!=typed["artifacts"]["train_transitions"]["sha256"]:raise FreshPhysicalDecisionTrainingError("training lineage differs")
 with np.load(train_path,allow_pickle=False) as train:
  state=np.asarray(train["state"],np.float64).reshape(192,64,13);action=np.asarray(train["action"],np.float64).reshape(192,64,3);next_continuous=np.asarray(train["next_continuous_state"],np.float64).reshape(192,64,12);next_contact=np.asarray(train["next_contact"],np.float64).reshape(192,64)
 states=np.empty((192,65,13),np.float64);states[:,:64]=state;states[:,64,:12]=next_continuous[:,63];states[:,64,12]=next_contact[:,63];direct_mean=next_continuous[:,:,:9].reshape(-1,9).mean(axis=0);direct_std=np.maximum(next_continuous[:,:,:9].reshape(-1,9).std(axis=0),1e-8);settings=prereg["training"];checkpoints={};losses={}
 for kind in ("bounded_gated_hybrid","ungated_hybrid","learned_only","state_only"):
  arrays,metrics=_train_one(kind,prereg["models"][kind]["seed"],states,action,prior,direct_mean,direct_std,settings);checkpoints[kind]=_write_npz(output_dir/(kind+".npz"),arrays,["w0","b0","w1","b1","w2","b2"]);losses[kind]=metrics
 actual_steps=sum(x["optimizer_steps_completed"] for x in losses.values())
 if actual_steps!=settings["total_optimizer_steps"]:raise FreshPhysicalDecisionTrainingError("aggregate runtime optimizer-step count differs")
 full=(np.concatenate((state.reshape(-1,13),action.reshape(-1,3)),axis=1)-np.asarray(prior["normalization"]["input_mean"]))/np.asarray(prior["normalization"]["input_std"]);base,_=analytic_predict(state.reshape(-1,13),action.reshape(-1,3),np.asarray(prior["parameters"]["diagonal_action_gain"]),np.asarray(prior["parameters"]["diagonal_velocity_retention"]),prior["time_step_seconds"]);design=np.concatenate((full,np.ones((len(full),1))),axis=1);ridge=1e-6;coefficient=np.linalg.solve(design.T@design+ridge*np.eye(design.shape[1]),design.T@(next_continuous[:,:,:9].reshape(-1,9)-base[:,:9]));linear=_write_npz(output_dir/"linear_residual.npz",{"coefficient":coefficient.astype(np.float64)},["coefficient"])
 finalized=all(_sha(output_dir/x["path"])==x["sha256"] for x in checkpoints.values()) and _sha(output_dir/linear["path"])==linear["sha256"]
 if not finalized:raise FreshPhysicalDecisionTrainingError("checkpoint finalization differs")
 with np.load(dataset_path,allow_pickle=False) as source:all_states=np.asarray(source["state"],np.float64);all_actions=np.asarray(source["action"],np.float64)
 calibration_ids=np.arange(192,240,dtype=np.int64);horizons=prereg["prediction"]["horizons"]
 if _target_commitment(all_states,calibration_ids,horizons)!=prereg["protected_target_commitments"]["calibration"]:raise FreshPhysicalDecisionTrainingError("calibration commitment differs")
 training_info={"direct_target_mean":direct_mean.tolist(),"direct_target_std":direct_std.tolist()};checkpoint=load_fresh_checkpoint(output_dir/checkpoints["bounded_gated_hybrid"]["path"]);evaluation_std={str(h):np.maximum(states[:,h:h+55,:9].reshape(-1,9).std(axis=0),1e-6).tolist() for h in horizons};scores=[]
 for episode in calibration_ids:
  initial=all_states[episode,:55];sequences=np.stack([all_actions[episode,index:index+10] for index in range(55)]);pred=_rollout("bounded_gated_hybrid",checkpoint,initial,sequences,prior,training_info,horizons);values=[]
  for h in horizons:
   normalized=(pred[h][:,:9]-all_states[episode,h:h+55,:9])/np.asarray(evaluation_std[str(h)]);values.extend(np.sqrt(np.mean(normalized*normalized,axis=1)).tolist())
  scores.append(max(values))
 rank=min(len(scores),math.ceil((len(scores)+1)*prereg["calibration"]["coverage"]));radius=float(np.sort(scores)[rank-1]);calibration={"episode_count":48,"finite_sample_rank":rank,"radius":radius,"empirical_episode_coverage":float(np.mean(np.asarray(scores)<=radius)),"score_sha256":hashlib.sha256(np.asarray(scores,dtype="<f8").tobytes()).hexdigest(),"target_commitment":prereg["protected_target_commitments"]["calibration"]}
 result={"schema":"worldmodel.round667.fresh-physical-decision-training-calibration.v1","status":"verified_training_complete_calibration_opened_once","gate7_evidence_identity":gate7["evidence_identity"],"preregistration_receipt_id":prereg["preregistration_receipt_id"],"analytic_prior_receipt_id":prior["analytic_prior_receipt_id"],"checkpoints":checkpoints,"linear_residual_artifact":linear,"checkpoint_hashes_finalized_before_calibration":finalized,"training_losses":losses,"training":training_info,"evaluation_std_by_horizon":evaluation_std,"calibration":calibration,"models_trained":4,"optimizer_steps_completed_runtime":actual_steps,"retry_count":0,"checkpoint_selection_performed":False,"calibration_targets_opened":True,"prediction_heldout_targets_opened":False,"stress_targets_opened":False,"model_selections_executed":False,"decision_outcomes_materialized":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["training_calibration_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();output_path.write_bytes(canonical(result));return result
__all__=["FreshPhysicalDecisionTrainingError","load_fresh_checkpoint","fresh_model_step","train_and_calibrate_fresh_physical_decision"]
