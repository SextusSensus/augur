"""Ordered protected within-domain evaluation for Round 671."""
from __future__ import annotations
import hashlib,json,math,struct
from pathlib import Path
import numpy as np
from .panda_push_analytic_prior import analytic_predict
from .panda_push_typed_transitions import _target_commitment
from .typed_token_dynamics_v2 import build_typed_token_dynamics_v2
from .variable_scene_reasoning_contract import canonical
class MultitaskWithinDomainEvaluationError(ValueError):pass
def _sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def _receipt(row,key):body=dict(row);stored=body.pop(key,None);return stored==hashlib.sha256(canonical(body)).hexdigest()
def _digest(rows):
 d=hashlib.sha256()
 for ep,frame,first,second in rows:d.update(struct.pack("<II",ep,frame));v=first+second;d.update(struct.pack("<"+"f"*len(v),*v))
 return d.hexdigest()
def _wrap(x):return np.arctan2(np.sin(x),np.cos(x))
def _aloha(root,s):
 import pyarrow.parquet as pq
 roles=json.loads((root/s["roles"]).read_text());ids=roles["role_certificates"][s["source_role"]]["episode_ids"];t=pq.read_table(root/s["data"],columns=["observation.state","action"]);states=t["observation.state"].to_pylist();actions=t["action"].to_pylist();ir=[];tr=[];episodes={};inputs=[];targets=[];meta=[]
 for ep in ids:
  ss=np.asarray(states[ep*400:(ep+1)*400],np.float64);aa=np.asarray(actions[ep*400:(ep+1)*400],np.float64);episodes[ep]=(ss,aa)
  for f in range(399):ir.append((ep,f,ss[f].tolist(),aa[f].tolist()));tr.append((ep,f,ss[f+1].tolist(),[]));inputs.append(np.concatenate((ss[f],aa[f])));targets.append(ss[f+1]-ss[f]);meta.append([ep,f])
 if _digest(ir)!=s["input_commitment"] or _digest(tr)!=s["target_commitment"]:raise MultitaskWithinDomainEvaluationError("ALOHA commitment differs")
 return np.asarray(inputs,np.float32),np.asarray(targets,np.float32),np.asarray(meta,np.int32),episodes
def _droid(root,s):
 import pyarrow.parquet as pq
 roles=json.loads((root/s["roles"]).read_text());ids=roles["roles"][s["source_role"]]["episode_indices"];t=pq.read_table(root/s["data"],columns=["observation.state","action"]);states=t["observation.state"].to_pylist();actions=t["action"].to_pylist();er=pq.read_table(root/s["episodes"],columns=["dataset_from_index","dataset_to_index"]).to_pylist();records=[];inputs=[];targets=[];meta=[];episodes={}
 for ep in ids:
  start=int(er[ep]["dataset_from_index"]);stop=int(er[ep]["dataset_to_index"]);ss=np.asarray(states[start:stop],np.float64);aa=np.asarray(actions[start:stop],np.float64);episodes[ep]=(ss,aa)
  for f in range(stop-start-1):delta=ss[f+1]-ss[f];delta[3:6]=_wrap(delta[3:6]);inputs.append(np.concatenate((ss[f],np.zeros(7),aa[f],np.zeros(7))));targets.append(np.concatenate((delta,np.zeros(7))));meta.append([ep,f]);records.append({"episode_index":ep,"frame_index":f,"next_state":states[start+f+1]})
 if hashlib.sha256(canonical(records)).hexdigest()!=s["target_commitment"]:raise MultitaskWithinDomainEvaluationError("DROID commitment differs")
 return np.asarray(inputs,np.float32),np.asarray(targets,np.float32),np.asarray(meta,np.int32),episodes
def _panda(root,s,prior):
 roles=json.loads((root/s["roles"]).read_text());ids=np.asarray(roles["role_certificates"][s["source_role"]]["episode_ids"],np.int64);z=np.load(root/s["data"]);all_s=np.asarray(z["state"],np.float64);all_a=np.asarray(z["action"],np.float64)
 if _target_commitment(all_s,ids,s["commitment_horizons"])!=s["target_commitment"]:raise MultitaskWithinDomainEvaluationError("Panda commitment differs")
 episodes={int(ep):(all_s[ep],all_a[ep]) for ep in ids};state=all_s[ids,:-1].reshape(-1,13);action=all_a[ids].reshape(-1,3);nxt=all_s[ids,1:].reshape(-1,13);base,_=analytic_predict(state,action,np.asarray(prior["parameters"]["diagonal_action_gain"]),np.asarray(prior["parameters"]["diagonal_velocity_retention"]),prior["time_step_seconds"]);inputs=np.zeros((len(state),28),np.float32);inputs[:,:13]=state;inputs[:,14:17]=action;target=np.zeros((len(state),14),np.float32);target[:,:9]=nxt[:,:9]-base[:,:9];target[:,12]=nxt[:,12];meta=np.asarray([[int(ep),f] for ep in ids for f in range(64)],np.int32);return inputs,target,meta,episodes
