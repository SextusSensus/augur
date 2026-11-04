"""Audit samplewise selective-risk ranking and uniform-width invariance."""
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
STEP_SIZE=0.2
def reject(c:bool,m:str)->None:
    if c:raise ContractValidationError(m)
def sha(p:Path)->str:return hashlib.sha256(p.read_bytes()).hexdigest()
def _targets(batch:Mapping[str,Any],rows:list[Mapping[str,Any]])->torch.Tensor:
    lookup={(g["causal_group_id"],b["branch_id"]):b for g in batch["causal_groups"] for b in g["branches"]};return torch.tensor([[lookup[(r["causal_group_id"],r["branch_id"])]["targets"][h][:4] for h in range(3)] for r in rows],dtype=torch.float64)
def _errors_and_radius(raw:Mapping[str,Any],batch:Mapping[str,Any],objective:Mapping[str,Any])->tuple[torch.Tensor,torch.Tensor]:
    rows=sorted(raw["predictions"],key=lambda x:(x["causal_group_id"],x["branch_id"]));state=torch.tensor([r["state"] for r in rows],dtype=torch.float64);target=_targets(batch,rows);weights=torch.tensor(objective["state_weights"],dtype=torch.float64).view(1,1,4);error=torch.sqrt(((state-target).square()*weights).sum(dim=2)/weights.sum()+1e-18);scale=torch.tensor([r["log_scale"] for r in rows],dtype=torch.float64).exp();aleatoric=torch.sqrt(scale.square().mean(dim=2)+1e-18);epistemic=torch.tensor([r["uncertainty"] for r in rows],dtype=torch.float64);return error,epistemic+aleatoric
def _pair_stats(error:torch.Tensor,radius:torch.Tensor,separation:float)->dict[str,int]:
    comparable=discordant=ties=0
    for h in range(3):
        for i in range(error.shape[0]):
            for j in range(i+1,error.shape[0]):
                difference=float(error[i,h]-error[j,h])
                if abs(difference)<=separation:ties+=1;continue
                comparable+=1
                if difference*float(radius[i,h]-radius[j,h])<=0:discordant+=1
    return {"comparable_pairs":comparable,"discordant_pairs":discordant,"excluded_error_ties":ties}
def _inverted(raw:Mapping[str,Any],batch:Mapping[str,Any],objective:Mapping[str,Any])->dict[str,Any]:
    result=copy.deepcopy(raw);rows=sorted(result["predictions"],key=lambda x:(x["causal_group_id"],x["branch_id"]));error,_=_errors_and_radius(result,batch,objective)
    for row in rows:row["log_scale"]=[[-5.0]*4 for _ in range(3)]
    for h in range(3):
        order=sorted(range(len(rows)),key=lambda i:float(error[i,h]))
        for rank,index in enumerate(order):rows[index]["uncertainty"][h]=0.08-0.02*rank
    return result
def _apply_uncertainty_gradient(raw:Mapping[str,Any],gradient:torch.Tensor)->dict[str,Any]:
    result=copy.deepcopy(raw);rows=sorted(result["predictions"],key=lambda x:(x["causal_group_id"],x["branch_id"]));lookup={(r["causal_group_id"],r["branch_id"]):r for r in result["predictions"]}
    for i,row in enumerate(rows):
        target=lookup[(row["causal_group_id"],row["branch_id"])]
        target["uncertainty"]=[max(0.0,float(target["uncertainty"][h]-STEP_SIZE*gradient[i,h])) for h in range(3)]
    return result
