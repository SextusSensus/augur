"""Execute the exact Round 671 development-only training campaign."""
from __future__ import annotations
import hashlib,json,math,os,random,shutil,tempfile,time
from pathlib import Path
from typing import Any
import numpy as np
from .typed_token_dynamics_v2 import build_typed_token_dynamics_v2
from .variable_scene_reasoning_contract import canonical
class MultitaskTrainingExecutionError(ValueError):pass
TASKS=["aloha-transfer-cube","droid-instruction-conditioned","panda-contact-push"]
def _sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def _receipt(row,key):body=dict(row);stored=body.pop(key,None);return stored==hashlib.sha256(canonical(body)).hexdigest()
def _prefix(task):return task.replace("-","_")
def _load_task(bundle,task,device):
 import torch
 p=_prefix(task);load=lambda name:np.load(bundle/f"{p}-{name}.npy")
 values=(load("input").astype(np.float32)-load("input_mean"))/load("input_scale");values[:,~load("valid_mask")]=0
 return {"values":torch.from_numpy(values).to(device),"target":torch.from_numpy(load("target").astype(np.float32)).to(device),"codes":torch.from_numpy(load("descriptor_codes").astype(np.float32)).to(device),"valid":torch.from_numpy(load("valid_mask")).to(device),"actions":torch.from_numpy(load("action_mask")).to(device),"continuous":torch.from_numpy(load("continuous_target_mask")).to(device),"discrete":torch.from_numpy(load("discrete_target_mask")).to(device),"target_mean":torch.from_numpy(load("target_mean")).to(device),"target_scale":torch.from_numpy(load("target_scale")).to(device),"positive_weight":torch.from_numpy(load("contact_positive_weight"))[0].to(device),"count":len(values)}
class InfinitePermutation:
 def __init__(self,count,batch,seed):self.count=count;self.batch=batch;self.rng=np.random.default_rng(seed);self.order=np.empty(0,dtype=np.int64);self.at=0
 def next(self):
  pieces=[];needed=self.batch
  while needed:
   if self.at==len(self.order):self.order=self.rng.permutation(self.count);self.at=0
   take=min(needed,len(self.order)-self.at);pieces.append(self.order[self.at:self.at+take]);self.at+=take;needed-=take
  return np.concatenate(pieces)
def _initialize(model,seed):
 import torch
 torch.manual_seed(seed)
 if torch.cuda.is_available():torch.cuda.manual_seed_all(seed)
 for module in model.modules():
  if isinstance(module,torch.nn.Linear):torch.nn.init.xavier_uniform_(module.weight);torch.nn.init.zeros_(module.bias)
  elif isinstance(module,torch.nn.LayerNorm):torch.nn.init.ones_(module.weight);torch.nn.init.zeros_(module.bias)
def _loss(model,data,indices,task):
 import torch
 batch=data[task];idx=torch.as_tensor(indices,dtype=torch.long,device=batch["values"].device);n=len(idx);codes=batch["codes"].unsqueeze(0).expand(n,-1,-1);valid=batch["valid"].unsqueeze(0).expand(n,-1);actions=batch["actions"].unsqueeze(0).expand(n,-1);raw=model(batch["values"][idx],codes,valid,actions);target=batch["target"][idx];continuous=batch["continuous"]
 pred=batch["target_mean"]+torch.tanh(raw)*batch["target_scale"];error=pred-target
 if task=="droid-instruction-conditioned":error=torch.cat((error[:,:3],torch.atan2(torch.sin(error[:,3:6]),torch.cos(error[:,3:6])),error[:,6:]),dim=1)
 normalized=error[:,continuous]/batch["target_scale"][continuous];absolute=normalized.abs();huber=torch.where(absolute<=1,0.5*normalized.square(),absolute-0.5).mean();loss=huber
 if batch["discrete"].any():
  logits=raw[:,batch["discrete"]];labels=target[:,batch["discrete"]];loss=loss+torch.nn.functional.binary_cross_entropy_with_logits(logits,labels,pos_weight=batch["positive_weight"])
 return loss
