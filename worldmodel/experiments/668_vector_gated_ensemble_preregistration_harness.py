from __future__ import annotations
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.feasible_robust_decision_preregistration import FeasibleRobustDecisionPreregistrationError,compile_preregistration
from src.variable_scene_reasoning_contract import canonical
GATE6=ROOT/"data/round-668-train-only-analytic-prior-evidence.json";TYPED=ROOT/"data/round-668-typed-materialization-manifest.json";PRIOR=ROOT/"data/round-668-train-only-analytic-prior.json";POLICY=ROOT/"specs/round668_gate7_vector_gated_ensemble_experiment_policy.json";TRAIN=ROOT/"data/round668-typed/train_transitions.npz";OUTPUT=ROOT/"data/round-668-vector-gated-ensemble-preregistration.json";POLICY_SHA="bede88f9222a9ee6d0b52e9f937a84903c7c8ed04e7d5acb0fdb7ecdbbc11141";RECEIPT="a0100d62d63e84a1574cbc4c912fcc5d8ef1109b1ec2725cfc19c18683d7ff95"
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def refused(fn):
 try:fn();return False
 except (FeasibleRobustDecisionPreregistrationError,ValueError,KeyError):return True
def main():
 result=json.loads(OUTPUT.read_text());inputs=(GATE6,TYPED,PRIOR,POLICY,TRAIN,OUTPUT);before={str(p):sha(p) for p in inputs};checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 check("gate6_lineage_is_exact",result["gate6_evidence_identity"]=="fb4174e0aae1655b18499bcdedd52c310c37e043336683553833414b186b90c5")
 check("experiment_policy_is_exact",result["experiment_policy_sha256"]==sha(POLICY)==POLICY_SHA)
 check("preregistration_receipt_is_exact",result["preregistration_receipt_id"]==RECEIPT)
 body=dict(result);receipt=body.pop("preregistration_receipt_id");check("complete_preregistration_is_content_addressed",receipt==hashlib.sha256(canonical(body)).hexdigest())
 check("five_model_families_are_frozen",set(result["models"])=={"vector_gated_hybrid","scalar_gated_hybrid","ungated_hybrid","learned_only","state_only"})
 check("every_learned_family_has_three_members",all(len(model["member_seeds"])==3 for model in result["models"].values()) and result["ensemble"]["member_count"]==3)
 check("all_fifteen_member_seeds_are_unique",len({seed for model in result["models"].values() for seed in model["member_seeds"]})==15)
 check("vector_gate_has_nine_bounded_coordinates",result["models"]["vector_gated_hybrid"]["gate_logit_outputs"]==9 and result["models"]["vector_gated_hybrid"]["gate_bounds"]==[0.,1.])
 check("probabilistic_heads_exist_for_every_family",all(model["dynamic_mean_outputs"]==model["dynamic_log_variance_outputs"]==9 and model["contact_logit_outputs"]==1 for model in result["models"].values()))
 check("parameter_fairness_is_frozen",result["parameter_budget"]["ensemble_member_count_equal_for_all_learned_models"] and result["parameter_budget"]["maximum_principal_member_parameter_difference_fraction"]==.1)
 check("training_budget_is_exact",result["training"]["steps_per_member"]==1000 and result["training"]["member_count_total"]==15 and result["training"]["total_optimizer_steps"]==15000 and result["training"]["retry_count"]==0)
 check("multihorizon_probabilistic_objective_is_frozen",result["training"]["horizon_weights"]=={"1":.35,"5":.25,"10":.2,"20":.2} and "Gaussian negative log likelihood" in result["training"]["continuous_loss"])
 check("conformal_and_selective_risk_rules_are_frozen",result["calibration"]["nominal_trajectory_coverage"]==.9 and result["abstention"]["required_rejected_to_retained_error_ratio_minimum"]==1.25 and result["abstention"]["required_area_under_risk_coverage_ratio_vs_random_maximum"]==.9)
 check("qualified_decision_protocol_is_frozen",result["decision"]["candidate_count"]==16 and result["decision"]["candidate_horizon"]==80 and result["decision"]["selection_artifact_frozen_before_simulator_oracle"])
 check("protected_targets_training_and_authority_are_closed",not any(result[n] for n in ("calibration_targets_opened","prediction_heldout_targets_opened","stress_targets_opened","model_selections_executed","decision_outcomes_materialized","neural_training_executed","learned_claim_authorized","hardware_dispatch_performed","deployment_approved","physical_execution_authorized")))
 with tempfile.TemporaryDirectory(prefix="wm668-g7-") as directory:
  root=Path(directory);out=root/OUTPUT.name;run=subprocess.run([sys.executable,str(ROOT/"compile_feasible_robust_decision_preregistration.py"),"--output",str(out)],cwd=ROOT,capture_output=True,text=True,timeout=60);mutated=json.loads(POLICY.read_text());mutated["training"]["total_optimizer_steps"]-=1;bad=root/"bad.json";bad.write_bytes(canonical(mutated));check("cli_is_byte_identical_inputs_immutable_and_budget_mutation_refused",run.returncode==0 and out.read_bytes()==OUTPUT.read_bytes() and before=={str(p):sha(p) for p in inputs} and refused(lambda:compile_preregistration(GATE6,TYPED,PRIOR,bad,TRAIN)))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round668.vector-gated-ensemble-preregistration-evidence.v1","round":668,"gate":7,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"preregistration_receipt_id":RECEIPT,"member_count_total":15,"optimizer_step_budget":15000,"protected_targets_opened":False,"decision_outcomes_materialized":False,"neural_training_executed":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-668-vector-gated-ensemble-preregistration-evidence.json").write_bytes(canonical(e));assert len(checks)==passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
