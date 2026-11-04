"""Atomic non-executable post-step checkpoint and exact resume."""
from __future__ import annotations
import hashlib,json,shutil,tempfile
from pathlib import Path
from typing import Any,Mapping
import torch
from safetensors.torch import load as safe_load,save as safe_save
from .body_conditioned_causal_episode_manifest import canonical
from .builtin_physical_recurrent_model import BuiltinPhysicalRecurrentModel
from .contracts import ContractValidationError
from .platform_owned_bounded_optimizer_step import RUNTIME,parameter_digest
from .platform_owned_training_engine import OPTIMIZER

INITIAL_CHECKPOINT_ID="374c9a20f6048a60ba3b70410aff96f9db712eadea8335b373fe073eebcb9f2d"

def reject(condition:bool,message:str)->None:
    if condition:raise ContractValidationError(message)
def load(path:Path)->dict[str,Any]:
    try:value=json.loads(path.read_text(encoding="utf-8"))
    except (OSError,json.JSONDecodeError) as exc:raise ContractValidationError("post-step checkpoint input is unreadable") from exc
    reject(not isinstance(value,dict),"post-step checkpoint input root differs");return value
def sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()

def optimizer_tensors(model:BuiltinPhysicalRecurrentModel,optimizer:torch.optim.AdamW)->dict[str,torch.Tensor]:
    tensors={};named=dict(model.named_parameters());reject(set(named.values())!=set(optimizer.state),"checkpoint optimizer state coverage differs")
    for name,parameter in sorted(named.items()):
        state=optimizer.state[parameter];reject(set(state)!={"step","exp_avg","exp_avg_sq"},"checkpoint optimizer state fields differ")
        for key,value in state.items():tensors[name+"."+key]=value.detach().cpu().contiguous()
    return tensors

def optimizer_digest(model:BuiltinPhysicalRecurrentModel,optimizer:torch.optim.AdamW)->str:return hashlib.sha256(safe_save(optimizer_tensors(model,optimizer))).hexdigest()

