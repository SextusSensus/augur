from __future__ import annotations
import hashlib,json,tempfile
from pathlib import Path
from src.round672_architecture_training_preregistration import Round672ArchitecturePreregistrationError,execute,materialize
from src.variable_scene_reasoning_contract import canonical
ROOT=Path(__file__).resolve().parent;POLICY=ROOT/"specs/round672_gate5_architecture_training_preregistration.json";RESULT=ROOT/"data/round-672-architecture-training-preregistration.json";EVIDENCE=ROOT/"data/round-672-architecture-training-preregistration-evidence.json"
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def valid(value,key):copy=dict(value);digest=copy.pop(key,None);return digest==hashlib.sha256(canonical(copy)).hexdigest()
def main():
 p=json.loads(POLICY.read_text());r=json.loads(RESULT.read_text());original=sha(RESULT);checks=[]
 def c(name,value):checks.append({"name":name,"passed":bool(value)})
 c("certificate_is_content_addressed",valid(r,"architecture_preregistration_receipt_id"))
 c("gate4_lineage_is_exact",r["gate4_evidence_identity"]==p["predecessor"]["evidence_identity"] and sha(ROOT/p["predecessor"]["path"])==p["predecessor"]["sha256"])
 c("architecture_source_is_pinned",r["architecture_source_sha256"]==p["architecture_source"]["sha256"]==sha(ROOT/p["architecture_source"]["path"]) and r["architecture_id"]=="hierarchical_relational_dynamics_v1")
 inv=r["parameter_inventory"]
 c("parameter_inventory_is_exact",inv=={"shared_core":397696,"body_adapters":60256,"task_adapters":77472,"heads_and_embeddings":10116,"total":545540} and r["primary_parameter_count"]==1636620)
 arch=p["architecture"]
 c("one_relational_shared_core_has_no_slot_embedding",arch["width"]==128 and arch["layers"]==3 and arch["heads"]==8 and arch["native_slot_position_embedding"] is False and arch["permutation_equivariant_when_tokens_and_edges_are_reindexed_together"])
 probe=r["architecture_probe"]
 c("disposable_forward_probe_is_finite_and_equivariant",probe["all_outputs_finite"] and probe["permutation_equivariance_max_abs_error"]<=2e-5 and probe["state_only_action_tokens_masked"] and probe["disposable_model_destroyed_after_probe"] and all(x==[2,12] for x in probe["output_shapes"].values()))
 ens=p["primary_ensemble"]
 c("three_primary_members_and_uncertainty_are_frozen",ens["seeds"]==[672501,672502,672503] and ens["epistemic_statistic"] and ens["retry_count"]==0 and ens["checkpoint_selection"]=="none")
 train=p["development_training"]
 c("development_training_is_role_bounded",train["only_role"]=="development_train" and train["retained_episode_count"]==254 and train["one_step_example_count"]==36084 and train["terminal_safe_horizons"]==[1,2,5,10,25] and train["early_stopping"] is False and train["checkpoint_selection"] is False)
 obj=p["multi_horizon_objective"]
 c("multi_horizon_teacher_forced_and_closed_loop_weights_are_exact",sum(obj["horizon_weights"].values())==1.0 and sum(obj["rollout_modes"].values())==1.0 and obj["rollout_modes"]=={"teacher_forced":0.6,"closed_loop":0.4} and obj["future_goal_leakage_forbidden"] and obj["evaluation_statistics_forbidden"])
 c("topology_contact_validity_and_physics_losses_are_distinct",all(obj[x] for x in ("continuous","wrapped_angle","quaternion","contact","validity","reconstruction","physics_residual","exact_copy_and_padding")))
 norm=p["normalization"]
 c("normalization_is_development_or_support_only",norm["development_fit"].endswith("development_train only") and norm["support_fit"].endswith("support_train only") and norm["protected_final_targets_forbidden"] and norm["frozen_before_corresponding_calibration"])
 ab=p["development_ablations"]
 c("causal_ablations_have_fixed_seeds_and_budgets",[ab[x]["seed"] for x in ("state_only","one_step_only","no_body_adapter","no_task_adapter","no_relations")]==[672511,672512,672513,672514,672515] and ab["specialists"]["total_steps"]==6000 and ab["legacy_flat_round671"]["training_steps"]==0)
 dev=p["development_step_budget"];support=p["support_adaptation"];budget=p["campaign_step_budget"]
 c("optimizer_budget_is_exact_and_bounded",dev["maximum"]==38000 and support["maximum"]==8000 and budget["total_maximum"]==46000 and budget["budget_increase_forbidden"])
 c("support_adaptation_freezes_shared_core",support["shared_core_frozen"] and support["roles_in_order"]==["support_train","support_calibration"] and support["normalization_and_delay_fit_support_only"] and support["final_role_access_forbidden"])
 bases=p["baselines"]
 c("all_required_baselines_are_declared",set(bases)=={"persistence","physics_proposal","state_only","from_scratch","task_specialists","zero_shot","action_permutation","simple_controllers","legacy_flat"})
 cal=p["calibration"]
 c("uncertainty_is_axis_and_horizon_specific",cal["axes"]==["body","task","horizon","rollout_mode"] and cal["separate_teacher_forced_and_closed_loop"] and cal["separate_prediction_and_decision_risk"] and cal["threshold_reuse_across_axes_forbidden"] and cal["final_roles_forbidden"])
 acc=p["acceptance"]
 c("fresh_factorial_acceptance_is_conjunctive",acc["all_primary_requirements_conjunctive"] and acc["failure_on_either_factorial_axis_rejects_broad_generalization"] and len(acc["fresh_task_adapted_must_beat"])==6 and len(acc["fresh_embodiment_adapted_must_beat"])==6 and acc["decision_learned_utilization_min"]>0 and acc["decision_constraint_violation_excess_max"]==0)
 c("protected_roles_have_single_frozen_order",r["protected_order"]==p["protected_order"]==["within_domain_replay_test","task_transfer_test","embodiment_transfer_test","stress","decision"])
 c("freeze_and_zero_retry_rules_are_all_active",all(p["retry_and_freeze"].values()) and r["zero_retry_after_positive_step_or_target_open"])
 boundary=p["claim_boundary"]
 c("claim_boundary_refuses_environment_hardware_and_deployment_overclaim",boundary["zero_shot_and_adapted_reported_separately"] and boundary["joint_transfer_reported_separately"] and all(boundary[x] is False for x in ("general_environment_understanding","visual_perception","live_hardware_control","independent_safety_approval","deployment_approved","physical_execution_authorized")))
 c("no_campaign_state_values_targets_training_or_authority",all(r[x] is False for x in ("campaign_model_initialized","normalization_fitted","external_seed_committed","targets_created","targets_opened","training_executed","hardware_dispatch_performed","deployment_approved","physical_execution_authorized")) and r["progress_percent"]==97.34)
 second=False
 try:execute(ROOT,POLICY,RESULT)
 except Round672ArchitecturePreregistrationError as exc:second=str(exc)=="Round 672 Gate 5 already exists"
 c("second_execution_fails_without_mutation",second and sha(RESULT)==original)
 mutation=False
 with tempfile.TemporaryDirectory() as td:
  bad=json.loads(json.dumps(p));bad["development_step_budget"]["maximum"]+=1;bp=Path(td)/"policy.json";bo=Path(td)/"result.json";bp.write_text(json.dumps(bad))
  try:execute(ROOT,bp,bo)
  except Round672ArchitecturePreregistrationError:mutation=not bo.exists()
 c("budget_mutation_fails_before_output",mutation)
 slot=False
 with tempfile.TemporaryDirectory() as td:
  bad=json.loads(json.dumps(p));bad["architecture"]["native_slot_position_embedding"]=True;bp=Path(td)/"policy.json";bo=Path(td)/"result.json";bp.write_text(json.dumps(bad))
  try:execute(ROOT,bp,bo)
  except Round672ArchitecturePreregistrationError:slot=not bo.exists()
 c("native_slot_embedding_mutation_fails_before_output",slot)
 evidence={"schema":"worldmodel.round672.architecture-training-preregistration-evidence.v1","round":672,"gate":5,"status":"pass" if all(x["passed"] for x in checks) else "fail","gate4_evidence_identity":r["gate4_evidence_identity"],"certificate_receipt_id":r["architecture_preregistration_receipt_id"],"result_sha256":original,"policy_sha256":sha(POLICY),"architecture_source_sha256":r["architecture_source_sha256"],"implementation_sha256":sha(ROOT/"src/round672_architecture_training_preregistration.py"),"cli_sha256":sha(ROOT/"build_round672_architecture_training_preregistration.py"),"checks":checks,"checks_passed":sum(x["passed"] for x in checks),"checks_total":len(checks),"parameter_count_per_model":inv["total"],"primary_member_count":3,"campaign_maximum_steps":46000,"progress_percent":97.34,"external_seed_committed":False,"targets_created":False,"targets_opened":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();EVIDENCE.write_bytes(canonical(evidence));print(json.dumps(evidence,indent=2));return 0 if evidence["status"]=="pass" else 1
if __name__=="__main__":raise SystemExit(main())
