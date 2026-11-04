from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Any
import numpy as np
from src.panda_push_analytic_prior import analytic_predict
from src.panda_push_hybrid_training import _write_npz
from src.variable_scene_reasoning_contract import canonical
GATE7_ID="7ac84b515c6d69792c1e5e7cee8349a5908efb4c22f988521c8e531f20308394"
class FeasibleRobustDecisionTrainingError(ValueError):pass
def load_json(path):
 value=json.loads(Path(path).read_text());
 if not isinstance(value,dict):raise FeasibleRobustDecisionTrainingError("JSON root differs")
 return value
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def valid(row):body=dict(row);identity=body.pop("evidence_identity",None);return identity==hashlib.sha256(canonical(body)).hexdigest()
def load_checkpoint(path:Path)->dict[str,np.ndarray]:
 with np.load(path,allow_pickle=False) as source:return {key:np.asarray(source[key]) for key in source.files}
def numpy_forward(checkpoint:dict[str,np.ndarray],x:np.ndarray)->np.ndarray:
 value=np.asarray(x,np.float64)
 for index in range(3):
  value=value@checkpoint[f"w{index}"].T+checkpoint[f"b{index}"]
  if index<2:value=value/(1.+np.exp(-value))
 return value
def member_step(kind:str,checkpoint:dict[str,np.ndarray],state:np.ndarray,action:np.ndarray,horizon_fraction:float,prior:dict,training_info:dict)->tuple[np.ndarray,np.ndarray,np.ndarray,np.ndarray]:
 state=np.asarray(state,np.float64);action=np.asarray(action,np.float64);fraction=np.full((*state.shape[:-1],1),horizon_fraction,np.float64);full=np.concatenate((state,action,fraction),axis=-1) if kind!="state_only" else np.concatenate((state,fraction),axis=-1);norm=prior["normalization"];mean=np.asarray(norm["input_mean"]);std=np.asarray(norm["input_std"]);normalized=np.concatenate(((np.concatenate((state,action),axis=-1)-mean)/std,fraction),axis=-1) if kind!="state_only" else np.concatenate(((state-mean[:13])/std[:13],fraction),axis=-1);out=numpy_forward(checkpoint,normalized);mu=out[...,:9];logvar=np.clip(out[...,9:18],-8.,4.);contact=1/(1+np.exp(-out[...,18]));residual_std=np.asarray(norm["residual_std"][:9]);residual_mean=np.asarray(norm["residual_mean"][:9])
 if kind in ("vector_gated_hybrid","scalar_gated_hybrid","ungated_hybrid"):
  base,_=analytic_predict(state,action,np.asarray(prior["parameters"]["diagonal_action_gain"]),np.asarray(prior["parameters"]["diagonal_velocity_retention"]),prior["time_step_seconds"]);residual=mu*residual_std+residual_mean
  if kind=="vector_gated_hybrid":gate=1/(1+np.exp(-out[...,19:28]))
  elif kind=="scalar_gated_hybrid":gate=np.repeat((1/(1+np.exp(-out[...,19:20]))),9,axis=-1)
  else:gate=np.ones_like(mu)
  dynamic=base[...,:9]+gate*residual
 else:dynamic=mu*np.asarray(training_info["direct_target_std"])+np.asarray(training_info["direct_target_mean"]);gate=np.ones_like(mu)
 next_state=np.concatenate((dynamic,state[...,9:12],(contact>=.5)[...,None]),axis=-1);return next_state,contact,np.exp(logvar),gate
def ensemble_rollout(kind:str,checkpoints:list[dict[str,np.ndarray]],initial:np.ndarray,actions:np.ndarray,prior:dict,training_info:dict,horizons:list[int])->dict[int,dict[str,np.ndarray]]:
 currents=[initial.copy() for _ in checkpoints];result={}
 for step in range(max(horizons)):
  predictions=[];contacts=[];aleatoric=[]
  for index,checkpoint in enumerate(checkpoints):
   currents[index],contact,variance,_=member_step(kind,checkpoint,currents[index],actions[:,step],(step+1)/20.,prior,training_info);predictions.append(currents[index].copy());contacts.append(contact);aleatoric.append(variance)
  if step+1 in horizons:
   stack=np.stack(predictions);dynamic=stack[...,:9];result[step+1]={"mean_state":np.mean(stack,axis=0),"dynamic_mean":np.mean(dynamic,axis=0),"contact_probability":np.mean(np.stack(contacts),axis=0),"epistemic_variance":np.var(dynamic,axis=0),"aleatoric_variance_normalized":np.mean(np.stack(aleatoric),axis=0)}
 return result
