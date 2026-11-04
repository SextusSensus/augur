from __future__ import annotations
import ast,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.variable_scene_reasoning_contract import canonical
GATE11=ROOT/"data/round-668-preoutcome-selection-evidence.json";SELECTION=ROOT/"data/round-668-outcome-blind-decision-selections.json";TRAINING=ROOT/"data/round-668-vector-gated-ensemble-training-calibration.json";PREREG=ROOT/"data/round-668-vector-gated-ensemble-preregistration.json";TYPED=ROOT/"data/round-668-typed-materialization-manifest.json";SOURCE=ROOT/"src/feasible_robust_prediction_blind_evaluation.py";SOURCE_SHA="88dba7725cc4799d26233814420354c2b542cf497a383ca70066103070da9bd1"
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def valid(row):body=dict(row);identity=body.pop("evidence_identity",None);return identity==hashlib.sha256(canonical(body)).hexdigest()
def main():
 gate11=json.loads(GATE11.read_text());selection=json.loads(SELECTION.read_text());training=json.loads(TRAINING.read_text());prereg=json.loads(PREREG.read_text());typed=json.loads(TYPED.read_text());text=SOURCE.read_text();ast.parse(text);files=(GATE11,SELECTION,TRAINING,PREREG,TYPED,SOURCE);before={str(p):sha(p) for p in files};checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 check("gate11_selection_evidence_is_exact",gate11["evidence_identity"]=="a04271396c466e725162220f9fcb802f4167fdbc5bf77ba54425ecdfbd5f0dab" and valid(gate11))
 check("training_receipt_is_bound",training["training_calibration_receipt_id"]==selection["training_calibration_receipt_id"] and selection["selection_receipt_id"]==gate11["selection_receipt_id"])
 check("selection_receipt_is_bound",gate11["selection_receipt_id"]=="ab994ed7094d48e2f26c3a501f6f5aaa9e4e4f5f4d7076310c5887ea98c720bd")
 check("evaluation_source_is_exact",sha(SOURCE)==SOURCE_SHA)
 check("protected_commitments_are_bound",typed["protected_target_commitments"]==prereg["protected_target_commitments"])
 check("heldout_and_stress_roles_are_exact","np.arange(320,416)" in text and "np.arange(512,576)" in text)
 check("four_horizons_are_exact","horizons=[1,5,10,20]" in text)
 check("five_ensembles_and_required_baselines_are_evaluated",all(name in text for name in ("vector_gated_hybrid","scalar_gated_hybrid","ungated_hybrid","learned_only","state_only","analytic_prior","persistence","train_only_linear_residual","action_permutation")))
 check("prediction_contact_and_probabilistic_metrics_are_implemented",all(name in text for name in ("normalized_rmse","contact_balanced_accuracy","contact_brier","gaussian_nll_normalized")))
 check("trajectory_conformal_coverage_is_implemented","episode_covered.extend(error<=radius)" in text and "trajectory_coverage" in text)
 check("selective_risk_and_abstention_are_implemented",all(name in text for name in ("retention_fraction","rejected_to_retained_error_ratio","area_under_risk_coverage_ratio_vs_random")))
 check("all_seventeen_criteria_are_derived","for horizon in horizons:criteria" in text and text.count('criteria.update({')==1)
 check("all_criteria_are_conjunctive","accepted=all(criteria.values())" in text and prereg["acceptance"]["all_criteria_required"])
 check("targets_are_still_closed_before_authorization",not training["prediction_heldout_targets_opened"] and not training["stress_targets_opened"])
 check("decision_outcomes_remain_absent",not gate11["decision_outcomes_materialized"] and not gate11["decision_outcomes_opened"])
 check("inputs_are_immutable_and_no_authority_exists",before=={str(p):sha(p) for p in files} and not any(training[n] for n in ("learned_claim_authorized","hardware_dispatch_performed","deployment_approved","physical_execution_authorized")))
 passed=sum(row["passed"] for row in checks);e={"schema":"worldmodel.round668.prediction-blind-authorization-evidence.v1","round":668,"gate":12,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"gate11_evidence_identity":gate11["evidence_identity"],"training_calibration_receipt_id":training["training_calibration_receipt_id"],"selection_receipt_id":gate11["selection_receipt_id"],"evaluation_source_sha256":SOURCE_SHA,"prediction_evaluation_authorized":passed==16,"prediction_heldout_targets_opened":False,"stress_targets_opened":False,"decision_outcomes_materialized":False,"decision_outcomes_opened":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-668-prediction-blind-authorization-evidence.json").write_bytes(canonical(e));assert len(checks)==passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
