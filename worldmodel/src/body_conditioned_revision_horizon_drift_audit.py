"""Audit horizon-drift gradients without applying an optimizer or checkpoint update."""
from __future__ import annotations
import copy,hashlib,json,math,shutil,tempfile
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
def _candidate(raw:Mapping[str,Any],gradient:torch.Tensor,step:float)->dict[str,Any]:
    result=copy.deepcopy(raw);ordered=sorted(result["predictions"],key=lambda x:(x["causal_group_id"],x["branch_id"]));lookup={(r["causal_group_id"],r["branch_id"]):r for r in result["predictions"]}
    for i,row in enumerate(ordered):
        target=lookup[(row["causal_group_id"],row["branch_id"])]
        for h in range(3):
            for j in range(4):target["state"][h][j]=float(target["state"][h][j]-step*float(gradient[i,h,j]))
    return result
def _state_metrics(raw:Mapping[str,Any],batch:Mapping[str,Any],objective:Mapping[str,Any])->dict[str,float]:
    values,_=compute_reference_loss(raw,batch,objective,False);return {"h1_rmse":values["drift_rmse_h1"],"h4_rmse":values["drift_rmse_h4"],"h8_rmse":values["drift_rmse_h8"],"h4_over_h1":values["drift_rmse_h4"]/values["drift_rmse_h1"],"h8_over_h1":values["drift_rmse_h8"]/values["drift_rmse_h1"],"total_loss":values["total"],"raw_drift_loss":values["raw.relative_drift_hinge"],"raw_state_loss":values["raw.state_huber"]}
def _conflict_aware_direction(raw:Mapping[str,Any],batch:Mapping[str,Any],objective:Mapping[str,Any])->tuple[torch.Tensor,dict[str,float]]:
    _,tensors=compute_reference_loss(raw,batch,objective);state=tensors["state"];total_gradient=torch.autograd.grad(tensors["total"],state,retain_graph=True)[0];ordered=sorted(raw["predictions"],key=lambda x:(x["causal_group_id"],x["branch_id"]));lookup={(g["causal_group_id"],b["branch_id"]):b for g in batch["causal_groups"] for b in g["branches"]};target=torch.tensor([[lookup[(r["causal_group_id"],r["branch_id"])]["targets"][h][:4] for h in range(3)] for r in ordered],dtype=torch.float64);weights=torch.tensor(objective["state_weights"],dtype=torch.float64).view(1,1,4);mse=((state-target).square()*weights).sum(dim=2)/weights.sum();rmse=torch.sqrt(mse.mean(dim=0)+1e-18);ratios=objective["loss_terms"]["relative_drift_hinge"]["maximum_ratios"];drift=torch.relu(rmse[1]-float(ratios["1:4"])*rmse[0]).square()+torch.relu(rmse[2]-float(ratios["1:8"])*rmse[0]).square()
    ratio4=rmse[1]/rmse[0].clamp_min(1e-12);ratio8=rmse[2]/rmse[0].clamp_min(1e-12);constraints=[torch.autograd.grad(metric,state,retain_graph=True)[0] for metric in (*rmse,ratio4,ratio8,drift)];direction=total_gradient.clone();before={f"constraint_{i}_directional_derivative":float((gradient*direction).sum()) for i,gradient in enumerate(constraints)}
    for _ in range(128):
        for gradient in constraints:
            dot=(gradient*direction).sum();norm=gradient.square().sum()
            if float(dot)<1e-12:direction=direction+(1e-12-dot)*gradient/norm.clamp_min(1e-24)
    after={f"constraint_{i}_directional_derivative":float((gradient*direction).sum()) for i,gradient in enumerate(constraints)};return direction,{**before,**{k.replace("constraint_","projected_constraint_"):v for k,v in after.items()}}