def _train_member(kind:str,seed:int,states:np.ndarray,actions:np.ndarray,prior:dict,direct_mean:np.ndarray,direct_std:np.ndarray,settings:dict)->tuple[dict[str,np.ndarray],dict]:
 try:import torch
 except ImportError as error:raise FeasibleRobustDecisionTrainingError("PyTorch unavailable") from error
 torch.set_num_threads(1);torch.use_deterministic_algorithms(True);torch.manual_seed(seed);model_spec_outputs={"vector_gated_hybrid":28,"scalar_gated_hybrid":20,"ungated_hybrid":19,"learned_only":19,"state_only":19};input_dimension=14 if kind=="state_only" else 17;model=torch.nn.Sequential(torch.nn.Linear(input_dimension,64),torch.nn.SiLU(),torch.nn.Linear(64,64),torch.nn.SiLU(),torch.nn.Linear(64,model_spec_outputs[kind]));optimizer=torch.optim.AdamW(model.parameters(),lr=settings["learning_rate"],weight_decay=settings["weight_decay"]);st=torch.tensor(states,dtype=torch.float32);at=torch.tensor(actions,dtype=torch.float32);input_mean=torch.tensor(prior["normalization"]["input_mean"],dtype=torch.float32);input_std=torch.tensor(prior["normalization"]["input_std"],dtype=torch.float32);residual_mean=torch.tensor(prior["normalization"]["residual_mean"][:9],dtype=torch.float32);residual_std=torch.tensor(prior["normalization"]["residual_std"][:9],dtype=torch.float32);direct_mean_t=torch.tensor(direct_mean,dtype=torch.float32);direct_std_t=torch.tensor(direct_std,dtype=torch.float32);gain=torch.tensor(prior["parameters"]["diagonal_action_gain"],dtype=torch.float32);retention=torch.tensor(prior["parameters"]["diagonal_velocity_retention"],dtype=torch.float32);generator=torch.Generator(device="cpu");generator.manual_seed(seed+1000003);weights={int(key):value for key,value in settings["horizon_weights"].items()};first_loss=None;runtime_steps=0;final_loss=None;final_gate_mean=1.;final_log_variance=0.
 for _ in range(settings["steps_per_member"]):
  episode=torch.randint(0,len(states),(settings["batch_windows"],),generator=generator);start=torch.randint(0,61,(settings["batch_windows"],),generator=generator);current=st[episode,start];dynamic_loss=torch.zeros((),dtype=torch.float32);contact_loss=torch.zeros((),dtype=torch.float32);gates=[];logvars=[]
  for rollout_step in range(20):
   action=at[episode,start+rollout_step];fraction=torch.full((len(current),1),(rollout_step+1)/20.,dtype=torch.float32);base_input=torch.cat((current,action),dim=1);normalized=torch.cat(((base_input-input_mean)/input_std,fraction),dim=1) if kind!="state_only" else torch.cat(((current-input_mean[:13])/input_std[:13],fraction),dim=1);out=model(normalized);mu=out[:,:9];logvar=torch.clamp(out[:,9:18],*settings["log_variance_bounds"]);contact_logit=out[:,18]
   if kind in ("vector_gated_hybrid","scalar_gated_hybrid","ungated_hybrid"):
    base=torch.empty((len(current),9),dtype=torch.float32);base[:,:3]=current[:,:3]+action*gain;base[:,3:6]=current[:,3:6]+prior["time_step_seconds"]*current[:,6:9];base[:,6:9]=current[:,6:9]*retention;residual=mu*residual_std+residual_mean
    if kind=="vector_gated_hybrid":gate=torch.sigmoid(out[:,19:28])
    elif kind=="scalar_gated_hybrid":gate=torch.sigmoid(out[:,19:20]).expand(-1,9)
    else:gate=torch.ones_like(mu)
    dynamic=base+gate*residual;gates.append(gate)
   else:dynamic=mu*direct_std_t+direct_mean_t
   current=torch.cat((dynamic,current[:,9:12],torch.sigmoid(contact_logit)[:,None]),dim=1);horizon=rollout_step+1
   if horizon in weights:
    truth=st[episode,start+horizon];error=(dynamic-truth[:,:9])/direct_std_t;weight=weights[horizon];dynamic_loss=dynamic_loss+weight*torch.mean(.5*(torch.exp(-logvar)*error.square()+logvar));contact_loss=contact_loss+weight*torch.nn.functional.binary_cross_entropy_with_logits(contact_logit,truth[:,12]);logvars.append(logvar)
  loss=dynamic_loss+settings["contact_loss_weight"]*contact_loss
  if kind in ("vector_gated_hybrid","scalar_gated_hybrid"):
   gate_stack=torch.stack(gates,dim=1);regular=settings["gate_regularization"];loss=loss+regular["mean_gate_weight"]*gate_stack.mean()+regular["temporal_variation_weight"]*torch.mean(torch.abs(gate_stack[:,1:]-gate_stack[:,:-1]))+regular["coordinate_sparsity_weight"]*torch.mean(gate_stack*(1-gate_stack))
  if first_loss is None:first_loss=float(loss.detach())
  optimizer.zero_grad(set_to_none=True)
  loss.backward()
  optimizer.step()
  runtime_steps+=1
  final_loss=float(loss.detach());final_gate_mean=float(torch.stack(gates).mean().detach()) if gates else 1.;final_log_variance=float(torch.stack(logvars).mean().detach())
 if runtime_steps!=settings["steps_per_member"]:raise FeasibleRobustDecisionTrainingError("runtime optimizer count differs")
 linear=[layer for layer in model if isinstance(layer,torch.nn.Linear)];arrays={}
 for index,layer in enumerate(linear):arrays[f"w{index}"]=layer.weight.detach().numpy().astype(np.float32);arrays[f"b{index}"]=layer.bias.detach().numpy().astype(np.float32)
 return arrays,{"first_minibatch_total_loss":first_loss,"final_minibatch_total_loss":final_loss,"optimizer_steps_completed":runtime_steps,"final_minibatch_gate_mean":final_gate_mean,"final_minibatch_mean_log_variance":final_log_variance}
