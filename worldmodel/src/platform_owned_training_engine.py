"""Platform-owned seven-term loss, gradient projection, and optimizer policy."""
from __future__ import annotations

import hashlib
import json
import math
import shutil
import tempfile
from pathlib import Path
from typing import Any, Mapping, Sequence

import torch
import torch.nn.functional as F
from torch import Tensor, nn

from .body_conditioned_causal_episode_manifest import canonical
from .builtin_physical_recurrent_model import BuiltinPhysicalRecurrentModel
from .contracts import ContractValidationError

FIELDS={"schema","engine_id","lineage","optimizer","scheduler","gradient_projection","execution","authority"}
OPTIMIZER={"name":"adamw","learning_rate":0.0003,"betas":[0.9,0.999],"epsilon":1e-8,"weight_decay":0.0001,"gradient_clip_norm":1.0}
SCHEDULER={"name":"linear-warmup-cosine-decay","warmup_steps":1000,"minimum_learning_rate_ratio":0.05,"total_steps_source":"training-job-configuration"}
PROJECTION={"algorithm":"cyclic-halfspace-projection","sweeps":64,"epsilon":1e-18,"protected_terms":["state_huber","relative_drift_hinge","uncertainty_sharpness_hinge","counterfactual_effect_mse"],"require_nonnegative_projected_dot":True}
EXECUTION={"nonfinite_policy":"reject-batch-before-step","masked_reduction":"causal-group-then-batch-mean","automatic_mixed_precision":False,"deterministic_algorithms":True,"checkpoint_after_optimizer_step":True}
AUTHORITY={"platform_owned":True,"user_loss_code_required":False,"user_optimizer_code_required":False,"gradient_probe_permitted":True,"optimizer_steps_permitted":False,"checkpoint_writes_permitted":False,"training_execution_permitted":False,"hardware_dispatch_permitted":False,"deployment_approved":False,"physical_execution_authorized":False}

def reject(condition:bool,message:str)->None:
    if condition:raise ContractValidationError(message)
def load(path:Path)->dict[str,Any]:
    try:value=json.loads(path.read_text())
    except (OSError,json.JSONDecodeError) as exc:raise ContractValidationError("training engine input is unreadable") from exc
    reject(not isinstance(value,dict),"training engine input root differs");return value
def sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()

def validate_engine(raw:Mapping[str,Any],architecture:Mapping[str,Any],tensors:Mapping[str,Any],forward:Mapping[str,Any],objective:Mapping[str,Any])->dict[str,Any]:
    reject(not isinstance(raw,Mapping) or set(raw)!=FIELDS,"training engine fields differ")
    reject(raw.get("schema")!="worldmodel.platform-owned-training-engine.v1" or raw.get("engine_id")!="failure-directed-adamw-engine-v1","training engine identity differs")
    lineage=raw.get("lineage");expected={"builtin_architecture_id":architecture.get("builtin_architecture_id"),"canonical_tensor_bundle_id":tensors.get("canonical_tensor_bundle_id"),"forward_report_id":forward.get("forward_report_id"),"revision_objective_id":objective.get("revision_objective_id")}
    reject(lineage!=expected,"training engine lineage differs")
    reject(raw.get("optimizer")!=OPTIMIZER or raw.get("scheduler")!=SCHEDULER or raw.get("gradient_projection")!=PROJECTION or raw.get("execution")!=EXECUTION or raw.get("authority")!=AUTHORITY,"training engine contract differs")
    reject(objective.get("optimization",{}).get("gradient_clip_norm")!=OPTIMIZER["gradient_clip_norm"] or set(objective.get("loss_terms",{}))!=set(["state_huber","event_binary_cross_entropy","heteroscedastic_gaussian_nll","relative_drift_hinge","uncertainty_sharpness_hinge","selective_risk_pairwise_hinge","counterfactual_effect_mse"]),"training engine objective differs")
    reject(any(item.get("actual_training_executed") is not False for item in (architecture,tensors,forward,objective)),"training engine upstream state differs")
    return dict(raw)