def _train_one(spec,data,policy,device,temp):
 import torch
 from safetensors.torch import save_file
 seed=spec["seed"];random.seed(seed);np.random.seed(seed);torch.manual_seed(seed);model=build_typed_token_dynamics_v2(state_only=spec["state_only"]).to(device);_initialize(model,seed);optimizer=torch.optim.AdamW(model.parameters(),lr=policy["optimizer"]["learning_rate"],weight_decay=policy["optimizer"]["weight_decay"]);scope=TASKS if spec["task_scope"]=="shared" else [spec["task_scope"]];streams={task:InfinitePermutation(data[task]["count"],policy["optimizer"]["batch_size"],seed+1009*(i+1)) for i,task in enumerate(scope)};start=time.perf_counter();losses=[];model.train()
 for step in range(spec["optimizer_steps"]):
  task=scope[step%len(scope)];optimizer.zero_grad(set_to_none=True);loss=_loss(model,data,streams[task].next(),task)
  if not torch.isfinite(loss):raise MultitaskTrainingExecutionError("nonfinite training loss")
  loss.backward();torch.nn.utils.clip_grad_norm_(model.parameters(),policy["optimizer"]["gradient_norm_clip"]);optimizer.step()
  if step<10 or (step+1)%100==0 or step+1==spec["optimizer_steps"]:losses.append({"step":step+1,"task":task,"loss":float(loss.detach().cpu())})
  if (step+1)%500==0 or step+1==spec["optimizer_steps"]:print(f"{spec['id']} step {step+1}/{spec['optimizer_steps']} loss={float(loss.detach().cpu()):.6f}",flush=True)
 state={k:v.detach().cpu().contiguous() for k,v in sorted(model.state_dict().items())};checkpoint=temp/f"{spec['id']}.safetensors";save_file(state,str(checkpoint),metadata={"round":"671","model_id":spec["id"],"seed":str(seed),"state_only":str(spec["state_only"]).lower(),"task_scope":spec["task_scope"]});return {"model_id":spec["id"],"seed":seed,"state_only":spec["state_only"],"task_scope":spec["task_scope"],"optimizer_steps":spec["optimizer_steps"],"parameter_count":sum(p.numel() for p in model.parameters()),"checkpoint":checkpoint.name,"checkpoint_sha256":_sha(checkpoint),"checkpoint_bytes":checkpoint.stat().st_size,"loss_trace":losses,"first_recorded_loss":losses[0]["loss"],"final_loss":losses[-1]["loss"],"elapsed_seconds":time.perf_counter()-start}
def execute(root:Path,gate5_path:Path,tensor_evidence_path:Path,policy_path:Path,bundle:Path,output:Path):
 if output.exists():raise MultitaskTrainingExecutionError("training output already exists; retry forbidden")
 os.environ["CUBLAS_WORKSPACE_CONFIG"]=":4096:8"
 import torch
 gate5=json.loads(gate5_path.read_text());tensor=json.loads(tensor_evidence_path.read_text());policy=json.loads(policy_path.read_text());manifest=json.loads((bundle/"manifest.json").read_text())
 if not _receipt(gate5,"evidence_identity") or gate5.get("evidence_identity")!=policy.get("gate5_evidence_identity") or not _receipt(tensor,"evidence_identity") or tensor.get("evidence_identity")!=policy.get("development_tensorization_evidence_identity") or manifest.get("development_tensor_bundle_receipt_id")!=policy.get("development_tensor_bundle_receipt_id"):raise MultitaskTrainingExecutionError("training lineage differs")
 if policy.get("schema")!="worldmodel.round671.training-execution-policy.v1" or policy.get("status")!="authorized-for-exact-development-only-training-once" or sum(x["optimizer_steps"] for x in policy["models"])!=policy["expected_total_optimizer_steps"]!=14200:raise MultitaskTrainingExecutionError("training policy differs")
 if policy["calibration_targets_allowed"] or policy["protected_targets_allowed"] or policy["hardware_dispatch_performed"] or policy["deployment_approved"] or policy["physical_execution_authorized"]:raise MultitaskTrainingExecutionError("training authority differs")
 torch.use_deterministic_algorithms(True);torch.backends.cudnn.benchmark=False;torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False;device=torch.device("cuda" if torch.cuda.is_available() else "cpu");data={task:_load_task(bundle,task,device) for task in TASKS}
 output.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(dir=output.parent,prefix="round671-training-") as td:
  temp=Path(td);models=[];started=time.perf_counter()
  for spec in policy["models"]:models.append(_train_one(spec,data,policy,device,temp))
  result={"schema":"worldmodel.round671.development-training-certificate.v1","round":671,"gate":6,"status":"training_complete","gate5_evidence_identity":gate5["evidence_identity"],"development_tensorization_evidence_identity":tensor["evidence_identity"],"development_tensor_bundle_receipt_id":manifest["development_tensor_bundle_receipt_id"],"device_type":device.type,"torch_version":torch.__version__,"cublas_workspace_config":os.environ.get("CUBLAS_WORKSPACE_CONFIG"),"model_count":len(models),"models":models,"optimizer_steps_completed":sum(x["optimizer_steps"] for x in models),"expected_optimizer_steps":14200,"preflight_failed_launch_count":policy["preflight_history"]["failed_launch_count"],"preflight_failed_optimizer_steps":policy["preflight_history"]["optimizer_steps_completed"],"optimizer_retry_count":0,"checkpoint_selection_performed":False,"early_stopping_performed":False,"normalization_fitted_from_development_train_only":True,"calibration_targets_opened":False,"protected_targets_opened":False,"training_executed":True,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False,"elapsed_seconds":time.perf_counter()-started};result["development_training_receipt_id"]=hashlib.sha256(canonical(result)).hexdigest();(temp/"training-certificate.json").write_bytes(canonical(result))
  shutil.copytree(temp,output)
 return json.loads((output/"training-certificate.json").read_text())
__all__=["MultitaskTrainingExecutionError","execute"]
