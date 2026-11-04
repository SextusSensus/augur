from __future__ import annotations
import ast,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.variable_scene_reasoning_contract import canonical
GATE10=ROOT/"data/round-667-preoutcome-selection-evidence.json";SELECTION=ROOT/"data/round-667-fresh-physical-decision-selections.json";TRAINING=ROOT/"data/round-667-fresh-physical-decision-training-calibration.json";POLICY=ROOT/"specs/round667_gate11_prediction_blind_authorization_policy.json";SOURCE=ROOT/"src/fresh_physical_prediction_blind_evaluation.py";POLICY_SHA="afb3e23bf7a0947436317b0873ddf2ec00750a9c142e512bcb0855339dc3575b";SOURCE_SHA="6bc9af636dd3239264ce2eb80dac2af3de73ccb1707cdcb6900cfd35c9b5af30";GATE10_ID="bbdc5298b638158438e0858c2fdbca2a46764491dbcbb7fb0d4113c4a722d9c2"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 files=(GATE10,SELECTION,TRAINING,POLICY,SOURCE);before={str(x):sha(x) for x in files};g=json.loads(GATE10.read_text());s=json.loads(SELECTION.read_text());t=json.loads(TRAINING.read_text());p=json.loads(POLICY.read_text());text=SOURCE.read_text();ast.parse(text);checks=[]
 def check(n,v):checks.append({"name":n,"passed":bool(v)})
 check("gate10_selection_evidence_is_exact",g["evidence_identity"]==p["gate10_evidence_identity"]==GATE10_ID)
 check("sealed_selection_receipt_is_bound",s["selection_receipt_id"]==p["selection_receipt_id"])
 check("frozen_prediction_policy_is_exact",sha(POLICY)==POLICY_SHA)
 check("evaluation_source_is_exact",sha(SOURCE)==p["evaluation_source_sha256"]==SOURCE_SHA)
 check("roles_are_64_heldout_and_32_stress",p["roles"]=={"prediction_heldout":64,"stress":32})
 check("horizons_are_one_five_ten",p["horizons"]==[1,5,10])
 check("eight_models_and_interventions_are_frozen",len(p["models"])==8 and "action_permutation" in p["models"])
 check("five_metric_families_are_frozen",len(p["metrics"])==5 and "rejected_to_retained_error_ratio" in p["metrics"])
 check("target_commitments_are_checked_before_evaluation","_target_commitment" in text and "commitment differs" in text)
 check("action_intervention_is_fixed_circular_shift","np.roll(perm,-1,axis=0)" in text)
 check("uncertainty_and_abstention_are_episode_level","episode_error_sha256" in text and "retention_fraction" in text)
 check("criteria_are_conjunctive","accepted=all(criteria.values())" in text)
 check("evaluation_is_open_once_without_retry",p["open_once"] and p["retry_count"]==0)
 check("decision_oracle_is_absent_and_forbidden","pybullet" not in text.lower() and p["decision_outcomes_forbidden"])
 check("heldout_stress_and_outcomes_are_currently_closed",not t["prediction_heldout_targets_opened"] and not t["stress_targets_opened"] and not s["decision_outcomes_materialized"])
 check("inputs_are_immutable_and_no_authority_exists",before=={str(x):sha(x) for x in files} and all(not v for v in p["claim_boundary"].values()))
 passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round667.prediction-blind-authorization-evidence.v1","round":667,"gate":11,"status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"gate10_evidence_identity":GATE10_ID,"policy_sha256":POLICY_SHA,"evaluation_source_sha256":SOURCE_SHA,"prediction_heldout_targets_opened":False,"stress_targets_opened":False,"decision_outcomes_materialized":False,"decision_outcomes_opened":False,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-667-prediction-blind-authorization-evidence.json").write_bytes(canonical(e));assert len(checks)==passed==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
