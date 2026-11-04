"""Execute one bounded projected-gradient step under the Round 641 control plane."""
from __future__ import annotations
import hashlib,json,math,shutil,tempfile
from pathlib import Path
from typing import Any,Mapping
import torch
import torch.nn.functional as F
from torch import Tensor
from .body_conditioned_causal_episode_manifest import canonical
from .builtin_physical_recurrent_model import BuiltinPhysicalRecurrentModel
from .contracts import ContractValidationError
from .platform_owned_role_split_streaming_sampler import advance
from .platform_owned_training_engine import OPTIMIZER,PROJECTION,flatten_gradients,project_gradient

RUNTIME={"dtype":"float64","device":"cpu","job_seed":640003,"residual_component_scales":[0.01,0.02,0.05,0.05],"aleatoric_log_scale_bounds":[-9.0,3.0],"event_logits_clamp":20.0,"deterministic_algorithms":True}

def reject(condition:bool,message:str)->None:
    if condition:raise ContractValidationError(message)
def load(path:Path)->dict[str,Any]:
    try:value=json.loads(path.read_text(encoding="utf-8"))
    except (OSError,json.JSONDecodeError) as exc:raise ContractValidationError("optimizer step input is unreadable") from exc
    reject(not isinstance(value,dict),"optimizer step input root differs");return value
def sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()

def parameter_digest(model:BuiltinPhysicalRecurrentModel)->str:
    digest=hashlib.sha256()
    for name,value in sorted(model.state_dict().items()):digest.update(name.encode());digest.update(value.detach().cpu().contiguous().numpy().tobytes())
    return digest.hexdigest()

def learning_rate(step:int,total_steps:int)->float:
    reject(step<1 or total_steps<step,"optimizer scheduler step differs")
    base=float(OPTIMIZER["learning_rate"]);warmup=1000;minimum=0.05
    if step<=warmup:return base*step/warmup
    progress=(step-warmup)/max(1,total_steps-warmup);return base*(minimum+(1-minimum)*0.5*(1+math.cos(math.pi*progress)))

def compute_runtime_losses(outputs:Mapping[str,Tensor],tensors:Mapping[str,Any],objective:Mapping[str,Any])->tuple[dict[str,Tensor],dict[str,Tensor]]:
    state=outputs["state_mean"];event_logits=outputs["event_logits_mean"];log_scale=outputs["aleatoric_log_scale_mean"];uncertainty=outputs["epistemic_radius"]
    target_state=torch.as_tensor(tensors["target_state"],dtype=torch.float64);target_event=torch.as_tensor(tensors["target_event"],dtype=torch.float64);mask=torch.as_tensor(tensors["target_mask"],dtype=torch.float64)
    expected_state=(state.shape[0],2,3,4);expected_event=(state.shape[0],2,3,2);reject(state.ndim!=4 or state.shape!=target_state.shape or tuple(state.shape)!=expected_state or event_logits.shape!=target_event.shape or tuple(event_logits.shape)!=expected_event or tuple(mask.shape)!=(state.shape[0],2,3),"runtime loss tensor shapes differ")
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
    rank_loss=torch.stack(rank).mean() if rank else total_radius.sum()*0;cf=[(((state[group,0]-state[group,1])-(target_state[group,0]-target_state[group,1])).square()*sw.squeeze(0).squeeze(0)).mean() for group in range(state.shape[0])];counterfactual=torch.stack(cf).mean();raw={"state_huber":state_loss,"event_binary_cross_entropy":event_loss,"heteroscedastic_gaussian_nll":nll_loss,"relative_drift_hinge":drift,"uncertainty_sharpness_hinge":uncertainty_loss,"selective_risk_pairwise_hinge":rank_loss,"counterfactual_effect_mse":counterfactual};weighted={name:value*float(objective["loss_terms"][name]["weight"]) for name,value in raw.items()};total=sum(weighted.values());diagnostics={"rmse_h1":rmse[0],"rmse_h4":rmse[1],"rmse_h8":rmse[2],"mean_aleatoric_radius":aleatoric_radius.mean(),"mean_epistemic_radius":uncertainty.mean(),"mean_total_radius":total_radius.mean(),"selective_pair_count":torch.tensor(float(len(rank)),dtype=torch.float64),"total":total};return {**raw,**{f"weighted.{name}":value for name,value in weighted.items()}},diagnostics

