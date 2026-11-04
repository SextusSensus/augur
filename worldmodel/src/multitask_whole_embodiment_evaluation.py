"""One-open protected whole-embodiment xArm evaluation for Round 671."""
from __future__ import annotations
import hashlib,json,math
from pathlib import Path
import numpy as np
from .multitask_development_tensorization import _descriptor_arrays
from .typed_token_dynamics_v2 import build_typed_token_dynamics_v2
from .variable_scene_reasoning_contract import canonical
class MultitaskWholeEmbodimentEvaluationError(ValueError):pass
def _sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def _receipt(v,key):u=dict(v);stored=u.pop(key,None);return stored==hashlib.sha256(canonical(u)).hexdigest()
def _wrap(x):return np.arctan2(np.sin(x),np.cos(x))
def _metric(target,pred,scale):
 e=pred-target;e[:,3:6]=_wrap(e[:,3:6]);n=e/scale[:6]
 return {"normalized_rmse":float(np.sqrt(np.mean(n*n))),"normalized_mae":float(np.mean(np.abs(n))),"translation_native_rmse":float(np.sqrt(np.mean(e[:,:3]**2))),"orientation_wrapped_radians_rmse":float(np.sqrt(np.mean(e[:,3:6]**2)))}
def execute(root,predecessor_path,policy_path,representation_path,models_root,output):
 if output.exists():raise MultitaskWholeEmbodimentEvaluationError("whole-embodiment role already opened")
 predecessor=json.loads(predecessor_path.read_text());policy=json.loads(policy_path.read_text());rep=json.loads(representation_path.read_text())
 if not _receipt(predecessor,"evidence_identity") or predecessor["evidence_identity"]!=policy["predecessor_whole_task_evidence_identity"] or predecessor["evaluation_verdict"]!=policy["predecessor_verdict"]:raise MultitaskWholeEmbodimentEvaluationError("whole-task predecessor differs")
 for key,hashkey in (("role_commitment","role_commitment_sha256"),("source_role_certificate","source_role_certificate_sha256"),("source_data","source_data_sha256"),("source_episodes","source_episodes_sha256")):
  if _sha(root/policy[key])!=policy[hashkey]:raise MultitaskWholeEmbodimentEvaluationError("source or role custody differs")
 campaign=json.loads((root/policy["role_commitment"]).read_text());roles=json.loads((root/policy["source_role_certificate"]).read_text())
 summary=campaign["role_summaries"][policy["role"]]
 if summary["episode_count"]!=policy["episode_count"] or summary["transition_count"]!=policy["example_count"] or {x["source_id"] for x in campaign["roles"][policy["role"]]}!={policy["task_id"]}:raise MultitaskWholeEmbodimentEvaluationError("campaign population differs")
 import pyarrow.parquet as pq
 data=pq.read_table(root/policy["source_data"],columns=["observation.state","action"]);episode_rows=pq.read_table(root/policy["source_episodes"],columns=["episode_index","dataset_from_index","dataset_to_index","length"]).to_pylist();states=data["observation.state"].to_pylist();actions=data["action"].to_pylist()
 inputs=[];targets=[];metadata=[];partition_by_episode={};episodes={}
 for part in policy["partitions"]:
  source=roles["roles"][part["source_role"]]
  if source["episode_count"]!=part["episode_count"] or source["transition_count"]!=part["example_count"] or source["input_commitment_sha256"]!=part["input_commitment"] or source["target_commitment_sha256"]!=part["target_commitment"]:raise MultitaskWholeEmbodimentEvaluationError("partition commitment differs")
  input_records=[];target_records=[]
  for ep in sorted(source["episode_indices"]):
   partition_by_episode[ep]=part["source_role"];meta=episode_rows[ep];start,stop=int(meta["dataset_from_index"]),int(meta["dataset_to_index"])
   if int(meta["episode_index"])!=ep or stop-start!=int(meta["length"]):raise MultitaskWholeEmbodimentEvaluationError("episode metadata differs")
   ss=np.asarray(states[start:stop],np.float64);aa=np.asarray(actions[start:stop],np.float64);episodes[ep]=(ss,aa)
   for index in range(start,stop-policy["response_horizon_steps"]):
    frame=index-start;state=[float(x) for x in states[index][:6]];action=[float(x) for x in actions[index]];future=[float(x) for x in states[index+3][:6]]
    if len(action)!=7 or not all(math.isfinite(x) for x in state+action+future):raise MultitaskWholeEmbodimentEvaluationError("nonfinite or malformed xArm row")
    input_records.append({"episode_index":ep,"frame_index":frame,"task_index":0,"state_t_pose":state,"state_availability_mask":[True,True,True,True,True,True,False,False],"action_t_absolute_pose_gripper":action})
    target_records.append({"episode_index":ep,"frame_index":frame,"target_frame_index":frame+3,"state_tp3_pose":future})
    value=np.zeros(28,np.float32);value[:6]=state;value[14:21]=action;delta=np.asarray(future,np.float32)-np.asarray(state,np.float32);delta[3:6]=_wrap(delta[3:6]);inputs.append(value);targets.append(delta);metadata.append([ep,frame])
  if hashlib.sha256(canonical(input_records)).hexdigest()!=part["input_commitment"] or hashlib.sha256(canonical(target_records)).hexdigest()!=part["target_commitment"]:raise MultitaskWholeEmbodimentEvaluationError("opened xArm commitment differs")
 values=np.asarray(inputs,np.float32);target=np.asarray(targets,np.float64);meta=np.asarray(metadata,np.int32)
 if len(values)!=7184 or len(episodes)!=102:raise MultitaskWholeEmbodimentEvaluationError("opened xArm population differs")
 from safetensors.torch import load_file
 import torch
 training=json.loads((models_root/"training-certificate.json").read_text());rows={x["model_id"]:x for x in training["models"]};mapping={"primary0":"primary-671501","primary1":"primary-671502","primary2":"primary-671503","state_only":"shared-state-only-671511"};models={}
 for name,mid in mapping.items():
  row=rows[mid];path=models_root/row["checkpoint"]
  if _sha(path)!=row["checkpoint_sha256"]:raise MultitaskWholeEmbodimentEvaluationError("checkpoint differs")
  model=build_typed_token_dynamics_v2(state_only=row["state_only"]);model.load_state_dict(load_file(str(path)));model.eval();models[name]=model
 codes,valid,action_mask=_descriptor_arrays(rep,policy["task_id"],policy["adapter_id"]);codes=torch.from_numpy(codes.astype(np.float32));valid=torch.from_numpy(valid);action_mask=torch.from_numpy(action_mask);input_scale=np.asarray(policy["normalization"]["input_scales"],np.float32);target_scale=np.asarray(policy["normalization"]["target_scales"],np.float64)
 def raw(names,x):
  normalized=x/input_scale;normalized[:,~valid.numpy()]=0;xt=torch.from_numpy(normalized.astype(np.float32));n=len(x);c=codes.unsqueeze(0).expand(n,-1,-1);v=valid.unsqueeze(0).expand(n,-1);a=action_mask.unsqueeze(0).expand(n,-1);out=[]
  with torch.inference_mode():
   for name in names:out.append(models[name](xt,c,v,a).numpy())
  return np.stack(out)
 def residual(kind,x):
  names=["primary0","primary1","primary2"] if kind=="primary" else [kind];return np.tanh(raw(names,x)).mean(0)[:,:6]*target_scale[:6]
 rp=raw(["primary0","primary1","primary2"],values);predictions={"shared_ensemble":np.tanh(rp).mean(0)[:,:6]*target_scale[:6],"shared_state_only":residual("state_only",values),"persistence":np.zeros_like(target)}
 perm=values.copy()
 for ep in sorted(episodes):
  ix=np.flatnonzero(meta[:,0]==ep);perm[ix,14:21]=np.roll(values[ix,14:21],policy["action_permutation_shift"],axis=0)
 predictions["action_permuted_primary"]=residual("primary",perm);metrics={name:_metric(target,p,target_scale) for name,p in predictions.items()};partition_metrics={}
 for part in policy["partitions"]:
  mask=np.asarray([partition_by_episode[int(ep)]==part["source_role"] for ep in meta[:,0]]);partition_metrics[part["source_role"]]={"episode_count":part["episode_count"],"example_count":int(mask.sum()),"metrics":{name:_metric(target[mask],pred[mask],target_scale) for name,pred in predictions.items()}}
 error=predictions["shared_ensemble"]-target;error[:,3:6]=_wrap(error[:,3:6]);scores=[]
 for ep in sorted(episodes):scores.append(float(np.max(np.abs(error[meta[:,0]==ep]/target_scale[:6]))))
 row_by_key={(int(row[0]),int(row[1])):i for i,row in enumerate(meta)};rollouts={}
 for horizon in policy["rollout_horizons"]:
  starts=np.asarray([i for i,row in enumerate(meta) if all((int(row[0]),int(row[1])+3*step) in row_by_key for step in range(horizon))],np.int64);truth=values[starts,:6].astype(np.float64);current={"shared_ensemble":truth.copy(),"shared_state_only":truth.copy(),"persistence":truth.copy()}
  for step in range(horizon):
   ix=np.asarray([row_by_key[(int(meta[i,0]),int(meta[i,1])+3*step)] for i in starts]);truth=truth+target[ix];truth[:,3:6]=_wrap(truth[:,3:6])
   for label,kind in (("shared_ensemble","primary"),("shared_state_only","state_only")):
    model_input=values[ix].copy();model_input[:,:6]=current[label];current[label]+=residual(kind,model_input);current[label][:,3:6]=_wrap(current[label][:,3:6])
  rollouts[str(horizon)]={"eligible_start_count":int(len(starts)),"metrics":{name:_metric(truth,pred,target_scale) for name,pred in current.items()}}
 shared=metrics["shared_ensemble"]["normalized_rmse"];criteria={"beats_persistence":shared<=policy["acceptance"]["shared_rmse_fraction_of_persistence_max"]*metrics["persistence"]["normalized_rmse"],"action_permutation_increases_error":metrics["action_permuted_primary"]["normalized_rmse"]>=(1+policy["acceptance"]["action_permutation_rmse_increase_min"])*shared};accepted=all(criteria.values())
 result={"schema":"worldmodel.round671.whole-embodiment-protected-evaluation.v1","round":671,"gate":8,"stage":"whole_embodiment_holdout","status":"accepted" if accepted else "rejected_preserved","predecessor_whole_task_evidence_identity":predecessor["evidence_identity"],"predecessor_verdict":predecessor["evaluation_verdict"],"role":policy["role"],"role_open_count":1,"task_id":policy["task_id"],"body_id":policy["body_id"],"response_horizon_steps":3,"episode_count":len(episodes),"example_count":len(values),"partition_metrics":partition_metrics,"metrics":metrics,"rollouts":rollouts,"criteria":criteria,"accepted":accepted,"episode_score_sha256":hashlib.sha256(np.asarray(scores,dtype="<f8").tobytes()).hexdigest(),"formal_conformal_coverage_claim":False,"normalization_fitted_from_xarm":False,"historical_xarm_model_used":False,"training_executed":False,"retry_count":0,"retuning_performed":False,"raw_target_artifact_emitted":False,"stress_opened":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["whole_embodiment_evaluation_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();output.write_bytes(canonical(result));return result
__all__=["MultitaskWholeEmbodimentEvaluationError","execute"]
