"""Audit paired-intervention preservation during failure-directed revision."""
from __future__ import annotations
import copy,hashlib,json,shutil,tempfile
from pathlib import Path
from typing import Any,Mapping
import torch
from .body_conditioned_causal_episode_manifest import canonical
from .body_conditioned_failure_directed_revision_objective import inspect_revision_objective
from .body_conditioned_revision_reference_loss import compute_reference_loss,inspect_reference_loss,load,validate_predictions
from .body_conditioned_revision_trajectory_batch import inspect_revision_batch
from .contracts import ContractValidationError
STEP_SIZE=0.01
def reject(c:bool,m:str)->None:
    if c:raise ContractValidationError(m)
def sha(p:Path)->str:return hashlib.sha256(p.read_bytes()).hexdigest()
def _ordered(raw:Mapping[str,Any])->list[Mapping[str,Any]]:return sorted(raw["predictions"],key=lambda x:(x["causal_group_id"],x["branch_id"]))
def _target(batch:Mapping[str,Any],rows:list[Mapping[str,Any]])->torch.Tensor:
    lookup={(g["causal_group_id"],b["branch_id"]):b for g in batch["causal_groups"] for b in g["branches"]};return torch.tensor([[lookup[(r["causal_group_id"],r["branch_id"])]["targets"][h][:4] for h in range(3)] for r in rows],dtype=torch.float64)
def _metrics(raw:Mapping[str,Any],batch:Mapping[str,Any],objective:Mapping[str,Any])->dict[str,float]:
    v,_=compute_reference_loss(raw,batch,objective,False);return {"h1_rmse":v["drift_rmse_h1"],"h4_rmse":v["drift_rmse_h4"],"h8_rmse":v["drift_rmse_h8"],"h4_over_h1":v["drift_rmse_h4"]/v["drift_rmse_h1"],"h8_over_h1":v["drift_rmse_h8"]/v["drift_rmse_h1"],"drift_loss":v["raw.relative_drift_hinge"],"counterfactual_effect_mse":v["raw.counterfactual_effect_mse"],"total_loss":v["total"]}
def _candidate(raw:Mapping[str,Any],direction:torch.Tensor,step:float)->dict[str,Any]:
    result=copy.deepcopy(raw);rows=_ordered(result);lookup={(r["causal_group_id"],r["branch_id"]):r for r in result["predictions"]}
    for i,row in enumerate(rows):
        destination=lookup[(row["causal_group_id"],row["branch_id"])]
        for h in range(3):
            for j in range(4):destination["state"][h][j]=float(destination["state"][h][j]-step*direction[i,h,j])
    return result
def _collapsed(raw:Mapping[str,Any],batch:Mapping[str,Any])->dict[str,Any]:
    result=copy.deepcopy(raw);lookup={(r["causal_group_id"],r["branch_id"]):r for r in result["predictions"]}
    for group in batch["causal_groups"]:
        first,second=group["branches"];a=lookup[(group["causal_group_id"],first["branch_id"])];b=lookup[(group["causal_group_id"],second["branch_id"])]
        for h in range(3):
            mean=[(float(a["state"][h][j])+float(b["state"][h][j]))/2 for j in range(4)];a["state"][h]=list(mean);b["state"][h]=list(mean)
    return result
def _projected_direction(raw:Mapping[str,Any],batch:Mapping[str,Any],objective:Mapping[str,Any])->tuple[torch.Tensor,dict[str,float]]:
    _,t=compute_reference_loss(raw,batch,objective);state=t["state"];direction=torch.autograd.grad(t["total"],state,retain_graph=True)[0];rows=_ordered(raw);target=_target(batch,rows);weights=torch.tensor(objective["state_weights"],dtype=torch.float64).view(1,1,4);mse=((state-target).square()*weights).sum(dim=2)/weights.sum();rmse=torch.sqrt(mse.mean(dim=0)+1e-18);ratio4=rmse[1]/rmse[0].clamp_min(1e-12);ratio8=rmse[2]/rmse[0].clamp_min(1e-12);limits=objective["loss_terms"]["relative_drift_hinge"]["maximum_ratios"];drift=torch.relu(rmse[1]-float(limits["1:4"])*rmse[0]).square()+torch.relu(rmse[2]-float(limits["1:8"])*rmse[0]).square();index={(r["causal_group_id"],r["branch_id"]):i for i,r in enumerate(rows)};cf=[]
    for group in batch["causal_groups"]:
        a,b=group["branches"];ia=index[(group["causal_group_id"],a["branch_id"])];ib=index[(group["causal_group_id"],b["branch_id"])];cf.append((((state[ia]-state[ib])-(target[ia]-target[ib])).square()*weights.squeeze(0)).mean())
    cf_mse=torch.stack(cf).mean();metrics=[*rmse,ratio4,ratio8,drift,cf_mse];gradients=[torch.autograd.grad(metric,state,retain_graph=True)[0] for metric in metrics];before=[float((g*direction).sum()) for g in gradients]
    for _ in range(160):
        for gradient in gradients:
            dot=(gradient*direction).sum();norm=gradient.square().sum()
            if float(dot)<1e-12:direction=direction+(1e-12-dot)*gradient/norm.clamp_min(1e-24)
    after=[float((g*direction).sum()) for g in gradients];names=["h1","h4","h8","ratio4","ratio8","drift","counterfactual"]
    return direction,{**{f"ordinary_{n}":v for n,v in zip(names,before)},**{f"projected_{n}":v for n,v in zip(names,after)}}
