"""Bind a trainer spec to PyTorch at initialization/probe time without training."""
from __future__ import annotations
import hashlib,importlib.metadata,json,math,shutil
from pathlib import Path
from typing import Any,Mapping
import torch
from torch import nn
from safetensors.torch import load as safe_load,save as safe_save
from .contracts import ContractValidationError
from .fit_execution_envelope import FALSE_AUTHORITY,_bytes,_load,_package,_sha
from .trainer_adapter_spec import inspect_trainer_adapter_spec
from .training_worker_protocol import ROOT

class AdapterModule(nn.Module):
 def __init__(self,input_dimension:int,hidden:list[int],output_dimension:int,layer_norm:bool):
  super().__init__();layers:list[nn.Module]=[];previous=input_dimension
  for width in hidden:
   layers.append(nn.Linear(previous,width));
   if layer_norm:layers.append(nn.LayerNorm(width))
   layers.append(nn.SiLU());previous=width
  layers.append(nn.Linear(previous,output_dimension));self.network=nn.Sequential(*layers)
 def forward(self,x:torch.Tensor)->torch.Tensor:return self.network(x)
def _initialize(module:nn.Module,seed:int)->None:
 torch.manual_seed(seed);torch.use_deterministic_algorithms(True)
 with torch.no_grad():
  for item in module.modules():
   if isinstance(item,nn.Linear):nn.init.xavier_uniform_(item.weight);nn.init.zeros_(item.bias)
   elif isinstance(item,nn.LayerNorm):nn.init.ones_(item.weight);nn.init.zeros_(item.bias)
def _construct(spec:Mapping[str,Any])->tuple[AdapterModule,torch.optim.Optimizer,dict[str,Any]]:
 model=spec["model"];recipe=spec["recipe"]["id"]
 if spec["tensor_contract"].get("dtype")!="float32" or model.get("activation")!="silu" or model.get("parameter_initialization")!="seeded-xavier-uniform" or not isinstance(model.get("hidden_dimensions"),list) or not model["hidden_dimensions"] or not all(isinstance(x,int) and not isinstance(x,bool) and x>0 for x in model["hidden_dimensions"]):raise ContractValidationError("tensor or module construction contract unsupported")
 if recipe=="learned-physical-transition" and model["family"]=="mlp-direct-transition":output=5
 elif recipe=="hybrid-analytic-residual" and model["family"]=="mlp-bounded-analytic-residual" and spec.get("analytic_provider"):output=9
 else:raise ContractValidationError("trainer family or analytic binding unsupported")
 expected_input=spec["tensor_contract"]["inputs"]["state"][1]+spec["tensor_contract"]["inputs"]["action"][1]+(spec["tensor_contract"]["inputs"]["state"][1] if recipe=="hybrid-analytic-residual" else 0)
 if model.get("input_dimension")!=expected_input or model.get("layer_norm") is not True:raise ContractValidationError("module input dimension or normalization differs")
 module=AdapterModule(model["input_dimension"],model["hidden_dimensions"],output,model["layer_norm"]);seed=spec["determinism"]["random_seeds"][0];_initialize(module,seed);o=spec["optimizer"]
 if o.get("id")!="adamw" or set(o)!={"id","learning_rate","betas","epsilon","weight_decay","gradient_norm_clip","nonfinite_gradient_policy"}:raise ContractValidationError("optimizer contract unsupported")
 optimizer=torch.optim.AdamW(module.parameters(),lr=o["learning_rate"],betas=tuple(o["betas"]),eps=o["epsilon"],weight_decay=o["weight_decay"])
 return module,optimizer,{"seed":seed,"output_dimension":output}
