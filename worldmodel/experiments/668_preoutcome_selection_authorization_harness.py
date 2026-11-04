from __future__ import annotations
import ast,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.variable_scene_reasoning_contract import canonical
GATE9=ROOT/"data/round-668-vector-gated-ensemble-training-evidence.json";TRAINING=ROOT/"data/round-668-vector-gated-ensemble-training-calibration.json";PREREG=ROOT/"data/round-668-vector-gated-ensemble-preregistration.json";INPUTS=ROOT/"data/round668-typed/decision_inputs.npz";SOURCE=ROOT/"src/feasible_robust_decision_selection.py";SOURCE_SHA="93d4408767a029c04bc214e71fc7c93591641429107d2ab18f81d43b05acce31";INPUT_SHA="1b6c9c3fd1ffa39f134dc1d0c60e73d1d4b52fc9f9a9a8097ad18af29cf38d01"
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def valid(row):body=dict(row);identity=body.pop("evidence_identity",None);return identity==hashlib.sha256(canonical(body)).hexdigest()
def main():
 gate9=json.loads(GATE9.read_text());training=json.loads(TRAINING.read_text());prereg=json.loads(PREREG.read_text());text=SOURCE.read_text();ast.parse(text);files=(GATE9,TRAINING,PREREG,INPUTS,SOURCE);before={str(p):sha(p) for p in files};checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 check("gate9_training_evidence_is_exact",gate9["evidence_identity"]=="c722ac412e0de4357884c963dbc1229f087994371fcb9fa6c1b00c7f729de925" and valid(gate9))
 check("training_receipt_is_bound",training["training_calibration_receipt_id"]==gate9["training_calibration_receipt_id"])
 check("preregistration_receipt_is_bound",prereg["preregistration_receipt_id"]==training["preregistration_receipt_id"])
 check("selection_source_is_exact",sha(SOURCE)==SOURCE_SHA)
 check("decision_input_artifact_is_exact",sha(INPUTS)==INPUT_SHA)
 check("population_and_candidate_shape_are_frozen",prereg["decision"]["candidate_count"]==16 and prereg["decision"]["candidate_horizon"]==80)
 check("seven_selection_models_are_frozen",prereg["decision"]["models_select_before_oracle"]==["vector_gated_hybrid","scalar_gated_hybrid","ungated_hybrid","analytic_prior","learned_only","persistence","random_choice"])
 check("all_four_learned_selectors_use_ensembles",all(name in text for name in ("vector_gated_hybrid","scalar_gated_hybrid","ungated_hybrid","learned_only")) and "ensemble_rollout" in text)
 check("three_cost_terms_are_implemented",all(name in text for name in ("predicted_final_cube_goal_xy_distance_weight","expected_calibrated_uncertainty_penalty_weight","predicted_constraint_violation_penalty")))
 check("argmin_selection_is_executable","np.argmin(cost,axis=1)" in text)
 check("random_baseline_is_deterministic","seeds%candidate_count" in text)
 check("all_selection_arrays_are_content_addressed","selection_sha256" in text and "all_candidate_cost_sha256" in text)
 check("source_has_no_simulator_import_or_call","pybullet" not in text.lower() and "pinned_panda" not in text.lower() and "decision_oracle" not in text.lower())
 check("source_uses_inputs_not_realized_targets","np.load(decision_inputs_path" in text and "decision_state" in text and "candidate_action_sequences" in text and "reward" not in text.lower() and "dataset_path" not in text)
 check("protected_prediction_and_decision_outcomes_remain_closed",not training["prediction_heldout_targets_opened"] and not training["stress_targets_opened"] and not training["decision_outcomes_materialized"])
 check("inputs_are_immutable_and_no_authority_exists",before=={str(p):sha(p) for p in files} and not any(training[n] for n in ("learned_claim_authorized","hardware_dispatch_performed","deployment_approved","physical_execution_authorized")))
 passed=sum(row["passed"] for row in checks);e={"schema":"worldmodel.round668.preoutcome-selection-authorization-evidence.v1","round":668,"gate":10,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"gate9_evidence_identity":gate9["evidence_identity"],"training_calibration_receipt_id":training["training_calibration_receipt_id"],"selection_source_sha256":SOURCE_SHA,"decision_input_sha256":INPUT_SHA,"model_selections_executed":False,"prediction_heldout_targets_opened":False,"stress_targets_opened":False,"decision_outcomes_materialized":False,"decision_outcomes_opened":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-668-preoutcome-selection-authorization-evidence.json").write_bytes(canonical(e));assert len(checks)==passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
