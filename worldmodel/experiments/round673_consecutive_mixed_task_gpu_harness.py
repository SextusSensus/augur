"""Consecutive CPU/CUDA graph audit for the corrected Round 673 rollout."""
from __future__ import annotations
import hashlib,json,math
from pathlib import Path
import numpy as np
import torch
from src.round672_development_training_execution import parameter_digest
from src.round672_development_training_runner import deterministic_batch,initialized_model
from src.round673_functional_rollout import load_tasks,rollout_loss
from src.variable_scene_reasoning_contract import canonical
class Round673MixedTaskPreflightError(ValueError):pass
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def audit(root:Path,policy_path:Path):
 p=json.loads(policy_path.read_text())
 if p.get("status")!="frozen-for-consecutive-zero-step-cpu-cuda-preflight":raise Round673MixedTaskPreflightError("mixed-task policy differs")
 for key in ("predecessor","functional_source"):
  if sha(root/p[key]["path"])!=p[key]["sha256"]:raise Round673MixedTaskPreflightError(f"{key} custody differs")
 pred=json.loads((root/p["predecessor"]["path"]).read_text())
 if pred.get("status")!="pass" or pred.get("evidence_identity")!=p["predecessor"]["evidence_identity"]:raise Round673MixedTaskPreflightError("correction lineage differs")
 if p["optimizer_objects_allowed"] or p["optimizer_steps_allowed"] or p["training_allowed"]:raise Round673MixedTaskPreflightError("premature optimizer state differs")
 tasks=load_tasks(root,root/"specs/round672_gate6_rollout_training_semantics.json");records={};immutable={};peak=0
 for device in p["devices"]:
  if device.startswith("cuda"):torch.cuda.reset_peak_memory_stats()
  model=initialized_model(672501,device);before=parameter_digest(model);rows=[]
  for horizon in p["horizons"]:
   for mode in p["modes"]:
    for task_index,task in enumerate(tasks):
     model.zero_grad(set_to_none=True);batch_size=1 if horizon==25 else p["primary_matrix"]["batch_size"];batch=deterministic_batch(task,horizon,672501,horizon*10+task_index,batch_size);loss,diag=rollout_loss(model,task,batch,horizon,mode);loss.backward();grads=[x.grad for x in model.parameters() if x.grad is not None];rows.append({"task_id":task.task_id,"horizon":horizon,"mode":mode,"loss":diag["loss"],"gradient_norm":float(torch.sqrt(sum(torch.sum(x*x) for x in grads)).detach()),"gradient_tensors":len(grads),"finite_gradients":all(torch.isfinite(x).all() for x in grads)})
  records[device]=rows;immutable[device]=parameter_digest(model)==before
  if device.startswith("cuda"):peak=torch.cuda.max_memory_allocated()
 variants=[]
 for offset,(name,runtime_variant) in enumerate(p["variants"].items()):
  model=initialized_model(672601+offset,"cuda:0");before=parameter_digest(model);horizon=1 if name=="one_step_only" else 2
  for task_index,task in enumerate(tasks):
   model.zero_grad(set_to_none=True);batch=deterministic_batch(task,horizon,672601+offset,task_index,2);loss,diag=rollout_loss(model,task,batch,horizon,"closed_loop",runtime_variant);loss.backward();grads=[x.grad for x in model.parameters() if x.grad is not None];variants.append({"variant":name,"task_id":task.task_id,"horizon":horizon,"loss":diag["loss"],"gradient_tensors":len(grads),"finite_gradients":all(torch.isfinite(x).all() for x in grads)})
  if parameter_digest(model)!=before:raise Round673MixedTaskPreflightError("variant parameter mutation")
 checks=[]
 def check(name,passed,detail):checks.append({"name":name,"passed":bool(passed),"detail":detail})
 check("primary_cell_counts",all(len(records[d])==30 for d in records),{d:len(x) for d,x in records.items()});all_primary=[x for rows in records.values() for x in rows];check("primary_losses_finite",all(math.isfinite(x["loss"]) for x in all_primary),max(x["loss"] for x in all_primary));check("primary_gradients_finite",all(x["finite_gradients"] and math.isfinite(x["gradient_norm"]) for x in all_primary),max(x["gradient_norm"] for x in all_primary));check("gradient_tensor_counts",all(x["gradient_tensors"]==(65 if x["task_id"]=="panda-contact-push" else 63) for x in all_primary),sorted(set(x["gradient_tensors"] for x in all_primary)));check("primary_parameters_immutable",all(immutable.values()),immutable)
 cpu={(x["task_id"],x["horizon"],x["mode"]):x["loss"] for x in records["cpu"]};cuda={(x["task_id"],x["horizon"],x["mode"]):x["loss"] for x in records["cuda:0"]};relative={key:abs(cpu[key]-cuda[key])/max(abs(cpu[key]),1e-12) for key in cpu};check("cpu_cuda_loss_agreement",max(relative.values())<=p["acceptance"]["cpu_cuda_relative_loss_difference_max"],max(relative.values()));check("cuda_memory_bound",peak<=p["acceptance"]["peak_cuda_memory_bytes_max"],peak);check("variant_cell_count",len(variants)==21,len(variants));check("variant_losses_finite",all(math.isfinite(x["loss"]) for x in variants),max(x["loss"] for x in variants));check("variant_gradients_finite",all(x["finite_gradients"] for x in variants),True);check("variant_gradient_counts",all(x["gradient_tensors"]==p["acceptance"]["variant_gradient_tensors"][x["variant"]][1 if x["task_id"]=="panda-contact-push" else 0] for x in variants),sorted(set(x["gradient_tensors"] for x in variants)));check("zero_optimizer_boundary",p["optimizer_objects_allowed"]==p["optimizer_steps_allowed"]==0,0);check("round672_no_import",not p["round672_state_import_allowed"],False);check("protected_authority_boundary",not p["external_seed_committed"] and not p["targets_opened"] and not p["hardware_dispatch_performed"] and not p["deployment_approved"] and not p["physical_execution_authorized"],"closed")
 passed=sum(x["passed"] for x in checks);r={"schema":"worldmodel.round673.consecutive-mixed-task-gpu-preflight-certificate.v1","round":673,"gate":2,"status":"pass" if passed==len(checks) else "fail","gate1_evidence_identity":p["predecessor"]["evidence_identity"],"functional_source_sha256":p["functional_source"]["sha256"],"primary_records":records,"variant_records":variants,"peak_cuda_memory_bytes":peak,"maximum_cpu_cuda_relative_loss_difference":max(relative.values()),"checks_passed":passed,"checks_total":len(checks),"checks":checks,"optimizer_objects_constructed":0,"optimizer_steps_completed":0,"training_executed":False,"progress_change_allowed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};r["mixed_task_preflight_receipt_id"]=hashlib.sha256(canonical(r)).hexdigest();return r
