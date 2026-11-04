from __future__ import annotations

import argparse, hashlib, json, platform, time
from pathlib import Path

import numpy as np
import torch

from src.round678_baseline_training import DevelopmentTensorStore, behavior_cloning_loss, tdmpc2_losses
from src.round678_comparison_providers import TASKS
from src.round678_task_policy_adapter import TaskPolicyArchitectureAdapter
from src.round678_tdmpc2_adapter import TDMPC2ArchitectureAdapter

ROOT=Path(__file__).resolve().parent; CAMPAIGN=ROOT/"specs/round678_baseline_training_campaign.json"; PREFLIGHT=ROOT/"build-round678-comparison/baseline-training-runner-preflight.json"
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def canonical(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()
def authorization(path,run_id,steps):
 a=json.loads(path.read_text());expected={"schema","authorized","one_use","run_id","maximum_optimizer_steps","campaign_sha256","runner_sha256","preflight_evidence_id","training_tensor_sha256"}
 if set(a)!=expected or a["schema"]!="worldmodel.round678.baseline-run-authorization.v1" or a["authorized"] is not True or a["one_use"] is not True or a["run_id"]!=run_id or a["maximum_optimizer_steps"]!=steps or a["campaign_sha256"]!=sha(CAMPAIGN) or a["runner_sha256"]!=sha(Path(__file__)) or a["preflight_evidence_id"]!=json.loads(PREFLIGHT.read_text())["evidence_id"] or a["training_tensor_sha256"]!=json.loads(CAMPAIGN.read_text())["training_tensor_sha256"]:raise ValueError("training authorization differs")
 return a
def device_from(name):
 d=torch.device(name)
 if d.type=="cuda" and not torch.cuda.is_available():raise RuntimeError("authorized CUDA device unavailable; silent CPU fallback forbidden")
 return d
def save_result(out,run_id,model,state,metrics,resources,auth):
 out.mkdir(parents=True,exist_ok=False);checkpoint=out/"terminal-checkpoint.pt";torch.save(state,checkpoint);trace=out/"training-metrics.json";trace.write_text(json.dumps(metrics,separators=(",",":"))+"\n")
 result={"schema":"worldmodel.round678.baseline-training-result.v1","run_id":run_id,"status":"completed_terminal_checkpoint","optimizer_steps":len(metrics),"training_metrics_path":str(trace.relative_to(ROOT)),"training_metrics_sha256":sha(trace),"training_metrics_row_count":len(metrics),"terminal_metrics":metrics[-1],"all_metrics_finite":all(np.isfinite(list(row.values())).all() for row in metrics),"checkpoint_path":str(checkpoint.relative_to(ROOT)),"checkpoint_sha256":sha(checkpoint),"terminal_checkpoint_bytes":checkpoint.stat().st_size,"resources":resources,"authorization_sha256":sha(auth),"retry_count":0,"calibration_or_protected_access":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};result["result_id"]=hashlib.sha256(canonical(result)).hexdigest();(out/"terminal-result.json").write_text(json.dumps(result,indent=2)+"\n");return result
def train_td(campaign,run,store,device,out,auth_path):
 seed=run["seed"];torch.manual_seed(seed);np.random.seed(seed);adapter=TDMPC2ArchitectureAdapter(ROOT,seed=seed);adapter.model.to(device);cfg=adapter.cfg
 optim=torch.optim.Adam([{"params":adapter.model._encoder.parameters(),"lr":3e-4*.3},{"params":adapter.model._dynamics.parameters()},{"params":adapter.model._reward.parameters()},{"params":adapter.model._Qs.parameters()},{"params":adapter.model._task_emb.parameters()}],lr=3e-4);pi_optim=torch.optim.Adam(adapter.model._pi.parameters(),lr=3e-4,eps=1e-5)
 metrics=[];started=time.perf_counter();peak=0
 for step in range(run["optimizer_steps"]):
  b=store.sequence_batch(seed=seed,batch_size=run["batch_size"],horizon=run["sequence_horizon"],draw=step);b=type(b)(*(x.to(device) if isinstance(x,torch.Tensor) else x for x in (b.observation,b.action,b.utility,b.terminated,b.task,b.starts)))
  losses=tdmpc2_losses(adapter,b);optim.zero_grad(set_to_none=True);losses["model_loss"].backward();grad=float(torch.nn.utils.clip_grad_norm_(adapter.model.parameters(),20));optim.step()
  pi_optim.zero_grad(set_to_none=True);pi_loss=tdmpc2_losses(adapter,b)["policy_loss"];pi_loss.backward();pi_grad=float(torch.nn.utils.clip_grad_norm_(adapter.model._pi.parameters(),20));pi_optim.step();adapter.model.soft_update_target_Q()
  row={"step":step+1,"model_loss":float(losses["model_loss"].detach()),"policy_loss":float(pi_loss.detach()),"model_grad_norm":grad,"policy_grad_norm":pi_grad};
  if not np.isfinite(list(row.values())).all():raise FloatingPointError("nonfinite TD-MPC2 training metric")
  metrics.append(row);peak=max(peak,torch.cuda.max_memory_allocated(device) if device.type=="cuda" else 0)
 elapsed=time.perf_counter()-started;resources={"trainable_parameter_count":adapter.trainable_parameter_count,"optimizer_steps":run["optimizer_steps"],"transition_examples_consumed":run["optimizer_steps"]*run["batch_size"]*run["sequence_horizon"],"accelerator_model":torch.cuda.get_device_name(device) if device.type=="cuda" else platform.processor() or "cpu","accelerator_time_seconds":elapsed if device.type=="cuda" else 0.0,"wall_time_seconds":elapsed,"peak_accelerator_memory_bytes":peak}
 state={"model_state_dict":adapter.model.state_dict(),"seed":seed,"campaign_sha256":sha(CAMPAIGN),"training_tensor_sha256":campaign["training_tensor_sha256"],"optimizer_steps":run["optimizer_steps"]};return save_result(out,run["run_id"],adapter.model,state,metrics,resources,auth_path)
def train_policy(campaign,run,store,device,out,auth_path):
 task=run["task"];task_index=TASKS.index(task);seed=run["seed"];torch.manual_seed(seed);np.random.seed(seed);adapter=TaskPolicyArchitectureAdapter(seed=seed);model=adapter.policies[task].to(device);optim=torch.optim.AdamW(model.parameters(),lr=3e-4,weight_decay=1e-5,betas=(.9,.999),eps=1e-8);metrics=[];started=time.perf_counter();peak=0
 for step in range(run["optimizer_steps"]):
  obs,target,_=store.policy_batch(task=task_index,seed=seed,batch_size=campaign["task_policies"]["batch_size"],draw=step);obs=obs.to(device);target=target.to(device);optim.zero_grad(set_to_none=True);loss=behavior_cloning_loss(adapter,task,obs,target);loss.backward();grad=float(torch.nn.utils.clip_grad_norm_(model.parameters(),20));optim.step();row={"step":step+1,"loss":float(loss.detach()),"grad_norm":grad};
  if not np.isfinite(list(row.values())).all():raise FloatingPointError("nonfinite policy training metric")
  metrics.append(row);peak=max(peak,torch.cuda.max_memory_allocated(device) if device.type=="cuda" else 0)
 elapsed=time.perf_counter()-started;resources={"trainable_parameter_count":sum(p.numel() for p in model.parameters()),"optimizer_steps":run["optimizer_steps"],"transition_examples_consumed":run["optimizer_steps"]*campaign["task_policies"]["batch_size"],"accelerator_model":torch.cuda.get_device_name(device) if device.type=="cuda" else platform.processor() or "cpu","accelerator_time_seconds":elapsed if device.type=="cuda" else 0.0,"wall_time_seconds":elapsed,"peak_accelerator_memory_bytes":peak};state={"task":task,"model_state_dict":model.state_dict(),"seed":seed,"campaign_sha256":sha(CAMPAIGN),"training_tensor_sha256":campaign["training_tensor_sha256"],"optimizer_steps":run["optimizer_steps"]};return save_result(out,run["run_id"],model,state,metrics,resources,auth_path)
def main():
 parser=argparse.ArgumentParser();parser.add_argument("--run-id",required=True);parser.add_argument("--authorization",type=Path,required=True);parser.add_argument("--device",default="cuda:0");args=parser.parse_args();campaign=json.loads(CAMPAIGN.read_text());td=campaign["tdmpc2"];runs=[td]+campaign["task_policies"]["runs"];run=next((x for x in runs if x["run_id"]==args.run_id),None)
 if run is None:raise ValueError("unknown frozen run id")
 authorization(args.authorization,args.run_id,run["optimizer_steps"]);out=ROOT/"build-round678-training/runs"/args.run_id
 if out.exists():raise FileExistsError("one-use run output already exists")
 store=DevelopmentTensorStore(ROOT/campaign["training_tensor_artifact"]);result=train_td(campaign,run,store,device_from(args.device),out,args.authorization) if args.run_id==td["run_id"] else train_policy(campaign,run,store,device_from(args.device),out,args.authorization);print(json.dumps(result,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
