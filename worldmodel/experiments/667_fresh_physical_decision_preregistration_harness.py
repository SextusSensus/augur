from __future__ import annotations
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.fresh_physical_decision_preregistration import FreshPhysicalDecisionPreregistrationError,compile_fresh_physical_decision_preregistration
from src.variable_scene_reasoning_contract import canonical
GATE5=ROOT/"data/round-667-fresh-physical-decision-analytic-prior-evidence.json";TYPED=ROOT/"data/round-667-fresh-physical-decision-typed-manifest.json";PRIOR=ROOT/"data/round-667-fresh-physical-decision-analytic-prior.json";POLICY=ROOT/"specs/round667_gate6_gated_hybrid_decision_experiment_policy.json";TRAIN=ROOT/"data/round667-typed/train_transitions.npz";OUTPUT=ROOT/"data/round-667-fresh-physical-decision-preregistration.json";POLICY_SHA="b298f6bfdac61b867570bb30110f39e3ff399c56754063ee91982f15c17d73e7";RECEIPT="80f48f4272a80e946fff39eb7e5f23f5fd99e844841dead2cd1ec3b249c962b6"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def build(policy=POLICY):return compile_fresh_physical_decision_preregistration(GATE5,TYPED,PRIOR,policy,TRAIN)
def refused(fn):
 try:fn();return False
 except (FreshPhysicalDecisionPreregistrationError,ValueError,OSError,KeyError):return True
def main():
 inputs=(GATE5,TYPED,PRIOR,POLICY,TRAIN,OUTPUT);before={str(p):sha(p) for p in inputs};r=build();checks=[]
 def check(n,v):checks.append({"name":n,"passed":bool(v)})
 check("gate5_analytic_prior_evidence_is_exact",r["gate5_evidence_identity"]=="b0d982e4b67aad3edc36750ae3c57f2b79837d980ee0a79ca63ad152314c4c7b")
 check("frozen_experiment_policy_is_exact",sha(POLICY)==POLICY_SHA)
 check("preregistration_receipt_is_exact",r["preregistration_receipt_id"]==RECEIPT)
 u=dict(r);receipt=u.pop("preregistration_receipt_id");check("complete_preregistration_is_content_addressed",receipt==hashlib.sha256(canonical(u)).hexdigest())
 check("four_required_neural_models_are_frozen",set(r["models"])=={"bounded_gated_hybrid","ungated_hybrid","learned_only","state_only"})
 check("bounded_gate_equation_and_limits_are_frozen","sigmoid(gate_logit)" in r["models"]["bounded_gated_hybrid"]["transition"] and r["models"]["bounded_gated_hybrid"]["gate_bounds"]==[0.0,1.0])
 check("conditioned_parameter_budgets_are_comparable",r["models"]["bounded_gated_hybrid"]["parameter_count"]==5963 and r["models"]["ungated_hybrid"]["parameter_count"]==r["models"]["learned_only"]["parameter_count"]==5898)
 check("fixed_runtime_training_budget_is_4800",r["training"]["steps_per_model"]==1200 and r["training"]["total_optimizer_steps"]==4800 and r["training"]["runtime_optimizer_counter_required"])
 check("multi_horizon_loss_weights_are_exact",r["training"]["horizon_weights"]=={"1":.5,"5":.25,"10":.25} and r["training"]["window_length"]==10)
 check("training_has_no_selection_early_stop_or_retry",not r["training"]["validation_selection"] and not r["training"]["early_stopping"] and r["training"]["retry_count"]==0)
 check("calibration_is_postcheckpoint_and_nonselective",r["calibration"]["opened_after_all_final_checkpoints_exist"] and r["calibration"]["checkpoint_selection_forbidden"] and r["calibration"]["coverage"]==.9)
 check("abstention_retention_and_error_separation_are_frozen",r["abstention"]["required_prediction_heldout_retention_minimum"]==.8 and r["abstention"]["required_rejected_to_retained_error_ratio_minimum"]==1.25)
 check("decision_selection_precedes_oracle",r["decision"]["selection_artifact_frozen_before_simulator_oracle"] and len(r["decision"]["models_select_before_oracle"])==5 and r["decision"]["candidate_count"]==9)
 check("prediction_and_decision_acceptance_is_conjunctive",r["acceptance"]["all_criteria_required"] and len(r["acceptance"])==15)
 check("all_protected_targets_outcomes_training_and_authority_are_closed",not r["calibration_targets_opened"] and not r["prediction_heldout_targets_opened"] and not r["stress_targets_opened"] and not r["model_selections_executed"] and not r["decision_outcomes_materialized"] and not r["neural_training_executed"] and not r["learned_claim_authorized"] and not r["hardware_dispatch_performed"] and not r["deployment_approved"] and not r["physical_execution_authorized"])
 with tempfile.TemporaryDirectory(prefix="wm667-g6-") as temp:
  root=Path(temp);out=root/OUTPUT.name;run=subprocess.run([sys.executable,str(ROOT/"compile_fresh_physical_decision_preregistration.py"),"--output",str(out)],cwd=ROOT,capture_output=True,text=True,timeout=120);mut=root/"policy.json";v=json.loads(POLICY.read_text());v["training"]["retry_count"]=1;mut.write_bytes(canonical(v));check("cli_is_deterministic_inputs_immutable_and_retry_mutation_refused",run.returncode==0 and out.read_bytes()==OUTPUT.read_bytes() and before=={str(p):sha(p) for p in inputs} and refused(lambda:build(mut)))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round667.fresh-physical-decision-preregistration-evidence.v1","round":667,"gate":6,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"preregistration_receipt_id":RECEIPT,"total_optimizer_steps":4800,"protected_targets_opened":False,"model_selections_executed":False,"decision_outcomes_materialized":False,"neural_training_executed":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-667-fresh-physical-decision-preregistration-evidence.json").write_bytes(canonical(e));assert len(checks)==passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