class Predictor:
 def __init__(self,bundle,task,models,prior):
  import torch
  self.torch=torch;self.task=task;self.models=models;self.prior=prior;p=task.replace("-","_");load=lambda n:np.load(bundle/f"{p}-{n}.npy");self.mean=load("input_mean");self.scale=load("input_scale");self.tm=load("target_mean");self.ts=load("target_scale");self.codes=torch.from_numpy(load("descriptor_codes").astype(np.float32));self.valid=torch.from_numpy(load("valid_mask"));self.actions=torch.from_numpy(load("action_mask"));self.cont=load("continuous_target_mask")
 def values(self,state,action):
  x=np.zeros((len(state),28),np.float32)
  if self.task=="aloha-transfer-cube":x[:,:14]=state;x[:,14:28]=action
  elif self.task=="droid-instruction-conditioned":x[:,:7]=state;x[:,14:21]=action
  else:x[:,:13]=state;x[:,14:17]=action
  x=(x-self.mean)/self.scale;x[:,~self.valid.numpy()]=0;return x
 def raw(self,model_names,state,action):
  x=self.torch.from_numpy(self.values(state,action));n=len(x);c=self.codes.unsqueeze(0).expand(n,-1,-1);v=self.valid.unsqueeze(0).expand(n,-1);a=self.actions.unsqueeze(0).expand(n,-1);out=[]
  with self.torch.inference_mode():
   for name in model_names:out.append(self.models[name](x,c,v,a).numpy())
  return np.stack(out)
 def residual(self,kind,state,action):
  names=["primary0","primary1","primary2"] if kind in ("primary","permuted") else [kind];raw=self.raw(names,state,action).mean(0);return self.tm+np.tanh(raw)*self.ts,raw
 def step(self,kind,state,action):
  if kind=="persistence":return state.copy()
  residual,_=self.residual(kind,state,action)
  if self.task=="panda-contact-push":
   base,contact=analytic_predict(state,action,np.asarray(self.prior["parameters"]["diagonal_action_gain"]),np.asarray(self.prior["parameters"]["diagonal_velocity_retention"]),self.prior["time_step_seconds"]);n=np.empty_like(state);n[:,:12]=base;n[:,:9]+=residual[:,:9];n[:,12]=contact;return n
  n=state+residual[:,:state.shape[1]]
  if self.task=="droid-instruction-conditioned":n[:,3:6]=_wrap(n[:,3:6])
  return n
def _metric(target,pred,mask,scale,wrapped=False):
 error=pred[:,mask]-target[:,mask]
 if wrapped:error[:,3:6]=_wrap(error[:,3:6])
 norm=error/scale[mask];return {"normalized_rmse":float(np.sqrt(np.mean(norm**2))),"normalized_mae":float(np.mean(np.abs(norm)))}