def compute_losses(outputs:Mapping[str,Tensor],tensors:Mapping[str,Any],objective:Mapping[str,Any])->tuple[dict[str,Tensor],dict[str,Tensor]]:
    state=outputs["state_mean"];event_logits=outputs["event_logits_mean"];log_scale=outputs["aleatoric_log_scale_mean"];uncertainty=outputs["epistemic_radius"]
    target_state=torch.as_tensor(tensors["target_state"],dtype=torch.float64);target_event=torch.as_tensor(tensors["target_event"],dtype=torch.float64);mask=torch.as_tensor(tensors["target_mask"],dtype=torch.float64)
    reject(state.shape!=target_state.shape or event_logits.shape!=target_event.shape or list(state.shape)!=[2,2,3,4],"training engine tensor shapes differ")
    hw=torch.tensor(objective["horizon_weights"],dtype=torch.float64).view(1,1,3,1);sw=torch.tensor(objective["state_weights"],dtype=torch.float64).view(1,1,1,4);mask4=mask.unsqueeze(-1);denominator=(mask4*hw*sw).sum().clamp_min(1e-18)
    error=state-target_state;delta=float(objective["loss_terms"]["state_huber"]["delta"]);absolute=error.abs();huber=torch.where(absolute<=delta,0.5*error.square()/delta,absolute-0.5*delta);state_loss=(huber*mask4*hw*sw).sum()/denominator
    event_element=F.binary_cross_entropy_with_logits(event_logits,target_event,reduction="none");event_loss=(event_element*mask4*hw).sum()/(mask4.sum()*2).clamp_min(1e-18)
    minimum=float(objective["loss_terms"]["heteroscedastic_gaussian_nll"]["minimum_scale"]);scale=log_scale.exp().clamp_min(minimum);nll=0.5*((error/scale).square()+2*torch.log(scale));nll_loss=(nll*mask4*hw*sw).sum()/denominator
    sample_mse=(error.square()*sw).sum(dim=-1)/sw.sum();sample_error=torch.sqrt(sample_mse+1e-18);rmse=torch.sqrt((sample_mse*mask).sum(dim=(0,1))/mask.sum(dim=(0,1)).clamp_min(1)+1e-18);ratios=objective["loss_terms"]["relative_drift_hinge"]["maximum_ratios"];drift=F.relu(rmse[1]-float(ratios["1:4"])*rmse[0]).square()+F.relu(rmse[2]-float(ratios["1:8"])*rmse[0]).square()
    aleatoric_radius=torch.sqrt(scale.square().mean(dim=-1)+1e-18);total_radius=uncertainty+aleatoric_radius;limits=torch.tensor([objective["loss_terms"]["uncertainty_sharpness_hinge"]["maximum_radius_by_horizon"][str(h)] for h in tensors["horizons"]],dtype=torch.float64).view(1,1,3);uncertainty_loss=((F.relu(total_radius-limits).square()+F.relu(sample_error-total_radius).square())*mask).sum()/mask.sum().clamp_min(1)
    flat_error=sample_error.reshape(-1,3);flat_radius=total_radius.reshape(-1,3);rank=[];margin=float(objective["loss_terms"]["selective_risk_pairwise_hinge"]["margin"]);separation=float(objective["loss_terms"]["selective_risk_pairwise_hinge"]["minimum_error_separation"])
    for horizon in range(3):
        for first in range(flat_error.shape[0]):
            for second in range(flat_error.shape[0]):
                if float((flat_error[first,horizon]-flat_error[second,horizon]).detach())>separation:rank.append(F.relu(torch.tensor(margin,dtype=torch.float64)-(flat_radius[first,horizon]-flat_radius[second,horizon])))
    rank_loss=torch.stack(rank).mean() if rank else total_radius.sum()*0
    cf=[]
    for group in range(state.shape[0]):cf.append((((state[group,0]-state[group,1])-(target_state[group,0]-target_state[group,1])).square()*sw.squeeze(0).squeeze(0)).mean())
    counterfactual=torch.stack(cf).mean();raw={"state_huber":state_loss,"event_binary_cross_entropy":event_loss,"heteroscedastic_gaussian_nll":nll_loss,"relative_drift_hinge":drift,"uncertainty_sharpness_hinge":uncertainty_loss,"selective_risk_pairwise_hinge":rank_loss,"counterfactual_effect_mse":counterfactual};weighted={name:value*float(objective["loss_terms"][name]["weight"]) for name,value in raw.items()};total=sum(weighted.values());diagnostics={"rmse_h1":rmse[0],"rmse_h4":rmse[1],"rmse_h8":rmse[2],"mean_aleatoric_radius":aleatoric_radius.mean(),"mean_epistemic_radius":uncertainty.mean(),"mean_total_radius":total_radius.mean(),"selective_pair_count":torch.tensor(float(len(rank)),dtype=torch.float64),"total":total};return {**raw,**{f"weighted.{name}":value for name,value in weighted.items()}},diagnostics

def flatten_gradients(loss:Tensor,parameters:Sequence[nn.Parameter],retain_graph:bool)->Tensor:
    gradients=torch.autograd.grad(loss,parameters,retain_graph=retain_graph,allow_unused=True)
    return torch.cat([(torch.zeros_like(parameter) if gradient is None else gradient).reshape(-1) for parameter,gradient in zip(parameters,gradients)])

def project_gradient(primary:Tensor,constraints:Sequence[Tensor],sweeps:int=64,epsilon:float=1e-18)->Tensor:
    projected=primary.clone()
    for _ in range(sweeps):
        for constraint in constraints:
            norm=constraint.dot(constraint)
            if float(norm)>epsilon:
                dot=projected.dot(constraint)
                if float(dot)<0:projected=projected-dot/norm*constraint
    return projected