def recompute(predictions_path:Path,loss_package:Path,batch_package:Path,batch_source:Path,objective_package:Path,objective_source:Path,evidence_paths:Mapping[str,Path])->dict[str,Any]:
    prior=inspect_reference_loss(loss_package,predictions_path,batch_package,batch_source,objective_package,objective_source,evidence_paths)["report"];batch=inspect_revision_batch(batch_package,batch_source,objective_package,objective_source,evidence_paths)["batch"];objective=inspect_revision_objective(objective_package,objective_source,evidence_paths)["objective"];raw=validate_predictions(load(predictions_path),batch);probe=_inverted(raw,batch,objective);separation=float(objective["loss_terms"]["selective_risk_pairwise_hinge"]["minimum_error_separation"]);error,radius=_errors_and_radius(probe,batch,objective);before_stats=_pair_stats(error,radius,separation);before_values,_=compute_reference_loss(probe,batch,objective,False)
    rank_objective=copy.deepcopy(objective)
    for name,term in rank_objective["loss_terms"].items():term["weight"]=1.0 if name=="selective_risk_pairwise_hinge" else 0.0
    _,tensors=compute_reference_loss(probe,batch,rank_objective);tensors["total"].backward();gradient=tensors["uncertainty"].grad;candidate=_apply_uncertainty_gradient(probe,gradient);candidate_error,candidate_radius=_errors_and_radius(candidate,batch,objective);after_stats=_pair_stats(candidate_error,candidate_radius,separation);after_values,_=compute_reference_loss(candidate,batch,objective,False)
    shifted=copy.deepcopy(probe)
    for row in shifted["predictions"]:row["uncertainty"]=[float(x)+0.5 for x in row["uncertainty"]]
    shifted_values,_=compute_reference_loss(shifted,batch,objective,False)
    return {"schema":"worldmodel.revision-selective-risk-audit-report.v1","reference_loss_report_id":prior["reference_loss_report_id"],"revision_objective_id":objective["revision_objective_id"],"revision_batch_id":batch["revision_batch_id"],"ranking_definition":"higher_realized_error_requires_higher_total_uncertainty","minimum_error_separation":separation,"gradient_probe_step_size":STEP_SIZE,"inverted_probe":{"pair_stats":before_stats,"ranking_loss":before_values["raw.selective_risk_pairwise_hinge"],"mean_total_radius":before_values["mean_total_uncertainty_radius"]},"rank_gradient_probe":{"pair_stats":after_stats,"ranking_loss":after_values["raw.selective_risk_pairwise_hinge"],"mean_total_radius":after_values["mean_total_uncertainty_radius"],"gradient_l2_norm":float(torch.linalg.vector_norm(gradient))},"uniform_widening_probe":{"offset":0.5,"ranking_loss":shifted_values["raw.selective_risk_pairwise_hinge"],"mean_total_radius":shifted_values["mean_total_uncertainty_radius"]},"rank_gradient_reduces_loss":after_values["raw.selective_risk_pairwise_hinge"]<before_values["raw.selective_risk_pairwise_hinge"],"rank_gradient_reduces_discordance":after_stats["discordant_pairs"]<before_stats["discordant_pairs"],"uniform_widening_does_not_change_ranking_loss":math.isclose(shifted_values["raw.selective_risk_pairwise_hinge"],before_values["raw.selective_risk_pairwise_hinge"],rel_tol=1e-12,abs_tol=1e-12),"prediction_states_unchanged":True,"audit_only":True,"optimizer_steps":0,"checkpoint_updated":False,"actual_training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False}
def build_selective_risk_audit(predictions_path:Path,loss_package:Path,batch_package:Path,batch_source:Path,objective_package:Path,objective_source:Path,evidence_paths:Mapping[str,Path],output:Path)->dict[str,Any]:
    report=recompute(predictions_path,loss_package,batch_package,batch_source,objective_package,objective_source,evidence_paths);report["selective_risk_audit_id"]=hashlib.sha256(canonical(report)).hexdigest()
    with tempfile.TemporaryDirectory(dir=output.parent,prefix=output.name+".tmp-") as directory:
        temp=Path(directory);(temp/"selective_risk_audit.json").write_bytes(canonical(report));manifest={"schema":"worldmodel.revision-selective-risk-audit-package.v1","selective_risk_audit_id":report["selective_risk_audit_id"],"files":{"selective_risk_audit.json":sha(temp/"selective_risk_audit.json")}};(temp/"artifact_manifest.json").write_bytes(canonical(manifest));
        if output.exists():shutil.rmtree(output)
        shutil.copytree(temp,output)
    return inspect_selective_risk_audit(output,predictions_path,loss_package,batch_package,batch_source,objective_package,objective_source,evidence_paths)
def inspect_selective_risk_audit(package:Path,predictions_path:Path,loss_package:Path,batch_package:Path,batch_source:Path,objective_package:Path,objective_source:Path,evidence_paths:Mapping[str,Path])->dict[str,Any]:
    manifest=load(package/"artifact_manifest.json");report=load(package/"selective_risk_audit.json");reject(manifest.get("schema")!="worldmodel.revision-selective-risk-audit-package.v1" or set(manifest.get("files",{}))!={"selective_risk_audit.json"} or sha(package/"selective_risk_audit.json")!=manifest["files"]["selective_risk_audit.json"],"selective risk audit package differs");expected=recompute(predictions_path,loss_package,batch_package,batch_source,objective_package,objective_source,evidence_paths);identity=hashlib.sha256(canonical(expected)).hexdigest();reject(report!={**expected,"selective_risk_audit_id":identity} or manifest.get("selective_risk_audit_id")!=identity,"selective risk audit identity differs");return {"package":manifest,"report":report}
__all__=["build_selective_risk_audit","inspect_selective_risk_audit","recompute"]
