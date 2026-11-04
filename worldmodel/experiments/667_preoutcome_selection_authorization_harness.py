from __future__ import annotations
import ast,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.variable_scene_reasoning_contract import canonical
GATE8=ROOT/"data/round-667-fresh-physical-decision-training-evidence.json";TRAINING=ROOT/"data/round-667-fresh-physical-decision-training-calibration.json";INPUTS=ROOT/"data/round667-typed/decision_inputs.npz";POLICY=ROOT/"specs/round667_gate9_preoutcome_selection_authorization_policy.json";SOURCE=ROOT/"src/fresh_physical_decision_selection.py";POLICY_SHA="78a9eb4dab8e64a89e0eea078ddfca849db7566c811c2653cb6371027f2011f0";SOURCE_SHA="73528a7adcba3326f2fd52ffb6775ec3c1b4fe8e001013f68a163f44643c58a7";GATE8_ID="a3d3a9d4ead63f72a8c0c939963312d4cf240035293a1295575de02da2648b47"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 files=(GATE8,TRAINING,INPUTS,POLICY,SOURCE);before={str(p):sha(p) for p in files};g=json.loads(GATE8.read_text());t=json.loads(TRAINING.read_text());p=json.loads(POLICY.read_text());text=SOURCE.read_text();ast.parse(text);checks=[]
 def check(n,v):checks.append({"name":n,"passed":bool(v)})
 check("gate8_training_evidence_is_exact",g["evidence_identity"]==p["gate8_evidence_identity"]==GATE8_ID)
 check("frozen_selection_policy_is_exact",sha(POLICY)==POLICY_SHA)
 check("selection_source_is_exact",sha(SOURCE)==p["selection_source_sha256"]==SOURCE_SHA)
 check("training_receipt_is_bound",t["training_calibration_receipt_id"]==p["training_calibration_receipt_id"])
 check("decision_input_artifact_is_exact",sha(INPUTS)==p["decision_input_sha256"])
 check("population_and_candidate_shape_are_frozen",p["scene_count"]==64 and p["candidate_count"]==9 and p["candidate_horizon"]==10)
 check("five_selection_models_are_frozen",p["selection_models"]==["bounded_gated_hybrid","analytic_prior","learned_only","persistence","random_choice"])
 check("three_cost_terms_are_frozen",len(p["cost_terms"])==3 and "predicted_constraint_violation" in p["cost_terms"])
 check("argmin_selection_is_executable","np.argmin(cost,axis=1)" in text)
 check("random_baseline_is_deterministic","seeds%candidate_count" in text)
 check("all_selection_arrays_are_content_addressed","selection_sha256" in text and p["all_selections_content_addressed"])
 check("source_has_no_pybullet_or_simulator_import","pybullet" not in text.lower() and "pinned_panda_push_collection" not in text)
 check("source_uses_predictions_not_ground_truth","decision_state" in text and "candidate_action_sequences" in text and "reward" not in text)
 check("outcomes_are_required_absent",p["decision_outcomes_must_not_exist"] and not t["decision_outcomes_materialized"])
 check("protected_prediction_targets_remain_closed",not t["prediction_heldout_targets_opened"] and not t["stress_targets_opened"])
 check("inputs_are_immutable_and_no_authority_exists",before=={str(x):sha(x) for x in files} and all(not value for value in p["claim_boundary"].values()))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round667.preoutcome-selection-authorization-evidence.v1","round":667,"gate":9,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"gate8_evidence_identity":GATE8_ID,"policy_sha256":POLICY_SHA,"selection_source_sha256":SOURCE_SHA,"model_selections_executed":False,"prediction_heldout_targets_opened":False,"stress_targets_opened":False,"decision_outcomes_materialized":False,"decision_outcomes_opened":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-667-preoutcome-selection-authorization-evidence.json").write_bytes(canonical(e));assert len(checks)==passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
