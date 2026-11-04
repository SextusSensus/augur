from __future__ import annotations
import copy,hashlib,json,sys
from pathlib import Path
import torch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.multitask_architecture_preregistration import MultitaskArchitecturePreregistrationError,materialize
from src.typed_token_dynamics_v2 import build_typed_token_dynamics_v2,typed_token_dynamics_v2_manifest
from src.variable_scene_reasoning_contract import canonical
GATE4=ROOT/"data/round-671-multiaxis-role-commitment-evidence.json";POLICY=ROOT/"specs/round671_gate5_multitask_architecture_training_preregistration.json";ARCH=ROOT/"src/typed_token_dynamics_v2.py"
def main():
 gate4=json.loads(GATE4.read_text());policy=json.loads(POLICY.read_text());ash=hashlib.sha256(ARCH.read_bytes()).hexdigest();prior_path=ROOT/policy["analytic_prior_lineage"]["path"];prior=json.loads(prior_path.read_text());psh=hashlib.sha256(prior_path.read_bytes()).hexdigest();cert=materialize(gate4,policy,ash,psh,prior);checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 def rejected(fn):
  try:fn()
  except (MultitaskArchitecturePreregistrationError,ValueError,KeyError):return True
  return False
 manifest=typed_token_dynamics_v2_manifest();conditioned=build_typed_token_dynamics_v2();state_only=build_typed_token_dynamics_v2(state_only=True)
 state_only.load_state_dict(conditioned.state_dict());conditioned.eval();state_only.eval();values=torch.zeros((1,28));changed_values=values.clone();changed_values[:,14:]=1.;codes=torch.zeros((1,28,8));valid=torch.ones((1,28),dtype=torch.bool);actions=torch.zeros((1,28),dtype=torch.bool);actions[:,14:]=True
 with torch.no_grad(): conditioned_changed=not torch.equal(conditioned(values,codes,valid,actions),conditioned(changed_values,codes,valid,actions)); state_only_invariant=torch.equal(state_only(values,codes,valid,actions),state_only(changed_values,codes,valid,actions))
 check("single_shared_architecture_is_frozen",manifest["id"]=="shared_typed_token_transformer_v2" and policy["architecture"]["shared_weights_across_all_tasks_and_bodies"])
 check("parameter_inventory_is_exact",sum(p.numel() for p in conditioned.parameters())==sum(p.numel() for p in state_only.parameters())==cert["parameter_count_per_model"]==17697)
 check("task_body_and_all_descriptor_fields_are_consumed",manifest["descriptor_code_fields"]==["channel","quantity","unit","frame","topology","component","body","task"] and manifest["task_and_body_descriptors_consumed"])
 check("valid_and_action_masks_are_explicit",manifest["valid_mask_is_explicit"] and manifest["action_mask_is_explicit"] and "explicit_action_mask" in manifest["state_only_difference"] and conditioned_changed and state_only_invariant)
 check("physics_proposals_and_bounded_residual_are_frozen",len(policy["physics_proposals"])==8 and policy["physics_proposals"]["residual_gate"].startswith("tanh") and "analytic prior" in policy["physics_proposals"]["panda-contact-push"])
 check("continuous_wrapped_discrete_and_exact_copy_losses_are_distinct",policy["loss"]["continuous"].startswith("masked Huber") and policy["loss"]["wrapped_angles"].startswith("atan2") and policy["loss"]["panda_contact"].startswith("binary cross entropy") and policy["loss"]["panda_goal"].startswith("exact copy"))
 check("three_primary_members_have_fixed_seeds",cert["primary_member_count"]==3 and policy["primary_ensemble"]["seeds"]==[671501,671502,671503])
 check("development_data_and_task_balance_are_exact",cert["development_episode_count"]==254 and cert["development_example_count"]==36084 and sum(policy["loss"]["task_source_weights"].values())==1.0)
 check("optimizer_budget_is_exact_and_bounded",policy["training"]["primary_optimizer_steps"]==8520 and policy["training"]["state_only_optimizer_steps"]==2840 and policy["training"]["specialist_optimizer_steps"]["total"]==2840 and cert["maximum_total_optimizer_steps"]==14200)
 check("calibration_cannot_select_models_or_open_holdouts",policy["calibration"]["calibration_is_not_model_selection"] and policy["calibration"]["whole_task_and_whole_embodiment_holdouts_forbidden"])
 check("protected_roles_open_once_in_order",cert["protected_role_order"]==["within_domain_replay_test","whole_task_holdout","whole_embodiment_holdout","stress"] and policy["protected_evaluation"]["open_count_each"]==1)
 check("claim_boundary_is_exposure_honest",not cert["historically_unseen"] and not cert["cryptographically_blind"] and cert["strong_claim_requires_fresh_external_evaluation"])
 check("only_disposable_architecture_probe_initializes",cert["architecture_verification_probe_allowed"] and not cert["campaign_model_initialized"] and not cert["normalization_fitted"] and not cert["targets_opened"] and not cert["training_executed"] and not cert["hardware_dispatch_performed"] and not cert["deployment_approved"] and not cert["physical_execution_authorized"])
 changed=copy.deepcopy(policy);changed["training"]["maximum_total_optimizer_steps"]+=1;check("budget_mutation_is_rejected",rejected(lambda:materialize(gate4,changed,ash,psh,prior)))
 changed=copy.deepcopy(policy);changed["claim_boundary"]["cryptographically_blind"]=True;check("false_blinding_claim_is_rejected",rejected(lambda:materialize(gate4,changed,ash,psh,prior)))
 changed=copy.deepcopy(gate4);changed["checks_passed"]=0;check("stale_gate4_lineage_is_rejected",rejected(lambda:materialize(changed,policy,ash,psh,prior)))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round671.multitask-architecture-training-preregistration-evidence.v1","round":671,"gate":5,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"gate4_evidence_identity":gate4["evidence_identity"],"policy_sha256":hashlib.sha256(POLICY.read_bytes()).hexdigest(),"architecture_source_sha256":ash,"certificate_receipt_id":cert["multitask_architecture_preregistration_receipt_id"],"parameter_count_per_model":17697,"primary_member_count":3,"maximum_total_optimizer_steps":14200,"architecture_probe_initialized":True,"campaign_model_initialized":False,"normalization_fitted":False,"targets_opened":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-671-multitask-architecture-preregistration.json").write_bytes(canonical(cert));(ROOT/"data/round-671-multitask-architecture-preregistration-evidence.json").write_bytes(canonical(e));assert passed==len(checks)==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