def build_checkpoint(model:BuiltinPhysicalRecurrentModel,optimizer:torch.optim.AdamW,step_record:Mapping[str,Any],architecture:Mapping[str,Any],authorization:Mapping[str,Any],sampler_plan:Mapping[str,Any],output:Path)->dict[str,Any]:
    reject(step_record.get("optimizer_step_index")!=1 or step_record.get("mutated_weights_discarded") is not False,"checkpoint step state differs");reject(step_record.get("authorization_id")!=authorization.get("authorization_id") or step_record.get("sampler_plan_id")!=sampler_plan.get("sampler_plan_id"),"checkpoint lineage differs");reject(not authorization.get("checkpoint_writes_authorized"),"checkpoint write lacks authorization")
    model_bytes=safe_save({name:value.detach().cpu().contiguous() for name,value in model.state_dict().items()});opt_tensors=optimizer_tensors(model,optimizer);optimizer_bytes=safe_save(opt_tensors);sampler_state=dict(step_record["output_sampler_state"]);rng={"schema":"worldmodel.platform-owned-runtime-rng-state.v1","torch_cpu_rng_state_hex":torch.get_rng_state().numpy().tobytes().hex(),"job_seed":authorization["job_seed"],"deterministic_algorithms":torch.are_deterministic_algorithms_enabled()};optimizer_meta={"schema":"worldmodel.platform-owned-adamw-runtime-state.v1","step":1,"parameter_names":sorted(dict(model.named_parameters())),"hyperparameters":{"learning_rate":optimizer.param_groups[0]["lr"],"betas":list(optimizer.param_groups[0]["betas"]),"epsilon":optimizer.param_groups[0]["eps"],"weight_decay":optimizer.param_groups[0]["weight_decay"],"gradient_clip_norm":OPTIMIZER["gradient_clip_norm"]}}
    payload={"model.safetensors":hashlib.sha256(model_bytes).hexdigest(),"optimizer.safetensors":hashlib.sha256(optimizer_bytes).hexdigest(),"optimizer.json":hashlib.sha256(canonical(optimizer_meta)).hexdigest(),"sampler.json":hashlib.sha256(canonical(sampler_state)).hexdigest(),"rng.json":hashlib.sha256(canonical(rng)).hexdigest()};metadata={"schema":"worldmodel.platform-owned-post-step-checkpoint.v1","checkpoint_sequence":1,"optimizer_step":1,"parent_checkpoint_id":INITIAL_CHECKPOINT_ID,"authorization_id":authorization["authorization_id"],"sampler_plan_id":sampler_plan["sampler_plan_id"],"step_probe_id":step_record["step_probe_id"],"parameter_digest":parameter_digest(model),"optimizer_digest":hashlib.sha256(optimizer_bytes).hexdigest(),"payload_sha256":payload,"contract_probe_checkpoint_writes":1,"authentic_external_checkpoint_writes":0,"actual_external_training_claimed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};metadata["checkpoint_id"]=hashlib.sha256(canonical(metadata)).hexdigest();output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent,prefix=output.name+".tmp-") as directory:
        temp=Path(directory);(temp/"model.safetensors").write_bytes(model_bytes);(temp/"optimizer.safetensors").write_bytes(optimizer_bytes);(temp/"optimizer.json").write_bytes(canonical(optimizer_meta));(temp/"sampler.json").write_bytes(canonical(sampler_state));(temp/"rng.json").write_bytes(canonical(rng));(temp/"checkpoint.json").write_bytes(canonical(metadata));files={p.name:sha(p) for p in temp.iterdir()};manifest={"schema":"worldmodel.platform-owned-post-step-checkpoint-package.v1","checkpoint_id":metadata["checkpoint_id"],"files":files};(temp/"artifact_manifest.json").write_bytes(canonical(manifest))
        if output.exists():shutil.rmtree(output)
        shutil.copytree(temp,output)
    return inspect_checkpoint(output,architecture,authorization,sampler_plan)

def inspect_checkpoint(package:Path,architecture:Mapping[str,Any],authorization:Mapping[str,Any],sampler_plan:Mapping[str,Any],minimum_sequence:int=1)->dict[str,Any]:
    metadata,manifest=load(package/"checkpoint.json"),load(package/"artifact_manifest.json");required={"model.safetensors","optimizer.safetensors","optimizer.json","sampler.json","rng.json","checkpoint.json"};files={p.name:sha(p) for p in package.iterdir() if p.name!="artifact_manifest.json"};reject(set(files)!=required or manifest!={"schema":"worldmodel.platform-owned-post-step-checkpoint-package.v1","checkpoint_id":metadata.get("checkpoint_id"),"files":files},"post-step checkpoint manifest differs");identity={k:v for k,v in metadata.items() if k!="checkpoint_id"};reject(metadata.get("checkpoint_id")!=hashlib.sha256(canonical(identity)).hexdigest(),"post-step checkpoint identity differs");reject(metadata.get("checkpoint_sequence",-1)<minimum_sequence or metadata.get("parent_checkpoint_id")!=INITIAL_CHECKPOINT_ID,"post-step checkpoint rollback or parent differs");reject(metadata.get("authorization_id")!=authorization.get("authorization_id") or metadata.get("sampler_plan_id")!=sampler_plan.get("sampler_plan_id"),"post-step checkpoint lineage differs");reject(metadata.get("payload_sha256")!={name:files[name] for name in ("model.safetensors","optimizer.safetensors","optimizer.json","sampler.json","rng.json")},"post-step checkpoint payload lineage differs")
    try:model_state=safe_load((package/"model.safetensors").read_bytes());optimizer_state=safe_load((package/"optimizer.safetensors").read_bytes())
    except Exception as exc:raise ContractValidationError("post-step checkpoint tensors are unreadable") from exc
    reject(any(not torch.isfinite(value).all() for value in [*model_state.values(),*optimizer_state.values()]),"post-step checkpoint contains nonfinite tensors");model=BuiltinPhysicalRecurrentModel(architecture,RUNTIME);model.load_state_dict(model_state,strict=True);reject(parameter_digest(model)!=metadata["parameter_digest"],"post-step checkpoint model digest differs");optimizer_meta=load(package/"optimizer.json");optimizer=torch.optim.AdamW(model.parameters(),lr=optimizer_meta["hyperparameters"]["learning_rate"],betas=tuple(optimizer_meta["hyperparameters"]["betas"]),eps=optimizer_meta["hyperparameters"]["epsilon"],weight_decay=optimizer_meta["hyperparameters"]["weight_decay"]);named=dict(model.named_parameters());reject(optimizer_meta["parameter_names"]!=sorted(named),"post-step checkpoint parameter names differ")
    for name,parameter in named.items():optimizer.state[parameter]={key:optimizer_state[name+"."+key].to(parameter.device) for key in ("step","exp_avg","exp_avg_sq")}
    reject(optimizer_digest(model,optimizer)!=metadata["optimizer_digest"],"post-step checkpoint optimizer digest differs");rng=load(package/"rng.json");torch.set_rng_state(torch.frombuffer(bytearray.fromhex(rng["torch_cpu_rng_state_hex"]),dtype=torch.uint8).clone());sampler_state=load(package/"sampler.json");return {"metadata":metadata,"model":model,"optimizer":optimizer,"sampler_state":sampler_state,"resume_exact":True}

__all__=["INITIAL_CHECKPOINT_ID","build_checkpoint","inspect_checkpoint","optimizer_digest","optimizer_tensors"]
