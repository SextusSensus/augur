from __future__ import annotations
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.panda_push_hybrid_preregistration import PandaPushHybridPreregistrationError,compile_panda_push_hybrid_preregistration
from src.variable_scene_reasoning_contract import canonical
GATE5=ROOT/"data/round-665-panda-push-analytic-prior-evidence.json";POLICY=ROOT/"specs/round665_gate6_panda_push_hybrid_experiment_policy.json";GATE5_ID="6af03b2b8ef554572dff1bf08307709e66f1f9baaffd966c550744d463f3ceec";POLICY_SHA="5a99ac106715cfa4abea1315b55094032bef570496fc96adbbf5b5a86e22788e"
def build(gate5=GATE5,policy=POLICY):return compile_panda_push_hybrid_preregistration(gate5,policy)
def refused(fn):
 try:fn();return False
 except (PandaPushHybridPreregistrationError,ValueError,OSError,KeyError):return True
def main()->int:
 inputs=(GATE5,POLICY);before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs};r=build();checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 check("gate5_analytic_prior_evidence_is_exact",r["gate5_evidence_identity"]==GATE5_ID)
 check("frozen_experiment_policy_is_exact",r["policy_sha256"]==POLICY_SHA)
 check("three_model_families_are_frozen",set(r["models"])=={"hybrid_residual","learned_only","state_only"})
 check("hybrid_and_learned_only_have_equal_parameter_budgets",r["models"]["hybrid_residual"]["parameter_count"]==r["models"]["learned_only"]["parameter_count"]==5898)
 check("state_only_ablation_excludes_action_dimensions",r["models"]["state_only"]["input_dimension"]==13 and r["models"]["hybrid_residual"]["input_dimension"]==16)
 check("goal_is_exactly_copied_by_all_models",all(model["goal_prediction"]=="exact copy" for model in r["models"].values()))
 check("equal_fixed_training_budgets_have_no_selection_or_retry",r["training"]["steps_per_model"]==1000 and r["training"]["total_optimizer_steps"]==3000 and not r["training"]["validation_selection"] and not r["training"]["early_stopping"] and r["training"]["retry_count"]==0)
 check("deterministic_cpu_float32_training_is_frozen",r["training"]["device"]=="cpu" and r["training"]["float_dtype"]=="float32" and r["training"]["deterministic_algorithms"])
 check("continuous_and_contact_losses_are_explicit",r["training"]["continuous_loss"].startswith("mean squared") and r["training"]["contact_loss"]=="binary cross entropy with logits" and r["training"]["contact_loss_weight"]==0.25)
 check("six_required_comparisons_and_linear_fit_are_frozen",r["baselines"]==["analytic_prior","persistence","train_only_linear_residual","learned_only","state_only","action_permutation"] and r["linear_residual_baseline"]["fit"].startswith("closed-form ridge") and r["linear_residual_baseline"]["ridge"]==0.000001 and not r["linear_residual_baseline"]["protected_role_access"])
 check("autoregressive_horizons_one_five_ten_are_frozen",r["rollout"]["horizons"]==[1,5,10] and r["rollout"]["autoregressive"] and r["rollout"]["no_simulator_calls"])
 check("calibration_is_postcheckpoint_and_nonselective",r["calibration"]["opened_after_all_final_checkpoints_exist"] and r["calibration"]["checkpoint_selection_forbidden"] and r["calibration"]["coverage"]==0.9)
 check("heldout_and_stress_open_once_with_negative_transfer_reporting",r["evaluation"]["roles"]==["heldout","stress"] and r["evaluation"]["open_once"] and r["evaluation"]["negative_transfer_reported"])
 check("acceptance_is_conjunctive_and_includes_long_horizon_action_and_stress",r["acceptance"]["all_criteria_required"] and "hybrid_vs_analytic_horizon10_rmse_ratio_max" in r["acceptance"] and "permuted_vs_true_hybrid_one_step_rmse_ratio_min" in r["acceptance"] and "hybrid_stress_vs_analytic_one_step_rmse_ratio_max" in r["acceptance"])
 unsigned=dict(r);receipt=unsigned.pop("hybrid_preregistration_receipt_id");check("complete_preregistration_is_content_addressed",receipt==hashlib.sha256(canonical(unsigned)).hexdigest())
 with tempfile.TemporaryDirectory(prefix="wm665-g6-") as temporary:
  root=Path(temporary);out=root/"prereg.json";run=subprocess.run([sys.executable,str(ROOT/"compile_panda_push_hybrid_preregistration.py"),"--output",str(out)],cwd=ROOT,capture_output=True,text=True,timeout=120);mutated=root/"policy.json";value=json.loads(POLICY.read_text());value["training"]["retry_count"]=1;mutated.write_bytes(canonical(value));check("cli_is_deterministic_inputs_immutable_mutations_fail_and_targets_remain_closed",run.returncode==0 and json.loads(out.read_text())==r==build() and before=={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs} and refused(lambda:build(policy=mutated)) and not r["calibration_targets_opened"] and not r["heldout_targets_opened"] and not r["stress_targets_opened"] and not r["training_executed"] and not r["hardware_dispatch_performed"] and not r["deployment_approved"] and not r["physical_execution_authorized"])
 passed=sum(x["passed"] for x in checks);evidence={"schema":"worldmodel.round665.panda-push-hybrid-preregistration-evidence.v1","round":665,"gate":6,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"gate5_evidence_identity":GATE5_ID,"hybrid_preregistration_receipt_id":receipt,"model_parameter_counts":{k:v["parameter_count"] for k,v in r["models"].items()},"total_optimizer_steps":r["training"]["total_optimizer_steps"],"acceptance":r["acceptance"],"calibration_targets_opened":False,"heldout_targets_opened":False,"stress_targets_opened":False,"training_executed":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};evidence["evidence_identity"]=hashlib.sha256(canonical(evidence)).hexdigest();(ROOT/"data/round-665-panda-push-hybrid-preregistration-evidence.json").write_bytes(canonical(evidence));assert len(checks)==passed==16,json.dumps(evidence,indent=2);print(json.dumps(evidence,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
