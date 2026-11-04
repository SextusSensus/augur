"""Explicitly user-triggered PyTorch fit runtime. Importing or preflighting never trains."""
from __future__ import annotations
import hashlib,json,math,shutil
from pathlib import Path
from typing import Any
import torch
from torch import nn
from safetensors.torch import load as safe_load,save as safe_save
from .contracts import ContractValidationError
from .fit_execution_envelope import FALSE_AUTHORITY,_bytes,_load,_sha
from .pytorch_trainer_adapter import _construct
from .training_worker_protocol import ROOT
from .user_training_launch import CONFIRMATION,preflight_user_training_launch

def run_user_training_fit(launch_directory:Path,output_directory:Path,confirmation:str,epochs:int|None=None)->dict[str,Any]:
 if confirmation!=CONFIRMATION:raise ContractValidationError("explicit training confirmation missing or incorrect")
 preflight=preflight_user_training_launch(launch_directory);launch_dir=launch_directory.resolve();spec=_load(launch_dir/"trainer_adapter_spec.json","trainer spec");launch=_load(launch_dir/"training_launch.json","launch")
 maximum=launch["runtime"]["maximum_epochs"]
 if epochs is None:epochs=maximum
 if not isinstance(epochs,int) or isinstance(epochs,bool) or epochs<1 or epochs>maximum:raise ContractValidationError("training epoch request invalid")
 output=output_directory.resolve()
 if output!=ROOT.resolve() and ROOT.resolve() not in output.parents:raise ContractValidationError("training output escapes workspace")
 if output.exists():raise ContractValidationError("training output already exists")
 rows=[json.loads(x) for x in (launch_dir/"fit_rows.jsonl").read_text(encoding="utf-8").splitlines()];sd=spec["tensor_contract"]["inputs"]["state"][1];state=torch.tensor([r["state"] for r in rows],dtype=torch.float32);action=torch.tensor([r["action"] for r in rows],dtype=torch.float32);target=torch.tensor([r["next_state"] for r in rows],dtype=torch.float32);contact=torch.tensor([[float(r["contact"])] for r in rows],dtype=torch.float32)
 module,optimizer,_=_construct(spec);module.load_state_dict(safe_load((launch_dir/"initialized_model.safetensors").read_bytes()),strict=True);module.train();seed=spec["determinism"]["random_seeds"][0];generator=torch.Generator(device="cpu").manual_seed(seed);batch_size=spec["schedule"]["batch_size"];loss_value=float("nan");steps=0
 for _epoch in range(epochs):
  order=torch.randperm(len(rows),generator=generator)
  for start in range(0,len(rows),batch_size):
   index=order[start:start+batch_size];s,a,y,c=state[index],action[index],target[index],contact[index];optimizer.zero_grad(set_to_none=True)
   if spec["recipe"]["id"]=="learned-physical-transition":
    raw=module(torch.cat((s,a),dim=1));prediction,logit=raw[:,:sd],raw[:,sd:sd+1];loss=torch.mean((prediction-y)**2)+0.25*nn.functional.binary_cross_entropy_with_logits(logit,c)
   else:
    analytic=torch.stack((s[:,0]+a[:,0],s[:,1]+a[:,1],s[:,2],s[:,3]),dim=1);raw=module(torch.cat((s,a,analytic),dim=1));residual=0.5*torch.tanh(raw[:,:sd]);log_scale=raw[:,sd:2*sd];logit=raw[:,2*sd:2*sd+1];prediction=analytic+residual;loss=torch.mean(torch.sum(torch.exp(-2*log_scale)*(y-prediction)**2+2*log_scale,dim=1))+0.25*nn.functional.binary_cross_entropy_with_logits(-6.0+logit,c)
   if not torch.isfinite(loss):raise ContractValidationError("training loss became nonfinite")
   loss.backward();nn.utils.clip_grad_norm_(module.parameters(),spec["optimizer"]["gradient_norm_clip"]);optimizer.step();steps+=1;loss_value=float(loss.detach())
 tensors={name:value.detach().cpu().contiguous() for name,value in sorted(module.state_dict().items())};model_bytes=safe_save(tensors);scientific={"schema_version":"worldmodel-user-fit-result/1.0","launch_id":preflight["launch_id"],"job_id":launch["job_id"],"recipe":spec["recipe"],"epochs":epochs,"optimizer_steps":steps,"fit_rows_consumed":len(rows),"final_fit_loss":loss_value,"model_sha256":hashlib.sha256(model_bytes).hexdigest(),"authority":{"trained":True,"evaluated":False,"simulation_eligible":False,"hardware_approved":False,"execution_authorized":False}}
 result_id=hashlib.sha256(_bytes(scientific)).hexdigest()[:16];report={**scientific,"result_id":result_id};status={"trained":True,"evaluated":False,"simulation_eligible":False,"hardware_approved":False,"execution_authorized":False,"user_confirmation_verified":True,"fit_complete":True};files={"fit_result.json":_bytes(report),"trained_model.safetensors":model_bytes,"status.json":_bytes(status)};temp=output.with_name(output.name+f".tmp-{result_id}")
 if temp.exists():raise ContractValidationError("temporary training output exists")
 try:
  temp.mkdir(parents=True)
  for name,data in files.items():(temp/name).write_bytes(data)
  manifest={"schema_version":"worldmodel-user-fit-result-manifest/1.0","result_id":result_id,"files":{n:_sha(temp/n) for n in sorted(files)}};(temp/"artifact_manifest.json").write_bytes(_bytes(manifest));temp.rename(output)
 except Exception:
  if temp.exists():shutil.rmtree(temp)
  raise
 return {"result_id":result_id,"output":str(output),"epochs":epochs,"optimizer_steps":steps,"fit_rows_consumed":len(rows),"trained":True,"evaluated":False}
__all__=["run_user_training_fit"]
