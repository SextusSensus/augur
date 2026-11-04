from __future__ import annotations
import hashlib, json
from pathlib import Path

ROOT=Path(__file__).resolve().parent; SPEC=ROOT/"specs/round678_baseline_training_campaign.json"; TENSOR=ROOT/"data/round678-development-training/training-tensors.npz"; OUT=ROOT/"build-round678-comparison/baseline-training-contract-audit.json"
def canonical(v): return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()
def main():
 s=json.loads(SPEC.read_text()); t=s["tdmpc2"]; p=s["task_policies"]; a=s["authorization"]; c=s["checkpoint_policy"]
 raw=[
  ("schema",s["schema"]=="worldmodel.round678.baseline-training-campaign.v1"),
  ("frozen_before_training",s["status"]=="frozen_before_runner_implementation_preflight_optimizer_creation_or_training"),
  ("tensor_identity",hashlib.sha256(TENSOR.read_bytes()).hexdigest()==s["training_tensor_sha256"]),
  ("tdmpc2_pinned",t["source_commit"]=="e9f59321933cbc8e11a002b842adc7d4ffae8ff1" and t["pretrained_checkpoint"] is False),
  ("tdmpc2_architecture_exact",t["model_size_label"]==5 and t["parameter_count"]==5329710),
  ("tdmpc2_budget_exact",t["optimizer_steps"]==6000 and t["batch_size"]==256 and t["sequence_horizon"]==3),
  ("tdmpc2_upstream_losses",t["losses"]=={"latent_consistency_coefficient":20.0,"utility_reward_coefficient":0.1,"value_coefficient":0.1,"policy_entropy_coefficient":0.0001,"temporal_weight_rho":0.5}),
  ("three_policy_runs",len(p["runs"])==3 and {x["task"] for x in p["runs"]}=={"PickCube-v1","PushCube-v1","PegInsertionSide-v1"}),
  ("policy_budgets_exact",all(x["optimizer_steps"]==3000 for x in p["runs"]) and p["batch_size"]==256),
  ("terminal_only",c["terminal_checkpoint_only"] is True and c["best_loss_checkpoint_selection"] is False and c["calibration_or_test_checkpoint_selection"] is False),
  ("failure_preserved",c["failed_run_preserved"] is True and c["retry_after_any_protected_open"] is False),
  ("whole_episode_td_windows",t["whole_episode_window_sampling"] is True and "do not cross episode" in s["sampling"]["tdmpc2"]),
  ("development_roles_only",s["comparison_interpretation"]["training_data_roles_equal"] is True and s["sampling"]["calibration_rows"] is False and s["sampling"]["protected_rows"] is False),
  ("compute_not_falsely_equalized",s["comparison_interpretation"]["training_compute_equalized"] is False),
  ("resource_accounting_complete",set(s["resource_accounting_required"])=={"trainable_parameter_count","optimizer_steps","transition_examples_consumed","accelerator_model","accelerator_time_seconds","wall_time_seconds","peak_accelerator_memory_bytes","terminal_checkpoint_bytes"}),
  ("implementation_only_authority",a["runner_implementation"] is True and a["zero_step_runner_preflight"] is True),
  ("optimizer_training_closed",a["optimizer_creation"] is False and a["training"] is False),
  ("protected_hardware_closed",a["calibration_access"] is False and a["protected_access"] is False and a["hardware_dispatch"] is False and a["deployment_approved"] is False and a["physical_execution"] is False),
 ]
 checks=[{"name":n,"passed":bool(v)} for n,v in raw]; r={"schema":"worldmodel.round678.baseline-training-contract-audit.v1","passed":all(x["passed"] for x in checks),"checks_passed":sum(x["passed"] for x in checks),"checks_total":len(checks),"spec_sha256":hashlib.sha256(SPEC.read_bytes()).hexdigest(),"checks":checks,"optimizer_created":False,"training_executed":False,"protected_artifacts_read":False,"hardware_dispatch_performed":False};r["evidence_id"]=hashlib.sha256(canonical(r)).hexdigest();OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(r,indent=2)+"\n");print(json.dumps(r,indent=2));return 0 if r["passed"] else 1
if __name__=="__main__":raise SystemExit(main())
