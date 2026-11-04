"""Open Round 671 development calibration once and freeze thresholds."""
from __future__ import annotations
import hashlib,io,json,math
from pathlib import Path
from typing import Any
import numpy as np
from .panda_push_analytic_prior import analytic_predict
from .panda_push_typed_transitions import _target_commitment
from .typed_token_dynamics_v2 import build_typed_token_dynamics_v2
from .variable_scene_reasoning_contract import canonical
class MultitaskDevelopmentCalibrationError(ValueError):pass
def _sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def _receipt(row,key):body=dict(row);stored=body.pop(key,None);return stored==hashlib.sha256(canonical(body)).hexdigest()
def _npy_sha(array):stream=io.BytesIO();np.save(stream,array,allow_pickle=False);return hashlib.sha256(stream.getvalue()).hexdigest()
def _wrapped(x):return np.arctan2(np.sin(x),np.cos(x))
def _load_aloha(root,source):
 import pyarrow.parquet as pq
 roles=json.loads((root/source["roles"]).read_text());ids=roles["role_certificates"][source["source_role"]]["episode_ids"];table=pq.read_table(root/source["data"],columns=["observation.state","action"]);states=table["observation.state"].to_pylist();actions=table["action"].to_pylist();inputs=[];targets=[];meta=[]
 for ep in ids:
  for frame in range(399):
   i=ep*400+frame;s=np.asarray(states[i],np.float32);a=np.asarray(actions[i],np.float32);inputs.append(np.concatenate((s,a)));targets.append(np.asarray(states[i+1],np.float32)-s);meta.append([ep,frame])
 target=np.asarray(targets,dtype=np.float32)
 if _npy_sha(target)!=source["reconstructed_target_npy_sha256"]:raise MultitaskDevelopmentCalibrationError("ALOHA calibration target differs")
 return np.asarray(inputs,np.float32),target,np.asarray(meta,np.int32)
def _load_droid(root,source):
 import pyarrow.parquet as pq
 roles=json.loads((root/source["roles"]).read_text());ids=roles["roles"][source["source_role"]]["episode_indices"];table=pq.read_table(root/source["data"],columns=["observation.state","action","task_index"]);states=table["observation.state"].to_pylist();actions=table["action"].to_pylist();episodes=pq.read_table(root/source["episodes"],columns=["episode_index","dataset_from_index","dataset_to_index"]).to_pylist();inputs=[];targets=[];meta=[];records=[]
 for ep in ids:
  start=int(episodes[ep]["dataset_from_index"]);stop=int(episodes[ep]["dataset_to_index"])
  for i in range(start,stop-1):
   s=np.asarray(states[i],np.float32);a=np.asarray(actions[i],np.float32);delta=np.asarray(states[i+1],np.float32)-s;delta[3:6]=_wrapped(delta[3:6]);inputs.append(np.concatenate((s,np.zeros(7,np.float32),a,np.zeros(7,np.float32))));targets.append(np.concatenate((delta,np.zeros(7,np.float32))));meta.append([ep,i-start]);records.append({"episode_index":ep,"frame_index":i-start,"next_state":states[i+1]})
 if hashlib.sha256(canonical(records)).hexdigest()!=source["target_commitment_sha256"]:raise MultitaskDevelopmentCalibrationError("DROID calibration target differs")
 return np.asarray(inputs,np.float32),np.asarray(targets,np.float32),np.asarray(meta,np.int32)
def _load_panda(root,source,prior):
 roles=json.loads((root/source["roles"]).read_text());ids=np.asarray(roles["role_certificates"][source["source_role"]]["episode_ids"],np.int64);z=np.load(root/source["data"]);states=np.asarray(z["state"],np.float64);actions=np.asarray(z["action"],np.float64)
 if _target_commitment(states,ids,source["historical_commitment_horizons"])!=source["historical_target_commitment"]:raise MultitaskDevelopmentCalibrationError("Panda calibration target differs")
 s=states[ids,:-1].reshape(-1,13);a=actions[ids].reshape(-1,3);n=states[ids,1:].reshape(-1,13);base,_=analytic_predict(s,a,np.asarray(prior["parameters"]["diagonal_action_gain"]),np.asarray(prior["parameters"]["diagonal_velocity_retention"]),prior["time_step_seconds"]);inputs=np.zeros((len(s),28),np.float32);inputs[:,:13]=s;inputs[:,14:17]=a;target=np.zeros((len(s),14),np.float32);target[:,:9]=n[:,:9]-base[:,:9];target[:,12]=n[:,12];meta=np.asarray([[int(ep),step] for ep in ids for step in range(64)],np.int32);return inputs,target,meta
def _predict(models,values,codes,valid,actions,mean,scale):
 import torch
 normalized=((values-mean)/scale).astype(np.float32);normalized[:,~valid]=0;x=torch.from_numpy(normalized);c=torch.from_numpy(codes.astype(np.float32)).unsqueeze(0).expand(len(x),-1,-1);v=torch.from_numpy(valid).unsqueeze(0).expand(len(x),-1);a=torch.from_numpy(actions).unsqueeze(0).expand(len(x),-1);outs=[]
 with torch.inference_mode():
  for model in models:outs.append(model(x,c,v,a).numpy())
 return np.stack(outs)
