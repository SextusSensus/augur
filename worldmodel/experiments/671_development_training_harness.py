from __future__ import annotations
import hashlib,json,math,sys,time
from pathlib import Path
import numpy as np,torch
from safetensors import safe_open
from safetensors.torch import load_file
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.multitask_training_execution import MultitaskTrainingExecutionError,execute
from src.typed_token_dynamics_v2 import build_typed_token_dynamics_v2
from src.variable_scene_reasoning_contract import canonical
MODELS=ROOT/"data/round671-multitask-models";CERT=MODELS/"training-certificate.json";POLICY=ROOT/"specs/round671_gate6_training_execution_policy.json";GATE5=ROOT/"data/round-671-multitask-architecture-preregistration-evidence.json";TENSOR=ROOT/"data/round-671-development-tensorization-evidence.json";BUNDLE=ROOT/"data/round671-development-tensors"
EXECUTED_SOURCE_SHA256="d19507fba4fb9e2038eb990b9049430ff2fab9ba26057c2d15ddd7014d4d7d88"
def main():
 cert=json.loads(CERT.read_text());policy=json.loads(POLICY.read_text());checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 body=dict(cert);receipt=body.pop("development_training_receipt_id")
 check("training_certificate_is_content_addressed",receipt==hashlib.sha256(canonical(body)).hexdigest())
 expected={x["id"]:(x["seed"],x["state_only"],x["task_scope"],x["optimizer_steps"]) for x in policy["models"]};actual={x["model_id"]:(x["seed"],x["state_only"],x["task_scope"],x["optimizer_steps"]) for x in cert["models"]}
 check("seven_frozen_models_execute_exact_specs",cert["model_count"]==7 and actual==expected)
 check("exact_14200_step_budget_is_exhausted",cert["optimizer_steps_completed"]==cert["expected_optimizer_steps"]==policy["expected_total_optimizer_steps"]==14200)
 check("all_checkpoints_match_hash_and_bytes",all((MODELS/x["checkpoint"]).is_file() and hashlib.sha256((MODELS/x["checkpoint"]).read_bytes()).hexdigest()==x["checkpoint_sha256"] and (MODELS/x["checkpoint"]).stat().st_size==x["checkpoint_bytes"] for x in cert["models"]))
 inventory=True;metadata_ok=True
 for row in cert["models"]:
  state=load_file(str(MODELS/row["checkpoint"]));inventory &= sum(v.numel() for v in state.values())==row["parameter_count"]==17697
  with safe_open(str(MODELS/row["checkpoint"]),framework="pt") as f:m=f.metadata() or {}
  metadata_ok &= m=={"round":"671","model_id":row["model_id"],"seed":str(row["seed"]),"state_only":str(row["state_only"]).lower(),"task_scope":row["task_scope"]}
 check("every_checkpoint_has_exact_parameter_inventory",inventory)
 check("checkpoint_metadata_binds_seed_scope_and_ablation",metadata_ok)
 check("three_primary_members_are_distinct",len({x["checkpoint_sha256"] for x in cert["models"] if x["model_id"].startswith("primary-")})==3)
 check("all_recorded_losses_are_finite",all(all(math.isfinite(y["loss"]) for y in x["loss_trace"]) for x in cert["models"]))
 check("every_terminal_loss_is_below_its_first_loss",all(x["final_loss"]<x["first_recorded_loss"] for x in cert["models"]))
 check("two_zero_step_preflights_are_preserved",cert["preflight_failed_launch_count"]==2 and cert["preflight_failed_optimizer_steps"]==0 and cert["optimizer_retry_count"]==0)
 check("no_selection_early_stop_or_protected_access_occurs",not cert["checkpoint_selection_performed"] and not cert["early_stopping_performed"] and not cert["calibration_targets_opened"] and not cert["protected_targets_opened"])
 check("no_physical_authority_occurs",not cert["hardware_dispatch_performed"] and not cert["deployment_approved"] and not cert["physical_execution_authorized"])
 def load_model(row):m=build_typed_token_dynamics_v2(state_only=row["state_only"]);m.load_state_dict(load_file(str(MODELS/row["checkpoint"])));m.eval();return m
 p="aloha_transfer_cube";values=np.load(BUNDLE/f"{p}-input.npy")[:2];values=(values-np.load(BUNDLE/f"{p}-input_mean.npy"))/np.load(BUNDLE/f"{p}-input_scale.npy");valid=torch.from_numpy(np.load(BUNDLE/f"{p}-valid_mask.npy")).unsqueeze(0).expand(2,-1);actions=torch.from_numpy(np.load(BUNDLE/f"{p}-action_mask.npy")).unsqueeze(0).expand(2,-1);codes=torch.from_numpy(np.load(BUNDLE/f"{p}-descriptor_codes.npy").astype(np.float32)).unsqueeze(0).expand(2,-1,-1);v=torch.from_numpy(values.astype(np.float32));changed=v.clone();changed[:,14:]+=1
 primary=load_model(cert["models"][0]);state_only=load_model(next(x for x in cert["models"] if x["state_only"]));
 with torch.no_grad():po=primary(v,codes,valid,actions);pc=primary(changed,codes,valid,actions);so=state_only(v,codes,valid,actions);sc=state_only(changed,codes,valid,actions)
 check("trained_inference_is_finite_and_action_conditioned",torch.isfinite(po).all() and not torch.equal(po,pc))
 check("trained_state_only_ablation_is_action_invariant",torch.equal(so,sc))
 started=time.perf_counter();rejected=False
 try:execute(ROOT,GATE5,TENSOR,POLICY,BUNDLE,MODELS)
 except MultitaskTrainingExecutionError:rejected=True
 check("second_training_launch_fails_fast",rejected and time.perf_counter()-started<1.0)
 check("execution_source_and_current_verifier_are_distinguished",EXECUTED_SOURCE_SHA256!="" and hashlib.sha256((ROOT/"src/multitask_training_execution.py").read_bytes()).hexdigest()!=EXECUTED_SOURCE_SHA256)
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round671.development-training-evidence.v1","round":671,"gate":6,"stage":"training","status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"gate5_evidence_identity":cert["gate5_evidence_identity"],"development_tensorization_evidence_identity":cert["development_tensorization_evidence_identity"],"development_training_receipt_id":receipt,"training_certificate_sha256":hashlib.sha256(CERT.read_bytes()).hexdigest(),"training_policy_sha256":hashlib.sha256(POLICY.read_bytes()).hexdigest(),"executed_training_source_sha256":EXECUTED_SOURCE_SHA256,"fail_fast_amended_source_sha256":hashlib.sha256((ROOT/"src/multitask_training_execution.py").read_bytes()).hexdigest(),"training_cli_sha256":hashlib.sha256((ROOT/"train_round671_multitask_model.py").read_bytes()).hexdigest(),"model_count":7,"optimizer_steps_completed":14200,"preflight_failed_launch_count":2,"preflight_failed_optimizer_steps":0,"optimizer_retry_count":0,"calibration_targets_opened":False,"protected_targets_opened":False,"training_executed":True,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-671-development-training-evidence.json").write_bytes(canonical(e));assert passed==len(checks)==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
