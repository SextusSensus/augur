from __future__ import annotations
import hashlib,io,json,math,zipfile
from pathlib import Path
from typing import Any
import numpy as np
from src.panda_push_analytic_prior import analytic_predict
from src.panda_push_typed_transitions import _target_commitment
from src.variable_scene_reasoning_contract import canonical
GATE6_ID="f521293fd89bb3994711b02b0fb2aeb0f2d89129d45435f015da78b8bac42d26"
class PandaPushHybridTrainingError(ValueError):pass
def _load(path:Path)->dict[str,Any]:
 try:value=json.loads(path.read_text(encoding="utf-8"))
 except (OSError,json.JSONDecodeError) as error:raise PandaPushHybridTrainingError("training JSON differs") from error
 if not isinstance(value,dict):raise PandaPushHybridTrainingError("training JSON root differs")
 return value
def _sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def _self_valid(value:dict[str,Any])->bool:
 unsigned=dict(value);stored=unsigned.pop("evidence_identity",None);return stored==hashlib.sha256(canonical(unsigned)).hexdigest()
def _write_npz(path:Path,arrays:dict[str,np.ndarray],order:list[str])->dict[str,Any]:
 path.parent.mkdir(parents=True,exist_ok=True)
 with zipfile.ZipFile(path,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as archive:
  for key in order:
   stream=io.BytesIO();np.lib.format.write_array(stream,np.asarray(arrays[key]),allow_pickle=False);info=zipfile.ZipInfo(key+".npy",date_time=(1980,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o600<<16;archive.writestr(info,stream.getvalue(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
 return {"path":path.name,"bytes":path.stat().st_size,"sha256":_sha(path),"entries":order}
def load_checkpoint(path:Path)->dict[str,np.ndarray]:
 with np.load(path,allow_pickle=False) as source:return {key:np.asarray(source[key]) for key in source.files}
def mlp_forward(checkpoint:dict[str,np.ndarray],x:np.ndarray)->np.ndarray:
 value=np.asarray(x,np.float64)
 for layer in range(3):
  value=value@checkpoint[f"w{layer}"].astype(np.float64).T+checkpoint[f"b{layer}"].astype(np.float64)
  if layer<2:value=np.maximum(value,0.0)
 return value
def model_step(kind:str,checkpoint:dict[str,np.ndarray],state:np.ndarray,action:np.ndarray,prior:dict[str,Any],training:dict[str,Any])->tuple[np.ndarray,np.ndarray]:
 state=np.asarray(state,np.float64);action=np.asarray(action,np.float64);norm=prior["normalization"];full=np.concatenate((state,action),axis=-1);input_mean=np.asarray(norm["input_mean"]);input_std=np.asarray(norm["input_std"])
 x=(full-input_mean)/input_std if kind!="state_only" else (state-input_mean[:13])/input_std[:13];out=mlp_forward(checkpoint,x)
 if kind=="hybrid_residual":
  base,_=analytic_predict(state,action,np.asarray(prior["parameters"]["diagonal_action_gain"]),np.asarray(prior["parameters"]["diagonal_velocity_retention"]),prior["time_step_seconds"]);dynamic=base[...,:9]+out[...,:9]*np.asarray(norm["residual_std"][:9])+np.asarray(norm["residual_mean"][:9])
 else:dynamic=out[...,:9]*np.asarray(training["direct_target_std"])+np.asarray(training["direct_target_mean"])
 contact=(out[...,9]>=0).astype(np.float64);next_state=np.concatenate((dynamic,state[...,9:12],contact[...,None]),axis=-1);return next_state,out[...,9]
def _train_one(kind:str,seed:int,x:np.ndarray,y:np.ndarray,contact:np.ndarray,steps:int,batch_size:int,lr:float,weight_decay:float)->tuple[dict[str,np.ndarray],dict[str,float]]:
 try:import torch
 except ImportError as error:raise PandaPushHybridTrainingError("PyTorch unavailable") from error
 torch.set_num_threads(1);torch.use_deterministic_algorithms(True);torch.manual_seed(seed);input_dim=x.shape[1];model=torch.nn.Sequential(torch.nn.Linear(input_dim,64),torch.nn.ReLU(),torch.nn.Linear(64,64),torch.nn.ReLU(),torch.nn.Linear(64,10));optimizer=torch.optim.Adam(model.parameters(),lr=lr,weight_decay=weight_decay);xt=torch.tensor(x,dtype=torch.float32);yt=torch.tensor(y,dtype=torch.float32);ct=torch.tensor(contact,dtype=torch.float32);generator=torch.Generator(device="cpu");generator.manual_seed(seed+1000003);first=None
 for _ in range(steps):
  index=torch.randint(0,len(x),(batch_size,),generator=generator);output=model(xt[index]);continuous=torch.mean((output[:,:9]-yt[index])**2);binary=torch.nn.functional.binary_cross_entropy_with_logits(output[:,9],ct[index]);loss=continuous+0.25*binary
  if first is None:
   first=float(loss.detach())
  optimizer.zero_grad(set_to_none=True);loss.backward();optimizer.step()
 with torch.no_grad():
  output=model(xt);continuous=float(torch.mean((output[:,:9]-yt)**2));binary=float(torch.nn.functional.binary_cross_entropy_with_logits(output[:,9],ct));total=continuous+0.25*binary
 linear=[layer for layer in model if isinstance(layer,torch.nn.Linear)];arrays={}
 for index,layer in enumerate(linear):arrays[f"w{index}"]=layer.weight.detach().numpy().astype(np.float32);arrays[f"b{index}"]=layer.bias.detach().numpy().astype(np.float32)
 return arrays,{"first_minibatch_total_loss":first,"final_full_continuous_mse":continuous,"final_full_contact_bce":binary,"final_full_total_loss":total,"optimizer_steps_completed":steps}
def _rollout(kind:str,checkpoint:dict[str,np.ndarray],initial:np.ndarray,actions:np.ndarray,prior:dict[str,Any],training:dict[str,Any],horizons:list[int])->dict[int,np.ndarray]:
 state=initial.copy();result={}
 for step in range(max(horizons)):
  state,_=model_step(kind,checkpoint,state,actions[:,step],prior,training)
  if step+1 in horizons:result[step+1]=state.copy()
 return result
def train_and_calibrate_panda_push_hybrid(gate6_path:Path,prereg_path:Path,prior_path:Path,typed_manifest_path:Path,train_path:Path,dataset_path:Path,roles_path:Path,output_dir:Path,output_path:Path)->dict[str,Any]:
 gate6=_load(gate6_path)
 if not(gate6.get("schema")=="worldmodel.round665.panda-push-hybrid-preregistration-evidence.v1" and gate6.get("status")=="pass" and gate6.get("evidence_identity")==GATE6_ID and _self_valid(gate6)):raise PandaPushHybridTrainingError("Gate 6 evidence differs")
 prereg=_load(prereg_path);prior=_load(prior_path);typed=_load(typed_manifest_path);roles=_load(roles_path)
 if not(prereg.get("gate5_evidence_identity")==gate6["gate5_evidence_identity"] and prereg.get("hybrid_preregistration_receipt_id")==gate6["hybrid_preregistration_receipt_id"] and _sha(train_path)==typed["artifacts"]["train_transitions"]["sha256"]):raise PandaPushHybridTrainingError("training lineage differs")
 with np.load(train_path,allow_pickle=False) as train:state=np.asarray(train["state"],np.float64);action=np.asarray(train["action"],np.float64);target=np.asarray(train["next_continuous_state"],np.float64);contact=np.asarray(train["next_contact"],np.float64)
 gain=np.asarray(prior["parameters"]["diagonal_action_gain"]);ret=np.asarray(prior["parameters"]["diagonal_velocity_retention"]);base,_=analytic_predict(state,action,gain,ret,prior["time_step_seconds"]);norm=prior["normalization"];full=np.concatenate((state,action),axis=1);x=(full-np.asarray(norm["input_mean"]))/np.asarray(norm["input_std"]);residual=(target[:,:9]-base[:,:9]-np.asarray(norm["residual_mean"][:9]))/np.asarray(norm["residual_std"][:9]);direct_mean=target[:,:9].mean(axis=0);direct_std=np.maximum(target[:,:9].std(axis=0),1e-8);direct=(target[:,:9]-direct_mean)/direct_std
 settings=prereg["training"];checkpoints={};losses={}
 for kind,y,input_value in (("hybrid_residual",residual,x),("learned_only",direct,x),("state_only",direct,x[:,:13])):
  arrays,metrics=_train_one(kind,prereg["models"][kind]["seed"],input_value,y,contact,settings["steps_per_model"],settings["batch_size"],settings["learning_rate"],settings["weight_decay"]);checkpoints[kind]=_write_npz(output_dir/(kind+".npz"),arrays,["w0","b0","w1","b1","w2","b2"]);losses[kind]=metrics
 design=np.concatenate((x,np.ones((len(x),1))),axis=1);ridge=prereg["linear_residual_baseline"]["ridge"];coefficient=np.linalg.solve(design.T@design+ridge*np.eye(design.shape[1]),design.T@(target[:,:9]-base[:,:9]));linear=_write_npz(output_dir/"linear_residual.npz",{"coefficient":coefficient.astype(np.float64)},["coefficient"])
 training_info={"direct_target_mean":direct_mean.tolist(),"direct_target_std":direct_std.tolist()};hybrid_checkpoint=load_checkpoint(output_dir/checkpoints["hybrid_residual"]["path"]);role_ids={name:np.asarray(row["episode_ids"],np.int64) for name,row in roles["role_certificates"].items()};calibration_ids=role_ids["calibration"];horizons=prereg["rollout"]["horizons"]
 with np.load(dataset_path,allow_pickle=False) as source:all_states=np.asarray(source["state"],np.float64);all_actions=np.asarray(source["action"],np.float64)
 if _target_commitment(all_states,calibration_ids,horizons)!=typed["protected_target_commitments"]["calibration"]:raise PandaPushHybridTrainingError("calibration target commitment differs")
 train_ids=role_ids["train"];evaluation_std={}
 for horizon in horizons:evaluation_std[str(horizon)]=np.maximum(all_states[train_ids,horizon:horizon+55,:9].reshape(-1,9).std(axis=0),1e-6).tolist()
 episode_scores=[]
 for ep in calibration_ids:
  initial=all_states[ep,:55].copy();sequences=np.stack([all_actions[ep,index:index+10] for index in range(55)]);predictions=_rollout("hybrid_residual",hybrid_checkpoint,initial,sequences,prior,training_info,horizons);scores=[]
  for horizon in horizons:
   truth=all_states[ep,horizon:horizon+55,:9];normalized=(predictions[horizon][:,:9]-truth)/np.asarray(evaluation_std[str(horizon)]);scores.extend(np.sqrt(np.mean(normalized*normalized,axis=1)).tolist())
  episode_scores.append(max(scores))
 rank=min(len(episode_scores),math.ceil((len(episode_scores)+1)*prereg["calibration"]["coverage"]));radius=float(np.sort(episode_scores)[rank-1]);calibration={"episode_count":len(calibration_ids),"score_count":len(episode_scores),"score_sha256":hashlib.sha256(np.asarray(episode_scores,dtype="<f8").tobytes()).hexdigest(),"finite_sample_rank":rank,"radius":radius,"empirical_episode_coverage":float(np.mean(np.asarray(episode_scores)<=radius)),"target_commitment":typed["protected_target_commitments"]["calibration"]}
 result={"schema":"worldmodel.round665.panda-push-hybrid-training-calibration.v1","status":"fixed_training_complete_calibration_opened_once","gate6_evidence_identity":GATE6_ID,"hybrid_preregistration_receipt_id":prereg["hybrid_preregistration_receipt_id"],"analytic_prior_receipt_id":prior["analytic_prior_receipt_id"],"checkpoints":checkpoints,"linear_residual_artifact":linear,"training_losses":losses,"training":training_info,"evaluation_std_by_horizon":evaluation_std,"calibration":calibration,"models_trained":3,"optimizer_steps_completed":3000,"retry_count":0,"checkpoint_selection_performed":False,"calibration_targets_opened":True,"heldout_targets_opened":False,"stress_targets_opened":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["training_calibration_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();output_path.parent.mkdir(parents=True,exist_ok=True);output_path.write_bytes(canonical(result));return result
__all__=["PandaPushHybridTrainingError","load_checkpoint","mlp_forward","model_step","train_and_calibrate_panda_push_hybrid"]