def _probe(spec:Mapping[str,Any],module:AdapterModule)->dict[str,Any]:
 sd=spec["tensor_contract"]["inputs"]["state"][1];ad=spec["tensor_contract"]["inputs"]["action"][1];state=torch.zeros((2,sd),dtype=torch.float32);action=torch.zeros((2,ad),dtype=torch.float32);target=torch.zeros((2,sd),dtype=torch.float32);contact=torch.zeros((2,1),dtype=torch.float32)
 with torch.no_grad():
  if spec["recipe"]["id"]=="learned-physical-transition":
   raw=module(torch.cat((state,action),dim=1));next_state,logit=raw[:,:sd],raw[:,sd:sd+1];loss=torch.mean((next_state-target)**2)+0.25*nn.functional.binary_cross_entropy_with_logits(logit,contact);outputs={"next_state_mean":[2,sd],"contact_logit":[2,1]}
  else:
   analytic=torch.stack((state[:,0]+action[:,0],state[:,1]+action[:,1],state[:,2],state[:,3]),dim=1);raw=module(torch.cat((state,action,analytic),dim=1));residual=0.5*torch.tanh(raw[:,:sd]);log_scale=raw[:,sd:2*sd];logit=raw[:,2*sd:2*sd+1];prediction=analytic+residual;loss=torch.mean(torch.sum(torch.exp(-2*log_scale)*(target-prediction)**2+2*log_scale,dim=1))+0.25*nn.functional.binary_cross_entropy_with_logits(-6.0+logit,contact);outputs={"raw_residual":[2,sd],"residual_log_scale":[2,sd],"contact_residual_logit":[2,1],"analytic_next_state":[2,sd]}
 if not math.isfinite(float(loss)):raise ContractValidationError("synthetic conformance loss nonfinite")
 return {"batch_size":2,"input_shapes":{"state":[2,sd],"action":[2,ad]},"output_shapes":outputs,"loss_finite":True,"synthetic_loss":float(loss),"dataset_rows_consumed":0,"backward_calls":0,"optimizer_steps":0}
def bind_pytorch_trainer_adapter(spec_package:Path,output_directory:Path)->dict[str,Any]:
 manifest,manifest_hash=_package(spec_package,"worldmodel-trainer-adapter-spec-manifest/1.0","trainer_spec_id","trainer spec");inspect_trainer_adapter_spec(spec_package);spec=_load(spec_package.resolve()/"trainer_adapter_spec.json","trainer spec")
 if manifest["trainer_spec_id"]!=spec.get("trainer_spec_id") or spec["status"]["execution_available"] or spec["status"]["framework_bound"] or spec["authority"]!=FALSE_AUTHORITY:raise ContractValidationError("trainer spec not eligible for conformance binding")
 try:module,optimizer,construction=_construct(spec);probe=_probe(spec,module)
 except (KeyError,TypeError,ValueError,RuntimeError) as e:raise ContractValidationError("PyTorch construction or probe failed") from e
 tensors={name:value.detach().cpu().contiguous() for name,value in sorted(module.state_dict().items())};checkpoint_bytes=safe_save(tensors);roundtrip=safe_load(checkpoint_bytes)
 if set(roundtrip)!=set(tensors) or any(roundtrip[k].shape!=tensors[k].shape or roundtrip[k].dtype!=tensors[k].dtype or not torch.equal(roundtrip[k],tensors[k]) for k in tensors):raise ContractValidationError("SafeTensors round trip differs")
 optimizer_state=optimizer.state_dict()
 if optimizer_state["state"] or any(group.get("step",0) for group in optimizer_state["param_groups"]):raise ContractValidationError("optimizer unexpectedly advanced")
 framework={"id":"pytorch","version":torch.__version__,"safetensors_version":importlib.metadata.version("safetensors"),"device":"cpu","dtype":"float32","deterministic_algorithms":True}
 scientific={"schema_version":"worldmodel-pytorch-trainer-binding/1.0","trainer_spec_id":spec["trainer_spec_id"],"trainer_spec_manifest_sha256":manifest_hash,"job_id":spec["job_id"],"recipe":spec["recipe"],"framework":framework,"module":{"class":"AdapterModule","parameter_count":sum(p.numel() for p in module.parameters()),"state_tensor_count":len(tensors),"output_dimension":construction["output_dimension"]},"optimizer":{"id":"adamw","initialized":True,"state_entries":0,"optimizer_steps":0,"hyperparameters":spec["optimizer"]},"probe":probe,"checkpoint":{"file":"initialized_model.safetensors","sha256":hashlib.sha256(checkpoint_bytes).hexdigest(),"format":"safetensors","initialized_only":True,"trained_weights":False},"authority":FALSE_AUTHORITY}
 binding_id=hashlib.sha256(_bytes(scientific)).hexdigest()[:16];binding={**scientific,"binding_id":binding_id};status={"framework_bound":True,"construction_verified":True,"forward_probe_verified":True,"checkpoint_roundtrip_verified":True,"execution_available":False,"initialized_parameters_only":True,"dataset_rows_consumed":0,"backward_calls":0,"optimizer_steps":0,"training_calls":0,**FALSE_AUTHORITY}
 optimizer_record={"schema_version":"worldmodel-initial-optimizer-state/1.0","binding_id":binding_id,"optimizer":"adamw","state_entries":0,"optimizer_steps":0,"param_group_count":len(optimizer_state["param_groups"]),"hyperparameters":spec["optimizer"],"executable_state":False}
 report={"schema_version":"worldmodel-pytorch-adapter-conformance/1.0","binding_id":binding_id,"real_framework_imported":True,"module_constructed":True,"loss_probe_finite":True,"shape_contract_verified":True,"analytic_composition_verified":spec["recipe"]["id"]=="hybrid-analytic-residual","safetensors_roundtrip":True,"dataset_rows_consumed":0,"backward_calls":0,"optimizer_steps":0,"training_calls":0};output=output_directory.resolve()
 if output!=ROOT.resolve() and ROOT.resolve() not in output.parents:raise ContractValidationError("output escapes workspace")
 if output.exists():raise ContractValidationError("output already exists")
 files={"pytorch_binding.json":_bytes(binding),"initialized_model.safetensors":checkpoint_bytes,"optimizer_state.json":_bytes(optimizer_record),"conformance_report.json":_bytes(report),"status.json":_bytes(status)};temp=output.with_name(output.name+f".tmp-{binding_id}")
 if temp.exists():raise ContractValidationError("temporary output exists")
 try:
  temp.mkdir(parents=True)
  for name,data in files.items():(temp/name).write_bytes(data)
  out_manifest={"schema_version":"worldmodel-pytorch-trainer-binding-manifest/1.0","binding_id":binding_id,"files":{n:_sha(temp/n) for n in sorted(files)}};(temp/"artifact_manifest.json").write_bytes(_bytes(out_manifest));temp.rename(output)
 except Exception:
  if temp.exists():shutil.rmtree(temp)
  raise
 return inspect_pytorch_trainer_adapter(output)
