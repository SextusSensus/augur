"""Masked dimensioned supervised loss for the body-conditioned graph."""
from __future__ import annotations
import json,math
from pathlib import Path
from typing import Mapping
import torch
from torch import Tensor,nn
from .contracts import ContractValidationError

TERMS=("position_mse","orientation_sign_invariant","linear_velocity_mse","angular_velocity_mse","heteroscedastic_residual_nll","body_contact_cross_entropy","contact_mode_cross_entropy","constraint_binary_cross_entropy","feasibility_binary_cross_entropy")
TARGETS={"next_body_target","residual_target","residual_within_bound","body_contact_target","contact_mode_target","constraint_violation_target","feasibility_target"}
def load_loss_config(path:Path)->dict:
 try:v=json.loads(path.read_text(encoding="utf-8"))
 except (OSError,json.JSONDecodeError) as e:raise ContractValidationError("loss configuration is unreadable") from e
 authority={"training_executed":False,"evaluated":False,"simulation_eligible":False,"hardware_approved":False,"execution_authorized":False}
 if not isinstance(v,dict) or set(v)!={"schema","terms","categorical_ignore_index","quaternion_sign_invariant","mask_reduction","authority"} or v["schema"]!="worldmodel.body-conditioned-supervised-loss.v1" or set(v["terms"])!=set(TERMS) or any(not isinstance(v["terms"][x],(int,float)) or isinstance(v["terms"][x],bool) or not math.isfinite(v["terms"][x]) or v["terms"][x]<0 for x in TERMS) or not any(v["terms"].values()) or v["categorical_ignore_index"]!=-1 or v["quaternion_sign_invariant"] is not True or v["mask_reduction"]!="mean_over_valid_elements" or v["authority"]!=authority:raise ContractValidationError("loss configuration differs")
 return v
def _reject(c:bool,m:str)->None:
 if c:raise ContractValidationError(m)
def compute_supervised_loss(output:Mapping[str,Tensor],targets:Mapping[str,Tensor],config:Mapping)->dict[str,Tensor]:
 _reject(set(targets)!=TARGETS,"supervised target fields differ");required={"next_body","bounded_residual","aleatoric_scale","body_contact_logits","contact_mode_logits","constraint_violation_logits","feasibility_logit","body_mask","contact_mask"};_reject(not required.issubset(output),"model loss outputs differ");body_mask=output["body_mask"];contact_mask=output["contact_mask"];b,n=body_mask.shape
 shapes={"next_body_target":(b,n,13),"residual_target":(b,n,12),"residual_within_bound":(b,n,12),"body_contact_target":(b,n),"contact_mode_target":tuple(contact_mask.shape),"constraint_violation_target":(b,n,4),"feasibility_target":(b,1)};_reject(any(tuple(targets[k].shape)!=shape for k,shape in shapes.items()),"supervised target shape differs");_reject(targets["residual_within_bound"].dtype!=torch.bool,"residual bound mask dtype differs")
 for k in ("next_body_target","residual_target"):_reject(not torch.is_floating_point(targets[k]) or not bool(torch.isfinite(targets[k]).all()),f"{k} differs")
 for key,mask in (("body_contact_target",body_mask),("contact_mode_target",contact_mask)):
  t=targets[key];_reject(torch.is_floating_point(t) or bool(((t[mask]<0)|(t[mask]>2 if key=="contact_mode_target" else t[mask]>1)).any()) or bool((t[~mask]!=-1).any()),f"{key} differs")
 constraint=targets["constraint_violation_target"];
 _reject(torch.is_floating_point(constraint) or bool(((constraint[body_mask]<0)|(constraint[body_mask]>1)).any()) or bool((constraint[~body_mask]!=-1).any()),"constraint targets differ")
 feasibility=targets["feasibility_target"];
 _reject(torch.is_floating_point(feasibility) or bool(((feasibility<0)|(feasibility>1)).any()),"feasibility targets differ")
 predicted=output["next_body"][body_mask];truth=targets["next_body_target"][body_mask];residual=output["bounded_residual"][body_mask];residual_truth=targets["residual_target"][body_mask];scale=output["aleatoric_scale"][body_mask].clamp_min(1e-6)
 position=(predicted[:,:3]-truth[:,:3]).square().mean();dot=torch.sum(predicted[:,3:7]*truth[:,3:7],dim=-1).abs().clamp_max(1.0);orientation=(1.0-dot).mean();linear=(predicted[:,7:10]-truth[:,7:10]).square().mean();angular=(predicted[:,10:13]-truth[:,10:13]).square().mean();nll=(.5*((residual-residual_truth)/scale).square()+torch.log(scale)).mean()
 body_contact=nn.functional.cross_entropy(output["body_contact_logits"][body_mask],targets["body_contact_target"][body_mask]);contact_mode=nn.functional.cross_entropy(output["contact_mode_logits"][contact_mask],targets["contact_mode_target"][contact_mask]);constraint_loss=nn.functional.binary_cross_entropy_with_logits(output["constraint_violation_logits"][body_mask],constraint[body_mask].to(output["constraint_violation_logits"].dtype));feasibility_loss=nn.functional.binary_cross_entropy_with_logits(output["feasibility_logit"],feasibility.to(output["feasibility_logit"].dtype))
 terms={"position_mse":position,"orientation_sign_invariant":orientation,"linear_velocity_mse":linear,"angular_velocity_mse":angular,"heteroscedastic_residual_nll":nll,"body_contact_cross_entropy":body_contact,"contact_mode_cross_entropy":contact_mode,"constraint_binary_cross_entropy":constraint_loss,"feasibility_binary_cross_entropy":feasibility_loss};total=sum(config["terms"][k]*terms[k] for k in TERMS);_reject(not bool(torch.isfinite(total)),"supervised loss is nonfinite");return {"total":total,**terms}
__all__=["compute_supervised_loss","load_loss_config"]