def recompute(predictions_path:Path,loss_package:Path,batch_package:Path,batch_source:Path,objective_package:Path,objective_source:Path,evidence_paths:Mapping[str,Path])->dict[str,Any]:
    prior=inspect_reference_loss(loss_package,predictions_path,batch_package,batch_source,objective_package,objective_source,evidence_paths)["report"];batch=inspect_revision_batch(batch_package,batch_source,objective_package,objective_source,evidence_paths)["batch"];objective=inspect_revision_objective(objective_package,objective_source,evidence_paths)["objective"];raw=validate_predictions(load(predictions_path),batch);_,tensors=compute_reference_loss(raw,batch,objective);total_gradient=torch.autograd.grad(tensors["total"],tensors["state"])[0];combined=_candidate(raw,total_gradient,STEP_SIZE);projected_direction,directional=_conflict_aware_direction(raw,batch,objective);projected=_candidate(raw,projected_direction,STEP_SIZE)
    drift_only=copy.deepcopy(objective)
    for name,term in drift_only["loss_terms"].items():term["weight"]=1.0 if name=="relative_drift_hinge" else 0.0
    _,drift_tensors=compute_reference_loss(raw,batch,drift_only);drift_tensors["total"].backward();shortcut=_candidate(raw,drift_tensors["state"].grad,STEP_SIZE)
    before=_state_metrics(raw,batch,objective);after=_state_metrics(combined,batch,objective);projected_after=_state_metrics(projected,batch,objective);drift_after=_state_metrics(shortcut,batch,objective)
    return {"schema":"worldmodel.revision-horizon-drift-audit-report.v1","reference_loss_report_id":prior["reference_loss_report_id"],"revision_objective_id":objective["revision_objective_id"],"revision_batch_id":batch["revision_batch_id"],"gradient_probe_step_size":STEP_SIZE,"projection_algorithm":"cyclic-halfspace-gradient-projection-v1","projection_sweeps":128,"directional_derivatives":directional,"before":before,"ordinary_combined_gradient_probe":after,"conflict_aware_gradient_probe":projected_after,"drift_only_shortcut_probe":drift_after,"ordinary_combined_reduces_absolute_errors":all(after[f"h{h}_rmse"]<before[f"h{h}_rmse"] for h in (1,4,8)),"ordinary_combined_reduces_drift_penalty":after["raw_drift_loss"]<before["raw_drift_loss"],"conflict_aware_reduces_h1_error":projected_after["h1_rmse"]<before["h1_rmse"],"conflict_aware_reduces_h4_error":projected_after["h4_rmse"]<before["h4_rmse"],"conflict_aware_reduces_h8_error":projected_after["h8_rmse"]<before["h8_rmse"],"conflict_aware_reduces_h4_ratio":projected_after["h4_over_h1"]<before["h4_over_h1"],"conflict_aware_reduces_h8_ratio":projected_after["h8_over_h1"]<before["h8_over_h1"],"conflict_aware_reduces_drift_penalty":projected_after["raw_drift_loss"]<before["raw_drift_loss"],"drift_only_would_inflate_h1":drift_after["h1_rmse"]>before["h1_rmse"],"absolute_loss_safeguard_required":True,"ratio_constraints_required":True,"probe_only":True,"optimizer_steps":0,"checkpoint_updated":False,"actual_training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False}
def build_horizon_drift_audit(predictions_path:Path,loss_package:Path,batch_package:Path,batch_source:Path,objective_package:Path,objective_source:Path,evidence_paths:Mapping[str,Path],output:Path)->dict[str,Any]:
    report=recompute(predictions_path,loss_package,batch_package,batch_source,objective_package,objective_source,evidence_paths);report["horizon_drift_audit_id"]=hashlib.sha256(canonical(report)).hexdigest()
    with tempfile.TemporaryDirectory(dir=output.parent,prefix=output.name+".tmp-") as directory:
        temp=Path(directory);(temp/"horizon_drift_audit.json").write_bytes(canonical(report));manifest={"schema":"worldmodel.revision-horizon-drift-audit-package.v1","horizon_drift_audit_id":report["horizon_drift_audit_id"],"files":{"horizon_drift_audit.json":sha(temp/"horizon_drift_audit.json")}};(temp/"artifact_manifest.json").write_bytes(canonical(manifest));
        if output.exists():shutil.rmtree(output)
        shutil.copytree(temp,output)
    return inspect_horizon_drift_audit(output,predictions_path,loss_package,batch_package,batch_source,objective_package,objective_source,evidence_paths)
def inspect_horizon_drift_audit(package:Path,predictions_path:Path,loss_package:Path,batch_package:Path,batch_source:Path,objective_package:Path,objective_source:Path,evidence_paths:Mapping[str,Path])->dict[str,Any]:
    manifest=load(package/"artifact_manifest.json");report=load(package/"horizon_drift_audit.json");reject(manifest.get("schema")!="worldmodel.revision-horizon-drift-audit-package.v1" or set(manifest.get("files",{}))!={"horizon_drift_audit.json"} or sha(package/"horizon_drift_audit.json")!=manifest["files"]["horizon_drift_audit.json"],"horizon drift audit package differs");expected=recompute(predictions_path,loss_package,batch_package,batch_source,objective_package,objective_source,evidence_paths);identity=hashlib.sha256(canonical(expected)).hexdigest();reject(report!={**expected,"horizon_drift_audit_id":identity} or manifest.get("horizon_drift_audit_id")!=identity,"horizon drift audit identity differs");return {"package":manifest,"report":report}
__all__=["build_horizon_drift_audit","inspect_horizon_drift_audit","recompute"]
