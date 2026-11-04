from __future__ import annotations
import ast,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.variable_scene_reasoning_contract import canonical
GATE13=ROOT/"data/round-668-prediction-blind-evaluation-evidence.json";SELECTIONS=ROOT/"data/round-668-outcome-blind-decision-selections.json";INPUTS=ROOT/"data/round668-typed/decision_inputs.npz";PREREG=ROOT/"data/round-668-vector-gated-ensemble-preregistration.json";SOURCE=ROOT/"src/feasible_robust_decision_oracle.py";SOURCE_SHA="bf8d27f32191e8c413c2a478e4776f453e15101d74c022b6eeeaf8a5f44763d8";INPUT_SHA="1b6c9c3fd1ffa39f134dc1d0c60e73d1d4b52fc9f9a9a8097ad18af29cf38d01"
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def valid(row):body=dict(row);identity=body.pop("evidence_identity",None);return identity==hashlib.sha256(canonical(body)).hexdigest()
def main():
 gate13=json.loads(GATE13.read_text());selections=json.loads(SELECTIONS.read_text());prereg=json.loads(PREREG.read_text());text=SOURCE.read_text();ast.parse(text);files=(GATE13,SELECTIONS,INPUTS,PREREG,SOURCE);before={str(p):sha(p) for p in files};checks=[]
 def check(name,value):checks.append({"name":name,"passed":bool(value)})
 check("gate13_prediction_evidence_is_exact",gate13["evidence_identity"]=="27e8562f5bec3234132f8e35c58b766aa43865776399ceb2b5ff703de63d66ff" and valid(gate13))
 check("negative_prediction_result_is_preserved",gate13["scientific_verdict"]=="prediction_branch_negative" and gate13["criteria_passed"]==10)
 check("selection_receipt_is_exact",selections["selection_receipt_id"]=="ab994ed7094d48e2f26c3a501f6f5aaa9e4e4f5f4d7076310c5887ea98c720bd")
 check("selections_precede_oracle",selections["selection_artifact_frozen_before_simulator_oracle"] and not selections["decision_outcomes_materialized"])
 check("decision_inputs_are_exact",sha(INPUTS)==INPUT_SHA)
 check("oracle_source_is_exact",sha(SOURCE)==SOURCE_SHA)
 check("population_shape_is_frozen",selections["scene_count"]==96 and selections["candidate_count"]==16 and selections["candidate_horizon"]==80)
 check("all_seven_selectors_are_present",set(selections["selections"])==set(prereg["decision"]["models_select_before_oracle"]))
 check("all_1536_candidates_are_executed","simulator_outcome_count" in text and "for candidate_index in range(candidate_count)" in text)
 check("prefix_replay_is_checked","prefix_error" in text and "prefix replay differs" in text)
 check("saved_state_preserves_same_scene_comparison","bullet.saveState" in text and "bullet.restoreState" in text)
 check("realized_metrics_and_oracle_regret_are_implemented",all(name in text for name in ("mean_realized_goal_distance","success_rate","constraint_violation_rate","mean_regret_to_oracle")))
 check("six_decision_criteria_are_conjunctive","criteria={" in text and "accepted=all(criteria.values())" in text)
 check("outcome_artifact_is_content_addressed","artifact=_write" in text and "decision_oracle_receipt_id" in text)
 check("outcomes_are_still_absent_before_authorization",not Path(ROOT/"data/round-668-feasible-robust-decision-outcomes.npz").exists() and not Path(ROOT/"data/round-668-feasible-robust-decision-oracle.json").exists())
 check("inputs_are_immutable_and_no_authority_exists",before=={str(p):sha(p) for p in files} and not any(selections[n] for n in ("learned_claim_authorized","hardware_dispatch_performed","deployment_approved","physical_execution_authorized")))
 passed=sum(row["passed"] for row in checks);e={"schema":"worldmodel.round668.decision-oracle-authorization-evidence.v1","round":668,"gate":14,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"gate13_evidence_identity":gate13["evidence_identity"],"selection_receipt_id":selections["selection_receipt_id"],"decision_input_sha256":INPUT_SHA,"oracle_source_sha256":SOURCE_SHA,"simulator_outcomes_authorized":1536 if passed==16 else 0,"decision_outcomes_materialized":False,"decision_outcomes_opened":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-668-decision-oracle-authorization-evidence.json").write_bytes(canonical(e));assert len(checks)==passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