def execute(root,cal_e_path,policy_path,bundle,models_root,prior_path,output):
 import torch
 from safetensors.torch import load_file
 if output.exists():raise MultitaskWithinDomainEvaluationError("within-domain role already opened")
 ce=json.loads(cal_e_path.read_text());policy=json.loads(policy_path.read_text());cal=json.loads((root/"data/round-671-development-calibration.json").read_text());training=json.loads((models_root/"training-certificate.json").read_text());prior=json.loads(prior_path.read_text())
 if not _receipt(ce,"evidence_identity") or ce["evidence_identity"]!=policy["calibration_evidence_identity"] or _sha(root/"data/round-671-development-calibration.json")!=policy["calibration_certificate_sha256"]:raise MultitaskWithinDomainEvaluationError("evaluation lineage differs")
 for s in policy["sources"]:
  for k in ("data","roles"):
   if _sha(root/s[k])!=s[k+"_sha256"]:raise MultitaskWithinDomainEvaluationError("source differs")
  if "episodes" in s and _sha(root/s["episodes"])!=s["episodes_sha256"]:raise MultitaskWithinDomainEvaluationError("episode source differs")
 model_rows={x["model_id"]:x for x in training["models"]};models={}
 mapping={"primary0":"primary-671501","primary1":"primary-671502","primary2":"primary-671503","state_only":"shared-state-only-671511","aloha_specialist":"specialist-aloha-transfer","droid_specialist":"specialist-droid","panda_specialist":"specialist-panda"}
 for name,mid in mapping.items():m=build_typed_token_dynamics_v2(state_only=model_rows[mid]["state_only"]);m.load_state_dict(load_file(str(models_root/model_rows[mid]["checkpoint"])));m.eval();models[name]=m
 loaders={"aloha-transfer-cube":_aloha,"droid-instruction-conditioned":_droid};results={};total=0
 for s in policy["sources"]:
  task=s["task_id"];values,target,meta,episodes=(_panda(root,s,prior) if task=="panda-contact-push" else loaders[task](root,s));total+=len(values);specname={"aloha-transfer-cube":"aloha_specialist","droid-instruction-conditioned":"droid_specialist","panda-contact-push":"panda_specialist"}[task];predictor=Predictor(bundle,task,models,prior);state=values[:,:14] if task=="aloha-transfer-cube" else values[:,:7] if task.startswith("droid") else values[:,:13];action=values[:,14:28] if task=="aloha-transfer-cube" else values[:,14:21] if task.startswith("droid") else values[:,14:17];preds={};raw_primary=predictor.raw(["primary0","primary1","primary2"],state,action);preds["shared_ensemble"]=predictor.tm+np.tanh(raw_primary).mean(0)*predictor.ts;preds["shared_state_only"]=predictor.residual("state_only",state,action)[0];preds["task_specialist"]=predictor.residual(specname,state,action)[0];preds["persistence"]=np.zeros_like(target)
  perm=action.copy()
  for ep in sorted(set(meta[:,0])):rows=np.flatnonzero(meta[:,0]==ep);perm[rows]=np.roll(action[rows],s["action_permutation_shift"],axis=0)
  preds["action_permuted_primary"]=predictor.residual("primary",state,perm)[0]
  if task=="panda-contact-push":preds["analytic_prior"]=np.zeros_like(target)
  metrics={name:_metric(target,p,predictor.cont,predictor.ts,task.startswith("droid")) for name,p in preds.items()};ensemble=preds["shared_ensemble"];err=ensemble[:,predictor.cont]-target[:,predictor.cont];
  if task.startswith("droid"):err[:,3:6]=_wrap(err[:,3:6])
  score=[];unc=[];std=(predictor.tm+np.tanh(raw_primary)*predictor.ts).std(0)[:,predictor.cont]/predictor.ts[predictor.cont]
  for ep in sorted(set(meta[:,0])):rows=meta[:,0]==ep;score.append(float(np.max(np.abs(err[rows]/predictor.ts[predictor.cont]))));unc.append(float(np.max(std[rows])))
  radius=cal["tasks"][task]["conformal_radius"];uth=cal["tasks"][task]["epistemic_threshold"];coverage=float(np.mean(np.asarray(score)<=radius));eligible=std.max(1)<=uth;hybrid=ensemble.copy();hybrid[~eligible]=0;metrics["calibrated_hybrid"]=_metric(target,hybrid,predictor.cont,predictor.ts,task.startswith("droid"));rollouts={}
  for h in s["rollout_horizons"]:
   horizon={}
   for kind,label in (("primary","shared_ensemble"),("state_only","shared_state_only"),(specname,"task_specialist"),("persistence","persistence")):
    ps=[];truth=[]
    for ep,(ss,aa) in episodes.items():
     starts=np.arange(0,len(ss)-h);current=ss[starts].copy()
     for step in range(h):current=predictor.step(kind,current,aa[starts+step])
     ps.append(current);truth.append(ss[starts+h])
    pp=np.concatenate(ps);tt=np.concatenate(truth);mask=np.ones(tt.shape[1],dtype=bool);scale=predictor.ts[:tt.shape[1]]
    if task=="panda-contact-push":mask[9:]=False
    horizon[label]=_metric(tt,pp,mask,scale,task.startswith("droid"))
   rollouts[str(h)]=horizon
  shared=metrics["shared_ensemble"]["normalized_rmse"];persistence=metrics["persistence"]["normalized_rmse"];permuted=metrics["action_permuted_primary"]["normalized_rmse"];criteria={"beats_persistence":shared<=policy["acceptance"]["shared_rmse_fraction_of_persistence_max"]*persistence,"action_permutation_increases_error":permuted>=(1+policy["acceptance"]["action_permutation_rmse_increase_min"])*shared,"conformal_coverage":coverage>=policy["acceptance"]["conformal_episode_coverage_min"]}
  if task=="panda-contact-push":criteria["beats_analytic"]=shared<=policy["acceptance"]["panda_shared_rmse_fraction_of_analytic_max"]*metrics["analytic_prior"]["normalized_rmse"]
  results[task]={"episode_count":len(episodes),"example_count":len(values),"target_open_count":1,"metrics":metrics,"rollouts":rollouts,"conformal_coverage":coverage,"calibrated_eligible_fraction":float(np.mean(eligible)),"criteria":criteria,"accepted":all(criteria.values()),"episode_score_sha256":hashlib.sha256(np.asarray(score,dtype="<f8").tobytes()).hexdigest()}
 accepted=all(x["accepted"] for x in results.values());result={"schema":"worldmodel.round671.within-domain-protected-evaluation.v1","round":671,"gate":8,"status":"accepted" if accepted else "rejected_preserved","calibration_evidence_identity":ce["evidence_identity"],"role":"within_domain_replay_test","role_open_count":1,"episode_count":sum(x["episode_count"] for x in results.values()),"example_count":total,"tasks":results,"accepted":accepted,"retry_count":0,"retuning_performed":False,"raw_target_artifact_emitted":False,"whole_task_holdout_opened":False,"whole_embodiment_holdout_opened":False,"stress_opened":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["within_domain_evaluation_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();output.write_bytes(canonical(result));return result
__all__=["MultitaskWithinDomainEvaluationError","execute"]
