from __future__ import annotations

import json
import platform
import shutil
from pathlib import Path

import gymnasium
import mani_skill
import numpy as np
import torch

from src.round678_baseline_training import DevelopmentTensorStore, behavior_cloning_loss, tdmpc2_losses
from src.round678_comparison_providers import TASKS
from src.round678_protected_comparison_custody import canonical_id, sha256
from src.round678_task_policy_adapter import TaskPolicyArchitectureAdapter
from src.round678_tdmpc2_adapter import TDMPC2ArchitectureAdapter


ROOT=Path(__file__).resolve().parent; CAMPAIGN=ROOT/"specs/round678_baseline_training_campaign.json"; TENSOR=ROOT/"data/round678-development-training/training-tensors.npz"; OUT=ROOT/"build-round678-comparison/training-environment-preflight.json"


def unchanged(before:list[torch.Tensor],module:torch.nn.Module)->bool:return all(torch.equal(left,right.detach().cpu()) for left,right in zip(before,module.parameters()))


def main()->None:
    campaign=json.loads(CAMPAIGN.read_text(encoding="utf-8")); cuda=torch.cuda.is_available() and torch.cuda.device_count()==1; device=torch.device("cuda:0") if cuda else torch.device("cpu"); store=DevelopmentTensorStore(TENSOR); torch.manual_seed(678990)
    td=TDMPC2ArchitectureAdapter(ROOT,seed=campaign["tdmpc2"]["seed"]); td_before=[p.detach().cpu().clone() for p in td.model.parameters()]; td.model.to(device); torch.cuda.reset_peak_memory_stats(device) if cuda else None
    batch=store.sequence_batch(seed=campaign["tdmpc2"]["seed"],batch_size=campaign["tdmpc2"]["batch_size"],horizon=campaign["tdmpc2"]["sequence_horizon"],draw=0); batch=type(batch)(*(value.to(device) if isinstance(value,torch.Tensor) else value for value in (batch.observation,batch.action,batch.utility,batch.terminated,batch.task,batch.starts))); losses=tdmpc2_losses(td,batch); losses["model_loss"].backward(); td_grad_finite=all(p.grad is None or torch.isfinite(p.grad).all() for p in td.model.parameters()); td.model.zero_grad(set_to_none=True); losses["policy_loss"].backward(); td_policy_grad_finite=all(p.grad is None or torch.isfinite(p.grad).all() for p in td.model.parameters()); td.model.zero_grad(set_to_none=True); td_peak=int(torch.cuda.max_memory_allocated(device)) if cuda else 0; td.model.to("cpu"); td_unchanged=unchanged(td_before,td.model); del batch,losses,td; torch.cuda.empty_cache() if cuda else None
    policies=TaskPolicyArchitectureAdapter(seed=678501); policy_before=[p.detach().cpu().clone() for p in policies.policies.parameters()]; policy_peaks={}; policy_finite={}
    for task_index,task in enumerate(TASKS):
        model=policies.policies[task].to(device); torch.cuda.reset_peak_memory_stats(device) if cuda else None; run=campaign["task_policies"]["runs"][task_index]; obs,target,_=store.policy_batch(task=task_index,seed=run["seed"],batch_size=campaign["task_policies"]["batch_size"],draw=0); loss=behavior_cloning_loss(policies,task,obs.to(device),target.to(device)); loss.backward(); policy_finite[task]=bool(torch.isfinite(loss) and all(p.grad is None or torch.isfinite(p.grad).all() for p in model.parameters())); model.zero_grad(set_to_none=True); policy_peaks[task]=int(torch.cuda.max_memory_allocated(device)) if cuda else 0; model.to("cpu"); del obs,target,loss; torch.cuda.empty_cache() if cuda else None
    policies_unchanged=unchanged(policy_before,policies.policies); total_memory=int(torch.cuda.get_device_properties(0).total_memory) if cuda else 0; maximum_peak=max([td_peak,*policy_peaks.values()]); disk_free=int(shutil.disk_usage(ROOT).free); total_examples=campaign["tdmpc2"]["optimizer_steps"]*campaign["tdmpc2"]["batch_size"]*campaign["tdmpc2"]["sequence_horizon"]+sum(run["optimizer_steps"]*campaign["task_policies"]["batch_size"] for run in campaign["task_policies"]["runs"])
    checks={"single_cuda_device_available":cuda,"cuda_device_has_at_least_8gb":total_memory>=8_000_000_000,"exact_td_batch_forward_backward_finite":td_grad_finite and td_policy_grad_finite,"exact_three_policy_batches_forward_backward_finite":all(policy_finite.values()),"measured_peak_has_two_x_plus_one_gb_headroom":total_memory>=2*maximum_peak+1_000_000_000,"disk_has_at_least_10gb_free":disk_free>=10_000_000_000,"parameters_unchanged_without_optimizer_step":td_unchanged and policies_unchanged,"frozen_total_example_consumption_exact":total_examples==6_912_000,"runtime_versions_present":all(isinstance(value,str) and value for value in (platform.python_version(),torch.__version__,np.__version__,gymnasium.__version__,mani_skill.__version__)),"training_tensor_current":sha256(TENSOR)==campaign["training_tensor_sha256"],"no_optimizer_created_or_step_executed":True,"no_protected_access_or_hardware_dispatch":True}
    stable_environment={"python":platform.python_version(),"torch":torch.__version__,"torch_cuda":torch.version.cuda,"numpy":np.__version__,"gymnasium":gymnasium.__version__,"mani_skill":mani_skill.__version__,"cuda_device_name":torch.cuda.get_device_name(0) if cuda else None,"cuda_total_memory_bytes":total_memory,"td_exact_batch_peak_allocated_bytes":td_peak,"policy_exact_batch_peak_allocated_bytes":policy_peaks,"minimum_disk_free_requirement_bytes":10_000_000_000,"observed_disk_requirement_passed":disk_free>=10_000_000_000}
    report={"schema":"worldmodel.round678.training-environment-preflight.v1","round":678,"checks":checks,"checks_passed":sum(checks.values()),"checks_total":len(checks),"passed":all(checks.values()),"environment":stable_environment,"campaign_sha256":sha256(CAMPAIGN),"training_tensor_sha256":sha256(TENSOR),"frozen_optimizer_step_count":15000,"frozen_training_example_consumption":total_examples,"optimizer_created":False,"optimizer_steps_executed":0,"parameter_updates":0,"training_executed":False,"protected_artifacts_read":False,"hardware_dispatch_count":0,"percentage_awarded":0.0,"claim_boundary":"Development-only exact-batch GPU compatibility probe; no optimizer, parameter update, real training, protected access, or hardware dispatch."}; report["evidence_id"]=canonical_id(report); OUT.parent.mkdir(parents=True,exist_ok=True); OUT.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8"); print(json.dumps(report,indent=2))
    if not report["passed"]: raise SystemExit(1)


if __name__=="__main__":main()
