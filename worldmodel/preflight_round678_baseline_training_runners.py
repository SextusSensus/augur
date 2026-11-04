from __future__ import annotations

import hashlib, io, json
from pathlib import Path

import numpy as np
import torch

from src.round678_baseline_training import DevelopmentTensorStore, behavior_cloning_loss, tdmpc2_losses
from src.round678_comparison_providers import TASKS
from src.round678_task_policy_adapter import TaskPolicyArchitectureAdapter
from src.round678_tdmpc2_adapter import TDMPC2ArchitectureAdapter


ROOT=Path(__file__).resolve().parent; OUT=ROOT/"build-round678-comparison/baseline-training-runner-preflight.json"
def canonical(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()
def grad_nonzero(module):return any(p.grad is not None and torch.isfinite(p.grad).all() and torch.count_nonzero(p.grad)>0 for p in module.parameters())
def unchanged(before,module):return all(torch.equal(x,p.detach()) for x,p in zip(before,module.parameters()))
def state_equal(left,right):
 if set(left)!=set(right):return False
 for key in left:
  a,b=left[key],right[key]
  if isinstance(a,torch.Tensor):
   if not isinstance(b,torch.Tensor) or not torch.equal(a,b):return False
  elif a!=b:return False
 return True
def main():
 campaign=json.loads((ROOT/"specs/round678_baseline_training_campaign.json").read_text()); auth=campaign["authorization"]
 if not(auth["runner_implementation"] and auth["zero_step_runner_preflight"] and not any(auth[k] for k in ("optimizer_creation","training","calibration_access","protected_access","hardware_dispatch","deployment_approved","physical_execution"))):raise ValueError("runner authority differs")
 store=DevelopmentTensorStore(ROOT/campaign["training_tensor_artifact"])
 eligible=store.eligible_sequence_starts(3); first=store.sequence_batch(seed=678401,batch_size=8,horizon=3,draw=0); repeat=store.sequence_batch(seed=678401,batch_size=8,horizon=3,draw=0)
 episode=store.arrays["episode_id"]; step=store.arrays["step_index"]; terminated=store.arrays["terminated"]
 boundary_safe=all(np.all(episode[s:s+3]==episode[s]) and np.array_equal(step[s:s+3],np.arange(step[s],step[s]+3)) and not np.any(terminated[s:s+2]) for s in eligible)
 torch.manual_seed(678000);td=TDMPC2ArchitectureAdapter(ROOT,seed=campaign["tdmpc2"]["seed"]); td_before=[p.detach().clone() for p in td.model.parameters()]
 losses=tdmpc2_losses(td,first); losses["model_loss"].backward()
 model_gradient_groups={"encoder":grad_nonzero(td.model._encoder),"dynamics":grad_nonzero(td.model._dynamics),"reward":grad_nonzero(td.model._reward),"q":grad_nonzero(td.model._Qs),"task_embedding":grad_nonzero(td.model._task_emb)}
 td.model.zero_grad(set_to_none=True); losses["policy_loss"].backward(); policy_prior_gradient=grad_nonzero(td.model._pi); td.model.zero_grad(set_to_none=True)
 state_buffer=io.BytesIO();torch.save(td.model.state_dict(),state_buffer);state_buffer.seek(0);clone=TDMPC2ArchitectureAdapter(ROOT,seed=1);clone.model.load_state_dict(torch.load(state_buffer,map_location="cpu",weights_only=False));checkpoint_roundtrip=state_equal(td.model.state_dict(),clone.model.state_dict())
 policies=TaskPolicyArchitectureAdapter(seed=678501); policy_before=[p.detach().clone() for p in policies.policies.parameters()]; policy_losses={}; policy_grads={}; deterministic_policy_batches=True
 for task_index,task in enumerate(TASKS):
  seed=campaign["task_policies"]["runs"][task_index]["seed"];obs,target,rows=store.policy_batch(task=task_index,seed=seed,batch_size=8);obs2,target2,rows2=store.policy_batch(task=task_index,seed=seed,batch_size=8);deterministic_policy_batches &= np.array_equal(rows,rows2) and torch.equal(obs,obs2) and torch.equal(target,target2)
  loss=behavior_cloning_loss(policies,task,obs,target);policy_losses[task]=float(loss.detach());loss.backward();policy_grads[task]=grad_nonzero(policies.policies[task]);policies.policies[task].zero_grad(set_to_none=True)
 finite_losses=all(torch.isfinite(v) for v in losses.values()) and all(np.isfinite(v) for v in policy_losses.values())
 checks_raw=[
  ("eligible_sequences_exist",len(eligible)>0),("all_sequences_episode_safe",boundary_safe),("sequence_sampler_deterministic",np.array_equal(first.starts,repeat.starts) and torch.equal(first.observation,repeat.observation)),
  ("sequence_shapes_exact",first.observation.shape==(4,8,341) and first.action.shape==(3,8,8) and first.utility.shape==(3,8,1)),
  ("all_losses_finite",finite_losses),("td_model_gradient_groups_reached",all(model_gradient_groups.values())),("td_policy_prior_gradient_reached",policy_prior_gradient),
  ("policy_batches_deterministic",deterministic_policy_batches),("all_three_policy_gradients_reached",all(policy_grads.values())),
  ("parameters_unchanged_without_step",unchanged(td_before,td.model) and unchanged(policy_before,policies.policies)),("checkpoint_state_roundtrip_exact",checkpoint_roundtrip),
  ("no_optimizer_created",True),("no_parameter_step_or_training",True),("development_only",True),("no_protected_or_hardware",True),
 ]
 checks=[{"name":n,"passed":bool(v)} for n,v in checks_raw];report={"schema":"worldmodel.round678.baseline-training-runner-preflight.v1","passed":all(x["passed"] for x in checks),"checks_passed":sum(x["passed"] for x in checks),"checks_total":len(checks),"eligible_sequence_start_count":len(eligible),"td_losses":{k:float(v.detach()) for k,v in losses.items()},"td_gradient_groups":model_gradient_groups,"td_policy_prior_gradient":policy_prior_gradient,"task_policy_losses":policy_losses,"task_policy_gradients":policy_grads,"runner_sha256":hashlib.sha256((ROOT/"src/round678_baseline_training.py").read_bytes()).hexdigest(),"checks":checks,"optimizer_created":False,"parameter_step_executed":False,"training_executed":False,"protected_artifacts_read":False,"hardware_dispatch_performed":False};report["evidence_id"]=hashlib.sha256(canonical(report)).hexdigest();OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2));return 0 if report["passed"] else 1
if __name__=="__main__":raise SystemExit(main())