def execute(root:Path,training_evidence_path:Path,policy_path:Path,bundle:Path,models_root:Path,prior_path:Path,output:Path):
 if output.exists():raise MultitaskDevelopmentCalibrationError("calibration already opened")
 import torch
 from safetensors.torch import load_file
 evidence=json.loads(training_evidence_path.read_text());policy=json.loads(policy_path.read_text());training=json.loads((models_root/"training-certificate.json").read_text());prior=json.loads(prior_path.read_text())
 if not _receipt(evidence,"evidence_identity") or evidence["evidence_identity"]!=policy.get("training_evidence_identity") or _sha(models_root/"training-certificate.json")!=policy.get("training_certificate_sha256") or policy.get("status")!="frozen-before-round671-calibration-open":raise MultitaskDevelopmentCalibrationError("calibration lineage differs")
 for source in policy["sources"]:
  for key in ("data","roles"):
   if _sha(root/source[key])!=source[key+"_sha256"]:raise MultitaskDevelopmentCalibrationError("calibration source differs")
  if "episodes" in source and _sha(root/source["episodes"])!=source["episodes_sha256"]:raise MultitaskDevelopmentCalibrationError("episode source differs")
 checkpoint_before={x["checkpoint"]:_sha(models_root/x["checkpoint"]) for x in training["models"]};models=[]
 for row in training["models"][:3]:m=build_typed_token_dynamics_v2();m.load_state_dict(load_file(str(models_root/row["checkpoint"])));m.eval();models.append(m)
 loaders={"aloha-transfer-cube":lambda s:_load_aloha(root,s),"droid-instruction-conditioned":lambda s:_load_droid(root,s),"panda-contact-push":lambda s:_load_panda(root,s,prior)};results={};total=0
 for source in policy["sources"]:
  task=source["task_id"];p=task.replace("-","_");values,target,meta=loaders[task](source);total+=len(values)
  if len(values)!=source["example_count"] or len(set(meta[:,0].tolist()))!=source["episode_count"]:raise MultitaskDevelopmentCalibrationError("calibration population differs")
  load=lambda name:np.load(bundle/f"{p}-{name}.npy");continuous=load("continuous_target_mask");discrete=load("discrete_target_mask");tm=load("target_mean");ts=load("target_scale");raw=_predict(models,values,load("descriptor_codes"),load("valid_mask"),load("action_mask"),load("input_mean"),load("input_scale"));pred=tm[None,None,:]+np.tanh(raw)*ts[None,None,:];ensemble=pred.mean(0);error=ensemble-target
  if task=="droid-instruction-conditioned":error[:,3:6]=_wrapped(error[:,3:6])
  norm=error[:,continuous]/ts[continuous];rmse=float(np.sqrt(np.mean(norm**2)));mae=float(np.mean(np.abs(norm)));persistence=target[:,continuous]/ts[continuous];prmse=float(np.sqrt(np.mean(persistence**2)));epistemic=pred[:,:,continuous].std(0)/ts[continuous];episode_scores=[];episode_unc=[]
  for ep in sorted(set(meta[:,0].tolist())):
   rows=meta[:,0]==ep;episode_scores.append(float(np.max(np.abs(norm[rows]))));episode_unc.append(float(np.max(epistemic[rows])))
  n=len(episode_scores);rank=min(n,math.ceil((n+1)*(1-policy["conformal"]["miscoverage_alpha"])));urank=min(n,math.ceil((n+1)*policy["fallback"]["quantile"]));radius=float(np.sort(episode_scores)[rank-1]);uth=float(np.sort(episode_unc)[urank-1]);row={"episode_count":n,"example_count":len(values),"normalized_rmse":rmse,"normalized_mae":mae,"persistence_normalized_rmse":prmse,"conformal_rank":rank,"conformal_radius":radius,"empirical_episode_coverage":float(np.mean(np.asarray(episode_scores)<=radius)),"epistemic_rank":urank,"epistemic_threshold":uth,"episode_score_sha256":hashlib.sha256(np.asarray(episode_scores,dtype="<f8").tobytes()).hexdigest(),"episode_epistemic_sha256":hashlib.sha256(np.asarray(episode_unc,dtype="<f8").tobytes()).hexdigest()}
  if discrete.any():
   prob=1/(1+np.exp(-raw.mean(0)[:,discrete]));label=target[:,discrete];prediction=prob>=policy["fallback"]["contact_probability_threshold"];tp=np.sum(prediction&(label==1));tn=np.sum((~prediction)&(label==0));pcount=max(np.sum(label==1),1);ncount=max(np.sum(label==0),1);row["contact_balanced_accuracy"]=float(.5*(tp/pcount+tn/ncount))
  results[task]=row
 if total!=policy["calibration_role"]["example_count"] or checkpoint_before!={x["checkpoint"]:_sha(models_root/x["checkpoint"]) for x in training["models"]}:raise MultitaskDevelopmentCalibrationError("calibration count or checkpoint custody differs")
 result={"schema":"worldmodel.round671.development-calibration-certificate.v1","round":671,"gate":7,"status":"calibration_complete_thresholds_frozen","training_evidence_identity":evidence["evidence_identity"],"development_training_receipt_id":training["development_training_receipt_id"],"calibration_role":"development_calibration","calibration_open_count":1,"episode_count":63,"example_count":total,"tasks":results,"primary_checkpoint_sha256":[training["models"][i]["checkpoint_sha256"] for i in range(3)],"weights_modified":False,"checkpoint_selection_performed":False,"raw_calibration_target_artifact_emitted":False,"whole_task_holdout_opened":False,"whole_embodiment_holdout_opened":False,"replay_or_stress_opened":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["development_calibration_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();output.write_bytes(canonical(result));return result
__all__=["MultitaskDevelopmentCalibrationError","execute"]
