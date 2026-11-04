"""Configuration-only, zero-step PyTorch binding for the body-conditioned core."""

from __future__ import annotations

import hashlib
import json
import math
import shutil
from pathlib import Path
from typing import Any, Mapping

import torch
from safetensors.torch import load as safe_load, save as safe_save

from .body_conditioned_physics_graph import BodyConditionedPhysicsGraphCore, PhysicsGraphConfig
from .contracts import ContractValidationError

SCHEMA="worldmodel.body-conditioned-training-job.v1"
FAMILY="body-conditioned-physics-graph-core"
AUTHORITY={"training_executed":False,"evaluated":False,"simulation_eligible":False,"hardware_approved":False,"execution_authorized":False}
ROOT=Path(__file__).resolve().parents[1]


def _bytes(value:Any)->bytes:return (json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
def _sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def _load(path:Path)->Mapping[str,Any]:
    try:value=json.loads(path.read_text(encoding="utf-8"))
    except (OSError,json.JSONDecodeError) as exc:raise ContractValidationError("training job is unreadable") from exc
    if not isinstance(value,dict):raise ContractValidationError("training job root differs")
    return value


def _validate_job(job:Mapping[str,Any])->None:
    if set(job)!={"schema","job_id","model","tensor_contract","loss","optimizer","determinism","serialization","authority"} or job["schema"]!=SCHEMA or not isinstance(job["job_id"],str) or not job["job_id"]:raise ContractValidationError("training job identity differs")
    model=job["model"]
    if set(model)!={"family","hidden_dimension","message_layers","type_count","epistemic_member_id","analytic_proposal_required"} or model["family"]!=FAMILY or model["analytic_proposal_required"] is not True:raise ContractValidationError("model family or analytic composition differs")
    if any(not isinstance(model[x],int) or isinstance(model[x],bool) for x in ("hidden_dimension","message_layers","type_count","epistemic_member_id")):raise ContractValidationError("model dimensions differ")
    expected={"bodies":16,"relations":64,"joints":32,"contacts":32,"action_channels":32,"goal_channels":16,"body_features":24,"relation_features":13,"joint_features":10,"contact_features":14}
    if job["tensor_contract"]!=expected:raise ContractValidationError("tensor contract differs")
    if job["loss"]!={"next_state":"masked_mean_squared_error","contact_mode":"masked_cross_entropy","constraint":"masked_binary_cross_entropy","aleatoric":"heteroscedastic_scale_regularizer"}:raise ContractValidationError("loss contract differs")
    optimizer=job["optimizer"]
    if set(optimizer)!={"id","learning_rate","betas","epsilon","weight_decay","gradient_norm_clip"} or optimizer["id"]!="adamw" or optimizer["betas"]!=[0.9,0.999] or any(not isinstance(optimizer[x],(int,float)) or isinstance(optimizer[x],bool) or not math.isfinite(optimizer[x]) or optimizer[x]<=0 for x in ("learning_rate","epsilon","weight_decay","gradient_norm_clip")):raise ContractValidationError("optimizer contract differs")
    if set(job["determinism"])!={"initialization_seed"} or not isinstance(job["determinism"]["initialization_seed"],int) or job["determinism"]["initialization_seed"]<0 or job["serialization"]!="safetensors" or job["authority"]!=AUTHORITY:raise ContractValidationError("determinism, serialization, or authority differs")


def _probe_tensors()->tuple[dict[str,torch.Tensor],torch.Tensor]:
    b=2;t={
      "body":torch.zeros((b,16,24)),"body_type":torch.zeros((b,16),dtype=torch.int64),"body_mask":torch.zeros((b,16),dtype=torch.bool),
      "relation":torch.zeros((b,64,13)),"relation_index":torch.zeros((b,64,2),dtype=torch.int64),"relation_type":torch.zeros((b,64),dtype=torch.int64),"relation_mask":torch.zeros((b,64),dtype=torch.bool),
      "joint":torch.zeros((b,32,10)),"joint_index":torch.zeros((b,32,2),dtype=torch.int64),"joint_type":torch.zeros((b,32),dtype=torch.int64),"joint_mask":torch.zeros((b,32),dtype=torch.bool),
      "contact":torch.zeros((b,32,14)),"contact_index":torch.zeros((b,32,2),dtype=torch.int64),"contact_mask":torch.zeros((b,32),dtype=torch.bool),
      "goal":torch.zeros((b,16)),"goal_mask":torch.zeros((b,16),dtype=torch.bool),"action":torch.zeros((b,32)),"action_mask":torch.zeros((b,32),dtype=torch.bool),"duration_s":torch.full((b,1),0.02),
    }
    t["body_mask"][:,:2]=True;t["body"][:,:2,3:7]=torch.tensor([0.,0.,0.,1.]);t["body"][:,0,13]=1.;t["body"][:,1,13]=2.;t["body_type"][:,1]=1
    t["relation_mask"][:,0]=True;t["relation_index"][:,0]=torch.tensor([0,1]);t["relation"][:,0,3:7]=torch.tensor([0.,0.,0.,1.])
    t["joint_mask"][:,0]=True;t["joint_index"][:,0]=torch.tensor([0,1]);t["joint"][:,0,0]=1.;t["joint_type"][:,0]=1
    t["contact_mask"][:,0]=True;t["contact_index"][:,0]=torch.tensor([0,1]);t["contact"][:,0,5]=1.;t["action_mask"][:,0]=True;t["goal_mask"][:,0]=True
    return t,t["body"][...,:13].clone()


def bind_body_conditioned_training_job(job_path:Path,output_directory:Path)->dict[str,Any]:
    job_path=job_path.resolve();job=_load(job_path);_validate_job(job);model_cfg=job["model"]
    config=PhysicsGraphConfig(hidden_dimension=model_cfg["hidden_dimension"],message_layers=model_cfg["message_layers"],type_count=model_cfg["type_count"],epistemic_member_id=model_cfg["epistemic_member_id"])
    model=BodyConditionedPhysicsGraphCore(config);model.deterministic_initialize(job["determinism"]["initialization_seed"]);model.train()
    optimizer_cfg=job["optimizer"];optimizer=torch.optim.AdamW(model.parameters(),lr=optimizer_cfg["learning_rate"],betas=tuple(optimizer_cfg["betas"]),eps=optimizer_cfg["epsilon"],weight_decay=optimizer_cfg["weight_decay"])
    tensors,analytic=_probe_tensors();output=model(tensors,analytic);floating=[v for v in output.values() if torch.is_floating_point(v)];loss=sum(v.square().mean() for v in floating);loss.backward()
    gradients=[p.grad for p in model.parameters() if p.requires_grad]
    if not math.isfinite(float(loss.detach())) or not gradients or any(g is None or not bool(torch.isfinite(g).all()) for g in gradients):raise ContractValidationError("forward/backward shape probe failed")
    shapes={name:list(value.shape) for name,value in output.items()};model.zero_grad(set_to_none=True)
    if optimizer.state_dict()["state"]:raise ContractValidationError("optimizer advanced during probe")
    state={name:value.detach().cpu().contiguous() for name,value in sorted(model.state_dict().items())};checkpoint=safe_save(state);roundtrip=safe_load(checkpoint)
    if set(roundtrip)!=set(state) or any(not torch.equal(roundtrip[k],state[k]) for k in state):raise ContractValidationError("SafeTensors round trip differs")
    scientific={"schema":"worldmodel.body-conditioned-pytorch-binding.v1","job_id":job["job_id"],"job_sha256":_sha(job_path),"model_family":FAMILY,"framework":"pytorch","parameter_count":sum(p.numel() for p in model.parameters()),"state_tensor_count":len(state),"probe":{"batch_size":2,"forward_calls":1,"backward_calls":1,"optimizer_steps":0,"dataset_rows_consumed":0,"loss_finite":True,"output_shapes":shapes},"checkpoint":{"file":"initialized_model.safetensors","sha256":hashlib.sha256(checkpoint).hexdigest(),"initialized_only":True,"trained_weights":False},"authority":AUTHORITY}
    binding_id=hashlib.sha256(_bytes(scientific)).hexdigest();binding={**scientific,"binding_id":binding_id};status={"configured_without_code_edits":True,"framework_bound":True,"forward_probe_verified":True,"backward_shape_probe_verified":True,"safetensors_roundtrip_verified":True,"dataset_rows_consumed":0,"optimizer_steps":0,"training_calls":0,**AUTHORITY}
    output_directory=output_directory.resolve()
    if output_directory!=ROOT and ROOT not in output_directory.parents:raise ContractValidationError("output escapes workspace")
    if output_directory.exists():raise ContractValidationError("output already exists")
    files={"job.json":job_path.read_bytes(),"binding.json":_bytes(binding),"status.json":_bytes(status),"initialized_model.safetensors":checkpoint};temporary=output_directory.with_name(output_directory.name+".tmp-"+binding_id[:16])
    if temporary.exists():raise ContractValidationError("temporary output exists")
    try:
      temporary.mkdir(parents=True)
      for name,data in files.items():(temporary/name).write_bytes(data)
      manifest={"schema":"worldmodel.body-conditioned-pytorch-binding-manifest.v1","binding_id":binding_id,"files":{name:_sha(temporary/name) for name in sorted(files)}};(temporary/"artifact_manifest.json").write_bytes(_bytes(manifest));temporary.rename(output_directory)
    except Exception:
      if temporary.exists():shutil.rmtree(temporary)
      raise
    return inspect_body_conditioned_training_binding(output_directory)


def inspect_body_conditioned_training_binding(directory:Path)->dict[str,Any]:
    directory=directory.resolve();manifest=_load(directory/"artifact_manifest.json")
    if set(manifest)!={"schema","binding_id","files"} or manifest["schema"]!="worldmodel.body-conditioned-pytorch-binding-manifest.v1" or manifest["files"]!={p.name:_sha(p) for p in directory.iterdir() if p.name!="artifact_manifest.json"}:raise ContractValidationError("binding manifest differs")
    binding=_load(directory/"binding.json");status=_load(directory/"status.json");job=_load(directory/"job.json");_validate_job(job)
    try:tensors=safe_load((directory/"initialized_model.safetensors").read_bytes())
    except Exception as exc:raise ContractValidationError("checkpoint is unreadable") from exc
    if binding.get("binding_id")!=manifest["binding_id"] or binding["checkpoint"]["sha256"]!=_sha(directory/"initialized_model.safetensors") or len(tensors)!=binding["state_tensor_count"] or binding["job_sha256"]!=_sha(directory/"job.json"):raise ContractValidationError("binding lineage differs")
    if status.get("dataset_rows_consumed")!=0 or status.get("optimizer_steps")!=0 or status.get("training_calls")!=0 or status.get("training_executed") or any(status.get(x) for x in ("evaluated","simulation_eligible","hardware_approved","execution_authorized")):raise ContractValidationError("zero-step authority exceeded")
    return {"binding_id":manifest["binding_id"],"parameter_count":binding["parameter_count"],"state_tensor_count":binding["state_tensor_count"],"checkpoint_sha256":binding["checkpoint"]["sha256"],"probe":binding["probe"],"status":status}


__all__=["bind_body_conditioned_training_job","inspect_body_conditioned_training_binding"]