def recompute(predictions_path:Path,loss_package:Path,batch_package:Path,batch_source:Path,objective_package:Path,objective_source:Path,evidence_paths:Mapping[str,Path])->dict[str,Any]:
    prior=inspect_reference_loss(loss_package,predictions_path,batch_package,batch_source,objective_package,objective_source,evidence_paths)["report"];batch=inspect_revision_batch(batch_package,batch_source,objective_package,objective_source,evidence_paths)["batch"];objective=inspect_revision_objective(objective_package,objective_source,evidence_paths)["objective"];raw=validate_predictions(load(predictions_path),batch);baseline=_metrics(raw,batch,objective);collapsed=_collapsed(raw,batch);collapsed_metrics=_metrics(collapsed,batch,objective)
    cf_objective=copy.deepcopy(objective)
    for name,term in cf_objective["loss_terms"].items():term["weight"]=1.0 if name=="counterfactual_effect_mse" else 0.0
    _,ct=compute_reference_loss(collapsed,batch,cf_objective);ct["total"].backward();restored=_candidate(collapsed,ct["state"].grad,0.2);restored_metrics=_metrics(restored,batch,objective);direction,directional=_projected_direction(raw,batch,objective);revision=_candidate(raw,direction,STEP_SIZE);revision_metrics=_metrics(revision,batch,objective)
    return {"schema":"worldmodel.revision-counterfactual-preservation-report.v1","reference_loss_report_id":prior["reference_loss_report_id"],"revision_objective_id":objective["revision_objective_id"],"revision_batch_id":batch["revision_batch_id"],"causal_pair_count":2,"horizon_effect_count":6,"baseline":baseline,"branch_collapse_probe":collapsed_metrics,"counterfactual_restoration_probe":restored_metrics,"multiobjective_revision_probe":revision_metrics,"multiobjective_step_size":STEP_SIZE,"projection_algorithm":"cyclic-halfspace-gradient-projection-with-counterfactual-v1","projection_sweeps":160,"directional_derivatives":directional,"branch_collapse_increases_counterfactual_error":collapsed_metrics["counterfactual_effect_mse"]>baseline["counterfactual_effect_mse"],"counterfactual_gradient_restores_effects":restored_metrics["counterfactual_effect_mse"]<collapsed_metrics["counterfactual_effect_mse"],"multiobjective_preserves_or_improves_counterfactual":revision_metrics["counterfactual_effect_mse"]<=baseline["counterfactual_effect_mse"],"multiobjective_reduces_all_horizon_errors":all(revision_metrics[f"h{h}_rmse"]<baseline[f"h{h}_rmse"] for h in (1,4,8)),"multiobjective_reduces_both_ratios":revision_metrics["h4_over_h1"]<baseline["h4_over_h1"] and revision_metrics["h8_over_h1"]<baseline["h8_over_h1"],"audit_only":True,"optimizer_steps":0,"checkpoint_updated":False,"actual_training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False}
def build_counterfactual_preservation(predictions_path:Path,loss_package:Path,batch_package:Path,batch_source:Path,objective_package:Path,objective_source:Path,evidence_paths:Mapping[str,Path],output:Path)->dict[str,Any]:
    report=recompute(predictions_path,loss_package,batch_package,batch_source,objective_package,objective_source,evidence_paths);report["counterfactual_preservation_id"]=hashlib.sha256(canonical(report)).hexdigest()
    with tempfile.TemporaryDirectory(dir=output.parent,prefix=output.name+".tmp-") as directory:
        temp=Path(directory);(temp/"counterfactual_preservation.json").write_bytes(canonical(report));manifest={"schema":"worldmodel.revision-counterfactual-preservation-package.v1","counterfactual_preservation_id":report["counterfactual_preservation_id"],"files":{"counterfactual_preservation.json":sha(temp/"counterfactual_preservation.json")}};(temp/"artifact_manifest.json").write_bytes(canonical(manifest));
        if output.exists():shutil.rmtree(output)
        shutil.copytree(temp,output)
    return inspect_counterfactual_preservation(output,predictions_path,loss_package,batch_package,batch_source,objective_package,objective_source,evidence_paths)
def inspect_counterfactual_preservation(package:Path,predictions_path:Path,loss_package:Path,batch_package:Path,batch_source:Path,objective_package:Path,objective_source:Path,evidence_paths:Mapping[str,Path])->dict[str,Any]:
    manifest=load(package/"artifact_manifest.json");report=load(package/"counterfactual_preservation.json");reject(manifest.get("schema")!="worldmodel.revision-counterfactual-preservation-package.v1" or set(manifest.get("files",{}))!={"counterfactual_preservation.json"} or sha(package/"counterfactual_preservation.json")!=manifest["files"]["counterfactual_preservation.json"],"counterfactual preservation package differs");expected=recompute(predictions_path,loss_package,batch_package,batch_source,objective_package,objective_source,evidence_paths);identity=hashlib.sha256(canonical(expected)).hexdigest();reject(report!={**expected,"counterfactual_preservation_id":identity} or manifest.get("counterfactual_preservation_id")!=identity,"counterfactual preservation identity differs");return {"package":manifest,"report":report}
__all__=["build_counterfactual_preservation","inspect_counterfactual_preservation","recompute"]