def inspect_pytorch_trainer_adapter(output_directory:Path)->dict[str,Any]:
 p=output_directory.resolve();m,mh=_package(p,"worldmodel-pytorch-trainer-binding-manifest/1.0","binding_id","PyTorch binding");b=_load(p/"pytorch_binding.json","PyTorch binding");s=_load(p/"status.json","status");o=_load(p/"optimizer_state.json","optimizer state");report=_load(p/"conformance_report.json","conformance report")
 try:tensors=safe_load((p/"initialized_model.safetensors").read_bytes())
 except Exception as e:raise ContractValidationError("SafeTensors checkpoint unreadable") from e
 if b.get("binding_id")!=m["binding_id"] or b["checkpoint"]["sha256"]!=_sha(p/"initialized_model.safetensors") or len(tensors)!=b["module"]["state_tensor_count"]:raise ContractValidationError("PyTorch binding lineage or tensors differ")
 if not s.get("initialized_parameters_only") or s.get("dataset_rows_consumed")!=0 or s.get("backward_calls")!=0 or s.get("optimizer_steps")!=0 or s.get("training_calls")!=0 or s.get("execution_available") or any(s.get(x) for x in FALSE_AUTHORITY) or o.get("state_entries")!=0 or report.get("training_calls")!=0:raise ContractValidationError("PyTorch binding exceeded zero-step authority")
 return {"binding_id":m["binding_id"],"manifest_sha256":mh,"trainer_spec_id":b["trainer_spec_id"],"recipe":b["recipe"],"parameter_count":b["module"]["parameter_count"],"checkpoint_sha256":b["checkpoint"]["sha256"],"status":dict(s)}
__all__=["bind_pytorch_trainer_adapter","inspect_pytorch_trainer_adapter"]
