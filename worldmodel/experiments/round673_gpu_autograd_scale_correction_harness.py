"""Round 673 Gate 1 failure reproduction and functional correction audit."""
from __future__ import annotations
import ast,hashlib,json
from pathlib import Path
import numpy as np
import torch
from src.round672_development_training_execution import parameter_digest
from src.round672_development_training_runner import _dynamic_proposal as old_proposal,deterministic_batch,initialized_model,load_tasks as old_load,rollout_loss as old_loss
from src.round673_functional_rollout import dynamic_proposal,load_tasks,rollout_loss
from src.variable_scene_reasoning_contract import canonical
class Round673CorrectionError(ValueError):pass
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def audit(root:Path,policy_path:Path):
 p=json.loads(policy_path.read_text());
 if p.get("status")!="frozen-for-zero-step-correction-audit":raise Round673CorrectionError("correction policy differs")
 for key in ("predecessor","frozen_round672_core","corrected_source","tensor_manifest"):
  if sha(root/p[key]["path"])!=p[key]["sha256"]:raise Round673CorrectionError(f"{key} custody differs")
 pred=json.loads((root/p["predecessor"]["path"]).read_text())
 if pred.get("evidence_identity")!=p["predecessor"]["evidence_identity"] or pred.get("scientific_verdict")!="failed_after_positive_step_preserved_no_retry":raise Round673CorrectionError("failure lineage differs")
 checks=[]
 def check(name,passed,detail):checks.append({"name":name,"passed":bool(passed),"detail":detail})
 old_tasks=old_load(root,root/"specs/round672_gate6_rollout_training_semantics.json");new_tasks=load_tasks(root,root/"specs/round672_gate6_rollout_training_semantics.json");old=old_tasks[1];new=new_tasks[1];batch=deterministic_batch(old,1,672501,1,128)
 old_model=initialized_model(672501,"cuda:0");initial=parameter_digest(old_model)
 try:loss,_=old_loss(old_model,old,batch,1,"teacher_forced");loss.backward();old_rejected=False;old_error="none"
 except RuntimeError as exc:old_rejected="modified by an inplace operation" in str(exc);old_error=type(exc).__name__
 check("old_cuda_failure_reproduced",old_rejected,old_error);check("old_probe_parameters_immutable",parameter_digest(old_model)==initial,initial)
 losses={};gradients={};digests={}
 for device in ("cpu","cuda:0"):
  model=initialized_model(672501,device);before=parameter_digest(model);loss,diag=rollout_loss(model,new,batch,1,"teacher_forced");loss.backward();losses[device]=diag["loss"];gradients[device]=float(torch.nn.utils.clip_grad_norm_(model.parameters(),float("inf")));digests[device]=parameter_digest(model)==before
 check("corrected_cpu_cuda_backward",all(np.isfinite(list(losses.values())+list(gradients.values()))),{"loss":losses,"gradient":gradients});check("cpu_cuda_loss_agreement",abs(losses["cpu"]-losses["cuda:0"])<=1e-5,abs(losses["cpu"]-losses["cuda:0"]));check("corrected_parameters_immutable",all(digests.values()),digests)
 check("droid_scale_guard",abs(float(new.residual_scale[6])-0.02717776)<1e-7 and abs(float(old.residual_scale[6])-1e-6)<1e-12,[float(old.residual_scale[6]),float(new.residual_scale[6])]);mask=old.residual_scale>1.000001e-6;check("nondegenerate_scales_equal",np.array_equal(old.residual_scale[mask],new.residual_scale[mask]),int(mask.sum()))
 proposal_ok=True
 for a,b in zip(old_tasks,new_tasks):
  rows=a.sequences[1][:16,0];state=torch.as_tensor(np.asarray(a.carrier[rows,:a.state_dim]));action=torch.as_tensor(np.asarray(a.carrier[rows,a.state_dim:a.state_dim+a.action_dim]));proposal_ok &= torch.allclose(old_proposal(a,state,action),dynamic_proposal(b,state,action),atol=1e-7,rtol=0)
 check("physics_proposal_equivalence",proposal_ok,3)
 tree=ast.parse((root/p["corrected_source"]["path"]).read_text());stores=[node.lineno for node in ast.walk(tree) if isinstance(node,ast.Subscript) and isinstance(node.ctx,ast.Store)];check("no_subscript_store",stores==[],stores)
 check("loss_and_gradient_reduced",losses["cuda:0"]<10 and gradients["cuda:0"]<100,{"loss":losses["cuda:0"],"gradient":gradients["cuda:0"]});check("round672_no_reuse",not p["round672_checkpoint_or_parameter_import_allowed"] and p["invariants"]["round672_retry_forbidden"],"forbidden");check("zero_step_boundary",p["optimizer_steps_allowed"]==0 and not p["training_allowed"],0);check("protected_authority_boundary",not p["external_seed_committed"] and not p["targets_opened"] and not p["hardware_dispatch_performed"] and not p["deployment_approved"] and not p["physical_execution_authorized"],"closed")
 passed=sum(x["passed"] for x in checks);r={"schema":"worldmodel.round673.gpu-autograd-scale-correction-certificate.v1","round":673,"gate":1,"status":"pass" if passed==len(checks) else "fail","round672_failure_evidence_identity":p["predecessor"]["evidence_identity"],"corrected_source_sha256":p["corrected_source"]["sha256"],"checks_passed":passed,"checks_total":len(checks),"checks":checks,"old_failure_reproduced":True,"corrected_droid_loss":losses,"corrected_droid_gradient_norm":gradients,"optimizer_steps_completed":0,"training_executed":False,"progress_change_allowed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};r["correction_receipt_id"]=hashlib.sha256(canonical(r)).hexdigest();return r
