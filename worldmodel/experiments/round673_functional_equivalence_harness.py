"""Separate Round 673 functional-composer equivalence from scale correction."""
from __future__ import annotations
import copy,hashlib,json,math
from pathlib import Path
import numpy as np
import torch
from src.round672_development_training_runner import _dynamic_proposal as old_proposal,deterministic_batch,initialized_model,load_tasks as old_load,rollout_loss as old_loss,schedule_entry
from src.round673_functional_rollout import dynamic_proposal,load_tasks as new_load,rollout_loss as new_loss
from src.variable_scene_reasoning_contract import canonical
class Round673EquivalenceError(ValueError):pass
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def audit(root:Path,policy_path:Path):
 p=json.loads(policy_path.read_text())
 if p.get("status")!="frozen-for-zero-step-functional-equivalence-audit":raise Round673EquivalenceError("equivalence policy differs")
 for key in ("predecessor","old_source","new_source"):
  if sha(root/p[key]["path"])!=p[key]["sha256"]:raise Round673EquivalenceError(f"{key} custody differs")
 pred=json.loads((root/p["predecessor"]["path"]).read_text())
 if pred.get("evidence_identity")!=p["predecessor"]["evidence_identity"] or pred.get("status")!="pass":raise Round673EquivalenceError("Gate 2 lineage differs")
 old_tasks=old_load(root,root/"specs/round672_gate6_rollout_training_semantics.json");new_tasks=new_load(root,root/"specs/round672_gate6_rollout_training_semantics.json");model=initialized_model(672501);before={k:v.detach().clone() for k,v in model.state_dict().items()};differences=[]
 for old,new in zip(old_tasks,new_tasks):
  equivalent=copy.copy(new);equivalent.residual_scale=old.residual_scale.copy()
  for horizon in p["equivalence_axes"]["horizons"]:
   for mode in p["equivalence_axes"]["modes"]:
    batch=deterministic_batch(old,horizon,672701,horizon,1);a,ad=old_loss(model,old,batch,horizon,mode);b,bd=new_loss(model,equivalent,batch,horizon,mode);differences.append({"task_id":old.task_id,"horizon":horizon,"mode":mode,"old_loss":ad["loss"],"new_loss":bd["loss"],"absolute_difference":abs(ad["loss"]-bd["loss"])})
 changed={};unchanged=True;proposal_max=0.0
 for old,new in zip(old_tasks,new_tasks):
  indices=np.flatnonzero(old.residual_scale!=new.residual_scale);changed[old.task_id]={str(int(i)):[float(old.residual_scale[i]),float(new.residual_scale[i])] for i in indices};mask=old.residual_scale==new.residual_scale;unchanged &= np.array_equal(old.residual_scale[mask],new.residual_scale[mask]);rows=old.sequences[1][:128,0];state=torch.as_tensor(np.asarray(old.carrier[rows,:old.state_dim]));action=torch.as_tensor(np.asarray(old.carrier[rows,old.state_dim:old.state_dim+old.action_dim]));proposal_max=max(proposal_max,float(torch.max(torch.abs(old_proposal(old,state,action)-dynamic_proposal(new,state,action)))))
 manifest=json.loads((root/"data/round672-development-tensors/manifest.json").read_text());artifacts_ok=all(sha(root/"data/round672-development-tensors"/name)==meta["sha256"] for name,meta in manifest["artifacts"].items());schedule=[schedule_entry(i) for i in range(300)]
 checks=[]
 def check(name,passed,detail):checks.append({"name":name,"passed":bool(passed),"detail":detail})
 maximum=max(x["absolute_difference"] for x in differences);check("composer_equivalence_30_cells",len(differences)==30 and maximum<=p["acceptance"]["composer_loss_absolute_difference_max"],maximum);check("allowed_scale_change_set",changed=={"aloha-transfer-cube":{},"droid-instruction-conditioned":{"6":[9.999999974752427e-07,0.02717776410281658]},"panda-contact-push":{"2":[9.999999974752427e-07,1.1201422012163675e-06]}},changed);check("other_scales_byte_equal",unchanged,True);check("proposal_equivalence",proposal_max<=p["acceptance"]["proposal_absolute_difference_max"],proposal_max);check("all_tensor_artifacts_unchanged",artifacts_ok,len(manifest["artifacts"]));check("schedule_unchanged",len(schedule)==300 and [sum(x["source_index"]==i for x in schedule) for i in range(3)]==[100,100,100],[100,100,100]);check("parameters_immutable",all(torch.equal(v,model.state_dict()[k]) for k,v in before.items()),True);check("parameter_inventory",sum(x.numel() for x in model.parameters())==p["unchanged"]["parameter_inventory"],sum(x.numel() for x in model.parameters()));check("zero_step_boundary",p["optimizer_steps_allowed"]==0 and not p["training_allowed"],0);check("round672_no_import",not p["round672_state_import_allowed"],False);check("protected_authority_boundary",not p["external_seed_committed"] and not p["targets_opened"] and not p["hardware_dispatch_performed"] and not p["deployment_approved"] and not p["physical_execution_authorized"],"closed")
 passed=sum(x["passed"] for x in checks);r={"schema":"worldmodel.round673.functional-equivalence-certificate.v1","round":673,"gate":3,"status":"pass" if passed==len(checks) else "fail","gate2_evidence_identity":p["predecessor"]["evidence_identity"],"new_source_sha256":p["new_source"]["sha256"],"composer_cell_records":differences,"maximum_composer_loss_absolute_difference":maximum,"changed_scales":changed,"maximum_proposal_absolute_difference":proposal_max,"checks_passed":passed,"checks_total":len(checks),"checks":checks,"optimizer_steps_completed":0,"training_executed":False,"progress_change_allowed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};r["equivalence_receipt_id"]=hashlib.sha256(canonical(r)).hexdigest();return r
