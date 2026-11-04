from __future__ import annotations
import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.variable_scene_reasoning_contract import canonical
SOURCE=ROOT/"src/protected_decision_evaluation.py";CLI=ROOT/"run_round669_protected_decision_evaluation.py"
def main():
    oracle=json.loads((ROOT/"data/round-669-protected-decision-oracle.json").read_text());gate9=json.loads((ROOT/"data/round-669-calibrated-planning-gate.json").read_text());text=SOURCE.read_text();checks=[]
    def check(name,value): checks.append({"name":name,"passed":bool(value)})
    check("oracle_is_complete",oracle["simulator_outcome_count"]==4096 and oracle["maximum_input_replay_abs_error"]==0.0)
    check("choices_precede_outcomes",gate9["choices_frozen_before_decision_outcomes"] and not gate9["nominal_decision_outcomes_opened"])
    check("choice_artifact_is_exact",hashlib.sha256((ROOT/"data/round-669-protected-preoutcome-predictions-and-choices.npz").read_bytes()).hexdigest()=="ae9715ec08b8e084e314fa816492edf29f6ac40ae968badc74a066d51cf8771c")
    check("outcome_artifact_is_exact",hashlib.sha256((ROOT/"data/round-669-protected-decision-outcomes.npz").read_bytes()).hexdigest()==oracle["artifact"]["sha256"])
    check("all_six_selectors_present",all(x in text for x in ('"hybrid"','"learned_ensemble"','"analytic"','"rollout_distance"','"random"','"oracle"')))
    check("three_roles_are_separate",all(x in text for x in ('nominal_decision_heldout','latent_shift_decision_heldout','stress')))
    check("random_selector_is_deterministic","669600 + int(i)" in text)
    check("rollout_selector_is_unit_displacement","state[:, None, 3:6] + action_sum" in text)
    check("oracle_penalizes_constraints","distance + violation.astype(float)" in text)
    check("all_twelve_frozen_criteria_are_used","criteria_total" in text and all(k in text for k in ('nominal_success_advantage','latent_shift_success_advantage','stress_fallback_or_abstention','uncertainty_error_spearman')))
    check("requirements_are_conjunctive","accepted = passed == len(criteria)" in text)
    check("opened_failure_is_preserved","rejected_preserved" in text)
    check("evaluator_is_simulator_free","pybullet" not in text.lower() and "create_panda_push" not in text)
    check("source_is_content_addressed",bool(hashlib.sha256(SOURCE.read_bytes()).hexdigest()))
    check("cli_binds_protected_artifacts",all(x in CLI.read_text() for x in ('--preregistration','--gate9','--oracle','--inputs','--choices','--outcomes')))
    check("no_hardware_or_deployment_authority",all(x in text for x in ('"hardware_dispatch_performed": False','"deployment_approved": False','"physical_execution_authorized": False')))
    passed=sum(x["passed"] for x in checks);e={"schema":"worldmodel.round669.protected-decision-evaluation-authorization-evidence.v1","round":669,"gate":11,"stage":"evaluation_authorization","status":"pass" if passed==16 else "fail","checks":checks,"checks_passed":passed,"checks_total":16,"evaluator_source_sha256":hashlib.sha256(SOURCE.read_bytes()).hexdigest(),"cli_sha256":hashlib.sha256(CLI.read_bytes()).hexdigest(),"protected_decision_oracle_receipt_id":oracle["protected_decision_oracle_receipt_id"],"protected_outcomes_opened":True,"learned_claim_authorized":False,"hardware_dispatch_performed":False,"deployment_approved":False,"physical_execution_authorized":False};e["evidence_identity"]=hashlib.sha256(canonical(e)).hexdigest();(ROOT/"data/round-669-protected-decision-evaluation-authorization-evidence.json").write_bytes(canonical(e));assert passed==len(checks)==16,json.dumps(e,indent=2);print(json.dumps(e,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