def compile_engine_report(raw:Mapping[str,Any],architecture:Mapping[str,Any],tensors:Mapping[str,Any],forward:Mapping[str,Any],objective:Mapping[str,Any])->dict[str,Any]:
    engine=validate_engine(raw,architecture,tensors,forward,objective);torch.use_deterministic_algorithms(True);model=BuiltinPhysicalRecurrentModel(architecture,{"dtype":"float64","device":"cpu","job_seed":640003,"residual_component_scales":[0.01,0.02,0.05,0.05],"aleatoric_log_scale_bounds":[-9.0,3.0],"event_logits_clamp":20.0,"deterministic_algorithms":True});model.train();outputs=model(tensors);losses,diagnostics=compute_losses(outputs,tensors,objective);parameters=list(model.parameters());total=diagnostics["total"]
    protected=[losses[name] for name in PROJECTION["protected_terms"]];constraint_gradients=[flatten_gradients(value,parameters,True) for value in protected];primary=flatten_gradients(total,parameters,False);reject(not torch.isfinite(primary).all() or any(not torch.isfinite(value).all() for value in constraint_gradients),"training engine gradients are nonfinite");projected=project_gradient(primary,constraint_gradients,PROJECTION["sweeps"],PROJECTION["epsilon"]);dots=[float(projected.dot(value)) for value in constraint_gradients];tolerance=1e-12*max(1.0,float(projected.norm()))*max([1.0,*[float(value.norm()) for value in constraint_gradients]]);reject(min(dots)<-tolerance,"training engine projection differs")
    optimizer=torch.optim.AdamW(model.parameters(),lr=OPTIMIZER["learning_rate"],betas=tuple(OPTIMIZER["betas"]),eps=OPTIMIZER["epsilon"],weight_decay=OPTIMIZER["weight_decay"]);report={"schema":"worldmodel.platform-owned-training-engine-report.v1","engine_id":engine["engine_id"],"builtin_architecture_id":architecture["builtin_architecture_id"],"canonical_tensor_bundle_id":tensors["canonical_tensor_bundle_id"],"forward_report_id":forward["forward_report_id"],"revision_objective_id":objective["revision_objective_id"],"losses":{name:float(value.detach()) for name,value in losses.items()},"diagnostics":{name:float(value.detach()) for name,value in diagnostics.items()},"all_seven_terms_present":len([name for name in losses if not name.startswith("weighted.")])==7,"parameter_gradient_elements":primary.numel(),"primary_gradient_l2":float(primary.norm()),"projected_gradient_l2":float(projected.norm()),"protected_projected_dots":dict(zip(PROJECTION["protected_terms"],dots)),"projection_tolerance":tolerance,"all_protected_terms_nonascending_under_negative_step":all(value>=-tolerance for value in dots),"optimizer_class":optimizer.__class__.__name__,"optimizer_state_entries":len(optimizer.state),"scheduler_policy":SCHEDULER,"platform_loss_implemented":True,"platform_optimizer_implemented":True,"user_loss_code_required":False,"user_optimizer_code_required":False,"gradient_probe_calls":1,"optimizer_steps":0,"checkpoint_writes":0,"actual_training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};report["engine_report_id"]=hashlib.sha256(canonical(report)).hexdigest();return report

def build_engine_report(source:Path,architecture_path:Path,tensors_path:Path,forward_path:Path,objective_path:Path,output:Path)->dict[str,Any]:
    report=compile_engine_report(load(source),load(architecture_path),load(tensors_path),load(forward_path),load(objective_path));output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent,prefix=output.name+".tmp-") as directory:
        temp=Path(directory);artifact=temp/"engine_report.json";artifact.write_bytes(canonical(report));manifest={"schema":"worldmodel.platform-owned-training-engine-package.v1","engine_report_id":report["engine_report_id"],"files":{"engine_report.json":sha(artifact)}};(temp/"artifact_manifest.json").write_bytes(canonical(manifest));
        if output.exists():shutil.rmtree(output)
        shutil.copytree(temp,output)
    return inspect_engine_report(output,source,architecture_path,tensors_path,forward_path,objective_path)
def inspect_engine_report(package:Path,source:Path,architecture_path:Path,tensors_path:Path,forward_path:Path,objective_path:Path)->dict[str,Any]:
    manifest,report=load(package/"artifact_manifest.json"),load(package/"engine_report.json");reject(manifest.get("schema")!="worldmodel.platform-owned-training-engine-package.v1" or set(manifest.get("files",{}))!={"engine_report.json"} or manifest["files"]["engine_report.json"]!=sha(package/"engine_report.json"),"training engine package differs");expected=compile_engine_report(load(source),load(architecture_path),load(tensors_path),load(forward_path),load(objective_path));reject(report!=expected or manifest.get("engine_report_id")!=expected["engine_report_id"],"training engine report differs");return {"package":manifest,"report":report}
__all__=["build_engine_report","compile_engine_report","compute_losses","inspect_engine_report","project_gradient","validate_engine"]