def perform_step(architecture:Mapping[str,Any],tensors:Mapping[str,Any],objective:Mapping[str,Any],authorization:Mapping[str,Any],sampler_plan:Mapping[str,Any],sampler_state:Mapping[str,Any],step_index:int=1,model:BuiltinPhysicalRecurrentModel|None=None,optimizer:torch.optim.AdamW|None=None,persist_mutation:bool=False)->tuple[dict[str,Any],BuiltinPhysicalRecurrentModel,torch.optim.AdamW]:
    reject(authorization.get("status")!="authorized_for_bounded_external_execution" or not authorization.get("optimizer_execution_authorized"),"optimizer step lacks authorization")
    reject(sampler_plan.get("authorization_id")!=authorization.get("authorization_id") or sampler_state.get("sampler_plan_id")!=sampler_plan.get("sampler_plan_id"),"optimizer sampler lineage differs")
    reject(authorization.get("compute_device")!="cpu","optimizer probe requires verified CPU");reject(not isinstance(step_index,int) or isinstance(step_index,bool) or not 1<=step_index<=int(authorization["maximum_optimizer_steps"]),"optimizer step index differs")
    batch_groups=min(int(sampler_plan["microbatch_group_capacity"]),len(sampler_plan["partitions"]["train"]));draws,next_state=advance(sampler_plan,sampler_state,batch_groups)
    reject(set(draws)!=set(tensors.get("group_ids",[])) or len(draws)!=len(tensors.get("group_ids",[])),"optimizer tensor draw differs")
    torch.use_deterministic_algorithms(True)
    if model is None:torch.manual_seed(int(authorization["job_seed"]));model=BuiltinPhysicalRecurrentModel(architecture,RUNTIME)
    model.train();parameters=list(model.parameters());before=parameter_digest(model);outputs=model(tensors);losses,diagnostics=compute_runtime_losses(outputs,tensors,objective);protected=[losses[name] for name in PROJECTION["protected_terms"]];constraints=[flatten_gradients(value,parameters,True) for value in protected];primary=flatten_gradients(diagnostics["total"],parameters,False);reject(not torch.isfinite(primary).all() or any(not torch.isfinite(value).all() for value in constraints),"optimizer gradient is nonfinite");projected=project_gradient(primary,constraints,PROJECTION["sweeps"],PROJECTION["epsilon"]);dots=[float(projected.dot(value)) for value in constraints];tolerance=1e-12*max(1.0,float(projected.norm()))*max([1.0,*[float(value.norm()) for value in constraints]]);reject(min(dots)<-tolerance,"optimizer projection differs")
    rate=learning_rate(step_index,int(authorization["maximum_optimizer_steps"]));optimizer=optimizer if optimizer is not None else torch.optim.AdamW(parameters,lr=rate,betas=tuple(OPTIMIZER["betas"]),eps=OPTIMIZER["epsilon"],weight_decay=OPTIMIZER["weight_decay"])
    for group in optimizer.param_groups:group["lr"]=rate
    optimizer.zero_grad(set_to_none=True);offset=0
    for parameter in parameters:
        count=parameter.numel();parameter.grad=projected[offset:offset+count].reshape_as(parameter).clone();offset+=count
    unclipped=float(torch.linalg.vector_norm(projected));clipped=float(torch.nn.utils.clip_grad_norm_(parameters,float(OPTIMIZER["gradient_clip_norm"])));reject(not math.isfinite(clipped),"optimizer clipped gradient differs");optimizer.step();after=parameter_digest(model);reject(before==after,"optimizer step did not mutate parameters")
    with torch.no_grad():after_outputs=model(tensors);after_losses,after_diagnostics=compute_runtime_losses(after_outputs,tensors,objective)
    record={"schema":"worldmodel.platform-owned-bounded-optimizer-step-probe.v1","authorization_id":authorization["authorization_id"],"sampler_plan_id":sampler_plan["sampler_plan_id"],"input_sampler_state_id":sampler_state["state_id"],"output_sampler_state":next_state,"drawn_causal_groups":draws,"whole_causal_pairs_preserved":True,"optimizer_step_index":step_index,"parameter_count":sum(parameter.numel() for parameter in parameters),"parameter_digest_before":before,"parameter_digest_after":after,"learning_rate":optimizer.param_groups[0]["lr"],"primary_gradient_l2":float(primary.norm()),"projected_gradient_l2":unclipped,"clip_reported_preclip_l2":clipped,"protected_projected_dots":dict(zip(PROJECTION["protected_terms"],dots)),"projection_tolerance":tolerance,"loss_before":float(diagnostics["total"].detach()),"loss_after":float(after_diagnostics["total"].detach()),"optimizer_state_entries":len(optimizer.state),"contract_probe_optimizer_steps":1,"authentic_external_optimizer_steps":0,"checkpoint_writes":0,"mutated_weights_discarded":not persist_mutation,"actual_external_training_claimed":False,"external_evaluation_performed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};record["step_probe_id"]=hashlib.sha256(canonical(record)).hexdigest();return record,model,optimizer

def execute_probe_step(architecture:Mapping[str,Any],tensors:Mapping[str,Any],objective:Mapping[str,Any],authorization:Mapping[str,Any],sampler_plan:Mapping[str,Any],sampler_state:Mapping[str,Any])->dict[str,Any]:
    record,_,_=perform_step(architecture,tensors,objective,authorization,sampler_plan,sampler_state);return record

def build_step_probe(architecture_path:Path,tensors_path:Path,objective_path:Path,authorization_path:Path,sampler_plan_path:Path,sampler_state_path:Path,output:Path)->dict[str,Any]:
    paths=(architecture_path,tensors_path,objective_path,authorization_path,sampler_plan_path,sampler_state_path);record=execute_probe_step(*(load(path) for path in paths));output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent,prefix=output.name+".tmp-") as directory:
        temp=Path(directory);artifact=temp/"step_probe.json";artifact.write_bytes(canonical(record));manifest={"schema":"worldmodel.platform-owned-bounded-optimizer-step-probe-package.v1","step_probe_id":record["step_probe_id"],"files":{"step_probe.json":sha(artifact)}};(temp/"artifact_manifest.json").write_bytes(canonical(manifest))
        if output.exists():shutil.rmtree(output)
        shutil.copytree(temp,output)
    return inspect_step_probe(output,*paths)

def inspect_step_probe(package:Path,architecture_path:Path,tensors_path:Path,objective_path:Path,authorization_path:Path,sampler_plan_path:Path,sampler_state_path:Path)->dict[str,Any]:
    manifest,record=load(package/"artifact_manifest.json"),load(package/"step_probe.json");paths=(architecture_path,tensors_path,objective_path,authorization_path,sampler_plan_path,sampler_state_path);expected=execute_probe_step(*(load(path) for path in paths));reject(manifest!={"schema":"worldmodel.platform-owned-bounded-optimizer-step-probe-package.v1","step_probe_id":record.get("step_probe_id"),"files":{"step_probe.json":sha(package/"step_probe.json")}},"optimizer step package differs");reject(record!=expected,"optimizer step probe differs");return {"package":manifest,"probe":record}

__all__=["RUNTIME","build_step_probe","compute_runtime_losses","execute_probe_step","inspect_step_probe","learning_rate","parameter_digest","perform_step"]