def train_and_calibrate(gate8_path:Path,gate7_path:Path,prereg_path:Path,typed_path:Path,prior_path:Path,train_path:Path,dataset_path:Path,output_dir:Path,output_path:Path)->dict:
 gate8=load_json(gate8_path);gate7=load_json(gate7_path);prereg=load_json(prereg_path);typed=load_json(typed_path);prior=load_json(prior_path)
 if gate7.get("evidence_identity")!=GATE7_ID or gate7.get("status")!="pass" or not valid(gate7):raise FeasibleRobustDecisionTrainingError("Gate 7 differs")
 if gate8.get("status")!="pass" or gate8.get("gate7_evidence_identity")!=GATE7_ID or gate8.get("training_source_sha256")!=sha(Path(__file__)) or not valid(gate8):raise FeasibleRobustDecisionTrainingError("Gate 8 authorization differs")
 if prereg.get("preregistration_receipt_id")!=gate7.get("preregistration_receipt_id") or typed.get("typed_materialization_receipt_id")!=prereg.get("typed_materialization_receipt_id") or prior.get("analytic_prior_receipt_id")!=prereg.get("analytic_prior_receipt_id") or sha(train_path)!=typed["artifacts"]["train_transitions"]["sha256"]:raise FeasibleRobustDecisionTrainingError("training lineage differs")
 with np.load(train_path,allow_pickle=False) as train:flat_state=np.asarray(train["state"],np.float64);flat_action=np.asarray(train["action"],np.float64);flat_next=np.asarray(train["next_continuous_state"],np.float64);flat_contact=np.asarray(train["next_contact"],np.float64)
 state=flat_state.reshape(256,80,13);action=flat_action.reshape(256,80,3);next_state=flat_next.reshape(256,80,12);next_contact=flat_contact.reshape(256,80);states=np.empty((256,81,13),np.float64);states[:,:80]=state;states[:,80,:12]=next_state[:,79];states[:,80,12]=next_contact[:,79];direct_mean=flat_next[:,:9].mean(axis=0);direct_std=np.maximum(flat_next[:,:9].std(axis=0),1e-8);training_info={"direct_target_mean":direct_mean.tolist(),"direct_target_std":direct_std.tolist()};settings=prereg["training"];checkpoints={};losses={};output_dir.mkdir(parents=True,exist_ok=True)
 for kind,model in prereg["models"].items():
  checkpoints[kind]=[];losses[kind]=[]
  for member_index,seed in enumerate(model["member_seeds"]):
   arrays,metrics=_train_member(kind,seed,states,action,prior,direct_mean,direct_std,settings);artifact=_write_npz(output_dir/f"{kind}-member-{member_index}.npz",arrays,["w0","b0","w1","b1","w2","b2"]);checkpoints[kind].append(artifact);losses[kind].append(metrics)
 actual_steps=sum(row["optimizer_steps_completed"] for family in losses.values() for row in family)
 if actual_steps!=settings["total_optimizer_steps"]:raise FeasibleRobustDecisionTrainingError("aggregate optimizer count differs")
 finalized=all(sha(output_dir/item["path"])==item["sha256"] for family in checkpoints.values() for item in family)
 if not finalized:raise FeasibleRobustDecisionTrainingError("checkpoint finalization differs")
 with np.load(dataset_path,allow_pickle=False) as source:all_states=np.asarray(source["state"],np.float64);all_actions=np.asarray(source["action"],np.float64)
 calibration_ids=np.arange(256,320);horizons=prereg["prediction"]["horizons"];count_per=61;continuous=[];contact=[]
 for horizon in horizons:
  for episode in calibration_ids:continuous.append(all_states[episode,horizon:horizon+count_per,:12]);contact.append(all_states[episode,horizon:horizon+count_per,12].astype(np.uint8))
 commitment=hashlib.sha256(np.concatenate(continuous).astype("<f8").tobytes()+np.concatenate(contact).astype(np.uint8).tobytes()).hexdigest()
 if commitment!=prereg["protected_target_commitments"]["calibration"]:raise FeasibleRobustDecisionTrainingError("calibration commitment differs")
 vector_checkpoints=[load_checkpoint(output_dir/item["path"]) for item in checkpoints["vector_gated_hybrid"]];evaluation_std={str(h):np.maximum(states[:,h:h+count_per,:9].reshape(-1,9).std(axis=0),1e-6).tolist() for h in horizons};scores=[];radii=[]
 for episode in calibration_ids:
  initial=all_states[episode,:count_per];sequences=np.stack([all_actions[episode,index:index+20] for index in range(count_per)]);rollout=ensemble_rollout("vector_gated_hybrid",vector_checkpoints,initial,sequences,prior,training_info,horizons);episode_scores=[];episode_radii=[]
  for horizon in horizons:
   scale=np.asarray(evaluation_std[str(horizon)]);error=(rollout[horizon]["dynamic_mean"]-all_states[episode,horizon:horizon+count_per,:9])/scale;epistemic=rollout[horizon]["epistemic_variance"]/(scale*scale);aleatoric=rollout[horizon]["aleatoric_variance_normalized"];radius=np.sqrt(np.mean(epistemic+aleatoric,axis=1)+1e-12);episode_scores.extend((np.sqrt(np.mean(error*error,axis=1))/radius).tolist());episode_radii.extend(radius.tolist())
  scores.append(max(episode_scores));radii.append(max(episode_radii))
 coverage=prereg["calibration"]["nominal_trajectory_coverage"];rank=min(len(scores),math.ceil((len(scores)+1)*coverage));multiplier=float(np.sort(scores)[rank-1]);threshold=float(np.quantile(np.asarray(radii)*multiplier,.8,method="higher"));calibration={"episode_count":64,"finite_sample_rank":rank,"conformal_multiplier":multiplier,"abstention_radius_threshold":threshold,"empirical_episode_coverage":float(np.mean(np.asarray(scores)<=multiplier)),"score_sha256":hashlib.sha256(np.asarray(scores,dtype="<f8").tobytes()).hexdigest(),"radius_sha256":hashlib.sha256(np.asarray(radii,dtype="<f8").tobytes()).hexdigest(),"target_commitment":commitment}
 result={"schema":"worldmodel.round668.vector-gated-ensemble-training-calibration.v1","status":"verified_training_complete_calibration_opened_once","gate8_evidence_identity":gate8["evidence_identity"],"preregistration_receipt_id":prereg["preregistration_receipt_id"],"analytic_prior_receipt_id":prior["analytic_prior_receipt_id"],"checkpoints":checkpoints,"checkpoint_hashes_finalized_before_calibration":finalized,"training_losses":losses,"training":training_info,"evaluation_std_by_horizon":evaluation_std,"calibration":calibration,"model_family_count":5,"ensemble_member_count":15,"optimizer_steps_completed_runtime":actual_steps,"retry_count":0,"checkpoint_selection_performed":False,"calibration_targets_opened":True,"prediction_heldout_targets_opened":False,"stress_targets_opened":False,"model_selections_executed":False,"decision_outcomes_materialized":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["training_calibration_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();output_path.write_bytes(canonical(result));return result
__all__=["FeasibleRobustDecisionTrainingError","load_checkpoint","member_step","ensemble_rollout","train_and_calibrate"]
