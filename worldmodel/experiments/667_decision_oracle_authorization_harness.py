from __future__ import annotations
import ast,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.variable_scene_reasoning_contract import canonical
GATE12=ROOT/"data/round-667-prediction-blind-evaluation-evidence.json";SELECTION=ROOT/"data/round-667-fresh-physical-decision-selections.json";INPUTS=ROOT/"data/round667-typed/decision_inputs.npz";POLICY=ROOT/"specs/round667_gate13_decision_oracle_authorization_policy.json";SOURCE=ROOT/"src/fresh_physical_decision_oracle.py";GATE12_ID="bb6cd21ef4218ffacadab4f1218c43a3d2a8975c76ed03a328f0b640a9547788";POLICY_SHA="a665b5885521875373324cb0604bc30b2063ee604daad2bb8113bc2787840e76";SOURCE_SHA="bd31dafe8d46956fc406f9a716543eb850ce63d828dad2fbd79ff121fae937a8"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 files=(GATE12,SELECTION,INPUTS,POLICY,SOURCE);before={str(x):sha(x) for x in files};g=json.loads(GATE12.read_text());s=json.loads(SELECTION.read_text());p=json.loads(POLICY.read_text());text=SOURCE.read_text();ast.parse(text);checks=[]
 def check(n,v):checks.append({"name":n,"passed":bool(v)})
 check("gate12_prediction_evidence_is_exact",g["evidence_identity"]==p["gate12_evidence_identity"]==GATE12_ID)
 check("sealed_selection_receipt_is_exact",s["selection_receipt_id"]==p["selection_receipt_id"])
 check("frozen_oracle_policy_is_exact",sha(POLICY)==POLICY_SHA)
 check("oracle_source_is_exact",sha(SOURCE)==p["oracle_source_sha256"]==SOURCE_SHA)
 check("decision_input_artifact_is_exact",sha(INPUTS)=="af0b122e25dbf188b4b2ecd01469cd77f83805320118f9bffe6afaee2330692f")
 check("population_is_64_by_9_equals_576",p["scene_count"]==64 and p["candidate_count"]==9 and p["outcome_count"]==576)
 check("all_candidates_are_required_for_regret",p["all_candidates_executed_for_oracle_regret"])
 check("sealed_selections_are_immutable",p["sealed_selections_immutable"] and s["selection_artifact_frozen_before_simulator_oracle"])
 check("prefix_replay_is_checked",p["prefix_replay_maximum_abs_error"]==1e-9 and "prefix replay differs" in text)
 check("pinned_headless_pybullet_is_used","bullet.DIRECT" in text and "deterministicOverlappingPairs=1" in text)
 check("oracle_replays_prefix_before_candidate",text.index("for action in prefix[scene]")<text.index("for action in candidates[scene,candidate_index]"))
 check("realized_metrics_and_oracle_regret_are_computed","mean_realized_goal_distance" in text and "mean_regret_to_oracle" in text)
 check("five_decision_criteria_are_conjunctive","accepted=all(criteria.values())" in text and "criteria_total" in text)
 check("deterministic_replay_is_required",p["deterministic_replay_required"])
 check("outcomes_are_currently_absent",not s["decision_outcomes_materialized"] and not s["decision_outcomes_opened"])
 check("inputs_are_immutable_and_no_authority_exists",before=={str(x):sha(x) for x in files} and all(not v for v in p["claim_boundary"].values()))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round667.decision-oracle-authorization-evidence.v1","round":667,"gate":13,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"gate12_evidence_identity":GATE12_ID,"selection_receipt_id":p["selection_receipt_id"],"policy_sha256":POLICY_SHA,"oracle_source_sha256":SOURCE_SHA,"decision_outcomes_materialized":False,"decision_outcomes_opened":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-667-decision-oracle-authorization-evidence.json").write_bytes(canonical(e));assert len(checks)==passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
